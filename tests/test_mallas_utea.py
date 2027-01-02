import unittest

from rumbo_scraper.paises import mallas_utea


def palabra(texto, x, y, ancho=None):
    return {"text": texto, "x0": x, "x1": x + (ancho or 5 * len(texto)), "top": y, "bottom": y + 10}


def fila(y, codigo, nombre, categoria, creditos):
    x, salida = 60, [palabra(codigo, 10, y, 40)]
    for n in nombre.split():
        salida.append(palabra(n, x, y))
        x += 5 * len(n) + 4
    return salida + [palabra(categoria, 300, y)] + [palabra(str(c), 330 + 20 * i, y) for i, c in enumerate((creditos, 2, 2, 4))]


class TecnologicaDeLosAndes(unittest.TestCase):
    def test_ciclos_nombres_partidos_y_electivos(self):
        cursos = [f for i in range(25) for f in fila(20 + 20 * i, f"EF160{10 + i}", f"MATERIA AL ADULTO {i}", "AFP", 1)]
        pagina = ([palabra("PRIMER", 100, 0), palabra("CICLO", 140, 0)] + cursos
                  + [palabra("Fundamentos", 60, 520), palabra("del", 60, 534)]
                  + [palabra("CG16099", 10, 527, 40), palabra("AFG", 300, 527)] + [palabra(str(c), 330 + 20 * i, 527) for i, c in enumerate((3, 2, 2, 4))]
                  + [palabra("28", 330, 560), palabra("50", 350, 560), palabra("50", 370, 560)]
                  + [palabra("ELECTIVOS", 100, 580)] + fila(600, "EF16100", "OPTATIVA", "AFP", 2))
        (materias, cierran), = mallas_utea.leer([pagina])
        self.assertEqual(cierran, [1])
        self.assertEqual(materias[0], (1, "MATERIA AL ADULTO 0"))
        self.assertEqual(materias[-1], (1, "Fundamentos del"))

    def test_une_las_palabras_partidas(self):
        self.assertEqual(mallas_utea._unir([palabra("Ma", 0, 0, 10), palabra("temática", 11, 0, 40), palabra("Básica", 55, 0)]), "Matemática Básica")


if __name__ == "__main__":
    unittest.main()
