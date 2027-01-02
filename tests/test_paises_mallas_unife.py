import unittest

from rumbo_scraper.paises.mallas_unife import limpio, unir


class Unife(unittest.TestCase):
    def test_une_las_cajas_partidas(self):
        self.assertEqual(unir(["LÓGICA", "NUTRICIÓN", "DE", "CARBOHIDRATOS", "S I S T E M A S E L E C T R ÓNICOS D IG IT A LE S"]),
                         ["LÓGICA", "Nutrición de carbohidratos", "Sistemas electrónicos digitales"])

    def test_limpio(self):
        self.assertEqual(limpio("TRADUCCIÓN TÉCNICO- CIENTÍFICA INGLÉS"), "Traducción técnico-científica inglés")
        self.assertEqual(limpio("IA PARA ABOGADOS"), "IA para abogados")


if __name__ == "__main__":
    unittest.main()
