import unittest

from rumbo_scraper.parsers import planes_sitios as p


class PlanPlanificacionPorAnio(unittest.TestCase):
    def test_una_tabla_con_fila_por_anio_y_cuatrimestre(self):
        html = """<table><tr><th>Asignatura</th><th>Planificación</th></tr>
        <tr><td>Primer año</td></tr><tr><td>1° cuatrimestre</td></tr>
        <tr><td>Programación I</td><td>Descargar</td></tr>
        <tr><td>2° cuatrimestre</td></tr>
        <tr><td>Lógica</td><td>Descargar</td></tr>
        <tr><td>Segundo año</td></tr><tr><td>1° cuatrimestre</td></tr>
        <tr><td>Arquitectura del Computador</td><td>Descargar</td></tr>
        <tr><td>Electivas</td></tr>
        <tr><td>Robótica Móvil</td><td>Descargar</td></tr></table>"""
        self.assertEqual(p.plan_planificacion_por_anio(html), [
            ("Programación I", 1), ("Lógica", 1), ("Arquitectura del Computador", 2)])

    def test_una_fila_de_otra_forma_deja_el_plan_sin_leer(self):
        html = """<table><tr><td>Primer año</td></tr>
        <tr><td>Programación I</td><td>Descargar</td></tr>
        <tr><td>Materia suelta sin enlace</td><td>Programa</td></tr>
        <tr><td>Segundo año</td></tr><tr><td>Lógica</td><td>Descargar</td></tr></table>"""
        self.assertEqual(p.plan_planificacion_por_anio(html), [])


