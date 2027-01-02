import unittest

from rumbo_scraper.paises.mallas_unheval import de_grilla, de_tabla, materias


class Valdizan(unittest.TestCase):
    def test_codigo_da_el_ciclo_y_electivo_no_entra(self):
        filas = de_tabla([["CÓDIGO", "ÁREA"], ["1101", "General", "Obligatorio", "Ciencias matemáticas", "51"],
                          ["1206", "Especialidad", "Electivo", "Taller de técnicas", "0"], ["1207", None, None, "Taller de expresiones artísticas"],
                          ["3202", "Específico", "Obligatorio", "Tesis I", "34"], ["TOTAL", "238"]])
        self.assertEqual(materias(filas), [(1, "Ciencias matemáticas")])

    def test_grilla_por_encabezado(self):
        filas = de_grilla([["I CICLO Cursos/Creditos 9/24", None, "II CICLO Cursos/Creditos 9/25", None, None], ["INTRODUCCIÓN AL DERECHO", None, "DERECHO ROMANO", None, None],
                           ["CRED", "HT", "CRED", "HT", "HP"], ["6", "51", None, None, "METERIALISMO DIALÉCTICO"]])
        self.assertEqual(materias(filas), [(1, "Introducción al derecho"), (2, "Derecho romano"), (2, "Materialismo dialéctico")])


if __name__ == "__main__":
    unittest.main()
