"""Tests for the degree, duration and modality read off a postgraduate's page."""

import unittest

from rumbo_scraper.spiders.generico import _enlace_al_plan
from rumbo_scraper.parsers.datos_posgrado import datos_de_posgrado, limpio, nombra_el_programa, titulo_mencionado, duracion_mencionada, plan_de_posgrado, plan_fiuba, plan_unlu, plan_untref, plan_usal, plan_fcjs, plan_unq, plan_ucasal, nombres_de_tablas, documento_del_programa

LISTA_DE_DATOS = """
<html><head><title>Universidad Nacional de X</title></head><body>
<nav><a>Título: Magíster en Otra Cosa</a></nav>
<form><ul>
<li><strong>Duración: </strong>2 años</li>
<li><strong>Modalidad: </strong>Presencial</li>
<li><strong>Título de posgrado:</strong> Magíster en Ciencia de Datos</li>
</ul></form></body></html>
"""

ENCABEZADO_Y_TABLA = """
<html><body><main>
<h1>Doctorado en Ingeniería Civil</h1>
<h5>Título de Posgrado</h5><p>Doctor/a en Ingeniería Civil</p>
<table><tr><th>Carrera</th><th>Duración</th></tr>
<tr><td>Doctorado en Ingeniería Civil</td><td>5 años</td></tr></table>
<p>Título de Posgrado: Especialista en Estructuras</p>
</main></body></html>
"""


