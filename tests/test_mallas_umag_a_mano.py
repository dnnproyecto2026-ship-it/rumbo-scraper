import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_umag_a_mano import filas


class MallasUmag(unittest.TestCase):
    def test_cuantas(self):
        self.assertEqual([51, 50, 41, 55], list(Counter(f[2] for f in filas()).values()))

    def test_sin_repetidas_ni_lugares_a_elegir(self):
        self.assertEqual([], [k for k, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(r"(?i)electivo|pr[aá]ctica ped|titulaci|nivelaci|graduaci", f[6])])


if __name__ == "__main__":
    unittest.main()
