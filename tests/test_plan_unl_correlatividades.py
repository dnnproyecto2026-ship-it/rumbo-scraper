import unittest

from rumbo_scraper.parsers.planes_sitios import plan_unl_correlatividades

TEXTO = """
CORRELATIVIDADES DE LA CARRERA DE LIC. EN SANEAMIENTO AMBIENTAL
Cuadro del Plan de Correlatividades 2008
                 Año         Nº de                              Para Cursar
                                                PRIMER AÑO
                              1     Matemática I                                CAM
              1º
                              3     Biología General
         Cuatrimestre
                                    Introducción al Saneamiento Ambiental y
                              4
                                    Salud Ocupacional
                 2º           6     Dibujo y Topografía                         3,4
                                                SEGUNDO AÑO
                              9     Introd. a las Ciencias del Ambiente         6,7
                                                TERCER AÑO
                             18     Contaminación Ambiental                     14
                              *     Trabajo Final (Tecnicatura)                 2º ciclo
                                                CUARTO AÑO
                             28     Limnología                                  23
                                    Optativa I                                  2º ciclo
                                                QUINTO AÑO
                             39     Optativa II                                 2º ciclo
                             40     Gestión Ambiental                           36,37
                             43     Tesina                                      Cuarto Año
Los cursos de articulación generales deben estar aprobados
"""


class PlanUnlCorrelatividadesTest(unittest.TestCase):
    def test_anios_nombre_partido_y_sin_optativas(self):
        self.assertEqual(plan_unl_correlatividades(TEXTO), [
            ("Matemática I", 1), ("Biología General", 1),
            ("Introducción al Saneamiento Ambiental y Salud Ocupacional", 1),
            ("Dibujo y Topografía", 1), ("Introd. a las Ciencias del Ambiente", 2),
            ("Contaminación Ambiental", 3), ("Limnología", 4),
            ("Gestión Ambiental", 5), ("Tesina", 5)])

    def test_sin_el_cuadro_o_sin_los_ultimos_anios_no_hay_plan(self):
        self.assertEqual(plan_unl_correlatividades("PRIMER AÑO\n 1   Algo    2"), [])
        self.assertEqual(plan_unl_correlatividades(TEXTO.split("CUARTO AÑO")[0]), [])


if __name__ == "__main__":
    unittest.main()
