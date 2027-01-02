import tempfile
import unittest
from pathlib import Path
from unittest import mock

from rumbo_scraper.paises import mallas_pucp as m


class Pucp(unittest.TestCase):
    def test_de_la_pagina_toma_el_plan_2026(self):
        nuevo = "<table><tr><th>Área</th><th>Código</th><th>Curso</th></tr><tr><td>Física</td><td>1FIS48</td><td>Mecánica</td></tr></table>"
        viejo = "<table><tr><th>Código</th><th>Curso</th></tr><tr><td>{}</td><td>{}</td></tr><tr><td>**</td><td>Electivo</td></tr></table>"
        cursos = [("1MAT04", "Álgebra"), ("1FIS02", "Física 1"), ("1FIS04", "Física 2"), ("ING135", "Est&aacute;tica")]
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "x.html"
            ruta.write_text(nuevo + "".join(viejo.format(*c) for c in cursos), encoding="utf-8")
            self.assertEqual(m.leer_pagina(ruta), [(1, "1MAT04", "Álgebra"), (2, "1FIS02", "Física 1"), (3, "1FIS04", "Física 2"), (4, "ING135", "Estática")])

    def test_arte_lee_dos_semestres_por_tabla(self):
        pagina = ("<table><tr><th>Nivel 1</th><th>Nivel 2</th></tr><tr><td>Introducción al DIbujo (4 cr.)</td><td>Dibujo del Natural 2 ( 2 cr.)</td></tr>"
                  "<tr><td>Electivo Tipo A (3 cr.)</td><td>-</td></tr><tr><td>Seminario de Tesis 1 (5 cr.)</td><td>Idiomas Arte 1 (0 cr.)</td></tr></table>")
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "x.html"
            ruta.write_text(pagina, encoding="utf-8")
            with mock.patch.object(m.planes, "descargar", return_value=ruta):
                filas = m.de_arte("Grabado")
        self.assertEqual([(f[4], f[5], f[6]) for f in filas], [(1, "ciclo 1", "Introducción al Dibujo"), (1, "ciclo 2", "Dibujo del Natural 2")])

    def test_escenicas_toma_lo_que_lleva_creditos(self):
        partes = ["Malla Curricular – Danza", "Electivos", "Ciclo 1", "teatro y sociedad", "3 créditos", "Electivo", "3 créditos", "Ciclo 2",
                  "Canto 1", "1 crédito", "Ciencias Sociales y Jurídicas II", "4 créditos", "Contacto"]
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "x.html"
            ruta.write_text("".join(f"<div>{x}</div>" for x in partes), encoding="utf-8")
            with mock.patch.object(m.planes, "descargar", return_value=ruta):
                filas = m.de_escenicas("Danza")
        self.assertEqual([(f[5], f[6]) for f in filas], [("ciclo 1", "Teatro y sociedad"), ("ciclo 2", "Canto 1")])

    def test_cajas_de_educacion(self):
        def w(texto, x, y):
            return {"text": texto, "x0": x - 5, "x1": x + 5, "top": y, "bottom": y + 8}
        palabras = [w("Ciclo", 101, 100), w("Ciclo", 101, 350), w("Educación", 95, 125), w("inclusiva", 105, 135), w("Economía", 101, 155), w("Geometría", 261, 125), w("Ética", 101, 375)]
        c = m.cajas(palabras)
        self.assertEqual((c[1], c[2], c[6]), (["Educación inclusiva", "Economía"], ["Geometría"], ["Ética"]))

    def test_claves_y_lo_que_queda_afuera(self):
        for c in ("1MAT04", "ING135", "2CIV05", "CIV156"):
            self.assertTrue(m.CLAVE.match(c), c)
        self.assertFalse(m.CLAVE.match("Un"))
        for n in ("IDIOMA EXTRANJERO (NIVEL BÁSICO DE INGLÉS)", "Trabajo de Tesis", "Tesis 1", "Trabajo de Investigación para Bachillerato",
                  "Práctica Supervisada Preprofesional", "Un electivo de humanidades 1"):
            self.assertTrue(m.AFUERA.search(n), n)
        for n in ("Trabajo académico", "Hipótesis y Modelos", "Síntesis Orgánica"):
            self.assertFalse(m.AFUERA.search(n), n)


if __name__ == "__main__":
    unittest.main()
