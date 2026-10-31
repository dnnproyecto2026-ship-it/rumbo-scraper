import unittest

from rumbo_scraper.parsers.planes_sitios import plan_unau

PAGINA = """
<main><h2>Plan de <br>Estudios | 2 años de Duración</h2>
<p>Primer Año</p><p>Primer Cuatrimestre</p><p>› Anatomía y Fisiología (ANUAL)</p><p>› Nutrición</p>
<p>Segundo Cuatrimestre</p><p>› Anatomía y Fisiología (ANUAL)</p><p>› Informática</p>
<p>Segundo Año</p><p>Primer Cuatrimestre</p><p>› Estadística</p><p>Segundo Cuatrimestre</p><p>› Inglés</p>
<p>Ver Plan de Estudio</p><p>Claustro Docente</p><p>› ARREDONDO DAVID</p></main>
"""


class PlanUnau(unittest.TestCase):
    def test_un_renglon_por_materia_y_la_anual_una_sola_vez(self):
        self.assertEqual(plan_unau(PAGINA), [
            ("Anatomía y Fisiología", 1), ("Nutrición", 1), ("Informática", 1), ("Estadística", 2), ("Inglés", 2)])

    def test_termina_en_los_enlaces_y_no_toma_al_claustro(self):
        self.assertNotIn("ARREDONDO DAVID", [n for n, _ in plan_unau(PAGINA)])

    def test_un_plan_sin_el_primer_anio_no_se_lee(self):
        self.assertEqual(plan_unau(PAGINA.replace("Primer Año", "Tercer Año")), [])

    def test_sin_plan_de_estudios(self):
        self.assertEqual(plan_unau("<p>Hola</p>"), [])


class TituloEnDosEncabezados(unittest.TestCase):
    def test_la_pagina_titulada_en_dos_h1_es_de_su_carrera(self):
        from rumbo_scraper.database.planes_documentos import _es_de_otra_carrera

        html = "<h1>Licenciatura en</h1><h1>Nutrición</h1>"
        self.assertFalse(_es_de_otra_carrera(html, "Licenciatura en Nutrición"))
        self.assertTrue(_es_de_otra_carrera(html, "Licenciatura en Kinesiología y Fisiatría"))
