"""The rounds: one country at a time, two measures, and a lead that tries things and has them undone when they do not help."""

import json
import shutil
import subprocess
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

from rumbo_scraper.agentes import argentina, ia, lectores, rondas, segunda
from rumbo_scraper.agentes import cola as c
from rumbo_scraper.agentes.descarga import Lector
from rumbo_scraper.agentes.huecos import padron
from rumbo_scraper.agentes.lectura import leer_oferta, valores
from tests.test_agentes import CARRERAS, RAIZ, Base, config, pagina, repo, sitio
from tests.test_agentes_argentina import institucion


class SegundaLecturaTest(unittest.TestCase):
    def test_la_modalidad_dicha_en_una_oracion(self):
        leida = lambda x, mas="": {o["campo"]: o["valor"] for o in self.leer(f"<p>{x}</p>{mas}", ("modalidad",))["observaciones"]}.get("modalidad")
        for texto, valor in (("La carrera se dicta de forma presencial.", "Presencial"), ("El programa se cursa en modalidad virtual, con encuentros.", "Virtual"),
                             ("Esta licenciatura se dicta de manera semipresencial", "Semipresencial")):
            self.assertEqual(leida(texto), valor, texto)
        for texto in ("La carrera se dicta de forma presencial o virtual.", "La carrera se dicta de forma no presencial.", "El curso de ingreso se dicta de forma virtual.", "La carrera se dicta de forma intensiva."):
            self.assertIsNone(leida(texto), texto)

    def test_las_paginas_guardadas_se_leen_igual(self):
        casos = lectores.casos(RAIZ / "tests" / "casos")
        self.assertGreaterEqual(len(casos), 8)
        self.assertEqual(lectores.repasar(casos), [])
        for x in casos:
            for campo, valor in x["esperado"].items():
                self.assertTrue(segunda.confirma(x["html"], campo, valor), (x["url"], campo))
            for campo in x["callados"]:
                self.assertEqual(segunda.que_pasa(x["html"], campo, x["programa"], x["nivel"])[0], segunda.NO_DICE, (x["url"], campo))

    def leer(self, cuerpo, campos=("duracion_anios",), programa="Derecho", nivel="grado", mas=None):
        url = "https://a.edu.bo/derecho"
        web = {url: f"<html><h1>{programa}</h1><main>{cuerpo}</main></html>", **(mas or {})}
        return leer_oferta({"clave": "BO:a:grado:x", "programa": programa, "nivel": nivel, "campos": list(campos), "url": url, "sitio": "a.edu.bo"}, Lector(5, 0, sitio(web)))

    def test_distingue_no_lo_dice_de_no_lo_entendimos(self):
        self.assertEqual(self.leer("<p>La mejor carrera. Fundada hace 30 años.</p>")["clases"], {"duracion_anios": "no_dice"})
        r = self.leer("<p>Duración estándar del cursado: 5 años</p>")
        self.assertEqual(r["clases"], {"duracion_anios": "no_leido"})
        self.assertIn("5 años", r["pistas"]["duracion_anios"])

    def test_lo_que_el_equipo_no_publica_no_se_lee_como_si_fuera_exacto(self):
        for texto in ("5 años con 5 meses", "4 años más Defensa de Trabajo Final de Grado", "8 semestres + Tutoría de Tesis"):
            r = self.leer(f"<p>Duración: {texto}</p>")
            self.assertEqual((r["observaciones"], r["clases"]), ([], {"duracion_anios": "no_publicable"}), texto)

    def test_busca_en_las_otras_paginas_de_la_carrera_y_en_ninguna_otra(self):
        enlaces = '<a href="/derecho/plan-de-estudios">Plan de estudios</a><a href="/medicina/plan-de-estudios">Plan de estudios</a><a href="/x.pdf">Perfil</a>'
        mas = {"https://a.edu.bo/derecho/plan-de-estudios": pagina("Derecho", "", "5 años"), "https://a.edu.bo/medicina/plan-de-estudios": pagina("Medicina", "", "6 años")}
        o = self.leer(enlaces, mas=mas)["observaciones"][0]
        self.assertEqual((o["valor"], o["url_oficial"]), (5.0, "https://a.edu.bo/derecho/plan-de-estudios"))


