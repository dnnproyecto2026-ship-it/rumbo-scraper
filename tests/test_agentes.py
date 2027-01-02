"""The agents' circuit with made-up sites: nothing here opens the network, a model or a base."""

import csv
import json
import multiprocessing
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

import httpx

from rumbo_scraper import verificacion
from rumbo_scraper.agentes import cola as c
from rumbo_scraper.agentes import guardia, ia, organigrama, panel, planes
from rumbo_scraper.agentes.auditoria import auditar
from rumbo_scraper.agentes.descarga import Bloqueado, Lector
from rumbo_scraper.agentes.despachador import Despachador, configuracion
from rumbo_scraper.agentes.huecos import huecos, padron
from rumbo_scraper.agentes.lectura import leer_oferta, ubicar
from rumbo_scraper.agentes.staging import Staging

RAIZ = Path(__file__).resolve().parents[1]
COLUMNAS = ["pais", "codigo_universidad", "universidad", "tipo_institucion", "gestion", "programa", "nivel", "titulo", "duracion_anios", "modalidad", "area",
            "acreditada", "observaciones", "sedes"]


def pagina(nombre, titulo="", duracion="", modalidad=""):
    filas = [("Título que otorga", titulo), ("Duración", duracion), ("Modalidad", modalidad)]
    return f"<html><body><main><h1>{nombre}</h1>" + "".join(f"<p>{r}: {v}</p>" for r, v in filas if v) + "</main></body></html>"


def sitio(paginas, robots="User-agent: *\nAllow: /", pedidos=None, demora=0.0):
    """A web of ``{url: html | status}``; what is not there answers 404."""
    def responder(pedido):
        url = str(pedido.url)
        if pedidos is not None:
            pedidos.append(url)
        if url.endswith("/robots.txt"):
            return httpx.Response(200, text=robots)
        time.sleep(demora)
        x = paginas.get(url, 404)
        return httpx.Response(x) if isinstance(x, int) else httpx.Response(200, html=x)
    return httpx.MockTransport(responder)


def repo(carpeta, programas, paginas):
    """A repository with Bolivia's register and the list of pages, as the sessions leave them."""
    datos = Path(carpeta) / "data" / "paises" / "bolivia"
    datos.mkdir(parents=True)
    (Path(carpeta) / "data" / "correcciones").mkdir()
    with (datos / "programas.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, COLUMNAS, restval="")
        w.writeheader()
        for uni, programa, nivel in programas:
            w.writerow({"pais": "BOL", "codigo_universidad": uni, "universidad": f"Universidad {uni}", "tipo_institucion": "Universidad", "gestion": "Privada",
                        "programa": programa, "nivel": nivel, "sedes": "La Paz"})
    with (datos / "duraciones_sitios.tsv").open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["codigo_universidad", "programa", "url"])
        w.writerows(paginas)
    return Path(carpeta)


def config(**cambios):
    cfg = configuracion(local=Path("/no/hay"))
    cfg["cortesia"]["pausa_por_dominio_seg"] = 0
    cfg["cola"]["espera_base_seg"] = 0.01
    cfg["rondas"]["activas"] = False   # (the tests of the rounds turn them on)
    for k, v in cambios.items():
        cfg[k] = {**cfg[k], **v}
    return cfg


CARRERAS = ["Derecho", "Medicina", "Arquitectura", "Odontología", "Economía", "Psicología"]


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)

    def circuito(self, web, programas, paginas, **k):
        raiz = repo(self.tmp / "repo", programas, paginas)
        d = Despachador(self.tmp / "agentes", k.pop("cfg", None) or config(), raiz, lambda: Lector(5, 0, web), **k)
        self.addCleanup(d.cola.cerrar)
        self.addCleanup(d.staging.cerrar)
        return d


def _tomar_todo(ruta, salida):
    cola = c.Cola(ruta)
    while t := cola.tomar(f"p{os.getpid()}"):
        vivas = Counter(x["dominio"] for x in cola.listar("estado = 'en_curso'"))
        salida.put((t["id"], max(vivas.values())))
        cola.cerrar_tarea(t, c.HECHA)
    cola.cerrar()


