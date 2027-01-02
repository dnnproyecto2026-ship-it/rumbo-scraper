import unittest

from rumbo_scraper.paises import mallas_uch as m


def p(texto, x, y):
    return {"text": texto, "x0": x, "x1": x + 10, "top": y, "bottom": y + 8}


class Uch(unittest.TestCase):
    def test_lee_por_caja(self):
        palabras = [p("CICLO", 40, 10), p("01", 40, 25), p("CICLO", 140, 10), p("02", 140, 25),
                    p("Biología", 20, 60), p("Celular", 20, 70), p("P", 85, 85), p("Bioquímica", 120, 60), p("v", 185, 85)]
        cajas = [(0, 50, 93, 110), (100, 50, 193, 110), (100, 51, 193, 111), (0, 5, 500, 40)]
        self.assertEqual(m.leer([(palabras, cajas)]), [(1, "Biología Celular"), (2, "Bioquímica")])


if __name__ == "__main__":
    unittest.main()
