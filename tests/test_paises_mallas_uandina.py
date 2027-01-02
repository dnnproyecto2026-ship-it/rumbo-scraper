import unittest

from rumbo_scraper.paises import mallas_uandina as m


class Tablas(unittest.TestCase):
    def test_materias(self):
        self.assertEqual(m.materias([["ASIGNATURA", "CRÉD."], ["ELABORACIÓN DE PLANES DE", "3"], ["MARKETING", ""], ["ÉTICA\nMÉDICA", "4"]]),
                         ["ELABORACIÓN DE PLANES DE MARKETING", "ÉTICA MÉDICA"])

    def test_creditos_sueltos(self):
        filas = [["", "CRÉD."], ["AMBIENTE", "3"], ["PRECÁLCULO", ""], ["", "5"], ["TALLER", None], ["", "4"], ["MÉTODOS", "3"]]
        self.assertEqual(m.materias(filas), ["AMBIENTE", "PRECÁLCULO", "TALLER", "MÉTODOS"])

    def test_una_columna(self):
        self.assertEqual(m.materias([["ASIGNATURA"], ["TALLER IV"], [""]]), ["TALLER IV"])
        self.assertEqual(m.materias([["", "", "ELECTIVO", "3"]]), [])

    def test_ciclo(self):
        self.assertEqual(m.ciclo_bajo((25, 144, 272, 295), [(1, 32, 314), (2, 341, 325), (3, 60, 519)]), 1)
        self.assertIsNone(m.ciclo_bajo((175, 635, 422, 675), [(9, 209, 596)]))

    def test_malla(self):
        leidas = [(n, f"MATERIA {'ABCDEFGHIJ'[n - 1]}") for n in range(1, 11)] + [(10, "ELECTIVO VI"), (10, "SEMINARIO TALLER DE TESIS II")]
        self.assertEqual(len(m.malla(leidas, 5)[0]), 10)
        self.assertEqual(m.malla(leidas[1:], 5)[0], [])


if __name__ == "__main__":
    unittest.main()