class PlanesSitios(unittest.TestCase):
    def test_una_sigla_con_puntos_conserva_sus_mayusculas(self):
        materias = []
        p._agregar(materias, "A.L.G.A.", 1)
        p._agregar(materias, "ALGEBRA Y GEOMETRIA ANALITICA", 1)
        self.assertEqual(materias, [("A.L.G.A", 1), ("Álgebra y Geometría Analítica", 1)])

    def test_upc_un_acordeon_por_anio(self):
        html = """<div class="jet-accordion__item"><span class="jet-toggle__label-text">Primer Año</span>
        <div class="jet-toggle__content"><ul><li>Pedagogía</li><li>Optativa 1</li></ul></div></div>
        <div class="jet-accordion__item"><span class="jet-toggle__label-text">Segundo año</span>
        <div class="jet-toggle__content"><ul><li>Danza clásica\xa02</li></ul></div></div>"""
        self.assertEqual(p.plan_upc(html), [("Pedagogía", 1), ("Danza clásica 2", 2)])

    def test_palermo_un_bloque_por_anio(self):
        html = """<div class="curso "><div class="cuadro-rojo year">1<span>er año</span></div>
        <ul class="bloque"><li><ul><li><a href="x"><strong class="nombremateria">Diseño <br>de Indumentaria I
        <em>026149 - 020429</em></strong><strong>INSPIRAR</strong><br>Composición textil</a></li>
        <li><a><strong class="nombremateria">Dibujo<em>1 - 2</em></strong></a></li></ul></li></ul></div>
        <div class="curso "><div class="year">2<span>do año</span></div>
        <ul class="bloque"><li><a><strong class="nombremateria">Taller de Moda IV<em>3</em></strong></a></li></ul></div>"""
        self.assertEqual(p.plan_palermo(html), [("Diseño de Indumentaria I", 1), ("Dibujo", 1), ("Taller de Moda IV", 2)])

    def test_uns_corta_en_las_optativas(self):
        html = """<table><tr><td>PRIMER AÑO</td></tr></table>
        <table><tr><td>9001 INTRODUCCION AL DERECHO</td><td>64hs.</td><td></td></tr></table>
        <table><tr><td>MATERIAS OPTATIVAS</td></tr></table>
        <table><tr><td>9500 DERECHO ROMANO</td><td>64hs.</td></tr></table>"""
        self.assertEqual([a for _, a in p.plan_uns(html)], [1])

    def test_un_plan_sin_primer_anio_no_es_el_plan(self):
        html = """<div class="jet-accordion__item"><span class="jet-toggle__label-text">Segundo año</span>
        <div class="jet-toggle__content"><ul><li>Historia</li></ul></div></div>"""
        self.assertEqual(p.plan_upc(html), [])

    def test_una_regla_no_es_una_materia(self):
        materias = []
        p._agregar(materias, "El alumno debe aprobar 2 (dos) asignaturas electivas", 5)
        p._agregar(materias, "Optativa II", 5)
        self.assertEqual(materias, [])

    def test_unsa_exactas_lee_la_tabla_por_anio(self):
        html = """<table class="exa-plan-table"><tr class="exa-plan-yrow"><td colspan="6">Primer año</td></tr>
        <tr><td class="exa-plan-tcod">1</td><td class="exa-plan-tname">Taller Informático</td><td>I</td></tr>
        <tr class="exa-plan-yrow"><td colspan="6">Segundo año</td></tr>
        <tr><td class="exa-plan-tcod">6</td><td class="exa-plan-tname">Programación</td><td>I</td></tr></table>"""
        self.assertEqual(p.plan_exa_unsa(html), [("Taller Informático", 1), ("Programación", 2)])

    def test_unsa_naturales_deja_el_contacto_y_las_optativas(self):
        html = """<table><tr><td>N°</td><td>Asignatura</td><td>Contacto</td><td>Régimen</td></tr>
        <tr><td>Primer Año</td></tr>
        <tr><td>1</td><td>Botánica</td><td>✉ Dra. Carla Gómez</td><td>II</td></tr>
        <tr><td>PRIMER AÑO</td><td>Matemáticas</td><td>I</td></tr>
        <tr><td>OPTATIVAS</td></tr>
        <tr><td>32</td><td>Anatomía Comparada</td><td>✉ Dr. Fernando Lobo</td><td>II</td></tr></table>"""
        self.assertEqual(p.plan_natura_unsa(html), [("Botánica", 1), ("Matemáticas", 1)])

    def test_unsa_economicas_quita_las_sedes(self):
        html = """<table><tr><td></td><td></td><td>Primer Año</td><td>588</td></tr>
        <tr><td>101</td><td>TP</td><td>Introducción a la Contabilidad - Sede Central - Sede Norte</td><td>56</td></tr>
        <tr><td></td><td></td><td>Economia II - Catedra paralela - Sede Central</td><td></td></tr>
        <tr><td>132</td><td>TP</td><td>Optativa</td><td>56</td></tr></table>"""
        self.assertEqual(p.plan_eco_unsa(html), [("Introducción a la Contabilidad", 1)])

    def test_unsa_ingenieria_termina_en_los_requisitos(self):
        html = """<table><tr><td>PRIMER AÑO</td></tr>
        <tr><td>1</td><td>I</td><td>Análisis Matemático I</td><td>Ciencias Básicas</td></tr>
        <tr><td>2</td><td>I</td><td>Electiva</td><td>Tecnologías Aplicadas</td></tr>
        <tr><td>REQUISITOS CURRICULARES</td></tr>
        <tr><td>39</td><td></td><td>Inglés I</td><td>Complementarias</td></tr></table>"""
        self.assertEqual(p.plan_ing_unsa(html), [("Análisis Matemático I", 1)])

    def test_filas_numeradas_por_anio(self):
        html = """<table><tr><td>Espacio curricular</td><td>Programa</td></tr>
        <tr><td>Primer año</td></tr>
        <tr><td>1. Introducción a la Filosofía</td><td>Descargar</td></tr>
        <tr><td>Segundo año</td></tr>
        <tr><td>9. Didáctica General</td><td>Descargar</td></tr>
        <tr><td>Optativas</td></tr>
        <tr><td>40. Latín</td><td>Descargar</td></tr></table>"""
        self.assertEqual(p.plan_filas_numeradas(html), [("Introducción a la Filosofía", 1), ("Didáctica General", 2)])

    def test_unlz_derecho_un_pliegue_por_anio(self):
        html = """<details class="cr-year"><summary>Primer año</summary><div>
        <p class="cr-materia"><b>1.</b> Introducción al Derecho <span>· 48 hs</span></p></div></details>
        <details class="cr-year"><summary>Segundo año</summary><div>
        <p class="cr-materia"><b>7.</b> Derecho Civil I <span>· 64 hs</span></p></div></details>"""
        self.assertEqual(p.plan_cr_year(html), [("Introducción al Derecho", 1), ("Derecho Civil I", 2)])

    def test_unam_humanidades_anio_y_su_lista(self):
        html = """<table><tr><td>PRIMER AÑO</td></tr><tr><td><ul><li>Introducción a la Historia.</li></ul></td></tr>
        <tr><td>SEGUNDO AÑO</td></tr><tr><td><ul><li>Economía.</li><li>Asignatura Optativa.</li></ul></td></tr></table>"""
        self.assertEqual(p.plan_anio_y_lista(html), [("Introducción a la Historia", 1), ("Economía", 2)])

    def test_unam_economicas_el_plan_mas_nuevo(self):
        html = """<div class="elementor-tab-title">Plan de estudios 2008</div>
        <div><p>Primer Año</p><p>Contabilidad I</p><p>CP101</p></div>
        <div class="elementor-tab-title">Plan de estudios 2020</div>
        <div><p>Primer Año</p><p>Álgebra</p><p>CR103</p><p>Crédito para Optativas</p><p>CR509</p>
        <p>Requisitos extracurriculares</p><p>Idioma Inglés</p><p>CR810</p></div>"""
        self.assertEqual(p.plan_fce_unam(html), [("Álgebra", 1)])

    def test_unam_ingenieria_lee_el_pdf_por_codigo(self):
        texto = """PRIMER AÑO
     CI111          ANUAL           ÁLGEBRA Y GEOMETRÍA ANALÍTICA          -
                     1ºC
     IC411                        SISTEMAS DIGITALES
TERCER AÑO
     CI213           1º C.       PROBABILIDAD Y ESTADÍSTICA 1           CI211
                                                          IC412      IC422"""
        self.assertEqual(p._plan_fio_unam(texto), [("Álgebra y Geometría Analítica", 1),
                                                   ("Sistemas Digitales", 1), ("Probabilidad y Estadística 1", 3)])

    def test_unam_ingenieria_el_nombre_en_la_linea_siguiente_al_codigo(self):
        texto = """SEGUNDO AÑO
    CI212
                    2º C.          MATEMÁTICA APLICADA                      CI211-CI221
    EM-261           2º C.          INGENIERÍA E INDUSTRIAS                  EM131-EM161
    EM466           2º C,          HIGIENE, SEGURIDAD Y MEDIO AMBIENTE      EM231-EM331"""
        self.assertEqual(p._plan_fio_unam(texto), [("Matemática Aplicada", 2), ("Ingeniería e Industrias", 2),
                                                   ("Higiene, Seguridad y Medio Ambiente", 2)])

    def test_unam_ingenieria_codigo_solo_sin_nombre_debajo_no_se_lee(self):
        texto = """SEGUNDO AÑO
    CI212
    CI222           2º C.          MECÁNICA RACIONAL                        CI211"""
        self.assertEqual(p._plan_fio_unam(texto), [])

    def test_unam_ingenieria_sin_el_nombre_en_su_fila_no_se_lee(self):
        texto = """PRIMER AÑO
     EM211           1º C.       EM111-EM112          -"""
        self.assertEqual(p._plan_fio_unam(texto), [])

    def test_unq_los_nucleos_obligatorios_con_su_cuenta(self):
        html = """<table><tr><td>Núcleo Básico Obligatorio: 2 asignaturas</td><td></td></tr>
        <tr><td>Contabilidad I Básica</td><td>A distancia</td></tr><tr><td>Matemáticas</td><td>A distancia</td></tr>
        <tr><td>Núcleo Profesional Electivo: 1 Asignaturas</td><td></td></tr>
        <tr><td>Impuestos I</td><td>A distancia</td></tr></table>"""
        self.assertEqual(p.plan_unq(html), [("Contabilidad I Básica", None), ("Matemáticas", None)])
        # A núcleo whose rows are not the number it says is not read.
        self.assertEqual(p.plan_unq(html.replace("2 asignaturas", "3 asignaturas")), [])

    def test_unc_lenguas_titulo_y_lista(self):
        html = """<p><b>Ciclo de nivelación</b></p><ul><li>Lengua Castellana</li></ul>
        <p><b>Primer año</b></p><ul><li>Lengua Inglesa I: <a>Cátedra A</a> - <a>Cátedra B</a></li>
        <li><a>Lengua y Cultura Latina I</a> (Optativa)</li><li>Práctica Gramatical</li></ul>"""
        self.assertEqual(p.plan_titulo_y_lista(html), [("Lengua Inglesa I", 1), ("Práctica Gramatical", 1)])

    def test_titulo_y_lista_con_cuatrimestres_dentro_del_anio(self):
        html = """<p><strong>PRIMER AÑO</strong></p><p><em><strong>Primer Cuatrimestre</strong></em></p>
        <ul><li>Introducción al Cálculo</li></ul><p><em><strong>Segundo Cuatrimestre</strong></em></p>
        <ul><li>Álgebra Lineal</li></ul>"""
        self.assertEqual(p.plan_titulo_y_lista(html), [("Introducción al Cálculo", 1), ("Álgebra Lineal", 1)])

    def test_unrc_humanas_solo_obligatorias_del_primer_plan(self):
        html = """<table><tr><th colspan="3">Primer año</th></tr>
        <tr><td>ECONOMÍA I</td><td>Anual</td><td>OBLIGATORIA</td></tr>
        <tr><td>ALEMÁN NIVEL I</td><td>Anual</td><td>OPTATIVA</td></tr></table>
        <table><tr><th colspan="3">Primer año</th></tr><tr><td>PLAN VIEJO</td><td>Anual</td><td>OBLIGATORIA</td></tr></table>"""
        self.assertEqual(p.plan_obligatorias(html), [("Economía I", 1)])

    def test_ucasal_folleto_cuenta_los_anios_y_salta_el_encabezado(self):
        texto = """                  PLAN DE ESTUDIO
                  CARRERA (46) LICENCIATURA
                                  EN CRIMINALÍSTICA
  AÑO
ANUAL     ANÁLISIS MATEMÁTICO I
1° SEM.   FILOSOFÍA
          PRUEBA DE SUFICIENCIA DE IDIOMA INGLES
     0387 426 8800   informes@ucasal.edu.ar    ucasal.edu.ar
                  PLAN DE ESTUDIO
                                  EN CRIMINALÍSTICA
  AÑO
2° SEM.   DERECHO PROCESAL PENAL
4 AÑO
ANUAL     QUÍMICA LEGAL"""
        self.assertEqual(p.plan_ucasal(texto), [])  # the fourth year follows the second
        self.assertEqual(p.plan_ucasal(texto.replace("4 AÑO", "  AÑO")),
                         [("Análisis Matemático I", 1), ("Filosofía", 1), ("Derecho Procesal Penal", 2),
                          ("Química Legal", 3)])

    def test_ucasal_plan_detallado_con_encabezado_en_cada_hoja(self):
        # The second page repeats the heading, and its year reads "3   Año" with no degree sign.
        texto = """                                  PLAN DE ESTUDIO Y CORRELATIVIDADES DETALLADAS
            CARRERA:   31    - PROFESORADO EN EDUCACIÓN FÍSICA
 1° Año
01 0490    GIMNASIA FORMATIVA         4    0 Anual
07 0850    DESARROLLO PSICO-          3    0 Anual
           MOTRIZ
                                                                                   Página 1 de 2
\f                                  PLAN DE ESTUDIO Y CORRELATIVIDADES DETALLADAS
            CARRERA:   31    - PROFESORADO EN EDUCACIÓN FÍSICA
 2° Año
97 0130    PRÁCTICA I                 2    0 Anual
3   Año
97 0131    PRÁCTICA II                2    0 Anual    Reg.      97 0130   PRÁCTICA I
                                                                                   Página 2 de 2"""
        self.assertEqual(p.plan_ucasal(texto), [("Gimnasia Formativa", 1), ("Desarrollo Psico-motriz", 1),
                                                ("Práctica I", 2), ("Práctica II", 3)])

    def test_ucasal_nombres_abreviados_o_cortados_no_se_leen(self):
        self.assertEqual(p.plan_ucasal("  AÑO\n1° SEM.   Dº PROC CIVIL I\n          FILOSOFÍA"), [])
        # (The detailed-prerequisites sheets name each unit whole, wrapped over lines; a name cut short is dropped.)
        self.assertEqual(p.plan_ucasal("CORRELATIVIDADES DETALLADAS\n 1 ° Año\n05 0000    FILOSOFIA   3   1 Sem."), [("Filosofía", 1)])
        self.assertEqual(p.plan_ucasal("CORRELATIVIDADES DETALLADAS\n 1 ° Año\n05 0000    PSICOLOGÍA EDUC.   3   1 Sem."), [])
        # Twenty letters at most: cut; one longer name and twenty is a whole name.
        self.assertEqual(p.plan_ucasal("  AÑO\n1° SEM.   ESTADÍSTICA APLICADA\n          FILOSOFÍA"), [])
        self.assertEqual(p.plan_ucasal("  AÑO\n1° SEM.   ESTADÍSTICA APLICADA\n          PRINCIPIOS DE ECONOMÍA POLÍTICA"),
                         [("Estadística Aplicada", 1), ("Principios de Economía Política", 1)])
        self.assertEqual(p.plan_ucasal("  AÑO\n1° SEM.   PATOLOGÌA QUIRÙRGICA\n          FILOSOFÍA"), [])
        self.assertEqual(p.plan_ucasal("  AÑO\n1° SEM.   FILOSOFÍA\n          PAISAJE I                         ELECTIVA"), [])

    def test_ucasal_folleto_une_los_nombres_partidos(self):
        texto = """  AÑO
1° CUAT.   ADMINISTRACIÓN FINANCIERA I
           ÉTICA
2° CUAT.   ADMINISTRACIÓN
           FINANCIERA II
           PRÁCTICA DE INTEGRACIÓN: PLANES DE EFICIENCIA ENERGÉTICA PARA
           DISTINTOS TIPOS DE ESTABLECIMIENTOS
CUATRIM.   SEGUROS PATRIMONIALES I (SEGUROS DE COSAS)
           PRÁCTICA PROFESIONAL (1)"""
        self.assertEqual(p.plan_ucasal(texto), [
            ("Administración Financiera I", 1), ("Ética", 1), ("Administración Financiera II", 1),
            ("Práctica de Integración: Planes de Eficiencia Energética para Distintos Tipos de Establecimientos", 1),
            ("Seguros Patrimoniales I (Seguros de Cosas)", 1), ("Práctica Profesional", 1)])

    def test_ucasal_anexo_nombre_centrado_en_su_codigo(self):
        texto = """COD        ASIGNATURA         REGIMEN     HORARIA HORARIA CORRELATIVAS              OBS.
                                                                        DICTADO
PRIMER AÑO
         FUNDAMENTOS DEL
 1                             Anual         3      90          -      Presencial
          TRABAJO SOCIAL
              PRÁCTICA
       PROFESIONALIZANTE I:
 2                             Anual         2      60          -      Presencial   1*
        INTRODUCCIÓN A LA
           INTERVENCIÓN
 3           SOCIOLOGÍA        Anual         3      90          -      Presencial

SEGUNDO AÑO
          PSICOLOGÍA DEL
 4     DESARROLLO Y DE LA      Anual         3      90          -      Presencial
            SUBJETIVIDAD
                                                     IF-2022-01530633-APN-DNGU#ME
COD        ASIGNATURA          REGIMEN     HORARIA HORARIA CORRELATIVAS              OBS.
                                                          35-36- 37-38-39-
        TALLER DE TRABAJO
 5                              Anual         3      90      40- 41- 42-     Presencial   9*
      INTEGRADOR FINAL (TIF)
                                                           43-44-45-46-47

TÍTULO: LICENCIADO/A EN TRABAJO SOCIAL"""
        self.assertEqual(p.plan_ucasal(texto), [
            ("Fundamentos del Trabajo Social", 1), ("Práctica Profesionalizante I: Introducción a la Intervención", 1),
            ("Sociología", 1), ("Psicología del Desarrollo y de la Subjetividad", 2),
            ("Taller de Trabajo Integrador Final (TIF)", 2)])
        # A name whose lines do not centre on its code: unread.
        self.assertEqual(p.plan_ucasal(texto.replace("           INTERVENCIÓN\n", "")), [])

    def test_ucasal_nomina_de_asignaturas(self):
        texto = """             CONTENIDOS MINIMOS POR AREA
                 ●     Fundamentos de Química
Nómina de Asignaturas por régimen de cursado, carga horaria y sistema de correlatividades
Código    Asignatura                                               a
                                        PRIMER AÑO
          Filosofía                                    1º Sem.     2        32              -            -
1.1
          Fundamentos de Química                       1º Sem.     5        80                           -
1.2
                                                                                        1.1             1.1
1.3       Anatomía y Fisiología                        2º Sem.     5        80
                                                                                        1.2             1.2
                      TOTAL                                                            784 hrs.
                                       SEGUNDO AÑO
                                                                                        1.3
2.1      Nutrición y Alimentación Animal               1º Sem      5        80                          1.3
Universidad Católica de Salta
2.2                                                2º Sem.   2   32           2.1            2.1
        Ética Profesional I
TOTAL                                                                  768 hrs."""
        self.assertEqual(p.plan_ucasal(texto), [
            ("Filosofía", 1), ("Fundamentos de Química", 1), ("Anatomía y Fisiología", 1),
            ("Nutrición y Alimentación Animal", 2), ("Ética Profesional I", 2)])
        # A year with a code more than its names: unread.
        self.assertEqual(p.plan_ucasal(texto.replace("2.2     ", "2.3     ")), [])


        self.assertEqual(p.plan_ucasal("CORRELATIVIDADES DETALLADAS\n 1 ° Año\n05 0000    FILOSOFIA   3   1 Sem."), [("Filosofía", 1)])
        self.assertEqual(p.plan_ucasal("CORRELATIVIDADES DETALLADAS\n 1 ° Año\n05 0000    PSICOLOGÍA EDUC.   3   1 Sem."), [])

    def test_anexo_con_codigo_de_anio_y_nombre_partido(self):
        texto = """                                              PRIMER AÑO
Código   Asignatura                 Régimen         Horas
1.1      Anatomía                   Anual           6           180
1.3.1    Química Estomatológica     Cuatrimestral   6           96
         Básica y Aplicada
         Subtotales                                 35          728
2.7      Fisiología                 Anual           4           120     60          -           1.1. a 1.6.2."""
        self.assertEqual(p.plan_por_codigo_en_texto(texto),
                         [("Anatomía", 1), ("Química Estomatológica Básica y Aplicada", 1), ("Fisiología", 2)])

    def test_la_publicidad_de_la_pagina_termina_el_plan(self):
        html = """<div class="entry-content"><p>Plan de estudios</p><p>PRIMER AÑO</p><p>Derecho Político</p>
        <p>Para finalizar la carrera, vas a necesitar</p><p>Completar los talleres obligatorios</p>
        <p>¿Por qué estudiar Abogacía?</p></div>"""
        self.assertEqual(p._plan_upso(html), [("Derecho Político", 1)])
        html = "<p>Plan de estudios</p><p>1º año</p><p>Historia de Roma</p><p>¿Por qué UMAI?</p><p>Otra cosa</p>"
        self.assertEqual(p._plan_texto_por_anio(html), [("Historia de Roma", 1)])

    def test_sin_marcas_codigos_ni_datos_del_plan(self):
        html = """<p><strong>Primer año</strong></p><ul><li>› Nutrición</li><li>COD: 101 - Guión</li>
        <li>TÍTULO DE PREGRADO: Intérprete</li><li>CARGA HORARIA TOTAL: 2008 horas</li></ul>"""
        self.assertEqual(p.plan_titulo_y_lista(html), [("Nutrición", 1), ("Guión", 1)])

    def test_unnoba_sin_las_opciones_de_una_optativa(self):
        html = """<h2>1º Año</h2><h3>1er Cuatrimestre</h3><button class="subject"><p>Física I (00131)</p></button>
        <h2>2º Año</h2><button class="subject"><p>Lengua Extranjera (GE076)</p></button>
        <dialog><h5>Posibles:</h5><button class="subject"><p>Inglés Técnico (01325)</p></button></dialog>
        <button class="subject"><p>Física II (01295)</p></button>"""
        self.assertEqual(p.plan_unnoba(html), [("Física I", 1), ("Lengua Extranjera", 2), ("Física II", 2)])

    def test_tabla_por_la_columna_de_su_encabezado(self):
        html = """<table><tr><td>Código</td><td>Unidad curricular</td><td>Modalidad</td></tr>
        <tr><td colspan="3">Primer año</td></tr><tr><td>01</td><td>Sociología Política*</td><td>Cuatrimestral</td></tr>
        <tr><td colspan="3">Segundo año</td></tr><tr><td>09</td><td>Teoría Política II</td><td>Cuatrimestral</td></tr></table>"""
        self.assertEqual(p.plan_tabla_por_columna(html), [("Sociología Política", 1), ("Teoría Política II", 2)])

    def test_tabla_por_columna_con_cuatrimestres_dentro_del_anio(self):
        html = """<table><tr><td>Código</td><td>Unidad curricular</td><td>Modalidad</td></tr>
        <tr><td colspan="3">Primer Año</td></tr><tr><td colspan="3">Primer cuatrimestre</td></tr>
        <tr><td>01</td><td>Salud Colectiva</td><td>Cuatrimestral</td></tr>
        <tr><td colspan="3">Segundo cuatrimestre</td></tr><tr><td>05</td><td>Nutrición I</td><td>Cuatrimestral</td></tr>
        <tr><td colspan="3">Segundo Año</td></tr><tr><td colspan="3">Primer cuatrimestre</td></tr>
        <tr><td>08</td><td>Nutrición II</td><td>Cuatrimestral</td></tr>
        <tr><td colspan="3">Materias obligatorias comunes</td></tr><tr><td>-</td><td>Idioma</td><td>-</td></tr></table>"""
        self.assertEqual(p.plan_tabla_por_columna(html), [("Salud Colectiva", 1), ("Nutrición I", 1), ("Nutrición II", 2)])

    def test_sin_la_numeracion_romana(self):
        html = """<p><strong>Primer año</strong></p><ul><li>VI.- Derecho del Trabajo I</li><li>XI. Inglés I</li></ul>"""
        self.assertEqual(p.plan_titulo_y_lista(html), [("Derecho del Trabajo I", 1), ("Inglés I", 1)])

    def test_unr_veterinaria_por_codigo(self):
        html = """<table><tr><td>Código</td><td>Asignatura</td></tr>
        <tr><td>1.1.1</td><td>Física Biológica</td><td>100</td></tr>
        <tr><td>2.8.1</td><td>Anatomía Descriptiva y Comparada II</td><td>1.5.2</td></tr></table>"""
        self.assertEqual(p.plan_por_codigo(html), [("Física Biológica", 1), ("Anatomía Descriptiva y Comparada II", 2)])

    def test_ucasal_plan_por_carrera_de_alumnos(self):
        texto = """PLAN DE ESTUDIO POR CARRERA
    1 PRIMER AÑO
      05 0000     FILOSOFÍA                                                             3      1 Sem
      50 6260     PLANIFICACIÓN, PRODUCCIÓN Y LOGÍSTICA DE EVENTOS                      6      2 Sem
    2 SEGUNDO AÑO
      00 0050     TEOLOGÍA                                                              3      1 Sem"""
        self.assertEqual(p.plan_ucasal(texto), [("Filosofía", 1), ("Planificación, Producción y Logística de Eventos", 1),
                                                ("Teología", 2)])

    def test_ucasal_tabla_con_codigo(self):
        texto = """PLAN DE ESTUDIOS                                                FACULTAD DE
LICENCIATURA EN CRIMINOLOGÍA                                    CIENCIAS JURÍDICAS
                                           PRIMER AÑO
                            1er Semestre
 Cód.                                                      Régimen    por semestre de
                             MATERIA
  1     Filosofía I                                      Semestral  3         -   48
        Negociación comercial, transcultural y
  6                                                        Semestral     4         64
        relaciones humanas
                                                         TOTAL DE HORAS DEL SEMESTRE
               Facultad de Ciencias Jurídicas | sead.juridicas@ucasal.edu.ar
PLAN DE ESTUDIOS                                                FACULTAD DE
LICENCIATURA EN CRIMINOLOGÍA                                    CIENCIAS JURÍDICAS
                                           SEGUNDO AÑO
  11    Teología I                                    Semestral      3       -             48
        Seminario: Técnicas de Comunicación Científica
                                               -      Semestral      4       -             64
  14
        Criminológica
     Seminario: Investigación Criminal en Lavado de Semestral    4       -              64
  32
     activos
        Teología II                                   Semestral    2       -             32
  14
  15    Seguridad Pública                             Semestral      4       -             64
                                 SEMINARIOS ELECTIVOS
  Técnicas de resolución de conflictos."""
        self.assertEqual(p.plan_ucasal(texto), [
            ("Filosofía I", 1), ("Negociación comercial, transcultural y relaciones humanas", 1),
            ("Teología I", 2), ("Seminario: Técnicas de Comunicación Científica Criminológica", 2),
            ("Seminario: Investigación Criminal en Lavado de activos", 2), ("Teología II", 2),
            ("Seguridad Pública", 2)])
        # A code whose name is drawn, not written: the plan is not read.
        self.assertEqual(p.plan_ucasal(texto.replace("  1     Filosofía I    ", "  1                ")), [])

    def test_unq_los_cursos_obligatorios_de_cada_nucleo(self):
        html = """<p>Ciclo Introductorio</p><table>
        <tr><td>Cursos</td><td>Horas semanales</td><td>Créditos</td></tr>
        <tr><td>Lectura y escritura académica</td><td>5</td><td>10</td></tr>
        <tr><td>Matemática</td><td>5</td><td>10</td></tr>
        <tr><td>Total Ciclo Introductorio</td><td></td><td>20</td></tr></table>
        <p>Cursos del Ciclo Superior</p><table>
        <tr><td>Cursos</td><td>Horas semanales</td><td>Créditos</td></tr>
        <tr><td>Núcleo Obligatorio</td><td></td><td></td></tr>
        <tr><td>Pedagogía</td><td>5</td><td>10</td></tr>
        <tr><td>Curso Electivo 1</td><td>5</td><td>10</td></tr>
        <tr><td>Núcleo Electivo</td><td></td><td></td></tr>
        <tr><td>Mención: Gestión</td><td></td><td></td></tr>
        <tr><td>Economía de la educación</td><td>4</td><td>8</td></tr>
        <tr><td>Otros requisitos</td><td></td><td></td></tr>
        <tr><td>Inglés</td><td>3</td><td>10</td></tr></table>
        <p>Núcleo de cursos electivos</p><table>
        <tr><td>Cursos</td><td>Horas semanales</td><td>Créditos</td></tr>
        <tr><td>Historia de los medios</td><td>5</td><td>10</td></tr></table>"""
        self.assertEqual(p.plan_unq_cursos(html), [("Lectura y escritura académica", None), ("Matemática", None),
                                                   ("Pedagogía", None), ("Inglés", None)])
        # A table whose credits do not add up to its total is a pool to choose from.
        self.assertEqual(p.plan_unq_cursos(html.replace("<td>20</td>", "<td>40</td>")), [])
        # A page with an orientation, or a table going on without its heading row, is not read.
        self.assertEqual(p.plan_unq_cursos(html.replace("Cursos del Ciclo Superior",
                                                        "Núcleo de Orientación en Periodismo")), [])
        self.assertEqual(p.plan_unq_cursos(html + """<table><tr><td>Sexto cuatrimestre</td></tr>
        <tr><td>Lógica</td><td>6</td><td>12</td></tr></table>"""), [])


