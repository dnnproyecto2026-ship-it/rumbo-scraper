import unittest

from rumbo_scraper.database.planes_documentos import _sin_encabezado


class EncabezadoDelDocumentoTest(unittest.TestCase):
    def test_un_nombre_con_el_encabezado_descarta_el_plan_entero(self):
        materias = [("Gimnasia Formativa", 1),
                    ("Práctica I Plan de Estudio y Correlatividades Detalladas Carrera: Modalidad: Presencial", 1),
                    ("Recreación", 1)]
        self.assertEqual(_sin_encabezado(materias), [])

    def test_un_plan_limpio_pasa_sin_cambios(self):
        materias = [("Gimnasia Formativa", 1), ("Atletismo I", 1)]
        self.assertEqual(_sin_encabezado(materias), materias)


if __name__ == "__main__":
    unittest.main()
