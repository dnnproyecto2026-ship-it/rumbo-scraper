import unittest

from rumbo_scraper.database.planes_documentos import _FUERA_DEL_PLAN


class EncabezadoDeDiseno(unittest.TestCase):
    def test_el_encabezado_de_la_pagina_no_es_materia(self):
        self.assertTrue(_FUERA_DEL_PLAN.search("Diseño Curricular"))
        self.assertFalse(_FUERA_DEL_PLAN.search("Diseño curricular y organización escolar"))
        self.assertFalse(_FUERA_DEL_PLAN.search("Didáctica y currículum"))


if __name__ == "__main__":
    unittest.main()
