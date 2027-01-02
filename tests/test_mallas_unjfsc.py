import unittest

from rumbo_scraper.paises import mallas_unjfsc as m


class Unjfsc(unittest.TestCase):
    def test_toma_el_plan_mas_nuevo(self):
        def tabla(*filas):
            return "<table>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in f) + "</tr>" for f in filas) + "</table>"
        pagina = ("<h3>PLAN DE ESTUDIOS 6</h3>" + tabla(("CICLO", "CÓDIGO", "NOMBRE", "HT"), ("II", "151", "FíSICA II", "3"), ("I", "101", "FíSICA I", "3"),
                                                        ("X", "501", "BIOTECNOLOGÍA (E)", "2"), ("X", "502", "MANEJO DE RESIDUOS (C)", "2"), ("X", "503", "CULTIVOS ANDINOS (COMPLEMENTARIO ESPECIALIZADO)", "2"),
                                                        ("X", "504", "GENÉTICA MICROBIANA (E) O", "2"), ("", "", "20", "4"))
                  + "<h3>PLAN DE ESTUDIOS N° 05</h3>" + tabla(("I", "101", "QUÍMICA", "3")))
        plan, filas = m.leer(pagina)
        self.assertEqual((plan, m.materias(filas)), (6, [(1, "Física I"), (2, "Física II")]))
        self.assertEqual(m.leer("PLAN 05 ( EN EXTINCIÓN)" + tabla(("I", "1", "A", "2")) + "PLAN 06" + tabla(("I", "1", "B", "2")))[1], [(1, "B")])


if __name__ == "__main__":
    unittest.main()
