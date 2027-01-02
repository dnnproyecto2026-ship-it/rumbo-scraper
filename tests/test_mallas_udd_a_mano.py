import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_udd_a_mano import INFORMATICA_IA, PLANES, filas


class MallasUddAMano(unittest.TestCase):
    def test_materias_por_semestre(self):  # counted on the images, without electives, practices and thesis
        cuentas = {programa: [len(s.split("|")) if s else 0 for s in semestres] for programa, _, _, semestres in PLANES}
        self.assertEqual(16, len(cuentas))
        self.assertEqual([5, 5, 5, 6, 5, 6, 0, 0, 0, 1], cuentas["INGENIERIA COMERCIAL"])
        self.assertEqual([6, 6, 6, 7, 6, 6, 7, 6], cuentas["KINESIOLOGIA"])
        self.assertEqual([6, 6, 2, 2, 1, 3, 2, 2, 1], cuentas["DISEÑO"])
        self.assertEqual([5, 6, 4, 4, 1, 2, 4, 2], cuentas["TECNOLOGIA MEDICA"])
        self.assertEqual([5, 5, 4, 4, 5, 5, 4], cuentas["PUBLICIDAD Y MARKETING"])
        self.assertEqual([6, 6, 5, 6, 4, 4, 4, 5, 1, 4, 4, 2], [len(m.split("|")) for _, _, m in INFORMATICA_IA[3]])

    def test_sin_repetidas_ni_cajas_que_no_son_materias(self):
        self.assertEqual([], [c for c, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(
            r"(?i)^electiv|cr[ée]ditos|^(pre)?pr[aá]ctica |internado|major|minor|semana i|certific|t[ií]tulo|\*", f[6])])


if __name__ == "__main__":
    unittest.main()
