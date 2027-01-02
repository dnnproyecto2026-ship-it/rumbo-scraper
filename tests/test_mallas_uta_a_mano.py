import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_uta_a_mano import filas


class MallasUta(unittest.TestCase):
    def test_cuantas(self):
        self.assertEqual([45, 24, 42, 44, 48, 45, 41], list(Counter(f[2] for f in filas("x")).values()))

    def test_sin_repetidas_ni_practicas(self):
        self.assertEqual([], [k for k, n in Counter((f[2], f[6]) for f in filas("x")).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas("x") if re.search(r"(?i)electivo|^pr[aá]ctica|titulaci|actividad de", f[6])])


if __name__ == "__main__":
    unittest.main()
