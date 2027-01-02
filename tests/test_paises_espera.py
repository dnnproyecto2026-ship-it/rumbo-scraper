import tempfile
import unittest
from pathlib import Path
from unittest import mock

from rumbo_scraper.paises import planes


def fila(programa, materia):
    return dict(zip(planes.COLUMNAS, ("CHL", "1", programa, "grado", "1", "semestre 1", materia, "https://x.cl/a.pdf")))


class Espera(unittest.TestCase):
    def test_carrera_con_una_dudosa_no_entra(self):
        filas = [fila("A", "Física"), fila("A", "Químca"), fila("B", "Física")]
        with tempfile.TemporaryDirectory() as d, mock.patch.object(planes, "leer_tsv", return_value=filas), \
                mock.patch.object(planes, "verificar", return_value=([filas[0], filas[2]], [filas[1]])), \
                mock.patch.object(planes, "RAIZ", Path(d)), mock.patch.object(planes, "RECHAZADAS", Path(d) / "r.tsv"), \
                mock.patch.object(planes, "_psql", return_value="COMMIT\n") as psql:
            planes.cargar(Path("x"), True, set(), Path(d) / "e.tsv")
            cargado, espera = psql.call_args_list[0].args[0], (Path(d) / "e.tsv").read_text()
        self.assertIn("CHL,1,B,grado", cargado)
        self.assertNotIn("CHL,1,A,grado", cargado)
        self.assertEqual([l.split("\t")[2] for l in espera.splitlines()], ["programa", "A", "A"])


if __name__ == "__main__":
    unittest.main()
