import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_utalca_a_mano import filas


class MallasUtalca(unittest.TestCase):
    def test_cuantas(self):
        self.assertEqual([38, 28], list(Counter(f[2] for f in filas()).values()))
        self.assertIn(["CHL", "78", "ARQUITECTURA", "grado", 2, "anual", "Física"], [f[:7] for f in filas()])

    def test_sin_repetidas_ni_practicas(self):
        self.assertEqual([], [k for k, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(r"(?i)electivo|pr[aá]ctica|titulaci", f[6])])


if __name__ == "__main__":
    unittest.main()
