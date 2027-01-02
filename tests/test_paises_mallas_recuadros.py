"""The box reader of the grids of Bernardo O'Higgins, UMCE and Academia de Humanismo Cristiano."""

import unittest

from rumbo_scraper.paises.mallas_recuadros import cajas_con_texto, encabezados, fuera, malla, texto_de


def palabra(texto, x, y, ancho=20):
    return {"text": texto, "x0": x, "x1": x + ancho, "top": y, "bottom": y + 8, "upright": True}


def caja(x, y, ancho=60, alto=30):
    return {"x0": x, "x1": x + ancho, "top": y, "bottom": y + alto}


def grilla():
    """Four semesters with "Matemática I…IV" side by side and a second row."""
    palabras, figuras = [], []
    for n, romano in enumerate(("I", "II", "III", "IV")):
        x = 100 + 80 * n
        palabras += [palabra("Semestre", x + 5, 50, 30), palabra(str(n + 1), x + 38, 50, 5)]
        palabras += [palabra("Matemática", x + 2, 105, 40), palabra(romano, x + 44, 105, 8), palabra("Taller", x + 2, 155), palabra("Integrado", x + 2, 165, 40)]
        figuras += [caja(x, 100), caja(x, 150)]
    return palabras, figuras


class Recuadros(unittest.TestCase):
    def test_los_numeros_de_las_materias_no_son_encabezados(self):
        palabras, figuras = grilla()
        self.assertEqual(sorted(encabezados(palabras, cajas_con_texto(palabras, figuras))), [1, 2, 3, 4])
        self.assertEqual([(a, t) for a, _, t in malla(palabras, figuras) if t.startswith("Matem")],
                         [(1, "Matemática I"), (2, "Matemática II"), (3, "Matemática III"), (4, "Matemática IV")])

    def test_una_flecha_no_corta_el_nombre(self):
        palabras, figuras = grilla()
        flecha = {"x0": 95, "x1": 145, "top": 163, "bottom": 175}
        self.assertIn((1, 1, "Taller Integrado"), malla(palabras, figuras + [flecha]))

    def test_lo_que_queda_fuera_de_los_recuadros_se_dice(self):
        palabras, figuras = grilla()
        self.assertNotIn("Perdida", fuera(palabras, figuras))
        self.assertIn("Perdida", fuera(palabras + [palabra("Perdida", 110, 138)], figuras))

    def test_nombres(self):
        self.assertEqual(texto_de([palabra("Inglés", 0, 0), palabra("ll", 25, 0)]), "Inglés II")
        self.assertEqual(texto_de([palabra("Quími-", 0, 0), palabra("ca", 0, 10), palabra("5", 0, 20), palabra("sct", 22, 20)]), "Química")

    def test_los_optativos_no_entran(self):
        palabras, figuras = grilla()
        palabras += [palabra("Electivo", 102, 205, 30), palabra("I", 134, 205, 5)]
        self.assertFalse([t for _, _, t in malla(palabras, figuras + [caja(100, 200)]) if "Electivo" in t])


if __name__ == "__main__":
    unittest.main()
