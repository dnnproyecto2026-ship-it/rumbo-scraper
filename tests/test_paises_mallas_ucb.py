import unittest

from rumbo_scraper.paises.mallas_ucb import armar, declaradas, ultima


def p(texto, x, y, fuente="Semibold"):
    return {"text": texto, "x0": x, "x1": x + 20, "top": y, "bottom": y + 6, "fontname": fuente}


CELDAS = [(0, 100 + 40 * n, 30, 140 + 40 * n) for n in range(6)]
NUMEROS = [p(str(n + 1), 5, 115 + 40 * n, "Bold") for n in range(6)]
CAJAS = [(40, 100 + 40 * n, 120, 130 + 40 * n) for n in range(6)]
NOMBRES = [w for n in range(6) for w in (p("DER-112/", 60, 102 + 40 * n, "Cond"), p("Derecho", 50, 109 + 40 * n), p("Civil", 50, 116 + 40 * n))]


class Ucb(unittest.TestCase):
    def test_total_declarado(self):
        texto = ("Para graduarse, el estudiante debe acreditar: • 40 asignaturas obligatorias • 2 asignaturas libres. El estudiante puede "
                 "escoger asignaturas de otras áreas• 3 asignaturas de Formación Humano Cristiana • 2 Talleres de Grado• Aprobar "
                 "el inglés • 30 asignaturas obligatorias")
        self.assertEqual(declaradas(texto), {47, 40})
        self.assertEqual(declaradas("sin total"), set())

    def test_cada_caja_va_a_su_semestre(self):
        self.assertEqual(armar(NUMEROS + NOMBRES, CAJAS, CELDAS), {n: ["Derecho Civil"] for n in range(1, 7)})

    def test_el_requisito_en_negrita_no_es_del_nombre(self):
        requisito = [p("Req:", 50, 122), p("CPA-331", 72, 122)]
        self.assertEqual(armar(NUMEROS + NOMBRES + requisito, CAJAS, CELDAS)[1], ["Derecho Civil"])

    def test_lo_dudoso_no_se_lee(self):
        self.assertEqual(armar(NUMEROS + NOMBRES + [p("Suelta", 200, 110)], CAJAS, CELDAS), {})
        self.assertEqual(armar(NUMEROS + NOMBRES + [p("COD", 210, 110, "Cond")], CAJAS + [(190, 100, 260, 130)], CELDAS), {})
        self.assertEqual(armar(NUMEROS[1:] + NOMBRES, CAJAS, CELDAS), {})

    def test_la_malla_mas_nueva(self):
        self.assertEqual(ultima('<a href="b.pdf">Malla Curricular 2026</a><a class="x" href="a.pdf"><b>Malla curricular 2027</b></a>'), "a.pdf")


if __name__ == "__main__":
    unittest.main()