class PlanUcc(unittest.TestCase):
    def _tarjeta(self, anio, nombres):
        return (f'<div class="card"><div class="card-header"><div class="card-header-text">{anio}</div></div>'
                '<div class="collapse"><div class="card-body"><ul>'
                + "".join(f"<li>{n}</li>" for n in nombres) + "</ul></div></div></div>")

    def test_una_tarjeta_por_anio(self):
        html = ('<div class="card-header"><div class="card-header-text">Contacto</div></div>'
                + self._tarjeta("Primer año", ["Filosofía de la naturaleza", "Latin I"])
                + self._tarjeta("Segundo año", ["Ética"]))
        self.assertEqual(p.plan_ucc(html), [("Filosofía de la naturaleza", 1), ("Latin I", 1), ("Ética", 2)])

    def test_sin_tarjeta_por_anio_no_hay_plan(self):
        # Ingeniería Mecánica: the subjects grouped by area, the year named in some groups only.
        html = '<div class="text-white">Primer año</div><ul><li>MATERIALES I</li><li>MECÁNICA</li></ul>'
        self.assertEqual(p.plan_ucc(html), [])

    def test_un_anio_que_falta_no_es_el_plan_entero(self):
        html = self._tarjeta("Primer año", ["Lógica"]) + self._tarjeta("Tercer año", ["Metafísica"])
        self.assertEqual(p.plan_ucc(html), [])


if __name__ == "__main__":
    unittest.main()


class PlanFbqfUnt(unittest.TestCase):
    def test_takes_the_year_from_the_tab_title_not_its_id(self):
        def panel(tab, nombres):
            filas = "".join(f"<tr><td>{n}</td><td>Cuatrimestral</td><td>–</td></tr>" for n in nombres)
            return (f'<div data-tab-id="{tab}"><table><tr><td>Asignatura</td><td>Regimen</td>'
                    f"<td>Correlativas</td></tr>{filas}</table></div>")
        html = ('<div id="plan"><ul><li data-title-tab-id="1"><h6>1<sup>er</sup> año</h6></li>'
                '<li data-title-tab-id="2"><h6>2<sup>do</sup> año</h6></li>'
                '<li data-title-tab-id="6"><h6>3<sup>er</sup> año</h6></li></ul>'
                + panel(1, ["Matemática I", "Física I"]) + panel(2, ["Biología"])
                + panel(6, ["Trabajo Final", "Demostrar conocimiento de Inglés Técnico"]) + "</div>")
        self.assertEqual(p.plan_fbqf_unt(html),
                         [("Matemática I", 1), ("Física I", 1), ("Biología", 2), ("Trabajo Final", 3)])


class PlanFahceCatedras(unittest.TestCase):
    def test_takes_the_capitals_and_the_slots_not_the_options(self):
        def catedra(n, texto):
            return f'<li><a href="/deptos/historia/catedras/catedra-{n}">{texto}</a></li>'
        nombres = [f"HISTORIA GENERAL {r}" for r in ("I", "II", "III", "IV", "V", "VI")] + [
            "HISTORIA ARGENTINA I", "HISTORIA ARGENTINA II", "HISTORIA AMERICANA I", "HISTORIA AMERICANA II",
            "SOCIOLOGÍA GENERAL", "INTRODUCCIÓN A LA HISTORIA", "TEORÍA SOCIAL CONTEMPORÁNEA A", "FILOSOFÍA"]
        html = "<ul>" + "".join(catedra(i, n) for i, n in enumerate(nombres)) + catedra(90, "DE LAS CIENCIAS") \
            + catedra(91, "Cinco OPTATIVAS LIBRES a elegir entre") + catedra(92, "Historia de Asia y África") \
            + "".join(catedra(93 + i, f"Materia optativa {r}") for i, r in enumerate(("I", "II", "III", "IV", "V"))) \
            + catedra(99, "Seminario de licenciatura I") + catedra(100, "Francés") + "</ul>"
        materias = [nombre for nombre, anio in p.plan_fahce_unlp(html)]
        self.assertIn("Teoría Social Contemporánea A", materias)
        self.assertIn("Filosofía de las Ciencias", materias)
        self.assertIn("Materia optativa V", materias)
        self.assertNotIn("Historia de Asia y África", materias)
        self.assertNotIn("Francés", materias)
        self.assertEqual(len(materias), 20)


class PlanUcongreso(unittest.TestCase):
    def _materia(self, nombre):
        return (f'<p class="materia"><span>+</span> {nombre} </p>'
                '<span style="display:none;"><a class="materia"> Mendoza</a><a class="materia"> San Juan</a></span>')

    def test_a_tab_per_year(self):
        def pestana(n, nombres):
            return f'<div class="tab-content" data-tabs-number="{n}"><div class="materias">' \
                + "".join(self._materia(x) for x in nombres) + "</div></div>"
        html = ('<div class="tabs careers-tabs"><div class="tab-labels">'
                '<a class="tab-label" data-tabs-number="1">1º AÑO</a><a class="tab-label" data-tabs-number="2">2º AÑO</a>'
                '</div><div class="tab-contents">' + pestana(1, ["Administración I (*)", "1º SEMESTRE", "Economía I"])
                + pestana(2, ["(*) Régimen promocional: 12 espacios curriculares", "Costos"]) + "</div></div>")
        self.assertEqual(p.plan_ucongreso(html), [("Administración I", 1), ("Economía I", 1), ("Costos", 2)])

    def test_tabs_of_plans_take_the_first(self):
        def plan(n, lineas):
            return f'<div class="tab-content" data-tabs-number="{n}"><div class="materias">' \
                + "".join(self._materia(x) for x in lineas) + "</div></div>"
        html = ('<div class="tabs careers-tabs"><div class="tab-labels">'
                '<a class="tab-label" data-tabs-number="1">Plan</a><a class="tab-label" data-tabs-number="2">Plan 2018</a>'
                '</div><div class="tab-contents">' + plan(1, ["Primer Año", "Derecho Político", "Segundo Año", "Obligaciones"])
                + plan(2, ["Primer Año", "Derecho Romano"]) + "</div></div>")
        self.assertEqual(p.plan_ucongreso(html), [("Derecho Político", 1), ("Obligaciones", 2)])


