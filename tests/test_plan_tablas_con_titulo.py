import unittest

from rumbo_scraper.parsers import planes_sitios
from rumbo_scraper.database.planes_disenos import DISENOS


class DisenosDeSantaFe(unittest.TestCase):
    def test_las_carreras_registradas_tienen_un_lector(self):
        for carrera in ("Profesorado de Historia", "Profesorado de Biología", "Profesorado de Matemática"):
            url, lector = DISENOS["Santa Fe"][carrera]
            self.assertIn("infd.edu.ar", url)
            self.assertTrue(callable(lector))
        self.assertTrue(planes_sitios.plan_tablas_pdf_con_titulo.ruta)


if __name__ == "__main__":
    unittest.main()
