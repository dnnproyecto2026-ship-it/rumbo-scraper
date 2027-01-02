import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_uruguay_enlazadas as m


class Enlazadas(unittest.TestCase):
    def test_creditos_y_repetidas(self):
        filas = m.filas()  # raises if a semester does not add up
        self.assertEqual([k for k, n in Counter((f[2], f[6].lower()) for f in filas).items() if n > 1], [])
        self.assertEqual(sum(m.CARRERAS[0][3]), 286)
        self.assertEqual(Counter(f[2] for f in filas)["Licenciatura en Diseño de Paisaje"], 29)

    def test_una_suma_mala_se_rechaza(self):
        with self.assertRaises(ValueError):
            m.leer("x", "x", "u", [7], ["Laboratorio 6"])


if __name__ == "__main__":
    unittest.main()
