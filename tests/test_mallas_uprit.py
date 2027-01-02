import unittest

from rumbo_scraper.paises import mallas_uprit as m


class Uprit(unittest.TestCase):
    def test_lee_cada_ciclo_una_vez(self):
        def ciclo(n, *cursos):
            return f"<b>Ciclo {n}</b><ul>" + "".join(f'<li>\n<div class="text">\n {c} \n</div>\n</li>' for c in cursos) + "</ul>"
        pagina = ciclo("I", "MATEMÁTICA BÁSICA", "F&Iacute;SICA") + ciclo("II", "CÁLCULO I", "ELECTIVO I") + ciclo("I", "OTRA")
        self.assertEqual(m.leer(pagina), [(1, "MATEMÁTICA BÁSICA"), (1, "FÍSICA"), (2, "CÁLCULO I"), (2, "ELECTIVO I")])
        self.assertEqual(m.materias(m.leer(pagina)), [(1, "Matemática básica"), (1, "Física"), (2, "Cálculo I")])


if __name__ == "__main__":
    unittest.main()
