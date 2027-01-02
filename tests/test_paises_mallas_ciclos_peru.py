import unittest

from rumbo_scraper.paises import mallas_ciclos_peru as m


def lista(*materias):
    return "<ul>" + "".join(f"<li>{x}</li>" for x in materias) + "</ul>"


class Ciclos(unittest.TestCase):
    def test_encabezados(self):
        for texto, n in (("Ciclo 01", 1), ("Primer ciclo", 1), ("SEGUNDO CICLO", 2), ("Ciclo 0 (pre-formación)", 0), ("7 Semestre", 7), ("1er ciclo", 1), ("10mo ciclo", 10),
                         ("Ciclo X", 10), ("Décimo ciclo", 10), ("Primer año", None), ("Malla curricular", None)):
            self.assertEqual(m.ciclo_de(texto), n, texto)

    def test_ciclo_cero_y_dos_mallas(self):
        pagina = "<h4>Ciclo 0</h4>" + lista("Nivelación") + 2 * ("<h4>Ciclo 1</h4>" + lista("Álgebra") + "<h4>Ciclo 2</h4>" + lista("Física"))
        self.assertEqual(m.grillas(pagina), [{1: ["Álgebra"], 2: ["Física"]}] * 2)

    def test_electivas_despues_de_la_malla(self):
        pagina = "<p>Ciclo 10</p><h5>MLOps</h5><span>3 créditos</span><span>Certificaciones continuas</span><p>Hardware</p><h5>Sistemas</h5>"
        self.assertEqual(m.grillas(pagina), [{10: ["MLOps"]}])

    def test_rotulos_y_materia_partida(self):
        pagina = "<span>Primer ciclo</span>" + lista("DERECHO REGISTRAL Y", "NOTARIAL", "2do año", "ELECTIVO")
        self.assertEqual(m.grillas(pagina), [{1: ["DERECHO REGISTRAL Y NOTARIAL"]}])

    def test_peruana_union(self):
        pagina = '<h1 class="x">CICLO</h1> <div class="dsm_card_carousel_child_subtitle">03</div><div><ol><li>Física I</li></ol></div>'
        self.assertEqual(m.grillas(pagina), [{3: ["Física I"]}])

    def test_malla(self):
        grilla = {n: [f"Materia {n}", "Electivo I", "Prácticas Preprofesionales", "Proyecto Final I"] for n in range(1, 11)}
        self.assertEqual(m.malla(grilla, 5), ([(n, f"Materia {n}") for n in range(1, 11)], ""))
        self.assertEqual(m.malla(grilla, 6)[0], [])
        del grilla[4]
        self.assertEqual(m.malla(grilla, 5)[0], [])

    def test_tacna(self):
        pagina = '<span class="a">1°</span><span class="b">CICLO</span><ul><li><i></i>Matemática</li></ul><span>2°</span> <span>CICLO</span><ul><li>Física</li></ul><ul><li>Intranet</li></ul>'
        self.assertEqual(m.grillas(pagina), [{1: ["Matemática"], 2: ["Física"]}])


if __name__ == "__main__":
    unittest.main()
