import unittest

from rumbo_scraper.database.completar_duraciones import _ucalp
from rumbo_scraper.parsers.planes_sitios import plan_ucalp

# A career page whose tagline ("Plan de estudio innovador") is also an h2
# naming the plan, before the plan's own "Plan de Estudios" section.
PAGINA = ("<h2>Enseñanza personalizada. Plan de estudio innovador</h2><h2>Perfil de título</h2>"
          "<ul><li>Capacidad para interpretar las indicaciones</li></ul>"
          "<h2>Plan de Estudios</h2><strong>Res. CS 206/21</strong><h6>1er año</h6>"
          "<strong>Primer Cuatrimestre</strong><ul><li>Anatomía Odontológica (C)</li><li>Radiología (C)</li></ul>"
          "<strong>Segundo Cuatrimestre</strong><ul><li>Bioseguridad (C)</li></ul>"
          "<h6>2do año</h6><ul><li>Práctica Profesional Supervisada (C)</li></ul><h3>La Plata</h3>")


class PlanUcalp(unittest.TestCase):
    def test_el_encabezado_del_plan_no_es_el_eslogan(self):
        self.assertEqual(plan_ucalp(PAGINA), [
            ("Anatomía Odontológica", 1), ("Radiología", 1), ("Bioseguridad", 1),
            ("Práctica Profesional Supervisada", 2)])

    def test_regimen_sin_el_nombre_y_electivas_aparte(self):
        pagina = ("<h2>Plan de estudios</h2><h6>1er AÑO</h6><ul><li>Proyecto I Anual</li>"
                  "<li>Física Aplicada Semestral</li><li>Electiva 1 Semestral</li></ul>"
                  "<h6>ELECTIVAS</h6><ul><li>Croquis y bocetos</li></ul><h3>La Plata</h3>")
        self.assertEqual(plan_ucalp(pagina), [("Proyecto I", 1), ("Física Aplicada", 1)])

    def test_pagina_sin_plan(self):
        self.assertEqual(plan_ucalp("<html></html>"), [])


class DuracionUcalp(unittest.TestCase):
    def test_duracion_del_encabezado(self):
        pagina = ('<div class="carrera-header-data"><ul><li><i></i><p>2 Años</p></li>'
                  '<li><p>Presencial</p></li></ul></div>')
        self.assertEqual(_ucalp(pagina), 2.0)

    def test_sin_encabezado(self):
        self.assertIsNone(_ucalp("<p>4 Años</p>"))


if __name__ == "__main__":
    unittest.main()
