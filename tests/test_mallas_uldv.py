import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_uldv_a_mano as m


class LeonardoDaVinci(unittest.TestCase):
    def test_materias_por_ciclo_como_en_el_pdf(self):
        por = Counter((f[2], f[5]) for f in m.filas())
        self.assertEqual([n for (p, _), n in por.items() if "Administración" in p], [4, 5, 6, 5, 5, 5, 5, 5])
        self.assertEqual([n for (p, _), n in por.items() if "Educación" in p], [4, 4, 6, 6, 5, 6, 5, 4])

    def test_ninguna_repetida(self):
        self.assertFalse([k for k, n in Counter((f[2], f[6].lower()) for f in m.filas()).items() if n > 1])


if __name__ == "__main__":
    unittest.main()
