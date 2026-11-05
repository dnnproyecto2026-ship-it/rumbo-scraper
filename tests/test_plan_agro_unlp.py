import unittest

from rumbo_scraper.parsers.planes_sitios import plan_agro_unlp

TUNA = """Carrera: Tecnicatura Universitaria en Agroecología (003) Nombre reducido : TUnA
 Código
   SIU                                                      Régimen de
 Guaraní              Nombre de la Asignatura                Cursada        Correlativas *
PRIMER AÑO
                                                                         Cuatrimestral
  T0111     Análisis y Problemáticas de los Sistemas Agroalimentarios    (1ºcuatrimestre)
                                                                         Bimestral (2º
  T0116     Agroclimatología y Agrometeorología                          Cuatrimestre)
            Práctica Profesionalizante I: Aproximación a Experiencias    Cuatrimestral
  T0118     Socio Productivas                                            (2ºcuatrimestre)          T0111 - T0112
SEGUNDO AÑO
        Manejo de la Agrobiodiversidad y Diseño de                       Cuatrimestral
  T0121 Agroecosistemas                                                  (1ºcuatrimestre)
 TOTAL EN HORAS DEL PLAN                                                                    1440
 TOTAL DE MATERIAS DEL PLAN                                                                   4
"""

TUNCA = """Código     Nombre de Asignatura                  Régimen de cursada         Correlatividades de 1º
SIU                                                                         Grado
PRIMER AÑO
  T0114     Conceptos Aplicados de Física, Química y          Anual (Anual)
            Matemática
02-TC113    Computación                                       Cuatrimestral (1º Cuat.)
SEGUNDO AÑO
02-TC214    Modificación del ambiente en el ámbito urbano Cuatrimestral (1º Cuat.)       T0114_ 02-TC114

TERCER AÑO
TCP16      Prácticas pre-profesionales                                            02-TC213_02-TC214
  TOTAL DE MATERIAS DEL PLAN                                                 4
"""


class PlanAgroUnlpTest(unittest.TestCase):
    def test_name_wrapped_above_the_code(self):
        self.assertEqual(plan_agro_unlp(TUNA), [
            ("Análisis y Problemáticas de los Sistemas Agroalimentarios", 1),
            ("Agroclimatología y Agrometeorología", 1),
            ("Práctica Profesionalizante I: Aproximación a Experiencias Socio Productivas", 1),
            ("Manejo de la Agrobiodiversidad y Diseño de Agroecosistemas", 2)])

    def test_name_wrapped_below_the_code(self):
        self.assertEqual(plan_agro_unlp(TUNCA), [
            ("Conceptos Aplicados de Física, Química y Matemática", 1),
            ("Computación", 1),
            ("Modificación del ambiente en el ámbito urbano", 2),
            ("Prácticas pre-profesionales", 3)])

    def test_count_must_match_the_sheets_total(self):
        self.assertEqual(plan_agro_unlp(TUNA.replace("PLAN                                                                   4",
                                                      "PLAN                                                                   5")), [])


if __name__ == "__main__":
    unittest.main()
