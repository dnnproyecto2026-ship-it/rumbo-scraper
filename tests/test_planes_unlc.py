import unittest

from rumbo_scraper.parsers.planes_sitios import plan_unlc

PAGINA = """
<main><p>El plan de estudios también abordará otras cosas.</p>
<h3>Plan de estudios</h3>
<p>PRIMER AÑO</p><p>· lntroducción a la lngeniería</p><p>· Cálculo l</p><p>· Física ll</p>
<p>SEGUNDO AÑO</p><p>· ldioma lnglés</p><p>· Álgebra ll</p><p>· Optativa</p><p>· Optativa ll</p>
<p>OPTATIVAS</p><p>· Presas</p>
<p>TÍTULO A OTORGAR</p><p>Ingeniero/a</p></main>
"""


class PlanUnlc(unittest.TestCase):
    def test_la_i_mayuscula_escrita_como_ele(self):
        self.assertEqual(plan_unlc(PAGINA), [
            ("Introducción a la Ingeniería", 1), ("Cálculo I", 1), ("Física II", 1), ("Idioma Inglés", 2), ("Álgebra II", 2)])

    def test_un_plan_con_otro_error_de_tipeo_no_se_lee(self):
        self.assertEqual(plan_unlc(PAGINA.replace("Presas", "Presas").replace("Cálculo l", "Climatologla")), [])

    def test_sin_plan_de_estudios(self):
        self.assertEqual(plan_unlc("<p>Hola</p>"), [])

    def test_los_puntos_como_vinetas_y_el_renglon_sin_vineta(self):
        html = "<p>Plan de estudios</p><p>PRIMER AÑO</p><p>. Álgebra</p><p>Tesis Final de Carrera</p><p>TÍTULO A OTORGAR</p>"
        self.assertEqual(plan_unlc(html), [("Álgebra", 1), ("Tesis Final de Carrera", 1)])


class UltimoAnio(unittest.TestCase):
    def test_un_ultimo_anio_con_una_sola_materia_es_una_pagina_cortada(self):
        html = ("<p>Plan de estudios</p><p>PRIMER AÑO</p><p>· Álgebra</p><p>· Cálculo I</p>"
                "<p>SEGUNDO AÑO</p><p>· Práctica III</p><p>TÍTULO A OTORGAR</p>")
        self.assertEqual(plan_unlc(html), [])
