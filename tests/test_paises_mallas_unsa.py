import unittest

from rumbo_scraper.paises.mallas_unsa import de_filas, materias, medicina

PLAN = """
                                PRIMER AÑO
                PRIMER SEMESTRE
_____   _______ ___________________________________________________ ______
  D     2501101 INTRODUCCIÓN AL CÁLCULO                               MS                     3
  F     2501102 QUÍMICA MÉDICA ( e )                                  QU                     3
                SEGUNDO SEMESTRE
  E     2501203 DESARROLLO EMOCIONAL, GESTIÓN DE CONFLICTOS Y         PS       TS            2
                LIDERAZGO
_____   _______ ___________________________________________________ ______
                                QUINTO AÑO
                SEGUNDO SEMESTRE
  G     2505204 EVALUACIÓN DEL DESEMPEÑO E INDICADORES DE GESTIÓN PS              3
  G     2505205 PRÁCTICAS PREPROFESIONALES                            PS              3
"""


class MallasUnsa(unittest.TestCase):
    def test_semestres_nombres_largos_y_electivas(self):
        self.assertEqual(materias(PLAN), [
            (1, "Introducción al cálculo"), (2, "Desarrollo emocional, gestión de conflictos y liderazgo"),
            (10, "Evaluación del desempeño e indicadores de gestión")])

    def test_tablas(self):
        texto = de_filas([["P R I M E R A Ñ O"], ["Segundo Semestre"], ["2501208", "TEORÍA DE LA\nARQUITECTURA 1", "F"]])
        self.assertEqual(materias(texto), [(2, "Teoría de la arquitectura 1")])

    def test_medicina_sin_internado(self):
        texto = ("   PRIMER AÑO\n  SEGUNDO SEMESTRE\n D  BIOQUÍMICA   OBLIGATORIO  NO\n D  INFORMÁTICA (E)   ELECTIVO  NO\n"
                 "  CUARTO AÑO   Para matricularse\nF  CLÍNICA MÉDICA I   OBLIGATORIO  SI\n"
                 "  SEPTIMO AÑO: INTERNADO MEDICO\nG  CIRUGÍA   OBLIGATORIO  SI\n")
        self.assertEqual(medicina(texto), [(1, "ciclo 2", "Bioquímica"), (4, "anual", "Clínica médica I")])


if __name__ == "__main__":
    unittest.main()
