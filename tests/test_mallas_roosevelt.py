import unittest

from rumbo_scraper.paises import mallas_roosevelt as m


class Roosevelt(unittest.TestCase):
    def test_lee_cada_copia_por_ciclo(self):
        malla = "<h1><strong>01</strong></h1><h4>Matemática I</h4><h4>Física.</h4><h1><strong>02</strong></h1><h4>Química <b>II</b></h4>"
        esperado = [(1, "Matemática I"), (1, "Física"), (2, "Química II")]
        self.assertEqual(m.leer("<h4>Menú</h4>Malla curricular" + malla + malla), [esperado, esperado])

    def test_un_salto_de_ciclo_corta(self):
        self.assertEqual(m.leer("MALLA CURRICULAR<strong>01</strong><h4>A</h4><strong>03</strong><h4>B</h4>"), [[(1, "A")]])


if __name__ == "__main__":
    unittest.main()