class PlanIupa(unittest.TestCase):
    TEXTO = """
      PRIMER AÑO
 01   Educación Musical I                        2     64              X
 02   Posicionamiento y Comercialización de      3     48         X
      Productos Audiovisuales
      Taller integrado de procedimientos y
 03   técnicas del lenguaje visual I             9    288              X
 04   Seminario Culturas Infantiles y Juveniles  2     32    X
41    Taller     Educación    mediada       por
      Tecnologías                                2     32         X
      Taller de Práctica de Conjunto I: Opción
  5                                              3     96              X
      Jazz o Rock o Tango o Folklore *
01-1  Materia de Orientación I: Canto I (sólo    2     64              X
 o    orientación en Canto)
      Total de horas primer año                 25,3   816

      SEGUNDO AÑO
 06   Instrumento Aplicado B II          (a)     2     64              X     01
 07   Horas de Asignación Libre                       230
"""

    def test_nombres_partidos_y_orientaciones(self):
        self.assertEqual(p.plan_iupa(self.TEXTO), [
            ("Educación Musical I", 1),
            ("Posicionamiento y Comercialización de Productos Audiovisuales", 1),
            ("Taller integrado de procedimientos y técnicas del lenguaje visual I", 1),
            ("Seminario Culturas Infantiles y Juveniles", 1),
            ("Taller Educación mediada por Tecnologías", 1),
            ("Taller de Práctica de Conjunto I: Opción Jazz o Rock o Tango o Folklore", 1),
            ("Instrumento Aplicado B II", 2)])


class PlanEstructuraConRegimen(unittest.TestCase):
    def test_nombres_partidos_y_espacios_de_la_institucion(self):
        texto = """
   1º Año
   1    Pedagogía                                       Cuatrimestral   Materia      6 horas
        Práctica Docente I: Métodos y Técnicas de
   2                                                    Anual           Taller       5 horas
        Recolección / Instituciones Educativas
   2º Año
        Práctica Docente II: Programación de la
   3    Enseñanza/ Curriculum y Organizaciones          Anual           Taller       6 horas
        Escolares
                                                                        Seminario/
   4    Propuesta variable o complementaria 1           Cuatrimestral                3 horas
                                                                        Taller
"""
        self.assertEqual(p.plan_estructura_con_regimen(texto), [
            ("Pedagogía", 1),
            ("Práctica Docente I: Métodos y Técnicas de Recolección / Instituciones Educativas", 1),
            ("Práctica Docente II: Programación de la Enseñanza/ Curriculum y Organizaciones Escolares", 2)])


class PlanEstructuraConRegimenAnioEnMinuscula(unittest.TestCase):
    def test_encabezado_con_anio_en_minuscula(self):
        texto = """
                          1º año
 1     Pedagogía                      Cuatrimestral     Materia     6 horas

                          2º año
10     Filosofía                      Cuatrimestral     Materia     4 horas
"""
        self.assertEqual(p.plan_estructura_con_regimen(texto), [("Pedagogía", 1), ("Filosofía", 2)])


class PlanFormatoUbicacionMendoza(unittest.TestCase):
    def test_ubicacion_sobre_el_formato_y_nombre_numerado(self):
        texto = """
Denominación: 01 - Pensamiento Filosófico

Ubicación en el mapa curricular: 1° Año
Régimen de cursado: cuatrimestral, primer cuatrimestre
Formato curricular: módulo
Carga horaria semanal: 5 HC

Denominación: 08 – Práctica Profesional Docente I. Práctica docente vinculada con
escenarios y contextos

Ubicación en el mapa curricular: 1° Año
Formato curricular: práctica

Denominación: 14- Ciencias Sociales y su didáctica I

Ubicación en el diseño curricular: 2° año
Formato: módulo - taller
"""
        self.assertEqual(p.plan_formato_ubicacion(texto), [
            ("Pensamiento Filosófico", 1),
            ("Práctica Profesional Docente I. Práctica docente vinculada con escenarios y contextos", 1),
            ("Ciencias Sociales y su didáctica I", 2)])


class PlanDenominacionUbicacion(unittest.TestCase):
    def test_mendoza_2025_unidades_con_salto_de_pagina(self):
        texto = """
Denominación: 3. Historia Universal I

Ubicación en el mapa curricular: primer año
Régimen de cursado: anual

                                  74
\fFormato curricular: asignatura
Denominación: 4. PROCESOS DEMOGRÁFICOS EN EL TIEMPO Y EN
ESPACIO
Ubicación en el mapa curricular: primer año
Denominación: 9. Epistemología de las Ciencias Sociales
 Ubicación en el diseño curricular: segundo año
Denominación: 10. Historia Argentina I
 Localización en el diseño curricular: Segundo año
Denominación: 12. GEOGRAFÍA FÍSICA II
Ubicación en el mapa curricular: segundo año
Denominación: 11. Sin ubicación
Régimen de cursado: anual
"""
        self.assertEqual(p.plan_denominacion_ubicacion(texto), [
            ("Historia Universal I", 1),
            ("Procesos demográficos en el tiempo y en espacio", 1),
            ("Epistemología de las Ciencias Sociales", 2),
            ("Historia Argentina I", 2),
            ("Geografía física II", 2)])


class PlanCamposYDescriptores(unittest.TestCase):
    def test_nombres_de_la_tabla_y_anio_de_los_descriptores(self):
        texto = """
  Campo                               Nombre                           Formato     HCS        HCC

                       Matemática Aplicada                                  Módulo       60            40

  GENERAL              Inglés Técnico                                       Taller       90            60

Subtotal General                                                                       150       100

                     Contabilidad                                   Módulo   120           80
PRÁCTICAS
PROFESIONALIZ Práctica Profesionalizante I                   Taller   120           80
ANTES
5.3 Descriptores por espacio curricular
    PRIMER AÑO

   1. Matemática aplicada:
Conjuntos numéricos.
   2. Inglés técnico
Finalidades formativas (A1–A2):
   3. Práctica profesionalizante I
1. Un punto numerado dentro del texto.
       SEGUNDO AÑO
   4. Contabilidad:
"""
        self.assertEqual(p.plan_campos_y_descriptores(texto), [
            ("Matemática Aplicada", 1), ("Inglés Técnico", 1), ("Práctica Profesionalizante I", 1),
            ("Contabilidad", 2)])

    def test_sin_el_anio_de_alguna_unidad_no_hay_plan(self):
        texto = """
Matemática Aplicada                                  Módulo       60            40
Contabilidad                                   Módulo   120           80
    PRIMER AÑO
   1. Matemática aplicada:
"""
        self.assertEqual(p.plan_campos_y_descriptores(texto), [])


class PlanDescriptoresEnMayusculas(unittest.TestCase):
    def test_nombres_de_los_titulos_numerados_por_anio(self):
        texto = """
Primer año
 1 Química General e   Asignatura   3   45
PRIMER AÑO

   1. QUÍMICA GENERAL E INORGÁNICA
Materia. Sistemas materiales.
   2. ANÁLISIS SENSORIAL I
SEGUNDO AÑO
   3. ANÁLISIS SENSORIAL II
   5. TITULO FUERA DE ORDEN
   4. QUÍMICA, FÍSICA
RÉGIMEN DE CORRELATIVIDADES
TERCER AÑO
   5. NO ENTRA
"""
        self.assertEqual(p.plan_descriptores_en_mayusculas(texto), [
            ("Química general e inorgánica", 1), ("Análisis sensorial I", 1),
            ("Análisis sensorial II", 2), ("Química, física", 2)])


class PlanCordoba(unittest.TestCase):
    TEXTO = """
                    PROFESORADO DE EDUCACIÓN INICIAL: 1º AÑO

                                     CAMPO DE LA FORMACIÓN GENERAL

Pedagogía                                     4         128            1                  5              Asignatura
                                                                                                           anual

                                                                                                          Seminario
Práctica Docente I:
                                              4         128            2                  6
Contextos y Prácticas Educativas

Total: 2 Unidades Curriculares

                    PROFESORADO DE EDUCACIÓN INICIAL: 2º AÑO

Desarrollo del Pensamiento Matemático         4         128            0                  4                Taller
                                                                                                           anual
                                                                                                       Asignatura 1º
                Lengua y su Didáctica         4         128            0                  4            cuatrimestre
Lengua
                                                                                                       Seminario 2º
                Alfabetización Inicial                                                                  cuatrimestre
Estudios Socioculturales y Literarios                                                                Seminario
                                            4         128             0                4
de Pueblos de Habla Inglesa I                                                                          Anual
Taller de Ciencias en la Escuela *            1         32             0                  0              Taller

Total: 5 Unidades Curriculares

                    PROFESORADO DE EDUCACIÓN PRIMARIA: 1º AÑO

Pedagogía                                     4         128            1                  5              Asignatura
Total: 1 Unidades Curriculares

Pedagogía. Práctica Docente I: Contextos y Prácticas Educativas. Lengua y su Didáctica. Alfabetización Inicial.
Desarrollo del Pensamiento Matemático. Estudios Socioculturales y Literarios de Pueblos de Habla Inglesa I.
Taller de Ciencias en la Escuela.
"""

    def test_cada_anio_contra_su_total(self):
        self.assertEqual(p.plan_cordoba("INICIAL", self.TEXTO), [
            ("Pedagogía", 1), ("Práctica Docente I: Contextos y Prácticas Educativas", 1),
            ("Desarrollo del Pensamiento Matemático", 2), ("Lengua y su Didáctica", 2),
            ("Alfabetización Inicial", 2), ("Estudios Socioculturales y Literarios de Pueblos de Habla Inglesa I", 2),
            ("Taller de Ciencias en la Escuela", 2)])

    def test_un_total_que_no_cierra_no_da_plan(self):
        self.assertEqual(p.plan_cordoba("INICIAL", self.TEXTO.replace("Total: 5", "Total: 4")), [])

    def test_un_nombre_que_el_diseno_no_escribe_no_da_plan(self):
        self.assertEqual(p.plan_cordoba("INICIAL", self.TEXTO.replace("Estudios Socioculturales y Literarios de Pueblos de Habla Inglesa I.", "")), [])


class PlanHorasIfts(unittest.TestCase):
    CON_COLUMNAS = (
        "● Cantidad de horas: 832 horas cátedra\n● Contenidos:\n"
        "Código   Espacio Curricular                 Duración   Total\n"
        + "".join(f" G{i}      Materia número {i}                  C   4 HC     64 HC\n" for i in range(1, 11))
        + "         Psicología social y coordinación de\n"
        " E1                                          C   6 HC     96 HC\n"
        "         grupos\n"
        " E2      Inglés                              C   6 HC     96 HC\n")
    SIN_COLUMNAS = "\n".join([f"G{i}\nMateria número {i}\nC" for i in range(1, 11)]
                             + ["E1", "Psicología social y coordinación de", "grupos", "C", "E2", "Inglés"])

    def test_wrapped_name_goes_where_it_is_a_cell(self):
        materias = p.plan_horas_ifts(self.CON_COLUMNAS, self.SIN_COLUMNAS)
        self.assertEqual(len(materias), 12)
        self.assertIn(("Psicología social y coordinación de grupos", None), materias)

    def test_hours_must_add_up_to_the_declared_total(self):
        self.assertEqual(p.plan_horas_ifts(
            self.CON_COLUMNAS.replace("832", "896"), self.SIN_COLUMNAS), [])


class PlanCodigosIfts(unittest.TestCase):
    FILAS = [
        "         1.1.1   Técnicas de Programación                 FTE       MO      C      9        6      96",
        "",
        "                 Administración y Gestión de Bases de",
        "                                                          FTE       MO      C      9        6      96",
        "1°/1°   1.1.2    Datos",
        "        1.2.1    Lógica Computacional                     FF        MA      C      6        4      64",
        "                Protocolo de Internet de las",
        "        1.2.2                                   FE   Mo   C   6   4   64",
        "                Cosas",
        "        2.1.1   Inglés                                   FG        MA      C      6        4      64",
    ]

    def test_el_nombre_centrado_en_su_fila(self):
        self.assertEqual(p.plan_codigos_ifts("\n".join(self.FILAS)), [
            ("Técnicas de Programación", 1), ("Administración y Gestión de Bases de Datos", 1),
            ("Lógica Computacional", 1), ("Protocolo de Internet de las Cosas", 1), ("Inglés", 2)])

    def test_un_numero_que_falta_no_da_plan(self):
        self.assertEqual(p.plan_codigos_ifts("\n".join(self.FILAS).replace("1.2.1", "1.2.3")), [])