class DatosDePosgrado(unittest.TestCase):
    def test_los_rotulos_dentro_de_un_formulario(self):
        self.assertEqual(datos_de_posgrado(LISTA_DE_DATOS, "Maestría en Ciencia de Datos"), {
            "titulo_otorgado": "Magíster en Ciencia de Datos", "duracion_meses": 24,
            "modalidad": "Presencial"})

    def test_el_titulo_bajo_su_encabezado_y_la_duracion_en_una_tabla(self):
        datos = datos_de_posgrado(ENCABEZADO_Y_TABLA, "Doctorado en Ingeniería Civil")
        self.assertEqual(datos["titulo_otorgado"], "Doctor/a en Ingeniería Civil")
        self.assertEqual(datos["duracion_meses"], 60)

    def test_el_titulo_de_otro_programa_no_es_el_suyo(self):
        self.assertIsNone(datos_de_posgrado(LISTA_DE_DATOS, "Maestría en Estudios Feministas")["titulo_otorgado"])

    def test_un_titulo_a_los_gritos_o_cortado(self):
        self.assertEqual(limpio("ESPECIALISTA EN DOCENCIA Y PRODUCCIÓN TEATRAL"),
                         "Especialista en Docencia y Producción Teatral")
        self.assertEqual(limpio("DOCTOR/A DE LA UNRN MENCIÓN ARQUITECTURA"), "Doctor/a de la UNRN Mención Arquitectura")
        self.assertIsNone(limpio("Magister en Gestión del"))
        self.assertEqual(limpio("MAGÍSTER EN DIABETES MELLITUS expedido por la Universidad Favaloro"),
                         "Magíster en Diabetes Mellitus")
        self.assertEqual(limpio("ESPECIALISTA EN ENDODONCIA.: Requisitos a cumplir para recibir el diploma"),
                         "Especialista en Endodoncia")
        self.assertEqual(limpio("Magíster en Aplicaciones de Información Espacial, se despliegan a lo largo"),
                         "Magíster en Aplicaciones de Información Espacial")
        self.assertEqual(limpio("MAGISTER EN NEUROCIENCIAS: Requisitos a cumplir para recibir el diploma"),
                         "Magister en Neurociencias")
        for nombre in ("Especialista en Divulgación de la Ciencia, la Tecnología y la Innovación",
                       "Magíster en Lenguas Extranjeras: Problemáticas Sociodidácticas",
                       "Especialista en Derecho Notarial, Registral e Inmobiliario"):
            self.assertEqual(limpio(nombre), nombre)
        self.assertEqual(limpio("Magíster en Ciencias Sociales, mención Historia"),
                         "Magíster en Ciencias Sociales, mención Historia")

    def test_otras_formas_de_decir_el_titulo(self):
        for html in ("<main><p>Título con reconocimiento oficial y validez nacional que otorga:</p>"
                     "<p>Magíster en Derecho Empresario</p></main>",
                     "<main><p>GRADO OTORGADO:</p><p>Magíster en Derecho Empresario</p></main>",
                     "<main><p>La Dirección General otorga validez al título de Magíster en Derecho "
                     "Empresario.</p></main>"):
            self.assertEqual(datos_de_posgrado(html, "Maestría en Derecho Empresario")["titulo_otorgado"],
                             "Magíster en Derecho Empresario")

    def test_el_titulo_que_encabeza_un_documento(self):
        self.assertEqual(titulo_mencionado(["Plan de estudios", "MAGÍSTER EN DERECHO DEL TRABAJO", "Asignatura 1"],
                                           "Maestría en Derecho del Trabajo"), "Magíster en Derecho del Trabajo")
        self.assertEqual(titulo_mencionado(["otorga el título de Doctor/a en Ingeniería."], "Doctorado en Ingeniería"),
                         "Doctor/a en Ingeniería")

    def test_un_titulo_de_otro_tipo_u_otro_tema_no_es_el_suyo(self):
        self.assertIsNone(titulo_mencionado(["Especialista en Estudios Latinoamericanos"],
                                            "Maestría en Estudios Latinoamericanos"))
        self.assertIsNone(titulo_mencionado(["Magíster en Ingeniería Química"], "Maestría en Ingeniería"))

    def test_la_duracion_dicha_en_una_frase(self):
        for linea, meses in (("La carrera tiene una duración de dos años.", 24),
                             ("Cuatro cuatrimestres de duración, con cursado virtual.", 24),
                             ("Se cursa en 18 meses.", 18),
                             ("Duración total: 3 (tres) años", 36)):
            self.assertEqual(duracion_mencionada([linea], "Maestría en Algo"), meses, linea)

    def test_la_duracion_del_titulo_de_grado_no_es_la_suya(self):
        self.assertIsNone(duracion_mencionada(
            ["Requisito: título de grado universitario de 4 años de duración"], "Maestría en Algo"))
        self.assertIsNone(duracion_mencionada(
            ["La carrera dura dos años de duración.", "Duración: 3 años"], "Maestría en Algo"))
        self.assertIsNone(duracion_mencionada(
            ["Podrán inscribirse graduados con título de grado de",
             "cuatro (4) años de duración como mínimo"], "Maestría en Algo"))
        self.assertIsNone(duracion_mencionada(
            ["título de grado universitario de al", "menos cuatro (4) años de duración."],
            "Especialización en Algo"))

    def test_el_plan_bajo_su_encabezado(self):
        html = ("<main><h3>PLAN DE ESTUDIOS</h3><p>FUNDAMENTOS</p><p>Inteligencia de Negocio</p>"
                "<p>Aspectos Legales de Proyectos Digitales</p><p>Horas: 30</p><p>Comercio Electrónico</p>"
                "<p>Seminario de Trabajo Final</p><p>Dictamen Favorable Sesión N°568 (22 de junio de 2022)</p></main>")
        self.assertEqual(plan_de_posgrado(html), ["Inteligencia de Negocio", "Aspectos Legales de Proyectos Digitales",
                                                  "Comercio Electrónico", "Seminario de Trabajo Final"])

    def test_los_botones_bajo_el_encabezado_no_son_un_plan(self):
        html = ("<main><h3>Plan de estudios</h3><p>¿Cuáles son las materias que deberé cursar?</p>"
                "<p>Más info</p><p>Admisión</p><p>Eventos</p></main>")
        self.assertEqual(plan_de_posgrado(html), [])

    def test_un_formulario_bajo_el_encabezado_no_es_un_plan(self):
        html = ("<main><h3>Plan de estudios</h3><p>Diagnóstico Clínico</p><p>Nombre</p><p>Apellido</p>"
                "<p>Teléfono</p><p>Solicitá más información</p></main>")
        self.assertEqual(plan_de_posgrado(html), [])

    def test_la_pagina_que_nombra_el_programa(self):
        self.assertTrue(nombra_el_programa(ENCABEZADO_Y_TABLA, "Doctorado en Ingeniería Civil"))
        self.assertFalse(nombra_el_programa(LISTA_DE_DATOS, "Maestría en Finanzas"))

    def test_la_duracion_de_las_carreras_que_se_piden_no_es_la_suya(self):
        lineas = ["Profesores de nivel secundario o superior de carreras de 4 años de duración."]
        self.assertIsNone(duracion_mencionada(lineas, "Especialización en Enseñanza en Ciencias Exactas"))
        self.assertEqual(duracion_mencionada(["El cursado se realiza en 18 (dieciocho) meses."],
                                             "Especialización en Enseñanza en Ciencias Exactas"), 18)




