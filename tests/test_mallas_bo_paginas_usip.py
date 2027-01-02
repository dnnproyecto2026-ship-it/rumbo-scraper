import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_bo_paginas as paginas
from rumbo_scraper.paises import mallas_usip

BETHESDA = """<main><span class="x">Semestre <!-- -->1</span><li><span>INF\t111</span>Programación I<span>(8)</span><span>Prerrequisito: <!-- -->MAT 100</span></li>
<span class="x">Semestre <!-- -->2</span><li><span>MAT 112</span>Cálculo I<span>(8)</span></li></main>"""
CUMBRE = """<button> 1ER SEMESTRE </button><p><span>-Ciencia Política</span></p><p><span>-</span>Elaboración y -Evaluación de Proyectos&nbsp;</p>
<p>– Costos-I</p><button>2do Semestre </button><p>-Electiva 1</p><p>-Práctica</p>¿Quieres más información?<p>Escríbenos</p>"""
ANDES = """<div class="d_semestre">1° SEMESTRE</div><ul><li> DERECHO CIVIL II</li><li> TEORÍAS DEL ESTADO</li></ul>"""


class Paginas(unittest.TestCase):
    def nombres(self, codigo, pagina):
        return [(f[5], f[6]) for f in paginas.leer(codigo, "X", "u", pagina)]

    def test_bethesda(self):
        self.assertEqual(self.nombres(paginas.BETHESDA, BETHESDA), [("semestre 1", "Programación I"), ("semestre 2", "Cálculo I")])

    def test_cumbre(self):
        self.assertEqual(self.nombres(paginas.CUMBRE, CUMBRE), [
            ("semestre 1", "Ciencia Política"), ("semestre 1", "Elaboración y Evaluación de Proyectos"), ("semestre 1", "Costos-I"),
            ("semestre 2", "Práctica")])

    def test_andes(self):
        self.assertEqual(self.nombres(paginas.ANDES, ANDES), [("semestre 1", "Derecho civil II"), ("semestre 1", "Teorías del estado")])

    def test_semestre_vacio_o_salteado(self):
        with self.assertRaises(ValueError):
            self.nombres(paginas.ANDES, '<div class="d_semestre">1° SEMESTRE</div><ul></ul>')
        with self.assertRaises(ValueError):
            self.nombres(paginas.ANDES, ANDES.replace("1°", "2°"))


class Usip(unittest.TestCase):
    def test_planes(self):
        cuenta = Counter(f[2] for f in mallas_usip.filas())
        self.assertEqual((len(cuenta), sum(cuenta.values())), (9, 425))
        self.assertEqual({f[4] for f in mallas_usip.filas()}, {1, 2, 3, 4})


if __name__ == "__main__":
    unittest.main()
