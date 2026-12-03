import unittest

from rumbo_scraper.parsers import planes_posgrado_sitios as sitios


class PlanesDePosgradoDePrivadas(unittest.TestCase):
    def test_un_sitio_sin_lector_no_da_nada(self):
        self.assertEqual(sitios.plan_del_sitio("<p>x</p>", "https://ejemplo.edu.ar/m", "Maestría en X", lambda u: ""),
                         ([], "https://ejemplo.edu.ar/m"))
        self.assertEqual(sitios.fuentes_del_plan("<p>x</p>", "https://ejemplo.edu.ar/m", lambda u: ""), [])

    def test_una_pagina_sin_plan_en_un_sitio_con_lector_no_da_nada(self):
        url = "https://www.uces.edu.ar/posgrado/x"
        self.assertEqual(sitios.plan_del_sitio("<p>sin plan</p>", url, "Maestría en X", lambda u: ""), ([], url))


if __name__ == "__main__":
    unittest.main()
