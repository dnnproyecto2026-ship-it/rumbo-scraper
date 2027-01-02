import re
import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_uaysen as uaysen


class Uaysen(unittest.TestCase):
    def test_diez_semestres_sin_repetidas_ni_electivos(self):
        for programa, (_, malla) in uaysen.PLANES.items():
            self.assertEqual(len(malla.strip().split("\n")), 10, programa)
        for (programa, materia), veces in Counter((f[2], f[6]) for f in uaysen.filas()).items():
            self.assertEqual(veces, 1, (programa, materia))
            self.assertNotRegex(materia, r"Electivo|Formación Fundamental|^\s|\s$")
            self.assertTrue(re.match(r"[A-ZÁÉÍÓÚÑ]", materia), materia)

    def test_series_numeradas_completas(self):
        romanos = ["I", "II", "III", "IV", "V"]
        for programa in uaysen.PLANES:
            series: dict[str, list[str]] = {}
            for f in uaysen.filas():
                if f[2] == programa and (m := re.fullmatch(r"(.+) (I|II|III|IV|V)", f[6])):
                    series.setdefault(m[1], []).append(m[2])
            for nombre, numeros in series.items():
                self.assertEqual(numeros, romanos[:len(numeros)], (programa, nombre))


if __name__ == "__main__":
    unittest.main()
