import unittest

from rumbo_scraper.paises import mallas_ude as m


def pagina(*semestres):
    return "<body><h2>Plan de estudios</h2>" + "".join(
        f"<h4>{t}</h4><ul>" + "".join(f"<li>{n}</li>" for n in ns) + "</ul>" for t, ns in semestres) + "<h3>Otra</h3></body>"


BUENA = (("Primer semestre", ["Programación I", "Electiva Técnica I"]), ("Segundo semestre", ["&Aacute;lgebra <b>Lineal</b>"]),
         ("Tercer semestre", ["Programación I", "Redes."]), ("Cuarto semestre", ["Proyecto"]))


class Ude(unittest.TestCase):
    def test_materias_por_semestre_sin_huecos_ni_repetidas(self):
        filas = m.filas_de("X", "grado", pagina(*BUENA), "u", 2)
        self.assertEqual([(f[4], f[5], f[6]) for f in filas],
                         [(1, "semestre 1", "Programación I"), (1, "semestre 2", "Álgebra Lineal"),
                          (2, "semestre 3", "Redes"), (2, "semestre 4", "Proyecto")])

    def test_plan_incompleto_no_entra(self):
        self.assertEqual(m.malla(pagina(BUENA[0], BUENA[2])), {})
        self.assertEqual(m.malla(pagina(("Primer semestre", []), BUENA[1])), {})
        self.assertEqual(m.filas_de("X", "grado", pagina(*BUENA), "u", 4), [])

    def test_por_anio_corta_en_el_formulario(self):
        solapa = '<div id="tab-{}-ano" role="tabpanel" x><ul><li>{}</li></ul>{}</div>'
        texto = "<body>" + solapa.format("primera", "Anatomía", "") + solapa.format("segundo", "Física", "") + solapa.format(
            "tercer", "Salud", "<h3>Contáctenos para más</h3><ul><li>youtube</li></ul>") + "</body>"
        self.assertEqual(m.malla_por_anio(texto), {1: ["Anatomía"], 2: ["Física"], 3: ["Salud"]})


if __name__ == "__main__":
    unittest.main()
