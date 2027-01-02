import unittest

from rumbo_scraper.paises import mallas_las_americas as m


class LasAmericas(unittest.TestCase):
    def test_diez_ciclos_y_sin_repetidas(self):
        for carrera, texto in m.CARRERAS.items():
            nombres = [n for _, n in m.filas(texto)]
            self.assertEqual({c for c, _ in m.filas(texto)}, set(range(1, 11)), carrera)
            self.assertEqual(len(nombres), len(set(nombres)), carrera)


if __name__ == "__main__":
    unittest.main()
