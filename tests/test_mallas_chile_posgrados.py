import re
import unittest

from rumbo_scraper.paises.mallas_chile_posgrados_a_mano import anio_y_periodo, filas


class PosgradosChileTest(unittest.TestCase):
    def test_el_anio_sale_solo_de_lo_que_dice_la_malla(self):
        self.assertEqual(anio_y_periodo("semestre 3, mención X"), (2, "semestre 3, mención X"))
        self.assertEqual(anio_y_periodo("a2 trimestre 4"), (2, "trimestre 4"))
        self.assertEqual(anio_y_periodo("a1"), (1, ""))
        self.assertEqual(anio_y_periodo("bimestre 5"), ("", "bimestre 5"))

    def test_sin_casilleros_ni_repetidas(self):
        todas = filas()
        self.assertEqual(len(todas), len(set(todas)))
        self.assertTrue(all(f[6] and f[7].startswith("https://") for f in todas))
        self.assertFalse([f[6] for f in todas if re.match(
            r"(?i)(electivo|optativo|curso optativo|tesis|pasant|proyecto de grado)", f[6])])


if __name__ == "__main__":
    unittest.main()
