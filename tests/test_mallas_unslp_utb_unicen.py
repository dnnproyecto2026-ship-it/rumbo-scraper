import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_unicen, mallas_unslp, mallas_utb

PAGINA = """<table><tr><th>1° Semestre</th><th>2° Semestre</th></tr>
<tr><td>Anatomía</td><td>Fisiología</td></tr><tr><td>Electiva I</td><td></td></tr></table>
<table><tr><th>3° Semestre</th><th>4° y 5° Semestre &#8211; Internado</th></tr>
<tr><td>Clínica I (Cirugía Bucal I, Prótesis Parcial Fija I, Prótesis Parcial Removible I, Operatoria Dental I, Radiología)</td><td>Práctica en Voz</td></tr></table>"""


class Unslp(unittest.TestCase):
    def test_lee_las_columnas_por_semestre(self):
        filas = mallas_unslp.leer("X", "grado", "u", PAGINA)
        self.assertEqual([(f[4], f[5], f[6]) for f in filas], [
            (1, "semestre 1", "Anatomía"), (1, "semestre 2", "Fisiología"), (2, "semestre 3", "Clínica I"), (2, "semestre 4", "Práctica en Voz")])

    def test_con_dos_menciones_quedan_las_comunes(self):
        otra = "<table><tr><th>1° Semestre</th></tr><tr><td>{}</td></tr><tr><td>Historia</td></tr></table>"
        filas = mallas_unslp.leer("X", "grado", "u", otra.format("Geografía") + otra.format("Burocracia"))
        self.assertEqual([f[6] for f in filas], ["Historia"])

    def test_materia_sin_semestre_y_pagina_sin_plan(self):
        with self.assertRaises(ValueError):
            mallas_unslp.leer("X", "grado", "u", "<table><tr><th>1° Semestre</th></tr><tr><td>A</td><td>B</td></tr></table>")
        with self.assertRaises(ValueError):
            mallas_unslp.leer("X", "grado", "u", "<p>Plan de estudios</p>")


class Utb(unittest.TestCase):
    def test_planes(self):
        self.assertEqual(Counter(f[2] for f in mallas_utb.filas()), {
            "Derecho": 39, "Ingeniería Civil": 48, "Ingeniería Comercial": 42, "Ingeniería de Sistemas": 43,
            "Ingeniería Electrónica": 43, "Ingeniería en Ecología y Medio Ambiente": 43})

    def test_falta_un_recuadro(self):
        with self.assertRaises(ValueError):
            mallas_utb.leer("X", "x", "1: 1 Álgebra; 3 Física")


class Unicen(unittest.TestCase):
    def test_planes(self):
        cuenta = Counter(f[2] for f in mallas_unicen.filas())
        self.assertEqual((len(cuenta), sum(cuenta.values())), (10, 550))
        self.assertEqual({f[4] for f in mallas_unicen.filas() if f[2] == "Medicina"}, {1, 2, 3, 4, 5, 6})


if __name__ == "__main__":
    unittest.main()
