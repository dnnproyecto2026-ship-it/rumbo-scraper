import unittest

from rumbo_scraper.database.descubrir_enlaces import mejores, nombra, palabras_de, puntaje


class DescubrirEnlaces(unittest.TestCase):
    def test_las_palabras_que_distinguen_una_carrera(self):
        self.assertEqual(palabras_de("Licenciatura en Gestión Ambiental"), ["gestion", "ambiental"])
        self.assertEqual(palabras_de("Tecnicatura Universitaria en Diseño Gráfico"), ["diseno", "grafico"])

    def test_una_direccion_nombra_la_carrera_si_tiene_todas_sus_palabras(self):
        self.assertTrue(nombra("https://u.edu.ar/wp-content/uploads/2024/05/Plan-Lic-Gestion-Ambiental.pdf", "Licenciatura en Gestión Ambiental"))
        self.assertFalse(nombra("https://u.edu.ar/carreras/gestion-cultural", "Licenciatura en Gestión Ambiental"))

    def test_primero_el_pdf_llamado_plan_y_el_mas_nuevo(self):
        dire = ["https://u.edu.ar/carreras/enfermeria", "https://u.edu.ar/uploads/2019/enfermeria.pdf",
                "https://u.edu.ar/uploads/2024/plan-enfermeria.pdf", "https://u.edu.ar/uploads/2022/plan-enfermeria.pdf"]
        self.assertEqual(mejores(dire, "Licenciatura en Enfermería", 3),
                         ["https://u.edu.ar/uploads/2024/plan-enfermeria.pdf", "https://u.edu.ar/uploads/2022/plan-enfermeria.pdf",
                          "https://u.edu.ar/uploads/2019/enfermeria.pdf"])
        self.assertGreater(puntaje(dire[2]), puntaje(dire[0]))

    def test_sin_repetidas(self):
        self.assertEqual(mejores(["https://u/x/medicina", "https://u/x/medicina"], "Medicina"), ["https://u/x/medicina"])


class OtroTitulo(unittest.TestCase):
    def test_el_documento_de_otro_titulo_va_ultimo(self):
        dire = ["https://u.edu.ar/uploads/plan-licenciatura-turismo.pdf", "https://u.edu.ar/uploads/plan-tecnicatura-turismo.pdf"]
        self.assertEqual(mejores(dire, "Tecnicatura en Turismo")[0], dire[1])
        self.assertEqual(mejores(dire, "Licenciatura en Turismo")[0], dire[0])
