import unittest

from rumbo_scraper.paises.mallas_upap import clave, malla

PAGINA = (
    '<li data-tab-id="2"  ><i class="x" ></i>Perfil</li><li data-tab-id="3"  ><i class="x" ></i>Malla Curricular</li>'
    '<div class="gdlr-core-tab-featurev-content-wrap gdlr-core-js "  data-tab-id="2" ><p>PRIMER CURSO<br />No es materia</p></div>'
    '<div class="gdlr-core-tab-featurev-content-wrap gdlr-core-js "  data-tab-id="3" ><p><strong>PRIMER CURSO<br /></strong>Álgebra I<br />'
    'Enfermería En Salud De La Mujer<br />Optativa I</p><p><strong>Segundo curso</strong><br />Física II<br />Tutoría de Tesis I<br />Trabajo Social</p></div>'
    '<div class="gdlr-core-tab-featurev-content-wrap gdlr-core-js "  data-tab-id="4" ><p>Ámbito laboral</p></div>'
)


class MallasUpap(unittest.TestCase):
    def test_reads_only_the_grid_tab_by_course(self):
        self.assertEqual(malla(PAGINA), [(1, "Álgebra I"), (1, "Enfermería en Salud de la Mujer"), (2, "Física II"), (2, "Trabajo Social")])

    def test_page_without_grid_gives_nothing(self):
        self.assertEqual(malla("<p>PRIMER CURSO<br />Álgebra</p>"), [])

    def test_names_compare_without_accents_or_dashes(self):
        self.assertEqual(clave("Licenciatura en Comunicación Bilingüe Castellano – Inglés"), clave("licenciatura-en-comunicacion-bilingue-castellano-ingles"))
