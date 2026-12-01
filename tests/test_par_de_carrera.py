import unittest

from rumbo_scraper.database.par_de_carrera import par_en_catalogo


class ParDeCarrera(unittest.TestCase):
    def test_los_casos_reales_que_se_perdian(self):
        for nombre, catalogo in [("Licenciatura en Ciencia Política", "Ciencia Política"),
                                 ("Tecnicatura en Gestión de PyMEs", "Tecnicatura en Gestión de Pymes"),
                                 ("Profesorado Universitario de Educación Inicial", "Profesorado Universitario en Educación Inicial"),
                                 ("Licenciatura en Lengua y Literatura Inglesa", "Licenciatura en Lengua y Literatura Inglesas"),
                                 ("Traductorado Público de Inglés", "Traductorado Público en Inglés"),
                                 ("Tecnicatura Universitaria en Producción Agropecuaria", "Tecnicatura Superior Universitaria en Producción Agropecuaria"),
                                 ("Diseño y Estéticas de la Moda", "Diseño y Estéticas de la Moda (Diseño de Moda y Producción)")]:
            self.assertEqual(par_en_catalogo(nombre, [catalogo, "Otra Carrera"]), catalogo)

    def test_titulos_distintos_nunca_son_la_misma_carrera(self):
        self.assertIsNone(par_en_catalogo("Tecnicatura en Turismo", ["Licenciatura en Turismo"]))
        self.assertIsNone(par_en_catalogo("Profesorado de Historia", ["Licenciatura en Historia"]))

    def test_con_dos_posibles_no_elige_salvo_que_uno_tenga_el_mismo_titulo(self):
        self.assertIsNone(par_en_catalogo("Licenciatura en Diseño", ["Diseño", "Diseño (Sede Centro)"]))
        self.assertEqual(par_en_catalogo("Licenciatura en Diseño", ["Diseño", "Licenciatura en Diseño Web", "Licenciatura de Diseño"]), "Licenciatura de Diseño")

    def test_palabras_de_mas_no_son_la_misma_carrera(self):
        self.assertIsNone(par_en_catalogo("Licenciatura en Gestión de Tecnología de la Información", ["Licenciatura en Gestión de la Tecnología"]))
        self.assertIsNone(par_en_catalogo("Tecnicatura universitaria en Sistemas Digitales", ["Tecnicatura Universitaria en Agroalimentos"]))

    def test_la_modalidad_no_distingue_una_carrera(self):
        self.assertEqual(par_en_catalogo("Doctorado en Educación", ["Doctorado en Educación - Presencial / Híbrida", "Doctorado en Física"]),
                         "Doctorado en Educación - Presencial / Híbrida")
        self.assertEqual(par_en_catalogo("Maestría en Periodismo Documental", ["Maestría en Periodismo Documental - Presencial / Híbrida"]),
                         "Maestría en Periodismo Documental - Presencial / Híbrida")
        self.assertIsNone(par_en_catalogo("Maestría en Periodismo", ["Maestría en Periodismo Documental - Presencial / Híbrida"]))


class MismaCarreraTests(unittest.TestCase):
    def test_nombre_mas_largo_del_catalogo(self):
        from rumbo_scraper.database.par_de_carrera import par_en_catalogo

        self.assertEqual(par_en_catalogo("Licenciatura en Sistemas", ["Licenciatura en Sistemas de Información", "Analista"]),
                         "Licenciatura en Sistemas de Información")
        self.assertEqual(par_en_catalogo("Contador Público", ["Contador Público Nacional"]), "Contador Público Nacional")
        # (Only when the catalogue has that name; its own exact name first.)
        self.assertIsNone(par_en_catalogo("Contador Público", ["Licenciatura en Economía"]))
        self.assertEqual(par_en_catalogo("Contador Público", ["Contador Público", "Contador Público Nacional"]), "Contador Público")


class ErratasDeLosTerciarios(unittest.TestCase):
    def test_la_erreta_y_el_nombre_viejo_son_la_misma_carrera(self):
        from rumbo_scraper.database.par_de_carrera import par_en_catalogo

        self.assertEqual(par_en_catalogo("Tecnicatura Superior en Producción Agrícola Ganadera",
                                         ["Tecnicatura Superior en Producción Agrícolo Ganadera", "Tecnicatura Superior en Turismo"]),
                         "Tecnicatura Superior en Producción Agrícolo Ganadera")
        self.assertEqual(par_en_catalogo("Tecnicatura Superior en Acompañamiento Terapéutico",
                                         ["Tecnicatura Superior en Acompañante Terapéutico"]),
                         "Tecnicatura Superior en Acompañante Terapéutico")
        self.assertIsNone(par_en_catalogo("Tecnicatura Superior en Acompañamiento Terapéutico", ["Tecnicatura Superior en Turismo"]))