class ColaTest(Base):
    def test_ocho_procesos_no_toman_la_misma_ni_dos_de_un_sitio(self):
        cola = c.Cola(self.tmp / "cola.sqlite")
        for i in range(120):
            cola.agregar(f"t{i}", "leer", "BO-GRA", "BO", {}, dominio=f"u{i % 12}.bo")
        salida = multiprocessing.Queue()
        procesos = [multiprocessing.Process(target=_tomar_todo, args=(self.tmp / "cola.sqlite", salida)) for _ in range(8)]
        for p in procesos:
            p.start()
        # (One that found every free site busy leaves early: what is left is for whoever asks next.)
        tomadas = []
        while any(p.is_alive() for p in procesos) or not salida.empty():
            try:
                tomadas.append(salida.get(timeout=0.2))
            except Exception:
                pass
        while t := cola.tomar("yo"):
            tomadas.append((t["id"], 1))
            cola.cerrar_tarea(t, c.HECHA)
        self.assertEqual(len(tomadas), 120)
        self.assertEqual(len({t for t, _ in tomadas}), 120)
        self.assertEqual(max(n for _, n in tomadas), 1)

    def test_lo_mismo_dos_veces_es_una_tarea(self):
        cola = c.Cola(self.tmp / "cola.sqlite")
        self.assertIsNotNone(cola.agregar("leer:x", "leer", "BO-GRA", "BO", {}))
        self.assertIsNone(cola.agregar("leer:x", "leer", "BO-GRA", "BO", {}))

    def test_el_que_vuelve_tarde_no_escribe(self):
        ahora = [1000.0]
        cola = c.Cola(self.tmp / "cola.sqlite", lambda: ahora[0])
        cola.agregar("a", "leer", "BO-GRA", "BO", {})
        vieja = cola.tomar("uno", lease=10)
        ahora[0] += 11
        cola.recuperar()
        nueva = cola.tomar("dos", lease=10)
        self.assertEqual(nueva["id"], vieja["id"])
        with self.assertRaises(c.LeasePerdido):
            cola.cerrar_tarea(vieja, c.HECHA)
        cola.cerrar_tarea(nueva, c.HECHA)

    def test_reintenta_con_tope_y_dice_por_que(self):
        ahora = [1000.0]
        cola = c.Cola(self.tmp / "cola.sqlite", lambda: ahora[0])
        id_ = cola.agregar("a", "leer", "BO-GRA", "BO", {}, max_intentos=3)
        esperas = []
        while t := cola.tomar("uno"):
            cola.reintentar(t, "contesta 503", 60)
            esperas.append(cola.leer(id_)["disponible_en"] - ahora[0])
            ahora[0] += 10_000
        final = cola.leer(id_)
        self.assertEqual((final["estado"], final["intentos"], final["motivo"]), (c.FALLIDA, 3, "contesta 503"))
        self.assertGreater(esperas[1], esperas[0])


