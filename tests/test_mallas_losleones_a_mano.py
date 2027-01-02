import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_losleones_a_mano import PLANES, filas


class MallasLosLeonesAMano(unittest.TestCase):
    def test_materias_por_avance(self):  # the boxes counted on each grid, without the placement
        SIETE, OCHO = [3, 3, 2, 2, 2, 2, 2], [3, 3, 2, 2, 2, 2, 2, 1]
        distintas = {"PSICOPEDAGOGIA": [3, 3, 2, 2, 2, 2, 2, 2, 3, 2, 3, 2], "TECNICO EN PREVENCION DE RIESGOS": [3, 3, 2, 2, 2, 2, 2, 2]}
        ocho = {"ANALISTA PROGRAMADOR", "LABORATORISTA DENTAL", "TECNICO EN CONSTRUCCION", "TECNICO EN MINERIA"}
        self.assertEqual(17, len(PLANES))
        for programa, _, avances in PLANES:
            self.assertEqual(distintas.get(programa, OCHO if programa in ocho else SIETE), [len(a) for a in avances], programa)

    def test_sin_repetidas_ni_cajas_que_no_son_materias(self):
        self.assertEqual([], [c for c, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(r"(?i)pr[aá]ctica (laboral|profesional)|certificado|examen|online", f[6])])


if __name__ == "__main__":
    unittest.main()
