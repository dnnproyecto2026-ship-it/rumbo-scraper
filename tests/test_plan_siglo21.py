import unittest

from rumbo_scraper.parsers.planes_sitios import plan_siglo21

PAGINA = """
<div class="study-plan__curriculum">
 <h3><button class="study-plan__tab is-active">1° año</button></h3>
 <h3><button class="study-plan__tab">2° año</button></h3>
 <h3><button class="study-plan__tab">Extras</button></h3>
 <div class="study-plan__panel-wrapper"><div class="study-plan__panel">
  <h3 class="study-plan__content-title">Primer año</h3>
  <div class="study-plan__content"><p><strong>Primer Cuatrimestre</strong></p>
   <ul><li><p>Álgebra y Geometría</p></li><li><p>Lógica Simbólica</p></li></ul>
   <p><strong>Segundo Cuatrimestre</strong></p><ul><li><p>Cálculo Avanzado</p></li></ul></div>
 </div></div>
 <div class="study-plan__panel-wrapper"><div class="study-plan__panel">
  <div class="study-plan__content"><p><strong>Tercer Cuatrimestre</strong></p>
   <ul><li><p>Bases de Datos I</p></li></ul></div>
 </div></div>
 <div class="study-plan__panel-wrapper"><div class="study-plan__panel">
  <div class="study-plan__content"><ul><li>Práctica Solidaria</li><li>Materias Electivas</li></ul></div>
 </div></div>
</div>
"""


class PlanSiglo21(unittest.TestCase):
    def test_panel_por_anio_sin_extras(self):
        self.assertEqual(plan_siglo21(PAGINA), [
            ("Álgebra y Geometría", 1), ("Lógica Simbólica", 1), ("Cálculo Avanzado", 1),
            ("Bases de Datos I", 2)])

    def test_titulo_por_anio_sin_materias_adicionales(self):
        pagina = ("<h2>Conocé nuestro plan de estudio</h2><h6>Primer año</h6><strong>Primer Cuatrimestre</strong>"
                  "<ul><li>Análisis de Datos</li><li>Idioma Extranjero I</li></ul><h6>Segundo año</h6>"
                  "<ul><li>Base de Datos II</li></ul><h6>Materias adicionales</h6>"
                  "<ul><li>Práctica Solidaria</li><li>Materias electivas</li></ul><h2>Otra sección</h2>")
        self.assertEqual(plan_siglo21(pagina), [("Análisis de Datos", 1), ("Idioma Extranjero I", 1),
                                                ("Base de Datos II", 2)])

    def test_materia_repetida_no_es_un_plan(self):
        repetida = PAGINA.replace("Bases de Datos I", "Lógica Simbólica")
        self.assertEqual(plan_siglo21(repetida), [])

    def test_pagina_sin_plan(self):
        self.assertEqual(plan_siglo21("<html></html>"), [])


if __name__ == "__main__":
    unittest.main()
