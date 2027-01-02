import unittest

from rumbo_scraper.paises import mallas_utec_titulos as t


class MallasUtecTitulos(unittest.TestCase):
    def test_los_creditos_cierran(self):
        filas = t.copiadas()  # raises if a semester does not add up
        self.assertEqual(len({f[2] for f in filas}), len(t.POR_SEMESTRE) + len(t.POR_BLOQUES))

    def test_titulo_intermedio_es_el_comienzo_de_la_carrera(self):
        por = {}
        for f in t.copiadas():
            por.setdefault(f[2], []).append(f[4:7])
        largo, corto = por["Ingeniería Biomédica"], por["Tecnólogo en Ingeniería Biomédica"]
        self.assertEqual(corto, largo[:len(corto)])
        self.assertEqual(corto[-1][1], "semestre 6")

    def test_seis_semestres(self):
        u = [((n + 1) // 2, f"semestre {n}", f"M{n}") for n in range(1, 9)] + [(1, "semestre 1", "Física"), (3, "semestre 5", "Optativa I")]
        self.assertEqual([x[2] for x in t.seis_semestres(u, {"Física"})], [f"M{n}" for n in range(1, 7)])
        with self.assertRaises(ValueError):
            t.seis_semestres(u[:4], set())
        with self.assertRaises(ValueError):
            t.seis_semestres(u, {"No está"})


if __name__ == "__main__":
    unittest.main()
