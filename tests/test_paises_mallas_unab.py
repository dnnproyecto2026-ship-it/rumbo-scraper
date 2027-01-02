import unittest

from rumbo_scraper.paises.mallas_unab import comunes, malla


def pagina(*semestres):
    n, trozos = 0, []
    for i, materias in enumerate(semestres, 1):
        trozos.append(f'<h2 class="malla-semestre-titulo">\n Semestre {i} </h2>')
        for m in materias:
            n += 1
            trozos.append(f'<span class="malla-asignatura-numero"> {n} </span><span class="malla-asignatura-nombre">\n {m} </span>')
    return "".join(trozos)


class MallasUnab(unittest.TestCase):
    def test_lee_y_toma_lo_comun(self):
        una, otra = (malla(pagina(["Química &amp; Vida", "Física"], ["Electivo I", ultima])) for ultima in ("Óptica", "Audiología"))
        self.assertEqual({1: ["Química & Vida", "Física"], 2: ["Electivo I", "Óptica"]}, una)
        self.assertEqual([(1, "Química & Vida"), (1, "Física"), (2, "Óptica")], comunes([una]))
        self.assertEqual([(1, "Química & Vida"), (1, "Física")], comunes([una, otra]))

    def test_una_materia_de_menos_frena(self):
        with self.assertRaises(ValueError):
            malla(pagina(["Química", "Física"]).replace("Física", " "))


if __name__ == "__main__":
    unittest.main()
