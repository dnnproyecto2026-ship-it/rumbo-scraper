import unittest

from rumbo_scraper.paises.wiener import _lineas, _seguir


class Wiener(unittest.TestCase):
    def test_lineas_de_una_columna(self):
        p = lambda t, x, y: {"text": t, "x0": x, "top": y}
        lineas = _lineas([p("I", 60, 10.4), p("Tecnológica", 20, 22), p("Inglés", 20, 10)])
        self.assertEqual([[q["text"] for q in linea] for linea in lineas], [["Inglés", "I"], ["Tecnológica"]])

    def test_un_nombre_que_se_pasa_de_la_columna(self):
        p = lambda t, x0, x1: {"text": t, "x0": x0, "x1": x1, "top": 10}
        todas = [p("Producción", 0, 40), p("de", 42, 50), p("Animales", 52, 80), p("Inglés", 110, 130)]
        self.assertEqual([q["text"] for q in _seguir(todas[:1], todas)], ["Producción", "de", "Animales"])


if __name__ == "__main__":
    unittest.main()
