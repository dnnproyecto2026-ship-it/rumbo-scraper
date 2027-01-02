import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw

from rumbo_scraper.paises import planes


class Recortes(unittest.TestCase):
    def test_manchas_separa_los_recuadros(self):
        dibujo = Image.new("L", (600, 300), 255)
        lapiz = ImageDraw.Draw(dibujo)
        lapiz.rectangle((30, 30, 90, 60), fill=0)
        lapiz.rectangle((102, 30, 150, 60), fill=0)  # a word of the same box
        lapiz.rectangle((300, 180, 420, 240), fill=0)
        cajas = sorted(planes._manchas(dibujo, 18, 12))
        self.assertEqual(len(cajas), 2)
        self.assertTrue(cajas[0][0] <= 30 and cajas[0][2] >= 150)
        self.assertTrue(cajas[1][0] <= 300 and cajas[1][3] >= 240)

    def test_una_foto_webp_se_guarda_y_se_lee_como_foto(self):
        contenido = io.BytesIO()
        Image.new("RGB", (40, 40), "white").save(contenido, "WEBP")
        with tempfile.TemporaryDirectory() as carpeta:
            documento = Path(carpeta) / "x.webp"
            documento.write_bytes(contenido.getvalue())
            with mock.patch.object(planes, "texto_de_foto", return_value="Hidráulica I") as leer:
                self.assertEqual(planes.texto_de(documento), "Hidráulica I")
            leer.assert_called_once()


if __name__ == "__main__":
    unittest.main()
