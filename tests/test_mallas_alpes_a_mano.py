import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_alpes_a_mano import filas


class MallasAlpes(unittest.TestCase):
    def test_cuantas(self):
        self.assertEqual([30, 28, 25, 36, 34, 40], list(Counter(f[2] for f in filas()).values()))

    def test_sin_repetidas_ni_practicas(self):
        self.assertEqual([], [k for k, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(r"(?i)pr[aá]ctica|t[ií]tulo|examen", f[6])])


if __name__ == "__main__":
    unittest.main()
