import unittest

from rumbo_scraper.paises.mallas_unac import ciclo_de, de_tabla, de_texto, materias


class Callao(unittest.TestCase):
    def test_the_code_states_the_cycle(self):
        casos = {"IA 101": 1, "IP008": 10, "FI-1001": 10, "E0101": 1, "E0843": 8, "E01054": 10, "M1058": 10, "1303": 3, "ISEE402": 4}
        self.assertEqual({c: ciclo_de(c) for c in casos}, casos)

    def test_the_cycle_column_rules_and_a_cut_name_goes_on(self):
        tabla = [["3", "105", "I", "INTRODUCCIÓN", "O", "3"], ["", "", "", "A LOS", "", ""], ["NEGOCIOS GLOBALES", None, None, None, None, None],
                 ["8", "102", "II", "ECONOMÍA II", "O", "4"], ["TOTAL", "", "", "", "2", "24"], ["", "", "", "OTRA COSA", "", ""],
                 ["42", "402", "VIII", "GESTIÓN", "E", "3"]]
        self.assertEqual(materias(de_tabla(tabla)), [(1, "Introducción a los negocios globales"), (2, "Economía II")])

    def test_without_marks_every_course_enters_but_the_electives_by_name(self):
        tabla = [["ISEG101", "CÁLCULO I", "4"], ["ISEE901", "SEGURIDAD DE REDES DE DATOS ( E3)", "4"], ["ISEE902", "TESIS II", "4"]]
        self.assertEqual(materias(de_tabla(tabla)), [(1, "Cálculo I")])

    def test_page_without_rules(self):
        texto = """         CENTRALES ELÉCTRICAS TÉRMICAS
49   E0949                                     0           2   2    -    4     3
              E HIDRÁULICAS
MO841 MÁQUINAS ELÉCTRICAS                            0     3    2    2    7       5
M0845 SISTEMAS HÍBRIDOS INDUSTRIALES                  E      2    2       2      6"""
        self.assertEqual(materias(de_texto(texto)), [(8, "Máquinas eléctricas"), (9, "Centrales eléctricas térmicas e hidráulicas")])


if __name__ == "__main__":
    unittest.main()