class CircuitoTest(Base):
    def test_lee_audita_y_deja_en_staging_sin_modelo(self):
        pags = [("A", n, f"https://www.a.edu.bo/{i}") for i, n in enumerate(CARRERAS)]
        web = {u: pagina(n, f"Licenciado en {n}", "5 años", "Presencial") for _, n, u in pags}
        d = self.circuito(sitio(web), [("A", n, "grado") for n in CARRERAS], pags, correr_ia=mock.Mock(side_effect=AssertionError("no se llama a un modelo")))
        d.correr(hasta_vaciar=True)
        filas = d.staging.db.execute("select * from observaciones").fetchall()
        self.assertEqual(len(filas), 18)
        self.assertTrue(all(f["leido_por"] == "BO-GRA" and f["auditado_por"] == "AUD" and f["evidencia"] and f["url_oficial"].startswith("https://www.a.edu.bo/") for f in filas))
        self.assertEqual(d.cola.gastado()["tokens"], 0)
        self.assertEqual([p["estado"] for p in d.cola.db.execute("select estado from planes")], ["cumplido"])
        # Again, with nothing new: no task, no row, no page.
        antes = d.cola.db.execute("select count(*) from tareas where tipo <> 'vigilar'").fetchone()[0]
        d.correr(hasta_vaciar=True)
        self.assertEqual(d.cola.db.execute("select count(*) from tareas where tipo <> 'vigilar'").fetchone()[0], antes)
        self.assertEqual(d.staging.db.execute("select count(*) from observaciones").fetchone()[0], 18)
        html = panel.escribir(d.cola, d.staging, d.cfg, con_cobertura=False).read_text()
        self.assertIn("Yaguareté", html)
        self.assertIn("Cumplido", html)

    def test_un_sitio_que_bloquea_no_se_insiste_y_los_demas_siguen(self):
        pags = [("A", n, f"https://a.edu.bo/{i}") for i, n in enumerate(CARRERAS)] + [("B", n, f"https://b.edu.bo/{i}") for i, n in enumerate(CARRERAS)]
        web = {u: (403 if "//a." in u else pagina(n, f"Licenciado en {n}", "", "Virtual")) for _, n, u in pags}
        pedidos = []
        d = self.circuito(sitio(web, pedidos=pedidos), [(x, n, "grado") for x in "AB" for n in CARRERAS], pags)
        d.correr(hasta_vaciar=True)
        self.assertEqual(sum("//a.edu.bo" in p and "robots" not in p for p in pedidos), 1)
        self.assertEqual({f["codigo"] for f in d.staging.db.execute("select codigo from observaciones")}, {"B"})

    def test_robots_prohibe(self):
        with self.assertRaises(Bloqueado):
            Lector(5, 0, sitio({"https://a.edu.bo/x": pagina("X")}, robots="User-agent: *\nDisallow: /")).leer("https://a.edu.bo/x")

    def test_un_recaptcha_en_un_formulario_no_es_un_bloqueo(self):
        web = sitio({"https://a.edu.bo/x": pagina("X") + "<textarea name=g-recaptcha-response></textarea><script src=/cdn-cgi/challenge-platform/scripts/jsd/main.js>"})
        self.assertIn("X", Lector(5, 0, web).leer("https://a.edu.bo/x").html)

    def test_lo_que_ponen_los_guardianes_en_una_pagina_de_verdad_no_es_un_bloqueo(self):
        """Their script also comes in pages served whole; the check's own page has nothing else in it, and that one is a no."""
        guion = '<script src="/_Incapsula_Resource?SWJIYLWA=1"></script><div class="cf-chl-widget"></div>'
        largo = "<p>" + "El plan de la carrera tiene materias de todos los campos. " * 20 + "</p>"
        web = sitio({"https://a.edu.bo/x": guion + pagina("X") + largo, "https://a.edu.bo/no": f"<html><body>{guion}Request unsuccessful.</body></html>",
                     "https://a.edu.bo/anubis": "<html><title>Making sure you&#39;re not a bot!</title>" + largo + "</html>"})
        self.assertIn("X", Lector(5, 0, web).leer("https://a.edu.bo/x").html)
        for no in ("no", "anubis"):
            with self.assertRaises(Bloqueado):
                Lector(5, 0, web).leer(f"https://a.edu.bo/{no}")

    def test_una_facultad_que_no_deja_no_cierra_las_otras(self):
        pags = [("A", n, f"https://{'no' if i < 3 else 'si'}.uni.edu.bo/{i}") for i, n in enumerate(CARRERAS)]
        web = {u: (403 if "//no." in u else pagina(n, f"Licenciado en {n}", "", "Virtual")) for _, n, u in pags}
        pedidos = []
        d = self.circuito(sitio(web, pedidos=pedidos), [("A", n, "grado") for n in CARRERAS], pags)
        d.correr(hasta_vaciar=True)
        self.assertEqual(sum("//no." in p and "robots" not in p for p in pedidos), 1)
        self.assertEqual(sum("//si." in p and "robots" not in p for p in pedidos) >= 3, True)
        self.assertEqual(len({f["programa"] for f in d.staging.db.execute("select programa from observaciones")}), len(CARRERAS) - 3)
        self.assertEqual({k for k, x in planes.apartados(d.cola, d.cfg, d.version).items() if "403" in x}, {"no.uni.edu.bo"})

    def test_un_dominio_donde_nadie_deja_se_aparta_entero(self):
        pags = [("A", n, f"https://f{i}.uni.edu.bo/x") for i, n in enumerate(CARRERAS)]
        pedidos = []
        d = self.circuito(sitio({u: 403 for _, _, u in pags}, pedidos=pedidos), [("A", n, "grado") for n in CARRERAS], pags)
        d.correr(hasta_vaciar=True)
        self.assertIn("uni.edu.bo", planes.apartados(d.cola, d.cfg, d.version))

    def test_los_bloqueos_de_antes_pasan_a_cada_sitio_una_sola_vez(self):
        cola = c.Cola(self.tmp / "vieja.sqlite")
        for i, url in enumerate(("https://fa.uba.ar/1", "https://fb.uba.ar/2", "https://www.sola.edu.ar/3")):
            cola.agregar(f"leer:{i}", "leer", "AR-GRA", "AR", {"url": url}, dominio=".".join(url.split("/")[2].split(".")[-(3 if "sola" in url else 2):]), estado="bloqueada")
        for d in ("uba.ar", "sola.edu.ar"):
            cola.db.execute("insert into dominios (dominio, bloqueado_hasta, motivo) values (?, ?, 'no deja')", (d, cola.reloj() + 9e5))
        self.assertEqual((cola.bloqueos_por_casa(), cola.bloqueos_por_casa()), (2, 0))
        self.assertEqual([cola.bloqueada(u) for u in ("https://fa.uba.ar/1", "https://sola.edu.ar/9")], [None, "no deja"])
        self.assertEqual([t["estado"] for t in cola.listar()], ["guardada", "guardada", "bloqueada"])
        cola.cerrar()

    def test_encuentra_la_pagina_por_el_mapa_del_sitio(self):
        web = {"https://a.edu.bo/sitemap.xml": "<urlset>" + "".join(f"<url><loc>https://a.edu.bo/carreras/{s}</loc></url>" for s in ("derecho", "medicina", "noticia-derecho")) + "</urlset>",
               "https://a.edu.bo/carreras/medicina": pagina("Medicina", "Médico Cirujano", "", "Presencial")}
        d = self.circuito(sitio(web), [("A", "Derecho", "grado"), ("A", "Medicina", "grado")], [("A", "Derecho", "https://a.edu.bo/carreras/derecho")])
        d.correr(hasta_vaciar=True)
        self.assertEqual({f["programa"] for f in d.staging.db.execute("select programa from observaciones")}, {"Medicina"})

    def test_pausa_y_parar(self):
        pags = [("A", n, f"https://a.edu.bo/{i}") for i, n in enumerate(CARRERAS)]
        d = self.circuito(sitio({}), [("A", n, "grado") for n in CARRERAS], pags)
        (d.carpeta / "PAUSA").touch()
        vueltas = []
        d.correr(al_girar=lambda x: (vueltas.append(1), len(vueltas) > 2 and x.parar()))
        self.assertEqual(d.cola.db.execute("select count(*) from tareas").fetchone()[0], 0)

    def test_dos_despachadores_no_corren_a_la_vez(self):
        import fcntl
        d = self.circuito(sitio({}), [], [])
        with open(d.carpeta / "despachador.lock", "w") as otro:
            fcntl.flock(otro, fcntl.LOCK_EX)
            with self.assertRaises(SystemExit):
                d.correr(hasta_vaciar=True)

    def test_muere_de_golpe_y_retoma(self):
        """kill -9 in the middle: the next run finishes everything, once."""
        pags = [("ABC"[i % 3], f"{n} {x}", f"https://{'abc'[i % 3]}.edu.bo/{i}-{j}") for j, x in enumerate(("Uno", "Dos", "Tres", "Cuatro")) for i, n in enumerate(CARRERAS)]
        raiz = repo(self.tmp / "repo", [(u, n, "grado") for u, n, _ in pags], pags)
        guion = ("import sys, json; sys.path.insert(0, %r)\nfrom tests.test_agentes import *\n"
                 "web = {u: pagina(n, 'Licenciado en ' + n, '', 'Presencial') for _, n, u in json.loads(%r)}\n"
                 "Despachador(Path(%r), config(), Path(%r), lambda: Lector(5, 0, sitio(web, demora=0.1))).correr(hasta_vaciar=True)\n"
                 % (str(RAIZ), json.dumps(pags), str(self.tmp / "agentes"), str(raiz)))
        p = subprocess.Popen([sys.executable, "-c", guion], cwd=RAIZ, stderr=subprocess.DEVNULL)
        limite = time.time() + 60
        while time.time() < limite:   # until some are done and some are in hand
            time.sleep(0.05)
            if (self.tmp / "agentes" / "cola.sqlite").exists():
                try:
                    cola = c.Cola(self.tmp / "agentes" / "cola.sqlite")
                    n = {f["estado"]: f["n"] for f in cola.contar("estado")}
                    cola.cerrar()
                except Exception:
                    continue
                if n.get(c.EN_CURSO) and n.get(c.APROBADA, 0) + n.get(c.EN_STAGING, 0) >= 2:
                    break
        p.send_signal(signal.SIGKILL)
        p.wait()
        cola = c.Cola(self.tmp / "agentes" / "cola.sqlite")
        a_medias = [t["id"] for t in cola.listar("estado in ('en_curso', 'en_auditoria')")]
        self.assertTrue(a_medias)
        subprocess.run([sys.executable, "-c", guion], cwd=RAIZ, check=True, timeout=120)
        self.assertEqual({f["estado"]: f["n"] for f in cola.contar("estado", donde="tipo = 'leer'")}, {c.EN_STAGING: 24})
        staging = Staging(self.tmp / "agentes")
        self.assertEqual(staging.db.execute("select count(*) from observaciones").fetchone()[0], 48)
        cola.cerrar()
        staging.cerrar()