class DuracionSinLaPalabra(unittest.TestCase):
    def test_entre_parentesis_junto_a_las_horas(self):
        from rumbo_scraper.parsers.datos_posgrado import duracion_mencionada

        self.assertEqual(duracion_mencionada(["Maestría en Prevención", "(2 AÑOS 900 hs)"], "Maestría en Prevención"), 24)
        self.assertEqual(duracion_mencionada(["(1 AÑO – 400 horas)"], "Especialización en Gestión"), 12)

    def test_en_cuatrimestres_o_semestres_de_la_organizacion(self):
        from rumbo_scraper.parsers.datos_posgrado import duracion_mencionada

        self.assertEqual(duracion_mencionada(["La carrera está organizada en tres cuatrimestres"], "Especialización en Salud"), 18)
        self.assertEqual(duracion_mencionada(["4 Cuatrimestres"], "Especialización en Políticas Públicas"), 24)
        self.assertEqual(duracion_mencionada(["consta de 8 asignaturas distribuidas en 3 cuatrimestres y un trabajo"],
                                             "Diplomatura en Ajedrez"), 18)

    def test_lo_que_pide_o_cuenta_de_otro_titulo_no_es_la_duracion(self):
        from rumbo_scraper.parsers.datos_posgrado import duracion_mencionada

        for linea in ("Mayores de 25 años", "Título de grado universitario de un cursado de 4 años o más",
                      "La UP es #1 en América Latina entre las universidades menores a 50 años",
                      "Plazo de presentación del Trabajo Final: un año"):
            self.assertIsNone(duracion_mencionada([linea], "Maestría en Algo"), linea)

    def test_la_etiqueta_con_el_numero_en_palabras(self):
        from rumbo_scraper.parsers.datos_posgrado import datos_de_posgrado

        html = "<html><body><h1>Maestría en Crítica y Difusión de las Artes</h1><p>Duración de cursada: cuatro cuatrimestres</p></body></html>"
        self.assertEqual(datos_de_posgrado(html, "Maestría en Crítica y Difusión de las Artes")["duracion_meses"], 24)


class PlanConHorasEntreParentesis(unittest.TestCase):
    def test_nombres_con_sus_horas_y_nombre_partido_en_dos_lineas(self):
        from rumbo_scraper.parsers.datos_posgrado import plan_con_horas_entre_parentesis

        html = ("<html><body><h2>Plan de estudios</h2><p>Carga horaria total: 704 horas, 44 créditos</p>"
                "<p>PRIMER CICLO (192 hs)</p><p>2 seminarios obligatorios</p>"
                "<p>Mito y religión en el mundo antiguo (64 hs.)</p>"
                "<p>Economía y sociedad en la Antigüedad</p><p>(64 hs.)</p>"
                "<p>Artes griegas y romanas (64 hs.)</p>"
                "<p>Orientaciones de la filosofía antigua (64 hs.)</p></body></html>")
        self.assertEqual(plan_con_horas_entre_parentesis(html), [
            "Mito y religión en el mundo antiguo", "Economía y sociedad en la Antigüedad", "Artes griegas y romanas",
            "Orientaciones de la filosofía antigua"])

    def test_menos_de_cuatro_no_es_un_plan(self):
        from rumbo_scraper.parsers.datos_posgrado import plan_con_horas_entre_parentesis

        self.assertEqual(plan_con_horas_entre_parentesis("<p>Seminario de método (32 hs.)</p><p>Taller de tesis (64 hs.)</p>"), [])


