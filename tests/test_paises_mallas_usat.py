import unittest

from rumbo_scraper.paises import mallas_usat as m


class Tablas(unittest.TestCase):
    def test_malla(self):
        cabeza = ["Código", "Área de Estudio", "Tipo Curso", "", "Asignatura", "Teoría"]
        tablas = [[["Ciclo I", "", "", "", "", ""], cabeza, ["HU0001502", "Estudios\nGenerales", "Obligatorio", "P", "COMPRENSIÓN Y\nPRODUCCIÓN DE TEXTOS I", "3"],
                   ["", "", "", "", "11", "4"]],
                  [["IN0001501", "Estudios", "Obligatorio", "V", "MATEMÁTICA", "0"]],
                  [["", "", "", "", "", ""], ["Ciclo II", "", "", "", "", ""], cabeza, ["EM0901601", "Estudios", "Electivo", "P", "MARKETING", "2"],
                   ["EM0901602", "Estudios", "Obligatorio", "P", "ÉTICA", "2"]]]
        self.assertEqual(m.malla(tablas), [(1, "COMPRENSIÓN Y PRODUCCIÓN DE TEXTOS I"), (1, "MATEMÁTICA"), (2, "ÉTICA")])

    def test_sin_ciclo_no_hay_materias(self):
        self.assertEqual(m.malla([[["HU0001502", "Obligatorio", "FILOSOFÍA"]]]), [])


if __name__ == "__main__":
    unittest.main()
