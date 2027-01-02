import unittest

from rumbo_scraper.paises.mallas_udla import malla, pdf_de


def p(texto, x0, top, size=8.0):
    return {"text": texto, "x0": x0, "x1": x0 + 20, "top": top, "bottom": top + size, "size": size}


def barra(x0, top):
    return {"x0": x0, "x1": x0 + 4, "top": top, "bottom": top + 26, "width": 4, "height": 26}


class Udla(unittest.TestCase):
    def setUp(self):
        self.palabras, self.rects = [], []
        for n in range(4):
            x = 101 + 96 * n
            self.palabras += [p("SEMESTRE", x, 104, 12), p(str(n + 1), x + 60, 104, 12), p("Salud", x + 1, 125), p("Pública", x + 1, 133),
                              p("Ética", x + 1, 164)]
            self.rects += [barra(x - 6, 121), barra(x - 6, 154)]

    def test_una_materia_por_barra(self):
        self.assertEqual(malla(self.palabras, self.rects), {n: ["Salud Pública", "Ética"] for n in range(1, 5)})

    def test_una_palabra_sin_barra_deja_afuera_la_malla(self):
        self.assertEqual(malla(self.palabras + [p("Suelta", 102, 148)], self.rects + [barra(95, 200)]), {})

    def test_de_dos_superpuestas_vale_la_ultima(self):
        palabras = self.palabras + [p("Electivo", 102, 163), p("III", 125, 163)]
        self.assertEqual(malla(palabras, self.rects + [barra(95, 156)])[1], ["Salud Pública", "Electivo III"])

    def test_la_modalidad_no_es_parte_del_nombre(self):
        self.assertEqual(malla(self.palabras + [p("SP", 150, 125, 7.0)], self.rects)[1], ["Salud Pública", "Ética"])

    def test_el_pdf_de_la_carrera(self):
        u = "https://admision.udla.cl/wp-content/uploads/2021/06/"
        enlaces = [u + "Derecho-UDLA-2027.pdf", u + "Agronomia-Continuidad-de-Estudios-UDLA-2027.pdf", u + "Agronomia.pdf",
                   u + "Agronomia-UDLA-2027.pdf"]
        self.assertEqual(pdf_de("agronomia", enlaces), enlaces[3])
        self.assertIsNone(pdf_de("psicologia", enlaces))


if __name__ == "__main__":
    unittest.main()
