import unittest

from rumbo_scraper.paises.mallas_web import clave, malla, titulo


def _celda(x):
    return f'<td><div class="td-content-wrapper"><div class="td-content">{x}</div></div></td>'


class MallasWeb(unittest.TestCase):
    def test_tabla_de_santa_maria(self):
        pagina = "".join(map(_celda, ["<b>1º Semestre</b>", "<ul><li>Matemática I</li><li>Física</li></ul>",
                                      '<span class="semestre">2º Semestre</span>', "<ul><li>Matemática II </li></ul>"]))
        self.assertEqual(malla(pagina), {1: ["Matemática I", "Física"], 2: ["Matemática II"]})

    def test_un_semestre_que_falta_deja_afuera_la_malla(self):
        self.assertEqual(malla(_celda("1º Semestre") + _celda("<ul><li>A</li></ul>") + _celda("3º Semestre")
                               + _celda("<ul><li>B</li></ul>")), {})

    def test_upds_repite_el_semestre_para_celulares(self):
        titulo = '<a class="elementor-toggle-title" tabindex="0">{}</a>'
        pagina = (titulo.format("1er. semestre") + "<h2>Derecho Civil I</h2><h2>1.º semestre</h2><h2>Derecho Civil I</h2>"
                  + titulo.format("2º semestre") + "<h2>Derecho Civil II</h2>" + titulo.format("Ver materias electivas")
                  + "<h2>Otra</h2>")
        self.assertEqual(malla(pagina), {1: ["Derecho Civil I"], 2: ["Derecho Civil II"]})

    def test_secciones_de_unab(self):
        semestre = ('<section class="malla-semestre"><h2 class="malla-semestre-titulo"> Semestre {} </h2>'
                    '<div class="malla-asignaturas">{}</div></section>')
        materia = ('<article class="malla-asignatura"><span class="malla-asignatura-numero"> {} </span>'
                   '<span class="malla-asignatura-nombre"> {} </span></article>')
        pagina = (semestre.format(1, materia.format(1, "Taller de Proyectos I") + materia.format(2, "Inglés I"))
                  + semestre.format(2, materia.format(3, "Construcción I: Materialización")))
        self.assertEqual(malla(pagina), {1: ["Taller de Proyectos I", "Inglés I"], 2: ["Construcción I: Materialización"]})
        self.assertEqual(titulo(pagina, "https://admision.unab.cl/malla/diseno-grafico/"), "diseno grafico")

    def test_clave(self):
        self.assertEqual(clave("INGENIERIA CIVIL EN BIOTECNOLOGIA"), clave("Ingeniería Civil en Biotecnología"))


if __name__ == "__main__":
    unittest.main()
