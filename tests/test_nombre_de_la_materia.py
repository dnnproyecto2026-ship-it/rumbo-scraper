"""Tests for what a plan line exports as a subject."""

import unittest

from rumbo_scraper.database.exportar_catalogo import nombre_de_la_materia


class LoQueNoEsUnaMateria(unittest.TestCase):
    def test_no_sale(self):
        for linea in (
            "¿Cuánto dura la carrera?",
            "Inscribite a tus materias. ¡Listo! Ya empezaste tu camino en la Kennedy.",
            "TÉCNICO/A UNIVERSITARIO/A EN ADMINISTRACIÓN DE EMPRESAS",
            "Licenciado/a en Ciencias del Comportamiento",
            "Licenciatura en Turismo",
            "Tecnicatura Universitaria en Enfermería en Siglo 21",
            "INGENIERO EN INFORMÁTICA",
            "ABOGADO",
            "CONTADOR PÚBLICO",
            "Quiero inscribirme",
            "Consultas",
            "Consultas e inscripción enviar un correo a",
            "Programas relacionados",
            "Universidad Kennedy",
            "Carrera de Grado",
            "Primer semestre Segundo semestre",
            "Segundo Cuatrimestre Finanzas Empresariales Management del Capital Humano",
            "TITULO LICENCIADO A EN GESTIÓN DE EMPRESAS TURÍSTICAS CARGA HORARIA TOTAL",
        ):
            with self.subTest(linea=linea):
                self.assertIsNone(nombre_de_la_materia(linea))


class UnaMateria(unittest.TestCase):
    def test_sale_tal_cual(self):
        for linea in (
            "Materiales Metálicos",
            "Ingeniería de Software I",
            "Economía del Comportamiento",
            "Universidad y Sociedad",
            "Derecho Constitucional",
            "Consultoría Organizacional",
            "Derechos Humanos ¿paradigma vigente en el mundo globalizado?",
        ):
            with self.subTest(linea=linea):
                self.assertEqual(nombre_de_la_materia(linea), linea)

    def test_la_que_viene_en_mayusculas_sale_en_minusculas(self):
        for linea, materia in (
            ("TÍTULOS VALORES Y CONCURSOS", "Títulos valores y concursos"),
            ("PSICOLOGÍA EN LAS EMPRESAS", "Psicología en las empresas"),
            ("MATEMÁTICA II", "Matemática II"),
            ("ANÁLISIS MATEMÁTICO IV", "Análisis matemático IV"),
            ("ARTE", "ARTE"),
        ):
            with self.subTest(linea=linea):
                self.assertEqual(nombre_de_la_materia(linea), materia)

    def test_palermo_sin_los_codigos_ni_el_modulo(self):
        for linea, materia in (
            ("Diseño Industrial I 022096 | 026490 ESTILO Personalizar para diferenciar (Autor.)",
             "Diseño Industrial I"),
            ("Producción Gráfica 020494 | 026643 | 26183 GESTIÓN Concretar mis proyectos",
             "Producción Gráfica"),
            ("Comercialización II 021203 - 025962 EMPRENDER Plan de Negocios",
             "Comercialización II"),
        ):
            with self.subTest(linea=linea):
                self.assertEqual(nombre_de_la_materia(linea), materia)

    def test_lo_que_rodea_al_plan_en_el_documento_no_sale(self):
        for linea in (
            "clorenzano@untref.edu.ar",
            "de Carga",
            "sector",
            "Rios Cañavate JL. Fitoterapia Reproexpres ediciones",
            "norma.htm Ley",
            "Manual de Medicina Legal. Buenos Aires Ed Akadia Ed. Trillas",
            "https reis.cis.es REIS PDF",
            "UNAJ c c c c c c c c c c",
            "* a partir del plan de estudios 2017, todos los alumnos ingresantes",
            "(***) La carga horaria total mínima que el alumno deberá acreditar",
            "Electiva VI LIBERTAD DE ELEGIR Opciones de orientación profesional y creativa "
            "Electiva VI LIBERTAD DE ELEGIR Opciones de orientación profesional y creativa extra",
        ):
            self.assertIsNone(nombre_de_la_materia(linea), linea)

    def test_un_nombre_con_numeros_sueltos_es_materia(self):
        # ("2 y 3 Año" is three one-character words, not a column of letters.)
        self.assertEqual(
            nombre_de_la_materia("Práctica III: Práctica de la Enseñanza en el Jardín Maternal, 2 y 3 Año"),
            "Práctica III: Práctica de la Enseñanza en el Jardín Maternal, 2 y 3 Año")

    def test_la_vineta_y_el_punto_final_no_son_del_nombre(self):
        self.assertEqual(nombre_de_la_materia("-Cambio climático."), "Cambio climático")
        self.assertEqual(nombre_de_la_materia("• Derecho Ambiental"), "Derecho Ambiental")
        self.assertEqual(nombre_de_la_materia("Seminario I: Temas de Actualidad"),
                         "Seminario I: Temas de Actualidad")
        self.assertEqual(nombre_de_la_materia("(**) Análisis Político"), "Análisis Político")
        self.assertEqual(nombre_de_la_materia("Desarrollo de proyectos culturales, audiovisuales y "
                                              "editoriales"),
                         "Desarrollo de proyectos culturales, audiovisuales y editoriales")

    def test_editorial_es_de_la_materia_salvo_que_siga_la_editorial(self):
        for nombre in ("Introducción al Diseño y Arte Editorial", "Diseño Editorial", "Taller Editorial I",
                       "Industrias Culturales I Editorial"):
            self.assertEqual(nombre_de_la_materia(nombre), nombre)
        self.assertIsNone(nombre_de_la_materia("Historia argentina. Buenos Aires: Editorial Paidós"))


