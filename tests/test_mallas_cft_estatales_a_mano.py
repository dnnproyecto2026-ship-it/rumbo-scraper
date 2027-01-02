import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_cft_estatales_a_mano import PLANES, filas

# The boxes counted on each grid, in the order of PLANES, without practices, degree work, milestones and electives.
CUENTAS = """7,6,6,6,1 5,6,5,5,1 6,5,5,5,1 6,6,6,3,1 6,5,6,5,1 7,6,5,4,1 7,6,6,6,1
6,6,6,7 7,7,7,7,1 6,6,7,7,1 6,7,6,4,1 7,6,5,6 6,6,6,6,1 4,3,6,6,1 6,6,5,6 7,6,6,6,1 7,6,6,7
5,6,7,6 6,6,6,6 6,7,6,6 6,6,7,6 6,7,6,6 6,6,5,6 5,5,5,5 6,7,6,6 5,7,5,6
6,6,6,6 6,6,6,6 6,6,6,6 6,6,6,6 6,5,4,3 6,7,5,5 7,7,5,6 5,5,5,5"""


class MallasCftEstatales(unittest.TestCase):
    def test_materias_por_semestre(self):
        esperadas = CUENTAS.split()
        self.assertEqual(34, len(PLANES))
        self.assertEqual(34, len(esperadas))
        for (_, programa, _, semestres), cuenta in zip(PLANES, esperadas):
            self.assertEqual(cuenta, ",".join(str(len(s.split("|"))) for s in semestres), programa)

    def test_sin_repetidas_ni_cajas_que_no_son_materias(self):
        self.assertEqual([], [c for c, n in Counter((f[1], f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(r"(?i)^pr[aá]ctica|hito|electivo|titulaci[oó]n|demostraci[oó]n|integraci[oó]n de comp", f[6])])


if __name__ == "__main__":
    unittest.main()
