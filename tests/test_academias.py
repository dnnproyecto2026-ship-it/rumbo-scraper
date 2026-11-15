import unittest

from rumbo_scraper.spiders.academias import anios


class Anios(unittest.TestCase):
    def test_lee_los_anios(self):
        self.assertEqual(anios("4 años"), 4.0)
        self.assertEqual(anios("Duración cuatro años"), 4.0)
        self.assertEqual(anios("dos años y medio"), 2.5)

    def test_sin_duracion_no_inventa(self):
        self.assertIsNone(anios("Ciclo anual"))
        self.assertIsNone(anios(None))


if __name__ == "__main__":
    unittest.main()
