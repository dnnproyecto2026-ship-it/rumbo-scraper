import unittest

from rumbo_scraper.paises.mallas_peru import lineas, malla_continental, malla_utp

UTP = ["Malla curricular de Arquitectura", "Ciclo", "1", "GEOMETRÍA", "Ciclo", "2", "FÍSICA", "DIBUJO 1"]
UC = ["Derecho:", "Plan de estudios", "01", "Total de", "créditos 3", "•", "Economía 1", "C.3", "02", "•", "Ética", "C.", "•", "Civil", "C."]


class MallasPeru(unittest.TestCase):
    def test_utp(self):
        self.assertEqual(malla_utp(["Ciclo", *UTP, "¿Por qué elegir UTP?", "1", "Otra"]),
                         {1: ["GEOMETRÍA"], 2: ["FÍSICA", "DIBUJO 1"]})

    def test_dos_mallas_en_una_pagina_no_se_toman(self):
        self.assertEqual(malla_utp(UTP + UTP[1:]), {})

    def test_continental(self):
        self.assertEqual(malla_continental(["Plan de estudios", *UC, "Pie"]),
                         {1: ["Economía 1"], 2: ["Ética", "Civil"]})

    def test_falta_un_ciclo(self):
        self.assertEqual(malla_continental([*UC, "04", "•", "X", "C."]), {})

    def test_lineas(self):
        self.assertEqual(lineas("<p>A&nbsp; b</p><script>x</script><b>C</b>"), ["A b", "C"])


if __name__ == "__main__":
    unittest.main()