class PlanUnahur(unittest.TestCase):
    def test_a_wrapped_name_is_the_lines_around_its_row(self):
        texto = "\n".join([
            "PRIMER AÑO       Química                     Cuatrimestral     4   64   86  150  6",
            "                 Cultura y alfabetización",
            "PRIMER AÑO                                   Cuatrimestral              68  100  4",
            "                 digital en la universidad                     2   32",
            "                 TOTAL PRIMER CUATRIMESTRE                               288  387",
            "SEGUNDO AÑO      Física II                   Cuatrimestral     4   64  111  175  7",
            "TERCER AÑO   Espacio de integración curricular II Cuatrimestral       13",
        ])
        self.assertEqual(p.plan_unahur(texto), [("Química", 1), ("Cultura y alfabetización digital en la universidad", 1),
                                                ("Física II", 2), ("Espacio de integración curricular II", 3)])

    def test_a_table_without_numbers_its_names_centred_on_their_rows(self):
        texto = "\n".join([
            "   Titulación Final: 6.000 horas - 240 créditos",
            "  UNIDAD CURRICULAR             D      CP          HIS    HIT      HTAT       HT        CRE",
            "                                         PRIMER AÑO",
            "Pedagogía                       C     CFB           4      64        61       125        5",
            "Aprendizajes y prácticas",
            "                                C     CFB           4      64        61       125        5",
            "educativas",
            "Territorio, sujetos e",
            "                                C      CIC          4      64        86       150        6",
            "instituciones",
            "                   TOTAL PRIMER AÑO                       640       760      1400        56",
            "Técnico/a universitario/a en prácticas",
            "                                                         1209      1791      3000       120",
            "socioeducativas de Biología",
            "TERCER AÑO",
            "Historia de la Nación Argentina y sus       C     CFB      3       48      77      125       5",
            "                                                13",
            "proyectos educativos",
            "Didáctica en contextos de",
            "                                    C       CFB         3       48        77       125     5",
            "Educación superior",
            "                      TOTAL CARRERA                            2379     3621       6000   240",
        ])
        # (No second year: not the whole plan.)
        self.assertEqual(p.plan_unahur_campos(texto), [])
        texto = texto.replace("TERCER AÑO", "SEGUNDO AÑO")
        self.assertEqual(p.plan_unahur_campos(texto), [
            ("Pedagogía", 1), ("Aprendizajes y prácticas educativas", 1),
            ("Territorio, sujetos e instituciones", 1),
            ("Historia de la Nación Argentina y sus proyectos educativos", 2),
            ("Didáctica en contextos de Educación superior", 2)])

    def test_the_field_before_the_length(self):
        texto = "\n".join([
            "                                                        PRIMER AÑO",
            "Matemática                                               CFB        Cuatr.    64         86         150             6",
            "Sistemas de Representación Gráﬁca                        CFB        Cuatr.    32         68         100             4",
            "                                                       SEGUNDO AÑO",
            "Gestión de la calidad                                    CFE        Cuatr.    64         86         150             6",
        ])
        self.assertEqual(p.plan_unahur_campos(texto), [("Matemática", 1), ("Sistemas de Representación Gráfica", 1),
                                                       ("Gestión de la calidad", 2)])

    def test_a_row_it_cannot_read_is_not_skipped(self):
        texto = "\n".join([
            "                                            PRIMER AÑO",
            "Pedagogía                                   C     CFB        4      64",
            "                                           SEGUNDO AÑO",
            "Tecnología educativa                      C.      CFB       2       32      68     100       4",
            "Didáctica del Chino                                          C1      CFE      3        48    77",
        ])
        self.assertEqual(p.plan_unahur_campos(texto), [("Pedagogía", 1), ("Tecnología educativa", 2),
                                                       ("Didáctica del Chino", 2)])
        # Gestión del Mantenimiento's: the length on one line, the field and hours on the next.
        partida = texto + "\n".join(["", "Economía y Costo del ciclo de vida de los",
                                     "                                                    C        CFE      4",
                                     "Activos                                                                       64       61"])
        self.assertEqual(p.plan_unahur_campos(partida), [])


class PlanUnahurNumerado(unittest.TestCase):
    # UNAHUR's Tecnicatura en Metalurgia, abridged.
    TEXTO = "\n".join([
        "Códi-                     Asignatura                      Régimen         Carga     Carga",
        "                                                    1° Cuatrimestre",
        "",
        "1       Introducción a la Metalurgia                      Cuatrimestral   4         64        -",
        "2       Introducción al Análisis Matemático               Cuatrimestral   4         64        -",
        "        Nuevos entornos y lenguajes: la producción",
        "3                                                         Cuatrimestral   2         32        -",
        "        de conocimiento en la cultura digital",
        "4       Química                                           Cuatrimestral   4         64        -",
        "",
        "                                                    3° Cuatrimestre",
        "",
        "5       Metalurgia ll                                     Cuatrimestral   6         96        8         3",
        "        Créditos                                                                    80                  20",
        "6       Ajena                                             Cuatrimestral   6         96",
    ])

    def test_the_name_around_its_row_and_two_terms_a_year(self):
        self.assertEqual(p.plan_unahur_numerado(self.TEXTO), [
            ("Introducción a la Metalurgia", 1), ("Introducción al Análisis Matemático", 1),
            ("Nuevos entornos y lenguajes: la producción de conocimiento en la cultura digital", 1),
            ("Química", 1), ("Metalurgia II", 2)])

    def test_a_line_no_row_takes_gives_nothing(self):
        # Below a named row with nothing above it, a line in upper case is no
        # part of its name.
        texto = self.TEXTO.replace("4       Química   ", "4       Química\n        General   ")
        self.assertEqual(p.plan_unahur_numerado(texto), [])
        self.assertEqual(p.plan_unahur_numerado(self.TEXTO.replace("4       Química", "7       Química")), [])

    def test_a_name_going_on_below_its_row_and_the_field_first(self):
        # Viverismo's annex: the field right after the name, a name going on
        # below its row, the page's motto and the credits the plan counts apart.
        texto = "\n".join([
            "      Código                  Asignatura              Campo        Carga       Carga horaria",
            "                                                    1° año",
            "                                                1° cuatrimestre",
            "      1            Introducción al                    CFE           4               64",
            "                   viverismo",
            "",
            "      2            Ateneo de estudio de casos         CIC           4               64",
            "                                                    “75 avo aniversario de la gratuidad universitaria”",
            "3    Nuevos entornos y                     CFC          2   32",
            "     lenguajes: la producción de",
            "     conocimiento en la cultura",
            "     digital",
            "",
            "                                      3° cuatrimestre",
            "4    Floricultura                          CIC                   1",
            "",
            "                               15 créditos incluidos en materias (60 horas)",
            "                        CARGA HORARIA TOTAL                                   1.424",
        ])
        self.assertEqual(p.plan_unahur_numerado(texto), [
            ("Introducción al viverismo", 1), ("Ateneo de estudio de casos", 1),
            ("Nuevos entornos y lenguajes: la producción de conocimiento en la cultura digital", 1),
            ("Floricultura", 2)])

    def test_years_and_a_named_row_centred_between_lines(self):
        # Enfermería's RCS 385/2024, abridged.
        texto = "\n".join([
            "                                                           Primer Ciclo",
            "                                                              1° Año",
            "       Introducción a la Salud",
            " 1                                                 C            4          64        64        86    150    6",
            "       Comunitaria",
            " 2     Créditos ACA                                C           2           32        32        68    100    4",
            "                                                              2° Año",
            "     Deontología y aspectos legales",
            " 3   del ejercicio profesional de la        C         2        32        32                68       100     4",
            "     Enfermería",
            "     Práctica pre- Profesional          Mensual",
            " 4                                                  20 (6)    100                100       125      225     9",
            "     Supervisada I                        (5)",
            "              Enfermero/a Universitario/a                    1977      1356      621      2523     4500    180",
            "                                                  Segundo Ciclo",
            "                                                     3° Año",
            "                                                                 11",
            " 5   Ética y Desarrollo Profesional         C         2        32        32                43        75     3",
            "                    TOTAL DE HORAS                            3357     2268      1089     4143     7500    300",
        ])
        self.assertEqual(p.plan_unahur_numerado(texto), [
            ("Introducción a la Salud Comunitaria", 1),
            ("Deontología y aspectos legales del ejercicio profesional de la Enfermería", 2),
            ("Práctica pre- Profesional Supervisada I", 2), ("Ética y Desarrollo Profesional", 3)])


class PlanTablasPorAnio(unittest.TestCase):
    HTML = ("<html><head><title>Contador Público – Facultad</title></head><body><article>"
            "<h3>Plan Vigente – Plan de Estudios 2019</h3>"
            "<table><tr><td>Primer Año</td><td>Segundo Año</td></tr>"
            "<tr><td>Contabilidad I</td><td>Contabilidad II</td></tr>"
            "<tr><td>1º SEMESTRE</td><td>Inglés (*)</td></tr>"
            "<tr><td></td><td>Contador Público</td></tr></table>"
            "<h3>Plan de Estudios 2001</h3>"
            "<table><tr><td>Primer Año</td></tr><tr><td>Materia Vieja</td></tr></table>"
            "</article></body></html>")

    def test_reads_the_current_plan_only(self):
        self.assertEqual(p.plan_tablas_por_anio(self.HTML),
                         [("Contabilidad I", 1), ("Contabilidad II", 2), ("Inglés", 2)])

    def test_a_page_without_year_tables_is_empty(self):
        self.assertEqual(p.plan_tablas_por_anio("<html><body><table><tr><td>Nombre</td></tr></table></body></html>"), [])


class PlanFcpolitPorAnio(unittest.TestCase):
    # UNR's Ciencia Política pages: an h4 per year, one subject per table row.
    HTML = ("<html><head><title>Licenciatura en Gestión Universitaria - Facultad de Ciencia Política y RRII - UNR</title></head><body>"
            "<h3>Plan de Estudios</h3><h4>Primer Año</h4>"
            "<table><tr><td>Historia social del sistema universitario argentino</td></tr>"
            "<tr><td>Economía</td></tr></table>"
            "<h4>Segundo Año</h4>"
            "<table><tr><td>Administración y Gestión Universitaria</td></tr></table>"
            "</body></html>")

    def test_lee_las_materias_por_anio_de_la_pagina(self):
        self.assertEqual(p.plan_fcpolit_por_anio(self.HTML), [
            ("Historia social del sistema universitario argentino", 1), ("Economía", 1),
            ("Administración y Gestión Universitaria", 2)])


class PlanUpDyc(unittest.TestCase):
    def test_materias_con_codigo_por_anio_hasta_el_titulo_final(self):
        from rumbo_scraper.parsers.planes_sitios import plan_up_dyc

        html = ("<div>1<span>er año</span><h4>1 er cuatrimestre</h4>"
                "<p>Diseño de Interiores I</p><p>020221 | 026451</p><p>VIDRIERA</p>"
                "<p>Taller de Interiores I</p><p>022575</p>"
                "<p>Diseño de Interiores I</p><p>020221 | 026451</p>"
                "<p>4</p><p>to año</p><p>Cultura II</p><p>LIBERTAD DE ELEGIR</p>"
                "<p>Trabajo Final de Grado (</p><p>Proyecto de Graduación</p><p>) 053519</p>"
                "<p>Título Final: Diseñador/a de Interiores</p>"
                "<p>1</p><p>er año</p><p>Diseño de Negocios I</p><p>099999</p></div>")
        self.assertEqual(plan_up_dyc(html), [
            ("Diseño de Interiores I", 1), ("Taller de Interiores I", 1),
            ("Cultura II", 4), ("Trabajo Final de Grado (Proyecto de Graduación)", 4)])


class PlanUnpaz(unittest.TestCase):
    def test_a_stray_prerequisite_beside_the_rest_of_a_name(self):
        # Producción y Gestión Audiovisual: the "-" far right is no part of the name.
        texto = "\n".join([
            "                                      Código     Asignatura                                        Régimen                 Semanales",
            "             Primer año",
            "                                      10         Taller de edición                                 Cuatrimestral           4hs                 04",
            "                                      11         Taller de realización y                           Cuatrimestral           4hs                 04-10",
            "                                                 producción audiovisual I                                                                      -",
            "                                      12         Producción operativa integral                     Cuatrimestral           4hs                 04",
        ])
        self.assertEqual(p.plan_unpaz(texto), [
            ("Taller de edición", 1), ("Taller de realización y producción audiovisual I", 1),
            ("Producción operativa integral", 1)])


    def test_a_second_table_of_a_year_without_its_name(self):
        # Puericultura y Crianza: the second year's page break repeats the
        # header but not "Segundo año"; "Tercer año" names the next table.
        cabeza = "                                      Código     Asignatura                                        Régimen                 Semanales"
        texto = "\n".join([
            cabeza,
            "             Primer año",
            "                                      01         Puericultura 1                                    Cuatrimestral           4hs                 -",
            cabeza,
            "             Segundo año",
            "                                      11         Anatomía y fisiología de la lactancia             Cuatrimestral           4hs                 -",
            cabeza,
            "                                      17         Comunicación en el campo de la salud              Cuatrimestral           3hs                 -",
            cabeza,
            "Tercer año",
            "                                      22         Bioética                                          Cuatrimestral           4hs                 -",
        ])
        self.assertEqual(p.plan_unpaz(texto), [
            ("Puericultura 1", 1), ("Anatomía y fisiología de la lactancia", 2),
            ("Comunicación en el campo de la salud", 2), ("Bioética", 3)])