class LectorDeSitioTest(unittest.TestCase):
    BUENO = "import re\n\ndef leer(html, programa, nivel):\n    m = re.search(r'estándar del cursado: (\\d) años', html)\n    return {'duracion_anios': float(m[1]) if m else None}\n"

    def test_lo_que_un_lector_no_puede_hacer(self):
        self.assertIsNone(lectores.permitido(self.BUENO))
        for malo in ("import os\n", "from pathlib import Path\n", "import httpx\n", "from rumbo_scraper.database import supabase\n", "x = open('a')\n", "x = ().__class__\n",
                     "import re\nre.sys.exit()\n", "x = eval('1')\n", "from . import x\n", "import bs4\nbs4.builder.importlib\n"):
            self.assertIsNotNone(lectores.permitido(malo + self.BUENO), malo)
        self.assertIsNotNone(lectores.permitido("x = 1\n"))

    def test_vale_solo_en_su_sitio_y_si_se_rompe_no_molesta(self):
        html = "<html><h1>Derecho</h1><p>Duración estándar del cursado: 5 años</p></html>"
        with tempfile.TemporaryDirectory() as tmp:
            self.addCleanup(lectores.usar, c.CARPETA)
            lectores.usar(Path(tmp))
            lectores.instalado("a.edu.bo").parent.mkdir()
            lectores.instalado("a.edu.bo").write_text(self.BUENO)
            self.assertEqual(valores(html, "Derecho", "grado", "a.edu.bo")["duracion_anios"], 5.0)
            self.assertIsNone(valores(html, "Derecho", "grado", "b.edu.bo")["duracion_anios"])
            lectores.instalado("a.edu.bo").write_text("def leer(html, programa, nivel):\n    raise ValueError\n")
            self.assertIsNone(valores(html, "Derecho", "grado", "a.edu.bo")["duracion_anios"])


class Rondas(Base):
    """Bolivia's programmes with duration missing, on made-up sites, and Argentina's if asked."""

    def setUp(self):
        super().setUp()
        self.addCleanup(lectores.usar, c.CARPETA)

    def armar(self, decir, sitios=8, por_sitio=8, argentinas=0, raiz=None, paises=("AR", "BO"), umbrales=None, **k):
        programas, paginas, web = [], [], {}
        for s in range(sitios):
            for i in range(por_sitio):
                n = f"{CARRERAS[i % 6]} {chr(65 + i // 6)}x"
                url = f"https://u{s}.edu.bo/{n.lower().replace(' ', '-').replace('í', 'i')}"
                programas.append((f"U{s}", n, "grado"))
                paginas.append((f"U{s}", n, url))
                web[url] = decir(s, i, n)
        self.pedidos = []
        cfg = config(**k.pop("cambios", {}))
        cfg["paises"] = list(paises)
        cfg["rondas"] = {**cfg["rondas"], "activas": True, "paginas": 24, "umbrales": {**cfg["rondas"]["umbrales"], **(umbrales or {})}}
        self.web = web
        if argentinas:
            instituciones = []
            for s in range(argentinas):
                suyas = [(n, f"https://ar{s}.edu.ar/{n.lower().replace('í', 'i')}") for n in CARRERAS]
                instituciones.append(institucion(f"Universidad {s}", f"AR{s}", f"https://ar{s}.edu.ar", [(n, "Grado", None, None, [u]) for n, u in suyas]))
                web |= {u: pagina(n, f"Licenciado en {n}", "5 años") for n, u in suyas}
            argentina.escribir(instituciones, argentina.ruta(self.tmp / "agentes"))
        d = self.circuito(sitio(web, pedidos=self.pedidos), programas, paginas, cfg=cfg, **k)
        if raiz:
            shutil.copytree(d.raiz, raiz, dirs_exist_ok=True)
            d.raiz = raiz
        return d

    bien = staticmethod(lambda s, i, n: pagina(n, f"Licenciado en {n}", "5 años", "Presencial"))

    def estados(self, d, pais):
        return [(r["tipo"], r["estado"]) for r in reversed(rondas.historia(d.cola, pais))]


