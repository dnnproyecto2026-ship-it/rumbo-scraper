"""Argentina in the queue: its register, its turn before the others, and nobody's work done twice."""

import csv
import json
import os
import subprocess
import tempfile
import time
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

from rumbo_scraper.agentes import argentina
from rumbo_scraper.agentes import cola as c
from rumbo_scraper.agentes.auditoria import auditar
from rumbo_scraper.agentes.descarga import Lector, NoEsta
from rumbo_scraper.agentes.huecos import es_suyo, huecos, reservados
from rumbo_scraper.agentes.lectura import leer_oferta
from tests.test_agentes import CARRERAS, Base, COLUMNAS, config, pagina, repo, sitio


def institucion(nombre, sigla, web, carreras=(), posgrados=(), tipo="universidad"):
    """An entry of the exported catalogue. ``carreras``: (name, level, degree, years, [pages])."""
    return {"datos": {
        "universidades": [{"nombre_oficial": nombre, "nombre_corto": sigla, "sitio_web": web, "tipo_institucion": tipo}],
        "carreras": [{"nombre_carrera": n, "nivel": v, "titulo_otorgado": t, "duracion_anios": d, "descripcion_breve": None} for n, v, t, d, _ in carreras],
        "ofertas": [{"carrera_nombre": n, "url_oficial": u, "modalidad": None} for n, _, _, _, us in carreras for u in us],
        "posgrados": [{"nombre_programa": n, "tipo_posgrado": "Maestría", "titulo_otorgado": None, "duracion_meses": None, "modalidad": None, "url_oficial": u} for n, u in posgrados]}}


