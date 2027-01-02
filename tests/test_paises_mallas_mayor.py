import unittest

from rumbo_scraper.paises import mallas_mayor as m


def palabra(texto, x, y, ancho=20):
    return {"text": texto, "x0": x - ancho / 2, "x1": x + ancho / 2, "top": y, "bottom": y + 7}


def caja(x, y):
    return {"x0": x - 30, "x1": x + 30, "top": y, "bottom": y + 39}


ENCABEZADO = [p for n, x in ((2, 200), (1, 100)) for p in (palabra("Semestre", x - 10, 10), palabra(str(n), x + 15, 10, 4))]


class Mayor(unittest.TestCase):
    def test_caja_bajo_su_semestre(self):
        palabras = ENCABEZADO + [palabra("Redes", 200, 40), palabra("Electro-", 100, 40), palabra("magnetismo", 100, 50), palabra("Electivo", 95, 90), palabra("1", 110, 90, 4)]
        formas = [caja(200, 30), caja(100, 30), caja(101, 31), caja(100, 80)]
        self.assertEqual(m.plan_de(palabras, formas), [(1, "semestre", "Electromagnetismo"), (2, "semestre", "Redes")])

    def test_texto_sin_caja(self):
        palabras = ENCABEZADO + [palabra("Redes", 200, 40), palabra("Cálculo", 100, 40), palabra("Física", 100, 90), palabra("Química", 200, 90)]
        with self.assertRaises(ValueError):
            m.plan_de(palabras, [caja(200, 30), caja(100, 30), caja(200, 80)])

    def test_faltan_encabezados(self):
        with self.assertRaises(ValueError):
            m.plan_de(ENCABEZADO[:2], [])

    def test_guion_que_queda(self):
        self.assertEqual(m.texto_de([palabra("lógico-", 100, 40), palabra("matemático", 100, 50)]), "lógico-matemático")

    def test_copiadas_sin_repetidas(self):
        for programa, _, tramos in m.COPIADAS.values():
            todas = [x for t in tramos for x in t.split("|")]
            self.assertEqual(len(todas), len(set(todas)), programa)


if __name__ == "__main__":
    unittest.main()