class UnPaisPorVezTest(Rondas):
    def test_argentina_primero_y_el_siguiente_recien_cuando_pasa(self):
        d = self.armar(self.bien, argentinas=8)
        d.correr(hasta_vaciar=True)
        lecturas = [p for p in self.pedidos if "robots" not in p and "sitemap" not in p]
        primera_bo = next(i for i, p in enumerate(lecturas) if ".edu.bo" in p)
        # Argentina's first round was read and audited whole before any page of Bolivia was asked.
        self.assertEqual(len(set(lecturas[:primera_bo])), 24)
        self.assertEqual(self.estados(d, "AR")[0], ("nueva", "aprobada"))
        self.assertEqual(self.estados(d, "BO")[0], ("nueva", "aprobada"))
        r = rondas.historia(d.cola, "AR")[-1]
        self.assertEqual((r["medido"]["correccion"], r["medido"]["rendimiento"], r["medido"]["paginas_utiles"]), (100.0, 100.0, 100.0))
        # Then both ran in full, and nothing was read twice (once to read it, once to audit it).
        self.assertEqual(Counter(f["pais"] for f in d.staging.db.execute("select distinct pais, clave from observaciones")), {"AR": 48, "BO": 64})
        self.assertEqual(set(Counter(lecturas).values()), {2})
        self.assertIsNone(rondas.en_turno(d.cola, d.cfg, d.version))

    def test_una_ronda_toca_muchos_sitios_y_pocas_paginas_de_cada_uno(self):
        d = self.armar(lambda s, i, n: pagina(n), paises=("BO",), cambios={"freno": {"lecturas_sin_dato": 99}})
        d.reponer()
        n = Counter(t["dominio"] for t in d.cola.listar("tipo = 'leer'"))
        self.assertEqual((len(n), max(n.values())), (8, 3))

    def test_bajo_el_umbral_para_dice_por_que_y_no_insiste(self):
        d = self.armar(lambda s, i, n: pagina(n, f"Licenciado en {n}").replace("</main>", "<p>Duración estándar del cursado: 5 años</p></main>"), argentinas=2, paises=("BO", "AR"))
        d.correr(hasta_vaciar=True)
        self.assertEqual(self.estados(d, "BO"), [("nueva", "no_llega")])
        r = rondas.ultima(d.cola, "BO")
        self.assertEqual((r["medido"]["correccion"], r["medido"]["rendimiento"]), (100.0, 50.0))
        self.assertEqual((r["causas"][0]["clase"], r["causas"][0]["casos"]), ("no_leido", 24))
        self.assertIn("5 años", r["causas"][0]["ejemplos"][0]["pista"])
        self.assertEqual(self.estados(d, "AR"), [])   # the next one does not start
        self.assertFalse([p for p in self.pedidos if ".edu.ar" in p])
        antes = len(self.pedidos)
        d.correr(hasta_vaciar=True)
        self.assertEqual(len(self.pedidos), antes)
        texto = rondas.informe(d.cola, d.cfg, d.carpeta)
        for parte in ("EN TURNO: Bolivia, ronda 1 (no llega)", "rendimiento 50.0% (hace falta 80%)", "La página lo dice y el lector no lo entendió", "https://u", "espera su turno"):
            self.assertIn(parte, texto)

    def test_una_pagina_que_no_lo_dice_no_es_culpa_del_lector(self):
        # Half of the pages say nothing: they are counted apart, and the country passes on what the others say.
        d = self.armar(lambda s, i, n: self.bien(s, i, n) if s % 2 else pagina(n), paises=("BO",))
        d.correr(hasta_vaciar=True)
        m = next(r for r in reversed(rondas.historia(d.cola, "BO")) if r["estado"] == "aprobada")["medido"]
        self.assertEqual(m["rendimiento"], 100.0)
        self.assertGreater(m["no_dice"], 0)
        # And the sites that gave nothing were left alone after a few reads.
        leidas = Counter(p.split("/")[2] for p in set(self.pedidos) if "robots" not in p and "sitemap" not in p)
        self.assertTrue(all(leidas[f"u{s}.edu.bo"] <= 6 for s in (0, 2, 4, 6)), leidas)

    def test_un_sitio_caido_gasta_una_sola_tarea(self):
        d = self.armar(lambda s, i, n: 500 if s == 0 else self.bien(s, i, n), paises=("BO",))
        d.correr(hasta_vaciar=True)
        self.assertEqual(sum("//u0." in p and "robots" not in p and "sitemap" not in p for p in self.pedidos), 3)
        self.assertEqual(len(d.cola.listar("dominio = 'u0.edu.bo' and estado = 'fallida'")), 1)

    def test_un_pais_sin_huecos_solo_se_controla(self):
        d = self.armar(self.bien, paises=("BO",))
        ruta = d.raiz / "data" / "paises" / "bolivia" / "programas.csv"
        filas = ruta.read_text().replace(",grado,,,,", ",grado,Licenciado en lo suyo,5.0,Presencial,")
        ruta.write_text(filas)
        self.assertFalse([p for p in padron("BO", d.raiz) if p.faltan])
        d.correr(hasta_vaciar=True)
        r = rondas.ultima(d.cola, "BO")
        self.assertEqual(r["estado"], "sin_huecos")
        self.assertEqual((r["medido"]["revisadas"], r["medido"]["cambiadas"]), (60, 20))   # the register's degree is not the page's
        self.assertEqual(d.staging.db.execute("select count(*) from observaciones").fetchone()[0], 0)

    def test_la_vuelta_siguiente_nota_lo_que_cambio(self):
        d = self.armar(self.bien, paises=("BO",))
        d.correr(hasta_vaciar=True)
        self.assertIsNone(rondas.en_turno(d.cola, d.cfg, d.version))
        d.cola.db.execute("update rondas set cerrada = cerrada - 86400 * 20")
        d.correr(hasta_vaciar=True)
        self.assertEqual(self.estados(d, "BO")[-1], ("revision", "aprobada"))
        d.cola.db.execute("update rondas set cerrada = cerrada - 86400 * 20")
        for u in self.web:
            self.web[u] = self.web[u].replace("5 años", "4 años") if isinstance(self.web[u], str) else self.web[u]
        d.correr(hasta_vaciar=True)
        r = rondas.ultima(d.cola, "BO")
        self.assertEqual((r["tipo"], r["estado"]), ("revision", "no_llega"))
        self.assertIn("se leen distinto", r["nota"])

    def test_lo_que_dejaron_los_seis_a_la_vez_se_guarda(self):
        d = self.armar(self.bien, paises=("BO",))
        d.cola.agregar("leer:UY:x", "leer", "UY-GRA", "UY", {"clave": "UY:x"}, dominio="x.edu.uy")
        d.cola.agregar("decidir:viejo", "decidir", "GES", "UY", {}, estado=c.ESPERA_IA)
        d.correr(hasta_vaciar=True)
        self.assertEqual({t["clave"]: t["estado"] for t in d.cola.listar("pais = 'UY'")}, {"leer:UY:x": c.GUARDADA, "decidir:viejo": c.HECHA})

    def test_un_cambio_de_codigo_que_rompe_una_pagina_guardada_quita_el_pase(self):
        d = self.armar(self.bien, paises=("BO",))
        d.correr(hasta_vaciar=True)
        caso = next((d.carpeta / "casos" / "BO").glob("*-leido-*.json"))
        x = json.loads(caso.read_text())
        caso.write_text(json.dumps({**x, "esperado": {"duracion_anios": 9.0}}))
        d.cola.ajuste("version", "otra")
        self.assertEqual(rondas.cambio_el_codigo(d.cola, d.cfg, d.carpeta), 1)
        self.assertEqual(rondas.ultima(d.cola, "BO")["estado"], "persona")
        self.assertIn(x["url"], rondas.informe(d.cola, d.cfg, d.carpeta))


