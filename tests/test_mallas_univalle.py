import unittest

from rumbo_scraper.paises import mallas_univalle as u

BUENO = """
1er. SEMESTRE
BIOLOGÍA                                   BIO 100   4   80   3,2   Ninguno
ENFERMERÍA DE URGENCIAS Y
                                           ENF 100   6   120  4,8   BIO 100
EMERGENCIAS
                              TOTAL                  10  200  8,0
2do. SEMESTRE
SEMINARIO DE TITULACIÓN I                  SEM 200   0   200  8,0
                              TOTAL                  0   200  8,0
"""


class MallasUnivalle(unittest.TestCase):
    def test_lee_nombres_partidos_y_filas_sin_horas(self):
        self.assertEqual([(n, m) for _, n, m in u.leer(BUENO)],
                         [(1, "BIOLOGÍA"), (1, "ENFERMERÍA DE URGENCIAS Y EMERGENCIAS"), (2, "SEMINARIO DE TITULACIÓN I")])

    def test_rechaza_si_falta_una_fila(self):
        with self.assertRaises(ValueError):
            u.leer("\n".join(l for l in BUENO.splitlines() if "BIOLOGÍA" not in l))

    def test_rechaza_bloque_sin_total(self):
        with self.assertRaises(ValueError):
            u.leer(BUENO.rsplit("TOTAL", 1)[0])

    def test_corrige_erratas(self):
        self.assertEqual(u.corregir("Mcrobiología II"), "Microbiología II")


if __name__ == "__main__":
    unittest.main()
