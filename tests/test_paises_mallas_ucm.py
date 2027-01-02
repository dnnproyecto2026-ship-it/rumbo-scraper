import unittest

from rumbo_scraper.paises import mallas_ucm, mallas_umcervantes


def palabra(texto, x, y, ancho=20, alto=6):
    return {"text": texto, "x0": x, "x1": x + ancho, "top": y, "bottom": y + alto}


def caja(x, y, ancho=60, alto=30):
    return {"x0": x, "x1": x + ancho, "top": y, "bottom": y + alto}


class Maule(unittest.TestCase):
    CABEZA = [palabra(r, 40 + 70 * i, 100, 6) for i, r in enumerate(("I", "II", "III", "IV"))]
    CAJAS = [caja(15 + 70 * i, 115) for i in range(4)]

    def test_un_recuadro_por_materia_y_nombre_en_dos_renglones(self):
        textos = [palabra("Química", 25, 120), palabra("General", 25, 128)] + [palabra(f"M{i}", 25 + 70 * i, 124) for i in (1, 2, 3)]
        ciclos, error = mallas_ucm.malla(self.CABEZA + textos, self.CAJAS)
        self.assertEqual(error, "")
        self.assertEqual(ciclos, {(1, 1): ["Química General"], (2, 2): ["M1"], (3, 3): ["M2"], (4, 4): ["M3"]})

    def test_palabra_fuera_de_los_recuadros_o_semestre_vacio(self):
        textos = [palabra(f"M{i}", 25 + 70 * i, 124) for i in range(4)]
        self.assertIn("fuera", mallas_ucm.malla(self.CABEZA + textos + [palabra("suelta", 300, 124)], self.CAJAS)[1])
        self.assertIn("vacíos", mallas_ucm.malla(self.CABEZA + textos[:3], self.CAJAS)[1])

    def test_encabezados_especiales(self):
        medicina = self.CABEZA + [palabra("V-VI", 320, 100)]
        self.assertEqual([n for _, n, _ in mallas_ucm.semestres(medicina)][-1], (5, 6))
        corrida = [palabra(r, x, 100, 6) for r, x in (("III", 60), ("III", 160), ("IV", 220), ("V", 290))]
        self.assertEqual([n for _, n, _ in mallas_ucm.semestres(corrida)], [(1, 1), (2, 2), (3, 3), (4, 4), (5, 5)])

    def test_menciones_solo_lo_comun(self):
        self.assertEqual(mallas_ucm.comunes([{(1, 1): ["Biología", "Ética"]}, {(1, 1): ["Física", "Ética"]}]), {(1, 1): ["Ética"]})

    def test_erratas(self):
        self.assertEqual(mallas_ucm.nombre([palabra("Semianrio", 0, 0), palabra("II", 30, 0)]), "Seminario II")


class Cervantes(unittest.TestCase):
    def test_vinetas_en_dos_columnas_sin_el_pie(self):
        palabras = [palabra("01", 40, 100, 20, 24), palabra("Cálculo", 110, 104, 40, 9), palabra("aplicado", 110, 118, 40, 9),
                    palabra("Inglés", 380, 104, 40, 9), palabra("Pie", 110, 160, 40, 9)]
        vinetas = [caja(100, 106, 5, 5), caja(370, 106, 5, 5)]
        self.assertEqual(mallas_umcervantes.pagina(palabras, vinetas), {1: ["Cálculo aplicado", "Inglés"]})


if __name__ == "__main__":
    unittest.main()
