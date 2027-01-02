import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw, ImageFont

from rumbo_scraper import verificacion
from rumbo_scraper.paises import mallas_ueb, mallas_upb, planes


class Upb(unittest.TestCase):
    def test_todos_los_planes_se_leen(self):
        cuentas = {p[0]: len(mallas_upb.leer(*p)) for p in mallas_upb.PLANES}
        self.assertEqual(len(cuentas), 14)
        self.assertEqual(cuentas["Administración de Empresas"], 60)  # the grid says 65, five of them electives
        self.assertEqual(cuentas["Ingeniería Civil"], 61)  # 65 less four electives

    def test_una_caja_de_menos_se_rechaza(self):
        with self.assertRaises(ValueError):
            mallas_upb.leer("p", "x", "1 [3]: A; B")

    def test_las_electivas_no_se_cargan(self):
        self.assertEqual([f[6] for f in mallas_upb.leer("p", "x", "1 [3]: A; Electiva I; B")], ["A", "B"])


class Ueb(unittest.TestCase):
    def test_todos_los_planes_se_leen(self):
        cuentas = {p[0]: len(mallas_ueb.leer(*p)) for p in mallas_ueb.PLANES}
        self.assertEqual(len(cuentas), 15)
        self.assertEqual(cuentas["Laboratorio Clínico"], 33)  # "33 obligatorias"

    def test_los_creditos_tienen_que_sumar(self):
        with self.assertRaises(ValueError):
            mallas_ueb.leer("p", "grado", "x", "1 [9]: A 4; B 4")
        self.assertEqual([f[6] for f in mallas_ueb.leer("p", "grado", "x", "1 [9]: A 4; Electiva 5")], ["A"])


class Foto(unittest.TestCase):
    def setUp(self):
        dibujo = Image.new("RGB", (1200, 400), "white")
        letra = ImageFont.load_default(size=40)
        for i, nombre in enumerate(("FISIOLOGIA HUMANA", "DERECHO ROMANO")):
            ImageDraw.Draw(dibujo).text((80, 80 + 120 * i), nombre, fill="black", font=letra)
        salida = io.BytesIO()
        dibujo.save(salida, "JPEG")
        self.foto = salida.getvalue()

    def test_se_guarda_como_imagen_y_solo_dice_lo_que_dice(self):
        hecho = mock.Mock(returncode=0, stdout=self.foto + b"200")
        with tempfile.TemporaryDirectory() as carpeta, mock.patch.object(planes, "CACHE", Path(carpeta)), \
                mock.patch.object(planes.subprocess, "run", return_value=hecho):
            documento = planes.descargar("https://x/plan")
            self.assertEqual(documento.suffix, ".jpg")
        texto = verificacion.plano(planes.texto_de_foto(self.foto))
        self.assertTrue(verificacion.dice(texto, "Fisiología humana"))
        self.assertTrue(verificacion.dice(texto, "Derecho romano"))
        self.assertFalse(verificacion.dice(texto, "Derecho penal"))

    def test_un_nombre_en_dos_renglones_se_junta_y_dos_cajas_no(self):
        def palabra(x, y, texto):
            return "\t".join(["5"] + ["1"] * 5 + [str(x), str(y), str(len(texto) * 20), "30", "90", texto])
        tsv = "\n".join(["titulos", palabra(100, 100, "BOTANICA"), palabra(700, 100, "QUIMICA"), palabra(100, 140, "GENERAL"),
                         palabra(100, 260, "FISICA")])
        self.assertEqual(planes._renglones_y_cajas(tsv)[1].splitlines(), ["BOTANICA GENERAL", "QUIMICA", "FISICA"])


if __name__ == "__main__":
    unittest.main()
