import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_ufro_a_mano import PLANES, filas


class MallasUfroAMano(unittest.TestCase):
    def test_materias_por_nivel(self):  # counted on each grid, without electives, practices, exams and degree work
        self.assertEqual({
            "INGENIERIA CIVIL ELECTRICA": [5, 5, 5, 5, 5, 5, 6, 5, 4, 3], "MEDICINA": [6, 7, 7, 7, 6, 5, 5, 5, 4, 5],
            "MEDICINA VETERINARIA": [5, 5, 6, 5, 6, 6, 5, 5, 2],
            "PEDAGOGIA EN HISTORIA Y GEOGRAFIA Y EDUCACION CIVICA": [6, 6, 6, 5, 7, 7, 6, 2],
        }, {p: [len(n.split("|")) for n in niveles] for p, _, niveles in PLANES})

    def test_sin_repetidas_ni_cajas_que_no_son_materias(self):
        self.assertEqual([], [c for c, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(r"(?i)^pr[aá]ctica|electivo|internado|examen|extracurr|titulaci[oó]n", f[6])])


if __name__ == "__main__":
    unittest.main()
