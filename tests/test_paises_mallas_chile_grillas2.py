"""The readers of Universidad Arturo Prat and Universidad de Playa Ancha, on small made-up pieces."""
import unittest

from PIL import Image, ImageDraw

from rumbo_scraper.paises import mallas_unap, mallas_upla

AZUL, BLANCO, VERDE = (76, 157, 214), (255, 255, 255), (160, 210, 170)


class ArturoPrat(unittest.TestCase):
    def test_dos_materias_impresas_como_una(self):
        self.assertEqual(mallas_unap.nombres_de("Formación Personal y Profesional Sistemas Operativos y Redes Computacionales."),
                         ("Formación Personal y Profesional", "Sistemas Operativos y Redes Computacionales"))

    def test_punto_final_y_numerales(self):
        self.assertEqual(mallas_unap.nombres_de("Anatomía  l ."), ("Anatomía I",))
        self.assertEqual(mallas_unap.nombres_de("Kinesiología Cardiorespiratorio ||"), ("Kinesiología Cardiorrespiratorio II",))

    def test_electivos_y_menciones_no_son_materias(self):
        for texto in ("Electivo I", "Mención IV (A-B-C)"):
            self.assertTrue(mallas_unap.NO_SON.search(texto), texto)


class PlayaAncha(unittest.TestCase):
    def _imagen(self):
        im = Image.new("RGB", (560, 400), BLANCO)
        d = ImageDraw.Draw(im)
        for k in range(5):
            x = 10 + 110 * k
            d.rectangle((x, 160, x + 99, 175), fill=AZUL)
            for n in range(2):
                d.rectangle((x, 185 + 50 * n, x + 99, 225 + 50 * n), fill=VERDE)
        d.rectangle((10, 300, 319, 340), fill=VERDE)  # of semesters 1 to 3
        return im

    def test_cajas_de_un_semestre(self):
        columnas, cajas = mallas_upla.cajas_de(self._imagen())
        self.assertEqual(len(columnas), 5)
        self.assertEqual([k for k, *_ in cajas], [0, 0, 1, 1, 2, 2, 3, 3, 4, 4])

    def test_numerales(self):
        for leido, nombre in (("Taller 111: Diseño Editorial", "Taller III: Diseño Editorial"), ("Geometría Descriptiva |", "Geometría Descriptiva I"),
                              ("Materiales Il", "Materiales II"), ("Fotogrametría |!", "Fotogrametría II"), ("| Dibujo de Detalles", "Dibujo de Detalles")):
            self.assertEqual(mallas_upla.nombre(leido), nombre)

    def test_un_1_con_su_2_queda_como_esta(self):
        self.assertEqual(mallas_upla.nombre("Historia 1: Europa", {"Historia 1: Europa", "Historia 2: Asia"}), "Historia 1: Europa")


if __name__ == "__main__":
    unittest.main()
