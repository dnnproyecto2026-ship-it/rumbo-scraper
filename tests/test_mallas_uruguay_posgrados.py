import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_uruguay_posgrados as m


class PosgradosUruguay(unittest.TestCase):
    def test_horas_y_repetidas(self):
        filas = m.filas()  # raises if a block does not add up
        repetidas = [k for k, n in Counter((f[1], f[2], f[6].lower()) for f in filas).items() if n > 1]
        self.assertEqual(repetidas, [])
        self.assertEqual(len({(f[1], f[2]) for f in filas}), len(m.PLANES))


if __name__ == "__main__":
    unittest.main()
