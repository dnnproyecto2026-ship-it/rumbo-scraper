import unittest

from rumbo_scraper.paises.mallas_upsa import malla


def p(texto, x0, top):
    return {"text": texto, "x0": x0, "x1": x0 + 20, "top": top, "bottom": top + 8}


class Upsa(unittest.TestCase):
    def setUp(self):
        self.palabras, self.cajas = [], []
        for n in range(4):
            x = 26 + 54 * n
            self.palabras += [p("SEMESTRE", x + 5, 120), p(f"0{n + 1}", x + 15, 130), p("Cálculo", x + 5, 170), p("I", x + 5, 180)]
            self.cajas.append({"x0": x, "x1": x + 51, "top": 157, "bottom": 204, "width": 51, "height": 47})

    def test_una_materia_por_caja(self):
        self.assertEqual(malla(self.palabras, self.cajas), {n: ["Cálculo I"] for n in range(1, 5)})

    def test_semestre_sin_materias(self):
        self.assertEqual(malla(self.palabras, self.cajas[:3]), {})


if __name__ == "__main__":
    unittest.main()
