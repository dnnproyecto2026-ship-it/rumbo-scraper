import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_santotomas_a_mano import PLANES, filas


class MallasSantoTomasAMano(unittest.TestCase):
    def test_cuenta(self):
        self.assertEqual(len(PLANES), 38)
        self.assertEqual(len(filas()), 1388)
        self.assertEqual(max(f[4] for f in filas() if f[8] == "distancia"), 4)

    def test_sin_repetidas_ni_casilleros(self):
        repetidas = [c for c, n in Counter((f[1], f[2], f[8], f[6]) for f in filas()).items() if n > 1]
        self.assertEqual(repetidas, [])
        casillero = re.compile(r"(?i)electiv|nivelaci|integración de competencias|práctica (laboral|profesional|clínica)|titulaci|internado|\(\*")
        self.assertEqual([f[6] for f in filas() if casillero.search(f[6])], [])


if __name__ == "__main__":
    unittest.main()
