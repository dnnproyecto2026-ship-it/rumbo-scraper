import unittest

from rumbo_scraper.paises import mallas_uruguay_copiadas as m


class Copiadas(unittest.TestCase):
    def test_cada_bloque_cierra_con_sus_creditos(self):
        for _, programa, _, _, bloques in m.PLANES:
            for _, periodo, declarados, bloque in bloques:
                if declarados is not None:
                    self.assertEqual(m.materias(bloque, True)[1], declarados, (programa, periodo))

    def test_totales_de_carrera(self):
        total = {p: sum(b[2] for b in bs) for _, p, _, _, bs in m.PLANES if bs[0][2] is not None}
        self.assertEqual(total["Traductorado Público Inglés"], 320)
        self.assertEqual(total["Licenciatura en Biotecnología"], 360)
        self.assertEqual(total["Corrección de Estilo"], 193)
        self.assertEqual(total["Licenciatura en Relaciones Internacionales"], 207)

    def test_sin_repetidas(self):
        for _, programa, _, _, bloques in m.PLANES:
            nombres = [n for b in bloques for n in m.materias(b[3], b[2] is not None)[0]]
            self.assertEqual(len(nombres), len(set(nombres)), programa)


if __name__ == "__main__":
    unittest.main()
