import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_udelar_derecho as m


class DerechoUdelar(unittest.TestCase):
    def test_creditos_y_repetidas(self):
        filas = m.filas()  # raises if a block does not add up
        self.assertEqual([k for k, n in Counter((f[2], f[4], f[6].lower()) for f in filas).items() if n > 1], [])
        self.assertEqual([sum(b[2] for b in c[2]) for c in m.CARRERAS], [400, 405, 194])

    def test_una_suma_mala_se_rechaza(self):
        with self.assertRaises(ValueError):
            m.leer("x", "u", [(1, "semestre 1", 7, "Laboratorio 6")])


if __name__ == "__main__":
    unittest.main()
