import unittest

from rumbo_scraper.parsers.planes_sitios import plan_nutricion_fcm


_PAGINA = """<html><body><main>
<h2>Plan de Estudio 2024</h2>
<p>ASIGNATURAS</p>
<p>Ingreso</p><p>1° año</p><p>2° año</p><p>3° año</p><p>4° año</p><p>5° año</p>
<p>Ciclo de Iniciación a los Estudios Universitarios de Nutrición</p>
<p>1° año</p><p>1° cuatrimestre</p><p>Bioquímica estructural</p><p>Antropología alimentaria</p>
<p>2° cuatrimestre</p><p>Bioquímica dinámica</p>
<p>2° año</p><p>1° cuatrimestre</p><p>Nutrición y alimentación en el adulto</p>
<p>Optativa I:</p><p>Iniciativa Emprendedora</p>
<p>Optativa I:</p><p>Nutrición Aplicada a la Actividad Física y el Deporte</p>
<p>3° año</p><p>Nutrición clínica pediátrica</p>
<p>4° año</p><p>Tecnología de los alimentos</p>
<p>5° año</p><p>Tesis</p>
<p>Plan de Correlatividades</p><p>Bioquímica dinámica</p>
</main></body></html>"""


class PlanNutricionFcm(unittest.TestCase):
    def test_materias_por_anio_sin_terminos_ni_rotulos_de_optativa(self):
        self.assertEqual(plan_nutricion_fcm(_PAGINA), [
            ("Bioquímica estructural", 1), ("Antropología alimentaria", 1), ("Bioquímica dinámica", 1),
            ("Nutrición y alimentación en el adulto", 2), ("Iniciativa Emprendedora", 2),
            ("Nutrición Aplicada a la Actividad Física y el Deporte", 2),
            ("Nutrición clínica pediátrica", 3), ("Tecnología de los alimentos", 4), ("Tesis", 5)])

    def test_sin_todos_los_anios_no_es_el_plan(self):
        self.assertEqual(plan_nutricion_fcm(_PAGINA.replace("2° año", "")), [])
