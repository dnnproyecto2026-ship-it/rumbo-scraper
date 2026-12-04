import json
import tempfile
import unittest
from pathlib import Path

from rumbo_scraper.database.verificar_catalogo import _en_carpeta_enlazada


class Fuentes:
    sitio_web = "https://www.unlar.edu.ar"

    def __init__(self, html):
        self.html = html

    def leer(self, url):
        return {"ok": True, "html": self.html, "texto": ""}


class CarpetaOficial(unittest.TestCase):
    def test_vale_el_archivo_listado_mientras_la_pagina_enlace_la_carpeta(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "c.json"
            ruta.write_text(json.dumps({"unlar": {"pagina": "https://www.unlar.edu.ar/", "carpeta": "CARPETA1",
                                                  "archivos": ["abc-1"]}}))
            enlaza = Fuentes('<a href="https://drive.google.com/drive/folders/CARPETA1">Guía</a>')
            archivo = "https://drive.google.com/uc?export=download&id=abc-1"
            self.assertTrue(_en_carpeta_enlazada(enlaza, "unlar", archivo, ruta))
            self.assertFalse(_en_carpeta_enlazada(enlaza, "unlar", archivo + "x", ruta))
            self.assertFalse(_en_carpeta_enlazada(enlaza, "otra", archivo, ruta))
            self.assertFalse(_en_carpeta_enlazada(Fuentes("<p>sin enlace</p>"), "unlar", archivo, ruta))


if __name__ == "__main__":
    unittest.main()