class AuditoriaTest(unittest.TestCase):
    URL = "https://www.a.edu.bo/derecho"

    def tarea(self, html, **datos):
        d = {"clave": "BO:a:grado:derecho", "codigo": "A", "programa": "Derecho", "nivel": "grado", "campos": ["titulo", "duracion_anios"], "url": self.URL, "sitio": "a.edu.bo", **datos}
        self.web = {self.URL: html}
        return {"id": "t", "agente": "BO-GRA", "pais": "BO", "datos": d, "resultado": leer_oferta(d, Lector(5, 0, sitio(self.web)))}

    def motivos(self, tarea, aprobados=None):
        si, no = auditar(tarea, Lector(5, 0, sitio(self.web)), aprobados or {})
        return {o["campo"] for o in si}, {m for o in no for m in o["motivos"]}

    def test_aprueba_lo_probado_y_rechaza_lo_demas(self):
        bien = pagina("Derecho", "Licenciado en Derecho", "5 años")
        self.assertEqual(self.motivos(self.tarea(bien)), ({"titulo", "duracion_anios"}, set()))
        t = self.tarea(bien)
        t["resultado"]["observaciones"][0]["valor"] = "Abogado"                       # an invented value
        self.assertIn("la evidencia no dice ese valor", self.motivos(t)[1])
        t = self.tarea(bien)
        t["resultado"]["observaciones"][0]["evidencia"] = "Título: Abogado"           # an invented proof
        self.assertIn("la evidencia no está en la página", self.motivos(t)[1])
        t = self.tarea(bien)
        self.web[self.URL] = pagina("Derecho", "Abogado", "4 años")                    # the page changed between one and the other
        self.assertEqual(self.motivos(t)[0], set())
        self.assertIn("contradice lo aprobado antes (4.0)", self.motivos(self.tarea(bien), {("BO:a:grado:derecho", "duracion_anios"): 4.0})[1])
        t = self.tarea(bien)
        t["pais"] = "PE"
        self.assertIn("la página es de otro país", self.motivos(t)[1])
        t = self.tarea(bien)
        t["datos"]["sitio"] = "b.edu.bo"
        self.assertIn("la página no es del sitio de la institución", self.motivos(t)[1])

    def test_las_reglas_del_equipo_sobre_duraciones(self):
        t = self.tarea(pagina("Derecho", "", "5 años"))
        t["resultado"]["observaciones"][0]["evidencia"] = "Duración: 5 años + tesis"
        self.assertIn("la página da un rango, un máximo o una duración que no es de años o medios años", self.motivos(t)[1])

    def test_nadie_audita_lo_suyo(self):
        t = self.tarea(pagina("Derecho", "Licenciado en Derecho"))
        with self.assertRaises(ValueError):
            auditar(t, Lector(5, 0, sitio(self.web)), {}, quien="BO-GRA")

    def test_una_universidad_de_peru_no_es_oficial_de_otra(self):
        self.assertFalse(verificacion.es_oficial("https://posgrado.pucp.edu.pe/x", "https://www.unmsm.edu.pe"))
        self.assertTrue(verificacion.es_oficial("https://posgrado.unmsm.edu.pe/x", "https://www.unmsm.edu.pe"))


