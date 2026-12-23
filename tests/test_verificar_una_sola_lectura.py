import os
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



class FalloViejo(unittest.TestCase):
    def _fuentes(self, carpeta):
        fuentes = vc.Fuentes.__new__(vc.Fuentes)
        fuentes.sitio_web, fuentes.leidas = "https://www.unsj.edu.ar", {}
        return fuentes

    def test_un_fallo_de_hace_mas_de_una_semana_se_vuelve_a_pedir_una_vez(self):
        url = "https://www.unsj.edu.ar/plan.pdf"
        with tempfile.TemporaryDirectory() as carpeta, mock.patch.object(vc, "CACHE", Path(carpeta)), \
                mock.patch.object(vc, "PAUSA", 0):
            archivo = Path(carpeta) / (vc.hashlib.md5(url.encode()).hexdigest() + ".json")
            archivo.write_text('{"ok": false, "html": "", "texto": ""}')
            fuentes = self._fuentes(carpeta)
            leida = {"ok": True, "html": "", "texto": "semantica"}
            with mock.patch.object(vc.Fuentes, "_traer", return_value=leida) as traer:
                self.assertFalse(fuentes.leer(url)["ok"])
                traer.assert_not_called()
                vieja = vc.time.time() - vc.REINTENTO - 60
                os.utime(archivo, (vieja, vieja))
                fuentes.leidas.clear()
                self.assertTrue(fuentes.leer(url)["ok"])
                traer.assert_called_once_with(url, esperas=(0,))


if __name__ == "__main__":
    unittest.main()
