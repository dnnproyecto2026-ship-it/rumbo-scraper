import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_utp_a_mano as m


class Utp(unittest.TestCase):
    def test_ciclos_y_cantidades(self):
        filas = m.filas()
        self.assertEqual({(f[2], f[5]) for f in filas}, {(p, f"ciclo {c}") for p in m.MALLAS for c in range(1, 11)})
        self.assertEqual(Counter(f[2] for f in filas), {"Administración y Recursos Humanos": 55, "Comunicación Corporativa": 55})
        self.assertEqual(len({(f[2], f[6]) for f in filas}), len(filas))


if __name__ == "__main__":
    unittest.main()