class PlanUnso(unittest.TestCase):
    # UNSO's plans as ``pdftotext -layout`` gives them (Abogacía, Criminalística,
    # Desarrollo de Videojuegos, Edición Audiovisual).
    def test_rows_apart_by_blank_lines(self):
        texto = "\n".join([
            "PLAN DE ESTUDIOS",
            "TECNICATURA UNIVERSITARIA EN CRIMINALÍSTICA",
            "",
            " ASIGNATURA                                  HS. TOTALES   HS. TEÓRICAS   HS. PRACTICAS",
            "",
            " PRIMER AÑO",
            "",
            " PRIMER CUATRIMESTRE",
            "",
            " Elementos de Derecho Civil, Comercial y         64             32             32",
            " Laboral",
            "",
            " Taller de búsqueda Jurídica y análisis",
            "                                                 64             16             48",
            " Jurisprudencial",
            "",
            " Legales y comerciales                                          36             12",
            "                                                 48",
            "",
            " Metodología de la Investigación                 64             32             32",
            " en Cs. Sociales",
            " SUBTOTAL                                        256            112            144",
            "  SEGUNDO CUATRIMESTRE",
            "",
            "  Química                                                      64                 32                32",
            "  TOTAL ANUAL",
            "",
            "  Psicología Criminal                                          64                 32                32",
            "",
            "  SUBTOTAL                                                    320                 144              176",
            "",
            "  TOTAL ANUAL                                                 640                 288              352",
            "",
            "  SEGUNDO AÑO",
            "",
            "  Balística Forense                                            64                 32                32",
            "",
            "  TOTAL ANUAL                                                 512                240               272",
            "",
            " Práctica Profesional Supervisada                            100                 25                75",
            "",
            " CARGA HORARIA TOTAL DE LA CARRERA                           1764                768               971",
        ])
        self.assertEqual(p.plan_unso(texto), [
            ("Elementos de Derecho Civil, Comercial y Laboral", 1),
            ("Taller de búsqueda Jurídica y análisis Jurisprudencial", 1),
            ("Legales y comerciales", 1), ("Metodología de la Investigación en Cs. Sociales", 1),
            ("Química", 1), ("Psicología Criminal", 1), ("Balística Forense", 2)])

    def test_rows_together_with_the_hours_on_the_last_line(self):
        texto = "\n".join([
            "                               Horas       Horas            Horas",
            "Asignatura                     totales     teóricas         prácticas",
            "                                Primer Año",
            "Primer cuatrimestre",
            "Producción Audiovisual 1                64            32                32",
            "Software en Edición",
            "Audiovisual                             64            16                48",
            "Postproducción Audiovisual",
            "1                                       64            32                32",
            "Subtotal                               192            80                112",
            "Total Anual                            576            272               304",
        ])
        self.assertEqual(p.plan_unso(texto), [
            ("Producción Audiovisual 1", 1), ("Software en Edición Audiovisual", 1),
            ("Postproducción Audiovisual 1", 1)])

    def test_rows_that_cannot_be_told_apart(self):
        texto = "\n".join([
            " PRIMER AÑO",
            " Química General                             64             32              32",
            " Ambiente y Territorio",
            " Biología",
            " SUBTOTAL                                    256            110             146",
        ])
        self.assertEqual(p.plan_unso(texto), [])


class PlanUnahurCeldas(unittest.TestCase):
    FILAS = [
        ["Licenciatura en Desarrollo Agrario", None, None, None],
        ["Código", "Asignatura", "Campo", "Correlatividad"],
        ["1er año", None, None, None],
        ["1er cuatrimestre", None, None, None],
        ["1", "Introducción al desarrollo\nagrario", "CFE", "-"],
        ["2", "UNAHUR I (asignatura\nelectiva)", "CFC", "-"],
        ["2° Año", None, None, None],
        ["3ercuatrimestre", None, None, None],
        ["3", "Química general", "CFB", "1"],
        ["Ateneo de casos de estudio", "5", None, None],
        ["4", "Ajena", "CFB", "-"],
    ]

    def test_each_row_its_cell_and_the_year_above(self):
        self.assertEqual(p.plan_unahur_celdas(self.FILAS), [
            ("Introducción al desarrollo agrario", 1), ("UNAHUR I (asignatura electiva)", 1),
            ("Química general", 2)])

    def test_a_number_or_a_year_out_of_order_gives_nothing(self):
        filas = [list(f) for f in self.FILAS]
        filas[8][0] = "4"
        self.assertEqual(p.plan_unahur_celdas(filas), [])
        filas = [list(f) for f in self.FILAS]
        filas[6][0] = "3° Año"
        self.assertEqual(p.plan_unahur_celdas(filas), [])

    def test_a_row_without_its_name_gives_nothing(self):
        filas = [list(f) for f in self.FILAS]
        filas[5][1] = None
        self.assertEqual(p.plan_unahur_celdas(filas), [])


class PlanCargaHoraria(unittest.TestCase):
    def test_titulo_sobre_su_carga_horaria_y_titulo_en_la_misma_linea(self):
        texto = """3.3 ESTRUCTURA CURRICULAR
PRIMER AÑO
Psicología   Salud Pública I
Total de Horas: 736 horas

PRIMER AÑO
CAMPO DE FORMACION GENERAL

PSICOLOGÍA

        Carga Horaria: 32 horas
Alcances de los contenidos:
SEGUNDO AÑO
SALUD PÚBLICA II - Carga horaria: 2 horas reloj por semana
Prácticas de la carga horaria total
SUJETOS DE LA RECREACIÓN - Carga horaria:
Recreativos - Carga horaria: 4 horas
"""
        self.assertEqual(p.plan_carga_horaria(texto), [("Psicología", 1), ("Salud pública II", 2),
                                                        ("Sujetos de la recreación", 2)])

    def test_plan_estructura_numerada_catamarca(self):
        texto = (
            "4.- Plan de Estudios\n\n        Estructura Curricular:\n\n"
            "                                                                                   Hs.\n"
            "N° ID 1° Año                                                1° Cuat.   2° Cuat.    Catedra\n"
            "1       Fundamentos de la Enfermería                        5          5           160\n"
            "2       Lectura y Escritura Académica                       3                      48\n"
            "        Práctica Hospitalaria en         Fundamentos   de\n"
            "3       Enfermería y Comunitaria                            6          6           192\n"
            "        Horas Semanales                                     36         33\n\n"
            "N° ID 2° Año                                                1° Cuat    2° Cuat.\n"
            "4       Historia de la Enfermería                           3                      48\n"
            "Tecnicatura Superior en Enfermería                                          Pág. 9 de 100\n"
            "        Horas Semanales                                       28             23\n\n"
            "Régimen de correlatividades:\n"
            "N° ID 1° Año                                                Cursado Correlativas\n"
            "5       Otra Cosa                                           Anual       1\n")
        self.assertEqual(p.plan_estructura_numerada(texto), [
            ("Fundamentos de la Enfermería", 1), ("Lectura y Escritura Académica", 1),
            ("Práctica Hospitalaria en Fundamentos de Enfermería y Comunitaria", 1),
            ("Historia de la Enfermería", 2)])
        self.assertEqual(p.plan_estructura_numerada("sin tabla"), [])

    def test_plan_mapa_curricular_numerado_mendoza(self):
        texto = (
            "Año         CFG        CFE\n"
            "            Anuale  Cuatri.  Anuale  Cuatri.  Anuale  Cuatri.  Total\n"
            "1°     1     1     0     0     0     0     02\n"
            "2°     0     1     1     0     1     0     03\n"
            "Total  1     2     1     0     1     0     6\n\n"
            "3.3. Mapa curricular\n"
            "         Campo   N° y Nombre de la UC       Formato  Régimen  Cuatri  Semanal Total\n"
            "                        01- Pensamiento Filosófico     Módulo   C     1ro   5   80\n"
            "                 FG     02-Comprensión y Producción\n"
            "                        de textos académicos\n"
            "                                                       Taller   A     ---   4   128\n"
            "       1°\n"
            "       2°       03-Didáctica                           Módulo   C     1ro   5   80\n"
            "                04-Psicología Educacional\n"
            "                                  Módulo-\n"
            "                                  Seminari   C   2do   5   80\n"
            "                                  o\n"
            "          05-Práctica Profesional\n"
            "     PP                                  Taller  A  ---  6  192\n"
            "                Docente II\n"
            "                    Cant.   Carga\n"
            "         Unidad Curricular\n")
        self.assertEqual(p.plan_mapa_curricular_numerado(texto), [
            ("Pensamiento Filosófico", 1), ("Comprensión y Producción de textos académicos", 1),
            ("Didáctica", 2), ("Psicología Educacional", 2), ("Práctica Profesional Docente II", 2)])
        # Units that are not the ones counted: nothing is read.
        self.assertEqual(p.plan_mapa_curricular_numerado(texto.replace("05-Práctica", "Práctica")), [])
        self.assertEqual(p.plan_mapa_curricular_numerado("sin mapa"), [])

    def test_plan_indice_por_anio_chaco(self):
        texto = (
            "ÍNDICE\n Estructura Curricular   18\n\n1° AÑO\n"
            "Pedagogía...................................................   20\n.\n"
            "Literatura Clásica II……………………………………………………………………..\n"
            "                                                          27\n"
            "Práctica Docente I.........................................   33\n\n"
            "2°AÑO\n"
            "Psicología Educacional.....................................   36\n"
            "Geografía Económica                                    3   63\n\n"
            "                                  6\n"
            "INTRODUCCIÓN\n"
            "Pedagogía...................................................   20\n")
        self.assertEqual(p.plan_indice_por_anio(texto), [
            ("Pedagogía", 1), ("Literatura Clásica II", 1), ("Práctica Docente I", 1),
            ("Psicología Educacional", 2), ("Geografía Económica", 2)])
        self.assertEqual(p.plan_indice_por_anio("sin índice"), [])

    def test_formato_de_unidad_con_titulo_partido_y_practica(self):
        texto = """Primer Año
Pedagogía
Formato: Asignatura
Carga horaria: 3 horas cátedra semanales
\fSegundo Año
Historia Social y Política Argentina
y Latinoamericana
Formato: Asignatura
101
Cuarto Año
Análisis y organización de las instituciones
educativas
Formato: Seminario - taller
Primer Año
Práctica Docente I
Sujetos y Contextos: Aproximación a la Práctica
Educativa
Formato: Seminario-taller
"""
        self.assertEqual(p.plan_formato_de_unidad(texto), [
            ("Pedagogía", 1), ("Historia Social y Política Argentina y Latinoamericana", 2),
            ("Análisis y organización de las instituciones educativas", 4), ("Práctica Docente I", 1)])

    def test_formato_de_unidad_con_renglon_en_blanco_antes_del_formato(self):
        texto = """Segundo Año
Educación física y su didáctica
Formato: Asignatura
                  142
Sujetos de la educación inicial

Formato: Seminario
Carga horaria: 4 hs cátedra semanales
"""
        self.assertEqual(p.plan_formato_de_unidad(texto), [
            ("Educación física y su didáctica", 2), ("Sujetos de la educación inicial", 2)])

    def test_unidades_numeradas_y_titulo_partido_en_dos_lineas(self):
        texto = """PRIMER AÑO
1. Física para Seguridad 1 - Carga horaria: 2 (dos) módulos por semana.
SEGUNDO AÑO
17. Práctica Profesionalizante 2: Intervenciones en el campo profesional - Carga
horaria: 3 (tres) módulos por semana.
TERCER AÑO
18. Comunicación, Tecnología y Sociedad. Carga horaria: 2 (dos) módulos por semana.
"""
        self.assertEqual(p.plan_carga_horaria(texto), [
            ("Física para seguridad 1", 1),
            ("Práctica profesionalizante 2: intervenciones en el campo profesional", 2),
            ("Comunicación, tecnología y sociedad", 3)])

    def test_carga_horaria_en_hs_y_nombres_con_las_tildes_del_documento(self):
        # Psicopedagogía (PBA): headings in capitals without accents, "Carga Horaria: 64 HS", and the
        # practice units named with their axis; the structure tables carry the accents.
        texto = """PRIMER AÑO

PSICOLOGIA DEL DESARROLLO I

                    Carga horaria: 64 Horas

PRACTICA PROFESIONAL II- EJE INTRODUCCION AL DIAGNOSTICO
PSICOPEDAGOGICO

                    Carga horaria: 96 Horas

SEGUNDO AÑO

TALLER DE EVALUACIÓN

                    Carga horaria: 32 Horas

TERCER AÑO

PSICOPATOLOGIA

                    Carga horaria: 64 Horas

CUARTO AÑO

PREVENCION, DIAGNOSTICO Y TRATAMIENTO PSICOPEDAGOGICO

                    Carga Horaria: 96HS

PRACTICA PROFESIONAL IV

                    Carga Horaria: 192 hs.

Psicología del desarrollo I. Diagnóstico y prevención. Psicopatología. Práctica Psicopedagógico
"""
        self.assertEqual(p.plan_carga_horaria_con_tildes(texto), [
            ("Psicología del desarrollo I", 1), ("Práctica Profesional II", 1),
            ("Taller de evaluación", 2), ("Psicopatología", 3),
            ("Prevención, diagnóstico y tratamiento psicopedagógico", 4), ("Práctica Profesional IV", 4)])

    def test_rotulo_de_seccion_y_perfil_docente_no_son_del_titulo(self):
        # Trabajo Social (PBA): the unit that opens a section has its label, and the previous unit's profile, above it.
        texto = """PRIMER AÑO

DERECHO

                    Carga horaria: 64 horas

Perfil Docente:
Abogado
ESPACIO DE LA FORMACIÓN ESPECÍFICA
TRABAJO SOCIAL I
                    Carga horaria: 96 horas
"""
        self.assertEqual(p.plan_carga_horaria(texto), [("Derecho", 1), ("Trabajo social I", 1)])

    def test_unidad_en_mayusculas_partida_antes_o_dentro_del_titulo(self):
        texto = """PRIMER AÑO
SUJETOS DE LA RECREACIÓN - Carga horaria: 2 horas reloj por semana
SEGUNDO AÑO
EDUCACIÓN AMBIENTAL - Carga horaria: 2 horas reloj por semana.
PRÁCTICAS PROFESIONALIZANTES II: Planificación de Proyectos Recreativos - Carga
horaria: 4 horas reloj por semana.
TERCER AÑO
PRÁCTICAS PROFESIONALIZANTES III: Diseño e Implementación de Proyectos
Recreativos - Carga horaria: 4 horas reloj por semana
"""
        self.assertEqual(p.plan_carga_horaria(texto), [
            ("Sujetos de la recreación", 1),
            ("Educación ambiental", 2),
            ("Prácticas profesionalizantes II: planificación de proyectos recreativos", 2),
            ("Prácticas profesionalizantes III: diseño e implementación de proyectos recreativos", 3)])

    def test_anios_1er_2do_y_edi_generico(self):
        texto = """Carga horaria: 1952 Horas
1ER AÑO
1. Inglés 1

                                   Carga horaria: 64 horas
2DO AÑO
9. Inglés 2 (aplicado)

                                   Carga horaria: 64 horas
TERCER AÑO
21. EDI

                                   Carga horaria: 64 horas
22. Prácticas Profesionales 3

                                   Carga horaria: 288 horas
"""
        self.assertEqual(p.plan_carga_horaria(texto), [
            ("Inglés 1", 1), ("Inglés 2 (aplicado)", 2), ("Prácticas Profesionales 3", 3)])

    def test_unidad_numerada_sin_dos_puntos(self):
        texto = """Primer año
1. Derecho - Carga horaria: 2 (dos) módulos por semana
Segundo año
12. Derecho Laboral – Carga horaria 2 (dos) módulos por semana
La carga horaria total de la Tecnicatura es de 1824 horas
"""
        self.assertEqual(p.plan_carga_horaria(texto), [("Derecho", 1), ("Derecho laboral", 2)])

    def test_unidad_numerada_con_carga_mal_escrita(self):
        texto = """PRIMER AÑO
12. PRÁCTICAS PROFESIONALIZANTES 1 - Carga horaria: 3 (módulos) por semana
SEGUNDO AÑO
13. BIOÉTICA - Carla horaria: 2 (dos) módulos por semana
"""
        self.assertEqual(p.plan_carga_horaria(texto, solo_numeradas=True),
                         [("Prácticas profesionalizantes 1", 1), ("Bioética", 2)])

    def test_solo_numeradas_deja_los_trayectos(self):
        texto = """PRIMER AÑO
Integrado por la unidad curricular SALUD PÚBLICA 1 -
Carga Horaria: 64 horas reloj anuales.
1. Salud Pública 1 - Carga horaria: 2 (dos) módulos por semana
SEGUNDO AÑO
RADIODIAGNÓSTICO - Carga Horaria: 96 horas reloj anuales.
2. Tecnologías Radiográficas - Carga horaria: 3 (tres) módulos por semana
"""
        self.assertEqual(p.plan_carga_horaria(texto, solo_numeradas=True),
                         [("Salud pública 1", 1), ("Tecnologías radiográficas", 2)])
        self.assertIn(("Radiodiagnóstico", 2), p.plan_carga_horaria(texto))


