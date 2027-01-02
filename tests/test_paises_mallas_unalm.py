import unittest

from rumbo_scraper.paises.mallas_unalm import en_columnas, en_globos, materias


def renglon(x, y, texto, color=0):
    salida = []
    for t in texto.split():
        salida.append({"text": t, "x0": x, "x1": x + 5 * len(t), "top": y, "bottom": y + 8, "non_stroking_color": color})
        x += 5 * len(t) + 3
    return salida


class MallasUnalm(unittest.TestCase):
    def test_columnas(self):
        palabras = []
        for k in range(5):
            palabras += renglon(50 + 140 * k, 100, f"• MATERIA {'ABCDE'[k]}") + renglon(50 + 140 * k, 300, f"• CURSO {'ABCDE'[k]}", color=k % 2)
        palabras += renglon(56, 112, "DEL PERÚ") + renglon(56, 270, "06")
        filas = en_columnas(palabras)
        self.assertEqual([f[:2] for f in filas[:2]], [(1, "MATERIA A DEL PERÚ"), (2, "MATERIA B")])
        self.assertEqual(filas[5][:2], (6, "CURSO A"))
        self.assertEqual(materias(filas)[0], (1, "Materia a del Perú"))
        self.assertEqual([c for c, _ in materias(filas, comun=True)], [1, 2, 3, 4, 5, 6, 8, 10])

    def test_globos(self):
        palabras = []
        for k in range(5):
            y = 100 + 60 * k
            palabras += renglon(10, y, f"1. Izquierda {'ABCDE'[k]}") + renglon(10, y + 10, "2. Electivo") + renglon(150, y, "CICLO")
            palabras += renglon(320, y, f"1. Derecha {'ABCDE'[k]}") + renglon(320, y + 10, "2. Seminario I") + renglon(290, y, "CICLO")
        filas = materias(en_globos(palabras, 480))
        self.assertEqual(filas[0], (1, "Izquierda A"))
        self.assertEqual(filas[-1], (10, "Derecha A"))
        self.assertEqual(len(filas), 10)


if __name__ == "__main__":
    unittest.main()
