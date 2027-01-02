import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_um as m


class Montevideo(unittest.TestCase):
    def test_creditos_y_repetidas(self):
        filas = m.filas()  # raises if a semester or the total does not add up
        self.assertEqual([k for k, n in Counter((f[2], f[4], f[6].lower()) for f in filas).items() if n > 1], [])
        self.assertEqual(len({f[2] for f in filas}), len(m.CARRERAS))

    def test_una_suma_mala_se_rechaza(self):
        with self.assertRaises(ValueError):
            m.leer("x", "u", 6, [7], ["Laboratorio 6"])


if __name__ == "__main__":
    unittest.main()