class PlanConMateriasRotuladas(unittest.TestCase):
    def test_bloques_materia_regimen_horas(self):
        from rumbo_scraper.parsers.datos_posgrado import plan_con_materias_rotuladas

        bloque = "<p>Materia: {}</p><p>Régimen: cuatrimestre</p><p>Horas totales: 32</p><p>Programa: PDF Ver programa</p>"
        html = "<h2>Plan de estudios</h2>" + bloque.format("Actividades complementarias") + "".join(
            bloque.format(n) for n in ("Aprendizaje en Política Pública", "Competitividad y cadena de valor",
                                       "Estado y territorio", "Metodología de la investigación"))
        self.assertEqual(plan_con_materias_rotuladas(html), [
            "Aprendizaje en Política Pública", "Competitividad y cadena de valor", "Estado y territorio",
            "Metodología de la investigación"])
        self.assertEqual(plan_con_materias_rotuladas(bloque.format("Una sola")), [])


class PlanFiuba(unittest.TestCase):
    def test_un_nombre_por_linea_hasta_las_opcionales(self):
        html = ("<h1 class='x'>Maestría en X - Plan de estudios</h1><div><p>Microbiología Sanitaria<br/>Modelos Matemáticos<br/>"
                "Sedimentación y Filtración<br/>Estadística Aplicada<br/>Asignaturas de cursado opcional<br/>Química Sanitaria</p></div>")
        self.assertEqual(plan_fiuba(html), ["Microbiología Sanitaria", "Modelos Matemáticos",
                                            "Sedimentación y Filtración", "Estadística Aplicada"])

    def test_el_nombre_sobre_su_temario(self):
        html = "<h1>X - Asignaturas</h1>" + "".join(
            f"<p><strong>{n}</strong><br/>Temario: cosas.</p>" for n in ("Física", "Lógica", "Redes", "Datos:"))
        self.assertEqual(plan_fiuba(html), ["Física", "Lógica", "Redes", "Datos"])

    def test_una_pagina_que_describe_cada_curso_no_se_lee(self):
        html = ("<h1>X - Plan de estudios</h1><p>Geotecnia I<br/>Docentes: A y B<br/>Geotecnia II<br/>Fundaciones<br/>Túneles</p>")
        self.assertEqual(plan_fiuba(html), [])

    def test_otra_pagina_no_se_lee(self):
        self.assertEqual(plan_fiuba("<h1>Contacto</h1><p>Aaaaa<br/>Bbbbb<br/>Ccccc<br/>Ddddd</p>"), [])