def _claude(respuesta, entrada=1000, salida=100, error=False):
    def correr(orden, **k):
        correr.ordenes.append((orden, k))
        return subprocess.CompletedProcess(orden, 0, json.dumps({"is_error": error, "result": respuesta if isinstance(respuesta, str) else json.dumps(respuesta),
                                                                "usage": {"input_tokens": entrada, "output_tokens": salida}}), "")
    correr.ordenes = []
    return correr


class LiderTest(Base):
    def malo(self, correr, **ia_):
        pags = [("A", n, f"https://a.edu.bo/{i}") for i, n in enumerate(CARRERAS)]
        web = {u: pagina(n) for _, n, u in pags}
        return self.circuito(sitio(web), [("A", n, "grado") for n in CARRERAS], pags, cfg=config(ia=ia_), correr_ia=correr)

    def test_apagada_no_llama_y_la_decision_espera(self):
        correr = _claude({})
        d = self.malo(correr, activa=False)
        d.correr(hasta_vaciar=True)
        self.assertEqual(correr.ordenes, [])
        self.assertEqual([t["tipo"] for t in d.cola.listar("estado = 'espera_ia'")], ["decidir"])

    def test_un_plan_que_falla_despierta_al_lider_una_vez(self):
        correr = _claude({"acciones": [{"decision": "seguir", "porque": "las páginas no publican el dato"}]})
        d = self.malo(correr, activa=True)
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "x", "RUMBO_PUBLICADOR_DATABASE_URL": "x"}):
            d.correr(hasta_vaciar=True)
        self.assertEqual(len(correr.ordenes), 1)
        orden, k = correr.ordenes[0]
        self.assertEqual(orden[orden.index("--agent") + 1], "gestor-maestro")
        self.assertEqual(orden[orden.index("--tools") + 1], "")
        self.assertFalse({"ANTHROPIC_API_KEY", "RUMBO_PUBLICADOR_DATABASE_URL"} & set(k["env"]))
        self.assertLess(len(orden[2]), 6000)   # a page, whatever the plan's size
        self.assertEqual(d.cola.gastado()["tokens"], 1100)

    def test_el_lider_manda_a_buscar_la_pagina_y_el_dato_lo_lee_el_codigo(self):
        """The whole loop: the listed page is not the career's, the lead says so, the cheap model points at another, code reads and audits it."""
        viejas = {n: f"https://a.edu.bo/vieja/{i}" for i, n in enumerate(CARRERAS)}
        buenas = {n: f"https://a.edu.bo/c/{i}" for i, n in enumerate(CARRERAS)}
        web = {u: pagina("Convocatoria") for u in viejas.values()} | {u: pagina(n, f"Licenciado en {n}", "", "Presencial") for n, u in buenas.items()}

        def correr(orden, **k):
            correr.agentes.append(orden[orden.index("--agent") + 1])
            if correr.agentes[-1] == "gestor-maestro":
                return _claude({"acciones": [{"decision": "ubicar_con_ia", "sitio": "a.edu.bo", "porque": "la página es la convocatoria general"}]})(orden, **k)
            claves = dict(l.split(" = ") for l in orden[2].splitlines() if " = " in l)
            paginas = {x: buenas[n] for x, n in claves.items()} | {next(iter(claves)): "https://otra.edu.bo/x"}   # one that is not the institution's
            return _claude({"paginas": paginas})(orden, **k)
        correr.agentes = []
        d = self.circuito(sitio(web), [("A", n, "grado") for n in CARRERAS], [("A", n, viejas[n]) for n in CARRERAS], cfg=config(ia={"activa": True}), correr_ia=correr)
        d.correr(hasta_vaciar=True)
        self.assertEqual(correr.agentes[:2], ["gestor-maestro", "especialista-grado"])
        self.assertEqual(len({f["clave"] for f in d.staging.db.execute("select clave from observaciones")}), 5)
        self.assertEqual(d.cola.gastado()["tokens"], 1100 * len(correr.agentes))

    def test_el_tope_del_dia_corta(self):
        d = self.malo(_claude({}), activa=True, tokens_por_dia=1000)
        d.cola.gastar("GES", "opus", 900, 200)
        with self.assertRaises(ia.SinIA):
            ia.disponible(d.cola, d.cfg, organigrama.CAPAZ)

    def test_sin_cuota_espera_y_el_resto_sigue(self):
        correr = _claude("You've hit your usage limit · resets 3pm", error=True)
        d = self.malo(correr, activa=True)
        d.correr(hasta_vaciar=True)
        self.assertEqual(len(correr.ordenes), 1)
        self.assertEqual(len(d.cola.listar("tipo = 'decidir' and estado = 'espera_ia'")), 1)

    def test_sin_sesion_espera_con_cualquier_texto_y_no_gasta_intentos(self):
        """Claude Code words it differently in each version: what says it is that no token was spent."""
        for texto in ("Not logged in · Please run /login", "Authentication error · x", "Something nobody foresaw", ""):
            with self.subTest(texto):
                correr = _claude(texto, 0, 0, error=True)
                with mock.patch.object(ia, "sesion", return_value=False):
                    d = self.malo(correr, activa=True)
                    d.correr(hasta_vaciar=True)
                t = d.cola.listar("tipo = 'decidir'")[0]
                self.assertEqual((len(correr.ordenes), t["estado"], t["intentos"]), (1, "espera_ia", 0))
                self.assertIn("sesión iniciada", t["motivo"])
                self.assertEqual(d.cola.gastado()["llamadas"], 0)
                self.tearDown(), self.doCleanups(), self.setUp()

    def test_una_falla_sin_tokens_dice_lo_que_dijo_claude(self):
        with mock.patch.object(ia, "sesion", return_value=True):
            d = self.malo(_claude("model not found", 0, 0, error=True), activa=True)
            d.correr(hasta_vaciar=True)
        self.assertIn("model not found", d.cola.listar("tipo = 'decidir'")[0]["motivo"])

    def test_la_sesion_la_dice_claude_y_si_no_contesta_no_se_supone(self):
        r = lambda x: lambda *a, **k: subprocess.CompletedProcess(a, 1, x, "")
        self.assertEqual([ia.sesion(r(x)) for x in ('{"loggedIn": false}', '{"loggedIn": true}', "error", "[]", "{}")], [False, True, None, None, None])

    def test_sin_claude_code_espera_y_no_cuenta_como_falla(self):
        d = self.malo(mock.Mock(side_effect=FileNotFoundError("claude")), activa=True)
        d.correr(hasta_vaciar=True)
        t = d.cola.listar("tipo = 'decidir'")[0]
        self.assertEqual((t["estado"], t["intentos"]), ("espera_ia", 0))
        self.assertIn("no está instalado", t["motivo"])

    def test_una_respuesta_rara_no_hace_nada(self):
        for mala in ({}, {"acciones": []}, {"acciones": [{"decision": "publicar_todo", "porque": "x"}]}, {"acciones": [{"decision": "mejorar_lector", "porque": "x"}]}):
            with self.assertRaises(ValueError):
                planes.validar_decision(mala)


