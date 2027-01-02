import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_udec_pedagogias_a_mano import filas


class MallasUdecPedagogias(unittest.TestCase):
    def test_doce_carreras_sin_repetidas(self):
        veces = Counter((f[2], f[6]) for f in filas())
        self.assertEqual(12, len({p for p, _ in veces}))
        self.assertEqual([], [c for c, n in veces.items() if n > 1])

    def test_sin_casilleros_ni_practicas(self):
        fuera = r"(?i)electiv|complementari|^formaci[oó]n general|trabajo |pr[aá]ctica (inicial|intermedia|avanzada|profesional)|internado|diagn[oó]stica"
        self.assertEqual([], [f[6] for f in filas() if re.search(fuera, f[6]) or f[6] != f[6].strip()])

    def test_periodos_de_traduccion(self):
        por = {f[6]: (f[4], f[5]) for f in filas() if f[2].startswith("TRADUCCION")}
        self.assertEqual((1, "semestres 1 y 2"), por["Lengua Extranjera A I"])
        self.assertEqual((3, "semestre 5"), por["Literatura en Lengua Extranjera A"])
        self.assertEqual((4, "semestres 7 y 8"), por["Metodología y Práctica Traducción Lengua Extranjera B II"])
        self.assertEqual((4, "semestre 7"), por["Iniciación Traducción Inversa"])


if __name__ == "__main__":
    unittest.main()
