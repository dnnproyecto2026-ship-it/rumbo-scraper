import unittest

from rumbo_scraper.paises import mallas_udelar_semestres as m

T1 = ["CÓDIGO", "PRIMER SEMESTRE", "A", "B"]
T2 = ["CÓDIGO", "SEGUNDO SEMESTRE", "A", "B"]
BASE = [["A", "Área"], T1, ["C10", "Conceptos Contables (doble dictado)", "10", ""], ["114A", "Cálculo I/A (doble dictado)", "5", ""],
        ["", "Opcionales", "A", "B"], ["X1", "Marketing", "10", ""], T2, ["C20", "Contabilidad (2024)", "", "10"]]


class Semestres(unittest.TestCase):
    def test_obligatorias_sin_notas_ni_mitades(self):
        self.assertEqual(m.malla(BASE, 1), ({1: ["Conceptos Contables"], 2: ["Contabilidad"]}, ""))

    def test_otra_grilla_no_se_mezcla(self):
        otra = BASE + [T1, ["1", "Geometría", "10", ""]]
        self.assertEqual(m.malla(otra, 1)[0][1], ["Conceptos Contables"])
        self.assertEqual(m.malla(otra, 1, sigue=True)[0][1], ["Conceptos Contables", "Geometría"])

    def test_suma_declarada(self):
        suma = [["Suma créditos UC Obligatorias", "A", "B", "Total"], ["", "", "", "", "", "", "10", "10", "20"]]
        self.assertEqual(m.malla(BASE + suma, 1)[1], "")
        suma[1][-1] = "30"
        self.assertEqual(m.malla(BASE + suma, 1)[0], {})

    def test_semestre_vacio(self):
        tercero = [["CÓDIGO", "TERCER SEMESTRE", "A", "B"]]
        self.assertEqual(m.malla(BASE + tercero, 1)[0], {})
        self.assertEqual(m.malla(BASE + tercero + [["", "Opcionales", "A", "B"], ["X", "Taller", "5", ""]], 1)[0][3], [])


if __name__ == "__main__":
    unittest.main()
