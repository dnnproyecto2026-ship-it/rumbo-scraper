import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_udp_a_mano import PLANES, filas


class MallasUdpAMano(unittest.TestCase):
    def test_materias_por_semestre(self):  # the boxes counted on each grid, without electives, general courses and practices
        self.assertEqual({
            "ARQUITECTURA": [6, 4, 5, 5, 4, 3, 4, 4], "ARTES VISUALES": [6, 5, 6, 5, 3, 3, 1], "CONTADOR AUDITOR": [4, 4, 4, 5, 4, 4, 1, 3],
            "CONTADOR AUDITOR-CONTADOR PUBLICO": [5, 6, 5, 7, 6, 5, 5, 4, 1, 1], "DERECHO": [5, 5, 5, 5, 5, 4, 6, 2, 3, 2],
            "INGENIERIA CIVIL INDUSTRIAL": [5, 4, 4, 5, 5, 5, 5, 6, 1, 1],
            "INGENIERIA CIVIL EN CIENCIA DE DATOS E INTELIGENCIA ARTIFICIAL": [5, 4, 5, 6, 5, 6, 4, 4, 3, 1],
            "INGENIERIA CIVIL EN INFORMATICA Y TELECOMUNICACIONES": [5, 4, 5, 6, 5, 6, 4, 4, 3, 1],
            "INGENIERIA CIVIL EN OBRAS CIVILES": [5, 4, 4, 6, 5, 5, 5, 5, 2, 2], "INGENIERIA CIVIL PLAN COMUN": [5, 3],
            "INGENIERIA EN INDUSTRIA Y LOGISTICA": [4, 4, 3, 5, 4, 3, 3], "INGENIERIA EN INFORMATICA Y GESTION": [4, 4, 3, 5, 4, 4, 2],
            "LITERATURA CREATIVA": [6, 6, 6, 6, 5, 5, 4, 1], "MEDICINA": [6, 4, 5, 4, 4, 4, 2, 3, 4, 4, 1, 1, 1, 1],
            "PEDAGOGIA EN EDUCACION DIFERENCIAL CON MENCION EN DESARROLLO COGNITIVO": [6, 5, 5, 5, 4, 4, 4, 3],
            "PEDAGOGIA EN EDUCACION GENERAL BASICA": [6, 5, 6, 5, 4, 4, 3, 2, 1, 1], "PEDAGOGIA EN INGLES": [5, 3, 4, 4, 3, 4, 4, 4, 2],
            "PEDAGOGIA EN HISTORIA Y CIENCIAS SOCIALES": [5, 3], "PEDAGOGIA EN LENGUA CASTELLANA Y COMUNICACION": [5, 3],
            "PEDAGOGIA MEDIA EN MATEMATICA": [5, 4], "PERIODISMO": [7, 7, 7, 6, 6, 6, 5, 3, 1], "PUBLICIDAD": [6, 6, 6, 6, 5, 5, 3],
            "BACHILLERATO EN ADMINISTRACION Y ECONOMIA": [5, 1, 1],
        }, {programa: [len(s.split("|")) for s in semestres] for programa, _, semestres in PLANES})

    def test_sin_repetidas_ni_cajas_que_no_son_materias(self):
        self.assertEqual([], [c for c, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(
            r"(?i)electiv|optativ|^pr[aá]ctica|pasant|internado|t[ií]tul|formaci[oó]n (general|pr[aá]ctica)|[+~]", f[6])])


if __name__ == "__main__":
    unittest.main()
