import unittest

from PIL import Image, ImageDraw

from rumbo_scraper.paises.planes import _columnas


class Columnas(unittest.TestCase):
    def test_tabla_con_lineas(self):
        foto = Image.new("L", (600, 400), 255)
        dibujo = ImageDraw.Draw(foto)
        for x in (20, 60, 400, 580):
            dibujo.line((x, 20, x, 380), fill=0, width=2)
        self.assertEqual([(round(a, -1), round(b, -1)) for a, b in _columnas(foto)], [(60, 400), (400, 580)])

    def test_sin_lineas(self):
        self.assertEqual(_columnas(Image.new("L", (600, 400), 255)), [])


if __name__ == "__main__":
    unittest.main()
