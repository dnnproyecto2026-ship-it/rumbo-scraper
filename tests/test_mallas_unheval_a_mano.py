import re
import unittest

from rumbo_scraper.paises import mallas_unheval_a_mano as m


class UnhevalAMano(unittest.TestCase):
    def test_los_creditos_suman_y_no_hay_repetidas(self):
        for carrera, (_, texto) in m.CARRERAS.items():
            cursos, mal = m.leer(texto)
            self.assertEqual(mal, [], carrera)
            nombres = [n for _, n in cursos]
            self.assertEqual(len(nombres), len(set(nombres)), carrera)
            self.assertFalse([n for n in nombres if re.search(r"(?i)\b(tesis|internado|electivo)\b", n)], carrera)


if __name__ == "__main__":
    unittest.main()