class PlanUcasalCorrelatividades(unittest.TestCase):
    def test_nombres_partidos_en_varias_lineas_y_correlativas_a_la_derecha(self):
        texto = """                    PLAN DE ESTUDIO Y CORRELATIVIDADES DETALLADAS
     MATERIAS                  CR.    SEMESTRE            CORRELATIVAS PARA CURSAR
 1° Año
08 0100 DIDÁCTICA GENERAL        4    0 Anual
08 0540 SUJETO DEL               4    0 Anual
        APRENDIZAJE
08 1490 PRÁCTICA I:              4    0 Anual
        CONTEXTO,
        COMUNIDAD Y
        ESCUELA
 2° Año
07 1580 PSICOLOGÍA DEL           3    0 Anual                                             Aprob      07 0590   PSICOLOGÍA EDUCAC.
        DESARROLLO INFANTIL                                                               .
08 1495 PRÁCTICA II:             4    0 Anual    Reg.      08 1490   PRACT.I CONT.COM.ESC Aprob      08 0100   DIDACT.GRAL.
        CURRICULUM
08 9999 PSICOLOGÍA EDUC.         3    0 Anual
"""
        # (The accent of "Currículum" comes from a data file only some machines have.)
        leidas = [(n.replace("Currículum", "Curriculum"), a) for n, a in p.plan_ucasal(texto)]
        self.assertEqual(leidas, [
            ("Didáctica General", 1), ("Sujeto del Aprendizaje", 1),
            ("Práctica I: Contexto, Comunidad y Escuela", 1),
            ("Psicología del Desarrollo Infantil", 2), ("Práctica II: Curriculum", 2)])

    def test_nombre_cortado_tras_un_conector_sigue_en_la_linea_que_empieza_con_un_numero(self):
        texto = """                    PLAN DE ESTUDIO Y CORRELATIVIDADES DETALLADAS
 1° Año
08 0100 DIDÁCTICA GENERAL        4    0 Anual
 2° Año
08 0200 DIDÁCTICA ESPECIAL       4    0 Anual
 3° Año
08 2040 PRÁCTICA III:            7    0 Anual
        PRÁCTICA DE LA
        ENSEÑANZA EN EL
        JARDÍN MATERNAL, 2 Y
        3 AÑO
"""
        self.assertEqual(p.plan_ucasal(texto), [
            ("Didáctica General", 1), ("Didáctica Especial", 2),
            ("Práctica III: Práctica de la Enseñanza en el Jardín Maternal, 2 y 3 Año", 3)])


class PlanFazUnt(unittest.TestCase):
    _HTML = """<div>Primer Año</div><div>primer cuatrimestre</div>
    <p>(201) Matemática</p><p>(202) Botánica</p>
    <p>Segundo Año</p><p>(207) Físico Química</p><p>Correlativas Regulares:</p><p>(202) Botánica; (201) Matemática</p>
    <p>(--) Electiva 1</p><p>(209) Optativa 2</p>
    <p>(210) Ecología General (207) Físico Química</p>"""

    def test_las_correlativas_no_son_materias(self):
        self.assertEqual(p.plan_faz_unt(self._HTML), [
            ("Matemática", 1), ("Botánica", 1), ("Físico Química", 2), ("Ecología General", 2)])

    def test_las_orientaciones_no_son_del_plan(self):
        html = self._HTML + "<p>4) Orientaciones - Orientación Salud Pública</p><p>(855) Administración Sanitaria</p>"
        self.assertEqual(len(p.plan_faz_unt(html)), 4)

    def test_una_pagina_con_dos_planes_no_se_lee(self):
        self.assertEqual(p.plan_faz_unt("<p>Plan 2003</p><p>Plan de Estudio 2024</p>" + self._HTML), [])


class PlanFacetModulosUntTest(unittest.TestCase):
    _HTML = ("<table><tr><td>AÑO</td><td>MÓDULO</td><td>ASIGNATURA</td><td>HORAS</td></tr>"
             "<tr><td rowspan='5'>1°</td><td rowspan='2'>I</td><td>Cálculo I</td><td>96</td></tr>"
             "<tr><td>Física I</td><td>96</td></tr>"
             "<tr><td rowspan='3'>II</td><td>Cálculo II</td><td>80</td></tr>"
             "<tr><td>Informática</td><td>64</td></tr>"
             "<tr><td>Física II</td><td>96</td></tr>"
             "<tr><td rowspan='2'>2°</td><td rowspan='2'>III</td><td>Cálculo III</td><td>96</td></tr>"
             "<tr><td>Programación I</td><td>96</td></tr></table>")

    def test_el_anio_y_el_modulo_ocupan_varias_filas(self):
        self.assertEqual(p.plan_facet_modulos_unt(self._HTML),
                         [("Cálculo I", 1), ("Física I", 1), ("Cálculo II", 1), ("Informática", 1),
                          ("Física II", 1), ("Cálculo III", 2), ("Programación I", 2)])

    def test_el_anio_en_cifras_romanas(self):
        html = ("<table><tr><td>I</td><td>I</td><td>Cálculo I</td><td>6</td></tr>"
                "<tr><td>II</td><td>8</td><td>III</td><td>Cálculo III</td><td>6</td></tr></table>")
        self.assertEqual(p.plan_facet_modulos_unt(html), [("Cálculo I", 1), ("Cálculo III", 2)])


class PlanFacetUntTest(unittest.TestCase):
    @staticmethod
    def _tabla(encabezado, *filas):
        celdas = "".join(f"<tr><td>{n}</td><td>6</td><td>96</td></tr>" for n in filas)
        return f"<table><tr><td><strong>{encabezado}</strong></td><td>Horas</td><td>Total</td></tr>{celdas}</table>"

    def test_una_tabla_por_cuatrimestre(self):
        html = (self._tabla("Primer año<p>Primer Cuatrimestre</p>", "Cálculo I", "Física I", "Total Cuatrimestre")
                + self._tabla("Segundo año<p>Segundo Cuatrimestre</p>", "Cálculo III"))
        self.assertEqual(p.plan_facet_unt(html), [("Cálculo I", 1), ("Física I", 1), ("Cálculo III", 2)])

    def test_las_tablas_sin_anio_no_son_materias(self):
        html = self._tabla("Exigencias adicionales", "Proyecto Final") + self._tabla("Primer año", "Cálculo I")
        self.assertEqual(p.plan_facet_unt(html), [("Cálculo I", 1)])


class PlanFbaUnlpHuecos(unittest.TestCase):
    def test_electives_slots_are_left_out_and_lowercase_name_is_kept(self):
        html = ("<body><p>Primer año</p><p>Piano I</p><p>Asignatura optable</p>"
                "<p>Asignatura a elección</p><p>Segundo año</p><p>pasantía</p></body>")
        self.assertEqual(p._plan_fba_unlp(html), [("Piano I", 1), ("Pasantía", 2)])


class PlanIngUnlpam(unittest.TestCase):
    def test_lee_anios_y_deja_las_actividades_sin_anio(self):
        fila = '<tr><td><a href="javascript:sendData(\'x\',\'n\')">%s</a></td><td>90</td><td><ul></ul></td></tr>'
        html = ("<table><tr><th>Nombre</th></tr>"
                '<tr><th class="table-danger">Primer Año</th></tr><tr><th class="table-info">Primer Cuatrimestre</th></tr>'
                + fila % "Álgebra" + fila % "Física I"
                + '<tr><th class="table-danger">Segundo Año</th></tr>' + fila % "Estabilidad I"
                + '<tr><th>Actividades</th></tr><tr><td>Inglés I</td><td>70</td></tr></table>')
        self.assertEqual(p.plan_ing_unlpam(html), [("Álgebra", 1), ("Física I", 1), ("Estabilidad I", 2)])

    def test_un_plan_sin_primer_anio_no_es_el_plan(self):
        html = ('<table><tr><th class="table-danger">Segundo Año</th></tr>'
                '<tr><td><a href="#">Estabilidad I</a></td><td>80</td></tr></table>')
        self.assertEqual(p.plan_ing_unlpam(html), [])


class PlanVetUnlpam(unittest.TestCase):
    def test_lee_los_anios_y_corta_en_las_orientaciones(self):
        html = ("<div><p>Primer Año</p><p>Primer Cuatrimestre</p><p>Biología general</p><p>Dra. A B</p><p>Ver programa</p>"
                "<p>Anuales</p><p>Física biológica</p><p>Dr. C D</p>"
                "<p>Segundo Año</p><p>Segundo Cuatrimestre</p><p>Bioestadística</p><p>Ing. E F</p>"
                "<p>Orientación en Producción Animal (Obligatorio)</p><p>Director/a: X</p>"
                "<p>Segundo Cuatrimestre</p><p>Organización profesional</p><p>Mg. G H</p></div>")
        self.assertEqual(p.plan_vet_unlpam(html), [("Biología general", 1), ("Física biológica", 1), ("Bioestadística", 2)])

    def test_sin_primer_anio_no_es_el_plan(self):
        self.assertEqual(p.plan_vet_unlpam("<p>Segundo Año</p><p>Anuales</p><p>Fisiología</p>"), [])


