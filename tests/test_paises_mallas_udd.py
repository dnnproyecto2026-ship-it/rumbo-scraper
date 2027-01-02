import unittest

from rumbo_scraper.paises.mallas_udd import malla


def p(texto, x0, top, size=6.5):
    return {"text": texto, "x0": x0, "x1": x0 + 20, "top": top, "bottom": top + size, "size": size}


def r(x0, top, ancho, alto):
    return {"x0": x0, "x1": x0 + ancho, "top": top, "bottom": top + alto, "width": ancho, "height": alto}


class Udd(unittest.TestCase):
    def setUp(self):
        self.rects = [r(60 + 73 * n, 40, 70, 26) for n in range(4)]
        self.palabras = []
        for n in range(1, 4):
            self.rects.append(r(60 + 73 * n, 74, 70, 2.8))
            self.palabras += [p("Historia", 60 + 73 * n, 79), p("Antigua", 60 + 73 * n, 87)]
        self.rects += [r(60, 105, 142, 2.8), r(60, 300, 290, 2.8)]
        self.palabras += [p("Taller", 60, 110), p("Créditos", 60, 305)]

    def test_la_barra_dice_el_semestre(self):
        self.assertEqual(malla(self.palabras, self.rects, []),
                         {1: ["Taller"], 2: ["Historia Antigua"], 3: ["Historia Antigua"], 4: ["Historia Antigua"]})

    def test_un_semestre_sin_materias_deja_afuera_la_malla(self):
        self.assertEqual(malla(self.palabras, [x for x in self.rects if x["top"] != 74 or x["x0"] < 270], []), {})

    def test_practica_entre_dos_semestres(self):
        chars = [{"text": c, "x0": 205, "top": 300 - 4 * i, "upright": False} for i, c in enumerate("Práctica Profesional")]
        self.assertIn("Práctica Profesional", malla(self.palabras, self.rects, chars)[2])

    def test_guion_de_corte_y_titulo_de_bloque(self):
        palabras = self.palabras + [p("Le-", 279, 110), p("vantamiento", 279, 118), p("ESPECIALIZACIÓN", 206, 110), p("EN:", 240, 110)]
        ciclos = malla(palabras, self.rects + [r(279, 105, 70, 2.8), r(206, 105, 70, 2.8)], [])
        self.assertEqual((ciclos[3], ciclos[4]), (["Historia Antigua"], ["Historia Antigua", "Levantamiento"]))

    def test_otra_tabla_a_la_derecha_no_cuenta(self):
        ciclos = malla(self.palabras + [p("Ajena", 500, 79)], self.rects + [r(500, 74, 70, 2.8)], [])
        self.assertEqual(ciclos[4], ["Historia Antigua"])


if __name__ == "__main__":
    unittest.main()
