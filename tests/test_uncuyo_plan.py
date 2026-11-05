"""The plan read off a UNCuyo career page whose table has one cell a row."""

import unittest

from rumbo_scraper.parsers.uncuyo import leer_plan_tabla

PLAN_EN_TABLA = """
<html><body><section><h2>El Plan de Estudios</h2>
<div class="table-responsive"><table><tbody>
<tr><td><em>Plan de estudios:</em></td></tr>
<tr><td colspan="2"><em>Primer año:</em></td></tr>
<tr><td><em>Anual:</em></td></tr>
<tr><td><em>Biología General</em></td></tr>
<tr><td><em>Primer Semestre:</em></td></tr>
<tr><td><em>Botánica I</em></td></tr>
<tr><td><em>Segundo año</em></td></tr>
<tr><td><em>Botánica I</em></td></tr>
<tr><td><em>Idioma Inglés I</em></td></tr>
<tr><td><em>Optativa/Electiva I</em></td></tr>
<tr><td><em>Optativas:</em></td></tr>
<tr><td><em>Bioenergética</em></td></tr>
<tr><td><em>Tercer Año</em></td></tr>
<tr><td><em>Genética</em></td></tr>
<tr><td><em>Optativa: Inglés / Francés</em></td></tr>
<tr><td><em>Ecología</em></td></tr>
<tr><td><em>Optativa I: Sociología / Historia del Arte</em></td></tr>
<tr><td><em>Para obtener el título de Licenciado se debe cursar además la Tesis.</em></td></tr>
<tr><td><em>Química</em></td></tr>
</tbody></table></div></section></body></html>
"""

PLAN_CON_TRAYECTOS = """
<table><tr><td>Primer Año</td></tr><tr><td>Lingüística</td></tr>
<tr><td>Materias 1, 2 y 3 del Trayecto elegido.</td></tr>
<tr><td>Trayecto Periodismo</td></tr><tr><td>Realización Radial</td></tr></table>
"""

SIN_AÑOS = """
<table><tr><td>Plan de estudios:</td></tr>
<tr><td>Introducción a las Artes Plásticas</td></tr>
<tr><td>Dibujo I</td></tr></table>
"""

NOMBRE_ROTO = """
<table><tr><td>Primer Año</td></tr>
<tr><td>Cálculo I</td></tr>
<tr><td>Taller de Preparacio?n de Pra?cticas</td></tr></table>
"""


class PlanEnTablaDeUnaCelda(unittest.TestCase):
    def test_por_anio_sin_optativas_ni_notas(self):
        self.assertEqual(leer_plan_tabla(PLAN_EN_TABLA), [
            ("Biología General", 1), ("Botánica I", 1), ("Botánica I", 2), ("Idioma Inglés I", 2),
            ("Genética", 3), ("Ecología", 3)])

    def test_bloque_de_optativas_con_termino_sin_dos_puntos(self):
        self.assertEqual(leer_plan_tabla(
            "<table><tr><td>Cuarto año</td></tr><tr><td>Macroeconomía II</td></tr>"
            "<tr><td>Optativas Anual</td></tr><tr><td>Economía Ambiental</td></tr></table>"),
            [("Macroeconomía II", 4)])

    def test_encabezado_de_grupo_con_dos_puntos_no_se_lee(self):
        self.assertEqual(leer_plan_tabla(
            "<table><tr><td>Tercer año</td></tr><tr><td>Práctica Profesional</td></tr>"
            "<tr><td>Optativa 1:</td></tr><tr><td>Biogeografía y Ecología</td></tr></table>"), [])

    def test_reglas_que_no_son_materias(self):
        self.assertEqual(leer_plan_tabla(
            "<table><tr><td>Primer año</td></tr><tr><td>Lingüística</td></tr>"
            "<tr><td>2º Lengua Extranjera (solo examen final)</td></tr>"
            "<tr><td>1 EC de Historia o Filosofía (se cursa en el horario de la respectiva carrera)</td></tr>"
            "<tr><td>Sociología</td></tr></table>"), [("Lingüística", 1), ("Sociología", 1)])

    def test_trayectos_no_son_un_plan_unico(self):
        self.assertEqual(leer_plan_tabla(PLAN_CON_TRAYECTOS), [])

    def test_pagina_sin_anios_no_es_una_tabla_de_plan(self):
        self.assertIsNone(leer_plan_tabla(SIN_AÑOS))

    def test_nombre_roto_no_se_carga(self):
        self.assertEqual(leer_plan_tabla(NOMBRE_ROTO), [])


if __name__ == "__main__":
    unittest.main()
