import unittest

from rumbo_scraper.paises.mallas_columbia_py import anio, malla


def bloque(titulo, *materias):
    return f'<div class="container-button-tabs"> {titulo} </div><ul>' + "".join(f"<li>{m}</li>" for m in materias) + "</ul>"


class MallasColumbia(unittest.TestCase):
    def test_reads_each_semester_after_the_plan_heading(self):
        pagina = bloque("Requisitos", "Cédula") + '<h2 class="x">Plan de Estudio</h2>' + bloque("Primer Semestre", "Lógica &amp; Ética", "Optativa I") + bloque("Décimo Semestre", "<b>Derecho</b> Civil") + "<h2>Otros</h2><li>No</li>"
        self.assertEqual(malla(pagina), [(1, "Lógica & Ética"), (5, "Derecho Civil")])

    def test_subjects_in_paragraphs_with_a_hyphen(self):
        pagina = 'Plan de Estudio</h2><div class="container-button-tabs">Tercer Semestre</div><p style="x">- Matemática I: Álgebra</p><p><br>- Inglés <b>II</b> / T</p><p>Primer Semestre</p><p>* Nota</p><p>Taller optativo</p><div class="'
        self.assertEqual(malla(pagina), [(2, "Matemática I: Álgebra"), (2, "Inglés II")])

    def test_unknown_heading_stops(self):
        with self.assertRaises(ValueError):
            malla("Plan de Estudio</h2>" + bloque("Materias comunes", "Física"))

    def test_year_of_the_headings(self):
        self.assertEqual([anio(t) for t in ("Primer Semestre", "Séptimo Semestre", "Undécimo Semestre", "Décimo Segundo Semestre", "Segundo Año", "Anual")], [1, 4, 6, 6, 2, 0])