class LiderTest(Rondas):
    """The lead and the cheap model, played by the test; everything else is the real thing."""

    RARA = staticmethod(lambda s, i, n: pagina(n, f"Licenciado en {n}").replace("</main>", "<p>Duración estándar del cursado: 5 años</p></main>") if s < 6 else pagina(n, f"Licenciado en {n}", "5 años"))

    def correr_con(self, decisiones, lector=None, por_sitio=8, **k):
        self.llamadas = []

        def claude(orden, **kw):
            perfil = orden[orden.index("--agent") + 1]
            self.llamadas.append((perfil, orden[2], orden[orden.index("--tools") + 1]))
            if perfil == "gestor-maestro":
                dicho = decisiones(json.loads(orden[2][orden[2].index("\n{") + 1:]))
            else:
                taller, slug = Path(kw["cwd"]), next(l for l in orden[2].splitlines() if l.startswith("Escribí solo")).split("/")[3].split(".py")[0]
                (taller / "rumbo_scraper" / "parsers" / "de_sitio").mkdir(parents=True, exist_ok=True)
                (taller / "rumbo_scraper" / "parsers" / "de_sitio" / f"{slug}.py").write_text(lector)
                (taller / "tests" / f"test_de_sitio_{slug}.py").write_text(
                    f"import unittest\nfrom rumbo_scraper.parsers.de_sitio.{slug} import leer\n\n\nclass T(unittest.TestCase):\n    def test_lee(self):\n        self.assertIsNone(leer('', 'x', 'grado').get('duracion_anios'))\n")
                dicho = {"que_lee": "la duración estándar del cursado"}
            return subprocess.CompletedProcess(orden, 0, json.dumps({"is_error": False, "result": json.dumps(dicho), "usage": {"input_tokens": 1000, "output_tokens": 100}}), "")

        # A repository of its own, with the code and one test: the whole suite inside the suite would never end.
        raiz = self.tmp / "git"
        shutil.copytree(RAIZ / "rumbo_scraper", raiz / "rumbo_scraper", ignore=shutil.ignore_patterns("__pycache__", "paises"))
        (raiz / ".gitignore").write_text("__pycache__/\n")
        (raiz / "tests").mkdir()
        (raiz / "tests" / "test_ya_fallaba.py").write_text("import unittest\nclass V(unittest.TestCase):\n    def test_viejo(self):\n        self.fail()\n")
        d = self.armar(self.RARA, por_sitio=por_sitio, raiz=raiz, paises=("BO",), correr_ia=claude, cambios={"reserva": {"dias": 0}, "ia": {"activa": True, "adoptar_lectores": True, "llamadas_por_dia": {"capaz": 20, "barato": 40}, **k}})
        git = lambda *a: subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@x", *a], cwd=raiz, check=True, capture_output=True)
        git("init", "-q"), git("add", "-A"), git("commit", "-qm", "x")
        d.correr(hasta_vaciar=True)
        return d

    def sin_sesion(self, paises):
        claude = lambda orden, **k: subprocess.CompletedProcess(orden, 1, json.dumps({"is_error": True, "result": "algo que nadie previó", "usage": {"input_tokens": 0, "output_tokens": 0}}), "")
        with mock.patch.object(ia, "sesion", return_value=False):
            d = self.armar(self.RARA, paises=paises, argentinas=8 if "AR" in paises else 0, correr_ia=claude, cambios={"reserva": {"dias": 0}, "ia": {"activa": True}})
            d.correr(hasta_vaciar=True)
        return d

    def test_sin_sesion_el_pais_espera_al_lider_y_el_siguiente_sigue(self):
        d = self.sin_sesion(("BO", "AR"))
        self.assertEqual(rondas.ultima(d.cola, "BO")["estado"], "no_llega")
        self.assertIn(("nueva", "aprobada"), self.estados(d, "AR"))
        self.assertIn("espera al líder: Claude Code no tiene la sesión iniciada", rondas.informe(d.cola, d.cfg, d.carpeta))
        d.cola.ajuste("sin_cuota_hasta", 0)   # (the pause ended)
        self.assertEqual(rondas.en_turno(d.cola, d.cfg, d.version), "BO")
        self.assertEqual(d._tomar("ia")["tipo"], "decidir")

    def test_lo_que_quedo_en_una_persona_por_la_sesion_vuelve_al_lider(self):
        d = self.sin_sesion(("BO",))
        r = rondas.ultima(d.cola, "BO")
        d.cola.db.execute("update tareas set estado = 'fallida', intentos = 2 where clave = ?", (f"decidir:ronda:{r['id']}",))
        dejar = lambda nota: d.cola.db.execute("update rondas set estado = 'persona', nota = ? where id = ?", (nota, r["id"]))
        dejar("3 rondas seguidas sin mejorar")
        self.assertEqual(rondas.destrabar(d.cola, d.cfg), [])
        self.assertIn("espera 3 rondas seguidas sin mejorar. Con `seguir BO`", rondas.informe(d.cola, d.cfg, d.carpeta))
        dejar("el líder no dio una decisión válida: RuntimeError: Claude Code falló: x")
        self.assertEqual((rondas.destrabar(d.cola, d.cfg), rondas.destrabar(d.cola, d.cfg)), (["BO"], []))
        self.assertEqual((rondas.ultima(d.cola, "BO")["estado"], d.cola.listar("tipo = 'decidir'")[0]["estado"]), ("no_llega", "espera_ia"))

    BUENO = "import re\n\n\ndef leer(html, programa, nivel):\n    m = re.search(r'est[áa]ndar del cursado: (\\d) años', html)\n    return {'duracion_anios': float(m[1]) if m else None}\n"

    @staticmethod
    def pedir_lectores(x):
        sitios = [s for g in x["causas"] if g["causa"].startswith("La página lo dice") for s in g["sitios"]]
        return {"acciones": [{"decision": "mejorar_lector", "sitio": s, "porque": "repite una forma que no entendemos"} for s in sitios[:4]] or [{"decision": "repetir_ronda", "porque": "nada que arreglar"}]}

    def test_el_circuito_se_cierra_solo(self):
        d = self.correr_con(self.pedir_lectores, self.BUENO)
        estados = self.estados(d, "BO")
        self.assertEqual(estados[0], ("nueva", "no_llega"))
        self.assertEqual(estados[1][0], "misma")          # first the same pages, to compare like with like
        self.assertIn(("nueva", "aprobada"), estados)      # and it only passes on new ones
        self.assertGreaterEqual({f["estado"] for f in d.cola.db.execute("select estado from lectores")}, {"adoptado"})
        self.assertIn("mejoró: el lector se queda", {f["resultado"] for f in d.cola.db.execute("select resultado from intentos")})
        # The lead reads a page whatever was read, and has no tools; who writes has no network and no shell.
        self.assertTrue(all(len(p) < 9000 for perfil, p, _ in self.llamadas if perfil == "gestor-maestro"))
        self.assertEqual({perfil: h for perfil, _, h in self.llamadas}, {"gestor-maestro": "", "mejora-continua": "Read,Grep,Glob,Edit,Write"})
        datos = d.staging.db.execute("select count(*) from observaciones where campo = 'duracion_anios'").fetchone()[0]
        self.assertGreater(datos, 16)

    def test_apagada_la_adopcion_queda_para_una_persona(self):
        d = self.correr_con(self.pedir_lectores, self.BUENO, adoptar_lectores=False)
        self.assertEqual({f["estado"] for f in d.cola.db.execute("select estado from lectores")}, {"propuesto"})
        self.assertFalse((d.carpeta / "lectores").exists())

    def test_un_lector_que_miente_no_pasa_y_uno_prohibido_tampoco(self):
        for lector, dice in ((self.BUENO.replace("float(m[1])", "4.0"), "no lee ninguno"), ("import os\n" + self.BUENO, "importa os"),
                             (self.BUENO.replace("if m else None", "if m else 3.0"), "su prueba falla")):
            with self.subTest(dice=dice):
                d = self.correr_con(lambda x: {"acciones": self.pedir_lectores(x)["acciones"][:1]}, lector)
                fallidas = d.cola.listar("tipo = 'lector' and motivo is not null")
                motivos, instalados = [t["motivo"] for t in fallidas], list(d.carpeta.glob("lectores/*.py"))
                d.cola.cerrar()
                for x in list(self.tmp.iterdir()):
                    shutil.rmtree(x)
                self.assertTrue(motivos and dice in motivos[0], motivos)
                self.assertFalse(instalados)

    def test_lo_que_no_mejora_se_deshace_y_no_se_repite(self):
        d = self.armar(self.RARA, paises=("BO",))
        medido = {"correccion": 90.0, "rendimiento": 50.0, "paginas_utiles": 100.0, "muestra": 30, "planes": ["p"]}
        id_ = rondas._anotar(d.cola, "BO", "nueva", "p", "no_llega", "v1", medido)
        lectores.instalado("u0.edu.bo").parent.mkdir(parents=True)
        lectores.instalado("u0.edu.bo").write_text(self.BUENO)
        d.cola.db.execute("insert into lectores values ('u0.edu.bo', 'BO', 'a_prueba', ?, 'x', '', 0)", (id_,))
        d.cola.db.execute("insert into intentos (ronda_id, pais, decision, sitio, porque, momento) values (?, 'BO', 'mejorar_lector', 'u0.edu.bo', 'x', 0)", (id_,))
        # Yield up, correctness down: it is not an improvement.
        rondas._resolver(d.cola, "BO", rondas.ultima(d.cola, "BO"), {**medido, "correccion": 80.0, "rendimiento": 90.0}, {"id": id_ + 1}, d.carpeta)
        self.assertFalse(lectores.instalado("u0.edu.bo").exists())
        self.assertEqual(d.cola.db.execute("select estado from lectores").fetchone()[0], "deshecho")
        with self.assertRaisesRegex(ValueError, "ya se probó"):
            rondas.validar(d.cola, "BO", {"acciones": [{"decision": "mejorar_lector", "sitio": "u0.edu.bo", "porque": "otra vez"}]})

    def test_el_que_espera_a_una_persona_no_frena_a_los_demas(self):
        d = self.armar(self.RARA, paises=("BO", "UY"))
        rondas._anotar(d.cola, "BO", "nueva", "p", "persona", d.version, nota="x")
        self.assertEqual(rondas.en_turno(d.cola, d.cfg, d.version), "UY")
        self.assertEqual(rondas.completos(d.cola, d.cfg), [])
        self.assertEqual(rondas.en_turno(d.cola, d.cfg, "otra"), "BO")

    def test_tres_rondas_sin_mejorar_y_pregunta(self):
        d = self.correr_con(lambda x: {"acciones": [{"decision": "repetir_ronda", "porque": "a ver"}]}, por_sitio=18)
        self.assertEqual(self.estados(d, "BO")[-1][1], "persona")
        self.assertLessEqual(len(self.llamadas), 4)

    def test_lo_que_el_lider_no_puede(self):
        d = self.armar(self.RARA, paises=("BO",))
        for a in ({"decision": "aprobar_pais", "porque": "x"}, {"decision": "cambiar_umbral", "sitio": "a.edu.bo", "porque": "x"}, {"decision": "descartar_fuente", "porque": "x"},
                  {"decision": "descartar_fuente", "sitio": "a.edu.bo; rm", "porque": "x"}, {"decision": "elegir_paginas", "sitio": "a.edu.bo", "porque": "x"}, {"decision": "repetir_ronda"}):
            with self.assertRaises(ValueError):
                rondas.validar(d.cola, "BO", {"acciones": [a]})


if __name__ == "__main__":
    unittest.main()
