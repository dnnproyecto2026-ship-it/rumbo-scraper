import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_mayor_a_mano import filas


class MallasMayorAMano(unittest.TestCase):
    def test_materias_por_semestre(self):  # counted on each grid, without electives, certifications, practices and degree work
        cuenta = Counter((f[2], int(f[5].split()[1])) for f in filas())
        self.assertEqual({
            "PSICOLOGIA": [6, 4, 5, 4, 5, 5, 4, 4], "TECNOLOGIA MEDICA": [6, 5, 3, 3, 2, 1, 0, 1], "ENTRENADOR DEPORTIVO": [4, 5, 4, 3, 4, 4, 3, 1],
        }, {p: [cuenta[p, n] for n in range(1, 9)] for p in {f[2] for f in filas()}})

    def test_sin_repetidas_ni_cajas_que_no_son_materias(self):
        self.assertEqual([], [c for c, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(r"(?i)^pr[aá]ctica (inicial|prof)|electivo|optativo|internado|certificaci|licenciatura", f[6])])


if __name__ == "__main__":
    unittest.main()
