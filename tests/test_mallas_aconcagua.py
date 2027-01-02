import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_aconcagua import PLANES, filas


class MallasAconcagua(unittest.TestCase):
    def test_materias_por_carrera(self):  # the boxes counted on each grid, semester by semester
        self.assertEqual([61, 46, 48, 23, 33, 30, 27, 33, 26], [n for n in Counter(f[2] for f in filas()).values()])

    def test_sin_repetidas_ni_cajas_que_no_son_materias(self):
        self.assertEqual([], [c for c, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.match(r"(?i)optativ|seminario de|pr[aá]ctica|internado|examen|proyecto de t", f[6])])
        self.assertEqual(9, len(PLANES))


if __name__ == "__main__":
    unittest.main()
