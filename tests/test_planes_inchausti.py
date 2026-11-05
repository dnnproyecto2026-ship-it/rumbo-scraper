import unittest

from rumbo_scraper.parsers.planes_sitios import plan_inchausti

PAGINA = """<div><h2>Plan de estudios</h2>
<div>Código -- Asignatura</div><div>Régimen</div><div>CE 1 I -- Física Aplicada I</div><div>Cuatrimestral</div><div>2 | 30</div><div>-</div>
<div>PA 2 I -- Cría Bovina</div><div>Anual</div>
<div>Código -- Asignatura</div><div>CE 5 II -- Física Aplicada II</div><div>CE 1 I</div>
<div>Código -- Asignatura</div><div>PV 8 II -- Producción de Maíz, Sorgo y otros</div>
<footer>GA 9 I -- Otra cosa</footer></div>"""


class PlanInchaustiTest(unittest.TestCase):
    def test_year_is_the_block_position(self):
        self.assertEqual(plan_inchausti(PAGINA), [
            ("Física Aplicada I", 1), ("Cría Bovina", 1),
            ("Física Aplicada II", 2),
            ("Producción de Maíz, Sorgo y otros", 3),
        ])


if __name__ == "__main__":
    unittest.main()
