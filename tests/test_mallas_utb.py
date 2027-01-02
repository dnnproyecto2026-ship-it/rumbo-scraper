import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_utb as m


class Utb(unittest.TestCase):
    def test_un_numero_salteado_es_un_error(self):
        with self.assertRaises(ValueError):
            m.leer("X", "x", "1: 1 Álgebra; 3 Física")

    def test_los_folletos_citan_el_pdf_y_dejan_afuera_el_taller_de_grado(self):
        filas = [f for f in m.filas() if any(str(c).endswith(".pdf") for c in f)]
        self.assertEqual(len(filas), 38 + 38 + 38)
        self.assertFalse([f for f in filas if "Taller de Grado" in f])

    def test_ninguna_materia_repetida(self):
        self.assertFalse([k for k, n in Counter((f[2], f[6]) for f in m.filas()).items() if n > 1])


if __name__ == "__main__":
    unittest.main()
