import unittest
from collections import Counter, defaultdict

from rumbo_scraper.paises import mallas_ulat_a_mano as m


class Ulat(unittest.TestCase):
    def test_cuentas_por_carrera_y_sin_repetidas(self):
        filas = m.filas()
        self.assertEqual(Counter(f[2] for f in filas), {
            "Medicina": 58, "Auditoría": 46, "Derecho": 49, "Ciencias de la Educación": 43, "Enfermería": 42, "Ingeniería Civil": 52,
            "Geodesia y Topografía": 49, "Ingeniería de Sistemas": 43, "Odontología": 52})
        por_carrera = defaultdict(list)
        for f in filas:
            por_carrera[f[2]].append(f[6].lower())
        for carrera, nombres in por_carrera.items():
            self.assertEqual(len(nombres), len(set(nombres)), carrera)

    def test_semestres_seguidos(self):
        semestres = defaultdict(set)
        for f in m.filas():
            semestres[f[2]].add(int(f[5].split()[1]))
        for carrera, vistos in semestres.items():
            self.assertEqual(sorted(vistos), list(range(1, max(vistos) + 1)), carrera)


if __name__ == "__main__":
    unittest.main()
