import unittest

from rumbo_scraper.paises.uruguay import sin_marca_obs


class MarcaObsTest(unittest.TestCase):
    def test_reconoce_la_marca_pegada_y_separada(self):
        self.assertEqual(sin_marca_obs("Maestría en Educación y SociedadObs"), ("Maestría en Educación y Sociedad", True))
        self.assertEqual(sin_marca_obs("Contador Obs"), ("Contador", True))

    def test_no_toca_nombres_comunes(self):
        self.assertEqual(sin_marca_obs("Obstetra Partera"), ("Obstetra Partera", False))


if __name__ == "__main__":
    unittest.main()
