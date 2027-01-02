import re
import unittest
from collections import Counter

from rumbo_scraper.paises.mallas_uai_a_mano import filas


class MallasUaiAMano(unittest.TestCase):
    def test_seis_carreras_sin_repetidas(self):
        veces = Counter((f[2], f[6]) for f in filas())
        self.assertEqual(len({p for p, _ in veces}), 6)
        self.assertEqual([k for k, n in veces.items() if n > 1], [])

    def test_sin_casilleros(self):
        casillero = re.compile(r"Electiv|^Disciplinar|^Major|Concentration|Titulaci|Práctica Profesional|^$|  ")
        self.assertEqual([f[6] for f in filas() if casillero.search(f[6]) or f[6] != f[6].strip()], [])

    def test_anio_del_semestre(self):
        por = {(f[2], f[6]): (f[4], f[5]) for f in filas()}
        self.assertEqual(por["INTERNATIONAL MANAGEMENT", "Global Marketing Strategy"], (5, "semestre 9"))
        self.assertEqual(por["DOBLE TITULO INGENIERIA COMERCIAL SOCIOLOGIA", "Marketing"], ("", ""))


if __name__ == "__main__":
    unittest.main()
