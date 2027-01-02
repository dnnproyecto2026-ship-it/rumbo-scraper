import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_udelar_fing as m


class IngenieriaUdelar(unittest.TestCase):
    def test_creditos_y_repetidas(self):
        filas = m.filas()  # raises if a plan does not add up to what it declares
        self.assertEqual([k for k, n in Counter((f[2], f[6].lower()) for f in filas).items() if n > 1], [])
        self.assertEqual({f[2]: 0 for f in filas}.keys(), {p[0] for p in m.PLANES + m.SIN_CREDITOS} | {"Ingeniería Civil"})

    def test_anio_del_semestre(self):
        self.assertEqual({(f[4], f[5]) for f in m.filas() if f[2] == "Ingeniería Química"},
                         {((n + 1) // 2, f"semestre {n}") for n in range(1, 11)})


if __name__ == "__main__":
    unittest.main()
