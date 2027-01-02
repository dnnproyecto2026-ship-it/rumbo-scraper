import unittest

from rumbo_scraper.paises.mallas_ipg import malla, programa_de


def pagina(celdas, filas=1):
    return ('<div class="bloque" style="--cols:5;--filas:%d">' % filas
            + "".join(f'<div class="ciclo">SEMESTRE {n}</div>' for n in range(1, 6))
            + '<div class="grid">' + "".join(f'<div class="a l-espec">{c}</div>' if c else "<div></div>" for c in celdas) + "</div> </div>")


class Ipg(unittest.TestCase):
    def test_por_columnas(self):
        p = pagina(["DIBUJO I", 'COSTOS<span class="mk"><i class="c-a">A</i></span>', "REDES", "VENTAS", "", "", "", "", "", "ÉTICA"], 2)
        self.assertEqual(malla(p), (2, {1: ["Dibujo I"], 2: ["Costos"], 3: ["Redes"], 4: ["Ventas"], 5: ["Ética"]}))

    def test_faltan_celdas_o_materias(self):
        self.assertEqual(malla(pagina(["DIBUJO"] * 4))[1], {})
        self.assertEqual(malla(pagina(["DIBUJO"] * 4 + [""]))[1], {})

    def test_programa(self):
        self.assertEqual(programa_de("tns-en-farmacia-online.html"), "tecnico de nivel superior en farmacia")


if __name__ == "__main__":
    unittest.main()
