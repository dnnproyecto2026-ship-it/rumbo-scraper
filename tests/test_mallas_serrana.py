import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_serrana_a_mano as m


class Serrana(unittest.TestCase):
    def test_cantidad_por_anio(self):
        anios = Counter((f[2], f[4]) for f in m.filas())
        for carrera in m.ANUALES:
            esperadas = [10] * len(m.ANUALES[carrera][1])
            if "Contables" in carrera:
                esperadas[3] = 9  # one subject is printed twice
            self.assertEqual([anios[carrera, a] for a in range(1, len(esperadas) + 1)], esperadas, carrera)
        self.assertEqual([anios["Licenciatura en Enfermería", a] for a in range(1, 6)], [10, 10, 12, 11, 5])

    def test_sin_repetidas_ni_optativas(self):
        claves = [(f[2], f[6]) for f in m.filas()]
        self.assertEqual(len(claves), len(set(claves)))
        self.assertFalse([c for c in claves if "Optativa" in c[1] or "Tesina" in c[1]])


if __name__ == "__main__":
    unittest.main()
