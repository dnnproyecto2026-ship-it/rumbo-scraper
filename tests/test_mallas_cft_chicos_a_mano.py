import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_cft_chicos_a_mano import PLANES, comunes, filas


class MallasCftChicos(unittest.TestCase):
    def test_solo_lo_comun_con_lo_que_coincide(self):
        self.assertEqual([(1, "semestre 1", "A"), (1, "", "B"), ("", "", "C")],
                         comunes([{1: "A", 2: "B", 3: "C | X"}, {1: "A | B", 2: "C"}]))
        self.assertEqual([(2, "", "Alemán II")], comunes([{-2: "Alemán II"}]))

    def test_las_variantes_no_pierden_materias(self):
        cuantas = Counter(f[2] for f in filas())
        self.assertEqual(20, len(PLANES))
        self.assertEqual(18, cuantas["TECNICO EN ARTES CULINARIAS"])
        self.assertEqual(24, cuantas["ASISTENTE EJECUTIVO BILINGÜE"])
        self.assertEqual(26, cuantas["CONTABILIDAD TRIBUTARIA"])
        self.assertEqual(20, next(n for p, n in cuantas.items() if "CAPITAL HUMANO" in p))

    def test_sin_repetidas_ni_practicas(self):
        self.assertEqual([], [k for k, n in Counter((f[1], f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(r"(?i)pr[aá]ctica|electiv|t[ií]tulo|portafolio", f[6])])


if __name__ == "__main__":
    unittest.main()
