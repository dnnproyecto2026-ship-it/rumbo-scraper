import unittest

from rumbo_scraper.database.lectores_en_paralelo import _planes_de
from rumbo_scraper.database.planes_documentos import hallados_de


class LectoresEnParalelo(unittest.TestCase):
    def test_cuenta_los_planes_de_la_salida(self):
        self.assertEqual(_planes_de("x\nPlanes: 7 {'UNR': 7}; materias a cargar: 90"), 7)
        self.assertEqual(_planes_de("nada"), 0)

    def test_cada_grupo_de_universidades_tiene_su_archivo(self):
        self.assertEqual(str(hallados_de(["UNR", "UDA"])), "data/planes_documentos_UDA_UNR.json")
        self.assertEqual(str(hallados_de([])), "data/planes_documentos.json")
