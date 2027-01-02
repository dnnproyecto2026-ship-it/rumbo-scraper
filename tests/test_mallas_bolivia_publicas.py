import tempfile
import unittest
from pathlib import Path

from rumbo_scraper.paises import mallas_emi, mallas_umss, planes
from rumbo_scraper.paises.acentos import con_acentos


def _fila(nivel, codigo, nombre, electiva=""):
    return f"<tr><td>{nivel}</td><td>{codigo}</td><td>{nombre}</td><td>REGULAR</td><td>{electiva}</td><td>X</td></tr>"


class Umss(unittest.TestCase):
    def test_obligatorias_por_semestre(self):
        filas = "".join(_fila("ABCD"[k % 4], 1301001 + k, f"TALLER NUMERO {k}") for k in range(24))
        pagina = "<b>Código: 109401</b><table>" + filas + _fila("D", 1301090, "FINANZAS VI", "S") + "</table>"
        leidas = mallas_umss.leer("x", "grado", "109401", pagina)
        self.assertEqual(len(leidas), 24)  # the elective one is left out
        self.assertEqual({(f[4], f[5]) for f in leidas}, {(1, "semestre 1"), (1, "semestre 2"), (2, "semestre 3"), (2, "semestre 4")})

    def test_otra_carrera_se_rechaza(self):
        with self.assertRaises(ValueError):
            mallas_umss.leer("x", "grado", "109401", "Código: 999999")


class Emi(unittest.TestCase):
    PAGINA = "const malla9Semestres = [" + ",".join(f'[{{ id: "A{k}", name: "Materia {k}", req: ["A1"] }}, null]' for k in range(9)) \
        + '];\nconst malla10Semestres = [[{ id: "Z", name: "Otra" }]];'

    def test_solo_la_malla_de_ingresantes(self):
        self.assertEqual([f[6] for f in mallas_emi.leer("x", [("u", self.PAGINA)])], [f"Materia {k}" for k in range(9)])

    def test_sedes_distintas_se_rechazan(self):
        with self.assertRaises(ValueError):
            mallas_emi.leer("x", [("u", self.PAGINA), ("v", self.PAGINA.replace("Materia 3", "Distinta"))])


class Lectura(unittest.TestCase):
    def test_pagina_latin1_y_malla_dibujada(self):
        with tempfile.TemporaryDirectory() as d:
            vieja, nueva = Path(d) / "a.html", Path(d) / "b.html"
            vieja.write_bytes("<p>DISEÑO</p>".encode("latin-1"))
            nueva.write_text('<script>x = [{ id: "1", name: "Cálculo I" }]; var oculto = "Nada";</script>', encoding="utf-8")
            self.assertIn("DISEÑO", planes.texto_de(vieja))
            self.assertIn("Cálculo I", planes.texto_de(nueva))
            self.assertNotIn("Nada", planes.texto_de(nueva))

    def test_acentos(self):
        self.assertEqual(con_acentos("ANALISIS MATEMATICO II"), "Análisis matemático II")
        self.assertEqual(con_acentos("HISTORIA DE BOLIVIA"), "Historia de Bolivia")


if __name__ == "__main__":
    unittest.main()
