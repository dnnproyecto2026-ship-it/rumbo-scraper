import unittest

from rumbo_scraper.paises.mallas_santotomas import HITO, armar, carteles, columnas, cruza, llave, textos


def p(texto, x0, top, ancho=20, size=6):
    return {"text": texto, "x0": x0, "x1": x0 + ancho, "top": top, "bottom": top + size, "size": size}


def caja(x0, top, ancho=54, alto=26, color=(0.9, 0.9, 0.9)):
    return {"x0": x0, "x1": x0 + ancho, "top": top, "bottom": top + alto, "non_stroking_color": color}


class SantoTomas(unittest.TestCase):
    def test_textos_separa_por_el_espacio(self):
        t = textos([p("Cadena", 10, 10), p("de", 32, 10, 5), p("Suministro", 12, 16.5), p("Inglés", 10, 40), p("I", 32, 40, 2), p("(*)", 36, 40, 5)])
        self.assertEqual([x["nombre"] for x in t], ["Cadena de Suministro", "Inglés I"])

    def test_un_cartel_no_se_une_a_la_materia(self):
        t = textos([p("REVISIÓN", 10, 10, size=4.9), p("Regulación", 10, 16.4), p("Urbana", 10, 22)])
        self.assertEqual([x["nombre"] for x in t], ["REVISIÓN", "Regulación Urbana"])
        self.assertEqual(len(carteles([p("CERTIFICACIÓN", 40, 10), p("DE", 30, 16, 8), p("OBRAS", 40, 16), p("21.369", 90, 10)])), 4)

    def test_carteles_no_toca_las_materias(self):
        palabras = [p("CERTIFICACIÓN", 10, 10), p("ACADÉMICA:", 32, 10), p("PROCESOS", 14, 16), p("Cadena", 10, 30), p("A", 80, 10, 3), p("+", 85, 10, 3), p("S", 90, 10, 3)]
        zonas = carteles(palabras)
        self.assertEqual(len(zonas), 6)
        self.assertNotIn(30, [z[1] for z in zonas])

    def test_una_materia_de_dos_columnas(self):
        columna = lambda c: 0 if (c["x0"] + c["x1"]) / 2 < 57 else 1  # noqa: E731
        self.assertFalse(cruza([p("Física", 10, 10), p("Química", 70, 10)], columna))
        self.assertTrue(cruza([p("Proyectos", 34, 10, 22), p("Colaborativos", 58, 10, 30)], columna))
        self.assertTrue(cruza([p("Proyectos", 45, 10)], columna))

    def test_armar_exige_caja_y_texto(self):
        limites = [(0, 54), (60, 114)]
        t = [[{"nombre": "Física", "x": 27, "y": 20}], [{"nombre": "Química", "x": 87, "y": 20}]]
        self.assertEqual(armar(limites, [caja(0, 10), caja(60, 10)], t), {1: ["Física"], 2: ["Química"]})
        self.assertEqual(armar(limites, [caja(0, 10), caja(60, 10), caja(60, 50)], t), {})
        self.assertEqual(armar(limites, [caja(0, 10), caja(60, 10), caja(60, 50, color=(1, 1, 1))], t), {1: ["Física"], 2: ["Química"]})
        t[1].append({"nombre": "Nota al margen", "x": 70, "y": 80})
        self.assertEqual(armar(limites, [caja(0, 10), caja(60, 10)], t), {})

    def test_columnas_y_nombres(self):
        self.assertEqual(columnas([p("SEMESTRE", 5, 0)], [caja(0, 10)]), [(0, 54)])
        self.assertEqual(columnas([p("SEMESTRE", 200, 0)], [caja(0, 10)]), [])
        self.assertEqual(llave("tecnico administracion logistica carrera online"), llave("TECNICO EN ADMINISTRACION LOGISTICA"))
        self.assertNotEqual(llave("INGENIERIA DE EJECUCION EN LOGISTICA"), llave("INGENIERIA EN LOGISTICA"))
        self.assertTrue(HITO.fullmatch("EVALUACIÓNDELDESARROLLODECOMPETENCIASI(*)"))
        self.assertFalse(HITO.fullmatch("PRÁCTICACLÍNICA"))


if __name__ == "__main__":
    unittest.main()
