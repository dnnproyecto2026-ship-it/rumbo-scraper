import unittest

from rumbo_scraper.paises import mallas_unm, mallas_unu


class Ucayali(unittest.TestCase):
    def test_cursos_en_el_orden_del_pdf(self):
        texto = """OBLIGATORIO
I MATEMATICA I 4 5 3 2 - - EEMAI001 G G
FISICA I 4 5 3 2 - - EEFI0001 G G
9
II 95 Cred. OBLIGATORIO - ARQUITECTURA 3 4 2 2 - - ESARQ017 G G
ESEBII03, ESECDH04 - ENFERMERIA EN SALUD 9 15 3 12 - - ESEFMYN05 G G
CURSOS ELECTIVOS
V TALLER 1 2 - 2 - - EXX01 G G"""
        self.assertEqual(mallas_unu.materias(texto), ([(1, "MATEMATICA I"), (1, "FISICA I"), (2, "ARQUITECTURA"), (2, "ENFERMERIA EN SALUD")], []))


class Musica(unittest.TestCase):
    def test_la_fila_vacia_separa_los_ciclos(self):
        filas = [["CICLO TIPO", "", "", ""], ["", "ESP", "A", "Armonía I"], ["I", "ESP", "B", "Viola I"], ["", "", "", ""],
                 ["II", "ESP", "C", "Viola II"], ["", "ESP", "-", "Curso electivo"], ["CURSOS ELECTIVOS", "", "", ""], ["", "ESP", "E", "Quechua básico"]]
        self.assertEqual(mallas_unm.materias(filas), [(1, "Armonía I"), (1, "Viola I"), (2, "Viola II")])

    def test_rotulo_que_no_coincide(self):
        with self.assertRaises(ValueError):
            mallas_unm.materias([["III", "ESP", "A", "Armonía I"]])


if __name__ == "__main__":
    unittest.main()
