import unittest

from rumbo_scraper.paises.mallas_duoc import elegir, malla, nombre_de


def materia(nombre, columna, span=1, clase="", periodo=None):
    return (f'<div class="mc-subject{clase}" style="grid-column:{columna} / span {span};grid-row:1" data-sem="{periodo or columna}° X" data-span="{span}">'
            f'<span class="mc-name">{nombre}</span><div class="mc-tags-row"></div></div>')


class Duoc(unittest.TestCase):
    def pagina(self, periodo, extra=""):
        return "".join(f'<span class="mc-sem-label">{n}° {periodo}</span>' for n in (1, 2)) + materia("ÉTICA I", 1) + extra

    def test_semestres_y_bandas(self):
        p = self.pagina("Semestre", materia("TALLER DE SQL", 2) + materia("FORMACIÓN CRISTIANA", 1, 3)
                        + materia("PRÁCTICA LABORAL", 2, 3) + materia("Selec ciona", 2, 1, " mc-men-placeholder"))
        self.assertEqual(malla(p), (2, {1: ["Ética I"], 2: ["Taller de SQL", "Práctica Laboral"]}))

    def test_bimestres_sin_decir_cuantos_por_anio(self):
        p = self.pagina("Bimestre", materia("DIBUJO", 2))
        self.assertEqual(malla(p), (0, {}))
        self.assertEqual(malla(p + "5 Bimestres Anuales")[0], 5)

    def test_bimestres_en_filas_de_cinco(self):
        p = ("5 Bimestres Anuales" + "".join(f'<span class="mc-sem-label">{n}° Bimestre</span>' for n in range(1, 7))
             + "".join(materia(f"DIBUJO {n}", (n - 1) % 5 + 1, periodo=n) for n in range(1, 7)))
        self.assertEqual(malla(p), (5, {n: [f"Dibujo {n}"] for n in range(1, 7)}))

    def test_columna_y_semestre_distintos(self):
        self.assertEqual(malla(self.pagina("Semestre", materia("DIBUJO", 2, periodo=1)))[1], {})

    def test_elegir(self):
        self.assertEqual(elegir(["a/009-x.html", "a/010-x-fol.html"]), "a/009-x.html")
        self.assertIsNone(elegir(["a/021-contenidos.html", "a/021-estrategia.html"]))

    def test_nombre(self):
        self.assertEqual(nombre_de("MODELAMIENTO BIM II"), "Modelamiento BIM II")


if __name__ == "__main__":
    unittest.main()
