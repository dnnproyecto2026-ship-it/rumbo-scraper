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

    def test_a_first_row_centred_over_two_lines_and_a_note_under_the_last_row(self):
        # (Page two of UADER's Actividad Física y Deporte: the first row's name starts on the code's line,
        # and the last row is followed by a note with no code.)
        filas = [_fila(200, "31410", "9", "GIMNASIA DEPORTIVA Y/SU DIDÁCTICA I"),
                 _fila(228, "31411", "0", "PRÁCTICAS EDUCATIVAS/NO FORMALES"),
                 _fila(256, "31411", "1", "BÁSQUET Y SU/DIDÁCTICA")]
        nota = [{"text": "PRÁCTICAS", "x0": 134, "x1": 186, "top": 300}, {"text": "TERRITORIALES", "x0": 134, "x1": 205, "top": 311}]
        pagina = _pagina(filas, [(180, "PRIMER AÑO")]) + nota
        materias = plan_dngu_codigo([pagina])
        self.assertEqual([n for n, _ in materias], ["Gimnasia Deportiva y Su Didáctica I", "Prácticas Educativas No Formales", "Básquet y Su Didáctica"])

    def test_a_heading_past_the_regimen_column_and_a_row_with_no_code_or_regimen(self):
        # (UADER's Laboratorio / Bioimágenes: "PRIMER CICLO. PRIMER AÑO" runs past the regimen column, and
        # "Introducción al Campo Profesional" has a "---" regimen and no code: a requirement, not a subject.)
        filas = [_fila(200, "31510", "1", "DERECHOS HUMANOS"),
                 [{"text": "---", "x0": 270, "x1": 280, "top": 228},
                  {"text": "EXPLORACIÓN", "x0": 150, "x1": 220, "top": 222}, {"text": "CAMPO", "x0": 150, "x1": 220, "top": 233}],
                 _fila(260, "31510", "2", "MATEMÁTICA I")]
        titulo = [{"text": "PRIMER", "x0": 108, "x1": 140, "top": 180}, {"text": "CICLO.", "x0": 145, "x1": 180, "top": 180},
                  {"text": "PRIMER", "x0": 185, "x1": 220, "top": 180}, {"text": "AÑO", "x0": 225, "x1": 262, "top": 180}]
        materias = plan_dngu_codigo([_pagina(filas) + titulo])
        self.assertEqual(materias, [("Derechos Humanos", 1), ("Matemática I", 1)])


if __name__ == "__main__":
    unittest.main()
