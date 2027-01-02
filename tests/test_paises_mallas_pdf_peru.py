import unittest

from rumbo_scraper.paises.mallas_pdf_peru import bloques_upn, columnas_cientifica, reponer_fi


def p(texto, x0, top, size=30, fontname="Regular"):
    return {"text": texto, "x0": x0, "x1": x0 + 10 * len(texto), "top": top, "size": size, "fontname": fontname}


class MallasPdfPeru(unittest.TestCase):
    def test_reponer_fi(self):
        v = {"científica", "finanzas", "información", "arte", "cultura"}
        self.assertEqual(reponer_fi("información cientí ca", v), "información científica")
        self.assertEqual(reponer_fi("nanzas", v), "finanzas")
        self.assertEqual(reponer_fi("Arte y cultura", v), "Arte y cultura")

    def test_upn_un_bloque_por_ciclo(self):
        palabras = [p("Ciclo", 328, 315, 32), p("-", 719, 317), p("Textos", 739, 317), p("19", 551, 357, 32, "UltraBold"),
                    p("-", 719, 357), p("Arte", 739, 357), p("moderno", 739, 397), p("-", 489, 520), p("Ética", 509, 520),
                    p("Ciclo", 878, 525, 32)]
        self.assertEqual(bloques_upn(palabras), (2, [["Textos", "Arte moderno"], ["Ética"]]))

    def test_cientifica(self):
        palabras = []
        for i in range(5):
            alto = 100 + 100 * i
            palabras += [p(str(2 * i + 1), 52, alto, 16), p(str(2 * i + 2), 204, alto, 16), p("Física", 60, alto + 30, 7.7),
                         p("Aplicada", 60, alto + 39, 7.7), p("Arte", 60, alto + 52, 7.7), p("Ética", 212, alto + 30, 7.7),
                         p("Nota", 420, alto + 30, 7.0)]
        ciclos = columnas_cientifica(palabras)
        self.assertEqual(sorted(ciclos), list(range(1, 11)))
        self.assertEqual((ciclos[1], ciclos[10]), (["Física Aplicada", "Arte"], ["Ética"]))
        # 10.7 points under the line above is another subject; a lone word 11.2 points under it is still the name.
        ciclos = columnas_cientifica(palabras + [p("Dibujo", 60, 162.7, 7.7), p("Técnico", 100, 162.7, 7.7), p("Básico", 60, 173.9, 7.7)])
        self.assertEqual(ciclos[1], ["Física Aplicada", "Arte", "Dibujo Técnico Básico"])
        self.assertEqual(columnas_cientifica(palabras + [p("*La", 60, 165, 7.7), p("malla", 80, 165, 7.7)]), {})


if __name__ == "__main__":
    unittest.main()
