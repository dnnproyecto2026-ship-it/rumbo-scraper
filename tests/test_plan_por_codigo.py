"""Tests for the plan whose subjects are numbered under a code (UNDAV's Diseño Industrial)."""

import unittest

from rumbo_scraper.parsers.plan_por_codigo import leer_filas

PRIMER_ANIO = [
    ["COD", "ASIGNATURAS DE CURSO\nOBLIGATORIAS", "Semanas\nde Curso", "Horas\nSemanales", "Horas\nTotales"],
    ["", "PRIMER AÑO\nPRIMER CUATRIMESTRE", None, None, None],
    ["01", "Introducción al Diseño", "16", "6", "96"],
    ["02", "Elementos de matemática, física y\nquímica", "16", "3", "48"],
    ["", "Total Primer Cuatrimestre", "", "", "288"],
    ["", "SEGUNDO CUATRIMESTRE", None, None, None],
    ["03", "Pensamiento Proyectual I", "16", "6", "96"],
    ["", "Total Primer Año", "", "", "576"],
]


class LeerElPlan(unittest.TestCase):
    def test_el_anio_sale_del_encabezado_del_cuatrimestre_y_el_nombre_une_sus_lineas(self):
        self.assertEqual(leer_filas(PRIMER_ANIO), [
            ("Introducción al Diseño", 1),
            ("Elementos de matemática, física y química", 1),
            ("Pensamiento Proyectual I", 1)])

    def test_el_encabezado_con_el_ano_en_la_misma_celda_da_su_anio(self):
        filas = [
            ["", "PRIMER AÑO\nPRIMER CUATRIMESTRE", None, None, None],
            ["01", "Introducción al Diseño", "16", "6", "96"],
            ["", "SEGUNDO AÑO\nTERCER CUATRIMESTRE", None, None, None],
            ["02", "Morfología I", "16", "4", "64"],
            ["", "CUARTO CUATRIMESTRE", None, None, None],
            ["03", "Taller de Diseño Industrial II", "16", "6", "96"],
        ]
        self.assertEqual(leer_filas(filas), [
            ("Introducción al Diseño", 1), ("Morfología I", 2), ("Taller de Diseño Industrial II", 2)])

    def test_un_codigo_que_falta_no_da_plan(self):
        filas = PRIMER_ANIO[:4] + [["04", "Historia del Arte", "16", "3", "48"]]
        self.assertEqual(leer_filas(filas), [])

    def test_el_regimen_pegado_al_nombre_no_forma_parte_de_la_materia(self):
        filas = [
            ["", "PRIMER AÑO\nPRIMER CUATRIMESTRE", None, None, None],
            ["01", "Física Cuatrimestral", "16", "4", "64"],
            ["02", "Taller de Matemática", "16", "4", "64", "Anual"],
        ]
        self.assertEqual(leer_filas(filas), [("Física", 1), ("Taller de Matemática", 1)])

    def test_las_optativas_y_lo_que_sigue_al_total_de_la_carrera_no_se_leen(self):
        filas = PRIMER_ANIO[:4] + [
            ["03", "Itinerario de Asignaturas Optativas", "-", "144", "12"],
            ["", "Total de la carrera Licenciatura en Diseño Industrial", None, None, "2648"],
            ["04", "Gestión estratégica de diseño", "16", "4", "64"],
        ]
        self.assertEqual(leer_filas(filas), [
            ("Introducción al Diseño", 1), ("Elementos de matemática, física y química", 1)])


if __name__ == "__main__":
    unittest.main()
