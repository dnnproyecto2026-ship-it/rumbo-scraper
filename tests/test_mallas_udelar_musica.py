import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_udelar_musica as m


class MusicaUdelar(unittest.TestCase):
    def test_creditos_y_repetidas(self):
        filas = m.filas()  # raises if an option does not add up to what the plan declares
        cuantas = Counter((f[2], f[4], f[6].lower()) for f in filas)
        self.assertEqual([k for k, n in cuantas.items() if n > 1], [])
        self.assertEqual(len({f[2] for f in filas}), 6)

    def test_musica_solo_lleva_lo_comun(self):
        comunes = {f[6] for f in m.filas() if f[2] == "Licenciatura en Música"}
        self.assertIn("Lectoescritura musical", comunes)
        self.assertNotIn("Composición", comunes)


if __name__ == "__main__":
    unittest.main()
