import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_udec_a_mano import PLANES, VARIOS_SEMESTRES, filas


class MallasUdecAMano(unittest.TestCase):
    def test_materias_por_semestre(self):  # the boxes counted on each grid, without slots, practices and thesis
        self.assertEqual({
            "DERECHO": [4, 6, 6, 6, 6, 6, 6, 6, 6, 2], "EDUCACION PARVULARIA": [4, 4, 4, 3, 4, 4, 4, 4],
            "KINESIOLOGIA": [6, 5, 5, 6, 6, 6, 6, 6], "MEDICINA": [5, 3, 6, 5, 5, 4, 3, 3, 4],
            "INGENIERIA ESTADISTICA": [4, 4, 5, 5, 5, 4, 4, 5, 2], "INGENIERIA CIVIL MATEMATICA": [5, 5, 5, 5, 5, 5, 4, 5, 3, 1],
            "ANTROPOLOGIA": [6, 6, 6, 6, 3, 2], "ARTES VISUALES": [5, 6, 5, 3, 3, 3, 2, 4], "CIENCIAS FISICAS": [4, 4, 4, 4, 4, 5, 5, 4],
            "QUIMICO ANALISTA": [5, 5, 4, 4, 4, 4, 4, 2], "TEATRO": [6, 6, 6, 5, 4, 4, 5, 4, 2], "ARQUITECTURA": [6, 6, 6, 5, 5, 5, 4, 3],
        }, {programa: [len(s.split("|")) for s in semestres] for programa, _, semestres in PLANES})

    def test_sin_repetidas_ni_cajas_que_no_son_materias(self):
        self.assertEqual([], [c for c, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.match(r"(?i)electiv|complementari|seminario de t[ií]|pr[aá]ctica |internado|memoria", f[6])])
        self.assertEqual(set(), set(VARIOS_SEMESTRES) - {(f[2], f[6]) for f in filas()})


if __name__ == "__main__":
    unittest.main()
