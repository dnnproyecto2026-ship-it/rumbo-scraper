import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_amazonia_boliviana as m


class AmazoniaBoliviana(unittest.TestCase):
    def test_cuentas_y_sin_repetidas(self):
        filas = m.filas()
        self.assertEqual(Counter(f[2] for f in filas), {"Administración de Empresas": 39, "Auditoría": 39})
        self.assertEqual(len({(f[2], f[6]) for f in filas}), len(filas))
        self.assertEqual({f[5] for f in filas}, {f"semestre {n}" for n in range(1, 8)})


if __name__ == "__main__":
    unittest.main()
