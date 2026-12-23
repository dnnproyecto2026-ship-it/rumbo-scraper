import json
import tempfile
import unittest
from pathlib import Path

from rumbo_scraper.database.correcciones_catalogo import CARPETA, _filas, corregir


def catalogo():
    carreras = ["Administración", "Letras", "Multimedia", "Ciclo"]
    return {"universidades": [{"datos": {
        "universidades": [{"nombre_oficial": "Universidad X", "nombre_corto": "UX"}],
        "carreras": [{"nombre_carrera": c, "denominacion_canonica": c, "duracion_anios": 4, "titulo_otorgado": "Lic." if c == "Letras" else None} for c in carreras],
        "posgrados": [{"nombre_programa": "Maestría", "duracion_meses": 12}, {"nombre_programa": "Doctorado", "duracion_meses": None}],
        "ofertas": [{"carrera_nombre": "Administración", "url_oficial": "https://x/adm", "modalidad": None},
                    {"carrera_nombre": "Administración", "url_oficial": "https://x/bachelor/", "modalidad": None},
                    {"carrera_nombre": "Administración", "url_oficial": "https://x/online", "modalidad": "a distancia"},
                    {"carrera_nombre": "Letras", "url_oficial": "https://x/letras", "modalidad": None},
                    {"carrera_nombre": "Multimedia", "url_oficial": "https://x/bachelor", "modalidad": None},
                    {"carrera_nombre": "Ciclo", "url_oficial": "https://x/ciclo", "modalidad": None}],
        "materias": [{"carrera_o_programa": "Administración", "nombre_materia": m, "anio_cursada": a, "descripcion_breve": None}
                     for m, a in (("Marketing SIU", 1), ("Contabilidad", 2))]}}]}


class CorreccionesCatalogo(unittest.TestCase):
    def aplicar(self, veces=1):
        with tempfile.TemporaryDirectory() as d:
            c = Path(d)
            (c / "duraciones_corregidas.tsv").write_text(
                "# comentario\nUniversidad X\tLetras\t4\t4.5\nUniversidad X\tMaestría\t1\t1.5\nUniversidad X\tCiclo\t3\t9\nUniversidad X\tDoctorado\t-\t4\n")
            (c / "titulos_completados.tsv").write_text("Universidad X\tLetras\tOtro\thttps://r\nUniversidad X\tMultimedia\tTécnico\thttps://r\n")
            (c / "enlaces_descartados.tsv").write_text("Universidad X\thttps://x/bachelor\n")
            (c / "ofertas_descartadas.tsv").write_text("Universidad X\tCiclo\tpide título previo\n")
            (c / "nombres_completos.tsv").write_text("Universidad X\tMultimedia\tMultimedia y de Interacción\n")
            (c / "planes_corregidos.json").write_text(json.dumps([
                {"institucion": "Universidad X", "carrera": "Administración", "modalidad": m, "solo_si_trae": "siu",
                 "materias": [[n, 1]]} for m, n in (("presencial", "Economía"), ("a distancia", "Economía virtual"))]))
            cat = catalogo()
            for _ in range(veces):
                cuenta = corregir(cat, c, set(), {})
            return cat["universidades"][0]["datos"], cuenta

    def test_cada_correccion(self):
        datos, cuenta = self.aplicar()
        duracion = {c["nombre_carrera"]: c["duracion_anios"] for c in datos["carreras"]}
        self.assertEqual((duracion["Letras"], duracion["Ciclo"]), (4.5, 4))  # a value that no longer comes is left alone
        self.assertEqual([p["duracion_meses"] for p in datos["posgrados"]], [18, 48])
        self.assertEqual([(o["carrera_nombre"], o["url_oficial"]) for o in datos["ofertas"]],
                         [("Administración", "https://x/adm"), ("Administración a distancia", "https://x/online"),
                          ("Letras", "https://x/letras"), ("Multimedia y de Interacción", "https://x/bachelor")])
        self.assertEqual([(m["carrera_o_programa"], m["nombre_materia"]) for m in datos["materias"]],
                         [("Administración", "Economía"), ("Administración a distancia", "Economía virtual")])
        self.assertEqual(cuenta["duraciones corregidas"], 3)
        titulo = {c["nombre_carrera"]: c["titulo_otorgado"] for c in datos["carreras"]}
        self.assertEqual((titulo["Letras"], titulo["Multimedia y de Interacción"]), ("Lic.", "Técnico"))  # never over one that comes

    def test_dos_veces_da_lo_mismo(self):
        self.assertEqual(self.aplicar(2)[0], self.aplicar()[0])


class CompletarAnios(unittest.TestCase):
    def test_solo_si_falta_ese_anio_y_esta_el_anterior(self):
        from rumbo_scraper.database.correcciones_catalogo import completar_anios
        m = lambda n, a, c="Plan": {"carrera_o_programa": c, "nombre_materia": n, "anio_cursada": a}
        datos = {"universidades": [{"nombre_oficial": "U"}],
                 "materias": [m("A", 1), m("B", 2), m("C", 1, "Otra"), m("D", 3, "Lleno"), m("E", 4, "Lleno")]}
        faltan = [{"institucion": "U", "carrera": c, "anio": 3 if c != "Lleno" else 4, "materias": ["X", "Y"]}
                  for c in ("Plan", "Otra", "Lleno", "Nada")]
        self.assertEqual(completar_anios(datos, faltan), 1)
        self.assertEqual([(x["carrera_o_programa"], x["nombre_materia"], x["anio_cursada"]) for x in datos["materias"][5:]],
                         [("Plan", "X", 3), ("Plan", "Y", 3)])
        self.assertEqual(completar_anios(datos, faltan), 0)


class ListasDelRepo(unittest.TestCase):
    def test_estan_bien_escritas(self):
        for fila in _filas(CARPETA / "duraciones_corregidas.tsv", 4):
            self.assertTrue(fila[0] and fila[1] and (fila[2] == "-" or 0 < float(fila[2]) < 10), fila)
            self.assertTrue(fila[3] == "-" or 0 < float(fila[3]) < 10, fila)
        for fila in _filas(CARPETA / "ofertas_descartadas.tsv", 5):
            self.assertTrue(all(fila[:3]), fila)
        for plan in json.loads((CARPETA / "planes_corregidos.json").read_text(encoding="utf-8")):
            self.assertTrue(plan["fuente"].startswith("https://") and len(plan["materias"]) > 10, plan["carrera"])
        ruta = CARPETA / "anios_completados.json"
        for falta in json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []:
            self.assertTrue(falta["fuente"].startswith("https://") and falta["materias"] and 1 < falta["anio"] < 8, falta)


if __name__ == "__main__":
    unittest.main()