class PerfilesTest(unittest.TestCase):
    def test_los_34_y_sus_9_perfiles(self):
        self.assertEqual(len(organigrama.AGENTES), 34)
        self.assertEqual(Counter(a.clase for a in organigrama.AGENTES), {"gestor": 1, "coordinador": 6, "especialista": 24, "auditor": 1, "publicador": 1, "mejora": 1})
        archivos = {p.stem: p.read_text() for p in (RAIZ / ".claude" / "agents").glob("*.md")}
        self.assertEqual(set(archivos), {a.perfil for a in organigrama.AGENTES})
        for a in organigrama.AGENTES:
            self.assertIn(f"\nname: {a.perfil}\n", archivos[a.perfil])
            self.assertIn(f"guardia.py\" {a.clase}\n", archivos[a.perfil])
            self.assertTrue(a.clase != "coordinador" or a.animal in archivos[a.perfil])

    def test_la_guardia(self):
        no = guardia.por_que_no
        cmd = lambda x: {"command": x}
        self.assertIsNone(no("gestor", "Bash", cmd("python -m rumbo_scraper.agentes estado")))
        self.assertIsNone(no("mejora", "Write", {"file_path": "rumbo_scraper/parsers/de_sitio/a_edu_bo.py"}))
        self.assertIsNone(no("mejora", "Write", {"file_path": "tests/test_de_sitio_a_edu_bo.py"}))
        for clase, herramienta, entrada in (
                ("publicador", "Bash", cmd("python -m rumbo_scraper.agentes aplicar BO-1")), ("gestor", "Bash", cmd("python -m rumbo_scraper.agentes ia prender")),
                ("gestor", "Bash", cmd("python -m rumbo_scraper.agentes aprobar BO-1")), ("especialista", "Bash", cmd("python -m rumbo_scraper.agentes estado; git push")),
                ("especialista", "Bash", cmd("git push origin main")), ("auditor", "Bash", cmd("psql $DATABASE_URL")), ("especialista", "Write", {"file_path": "data/paises/x.csv"}),
                ("especialista", "Write", {"file_path": "rumbo_scraper/parsers/../database/x.py"}), ("auditor", "Edit", {"file_path": "rumbo_scraper/agentes/auditoria.py"}),
                ("mejora", "Read", {"file_path": ".env"}), ("mejora", "Read", {"file_path": "/etc/passwd"}), ("mejora", "Write", {"file_path": "rumbo_scraper/parsers/titulo.py"}),
                ("mejora", "Edit", {"file_path": "agentes/config.json"}), ("gestor", "Edit", {"file_path": "agentes/config.json"}), ("otro", "Read", {"file_path": "README.md"})):
            self.assertIsNotNone(no(clase, herramienta, entrada), (clase, entrada))
        r = subprocess.run([sys.executable, str(RAIZ / "rumbo_scraper" / "agentes" / "guardia.py"), "auditor"], input="esto no es json", text=True, capture_output=True)
        self.assertEqual(r.returncode, 2)


