import unittest

from rumbo_scraper.parsers.planes_sitios import plan_dngu_codigo


def _fila(y, codigo, digito, nombre, regimen="Cuatrimestral"):
    """A row as the PDF lays it out: the code's two lines around the centre, the name's lines
    centred on it, the regimen on the centre."""
    palabras = [{"text": codigo, "x0": 109, "x1": 132, "top": y - 5.5},
                {"text": digito, "x0": 118, "x1": 123, "top": y + 5.5},
                {"text": regimen, "x0": 248, "x1": 302, "top": y}]
    lineas = nombre.split("/")
    for numero, linea in enumerate(lineas):
        palabras.append({"text": linea, "x0": 150, "x1": 220, "top": y + (numero - (len(lineas) - 1) / 2) * 11})
    return palabras


def _pagina(filas, titulos=()):
    cabecera = [{"text": "REGIMEN", "x0": 256, "x1": 294, "top": 165}, {"text": "SEMANAL", "x0": 305, "x1": 344, "top": 173},
                {"text": "TOTAL", "x0": 352, "x1": 379, "top": 173}]
    return cabecera + [p for f in filas for p in f] + [
        {"text": t, "x0": 108, "x1": 170, "top": y} for y, t in titulos]


class PlanDnguCodigoTest(unittest.TestCase):
    def test_names_centred_over_several_lines_go_to_their_row(self):
        filas = [_fila(200, "31310", "1", "BIOLOGÍA HUMANA"),
                 _fila(240, "31310", "2", "INTRODUCCIÓN A LA/ADMINISTRACIÓN Y/GESTIÓN"),
                 _fila(290, "31310", "3", "PSICOLOGÍA")]
        materias = plan_dngu_codigo([_pagina(filas, [(180, "PRIMER AÑO")])])
        self.assertEqual([n for n, _ in materias], ["Biología Humana", "Introducción a la Administración y Gestión", "Psicología"])
        self.assertEqual({a for _, a in materias}, {1})

    def test_a_year_that_disagrees_with_the_code_leaves_no_plan(self):
        filas = [_fila(200, "31320", "1", "BIOLOGÍA HUMANA")]
        self.assertEqual(plan_dngu_codigo([_pagina(filas, [(180, "PRIMER AÑO")])]), [])


if __name__ == "__main__":
    unittest.main()
