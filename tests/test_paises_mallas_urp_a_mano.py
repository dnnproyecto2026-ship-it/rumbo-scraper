import unittest

from rumbo_scraper.paises.mallas_urp_a_mano import filas


class RicardoPalma(unittest.TestCase):
    def test_filas(self):
        todas = filas()
        for programa in ("Economía", "Turismo, Hotelería y Gastronomía"):
            suyas = [f for f in todas if f[2] == programa]
            self.assertEqual({f[5] for f in suyas}, {f"ciclo {n}" for n in range(1, 11)})
            self.assertEqual(len(suyas), len({f[6] for f in suyas}))


if __name__ == "__main__":
    unittest.main()
