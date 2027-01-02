import unittest
from collections import Counter

from rumbo_scraper.paises import mallas_bo_fotos as fotos


class Fotos(unittest.TestCase):
    def test_cuentas(self):
        cuenta = Counter(f[2:4] for f in fotos.filas())
        self.assertEqual(cuenta, {("Ingeniería Sistemas", "grado"): 44, ("Electricidad Industrial", "tecnicatura"): 36, ("Farmacia", "grado"): 30,
                                  ("Ingeniería Informática", "grado"): 44, ("Ingeniería Electromecánica", "grado"): 56, ("Contaduría Pública", "grado"): 45,
                                  ("Economía", "grado"): 44, ("Información y Control de Gestión", "grado"): 52, ("Psicología", "grado"): 58,
                                  ("Arquitectura", "grado"): 60, ("Ciencias de la Educación", "grado"): 45, ("Ofimática", "tecnicatura"): 37,
                                  ("Construcciones Civiles", "tecnicatura"): 40, ("Construcciones Civiles", "grado"): 56})

    def test_cada_semestre_con_su_foto(self):
        fuentes = {(f[5], f[7].split("/")[6]) for f in fotos.filas() if f[2:4] == ("Construcciones Civiles", "grado")}
        self.assertEqual(len(fuentes), 10)
        self.assertIn(("semestre 5", "pensumB+%281%29.jpg"), fuentes)
        self.assertIn(("semestre 10", "pensumC.jpg"), fuentes)


if __name__ == "__main__":
    unittest.main()
