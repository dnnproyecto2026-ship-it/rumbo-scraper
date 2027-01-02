import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_eatri_a_mano import filas


class MallasEatri(unittest.TestCase):
    def test_cuantas_y_sin_repetidas(self):
        self.assertEqual([52, 30, 54], list(Counter(f[2] for f in filas()).values()))
        self.assertEqual([], [k for k, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])

    def test_el_trimestre_10_es_de_cuarto_anio(self):
        self.assertEqual({4}, {f[4] for f in filas() if f[5] == "trimestre 10"})


if __name__ == "__main__":
    unittest.main()
