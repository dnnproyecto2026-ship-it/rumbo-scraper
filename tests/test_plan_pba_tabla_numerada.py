import unittest

from rumbo_scraper.parsers.planes_sitios import unidades_de_tablas_numeradas


class TablasNumeradasDeBuenosAires(unittest.TestCase):
    def test_la_corrida_de_numeros_con_su_anio_y_nada_fuera_de_turno(self):
        filas = [["AÑO", "CAMPO", "UNIDAD CURRICULAR"],
                 ["1° AÑO", "General", "1.Comunicación", "Fundamento", "2- Fisicoquímica"],
                 ["", "Específica", "3. Redes y", "", ""], ["", "", "Datos", "", ""],
                 ["2do", "General", "4. Inglés 2"],
                 ["", "", "2. Certificado de elaborador"]]
        self.assertEqual(unidades_de_tablas_numeradas(filas),
                         [("Comunicación", 1), ("Fisicoquímica", 1), ("Redes y Datos", 1), ("Inglés 2", 2)])

    def test_un_nombre_cortado_sin_continuacion_no_se_lee(self):
        self.assertEqual(unidades_de_tablas_numeradas([["1ro", "1. Matemática y"], ["", ""]]), [])


if __name__ == "__main__":
    unittest.main()
