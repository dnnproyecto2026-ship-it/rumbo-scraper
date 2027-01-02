import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_uah_a_mano import PLANES, filas


class MallasUahAMano(unittest.TestCase):
    def test_materias_por_semestre(self):  # the boxes counted on each grid, without optativos, practices and degree work
        self.assertEqual({
            "DERECHO": [6, 6, 5, 5, 6, 6, 6, 6, 4, 3], "PSICOLOGIA": [6, 5, 6, 5, 5, 5, 5, 4],
            "CONTADOR PUBLICO AUDITOR": [6, 6, 6, 5, 6, 6, 5, 4],
            "GESTION DE INFORMACION, BIBLIOTECOLOGIA Y ARCHIVISTICA": [6, 5, 4, 5, 6, 6, 6, 6, 1],
            "PEDAGOGIA EN EDUCACION BASICA": [6, 6, 5, 5, 5, 5, 3, 1, 1], "INGENIERIA COMERCIAL": [6, 6, 6, 5, 5, 3, 3, 1, 1, 1],
            "INTERPRETACION SUPERIOR EN DIRECCION CORAL": [6, 6, 6, 6, 6, 6, 6, 5, 3, 2],
            "INTERPRETACION SUPERIOR EN MUSICA ANTIGUA": [6, 6, 5, 5, 5, 5, 6, 4, 3, 2],
            "INTERPRETACION SUPERIOR MENCION CANTO": [7, 6, 7, 7, 7, 6, 5, 4, 5, 5],
            "BACHILLERATO EN FILOSOFIA": [4, 3, 3, 4], "INGENIERIA CIVIL PLAN COMUN": [6, 5, 5, 4],
        }, {programa: [len(s.split("|")) for s in semestres] for programa, _, semestres in PLANES})

    def test_sin_repetidas_ni_cajas_que_no_son_materias(self):
        self.assertEqual([], [c for c, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(
            r"(?i)electiv|optativ|pr[aá]ctica (prof|temp)|pasant|titulaci|de grado|formaci[oó]n (general|complem|teol)|[*+~]", f[6])])


if __name__ == "__main__":
    unittest.main()
