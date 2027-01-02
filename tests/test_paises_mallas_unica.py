import unittest

from rumbo_scraper.paises.mallas_unica import de_sumilla, fila, materias


def p(texto, x0, top, ancho=30):
    return {"text": texto, "x0": x0, "x1": x0 + ancho, "top": top, "bottom": top + 10}


class Unica(unittest.TestCase):
    def test_fila_con_celdas_vacias(self):
        self.assertEqual(fila(["", "2", "", "DERECHO\nROMANO", "NO APLICA", "Específico", "Obligatorio", "32"]), (2, "DERECHO ROMANO", "Obligatorio"))
        self.assertIsNone(fila(["TOTAL", "20", "", "", "", ""]))

    def test_electivas_tesis_y_practicas_no_se_cargan(self):
        filas = [(1, "ÁLGEBRA", "Obligatorio"), (9, "TÓPICOS", "Electivo"), (9, "PROYECTO DE TESIS", "Obligatorio"), (10, "PRÁCTICAS PRE – PROFESIONALES", "Obligatorio")]
        self.assertEqual(materias(filas), [(1, "Álgebra")])

    def test_sumilla_en_dos_renglones(self):
        palabras = [p("1.2", 50, 100), p("Curso:", 70, 100, 35), p("Lenguaje", 160, 95), p("y", 200, 96, 5), p("Comunicación", 160, 106),
                    p("1.3", 300, 100), p("Código:", 320, 100), p("1P35105", 380, 100), p("1.4", 50, 125), p("1.7", 300, 140), p("Curso:", 330, 140), p("Obligatorio", 380, 140)]
        self.assertEqual(de_sumilla(palabras, 0), (10, "Lenguaje y Comunicación", "Obligatorio"))


if __name__ == "__main__":
    unittest.main()
