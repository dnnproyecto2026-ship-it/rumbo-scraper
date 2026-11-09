import unittest

from rumbo_scraper.spiders.cursos_comun import semanas
from rumbo_scraper.spiders.cursos_digitalhouse import ficha as ficha_dh
from rumbo_scraper.spiders.cursos_educacionit import ficha as ficha_eit
from rumbo_scraper.spiders.cursos_henry import ficha as ficha_henry


class Duraciones(unittest.TestCase):
    def test_en_semanas(self):
        self.assertEqual(semanas("10 semanas"), 10)
        self.assertEqual(semanas("6 meses"), 26)
        self.assertEqual(semanas("5 meses y medio"), 23.8)
        self.assertEqual(semanas("tres meses"), 13)
        self.assertIsNone(semanas("86 horas"))


class Proveedores(unittest.TestCase):
    def test_digital_house(self):
        f = ficha_dh('<script type="application/ld+json">{"@type":"Course","name":"Certificación Data Science","description":"IA"}</script>'
                     "<p>Nivel: Intermedio Horas de contenido 86 horas Tiempo estimado de cursada 6 meses Acceso a la plataforma 12 meses "
                     "Modalidad de cursada On Demand Acceso a Discord</p>", "https://www.digitalhouse.com/productos/datos/data-science")
        self.assertEqual((f["nombre"], f["nivel"], f["horas"], f["duracion_semanas"], f["modalidad"], f["area"]),
                         ("Certificación Data Science", "Intermedio", 86, 26, "On Demand", "datos"))

    def test_henry_carrera_y_curso(self):
        carrera = ficha_henry("<h1>Data Analytics</h1><p>Full Time Duración 4 meses Contenido en vivo y on demand Dedicación: +40 horas "
                              "semanales Part Time Duración 8 meses Contenido Dedicación: +15 horas semanales</p>", "https://www.soyhenry.com/data-analytics")
        self.assertEqual((carrera["tipo"], carrera["duracion_semanas"], len(carrera["formas_de_cursar"])), ("carrera", 17.3, 2))
        curso = ficha_henry("<h1>Python</h1><p>El curso tiene una duración aproximada de 25 horas de estudio. Es gratuito.</p>",
                            "https://www.soyhenry.com/curso-python")
        self.assertEqual((curso["tipo"], curso["horas"], curso["gratuito"]), ("curso", 25, True))

    def test_educacionit(self):
        f = ficha_eit('<script type="application/ld+json">{"@type":"Product","name":"Carrera Data Analyst","description":"Datos"}</script>'
                      "<p>clases en vivo schedule Duración: 5 meses y medio De cero a experto</p>", "https://www.educacionit.com/carrera-analisis-de-datos-bi")
        self.assertEqual((f["tipo"], f["nombre"], f["duracion_semanas"], f["en_vivo"], f["nivel"]), ("carrera", "Carrera Data Analyst", 23.8, True, "Inicial"))

    def test_una_pagina_sin_datos_no_es_un_curso(self):
        self.assertIsNone(ficha_dh("<h1>Nosotros</h1>", "https://www.digitalhouse.com/productos/x/y"))
        self.assertIsNone(ficha_henry("<h1>Blog</h1>", "https://www.soyhenry.com/x"))


class Avisos(unittest.TestCase):
    def test_un_aviso_es_una_linea_con_fecha_linea_que_y_por_que(self):
        import tempfile
        from pathlib import Path

        from rumbo_scraper import avisos

        with tempfile.TemporaryDirectory() as carpeta:
            avisos.AVISOS = Path(carpeta) / "avisos.log"
            avisos.avisar("lectores", "UNR", "no terminó a tiempo")
            campos = avisos.AVISOS.read_text().strip().split("\t")
            self.assertEqual(campos[1:], ["lectores", "UNR", "no terminó a tiempo"])
