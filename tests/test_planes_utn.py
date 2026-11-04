import unittest

from rumbo_scraper.parsers.planes_sitios import plan_utn

TEXTO = """
   Plan de Estudio de la Tecnicatura Superior en Producción Textil – Ordenanza N° 1315

Código                       Asignatura                  Hs Sem /   Hs /Total    Régimen de
                                                Primer Año
  01       Matemática                                             4          64       1° Cuatrimestre
  05       Fundamentos Textiles                                   5         160           Anual
  07       Física I                                               4          64           Anual
                                                                                      2° Cuatrimestre
  08       Química Orgánica                                       4          64       2° Cuatrimestre
                                               Segundo Año
  11       Física II                                              4          64       1º Cuatrimestre
  31       Seminario Integrador I                                 3          48       1° Cuatrimestre
             Práctica Profesional Supervisada/Proyecto Final                150           Anual
"""


class PlanUtn(unittest.TestCase):
    def test_anio_por_su_titulo(self):
        self.assertEqual(plan_utn(TEXTO), [
            ("Matemática", 1), ("Fundamentos Textiles", 1), ("Física I", 1),
            ("Química Orgánica", 1), ("Física II", 2), ("Seminario Integrador I", 2)])

    def test_un_nombre_partido_no_se_toma(self):
        partido = TEXTO.replace("  08       Química Orgánica", "  08       Industria\n  Automotriz II        ", 1)
        self.assertEqual(plan_utn(partido), [])


CUATRIMESTRES = """
   6.2. Plan de estudio

   Código                Espacio curricular                   Año          (Hs. reloj)            (Hs. reloj)
                                           Primer cuatrimestre
      1      Contabilidad                                                        6                    96
      2      Derecho público y administrativo                  1°                4                    64
                                           Segundo cuatrimestre
      3      Estadística                                        1°               2                    32
                                           Tercer cuatrimestre
      4      Estados contables                                  2°               4                    64
      5      Práctica supervisada                                                                     150
                                                                              TOTAL                  1654
"""


class PlanUtnCuatrimestres(unittest.TestCase):
    def test_anio_por_su_cuatrimestre(self):
        from rumbo_scraper.parsers.planes_sitios import plan_utn_cuatrimestres
        self.assertEqual(plan_utn_cuatrimestres(CUATRIMESTRES), [
            ("Contabilidad", 1), ("Derecho público y administrativo", 1), ("Estadística", 1),
            ("Estados contables", 2), ("Práctica supervisada", 2)])

    def test_un_salto_o_un_nombre_partido_no_se_toma(self):
        from rumbo_scraper.parsers.planes_sitios import plan_utn_cuatrimestres
        self.assertEqual(plan_utn_cuatrimestres(CUATRIMESTRES.replace("      4      Estados", "      5      Estados")), [])
        self.assertEqual(plan_utn_cuatrimestres(CUATRIMESTRES.replace("Estadística  ", "Estadística\n   aplicada  ")), [])