class PlanesPorSitio(unittest.TestCase):
    NOMBRES = ["Historia Social", "Antropología", "Economía Política", "Seminario de Tesis"]

    def test_unlu_el_nombre_tras_su_codigo_sin_las_optativas(self):
        filas = "".join(f"<tr><td>2510{i}</td><td>{n}</td><td>60</td></tr>" for i, n in enumerate(self.NOMBRES))
        html = ("<table><tr><th>Código</th><th>Denominación</th></tr>" + filas
                + "<tr><th colspan=3>Área: Seminarios optativos</th></tr><tr><td>25200</td><td>Cine</td><td>20</td></tr></table>")
        self.assertEqual(plan_unlu(html), self.NOMBRES)

    def test_usal_las_vinetas_de_su_bloque(self):
        html = ("<div class='x propuesta-plan'><p><strong>Área</strong><br />" + "<br />".join(f"• {n}" for n in self.NOMBRES)
                + "</p><p><strong>Contenidos optativos</strong><br />• Cine</p></div><p>• Fuera</p>")
        self.assertEqual(plan_usal(html), self.NOMBRES)

    def test_usal_la_primera_columna_de_la_tabla_de_materias(self):
        filas = "".join(f"<tr><td>{n}</td><td>70 Hs.</td></tr>" for n in self.NOMBRES)
        html = f"<div class='propuesta-plan'><table><tr><td><b>Materias</b></td><td>Carga</td></tr>{filas}</table></div>"
        self.assertEqual(plan_usal(html), self.NOMBRES)

    def test_untref_la_tabla_de_nombre_y_horas_sin_subtotales(self):
        filas = "".join(f"<tr><td>{n}</td><td><b>48</b></td></tr>" for n in self.NOMBRES)
        html = f"<h3>Plan de estudios</h3><table>{filas}<tr><td>Subtotal</td><td>192</td></tr></table><h3>Equipo</h3>"
        self.assertEqual(plan_untref(html), self.NOMBRES)

    def test_untref_las_lineas_con_guion_hasta_las_optativas(self):
        html = ("<h3>Plan de estudios</h3><p>" + "<br/>".join(f"- {n}" for n in self.NOMBRES)
                + "</p><p>MATERIAS OPTATIVAS</p><p>- Cine</p>")
        self.assertEqual(plan_untref(html), self.NOMBRES)

    def test_derecho_unl_modulos_numerados_y_nombres_con_creditos(self):
        numerados = "<p>Inicio » Plan de Estudios</p>" + "".join(
            f"<p>Módulo {i}:</p><p>{n} (2UCAs)</p>" for i, n in enumerate(self.NOMBRES, 1)) + "<p>descarga de archivos</p>"
        self.assertEqual(plan_fcjs(numerados), self.NOMBRES)
        con_creditos = "<p>» Plan</p>" + "".join(f"<p>{n} (5 UCAs)</p>" for n in self.NOMBRES)
        self.assertEqual(plan_fcjs(con_creditos), self.NOMBRES)

    def test_unq_la_columna_de_asignaturas_aunque_una_celda_abarque_filas(self):
        filas = (f"<tr><td rowspan='4'>Módulo</td><td>1</td><td>{self.NOMBRES[0]}</td><td>20</td></tr>"
                 + "".join(f"<tr><td>{i}</td><td>{n}</td><td>20</td></tr>" for i, n in enumerate(self.NOMBRES[1:], 2))
                 + "<tr><td colspan='4'>Cursos electivos</td></tr><tr><td>Total</td><td></td><td>Total de horas</td><td>80</td></tr>")
        html = f"<h3>Plan de estudios</h3><table><tr><td>Módulos</td><td>Nº</td><td>Asignatura</td><td>Horas</td></tr>{filas}</table>"
        self.assertEqual(plan_unq(html), self.NOMBRES)

    def test_ucasal_el_nombre_de_cada_bloque_desplegable(self):
        html = "<p>PLAN DE ESTUDIO</p>" + "".join(f"<h4>{n}</h4><span>+</span><p>Tema de la unidad.</p>" for n in self.NOMBRES)
        self.assertEqual(plan_ucasal(html + "<h3>CUERPO DOCENTE</h3><p>Otra cosa</p><p>+</p>"), self.NOMBRES)

    def test_tablas_de_pdf_por_la_columna_de_asignatura_y_la_que_sigue_sin_encabezado(self):
        primera = [["Código", "Asignatura", "Horas"], ["1", self.NOMBRES[0], "40"], ["2", self.NOMBRES[1], "40"]]
        sigue = [["3", "Economía\nPolítica", "40"], ["4", self.NOMBRES[3], "40"], ["", "Total de horas", "160"]]
        self.assertEqual(nombres_de_tablas([primera, sigue, [["Docente", "Cargo"], ["Ana", "Titular"]]]), self.NOMBRES)

    def test_un_pdf_que_pierde_los_espacios_no_se_lee(self):
        tabla = [["Asignatura", "h"]] + [[n, "4"] for n in ("TallerDeLenguajesI", "TallerDeLenguajesII", "PolíticasDeComunicación", "Gestión")]
        self.assertEqual(nombres_de_tablas([tabla]), [])

    def test_el_documento_tiene_que_nombrar_al_programa(self):
        self.assertTrue(documento_del_programa("PLAN DE ESTUDIOS Maestría en Manejo Forestal y Desarrollo Local",
                                               "Maestría en Manejo Forestal y Desarrollo Local"))
        self.assertFalse(documento_del_programa("Cursos de posgrado: Anatomía, Bacteriología", "Doctorado en Energías Renovables"))

    def test_una_celda_de_encabezado_o_cortada_no_es_materia(self):
        tabla = [["Asignatura", "h"]] + [[n, "4"] for n in self.NOMBRES + ["Objetivos", "Contenidos Mínimos s", "Análisis y"]]
        self.assertEqual(nombres_de_tablas([tabla]), self.NOMBRES)

    def test_el_menu_de_electivas_no_es_el_plan(self):
        html = ('<a href="/academica/asignaturas-electivas/">Asignaturas electivas</a>'
                '<a href="https://www.fcjs.unl.edu.ar/x/plan-de-estudios/">Consultar</a>')
        self.assertEqual(_enlace_al_plan(html, "https://www.unl.edu.ar/carreras/x/", ("unl.edu.ar",)),
                         "https://www.fcjs.unl.edu.ar/x/plan-de-estudios/")


if __name__ == "__main__":
    unittest.main()
