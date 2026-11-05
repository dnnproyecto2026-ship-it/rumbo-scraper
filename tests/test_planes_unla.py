import unittest
from unittest import mock

from rumbo_scraper.parsers.planes_sitios import plan_unla_tabla


def _leer(*tablas):
    pagina = mock.Mock()
    pagina.extract_tables.return_value = list(tablas)
    pdf = mock.MagicMock()
    pdf.__enter__.return_value.pages = [pagina]
    with mock.patch("pdfplumber.open", return_value=pdf):
        return plan_unla_tabla("plan.pdf")


def _fila(codigo, nombre, regimen="Cuatrimestral"):
    return [codigo, nombre, None, regimen, "Asignatura", "4", "64", "", "Libre"]


class PlanUnlaTabla(unittest.TestCase):
    def test_anio_de_la_fila_de_encabezado_y_nombre_en_varios_renglones(self):
        tabla = [
            ["Código", "Unidad curricular", None, None, "Formato", None, None, None, None],
            ["Primer Año - Primer Cuatrimestre"] + [None] * 8,
            _fila("01*", "Seminario de Formación Profesional I:\nSituaciones problemáticas y territorio", "Anual"),
            [None, None, None, None, None, "2 (campo)", None, None, None],
            _fila("2", "Historia del Trabajo Social"),
            ["Segundo Año - Segundo Cuatrimestre"] + [None] * 8,
            _fila("11", "Trabajo Social II"),
        ]
        self.assertEqual(_leer(tabla), [
            ("Seminario de Formación Profesional I: Situaciones problemáticas y territorio", 1),
            ("Historia del Trabajo Social", 1),
            ("Trabajo Social II", 2),
        ])

    def test_no_lee_idiomas_modulos_ni_electivas_ni_la_nota_de_tutorias(self):
        tabla = [
            ["Primer Año - Primer Cuatrimestre"] + [None] * 8,
            _fila("2", "Historia del Trabajo Social"),
            ["Segundo Año - Segundo Cuatrimestre"] + [None] * 8,
            _fila("23", "Idioma\nextranjero\nNivel I"),
            _fila("24", "Módulo de\nInformática A", "Bimestral"),
            _fila("39", "Seminario / Taller I **", "Bimestral"),
            _fila("50", "Informática Módulo 15: Bibliotecas Digitales", "Bimestral"),
            _fila("41", "Seminario Taller de Elaboración de Trabajo\nFinal Integrador (incluye tutorías\npersonalizadas)"),
            _fila("42", "Epidemiología"),
        ]
        self.assertEqual(_leer(tabla), [
            ("Historia del Trabajo Social", 1),
            ("Seminario Taller de Elaboración de Trabajo Final Integrador", 2),
            ("Epidemiología", 2),
        ])


if __name__ == "__main__":
    unittest.main()
