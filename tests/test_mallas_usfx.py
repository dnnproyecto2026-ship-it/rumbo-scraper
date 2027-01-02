import unittest

from rumbo_scraper.paises import mallas_usfx as u


def fila(n, nombre, tipo):
    return "<tr>" + "".join(f"<td>{c}&nbsp;</td>" for c in (n, f"MAT{n}00", nombre, tipo, 2, 2, "", 4, "", "", "Lista")) + "</tr>"


def pagina(*cursos):
    cuerpo = "".join(f'<tr><td colspan="11"><strong>Curso: {i} </strong></td></tr>' + "".join(filas) for i, filas in enumerate(cursos, 1))
    return f"<p>Carrera : TOPOGRAFÍA</p><p>Plan No : 12</p><table>{cuerpo}</table>"


class MallasUsfx(unittest.TestCase):
    def test_lee_y_deja_fuera_las_optativas(self):
        carrera, filas = u.leer(pagina([fila(1, "FÍSICA I", "N"), fila(2, "MARKETING", "O")], [fila(3, "FÍSICA II", "G")]))
        self.assertEqual(carrera, "TOPOGRAFÍA")
        self.assertEqual(u.plan(filas, 3), [(1, "", "Física I"), (2, "", "Física II")])

    def test_mas_cursos_que_anios_son_semestres(self):
        filas = [(c, "N", f"FÍSICA {r}") for c, r in enumerate(("I", "II", "III", "IV"), 1)]
        self.assertEqual([x[:2] for x in u.plan(filas, 2)], [(1, "semestre 1"), (1, "semestre 2"), (2, "semestre 3"), (2, "semestre 4")])

    def test_tipo_desconocido_repetidas_y_huecos(self):
        with self.assertRaises(ValueError):
            u.leer(pagina([fila(1, "FÍSICA I", "X")]))
        with self.assertRaises(ValueError):
            u.plan([(1, "N", "FÍSICA I"), (2, "N", "Física I")], 5)
        with self.assertRaises(ValueError):
            u.plan([(1, "N", "FÍSICA I"), (3, "N", "FÍSICA II")], 5)

    def test_erratas_y_siglas(self):
        self.assertEqual(u.nombre_propio("CONTRUCCIONES I"), "Construcciones I")
        self.assertEqual(u.nombre_propio("MÁQUINAS CNC"), "Máquinas CNC")


if __name__ == "__main__":
    unittest.main()
