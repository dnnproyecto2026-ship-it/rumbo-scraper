import io
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from rumbo_scraper.paises import planes


class PdfDibujado(unittest.TestCase):
    def test_solo_el_que_no_tiene_texto(self):
        with tempfile.TemporaryDirectory() as carpeta:
            dibujo = Path(carpeta, "malla.pdf")
            Image.new("RGB", (400, 200), "white").save(dibujo, "PDF")
            paginas = planes._paginas_dibujadas(dibujo)
            self.assertEqual(len(paginas), 1)
            self.assertEqual(Image.open(io.BytesIO(paginas[0])).width, 2600)
            original, planes._paginas_escritas = planes._paginas_escritas, lambda _: ["Cálculo I"]
            try:
                self.assertEqual(planes._paginas_dibujadas(dibujo), [])
                planes._paginas_escritas = lambda _: ["\x1a\x1b\xad \x0e\x11"]
                self.assertEqual(len(planes._paginas_dibujadas(dibujo)), 1)
                planes._paginas_escritas = lambda _: ["1MBOJ öDBDJØO " * 40]
                self.assertEqual(len(planes._paginas_dibujadas(dibujo)), 1)
            finally:
                planes._paginas_escritas = original


    def test_una_hoja_dibujada_junto_a_una_escrita(self):
        with tempfile.TemporaryDirectory() as carpeta:
            dibujo = Path(carpeta, "malla.pdf")
            hojas = [Image.new("RGB", (80, 40), "white") for _ in range(2)]
            hojas[0].save(dibujo, "PDF", save_all=True, append_images=hojas[1:])
            original, planes._paginas_escritas = planes._paginas_escritas, lambda _: ["Ponderaciones", ""]
            try:
                self.assertEqual(len(planes._paginas_dibujadas(dibujo)), 1)
            finally:
                planes._paginas_escritas = original

    def test_hasta_seis_paginas(self):
        with tempfile.TemporaryDirectory() as carpeta:
            for n, leidas in ((6, 6), (7, 0)):
                dibujo = Path(carpeta, f"{n}.pdf")
                hojas = [Image.new("RGB", (80, 40), "white") for _ in range(n)]
                hojas[0].save(dibujo, "PDF", save_all=True, append_images=hojas[1:])
                self.assertEqual(len(planes._paginas_dibujadas(dibujo)), leidas)


class LetrasCodificadas(unittest.TestCase):
    CASTELLANO = "Planificación y Control de Mantenimiento Industrial Modelos de Gestión de la Calidad " * 8

    def test_codigos_de_una_fuente(self):
        corrida = "".join(chr(ord(c) - 31) if c.isalpha() and ord(c) < 128 else c for c in self.CASTELLANO)
        self.assertTrue(planes.legible(self.CASTELLANO))
        self.assertFalse(planes.legible(corrida))

    def test_pocas_palabras_se_toman_como_estan(self):
        self.assertTrue(planes.legible("Malla Curricular Derecho"))


if __name__ == "__main__":
    unittest.main()
