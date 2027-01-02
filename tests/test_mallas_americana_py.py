import unittest

from rumbo_scraper.paises.mallas_americana_py import leer

PAGINA = """<button aria-controls="plan-panel-curriculum">Malla</button><div id="plan-panel-curriculum"><div class="tab-bar">
<button class="tab-btn active" type="button">1.º año</button><button class="tab-btn" type="button">{}.º año</button></div>
<div class="tab-pane active"><ul><li>Álgebra &amp; Lógica</li><li>Optativa I</li></ul></div><div class="tab-pane"><ul><li>Química</li><li>Optativo II</li></ul></div></div>
<div id="plan-panel-electives"><li>Arbitraje</li></div>"""


class AmericanaTest(unittest.TestCase):
    def test_materias_por_anio(self):
        self.assertEqual(leer(PAGINA.format(2)), [(1, "Álgebra & Lógica"), (2, "Química")])

    def test_anios_fuera_de_orden(self):
        with self.assertRaises(ValueError):
            leer(PAGINA.format(3))


if __name__ == "__main__":
    unittest.main()
