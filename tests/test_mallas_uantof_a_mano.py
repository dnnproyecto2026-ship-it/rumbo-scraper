import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_uantof_a_mano import PLANES, TECNICO, filas


class MallasUantofAMano(unittest.TestCase):
    def test_materias_por_semestre(self):  # the boxes counted on each leaflet, without electives, practices, thesis and milestones
        self.assertEqual({
            TECNICO + "ADMINISTRACION DE EMPRESAS": [6, 5, 5, 5], TECNICO + "ENFERMERIA": [5, 4, 4, 4],
            TECNICO + "PREVENCION DE RIESGOS": [6, 6, 5, 5], TECNICO + "MANTENIMIENTO INDUSTRIAL": [6, 6, 4, 4],
            TECNICO + "LOGISTICA": [6, 5, 4, 4],
            "INGENIERIA EN BIOTECNOLOGIA": [6, 6, 7, 5, 4, 6, 4, 2, 1], "PEDAGOGIA EN EDUCACION FISICA": [6, 6, 5, 5, 6, 4, 5, 3, 6],
            "PEDAGOGIA EN INGLES PARA EDUCACION BASICA Y MEDIA": [7, 6, 5, 5, 6, 3, 7, 2, 1],
            "TECNOLOGIA MEDICA EN IMAGENOLOGIA Y FISICA MEDICA": [6, 6, 7, 5, 6, 4, 3, 2],
            "TECNOLOGIA MEDICA EN LABORATORIO CLINICO, HEMATOLOGIA Y MEDICINA TRANSFUSIONAL": [6, 6, 7, 6, 5, 4, 2, 1, 4],
            "BACHILLERATO EN CIENCIAS": [5],
        }, {programa: [len(s.split("|")) for s in semestres] for programa, _, semestres in PLANES})

    def test_sin_repetidas_ni_cajas_que_no_son_materias(self):
        self.assertEqual([], [c for c, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(r"(?i)electiv|optativ|pr[aá]ctica|internado|tesi|titulaci|hito|[*+]", f[6])])


if __name__ == "__main__":
    unittest.main()