class PadronTest(Base):
    def padron(self, *instituciones):
        argentina.escribir(list(instituciones), argentina.ruta(self.tmp / "agentes"))
        return repo(self.tmp / "repo", [], []) if not (self.tmp / "repo").exists() else self.tmp / "repo"

    def huecos(self, raiz, **k):
        g, fuentes = huecos("AR", raiz, self.tmp / "agentes", **k)
        return {p.programa: p for p in g}, fuentes

    def test_deja_afuera_lo_que_rumboi_no_publica(self):
        g, _ = self.huecos(self.padron(institucion("Universidad Uno", "UNO", "https://uno.edu.ar", [
            ("Derecho", "Grado", None, None, ["https://uno.edu.ar/derecho"]), ("Licenciatura en Gestión - Ciclo de Complementación Curricular", "Grado", None, None, []),
            ("Medicina", "Grado", "Médico", 6, []), ("Maestría en Economía", "Grado", None, None, [])])))
        self.assertEqual(set(g), {"Derecho", "Medicina", "Maestría en Economía"})
        self.assertEqual((g["Derecho"].agente, g["Maestría en Economía"].agente, g["Medicina"].faltan), ("AR-GRA", "AR-POS", ["modalidad"]))

    def test_cada_institucion_con_su_especialista_y_su_sitio(self):
        g, fuentes = self.huecos(self.padron(
            institucion("Instituto Doce", "ISFD12", "https://isfd12-bue.infd.edu.ar/sitio", [("Profesorado de Historia", "Grado", None, None, [])], tipo="instituto_terciario"),
            institucion("Universidad Uno", "UNO", "www.uno.edu.ar", [("Derecho", "Grado", None, None, ["https://otra.edu.ar/derecho"])])))
        self.assertEqual(g["Profesorado de Historia"].agente, "AR-TER")
        self.assertEqual(fuentes.sitio_de("Instituto Doce"), "isfd12-bue.infd.edu.ar")
        self.assertEqual(fuentes.sitio_de("Universidad Uno", "https://fce.uno.edu.ar/x"), "uno.edu.ar")
        self.assertEqual(fuentes.sitio_de("Universidad Uno", "https://isfd12-bue.infd.edu.ar/x"), "")
        self.assertEqual(fuentes.sitio_de("Universidad Uno", "https://otra.edu.ar/derecho"), "")
        self.assertTrue(es_suyo("https://isfd12-bue.infd.edu.ar/a", "isfd12-bue.infd.edu.ar"))
        self.assertFalse(es_suyo("https://isfd99-bue.infd.edu.ar/a", "isfd12-bue.infd.edu.ar"))

    def test_los_posgrados_con_pagina_son_de_la_linea_mientras_corra(self):
        raiz = self.padron(institucion("Universidad Uno", "UNO", "https://uno.edu.ar", posgrados=[("Maestría en Salud", "https://uno.edu.ar/salud"), ("Maestría en Arte", "")]))
        self.assertEqual(set(self.huecos(raiz)[0]), {"Maestría en Arte"})
        self.assertEqual(set(self.huecos(raiz, linea_de_posgrados=False)[0]), {"Maestría en Arte", "Maestría en Salud"})
        cfg, operador = config(argentina={"operador": str(self.tmp / "operador")}), self.tmp / "operador" / "maquina_fija"
        operador.mkdir(parents=True)
        self.assertFalse(argentina.linea_activa(cfg, "pos_datos"))
        (operador / "turno_pos_datos").touch()
        self.assertTrue(argentina.linea_activa(cfg, "pos_datos"))
        self.assertFalse(argentina.linea_activa(cfg, "pos_datos", time.time() + 3 * 86400))
        self.assertTrue(argentina.linea_activa(config(), "pos_datos"))   # not knowing counts as running

    def test_lo_que_ya_esta_en_las_listas_no_se_lee_y_lo_borrado_no_vuelve(self):
        raiz = self.padron(institucion("Universidad Uno", "UNO", "https://uno.edu.ar", [(n, "Grado", None, None, [f"https://uno.edu.ar/{i}"]) for i, n in enumerate(("Derecho", "Medicina"))]))
        (raiz / "data" / "correcciones" / "titulos_borrados.tsv").write_text("# id\tinstitución\n1\tUniversidad Uno\tDerecho\tBachiller en Derecho\tes el intermedio\n")
        # A list another session pushed to main after this copy was made.
        otras = self.tmp / "agentes" / "main" / "data" / "correcciones"
        otras.mkdir(parents=True)
        (otras / "grado_duraciones_paginas_universidades.tsv").write_text("# institución (slug)\tcarrera\nuno\tMedicina\t6.0\thttps://uno.edu.ar/1\n")
        g, _ = self.huecos(raiz)
        self.assertNotIn("duracion_anios", g["Medicina"].faltan)
        self.assertIn("duracion_anios", g["Derecho"].faltan)
        self.assertEqual(g["Derecho"].borrados, ["bachiller en derecho"])
        datos = {"clave": "AR:uno:grado:derecho", "codigo": "Universidad Uno", "programa": "Derecho", "nivel": "grado", "campos": ["titulo"], "url": "https://uno.edu.ar/0",
                 "sitio": "uno.edu.ar", "borrados": g["Derecho"].borrados}
        web = sitio({"https://uno.edu.ar/0": pagina("Derecho", "Bachiller en Derecho")})
        t = {"id": "t", "agente": "AR-GRA", "pais": "AR", "datos": datos, "resultado": leer_oferta(datos, Lector(5, 0, web))}
        self.assertEqual(auditar(t, Lector(5, 0, web), {})[1][0]["motivos"], ["una persona ya borró ese título de esta carrera"])

    def test_una_pagina_de_varias_carreras_es_una_lista(self):
        g, _ = self.huecos(self.padron(institucion("Universidad Uno", "UNO", "https://uno.edu.ar", [(n, "Grado", None, None, ["https://uno.edu.ar/oferta"]) for n in CARRERAS])))
        self.assertEqual({p.url for p in g.values()}, {""})

    def test_un_plan_se_reparte_entre_muchos_sitios(self):
        from rumbo_scraper.agentes import planes
        g, _ = huecos("AR", self.padron(*(institucion(f"Universidad {i}", f"U{i}", f"https://u{i}.edu.ar", [(f"{n} {i}", "Grado", None, None, [f"https://u{i}.edu.ar/{j}"])
                                                                                                          for j, n in enumerate(CARRERAS)]) for i in range(10))), self.tmp / "agentes")
        self.assertEqual(len({p.codigo for p in planes.repartir(g, 10)}), 10)

    def test_la_pagina_de_un_ciclo_no_es_la_de_la_carrera(self):
        datos = {"clave": "AR:uno:grado:x", "programa": "Licenciatura en Gestión Ambiental", "nivel": "grado", "campos": ["duracion_anios"], "url": "https://uno.edu.ar/0", "sitio": "uno.edu.ar"}
        for titulo, motivo in (("Licenciatura en Gestión Ambiental - Ciclo de Licenciatura", "ciclo"), ("Oferta académica", "propia")):
            with self.assertRaisesRegex(NoEsta, motivo):
                leer_oferta(datos, Lector(5, 0, sitio({"https://uno.edu.ar/0": pagina(titulo, "", "2 años") + "<p>Licenciatura en Gestión Ambiental</p>"})))

    def test_copia_el_padron_de_la_base_y_si_no_contesta_del_catalogo(self):
        tablas = {"universidades": [{"id": "u", "nombre_oficial": "Universidad Uno", "nombre_corto": "UNO", "sitio_web": "https://uno.edu.ar"}],
                  "carreras": [{"id": "x", "universidad_id": "u", "nombre_carrera": "Derecho", "nivel": "Grado", "titulo_otorgado": None, "duracion_anios": 5.0, "descripcion_breve": None}],
                  "ofertas_academicas": [{"id": 1, "carrera_id": "x", "url_oficial": "https://uno.edu.ar/derecho", "modalidad": "Presencial"}, {"id": 2, "carrera_id": "otra", "url_oficial": "z", "modalidad": None}],
                  "posgrados": [{"id": "p", "universidad_id": "u", "nombre_programa": "Doctorado en Derecho", "tipo_posgrado": "Doctorado", "titulo_otorgado": None, "duracion_meses": 48,
                                 "modalidad": None, "url_oficial": None}]}
        f = argentina.filas(argentina.de_la_base(lambda tabla, _: tablas[tabla]))
        self.assertEqual([(x["programa"], x["nivel"], x["titulo"], x["duracion_anios"], x["modalidad"], x["fuente_url"]) for x in f],
                         [("Derecho", "grado", "", "5.0", "Presencial", "https://uno.edu.ar/derecho"), ("Doctorado en Derecho", "doctorado", "", "4", "", "")])
        operador = self.tmp / "operador"
        (operador / "data").mkdir(parents=True)
        with self.assertRaises(RuntimeError):
            argentina.actualizar(operador, self.tmp / "agentes")
        (operador / "data" / "catalogo_depurado.json").write_text(json.dumps({"universidades": [institucion("Universidad Uno", "UNO", "", [("Derecho", "Grado", None, None, [])])]}))
        (operador / ".env").write_text("SUPABASE_URL=http://127.0.0.1:9\nSUPABASE_SECRET_KEY=clave-de-mentira\n")
        dicho = argentina.actualizar(operador, self.tmp / "agentes")
        self.assertIn("1 programas, del catálogo exportado", dicho)
        self.assertNotIn("127.0.0.1", dicho)


