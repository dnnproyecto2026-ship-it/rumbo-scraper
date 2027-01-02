"""A page larger than an A0 is rendered to a capped size; any other keeps its resolution."""

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from rumbo_scraper.parsers.ocr import tamano


def _pdf(ruta, *medidas):
    # One pixel per point: the page's size in points is the picture's in pixels.
    hojas = [Image.new("1", medida, 1) for medida in medidas]
    hojas[0].save(ruta, "PDF", resolution=72, save_all=True, append_images=hojas[1:])
    return ruta


class PaginasGigantes(unittest.TestCase):
    def setUp(self):
        self._carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(self._carpeta.cleanup)
        self.ruta = Path(self._carpeta.name) / "a.pdf"

    def test_hasta_un_a0_conserva_su_resolucion(self):
        for medida in ((595, 842), (842, 1191), (2384, 3370)):
            _pdf(self.ruta, medida)
            self.assertEqual(tamano(self.ruta, 200), ["-r", "200"])
            self.assertEqual(tamano(self.ruta, 400), ["-r", "400"])

    def test_una_pagina_gigante_se_limita(self):
        self.assertEqual(tamano(_pdf(self.ruta, (3589, 2548)), 200), ["-scale-to", "6000"])
        self.assertEqual(tamano(_pdf(self.ruta, (595, 842), (3589, 2548)), 200), ["-scale-to", "6000"])

    def test_un_documento_ilegible_queda_como_antes(self):
        self.ruta.write_bytes(b"nada")
        self.assertEqual(tamano(self.ruta, 200), ["-r", "200"])


if __name__ == "__main__":
    unittest.main()
