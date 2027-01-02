import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_upla_a_mano import PLANES, filas


class MallasUplaAMano(unittest.TestCase):
    def test_materias_por_semestre(self):  # the boxes counted on each grid, without Sello, practices, titulación and milestones
        T = "TECNICO EN "
        self.assertEqual({
            "NUTRICION Y DIETETICA": [6, 6, 6, 4, 6, 5, 6, 3], T + "ADMINISTRACION LOGISTICA": [6, 6, 6, 4],
            T + "ADMINISTRACION PUBLICA": [6, 6, 6, 4], T + "ADMINISTRACION DE RECURSOS HUMANOS": [6, 6, 6, 4],
            T + "ADMINISTRACION EN RECURSOS HUMANOS": [6, 6, 6, 4], T + "ANALISIS QUIMICO": [6, 6, 6, 4],
            "TECNICO DE NIVEL SUPERIOR ASISTENTE DE LA EDUCACION": [6, 6, 5, 4], T + "CONSTRUCCION": [6, 6, 6, 4],
            T + "CONTABILIDAD GENERAL": [6, 6, 6, 4], T + "EDUCACION PARVULARIA": [5, 5, 5, 4], T + "ELECTRICIDAD": [6, 6, 6, 4],
            T + "INTERPRETACION DE LENGUA DE SEÑAS": [6, 5, 6, 5], T + "MINERIA": [6, 6, 6, 4], T + "MECANICA INDUSTRIAL": [6, 6, 6, 4],
        }, {p[0]: [len(s.split("|")) for s in p[4]] for p in PLANES})

    def test_sin_repetidas_ni_cajas_que_no_son_materias(self):
        self.assertEqual([], [c for c, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(r"(?i)sello|complementaria|pr[aá]ctica|titulaci|hito|trabajo de", f[6])])


if __name__ == "__main__":
    unittest.main()
