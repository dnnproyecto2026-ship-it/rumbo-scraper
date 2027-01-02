import unittest

from rumbo_scraper.paises import mallas_ulima as m


class Ulima(unittest.TestCase):
    def test_toma_obligatorias_y_controla_creditos(self):
        filas = [(1, ["COD", "Asignatura", "TA", "CRED"]), (1, ["510003", "Lenguaje I", "O", "4", "2", "", "P"]),
                 (1, ["", "Formulación de Proyectos", "0", "3", "2"]), (1, ["520086", "MATEMÁTICA / BUSINESS MATHEMATICS", "O", "P", "4", "3"]),
                 (1, ["", "Electivo", "E", "3", "3"]), (1, ["TOTAL DE CRÉDITOS OBLIGATORIOS", "", "11"])]
        cursos = [(1, "Lenguaje I"), (1, "Formulación de Proyectos"), (1, "MATEMÁTICA")]
        self.assertEqual(m.leer(filas), (cursos, [], -11))
        self.assertEqual(m.leer(filas[:-1] + [(1, ["TOTAL DE CRÉDITOS OBLIGATORIOS", "14"])]), (cursos, [], -11))
        self.assertEqual(m.leer(filas[:-1] + [(1, ["TOTAL DE CRÉDITOS OBLIGATORIOS", "12"])]), (cursos, [1], -11))

    def test_nombre_partido_y_total_del_plan(self):
        filas = [(8, ["560069", "", "Automatización Industria", "", "l", "", "O", "3", "TEO"]), (10, ["Estudios Generales", "2"]), (10, ["Asignaturas obligatorias", "4"])]
        self.assertEqual(m.leer(filas), ([(8, "Automatización Industrial")], [], 3))


if __name__ == "__main__":
    unittest.main()
