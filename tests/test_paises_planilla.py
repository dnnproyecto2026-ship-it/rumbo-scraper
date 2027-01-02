import tempfile
import unittest
from pathlib import Path

import openpyxl

from rumbo_scraper.paises.planes import texto_de, tipo_de


class PlanillaTest(unittest.TestCase):
    def test_celdas(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "malla.xlsx"
            libro = openpyxl.Workbook()
            libro.active.append(["Derecho Romano I", 3, None, "Derecho Penal"])
            libro.save(ruta)
            self.assertEqual(tipo_de(ruta.read_bytes()), "xlsx")
            self.assertEqual(texto_de(ruta).split("\n"), ["Derecho Romano I", "3", "Derecho Penal"])

    def test_otro_zip_no_es_planilla(self):
        self.assertEqual(tipo_de(b"PK\x03\x04 word/document.xml"), "html")


if __name__ == "__main__":
    unittest.main()
