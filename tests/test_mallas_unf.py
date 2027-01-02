import unittest

from rumbo_scraper.paises import mallas_unf as m


def p(texto, x, y, ancho=20):
    return {"text": texto, "x0": x, "x1": x + ancho, "top": y, "bottom": y + 8}


class Unf(unittest.TestCase):
    def test_columna_por_caja(self):
        palabras = [p("CICLO", 40, 10), p("I", 64, 10, 4), p("CICLO", 180, 10), p("II", 204, 10, 6),
                    p("Inglés", 20, 60), p("V", 44, 60, 5), p("Teoría", 160, 60), p("económica", 160, 70), p("23", 20, 90), p("Créditos", 44, 90), p("suelta", 20, 91)]
        cajas = [(5, 50, 120, 86), (6, 51, 121, 87), (145, 50, 260, 86), (145, 90, 260, 126)]
        self.assertEqual(m.leer(palabras, cajas), ([(1, "Inglés V"), (2, "Teoría económica")], ["suelta"]))

    def test_administracion_por_codigo(self):
        texto = "A10240   Administración I     A1014   A105E2   Habilidades directivas   Ninguno\nA10540   Analítica de datos para la gestión i   Ninguno\n"
        self.assertEqual(m.por_codigo(texto), [(2, "Administración I"), (5, "Analítica de datos para la gestión I")])


if __name__ == "__main__":
    unittest.main()
