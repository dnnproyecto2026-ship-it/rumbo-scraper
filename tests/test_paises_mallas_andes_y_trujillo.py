import unittest

from rumbo_scraper.paises import mallas_uct_trujillo as uct
from rumbo_scraper.paises import mallas_upla_peru as upla


class Andes(unittest.TestCase):
    def test_celdas(self):
        def palabra(texto, x0, top):
            return {"text": texto, "x0": x0, "x1": x0 + 20, "top": top, "bottom": top + 8}

        numeros = [{"text": "01", "x0": 50, "x1": 75, "top": 110, "bottom": 135}]
        cajas = [(80, 105, 150, 140), (155, 105, 225, 140), (230, 105, 300, 140), (80, 300, 150, 340)]
        palabras = [palabra("Física", 85, 112), palabra("general", 85, 120), palabra("Ética", 160, 112), palabra("Túneles", 85, 310)]
        self.assertEqual(upla.celdas(numeros, cajas, palabras), [(1, "Física general"), (1, "Ética")])


class Trujillo(unittest.TestCase):
    def test_ciclos(self):
        self.assertEqual(uct.ciclos([(358, "ÉTICA"), (385, "FÍSICA"), (406, "GENERAL"), (495, "QUÍMICA")]), [["ÉTICA", "FÍSICA GENERAL"], ["QUÍMICA"]])

    def test_palabra_cortada(self):
        self.assertEqual(uct.ciclos([(300, "DEPORTE Y RE-"), (327, "CREACIÓN"), (354, "ÉTICA")]), [["DEPORTE Y RECREACIÓN", "ÉTICA"]])

    def test_comunes(self):
        mallas = {"presencial": [["ÉTICA", "FÍSICA"], ["PROYECTO BIM", "ELECTIVO 1: REDES"]], "semipresencial": [["ÉTICA"], ["FÍSICA", "PROYECTO BIM", "ELECTIVO 1: REDES"]]}
        self.assertEqual(uct.comunes(mallas), [(1, "Ética"), (2, "Proyecto BIM")])


if __name__ == "__main__":
    unittest.main()
