"""Villarreal's grids: boxes found by their "CRÉDITOS" label and lines, broken words, certificates left out."""
import unittest

from rumbo_scraper.paises import mallas_unfv as m


def palabra(texto, x0, top, ancho=None):
    x1 = x0 + (ancho or 4 * len(texto))
    return {"text": texto, "x0": x0, "x1": x1, "top": top, "bottom": top + 4, "cx": (x0 + x1) / 2, "cy": top + 2}


class Grilla(unittest.TestCase):
    def test_el_nombre_llega_hasta_el_borde_de_la_caja(self):
        # "DE" sits past the line that separates the label from its number: it still belongs to the name.
        palabras, lineas = [], []
        for i in range(12):
            y = 100 + 40 * i
            palabras += [palabra(str(i + 1), 40, y), palabra("GESTION", 5, y + 10), palabra("DE", 68, y + 10), palabra("EMPRESAS", 5, y + 16),
                         palabra("CRÉDITOS:", 10, y + 26), palabra("3", 70, y + 26)]
            lineas += [(0, y, y + 32), (60, y + 22, y + 32), (80, y, y + 32)]
        columnas = m.columnas_de(palabras, lineas)
        self.assertEqual(1, len(columnas))
        self.assertEqual((1, "GESTION DE EMPRESAS"), columnas[0][0])
        self.assertEqual(12, len(columnas[0]))

    def test_une_las_palabras_partidas(self):
        self.assertEqual("COMUNICACIÓN Y REDACCIÓN", m.unir("COMUNICAC IÓN Y REDACCIÓN")[1])

    def test_deja_afuera_lo_que_no_es_materia(self):
        filas = [(1, 1, "INGLÉS I"), (1, 6, "ACTIVIDADES CULTURALES Y DEPORTIVAS"), (5, 37, "QUECHUA I (CP52.1)"), (8, 9, "E BIOQUÍMICA CLÍNICA"),
                 (9, 65, "PRÁCTICAS PRE PROFESIONALES I"), (10, 66, "TRABAJODE INVESTIGACIÓN"), (2, None, "SEGUNDO SEMESTRE"), (2, 9, "INGLÉS I")]
        self.assertEqual([(1, "Inglés I"), (5, "Quechua I")], m.materias(filas))

    def test_las_leidas_a_mano_estan_completas(self):
        for programa in m.A_MANO:
            url, lista = m.a_mano(programa)
            self.assertIn(m.PLANES[programa], url)
            self.assertGreater(len(lista), 40)
            self.assertEqual(len(lista), len({n for _, n in lista}), programa)


if __name__ == "__main__":
    unittest.main()
