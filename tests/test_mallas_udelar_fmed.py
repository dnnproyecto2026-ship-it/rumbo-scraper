import unittest

from rumbo_scraper.paises import mallas_udelar_fmed as m


def fila(*celdas):
    return "<tr>" + "".join(f"<td>{c}</td>" for c in celdas) + "</tr>"


ANIO = (fila("Primer Año") + fila("Materia", "Teórico", "T-P", "Práctico", "Total", "Duración", "") + fila("Básicas")
        + fila("Anatomía", "95,0", "0,0", "0,0", "95,0", "Anual", "Ver") + fila("Salud", "900,0", "0,0", "100,0", "1 000,0", "Primer Semestre", ""))


class Medicina(unittest.TestCase):
    def test_total_de_horas(self):
        bien = ANIO + fila("Total", "995,0", "0,0", "100,0", "1 095,0", "")
        self.assertEqual(m.malla(bien), ({1: [("Anatomía", "Anual"), ("Salud", "Primer Semestre")]}, ""))
        self.assertEqual(len(m.filas_de("X", "grado", bien, 1, "u")[0]), 2)
        self.assertEqual(m.filas_de("X", "grado", bien, 2, "u")[0], [])
        self.assertEqual(m.malla(ANIO + fila("Total", "0", "0", "0", "1 000,0", ""))[0], {})

    def test_anio_sin_cerrar(self):
        self.assertEqual(m.malla(ANIO)[0], {})


if __name__ == "__main__":
    unittest.main()
