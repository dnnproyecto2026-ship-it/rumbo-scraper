import tempfile
import unittest
from pathlib import Path
from unittest import mock

from rumbo_scraper.database import verificar_catalogo as vc


class UnaSolaLectura(unittest.TestCase):
    def test_un_documento_escaneado_se_lee_una_vez_y_queda_guardado(self):
        with tempfile.TemporaryDirectory() as carpeta, \
                mock.patch.object(vc, "LECTURAS_POR_OCR", Path(carpeta)), \
                mock.patch.dict(vc._LEIDOS, clear=True), \
                mock.patch.object(vc, "_leer_pdf", return_value=("salud mental", True)) as leer:
            self.assertEqual(vc._texto_del_pdf(b"uno"), "salud mental")
            self.assertEqual(vc._texto_del_pdf(b"uno"), "salud mental")
            vc._LEIDOS.clear()
            self.assertEqual(vc._texto_del_pdf(b"uno"), "salud mental")
            self.assertEqual(leer.call_count, 1)


if __name__ == "__main__":
    unittest.main()
