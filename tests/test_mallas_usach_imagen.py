import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_usach_imagen import PLANES, filas


class MallasUsachImagen(unittest.TestCase):
    def test_materias_por_semestre(self):  # the boxes counted on each leaflet, semester by semester
        self.assertEqual([[6, 6, 6, 6, 6, 6, 6, 5], [4, 6, 5, 5, 5, 5, 4, 4, 1], [7, 6, 6, 5, 6, 7, 5, 6, 6, 6],
                          [8, 8, 8, 8, 6, 7, 6, 5, 5, 3], [5, 5, 5, 5, 4, 5, 5, 4, 1], [5, 6, 5, 6, 5, 5, 5, 5]],
                         [[len(s.split("|")) for s in semestres] for *_, semestres in PLANES])

    def test_sin_repetidas_ni_cajas_que_no_son_materias(self):
        self.assertEqual([], [c for c, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.match(r"(?i)electiv|seminario de (t|g)|pr[aá]ctica|internado|proyecto de t", f[6])])


if __name__ == "__main__":
    unittest.main()
