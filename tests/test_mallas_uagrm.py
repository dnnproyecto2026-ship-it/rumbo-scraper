import unittest

from rumbo_scraper.paises import mallas_uagrm as u


class MallasUagrm(unittest.TestCase):
    def setUp(self):
        self.por_programa = {}
        for f in u.filas():
            self.por_programa.setdefault((f[2], f[3]), []).append(f)

    def test_un_plan_por_programa_y_anios_sin_huecos(self):
        self.assertEqual(len(self.por_programa), len(u.PLANES))
        for programa, filas in self.por_programa.items():
            anios = {f[4] for f in filas}
            self.assertEqual(anios, set(range(1, max(anios) + 1)), programa)
            self.assertLessEqual(max(anios), 3 if programa[1] == "tecnicatura" else 5, programa)

    def test_sin_repetidas_ni_electivas(self):
        for programa, filas in self.por_programa.items():
            nombres = [f[6].lower() for f in filas]
            self.assertEqual(len(nombres), len(set(nombres)), programa)
            self.assertFalse([n for n in nombres if "electiva" in n or "modalidad de grad" in n], programa)

    def test_solo_fuentes_de_la_universidad(self):
        self.assertTrue(all(f[7].startswith((u.WEB, u.ARCHIVOS)) for f in u.filas()))


if __name__ == "__main__":
    unittest.main()