class HuecosTest(Base):
    def test_lo_que_otra_sesion_ya_cargo_no_se_vuelve_a_hacer(self):
        raiz = repo(self.tmp / "repo", [("A", "Derecho", "grado"), ("A", "Medicina", "grado")], [("A", n, f"https://a.edu.bo/{n.lower()}") for n in ("Derecho", "Medicina")])
        (raiz / "data" / "correcciones" / "bolivia_a_paginas_oficiales.tsv").write_text(
            "oferta_id\tcarrera\tsede\tmodalidad\turl_oficial\ttitulo_cargado\tduracion_cargada\tmodalidad_segun_la_pagina\n"
            "1\tDerecho\tLa Paz\tpresencial\thttps://a.edu.bo/derecho\tAbogado\t5\tPresencial\n")
        g, fuentes = huecos("BO", raiz)
        self.assertEqual([p.programa for p in g], ["Medicina"])
        self.assertEqual(fuentes.sitio, {"A": "a.edu.bo"})

    def test_cada_oferta_es_de_un_solo_especialista(self):
        vistos = Counter(p.clave for pais in organigrama.PAISES for p in padron(pais))
        self.assertTrue(all(n == 1 for n in vistos.values()))

    def test_el_registro_del_estado_no_es_el_sitio_de_nadie(self):
        self.assertNotIn("cones.gov.py", set(huecos("PY")[1].sitio.values()))

    def test_ubicar_no_adivina(self):
        p = [{"clave": "d", "programa": "Derecho", "nivel": "grado"}]
        self.assertEqual(ubicar(p, ["https://a.edu.bo/derecho", "https://a.edu.bo/maestria-en-derecho"]), {"d": "https://a.edu.bo/derecho"})
        self.assertEqual(ubicar(p, ["https://a.edu.bo/derecho", "https://a.edu.bo/sede/derecho"]), {})


if __name__ == "__main__":
    unittest.main()
