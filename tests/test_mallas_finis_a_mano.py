import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_finis_a_mano import PLANES, filas


class MallasFinisAMano(unittest.TestCase):
    def test_materias_por_semestre(self):  # the boxes counted on each grid, without electives, minors, practices and thesis
        self.assertEqual({
            "ACTUACION Y CREACION TEATRAL": [5, 4, 5, 5, 3, 3, 1, 1], "ARQUITECTURA": [7, 6, 7, 7, 4, 5, 4, 4, 2],
            "CIENCIA POLITICA": [7, 6, 7, 8, 5, 5, 4, 2], "INGENIERIA CIVIL BIOMEDICA": [6, 5, 7, 6, 7, 7, 5, 6, 3],
            "INGENIERIA CIVIL EN INTELIGENCIA ARTIFICIAL Y REALIDAD VIRTUAL": [7, 6, 7, 7, 7, 6, 6, 6, 2],
            "INGENIERIA CIVIL INFORMATICA Y TELECOMUNICACIONES": [7, 6, 7, 6, 5, 5, 5, 5, 2],
            "INGENIERIA COMERCIAL": [7, 5, 6, 6, 5, 5, 5, 5], "KINESIOLOGIA": [6, 5, 6, 6, 5, 6, 5, 4],
            "LICENCIATURA EN ARTES VISUALES": [7, 1, 8, 6, 3, 3, 3, 1], "MEDICINA": [6, 5, 8, 7, 5, 4, 3, 3, 4, 4, 0, 0, 1],
            "NUTRICION Y DIETETICA": [6, 6, 7, 7, 5, 5, 4, 2], "ODONTOLOGIA": [6, 2, 7, 3, 5, 1, 5, 1, 6, 1, 1],
            "PEDAGOGIA EN EDUCACION BASICA": [7, 5, 5, 6, 4, 4, 5, 2], "PEDAGOGIA EN EDUCACION PARVULARIA": [6, 4, 5, 6, 3, 3, 3, 3],
            "PERIODISMO Y COMUNICACION": [8, 5, 8, 7, 7, 6, 3, 1], "PSICOLOGIA": [7, 6, 8, 9, 8, 6, 5, 4],
            "SOCIOLOGIA": [7, 6, 7, 7, 4, 5, 4, 3],
        }, {programa: [len(s.split("|")) if s else 0 for s in semestres] for programa, _, semestres in PLANES})

    def test_sin_repetidas_ni_cajas_que_no_son_materias(self):
        self.assertEqual([], [c for c, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(
            r"(?i)electiv|optativ|minor|^(pre )?pr[aá]ctica|internado|t[ií]tul|tesis|licenciatura|\+", f[6])])


if __name__ == "__main__":
    unittest.main()
