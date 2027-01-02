import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_udelar_fhce as m


class HumanidadesUdelar(unittest.TestCase):
    def test_creditos_y_repetidas(self):
        filas = m.filas()  # raises if a semester does not add up to what it declares
        self.assertEqual([k for k, n in Counter((f[2], f[6].lower()) for f in filas).items() if n > 1], [])
        self.assertEqual(len({f[2] for f in filas}), len(m.PLANES))

    def test_total_de_la_carrera(self):
        totales = {p: sum(d for d, _ in s) for p, _, s in m.PLANES}
        self.assertEqual({k: totales[k] for k in ("Educación", "Filosofía", "Letras", "Lingüística", "Dramaturgia")},
                         {"Educación": 360, "Filosofía": 360, "Letras": 363, "Lingüística": 366, "Dramaturgia": 180})


if __name__ == "__main__":
    unittest.main()
