import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_uandes_a_mano import filas


class MallasUandes(unittest.TestCase):
    def test_cuantas(self):
        cuantas = Counter(f[2] for f in filas())
        self.assertEqual({"ADMINISTRACION DE SERVICIOS": 46, "LICENCIATURA EN LITERATURA": 44, "BACHILLERATO EN DERECHO": 16,
                          "BACHILLERATO EN INGENIERIA CIVIL": 15, "BACHILLERATO EN INGENIERIA COMERCIAL": 14, "BACHILLERATO EN MEDICINA": 16,
                          "BACHILLERATO EN ODONTOLOGIA": 16, "BACHILLERATO EN PSICOLOGIA": 16, "INGENIERIA COMERCIAL": 39,
                          "BACHILLERATO EN ENFERMERIA": 15, "BACHILLERATO DE OBSTETRICIA Y PUERICULTURA": 15}, dict(cuantas))

    def test_sin_repetidas_ni_lugares_a_elegir(self):
        self.assertEqual([], [k for k, n in Counter((f[2], f[6]) for f in filas()).items() if n > 1])
        self.assertEqual([], [f[6] for f in filas() if re.search(r"(?i)electiv|optativ|minor|^PEG|^libre|pr[aá]ctica prof|\*", f[6])])


if __name__ == "__main__":
    unittest.main()
