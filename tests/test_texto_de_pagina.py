import json
import tempfile
import unittest
from pathlib import Path

from rumbo_scraper.database.exportar_catalogo import sin_texto_de_pagina


class TextoDePagina(unittest.TestCase):
    def test_sale_lo_que_nunca_es_materia_y_lo_ya_hallado_en_esa_carrera(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "t.json"
            ruta.write_text(json.dumps([{"universidad": "UNMdP", "carrera": "Gestión Cultural", "nombres": ["Recursos"]}]))
            filas = [{"carrera_o_programa": c, "nombre_materia": n} for c, n in (
                ("Gestión Cultural", "Jojobet Giriş"), ("Gestión Cultural", "Recursos"), ("Gestión Cultural", "Patrimonio Cultural"),
                ("Otra", "Recursos"), ("Otra", "Menú"), ("Otra", "Contactanos"), ("Otra", "Pornografía Infantil en Entornos Digitales"))]
            self.assertEqual([m["nombre_materia"] for m in sin_texto_de_pagina("UNMdP", filas, ruta)],
                             ["Patrimonio Cultural", "Recursos", "Menú", "Pornografía Infantil en Entornos Digitales"])


if __name__ == "__main__":
    unittest.main()
