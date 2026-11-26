import unittest

from rumbo_scraper.parsers import planes_sitios


class PlanIndiceNumerado(unittest.TestCase):
    def test_el_anio_sale_de_la_unidad_o_de_su_seccion(self):
        indice = "\n".join([
            "6.2.1 PRIMER AÑO                                      Pág. 30",
            "      6.2.1.1 Pedagogía                               Pág. 31",
            "      6.2.1.2 Didáctica General                       Pág. 32",
            "6.3 CAMPO DE LA FORMACIÓN ESPECÍFICA                  Pág. 49",
            "6.3.1.1 Marco Orientador del Área Matemática          Pág. 49",
            "      6.3.1.1.1 Matemática y su Didáctica I (Primer año)     Pág. 52",
            "      6.3.1.1.2 Matemática y su Didáctica II (Segundo año)   Pág. 54",
            "      6.4.2   Práctica Docente II SEGUNDO AÑO                Pág. 108",
        ])
        self.assertEqual(planes_sitios.plan_indice_numerado(indice), [
            ("Pedagogía", 1), ("Didáctica General", 1), ("Matemática y su Didáctica I", 1),
            ("Matemática y su Didáctica II", 2), ("Práctica Docente II", 2)])


if __name__ == "__main__":
    unittest.main()
