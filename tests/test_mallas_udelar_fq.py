import unittest

from rumbo_scraper.paises import mallas_udelar_fq as m

PAGINA_1 = [["PRIMER SEMESTRE", None, "SEGUNDO SEMESTRE", None],
            ["Matemática A", "10 créditos", "Matemática B (1er.\nhemisemestre)", "6 créditos"],
            ["Optativas y/o electivas", None, "Gestión de\nEmpresas (2do.", "4 créditos"]]
PAGINA_2 = [["", "", "hemisemestre)", ""], ["TERCER SEMESTRE", None, "", ""], ["Física 101", "7 créditos", "", ""]]


class Quimica(unittest.TestCase):
    def test_dos_semestres_por_fila_y_celda_cortada(self):
        self.assertEqual(m.malla([PAGINA_1, PAGINA_2]),
                         {1: ["Matemática A"], 2: ["Matemática B", "Gestión de Empresas"], 3: ["Física 101"]})
        self.assertEqual(m.filas_de("X", "grado", [PAGINA_1, PAGINA_2], 4, "u"), [])
        self.assertEqual([f[4:7] for f in m.filas_de("X", "grado", [PAGINA_1, PAGINA_2], 3, "u")][-1], [2, "semestre 3", "Física 101"])

    def test_total_que_no_cierra(self):
        tabla = [["Primer semestre", "Créditos", "Segundo semestre", "Créditos"], ["Física", "7", "Química", "8"],
                 ["Total obligatorias", "7", "Total obligatorias", "8"]]
        self.assertEqual(m.malla([tabla]), {1: ["Física"], 2: ["Química"]})
        tabla[2][3] = "9"
        self.assertEqual(m.malla([tabla]), {})

    def test_materia_sin_creditos_no_se_adivina(self):
        self.assertEqual(m.malla([PAGINA_1[:2] + [["Biología", "", "", ""]]]), {})


if __name__ == "__main__":
    unittest.main()
