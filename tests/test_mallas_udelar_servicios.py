import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_udelar_servicios as m


class ServiciosUdelar(unittest.TestCase):
    def test_creditos_y_repetidas(self):
        filas = m.filas()  # raises if a plan does not add up to what it declares
        self.assertEqual([k for k, n in Counter((f[2], f[4], f[6].lower()) for f in filas).items() if n > 1], [])
        self.assertEqual(len({f[2] for f in filas}), len(m.ANUALES) + len(m.SEMESTRALES) + 2)

    def test_una_suma_mala_se_rechaza(self):
        with self.assertRaises(ValueError):
            m.comprobar("x", 330, 329)


if __name__ == "__main__":
    unittest.main()
