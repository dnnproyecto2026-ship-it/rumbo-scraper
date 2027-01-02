import unittest

from rumbo_scraper.paises import mallas_unaj

TEXTO = """ 070100 RESERVA                      0   O        0      0
          CICLO I
 050511   MATEMÁTICA BÁSICA              3   O         2      2
 050516   ELECTIVO I                     2   E         0      4   050511-
                                         5             2      6
          CICLO II
 0505A6   ELETRONICA DE POTENCIA         3   O         2      2
                                         4             2      2
ELECTIVOS
 0505E1   TRIBUTACIÓN                    3   O         2      2
"""


class Juliaca(unittest.TestCase):
    def test_obligatorias_y_ciclos_que_cierran(self):
        self.assertEqual(mallas_unaj.leer(TEXTO), ([(1, "MATEMÁTICA BÁSICA"), (2, "ELECTRÓNICA DE POTENCIA")], [1]))


if __name__ == "__main__":
    unittest.main()
