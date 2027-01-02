import unittest

from rumbo_scraper.paises.mallas_ucb_cba import semestres


def p(texto, x, y, size=8.0):
    return {"text": texto, "x0": x, "top": y, "size": size}


def folleto(numeros):
    palabras = []
    for i, n in enumerate(numeros):
        x, y = 423 + 125 * (i % 3), 116 + 167 * (i // 3)
        palabras += [p(f"{n}er", x + 12, y, 12), p("SEMESTRE", x + 24, y, 12), p("•", x, y + 26), p("Cálculo", x + 6, y + 26),
                     p("y", x + 6, y + 36), p("laboratorio", x + 14, y + 36), p("•", x, y + 46), p("Ética", x + 6, y + 46)]
    return palabras


class Cba(unittest.TestCase):
    def test_cada_vineta_es_una_materia(self):
        self.assertEqual(semestres(folleto(range(1, 7))), {n: ["Cálculo y laboratorio", "Ética"] for n in range(1, 7)})

    def test_el_rotulo_de_abajo_no_es_de_la_materia(self):
        rotulo = [p("ÁREA", 680, 350), p("DE", 700, 350), p("DESEMPEÑO", 712, 350)]
        self.assertEqual(semestres(folleto(range(1, 7)) + rotulo)[6], ["Cálculo y laboratorio", "Ética"])

    def test_un_semestre_que_falta_deja_afuera_el_plan(self):
        self.assertEqual(semestres(folleto([1, 2, 3, 4, 6, 7])), {})


if __name__ == "__main__":
    unittest.main()
