import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_arguedas_a_mano as m


class Arguedas(unittest.TestCase):
    def test_ciclos_y_cantidades(self):
        filas = m.filas()
        # the tenth cycle of Primaria only holds practice, thesis and an elective
        self.assertEqual({p: max(f[4] for f in filas if f[2] == p) for p in m.MALLAS}, {p: 5 for p in m.MALLAS})
        self.assertEqual(Counter(f[2] for f in filas), {"Educación Primaria Intercultural": 45, "Ingeniería Agroindustrial": 51, "Administración de Empresas": 62, "Ingeniería Civil": 58})
        self.assertEqual(len({(f[2], f[6]) for f in filas}), len(filas))
        self.assertFalse([f for f in filas if "lectivo" in f[6] or f[6] != " ".join(f[6].split())])


if __name__ == "__main__":
    unittest.main()
