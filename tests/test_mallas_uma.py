import unittest

from rumbo_scraper.paises import mallas_uma

PESTANAS = """<h3 class="bdt-ep-static-grid-tab-main-title">
 Ciclo 1 </h3> <div class="bdt-ep-static-grid-tab-excerpt"> <ul><li>Matemática I.</li><li>Inteligencia<br>Artificial.<br>Aplicada</li></ul></div>
<h3 class="bdt-ep-static-grid-tab-main-title"> Ciclo 2 </h3> <div class="bdt-ep-static-grid-tab-excerpt"> <ul><li>Ingeniería de<br>Métodos. I</li></ul></div>"""
TARJETAS = """<div class="elementor-testimonial__text"> <ul> <li>Biología <li>Inglés I. </li></ul> </div> </div>
<span class="elementor-testimonial__name">CICLO 1</span>
<div class="elementor-testimonial__text"> <ul> <li>Liderazgo. </li></ul> </div> <span class="elementor-testimonial__name">CICLO 2</span>"""


class MariaAuxiliadora(unittest.TestCase):
    def test_pestanas(self):
        self.assertEqual(mallas_uma.leer(PESTANAS), [(1, "Matemática I"), (1, "Inteligencia Artificial Aplicada"), (2, "Ingeniería de Métodos I")])

    def test_la_lista_va_antes_del_nombre_del_ciclo(self):
        self.assertEqual(mallas_uma.leer(TARJETAS), [(1, "Biología"), (1, "Inglés I"), (2, "Liderazgo")])


if __name__ == "__main__":
    unittest.main()
