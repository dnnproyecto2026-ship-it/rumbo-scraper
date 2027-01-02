import unittest

from rumbo_scraper.paises.mallas_unibe_uap_py import uap, unibe


class MallasUnibeUap(unittest.TestCase):
    def test_unibe_years_and_lists(self):
        pagina = ("<li>Menú</li><p>El plan curricular está sujeto a modificaciones</p><p><strong>Primer año</strong></p><ul><li>Derecho Romano I.</li></ul><ul><li>Optativa I</li></ul>"
                  "<p>segundo año </p><ul><li>Lengua <b>Guaraní</b> (FC)</li><li>Práctica Profesional I</li></ul><ul><li>Reglamento <a href=x>Tesina</a></li><li>Informes</li></ul>")
        self.assertEqual(unibe(pagina), [(1, "Derecho Romano I"), (2, "Lengua Guaraní")])

    def test_unibe_year_out_of_order_stops(self):
        with self.assertRaises(ValueError):
            unibe("sujeto a modificaciones</p><p>Primer año</p><li>Física</li><p>tercer año</p>")

    def test_uap_tabs_by_semester(self):
        pagina = ('<button id="malla-tab-0" x>1° Semestre</button><button id="malla-tab-1" x>4° Semestre</button>'
                  '<div id="malla-panel-0" x><ul><li>Guaraní</li></ul></div><div id="malla-panel-1" hidden=""><ul><li>Física &amp; Calor</li><li>Pasantía I</li></ul></div>')
        self.assertEqual(uap(pagina), [(1, "Guaraní"), (2, "Física & Calor")])