class PlanEnteroConLetraDeMateria(unittest.TestCase):
    def test_la_letra_de_una_materia_partida_no_es_un_corte(self):
        from rumbo_scraper.database.planes_documentos import _parece_el_plan_entero
        materias = [("Análisis Matemático I - a", 1)] + [(f"Materia {n}", 1 + n // 3) for n in range(3, 24)]
        materias = [(m, min(a, 4)) for m, a in materias]
        self.assertTrue(_parece_el_plan_entero("Ingeniería en Sistemas", materias, 5))


class PlanUcseNombreEnDosRenglones(unittest.TestCase):
    TEXTO = (
        "PLAN DE ESTUDIOS                          ALCANCES DEL TÍTULO\n\n"
        "Primer año                                El Técnico está habilitado para:\n"
        "£ Semiótica\n"
        "£ antropología filosófica y cultural\n"
        "Segundo año\n"
        "£ Pensamiento político, económico\n"
        "y social contemporáneo\n"
        "£ Radio\n"
    )

    def test_el_nombre_que_sigue_en_el_margen_se_une_y_se_abre_con_mayuscula(self):
        self.assertEqual(p.plan_ucse(self.TEXTO), [
            ("Semiótica", 1), ("Antropología filosófica y cultural", 1),
            ("Pensamiento político, económico y social contemporáneo", 2), ("Radio", 2)])


class PlanTablasPdfPorAnio(unittest.TestCase):
    def test_el_lector_del_pdf_no_se_pisa_con_el_de_paginas(self):
        # Both read "tables per year"; the PDF's takes a path, the page's an
        # HTML text. A later definition of the same name once hid the PDF's
        # (Santiago del Estero's designs read 0 units).
        self.assertTrue(getattr(p.plan_tablas_pdf_por_anio, "ruta", False))
        self.assertFalse(getattr(p.plan_tablas_por_anio, "ruta", False))


class PlanCodigoYAnio(unittest.TestCase):
    TEXTO = """                                  Primer Año
01.01   Introducción a la Arquitectura          ANUAL.                  9          30              270            27
01.05   Matemáticas I                           CUAT.                 2,5          16               40             4
                                                                     22,5                          680            68

                      Segundo año
02.07   Análisis Proyectual I                   ANUAL.                 9           30              270            27
02.11   Geometría Descriptiva                   ANUAL.                 3           30               90             9
Carga horaria de asignaturas obligatorias Ciclo Básico              2190          219
V.3.3. Ciclo Superior
                    Cuarto año
4.19    Proyecto Arquitectónico I             ANUAL.                   9            30               270            27
                    Sexto año
06.30 Idioma Moderno
V.3.5. Áreas de Conocimientos
07.01   Esto ya no es del plan                 ANUAL.                   9            30               270            27
"""

    def test_filas_numeradas_por_anio_hasta_las_areas(self):
        self.assertEqual(p.plan_codigo_y_anio(self.TEXTO), [
            ("Introducción a la Arquitectura", 1), ("Matemáticas I", 1),
            ("Análisis Proyectual I", 2), ("Geometría Descriptiva", 2),
            ("Proyecto Arquitectónico I", 4), ("Idioma Moderno", 6)])

    def test_un_codigo_de_otro_anio_no_deja_leer_el_plan(self):
        self.assertEqual(p.plan_codigo_y_anio("Primer Año\n02.07   Análisis Proyectual I   ANUAL.   9\n"), [])

    def test_sin_encabezado_de_anio_no_hay_filas(self):
        self.assertEqual(p.plan_codigo_y_anio("01.01   Introducción a la Arquitectura   ANUAL.   9\n"), [])

    def test_el_lector_vuelve_al_general_si_no_reconoce_el_formato(self):
        self.assertTrue(getattr(p.plan_codigo_y_anio, "respaldo", False))


class PlanMallaPorAnio(unittest.TestCase):
    def test_un_encabezado_por_anio_y_un_parrafo_por_materia(self):
        html = """<div class="fusion-column-wrapper"><div class="fusion-text-3"><h2><span>1° Año</span></h2></div>
        <div class="fusion-text-4"><p><a href="x.pdf">Lingüística</a></p><p>Eufonía</p></div></div>
        <div class="fusion-column-wrapper"><div class="fusion-text-5"><h2><span>2° Año</span></h2></div>
        <div class="fusion-text-6"><p>Fonación I</p></div></div>"""
        self.assertEqual(p.plan_malla_por_anio(html), [("Lingüística", 1), ("Eufonía", 1), ("Fonación I", 2)])

    def test_una_optativa_sin_nombre_no_deja_leer_el_plan(self):
        html = """<div class="fusion-column-wrapper"><div class="fusion-text-3"><h2>1° Año</h2></div>
        <div class="fusion-text-4"><p>Eufonía</p></div></div>
        <div class="fusion-column-wrapper"><div class="fusion-text-5"><h2>2° Año</h2></div>
        <div class="fusion-text-6"><p>Optativa</p><p>Fonación I</p></div></div>"""
        self.assertEqual(p.plan_malla_por_anio(html), [])

    def test_sin_primer_anio_no_es_el_plan(self):
        html = """<div class="fusion-column-wrapper"><div class="fusion-text-5"><h2>2° Año</h2></div>
        <div class="fusion-text-6"><p>Fonación I</p></div></div>"""
        self.assertEqual(p.plan_malla_por_anio(html), [])


class PlanParrafoPorAnio(unittest.TestCase):
    CABECERA = '<h2 class="titulo-carrera"><a href="/licenciaturatrabajosocial">trabajo social</a></h2>'

    def pagina(self, cuerpo, cabecera=CABECERA):
        return f'<div class="field-name-body"><div class="field-item">{cabecera}{cuerpo}</div></div>'

    def test_un_parrafo_por_anio_con_su_cuatrimestre_y_anuales(self):
        html = self.pagina("""<p><span>Primer año</span><br /><em>Primer cuatrimestre</em><br />
        Introducción al Trabajo Social<br />(<b>Son 2 asignaturas</b>)</p>
        <p><em>Segundo cuatrimestre</em><br />Concepciones Filosóficas<br /><strong><em>Materias anuales</em></strong><br />
        Desarrollo Económico - Social</p>
        <p><span>Segundo año</span><br />Teoría Social Contemporánea</p>""")
        self.assertEqual(p.plan_parrafo_por_anio(html), [("Introducción al Trabajo Social", 1), ("Concepciones Filosóficas", 1),
                                                          ("Desarrollo Económico - Social", 1), ("Teoría Social Contemporánea", 2)])

    def test_una_materia_partida_en_dos_lineas_es_una_sola(self):
        html = self.pagina("""<p><span>Primer año</span><br />Seminario de Sistematización y<br />Redacción de tesina</p>
        <p><span>Segundo año</span><br />Teoría Social Contemporánea</p>""")
        self.assertEqual(p.plan_parrafo_por_anio(html), [("Seminario de Sistematización y Redacción de tesina", 1),
                                                          ("Teoría Social Contemporánea", 2)])

    def test_las_casillas_que_pueden_cursarse_toda_la_carrera_no_dejan_leer_el_plan(self):
        html = self.pagina("""<p><span>Primer año</span><br />Concepciones Filosóficas</p>
        <p><strong><em>Materias que pueden cursarse durante toda la carrera</em></strong><br />
        Computación, Idioma, Cursos Libres (I y II),<br />Seminarios Optativos (I y II).</p>""")
        self.assertEqual(p.plan_parrafo_por_anio(html), [])

    def test_otra_carrera_de_la_facultad_no_se_lee(self):
        html = self.pagina("""<p><span>Primer año</span><br />Sociología General</p>""",
                           cabecera='<h2 class="titulo-carrera">sociologia</h2>')
        self.assertEqual(p.plan_parrafo_por_anio(html), [])

    def test_sin_primer_anio_no_es_el_plan(self):
        html = self.pagina("""<p><span>Segundo año</span><br />Teoría Social Contemporánea</p>""")
        self.assertEqual(p.plan_parrafo_por_anio(html), [])


class PlanUnrafPorCuatrimestre(unittest.TestCase):
    def test_un_encabezado_por_cuatrimestre_dos_por_anio(self):
        html = """<html><body><nav>PLAN DE ESTUDIO</nav><article>
        <h3>PLAN DE ESTUDIO</h3>
        <p>PRIMER CUATRIMESTRE</p><p>Lectura y Escritura académica</p><p>Inglés I</p>
        <p>SEGUNDO CUATRIMESTRE</p><p>Química Orgánica</p>
        <p>3º Cuatrimestre</p><p>Microeconomía</p>
        <p>Artículo anterior: Tecnicatura en Mecatrónica</p>
        </article></body></html>"""
        self.assertEqual(p.plan_unraf_por_cuatrimestre(html), [
            ("Lectura y Escritura académica", 1), ("Inglés I", 1), ("Química Orgánica", 1),
            ("Microeconomía", 2)])

    def test_una_electiva_sin_nombre_deja_el_plan_sin_leer(self):
        html = """<h3>PLAN DE ESTUDIO</h3><p>PRIMER CUATRIMESTRE</p><p>Inglés I</p>
        <p>SEGUNDO CUATRIMESTRE</p><p>Electiva 1</p><p>Lógica</p>"""
        self.assertEqual(p.plan_unraf_por_cuatrimestre(html), [])

    def test_unidad_curricular_electiva_tampoco_se_lee(self):
        html = """<h3>Plan de estudios</h3><p>1º Cuatrimestre</p><p>Inglés I</p>
        <p>2º Cuatrimestre</p><p>Unidad curricular electiva I</p>"""
        self.assertEqual(p.plan_unraf_por_cuatrimestre(html), [])

    def test_cuatrimestres_fuera_de_orden_no_son_el_plan(self):
        html = """<h3>PLAN DE ESTUDIO</h3><p>PRIMER CUATRIMESTRE</p><p>Inglés I</p>
        <p>TERCER CUATRIMESTRE</p><p>Lógica</p>"""
        self.assertEqual(p.plan_unraf_por_cuatrimestre(html), [])

    def test_una_pagina_por_anios_no_se_lee(self):
        html = """<h3>Plan de estudios</h3><p>Ciclo de Formación General: orientado a la nivelación.</p>
        <p>Primer año</p><p>Análisis Matemático</p>"""
        self.assertEqual(p.plan_unraf_por_cuatrimestre(html), [])


class PlanUdePorCuatrimestre(unittest.TestCase):
    def test_el_requisito_del_final_no_es_una_materia(self):
        texto = "\n".join([
            "  PLAN DE ESTUDIO",
            "  1· CUATRIMESTRE" + " " * 26 + "2· CUATRIMESTRE",
            "1  Pedagogía".ljust(43) + "Planeamiento Integral de la Educación",
            "   Didáctica".ljust(43) + "Didáctica de Nivel Superior",
            "2  Evaluación Educativa",
            "    REQUISITO",
            "    › Título de grado universitario legalizado.",
            "Título de Grado",
            "Profesor Universitario // 1 y ½ año",
        ])
        self.assertEqual(p.plan_ude(texto), [
            ("Pedagogía", 1), ("Planeamiento Integral de la Educación", 1),
            ("Didáctica", 1), ("Didáctica de Nivel Superior", 1), ("Evaluación Educativa", 2)])


class PlanCordobaFilas(unittest.TestCase):
    def test_la_linea_sobre_un_nombre_que_sigue_en_minuscula_es_de_esa_fila(self):
        from rumbo_scraper.parsers import planes_sitios as p

        texto = "\n".join([
            "PROFESORADO DE EDUCACIÓN SECUNDARIA EN FÍSICA: 1º AÑO",
            "CAMPOS DE LA FORMACIÓN                  Cátedra    Cátedra",
            "                                 CAMPO DE LA FORMACIÓN GENERAL",
            "Pedagogía                                 4         128              0                4            Asignatura",
            "                                                                                                     anual",
            "Problemáticas Socioantropológicas",
            "en Educación                              3         96               1                4             Seminario",
            "                                                                                                     anual",
            "Total: 2 Unidades Curriculares            7         224              1                8"])
        self.assertEqual(p.plan_cordoba("FÍSICA", texto),
                         [("Pedagogía", 1), ("Problemáticas Socioantropológicas en Educación", 1)])

    def test_el_encabezado_con_la_errata_de_un_anio_se_lee(self):
        from rumbo_scraper.parsers import planes_sitios as p

        texto = "\n".join([
            "PROFESORADO DE EDUCACIÓNSECUNDARIA EN FÍSICA: 1º AÑO",
            "Pedagogía                                 4         128              0                4            Asignatura",
            "Total: 1 Unidades Curriculares            4         128              0                4"])
        self.assertEqual(p.plan_cordoba("FÍSICA", texto), [("Pedagogía", 1)])
