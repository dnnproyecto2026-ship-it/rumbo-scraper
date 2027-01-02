import unittest

from rumbo_scraper.paises import mallas_untels


def palabra(texto, x, y):
    return {"text": texto, "x0": x, "x1": x + 5 * len(texto), "top": y, "bottom": y + 10}


def fila(y, codigo, nombre, creditos, x=70):
    salida = [palabra(codigo, 20, y)] if codigo else []
    for n in nombre.split():
        salida.append(palabra(n, x, y))
        x += 5 * len(n) + 4
    return salida + [palabra("S", 250, y), palabra("P", 270, y), palabra("6", 330, y), palabra(str(creditos), 353, y)]


def encabezado(y, romano):
    return [palabra(romano, 20, y), palabra("CICLO", 40, y), palabra("CR", 350, y + 20)]


def total(y, n):
    return [palabra("Total", 150, y)] + [palabra("9", 180 + 20 * i, y) for i in range(4)] + [palabra(str(n), 353, y)]


class Untels(unittest.TestCase):
    def test_lee_ciclos_creditos_y_primera_pasada(self):
        pagina = (encabezado(0, "I") + fila(60, "EGR0101", "Matemática Básica", 5) + fila(100, "", "Electivo", 3) + total(130, 8)
                  + encabezado(200, "I") + fila(260, "EGR0101", "Matemática Básica", 5))
        self.assertEqual(mallas_untels.leer([pagina]), ([(1, "Matemática Básica")], [1]))

    def test_un_encabezado_mal_impreso_no_corre_los_ciclos(self):
        pagina = []
        for i, romano in enumerate(("I", "II", "II")):
            pagina += encabezado(200 * i, romano) + fila(200 * i + 60, f"EGR0{i + 1}01", f"Materia {i}", 4) + total(200 * i + 130, 4)
        self.assertEqual(mallas_untels.leer([pagina])[0], [(i + 1, f"Materia {i}") for i in range(3)])

    def test_los_copiados_suman_sus_creditos(self):
        for programa, (_, texto) in mallas_untels.ESCANEADOS.items():
            self.assertEqual(mallas_untels.copiados(texto)[1], [], programa)
        self.assertEqual(mallas_untels.copiados("\n9|Física I 4|Curso electivo 3\n"), ([(1, "Física I")], [1]))


if __name__ == "__main__":
    unittest.main()
