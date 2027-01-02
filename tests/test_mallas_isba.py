import re
import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_isba_a_mano as m


class BellasArtes(unittest.TestCase):
    def test_materias_por_semestre(self):
        cuenta = Counter((f[2], f[5]) for f in m.filas())
        esperadas = {"Licenciatura en Arte Dramático": [7, 7, 7, 7, 6, 6, 5, 6], "Licenciatura en Artes Visuales": [7, 7, 7, 7, 6, 6, 5, 5],
                     "Licenciatura en Danza": [8, 8, 8, 8, 7, 5, 3, 4], "Licenciatura en Diseño Gráfico": [7, 7, 9, 7, 7, 6, 5, 5],
                     "Música": [6, 6, 6, 6, 5, 7, 5, 5]}
        self.assertEqual({p: [cuenta[p, f"semestre {n}"] for n in range(1, 9)] for p in m.MALLAS}, esperadas)

    def test_sin_repetidas_optativas_ni_trabajo_final(self):
        claves = [(f[2], f[6]) for f in m.filas()]
        self.assertEqual(len(claves), len(set(claves)))
        self.assertFalse([c for c in claves if re.search("Optativa|Trabajo", c[1])])


if __name__ == "__main__":
    unittest.main()
