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
