import unittest

from rumbo_scraper.parsers.planes_sitios import plan_uncoma_ordenanza

# Two columns per year; a name wrapped under its own column; the scan's
# "11" for "II" and "1 O." for "10.".
TEXTO = """4. Organización curricular
        4.1 Distribución de materias por año y cuatrimestre
PRIMER AÑO
Primer Cuatrimestre                        Segundo Cuatrimestre
1.     Química General e Inorgánica        2.     Química Orgánica
SEGUNDO AÑO
Primer Cuatrimestre                        Segundo Cuatrimestre
3.     Materias Primas para la Industria   1 O.   Química Analítica General
       Agroalimentaria
4.     Laboratorio de Bromatología         5.     Laboratorio de Bromatología
       11                                         111
        4.2 Carga horaria
"""


class PlanUncomaOrdenanza(unittest.TestCase):
    def test_columnas_nombres_partidos_y_numerales(self):
        texto = TEXTO.replace("1 O.", "6. ").replace("3.     Materias", "3.     Materias")
        self.assertEqual(plan_uncoma_ordenanza(texto), [
            ("Química General e Inorgánica", 1), ("Química Orgánica", 1),
            ("Materias Primas para la Industria Agroalimentaria", 2), ("Laboratorio de Bromatología II", 2),
            ("Laboratorio de Bromatología III", 2), ("Química Analítica General", 2)])

    def test_un_numero_salteado_no_es_un_plan(self):
        self.assertEqual(plan_uncoma_ordenanza(TEXTO), [])

    def test_sin_la_seccion_no_hay_plan(self):
        self.assertEqual(plan_uncoma_ordenanza("PRIMER AÑO\n1. Física"), [])


if __name__ == "__main__":
    unittest.main()