class ReservaTest(unittest.TestCase):
    def test_solo_lo_que_se_agrego_estos_dias_y_no_un_traspaso(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            (raiz / "data").mkdir()

            def commit(mensaje, hace_dias=0):
                fecha = f"{int(time.time() - hace_dias * 86400)} +0000"
                for x in (["init", "-q"], ["add", "-A"], ["-c", "user.name=x", "-c", "user.email=x@x", "commit", "-qm", mensaje]):
                    subprocess.run(["git", *x], cwd=raiz, check=True, capture_output=True, env={**os.environ, "GIT_AUTHOR_DATE": fecha, "GIT_COMMITTER_DATE": fecha})

            lista = raiz / "data" / "lista.tsv"
            lista.write_text("1\thttps://vieja.edu.ar/x\n")
            commit("vieja", 10)
            lista.write_text("1\thttps://vieja.edu.ar/x\n2\thttps://nueva.edu.ar/x\n")
            commit("nueva")
            for i in range(50):
                (raiz / "data" / f"t{i}.tsv").write_text(f"https://traspaso{i}.edu.ar/x\n")
            commit("traspaso")
            self.assertEqual(set(reservados(raiz)), {"nueva.edu.ar"})


class TurnosTest(Base):
    """The six at once, on made-up sites that take a while to answer."""

    def armar(self, argentinas=36, otras=24, **cambios):
        unis = [(f"Universidad {i}", f"https://ar{i}.edu.ar") for i in range(6)]
        web, instituciones = {}, []
        for i, (uni, base) in enumerate(unis):
            suyas = [f"{CARRERAS[j % 6]} {chr(65 + j // 6)}x" for j in range(i, argentinas, 6)]
            instituciones.append(institucion(uni, f"AR{i}", base, [(n, "Grado", None, None, [f"{base}/{j}"]) for j, n in enumerate(suyas)]))
            web |= {f"{base}/{j}": pagina(n, f"Licenciado en {n}", "5 años", "Presencial") for j, n in enumerate(suyas)}
        bolivianas = [("ABCDEF"[j % 6], f"{CARRERAS[j % 6]} {chr(65 + j // 6)}x") for j in range(otras)]
        paginas = [(u, n, f"https://{u.lower()}.edu.bo/{j}") for j, (u, n) in enumerate(bolivianas)]
        web |= {u: pagina(n, f"Licenciado en {n}", "5 años", "Presencial") for _, n, u in paginas}
        # Peru, with the same shape as Bolivia's.
        d = self.circuito(sitio(web, pedidos=(pedidos := []), demora=0.03), [(u, n, "grado") for u, n in bolivianas], paginas, cfg=config(**cambios))
        peru = d.raiz / "data" / "paises" / "peru"
        peru.mkdir()
        with (peru / "programas.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, [*COLUMNAS, "fuente_url"], restval="")
            w.writeheader()
            for j, n in enumerate(CARRERAS * 2):
                url = f"https://pe{j % 4}.edu.pe/{j}"
                w.writerow({"pais": "PER", "codigo_universidad": f"P{j % 4}", "universidad": f"Universidad P{j % 4}", "programa": f"{n} {j}", "nivel": "grado", "fuente_url": url})
                web[url] = pagina(f"{n} {j}", f"Licenciado en {n} {j}", "5 años", "Presencial")
        if argentinas:
            argentina.escribir(instituciones, argentina.ruta(d.carpeta))
        return d, pedidos

    def test_argentina_primero_los_demas_a_la_vez_y_nada_dos_veces(self):
        d, pedidos = self.armar()
        tomas, tomar = [], d._tomar

        def mirar(clase, ocupan=()):
            t = tomar(clase, ocupan)
            if t and clase == "lectores":
                tomas.append((t["pais"], t["id"], Counter([*ocupan, t["pais"]])))
            return t

        with mock.patch.object(d, "_tomar", mirar):
            d.correr(hasta_vaciar=True)
        orden = [p for p, _, _ in tomas]
        self.assertEqual(orden[0], "AR")
        ultima = max(i for i, p in enumerate(orden) if p == "AR")
        # While Argentina had work it held most of the places, and never the share of the others.
        self.assertGreater(orden[:ultima + 1].count("AR"), ultima * 0.5)
        self.assertLessEqual(max(n["AR"] for _, _, n in tomas), 4)
        self.assertLessEqual({"BO", "PE"}, set(orden[:12]))
        self.assertEqual(Counter(f["pais"] for f in d.staging.db.execute("select distinct pais, clave from observaciones")), {"AR": 36, "BO": 24, "PE": 12})
        # Each page is asked twice: who reads it and who audits it. Never a third time.
        self.assertEqual(len({i for _, i, _ in tomas}), len(tomas))
        self.assertEqual(set(Counter(u for u in pedidos if "robots" not in u and "sitemap" not in u).values()), {2})

    def test_sin_trabajo_argentino_los_demas_usan_todo(self):
        d, _ = self.armar(argentinas=0)
        self.assertEqual(d._turnos("lectores", []), ["AR", "CL", "UY", "PY", "PE", "BO"])
        d.correr(hasta_vaciar=True)
        self.assertEqual(Counter(f["pais"] for f in d.staging.db.execute("select distinct pais, clave from observaciones")), {"BO": 24, "PE": 12})

    def test_el_reparto(self):
        d, _ = self.armar(argentinas=0, otras=0)
        self.assertEqual(d._turnos("lectores", ["AR"] * 3 + ["BO"])[0], "AR")
        self.assertNotEqual(d._turnos("lectores", ["AR"] * 4)[0], "AR")
        d._servido = {("lectores", "CL"): 9, ("lectores", "UY"): 3}
        self.assertEqual(d._turnos("lectores", ["AR"] * 4), ["PY", "PE", "BO", "UY", "CL", "AR"])
        d._seguidos["ia"] = 1
        self.assertEqual(d._turnos("ia", [])[0], "AR")
        d._seguidos["ia"] = 2
        self.assertNotEqual(d._turnos("ia", [])[0], "AR")

    def test_lo_aprobado_de_argentina_sale_en_listas_y_no_en_lotes(self):
        d, _ = self.armar(argentinas=6, otras=0)
        d.correr(hasta_vaciar=True)
        self.assertEqual(d.staging.entregar_argentina(), {"titulos_completados": 6, "duraciones_corregidas": 6, "modalidades_leidas": 6})
        from rumbo_scraper.database.correcciones_catalogo import _filas, completar_titulos, corregir_duraciones
        datos = {"universidades": [{"nombre_oficial": "Universidad 0"}], "carreras": [{"nombre_carrera": "Derecho Ax", "duracion_anios": None, "titulo_otorgado": None}]}
        corregir_duraciones(datos, _filas(d.carpeta / "entrega" / "duraciones_corregidas.tsv", 4))
        completar_titulos(datos, _filas(d.carpeta / "entrega" / "titulos_completados.tsv", 4))
        self.assertEqual(datos["carreras"][0], {"nombre_carrera": "Derecho Ax", "duracion_anios": 5.0, "titulo_otorgado": "Licenciado en Derecho Ax"})


if __name__ == "__main__":
    unittest.main()