class PlanesAmontonados(unittest.TestCase):
    def test_el_plan_con_un_anio_de_mas_de_veinte_materias_no_sale(self):
        from rumbo_scraper.database.exportar_catalogo import sin_planes_amontonados

        amontonado = [{"carrera_o_programa": "Enfermería", "anio_cursada": 5} for _ in range(21)]
        normal = [{"carrera_o_programa": "Abogacía", "anio_cursada": a % 5 + 1} for a in range(50)]
        sin_anio = [{"carrera_o_programa": "Medicina", "anio_cursada": None} for _ in range(60)]
        quedan = sin_planes_amontonados(amontonado + normal + sin_anio)
        self.assertEqual({m["carrera_o_programa"] for m in quedan}, {"Abogacía", "Medicina"})


class SinPlanesSalteados(unittest.TestCase):
    def test_un_plan_sin_primer_anio_no_se_exporta(self):
        from rumbo_scraper.database.exportar_catalogo import sin_planes_salteados

        materias = [{"carrera_o_programa": "A", "anio_cursada": 2, "nombre_materia": "x"},
                    {"carrera_o_programa": "B", "anio_cursada": 1, "nombre_materia": "y"},
                    {"carrera_o_programa": "B", "anio_cursada": 2, "nombre_materia": "z"}]
        self.assertEqual([m["carrera_o_programa"] for m in sin_planes_salteados(materias)], ["B", "B"])


class SinPlanesRepartidos(unittest.TestCase):
    def test_una_lista_de_facultad_no_es_el_plan_de_cada_carrera(self):
        from rumbo_scraper.database.exportar_catalogo import sin_planes_repartidos

        materias = [{"carrera_o_programa": c, "nombre_materia": f"M{i}", "anio_cursada": 1}
                    for c in ("Psicología", "Bioquímica", "Maestría en X Bs As", "Maestría en X Rosario")
                    for i in range(12)]
        materias = [m if m["carrera_o_programa"].startswith(("Psic", "Bioq")) else {**m, "nombre_materia": "Z" + m["nombre_materia"]}
                    for m in materias]
        quedan = {m["carrera_o_programa"] for m in sin_planes_repartidos(materias)}
        self.assertEqual(quedan, {"Maestría en X Bs As", "Maestría en X Rosario"})

    def test_profesorado_y_licenciatura_de_una_disciplina_comparten_la_lista(self):
        from rumbo_scraper.database.exportar_catalogo import sin_planes_repartidos

        materias = [{"carrera_o_programa": c, "nombre_materia": f"M{i}", "anio_cursada": 1}
                    for c in ("Licenciatura en Filosofía", "Profesorado de Filosofía", "Profesorado de Historia")
                    for i in range(12)]
        quedan = {m["carrera_o_programa"] for m in sin_planes_repartidos(materias)}
        # (Filosofía's two degrees keep it; Historia's Profesorado with Filosofía's list is another career's plan.)
        self.assertEqual(quedan, set())
        materias = [m for m in materias if m["carrera_o_programa"] != "Profesorado de Historia"]
        quedan = {m["carrera_o_programa"] for m in sin_planes_repartidos(materias)}
        self.assertEqual(quedan, {"Licenciatura en Filosofía", "Profesorado de Filosofía"})


if __name__ == "__main__":
    unittest.main()


class EditorialNoEsUnaCita(unittest.TestCase):
    def test_diseno_editorial_es_una_materia_y_una_editorial_es_una_cita(self):
        from rumbo_scraper.database.exportar_catalogo import _NO_ES_UN_NOMBRE
        for materia in ("Diseño Editorial", "Gestión editorial", "Proyecto editorial II", "Editorial"):
            self.assertIsNone(_NO_ES_UN_NOMBRE.search(materia), materia)
        for cita in ("Editorial Paidós", "Buenos Aires, Editorial Kapelusz", "Ediciones Siglo XXI", "ISBN 978"):
            self.assertTrue(_NO_ES_UN_NOMBRE.search(cita), cita)
