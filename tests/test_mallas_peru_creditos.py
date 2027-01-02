import unittest

from rumbo_scraper.paises import mallas_uladech, mallas_ulcb, mallas_upt


class Tablas(unittest.TestCase):
    def test_uladech_controla_cada_ciclo(self):
        filas = [["Nombre", "Crédito", "Naturaleza"], ["CICLO I", "", ""], ["ÉTICA", "2", "O"], ["ELECTIVA (A/B)", "2", "E"], ["", "4", ""],
                 ["CICLO II", "", ""], ["COSTOS", "3", "O"], ["", "4", ""], ["CICLO", "", ""], ["A", "2", "E"], ["", "2", ""]]
        self.assertEqual(mallas_uladech.leer(filas), ([(1, "ÉTICA"), (2, "COSTOS")], [1]))

    def test_uladech_corrige_erratas(self):
        self.assertEqual(mallas_uladech.corregir("CONVIVENCIA PAAR EDUCACIÓN"), "CONVIVENCIA PARA EDUCACIÓN")

    def test_upt_obligatorias_y_fila_perdida(self):
        filas = [["VII CICLO", "", "", "", "", "", ""], ["LC-731", "CITOLOGÍA II", "2", "4", "6", "4", ""], ["ELECTIVO I", "1", "2", "3", "2"],
                 ["IX - X CICLO", ""], ["LC-931", "", "INTERNADO", "0", "108", "108", "54"], ["ELECTIVOS", ""], ["LC-438", "FOTO", "1", "2", "3", "2"]]
        self.assertEqual(mallas_upt.leer(filas), ([(7, "CITOLOGÍA II"), (9, "INTERNADO")], 58))
        self.assertEqual(mallas_upt.perdidas("LC-734 HEMATOLOGÍA ESPECIAL 2 2 4 3 LC-635\nLC-731 CITOLOGÍA II 2 4 6 4", filas),
                         [(7, "HEMATOLOGÍA ESPECIAL", 3)])

    def test_ulcb_corta_en_los_electivos(self):
        filas = [["MALLA 2026", "", ""], ["PRIMER CICLO", "", ""], ["Matemáticas\nSuperiores", "x", "1"], ["", "y", "2"], ["DÉCIMO CICLO", "", ""],
                 ["Dirección", "", ""], ["ELECTIVOS", "", ""], ["E-commerce", "", ""]]
        self.assertEqual(mallas_ulcb.leer(filas), [(1, "Matemáticas Superiores"), (10, "Dirección")])


if __name__ == "__main__":
    unittest.main()
