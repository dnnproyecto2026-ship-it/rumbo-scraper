import unittest

from rumbo_scraper.paises import mallas_urp as m


class Formatos(unittest.TestCase):
    def test_semestre(self):
        for texto, n in (("PRIMER SEMESTRE", 1), ("SÉPTIMO\nSEMESTRE", 7), ("Décimo Semestre", 10), ("XII CICLO", 12), ("ELECTIVO", None)):
            self.assertEqual(m.semestre(texto), n, texto)

    def test_tablas_con_el_semestre_escrito(self):
        tablas = [[["QUINTO\nSEMESTRE", "Código", "Descripción"], ["", "1", "Redes"]], [["SEXTO\nSEMESTRE", "", "Código"], ["", "1", "", "", "Servicios", "3"]]]
        self.assertEqual(m.de_tablas(tablas), [(5, "Redes"), (6, "Servicios")])

    def test_tablas_que_empiezan_en_uno(self):
        tablas = [[["Código", "Asignatura"], ["1", "ÁLGEBRA"], ["2", "QUÍMICA"]], [["1", "FÍSICA"]], [["", "ELECTIVOS"], ["1", "TURISMO"]]]
        self.assertEqual(m.de_tablas(tablas), [(1, "ÁLGEBRA"), (1, "QUÍMICA"), (2, "FÍSICA")])

    def test_sumillas(self):
        texto = "  PRIMER SEMESTRE\nTALLER DE MÉTODOS\nDE ESTUDIO\nEl taller es útil.\nSEGUNDO SEMESTRE\nFÍSICA I\nEs teórica.\nASIGNATURAS ELECTIVAS\nTÚNELES"
        self.assertEqual(m.de_sumillas(texto), [(1, "TALLER DE MÉTODOS DE ESTUDIO"), (2, "FÍSICA I")])

    def test_grilla(self):
        ciclos = [r + " CICLO" for r in ("I", "II", "III", "IV", "V", "VI", "VII", "VIII")]
        self.assertEqual(m.de_grilla([["PLAN"] + [""] * 7, ciclos, ["", "Física I", "", "", "", "", "", "Control\nII"]]), [(2, "Física I"), (8, "Control II")])


if __name__ == "__main__":
    unittest.main()
