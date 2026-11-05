import unittest

from rumbo_scraper.parsers.planes_sitios import plan_unsj_regimen


class PlanUnsjRegimenTest(unittest.TestCase):
    HTML = """<div><h4>PLAN DE ESTUDIO</h4>
<p>PRIMER AÑO<br />Introducción al Turismo Anual<br />Historia I Semestral (1º)<br />Idioma I (Inglés) Anual</p>
<p>SEGUNDO AÑO<br />Estadística Semestral (1º)<br />Promoción y Publicidad Semestral (2º) Idioma II (Inglés) Anual</p>
<h3>Noticias</h3><p>CONCIERTO ORQUESTA SINFÓNICA. 6 NOV</p></div>"""

    def test_terms_split_lines_and_news_end_the_list(self):
        self.assertEqual(plan_unsj_regimen(self.HTML), [
            ("Introducción al Turismo", 1), ("Historia I", 1), ("Idioma I (Inglés)", 1),
            ("Estadística", 2), ("Promoción y Publicidad", 2), ("Idioma II (Inglés)", 2),
        ])

    def test_year_gap_rejects_the_plan(self):
        self.assertEqual(plan_unsj_regimen(self.HTML.replace("SEGUNDO AÑO", "TERCER AÑO")), [])

    def test_no_plan_section(self):
        self.assertEqual(plan_unsj_regimen("<p>Hola</p>"), [])
