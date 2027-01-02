import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_utepsa as m


class Utepsa(unittest.TestCase):
    def test_cuentas(self):
        cuenta = Counter((f[1], f[2]) for f in m.filas())
        self.assertEqual(len(cuenta), 16)
        self.assertEqual(sum(cuenta.values()), 759)
        self.assertEqual(cuenta[m.UTEPSA, "Derecho"], 50)
        self.assertEqual(cuenta[m.UPSA, "Derecho"], 49)

    def test_nombres_con_la_pagina_por_fuente(self):
        de_pagina = [f for f in m.filas() if "/index.php/" in f[7]]
        self.assertEqual(len(de_pagina), sum(len(nombres) for _, nombres in m.EN_LA_PAGINA.values()))

    def test_sin_electivas_ni_modalidades(self):
        for f in m.filas():
            self.assertNotRegex(f[6], r"(?i)electiva|modalidad de grad")

    def test_semestres_que_la_pagina_repite(self):
        por = {}
        for f in m.filas():
            por.setdefault((f[2], f[5]), set()).add(f[6])
        self.assertIn("Fundamentos de Publicidad", por["Ingeniería en Marketing y Publicidad", "semestre 3"])
        self.assertIn("Operaciones Unitarias", por["Ingeniería Industrial y Comercial", "semestre 5"])


if __name__ == "__main__":
    unittest.main()
