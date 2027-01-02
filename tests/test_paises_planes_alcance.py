import tempfile
import unittest
from pathlib import Path
from unittest import mock

from rumbo_scraper.paises import planes

FILA = {"pais": "CHL", "codigo_institucion": "1", "programa": "DERECHO", "nivel": "grado", "anio": "1", "periodo": "",
        "nombre_materia": "Civil I", "fuente_url": "https://x"}


class Alcance(unittest.TestCase):
    def cargar(self, filas):
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "a.tsv"
            columnas = list(filas[0])
            ruta.write_text("\n".join("\t".join(f) for f in [columnas, *[[x[c] for c in columnas] for x in filas]]) + "\n")
            with mock.patch.object(planes, "verificar", lambda f, a: (f, [])), \
                    mock.patch.object(planes, "_psql", return_value="ok") as psql, mock.patch("builtins.print"):
                planes.cargar(ruta, True, set())
        return [c.args[0] for c in psql.call_args_list if "insert" in c.args[0]]

    def test_cada_fila_va_a_su_tabla(self):
        general, alcance = self.cargar([{**FILA, "modalidad": "", "sede": ""}, {**FILA, "nombre_materia": "Civil II", "modalidad": "distancia", "sede": ""}])
        self.assertIn("into paises_materias ", general)
        self.assertNotIn("Civil II", general)
        self.assertIn("into paises_materias_alcance ", alcance)
        self.assertIn("Civil II,https://x,distancia,", alcance)

    def test_el_plan_especial_no_recibe_el_del_regular(self):
        for sql in self.cargar([{**FILA, "modalidad": "", "sede": ""}, {**FILA, "modalidad": "distancia", "sede": ""}]):
            self.assertIn("plan (especial|regular de continuidad)|sin estudiantes nuevos", sql)

    def test_sin_columnas_de_alcance_todo_es_general(self):
        self.assertEqual(len(self.cargar([FILA])), 1)

    def test_un_nombre_con_su_descripcion_no_es_materia(self):
        self.assertFalse(planes.parece_materia("Instalaciones Eléctricas Descripción: Ciertos requerimientos"))
        self.assertFalse(planes.parece_materia("A" * 151))
        self.assertTrue(planes.parece_materia("Técnica de Análisis de Casos: Litigios II"))
        self.assertFalse(planes.parece_materia("de software I"))
        self.assertFalse(planes.parece_materia("Turismo Cultural y Gestión del"))
        self.assertTrue(planes.parece_materia("Laboratorio de Electrónica A"))
        self.assertTrue(planes.parece_materia("Editorial y Publicaciones Digitales"))

    def test_modalidad_desconocida(self):
        with self.assertRaises(SystemExit):
            self.cargar([{**FILA, "modalidad": "online", "sede": ""}])


if __name__ == "__main__":
    unittest.main()
