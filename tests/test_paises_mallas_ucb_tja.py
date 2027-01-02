import unittest

from rumbo_scraper.paises import mallas_ucb_tja as m


def pagina(*semestres):
    return "".join(f'<a class="elementor-accordion-title" tabindex="0">{n}º Semestre</a> </div> <div id="elementor-tab-content-1{n}" class="x"><p>'
                   + "<br />".join(f"• {x}" for x in ms) + "</p></div>" for n, ms in semestres)


class Tarija(unittest.TestCase):
    def test_lee_corrige_y_saltea_las_libres(self):
        hecho = m.plan(pagina((1, ["Algebra Lineal", "Libre 1", "Taller Complementario A"]), *((n, [f"Materia {n}"]) for n in range(2, 9))))
        self.assertEqual(hecho[:2], [["Álgebra Lineal"], ["Materia 2"]])

    def test_rechaza_repetidas_y_semestres_que_faltan(self):
        with self.assertRaises(ValueError):
            m.plan(pagina(*((n, ["Igual"]) for n in range(1, 9))))
        with self.assertRaises(ValueError):
            m.plan(pagina((1, ["A"]), (3, ["B"])))

    def test_arquitectura(self):
        ms = [x for linea in m.ARQUITECTURA[1].strip().split("\n") for x in linea.split("; ")]
        self.assertEqual((len(ms), len(set(ms))), (39, 39))


if __name__ == "__main__":
    unittest.main()
