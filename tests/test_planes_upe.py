import re
import unittest

from rumbo_scraper.parsers.planes_sitios import plan_upe_de


def _palabra(x, y, texto, x2=None, y2=None):
    return f'<word xMin="{x}" yMin="{y}" xMax="{x2 or x + 6 * len(texto)}" yMax="{y2 or y + 10}">{texto}</word>'


class PlanUpe(unittest.TestCase):
    def test_nombres_partidos_y_cuatrimestres_entre_reglas(self):
        palabras = [
            _palabra(157, 204, "Asignatura"), _palabra(253, 204, "Horaria"),
            # The terms' labels turned on their side: "Cuatrimestre" above its "1°".
            _palabra(97, 240, "Cuatrimestre", 109, 290), _palabra(97, 292, "1°", 109, 300),
            _palabra(97, 340, "Cuatrimestre", 109, 380), _palabra(97, 382, "2°", 109, 390),
            _palabra(97, 405, "Cuatrimestre", 109, 445), _palabra(97, 447, "3°", 109, 455),
            _palabra(126, 249, "1"), _palabra(142, 239, "Introducción"), _palabra(142, 249, "al"),
            _palabra(160, 249, "Campo"), _palabra(142, 259, "Profesional"), _palabra(265, 249, "32"),
            _palabra(126, 290, "2"), _palabra(142, 290, "Gestión"), _palabra(190, 290, "Logística"),
            _palabra(240, 290, "l"), _palabra(265, 290, "64"),
            _palabra(126, 345, "3"), _palabra(142, 340, "Fundamentos"), _palabra(142, 350, "de"),
            _palabra(160, 350, "Economía"), _palabra(265, 345, "64"),
            _palabra(123, 400, "4"), _palabra(142, 400, "Matemática"), _palabra(265, 400, "64"),
        ]
        cajas = "<page>" + "".join(palabras) + "</page>"
        # The rules: the second term's cell holds row 3 alone, though its label
        # reaches nearer row 4; the rows' own rules stop short of the labels' column.
        reglas = {0: [(235, 38, 559), (330, 93, 559), (310, 117, 559), (395, 93, 559), (470, 38, 559)]}
        self.assertEqual(plan_upe_de(cajas, reglas), [
            ("Introducción al Campo Profesional", 1), ("Gestión Logística I", 1),
            ("Fundamentos de Economía", 1), ("Matemática", 2)])

    def test_sin_las_reglas_de_un_rotulo_no_lee(self):
        cajas = ("<page>" + _palabra(157, 204, "Asignatura") + _palabra(253, 204, "Horaria")
                 + _palabra(97, 240, "1°") + _palabra(110, 240, "Cuatrimestre")
                 + _palabra(126, 249, "1") + _palabra(142, 249, "Matemática") + "</page>")
        self.assertEqual(plan_upe_de(cajas, {0: []}), [])



class PlanUmendozaPagina(unittest.TestCase):
    def test_pestania_del_plan(self):
        from rumbo_scraper.parsers.planes_sitios import plan_umendoza_pagina

        html = """<div class="fl-tabs-panel-content"><p>Presentación de la carrera</p></div>
<div class="fl-tabs-panel-content"><h2>Plan de estudios</h2><p><em>(s) = semestral.</em></p>
<h3>1er Año</h3><p>Derecho Romano (s)<br/>Introducción al Derecho (s) (p)</p>
<h3><strong>2do Año</strong></h3><p><strong>Ciclo de Instrumentación</strong><br/>Derecho Civil – Parte General (a)</p>
<h3>CONDICIÓN FINAL DE EGRESO</h3><p>Trabajo Final de Investigación (a)</p></div>"""
        self.assertEqual(plan_umendoza_pagina(html), [
            ("Derecho Romano", 1), ("Introducción al Derecho", 1), ("Derecho Civil – Parte General", 2)])

    def test_anios_que_son_semestres(self):
        from rumbo_scraper.parsers.planes_sitios import plan_umendoza_pagina

        html = """<div class="fl-tabs-panel-content"><h2>Plan de estudio</h2><p>(S) = materia con régimen de dictado semestral.</p>
<h4>PRIMER AÑO</h4><p>Sujeto del Aprendizaje I (S1)<br/>Currículum I (S1)</p>
<h4>SEGUNDO AÑO</h4><p>Currículum II (S2)</p>
<h4>TERCER AÑO</h4><p>Residencia e Investigación (S3)<br/>Optativa (S3)</p>
<h4>Optativas</h4><p>Evaluación de los Aprendizajes</p><h4>Requisito de ingreso al Profesorado</h4></div>"""
        self.assertEqual(plan_umendoza_pagina(html), [
            ("Sujeto del Aprendizaje I", 1), ("Currículum I", 1), ("Currículum II", 1), ("Residencia e Investigación", 2)])


class PlanFhuUnse(unittest.TestCase):
    def test_modulos_y_numeros_fuera(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fhu_unse

        html = """<div><p>1º AÑO</p><p>1º MODULO</p><p>12 - Anatomía General</p><p>Contabilidad I</p>
<p>Salud Colectiva</p><p>Fisiología Humana</p>
<p>2º AÑO</p><p>3º MODULO</p><p>13 -Neonatología 1</p><p>Farmacología General</p><p>Psicología Social</p>
<p>Inglés Técnico</p><p>Epidemiología</p><p>Bioética</p><p>Estadística</p></div>"""
        self.assertEqual(plan_fhu_unse(html), [
            ("Anatomía General", 1), ("Contabilidad I", 1), ("Salud Colectiva", 1), ("Fisiología Humana", 1),
            ("Neonatología 1", 2), ("Farmacología General", 2), ("Psicología Social", 2), ("Inglés Técnico", 2),
            ("Epidemiología", 2), ("Bioética", 2), ("Estadística", 2)])

    def test_nombres_pegados_no_se_leen(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fhu_unse

        html = "<div><p>Primer Año</p><p>Macroeconomía</p><p>Finanzas PúblicasIngl</p><p>Segundo Año</p><p>Impuestos I</p></div>"
        self.assertEqual(plan_fhu_unse(html), [])


class PlanAgroUba(unittest.TestCase):
    TEXTO = """                    PLAN DE ESTUDIOS DE LA LICENCIATURA
                                   Primer Año (CBC)
            Primer cuatrimestre                                    Segundo cuatrimestre
Matemática (9)                                          Biología (6)
   Cod 5. Química (6) CBC
                            Ciclo Profesional – Segundo Año
Química Aplicada (6)                                    Bioquímica Aplicada (4)
*CBC                                                    *Biomoléculas (regular para cursar)
Requisitos exigidos a los estudiantes para obtener el título:
Cumplir con Asignaturas Optativas (10)
"""

    def test_dos_columnas_por_anio(self):
        from rumbo_scraper.parsers.planes_sitios import plan_agro_uba

        self.assertEqual(plan_agro_uba(self.TEXTO), [
            ("Matemática", 1), ("Biología", 1), ("Química", 1), ("Química Aplicada", 2), ("Bioquímica Aplicada", 2)])

    def test_nombre_partido_no_se_lee(self):
        from rumbo_scraper.parsers.planes_sitios import plan_agro_uba

        texto = self.TEXTO.replace("Química Aplicada (6)", "Taller de Práctica II: Interacción con la realidad\n(2)")
        self.assertEqual(plan_agro_uba(texto), [])


class PlanAgrariasUnca(unittest.TestCase):
    def test_la_ventana_de_la_carrera(self):
        from rumbo_scraper.parsers.planes_sitios import plan_agrarias_unca

        html = """<div><h3>Ingeniería de Paisajes</h3><p>Mas Información</p><h4>Ingeniería de Paisajes</h4><p>×</p>
<p>Grilla de Materias</p><p>Primer Año</p><ul><li>Biología (1c)</li><li>Física (2c)</li></ul>
<p>Segundo Año</p><ul><li>Suelo (anual)</li></ul><a>Plan de Estudio 2025</a>
<h4>Ingeniería Agronómica​</h4><p>×</p><p>Primer Año</p><ul><li>Botánica Morfológica (1c)</li></ul></div>"""
        self.assertEqual(plan_agrarias_unca(html, "Ingeniería de Paisajes"),
                         [("Biología", 1), ("Física", 1), ("Suelo", 2)])
        self.assertEqual(plan_agrarias_unca(html, "Ingeniería Agronómica"), [("Botánica Morfológica", 1)])
        self.assertEqual(plan_agrarias_unca(html, "Ingeniería en Alimentos"), [])


class PlanFiloUnt(unittest.TestCase):
    HTML = """<div><div>1° y 2° año · iguales en los dos títulos</div>
<div><div><div><div>1°</div><div>AÑO</div></div><div>Lógica</div><div>Ética</div></div></div>
<details><summary><div><div>Profesorado en Filosofía</div><div>Carga horaria total: 3000 h</div></div><div>+</div></summary>
<p><span><span><span><span>2°</span><span>Año</span></span><span>Didáctica</span></span></span></p></details>
<details><summary><div><div>Licenciatura en Filosofía (Plan 2018)</div><div>3 materias</div></div></summary>
<div><div><div><div>2°</div><div>AÑO</div></div><div><div>Metafísica</div></div></div></div></details>
<details><summary><div><div>Licenciatura en Francés · Orientación Literatura</div></div></summary></details></div>"""

    def test_el_plan_de_cada_titulo(self):
        from rumbo_scraper.parsers.planes_sitios import plan_filo_unt_pagina as plan_filo_unt

        self.assertEqual(plan_filo_unt(self.HTML, "Profesorado de Filosofía"),
                         [("Lógica", 1), ("Ética", 1), ("Didáctica", 2)])
        # Its heading says 3 subjects, its column has 1.
        self.assertEqual(plan_filo_unt(self.HTML, "Licenciatura en Filosofía"), [])
        self.assertEqual(plan_filo_unt(self.HTML, "Licenciatura en Francés"), [])


class PlanUdc(unittest.TestCase):
    def test_la_parte_de_cada_carrera(self):
        from rumbo_scraper.parsers.planes_sitios import plan_udc

        def anio(titulo, contenido):
            return (f'<div class="elementor-toggle-item"><div class="elementor-tab-title"><a>{titulo}</a></div>'
                    f'<div class="elementor-tab-content">{contenido}</div></div>')
        html = (anio("PNU", "<ul><li>Matemáticas</li></ul>")
                + anio("1er Año", "<ul><li>Programación 1</li><li>Trabajo final (<strong>sólo para la Tecnicatura</strong>)</li>"
                       "<li>Taller de Inglés I – 1er. cuatrimestre</li></ul>")
                + anio("2do Año", "<p>*Las siguientes materias son exclusivas de la Licenciatura*</p><ul><li>Tesis</li></ul>"))
        self.assertEqual(plan_udc(html, "Tecnicatura Universitaria en Redes"),
                         [("Programación 1", 1), ("Trabajo final", 1), ("Taller de Inglés I", 1)])
        self.assertEqual(plan_udc(html, "Licenciatura en Redes"),
                         [("Programación 1", 1), ("Taller de Inglés I", 1), ("Tesis", 2)])

    def test_otras_marcas(self):
        from rumbo_scraper.parsers.planes_sitios import plan_udc

        html = ('<div class="elementor-toggle-item"><div class="elementor-tab-title"><a>1er Año</a></div>'
                '<div class="elementor-tab-content"><p>Primer cuatrimestre</p><ul><li>Ecología</li>'
                '<li>Taller de Mecánica (solo Tecnicatura)</li></ul><p>Segundo cuatrimestre Tecnicatura Universitaria</p>'
                '<ul><li>Trabajo Final</li></ul><p>Segundo cuatrimestre Licenciatura</p><ul><li>Microeconomía</li></ul></div></div>'
                '<div class="elementor-toggle-item"><div class="elementor-tab-title"><a>2do Año</a></div>'
                '<div class="elementor-tab-content"><p>*solo Licenciatura*</p><p>Tesina – anual.</p></div></div>')
        self.assertEqual(plan_udc(html, "Tecnicatura Universitaria en Guardaparque"),
                         [("Ecología", 1), ("Taller de Mecánica", 1), ("Trabajo Final", 1)])
        self.assertEqual(plan_udc(html, "Licenciatura en Áreas Naturales"),
                         [("Ecología", 1), ("Microeconomía", 1), ("Tesina", 2)])


class PlanUnrn(unittest.TestCase):
    def test_ficha_con_nombres_partidos(self):
        from rumbo_scraper.parsers.planes_sitios import plan_unrn

        texto = """                                           PLAN DE ESTUDIOS
Código    Nº de   Asignatura                        Hs.
                                     PRIMER AÑO
                               PRIMER CUATRIMESTRE
T0001     1       Razonamiento y Resolución de Problemas                  4         64          -
T0002     2       Introducción a la Lectura y Escritura
                                                                          4         64          -
                  Académica
                                    SEGUNDO AÑO
                  Solución de controversias y Derecho internacional
VR328     3                                                              4         64          12
                  aplicado
                                             Subtotal Segundo Año:       48          640
TITULO: LICENCIADO EN COMERCIO EXTERIOR
"""
        self.assertEqual(plan_unrn(texto), [
            ("Razonamiento y Resolución de Problemas", 1), ("Introducción a la Lectura y Escritura Académica", 1),
            ("Solución de controversias y Derecho internacional aplicado", 2)])
        self.assertEqual(plan_unrn(texto.replace("VR328     3", "VR328     4")), [])


if __name__ == "__main__":
    unittest.main()


class PlanUnmaTests(unittest.TestCase):
    def test_codigo_y_nombre_en_su_caja(self) -> None:
        from rumbo_scraper.parsers.planes_sitios import _CODIGO_UNMA
        texto = ("(cód. 17) Movimientos\nSociales en América\nLatina (C)\nCorr.: 01 y 02\n"
                 "(cód. 18) Seminario\nTemático Obligatorio III\n(B)\n(cód. 32) Seminario de\nActualización Teórica\n"
                 "(cód. 33) Seminario de\nActualización Teórica (C)\n")
        hallados = {int(c): " ".join(n.split()) for c, n in _CODIGO_UNMA.findall(texto)}
        self.assertEqual(hallados, {17: "Movimientos Sociales en América Latina",
                                    18: "Seminario Temático Obligatorio III",
                                    33: "Seminario de Actualización Teórica"})


class PlanFavaloroTests(unittest.TestCase):
    def test_un_panel_por_anio(self) -> None:
        from rumbo_scraper.parsers.planes_sitios import plan_favaloro
        html = ('<div class="vc_tta-panel" id="primero"><ul><li><h2>Curso de Ingreso</h2></li>'
                '<li><h2>Anatomía</h2><p>Carga Horaria</p></li><li><h2>Bioquímica</h2></li></ul></div>'
                '<div class="vc_tta-panel" id="segundo"><ul><li><h2>Fisiología</h2></li></ul></div>'
                '<div class="vc_tta-panel" id="quinto"></div>')
        self.assertEqual(plan_favaloro(html), [("Anatomía", 1), ("Bioquímica", 1), ("Fisiología", 2)])


class PlanTotalesPorAnioTests(unittest.TestCase):
    def test_cada_fila_va_al_anio_cuyos_totales_siguen(self) -> None:
        from rumbo_scraper.parsers.planes_sitios import plan_totales_por_anio
        texto = """
    Año        Cuatrimestre                 Actividades curriculares               Carga horaria total
                                Infancias                                                  500
                     1°
     1°                         Orígenes de la Psicología                                  250
              Totales primer año                                                          1500
              1º          Electrotecnia                                               48           48           96
            Anual
                           Introducción a la práctica en I+D                           64           128          192
              Totales de segundo año                                                     1500
"""
        self.assertEqual(plan_totales_por_anio(texto), [
            ("Infancias", 1), ("Orígenes de la Psicología", 1), ("Electrotecnia", 2),
            ("Introducción a la práctica en I+D", 2)])

    def test_sin_el_primer_anio_no_hay_plan(self) -> None:
        from rumbo_scraper.parsers.planes_sitios import plan_totales_por_anio
        self.assertEqual(plan_totales_por_anio("  Electrotecnia     96\n  Totales de segundo año   960\n"), [])


class PlanIuseTests(unittest.TestCase):
    def test_filas_numeradas_bajo_cada_anio(self) -> None:
        from rumbo_scraper.parsers.planes_sitios import plan_iuse
        texto = """
                           Primer año                                                             1° Cuatrimestre
   1      Sociología y conocimiento científico                                 4             64          Cuatrimestral
   2      Criminalística                                                       4             64          Cuatrimestral
                                                                               21            336
                         Segundo año                                                              1° Cuatrimestre
   3      Inglés II                                                            3             48          Cuatrimestral
"""
        self.assertEqual(plan_iuse(texto), [("Sociología y conocimiento científico", 1), ("Criminalística", 1),
                                            ("Inglés II", 2)])
        self.assertEqual(plan_iuse(texto.replace("   2      Criminalística", "   9      Criminalística")), [])


class PlanFolletoColumnasTests(unittest.TestCase):
    def test_cortes_y_continuaciones(self) -> None:
        from rumbo_scraper.parsers.planes_sitios import _CONTINUA, _CORTADO_EN, _ETIQUETA_DE_FOLLETO, _FIN_DE_FOLLETO
        self.assertTrue(_CONTINUA.match("del Adulto"))
        self.assertFalse(_CONTINUA.match("Derecho Penal I"))
        self.assertTrue(_CORTADO_EN.search("Fundamentos de Enfermería y"))
        self.assertTrue(_ETIQUETA_DE_FOLLETO.match("PRIMER QUARTER"))
        self.assertTrue(_ETIQUETA_DE_FOLLETO.match("- Nutrición Clínica"))
        self.assertTrue(_FIN_DE_FOLLETO.match("Otras Actividades"))
        self.assertFalse(_FIN_DE_FOLLETO.match("Teoría del Derecho"))


class PlanUntrefTests(unittest.TestCase):
    def test_por_anio_o_por_cuatrimestre(self) -> None:
        from rumbo_scraper.parsers.planes_sitios import plan_untref
        html = ('<div class="carreras-grid"><div class="carreras-tit"><p><strong>Plan de estudios</strong></p></div>'
                '<div class="col"><div class="block"><div class="content-block">'
                '<p>PRIMER CUATRIMESTRE</p><ul><li>Gramática I</li><li>Literatura medieval (optativa)</li></ul>'
                '<p>TERCER CUATRIMESTRE</p><ul><li>Gramática II</li><li>Trayectos Formativos Alternativos</li></ul>'
                '<p><strong>Temáticas ofrecidas</strong></p><p>- Etnografía</p></div></div></div></div>')
        self.assertEqual(plan_untref(html), [("Gramática I", 1), ("Gramática II", 2)])

    def test_parrafos_sin_guion(self) -> None:
        # Instrumentación Quirúrgica's: a paragraph per subject, no dash; the
        # requirements of no term close it.
        from rumbo_scraper.parsers.planes_sitios import plan_untref
        html = ('<div class="carreras-grid"><div class="carreras-tit"><p><strong>Plan de estudios</strong></p></div>'
                '<div class="col"><div class="block"><div class="content-block">'
                '<p><b>PRIMER CUATRIMESTRE</b></p><p>Metodología de la Investigación</p><p><br/></p>'
                '<p><b>TERCER CUATRIMESTRE</b></p><p>Salud Comunitaria</p><p>Taller de Tesis I</p>'
                '<p>OTROS REQUERIMIENTOS</p><p>Inglés I</p></div></div></div></div>')
        self.assertEqual(plan_untref(html), [("Metodología de la Investigación", 1), ("Salud Comunitaria", 2),
                                             ("Taller de Tesis I", 2)])

    def test_resolucion_de_conflictos_es_materia(self) -> None:
        # "Resolución CS 12/20" is the plan's act; "Resolución de Conflictos
        # Institucionales" (Lic. en Gestión Educativa) a subject.
        from rumbo_scraper.parsers.planes_sitios import _NO_ES_MATERIA
        self.assertTrue(_NO_ES_MATERIA.search("Resolución CS 12/20"))
        self.assertFalse(_NO_ES_MATERIA.search("Resolución de Conflictos Institucionales"))


class PlanUntrefAnexoTests(unittest.TestCase):
    @staticmethod
    def _pagina(*palabras: tuple[float, float, str]) -> str:
        # (left edge, middle of its line, word): a word 8 points high.
        return "<page>" + "".join(
            f'<word xMin="{x}" yMin="{y - 4}" xMax="{x + 6 * len(t)}" yMax="{y + 4}">{t}</word>'
            for x, y, t in palabras) + "</page>"

    def test_cada_fila_toma_los_renglones_centrados_en_ella(self) -> None:
        from rumbo_scraper.parsers.planes_sitios import plan_untref_anexo
        primera = self._pagina(
            (111, 230, "COD"), (163, 230, "ASIGNATURA"), (256, 230, "REGIMEN"),
            (107, 260, "PRIMER"), (150, 260, "CUATRIMESTRE"),
            (165, 271.2, "Geografía"), (248, 271.2, "Cuatrimestral"),
            # "Introducción a la" is as near this row as the next: it is the next's.
            (157, 282.5, "Introducción"), (230, 282.5, "a"), (237, 282.5, "la"),
            (111, 293.8, "592"), (141, 293.8, "Problemática"), (248, 293.8, "Cuatrimestral"),
            (157, 305.1, "Contemporáneo"),
            (107, 320, "TERCER"), (150, 320, "CUATRIMESTRE"),
            (140, 330, "Sistemas"), (111, 335.6, "164"), (248, 335.6, "Cuatrimestral"), (165, 341.3, "Geográfica"),
            # The page ends inside this row's cell.
            (135, 360, "Didáctica"), (111, 371.3, "1548"), (168, 371.3, "Curriculum"),
            (248, 371.3, "Cuatrimestral"), (400, 371.3, "Ciencias"))
        segunda = self._pagina(
            (111, 169, "COD"), (163, 169, "ASIGNATURA"), (400, 183, "Sociales"),
            (140, 204.5, "Prácticas"), (111, 210.2, "1547"), (248, 210.2, "Cuatrimestral"), (155, 215.8, "II"),
            (107, 244, "OTROS"), (150, 244, "REQUISITOS"),
            (152, 261, "Idioma"), (248, 261, "Cuatrimestral"))
        self.assertEqual(plan_untref_anexo(primera + segunda), [
            ("Geografía", 1), ("Introducción a la Problemática Contemporáneo", 1),
            ("Sistemas Geográfica", 2), ("Didáctica Curriculum", 2), ("Prácticas II", 2)])

    def test_un_renglon_que_no_cierra_no_da_nada(self) -> None:
        from rumbo_scraper.parsers.planes_sitios import plan_untref_anexo
        pagina = self._pagina(
            (163, 230, "ASIGNATURA"), (107, 260, "PRIMER"), (150, 260, "CUATRIMESTRE"),
            (165, 271.2, "Geografía"), (248, 271.2, "Cuatrimestral"), (165, 277, "Suelta"),
            (165, 300, "Cartografía"), (248, 300, "Cuatrimestral"))
        self.assertEqual(plan_untref_anexo(pagina), [])

    def test_la_cabecera_de_una_pagina_que_sigue_no_es_un_nombre(self) -> None:
        # UNAHUR's Inteligencia Artificial: the second page goes on with the
        # fifth term, its first row 18 points under "COD  ASIGNATURA".
        from rumbo_scraper.parsers.planes_sitios import plan_untref_anexo
        primera = self._pagina(
            (112, 169, "COD"), (163, 169, "ASIGNATURA"),
            (107, 200, "QUINTO"), (150, 200, "CUATRIMESTRE"),
            (140, 211, "Asignatura"), (204, 211, "UNAHUR"), (248, 211, "Cuatrimestral"))
        segunda = self._pagina(
            (112, 169, "COD"), (163, 169, "ASIGNATURA"),
            (151, 187.5, "Proyecto"), (189, 187.5, "integrador"), (248, 187.5, "Cuatrimestral"),
            (108, 210.2, "OTROS"), (146, 210.2, "REQUISITOS"))
        self.assertEqual(plan_untref_anexo(primera + segunda),
                         [("Asignatura UNAHUR", 3), ("Proyecto integrador", 3)])

    def test_un_nombre_que_sigue_en_la_pagina_siguiente(self) -> None:
        # UNTREF's Geografía (complementation): "Seminario de Investigación"
        # under the page's last row, its code and "Integrada" over the page.
        from rumbo_scraper.parsers.planes_sitios import plan_untref_anexo
        primera = self._pagina(
            (111, 331.8, "COD"), (163, 331.8, "ASIGNATURA"),
            (107, 667.8, "CUARTO"), (150, 667.8, "CUATRIMESTRE"),
            (111, 690.5, "686"), (160, 690.5, "Teledetección"), (248, 690.5, "Cuatrimestral"),
            (140, 735, "Seminario"), (198, 735, "de"), (160, 746.5, "Investigación"))
        segunda = self._pagina(
            (111, 169, "COD"), (163, 169, "ASIGNATURA"),
            (111, 187.5, "167"), (165, 187.5, "Integrada"), (248, 187.5, "Cuatrimestral"),
            (107, 210.2, "OTROS"), (150, 210.2, "REQUISITOS"),
            (152, 227.2, "Idioma"), (248, 227.2, "Cuatrimestral"))
        self.assertEqual(plan_untref_anexo(primera + segunda),
                         [("Teledetección", 2), ("Seminario de Investigación Integrada", 2)])
        # Without a page to go on, the line is no row's.
        self.assertEqual(plan_untref_anexo(primera), [])


class PlanUnoCodigosTests(unittest.TestCase):
    _pagina = staticmethod(PlanUntrefAnexoTests._pagina)

    def _primera(self, *mas: tuple[float, float, str]) -> str:
        return self._pagina(
            (300, 280, "1º"), (320, 280, "AÑO"),
            (30, 300, "CÓDIGO"), (120, 300, "ASIGNATURA"), (220, 300, "SEMANAL"),
            # The name wraps over and under its code's line.
            (90, 325, "Acompañamiento"), (30, 329, "03082"), (225, 325, "4"), (90, 333, "Historia"),
            # Above it.
            (90, 352, "Bioética"), (30, 355, "02062"), (225, 352, "4"),
            # Beside it, its first line above.
            (90, 375, "Teoría"), (30, 383, "03084"), (90, 383, "Comunitaria"), (225, 380, "4"),
            *mas)

    def test_cada_renglon_es_del_codigo_mas_cercano(self) -> None:
        from rumbo_scraper.parsers.planes_sitios import plan_uno_codigos
        segunda = self._pagina(
            (300, 40, "2º"), (320, 40, "AÑO"),
            (30, 60, "CÓDIGO"), (120, 60, "ASIGNATURA"), (220, 60, "SEMANAL"),
            (30, 80, "03090"), (90, 80, "Salud"), (130, 80, "Mental"), (225, 80, "4"),
            # A note under the table is not read.
            (90, 140, "Correlatividades"))
        self.assertEqual(plan_uno_codigos(self._primera() + segunda), [
            ("Acompañamiento Historia", 1), ("Bioética", 1), ("Teoría Comunitaria", 1), ("Salud Mental", 2)])

    def test_una_fila_sin_codigo_no_da_nada(self) -> None:
        # It would join the row above.
        from rumbo_scraper.parsers.planes_sitios import plan_uno_codigos
        self.assertEqual(plan_uno_codigos(self._primera((90, 398, "Seminario"), (225, 398, "4"))), [])

    def test_la_electiva_sin_codigo_es_su_fila(self) -> None:
        # Redes' "Electiva" with its value: a row of its own, not a subject.
        # Its "2º AÑO" heading over the values' column is no row's.
        from rumbo_scraper.parsers.planes_sitios import plan_uno_codigos
        self.assertEqual(plan_uno_codigos(self._primera(
            (90, 398, "Electiva"), (225, 398, "4"), (215, 420, "2º"), (232, 420, "AÑO"),
            (30, 440, "03090"), (90, 440, "Salud"), (225, 440, "4"))), [
            ("Acompañamiento Historia", 1), ("Bioética", 1), ("Teoría Comunitaria", 1), ("Salud", 2)])

    def test_un_renglon_entre_dos_filas_no_da_nada(self) -> None:
        from rumbo_scraper.parsers.planes_sitios import plan_uno_codigos
        self.assertEqual(plan_uno_codigos(self._primera((90, 342, "Suelta"))), [])


class PlanUnahurTablaTests(unittest.TestCase):
    def test_nombre_centrado_en_su_fila(self) -> None:
        from rumbo_scraper.parsers.planes_sitios import plan_unahur_tabla
        texto = """
Año      Nro                   ASIGNATURA                            IP HS. TAE
 1     CFB   1       Matemática para informática I         C     4        64      111      175          7
                   Introducción a lógica y problemas
 1     CFB   2                                             C     4        64      111      175          7
                           computacionales
                    Introducción a los sistemas de comunicación
   1 CFE          3 y seguridad                                                  C       6       96      154     250       10
"""
        self.assertEqual(plan_unahur_tabla(texto), [
            ("Matemática para informática I", 1), ("Introducción a lógica y problemas computacionales", 1),
            ("Introducción a los sistemas de comunicación y seguridad", 1)])


class PlanUnsadaTests(unittest.TestCase):
    def test_cuenta_las_obligatorias_que_declara(self) -> None:
        from rumbo_scraper.parsers.planes_sitios import plan_unsada
        texto = """8. Cantidad de asignaturas obligatorias

3
    1       1°           CS          0279           Introducción a la Economía           Obligatoria       80        40      40
                           Enfoques
                          Pedagógicos
    1       2°           CS          0458                                                Obligatoria       48        24      24
                         Aplicados a la
                        Fonoaudiología
    2       1°           H           0254                 Electiva NFG (*)               Obligatoria       32      16       16
"""
        self.assertEqual(plan_unsada(texto), [("Introducción a la Economía", 1),
                                              ("Enfoques Pedagógicos Aplicados a la Fonoaudiología", 1)])
        self.assertEqual(plan_unsada(texto.replace("\n3\n", "\n4\n")), [])


class PlanUpSemestres(unittest.TestCase):
    def test_los_dos_semestres_de_escribania(self):
        from rumbo_scraper.parsers.planes_sitios import plan_up_semestres
        html = ("<main><p>La estructura curricular:</p><h4>Primer</h4><h4>semestre</h4>"
                "<p>Derecho Notarial</p><p>Derecho Registral</p>"
                "<h4>Segundo semestre</h4><p>Derecho Tributario</p>"
                "<p>Los graduados recibirán el título de</p><p>Escribano/a</p></main>")
        self.assertEqual(plan_up_semestres(html), [("Derecho Notarial", 1), ("Derecho Registral", 1),
                                                   ("Derecho Tributario", 1)])

    def test_sin_los_dos_encabezados_no_se_lee(self):
        from rumbo_scraper.parsers.planes_sitios import plan_up_semestres
        self.assertEqual(plan_up_semestres("<main><h4>Primer semestre</h4><p>Derecho Notarial</p></main>"), [])


class PlanUMendoza(unittest.TestCase):
    def test_anios_en_parrafo_en_negrita(self):
        from rumbo_scraper.parsers.planes_sitios import plan_umendoza_pagina
        html = ("<div class='fl-tabs-panel-content'><h2>Plan de estudios 2019</h2>"
                "<p><strong>Primer Año</strong></p><p>Matemáticas I<br />Economía</p>"
                "<p><strong>Segundo Año</strong></p><p>Inglés I (s)<br />Costos</p></div>")
        self.assertEqual(plan_umendoza_pagina(html), [
            ("Matemáticas I", 1), ("Economía", 1), ("Inglés I", 2), ("Costos", 2)])

    def test_filas_con_nombre_partido_en_dos_renglones(self):
        from rumbo_scraper.parsers.planes_sitios import plan_um_filas
        texto = "\n".join([
            "                              PRIMER AÑO",
            " Año Semestre Código            Asignatura               Carga horaria   Correlativas",
            " 1°      A          K1     Anatomía                                8             -",
            "                           Seminario II (Diagnóstico por",
            " 1°      A          K2                                              5             -",
            "                           Imagen)",
            " 1°      A          K3     Histología                              4             -",
            "                           PFO (rótulo del grupo)",
            " 2°   2do.Sem       K4     Práctica Final Obligatoria              20             -",
            " 2°      A          K5     Fisiología                               6            K1",
        ])
        self.assertEqual(plan_um_filas(texto), [
            ("Anatomía", 1), ("Seminario II (Diagnóstico por Imagen)", 1), ("Histología", 1),
            ("Práctica Final Obligatoria", 2), ("Fisiología", 2)])

    def test_fila_sin_nombre_no_se_lee(self):
        from rumbo_scraper.parsers.planes_sitios import plan_um_filas
        self.assertEqual(plan_um_filas(" 1°      A          K1                                              8      -\n"), [])

    def test_vinetas_por_anio_y_ultimo_anio_por_su_etapa(self):
        from rumbo_scraper.parsers.planes_sitios import plan_um_vinetas
        texto = ("1.º AÑO\n • Desastre I          • Desastre II\n2.º AÑO\n • Inglés III\n"
                 " PRÁCTICA FINAL SUPERVISADA\n • Ética Profesional\n"
                 " INFORMACIÓN Y SÍNTESIS ACADÉMICA\n • Duración: 3 años")
        self.assertEqual(plan_um_vinetas(texto), [("Desastre I", 1), ("Desastre II", 1),
                                                  ("Inglés III", 2), ("Ética Profesional", 3)])


class PlanUcu(unittest.TestCase):
    def test_anios_cuatrimestres_y_optativas_aparte(self):
        from rumbo_scraper.parsers.planes_sitios import plan_ucu
        html = ("<main><h3>Plan de estudios</h3><p>Consultá las materias.</p>"
                "<h4>Primer Año</h4><h5>Primer cuatrimestre:</h5><p>Contabilidad I</p><p>Matemática I</p>"
                "<h5>Segundo cuatrimestre</h5><p>Contabilidad II</p><p>Optativas</p><p>Bancos</p>"
                "<h4>Segundo Año</h4><h5>Primer cuatrimestre</h5><p>Contabilidad III</p>"
                "<p>Elegir Centro Regional para consulta</p><p>Facultad de Ciencias Económicas</p><p>Marketing</p></main>")
        self.assertEqual(plan_ucu(html), [("Contabilidad I", 1), ("Matemática I", 1),
                                          ("Contabilidad II", 1), ("Contabilidad III", 2)])

    def test_una_materia_que_empieza_como_un_titulo_de_seccion_no_corta_el_plan(self):
        from rumbo_scraper.parsers.planes_sitios import plan_ucu
        html = ("<main><h3>Plan de estudios</h3><h4>Primer Año</h4><h5>PRIMER CUATRIMESTRE</h5>"
                "<p>Psicología General</p><h5>SEGUNDO CUATRIMESTRE</h5>"
                "<p>Modalidades de Intervención en el Acompañamiento</p><p>Teoría y Técnicas de Grupos</p>"
                "<p>Modalidad: distancia</p><p>Fuera</p></main>")
        self.assertEqual(plan_ucu(html), [("Psicología General", 1),
                                          ("Modalidades de Intervención en el Acompañamiento", 1),
                                          ("Teoría y Técnicas de Grupos", 1)])
        # The form after the plan ("Consultas", "Solicitá información…") is not part of it.
        self.assertEqual(plan_ucu("<main><h3>Plan de estudios</h3><h4>Primer Año</h4><p>Psicología General</p>"
                                  "<p>Consultas</p><p>Solicitá información sobre la carrera</p></main>"),
                         [("Psicología General", 1)])


class PlanUda(unittest.TestCase):
    def test_el_ultimo_plan_de_la_pagina_y_sin_el_titulo_intermedio_como_fin(self):
        from rumbo_scraper.parsers.planes_sitios import plan_uda
        html = ("<main><h3>Plan de estudio</h3><p>PRIMER AÑO</p><p>PRIMER SEMESTRE</p><p>1. Vieja I*</p>"
                "<p>TÍTULO DE GRADO: Licenciado/a</p><h3>Plan de estudio 2026</h3>"
                "<p>PRIMER AÑO</p><p>PRIMER SEMESTRE</p><p>1.Comportamiento Organizacional</p><p>2.Matemática*</p>"
                "<p>SEGUNDO AÑO</p><p>ASIGNATURA ANUAL</p><p>3. Práctica (Sólo para Título Intermedio)</p>"
                "<p>TÍTULO INTERMEDIO: Analista</p><p>TERCER AÑO</p><p>4. Estrategia</p>"
                "<p>TÍTULO DE GRADO: Licenciado/a</p><p>5. Fuera</p></main>")
        self.assertEqual(plan_uda(html), [("Comportamiento Organizacional", 1), ("Matemática", 1),
                                          ("Práctica (Sólo para Título Intermedio)", 2), ("Estrategia", 3)])


    def test_paneles_por_anio_con_lista_de_materias(self):
        from rumbo_scraper.parsers.planes_sitios import plan_uda
        panel = ("<button>{a}</button><div><h5>Objetivo</h5><p>Algo.</p><h5>Materias</h5><ol>{li}</ol>"
                 "<h5>Trayecto Curricular</h5><p>Texto.</p></div>")
        una = (panel.format(a="PRIMER AÑO", li="<li>Dibujo Pericial</li><li>Química Forense I</li>")
               + panel.format(a="SEGUNDO AÑO", li="<li>Balística Forense</li>"))
        self.assertEqual(plan_uda("<main>" + una + "</main>"),
                         [("Dibujo Pericial", 1), ("Química Forense I", 1), ("Balística Forense", 2)])
        # Printed twice with different subjects: which one is the plan is not known.
        otra = (panel.format(a="PRIMER AÑO", li="<li>Dibujo Pericial</li>")
                + panel.format(a="SEGUNDO AÑO", li="<li>Balística Forense</li>"))
        self.assertEqual(plan_uda("<main>" + una + otra + "</main>"), [])
        self.assertEqual(plan_uda("<main>" + una + una + "</main>"),
                         [("Dibujo Pericial", 1), ("Química Forense I", 1), ("Balística Forense", 2)])

    def test_ciclo_con_materias_sin_numerar_solo_si_suman_lo_declarado(self):
        from rumbo_scraper.parsers.planes_sitios import plan_uda
        def pagina(n):
            return ("<main><p>MATERIAS</p><p>%d materias</p><p>Plan de estudio</p><p>PRIMER AÑO</p><p>Ciencias Biomédicas</p>"
                    "<p>Docencia para la Salud</p><p>SEGUNDO AÑO</p><p>Organización y Administración</p>"
                    "<p>Modular</p><p>La carrera se cursa los sábados</p></main>" % n)
        self.assertEqual(plan_uda(pagina(3)), [("Ciencias Biomédicas", 1), ("Docencia para la Salud", 1),
                                               ("Organización y Administración", 2)])
        self.assertEqual(plan_uda(pagina(4)), [])

    def test_el_titulo_de_pregrado_a_mitad_del_plan_no_lo_termina(self):
        from rumbo_scraper.parsers.planes_sitios import plan_uda
        numerado = ("<main><p>PRIMER AÑO</p><p>PRIMER CUATRIMESTRE</p><p>1. Marketing</p>"
                    "<p>Título de pregrado: Técnico/a</p><p>SEGUNDO CUATRIMESTRE</p><p>2. Finanzas</p>"
                    "<p>SEGUNDO AÑO</p><p>3. Derecho</p><p>Título de Grado: Licenciado</p><p>4. Fuera</p></main>")
        esperado = [("Marketing", 1), ("Finanzas", 1), ("Derecho", 2)]
        self.assertEqual(plan_uda(numerado), esperado)
        suelto = re.sub(r"<p>\d\. ", "<p>", numerado).replace("<main>", "<main><p>3 materias</p>")
        self.assertEqual(plan_uda(suelto), esperado)
        self.assertEqual(plan_uda(suelto.replace("3 materias", "5 materias")), [])


class PlanUcsf(unittest.TestCase):
    def test_nombre_en_dos_vinetas_se_une(self):
        from rumbo_scraper.parsers.planes_sitios import plan_ucsf
        html = ("<main><h3>Plan de estudio</h3><h4>Primer Año</h4><p>– Biología celular</p>"
                "<p>– Administración de las</p><p>– Organizaciones Agropecuarias</p>"
                "<h4>Segundo Año</h4><p>– Fisiología</p></main>")
        self.assertEqual(plan_ucsf(html), [("Biología celular", 1),
                                           ("Administración de las Organizaciones Agropecuarias", 1),
                                           ("Fisiología", 2)])


class PlanUnvime(unittest.TestCase):
    def test_una_pestana_por_anio_y_su_panel(self):
        from rumbo_scraper.parsers.planes_sitios import plan_unvime
        html = ('<div class="e-n-tabs"><div class="e-n-tabs-heading">'
                '<button class="e-n-tab-title"><span>1° Año</span></button>'
                '<button class="e-n-tab-title"><span>2°</span></button></div>'
                '<div class="e-n-tabs-content"><div><p>#</p><p>Cálculo I.</p><p>#</p><p>Física I.</p></div>'
                '<div><p>#</p><p>Cálculo II.</p></div></div></div>')
        self.assertEqual(plan_unvime(html), [("Cálculo I", 1), ("Física I", 1), ("Cálculo II", 2)])

    def test_pestanas_y_paneles_desparejos_no_se_leen(self):
        from rumbo_scraper.parsers.planes_sitios import plan_unvime
        html = ('<div class="e-n-tabs"><div class="e-n-tabs-heading">'
                '<button class="e-n-tab-title"><span>1° Año</span></button></div>'
                '<div class="e-n-tabs-content"><div><p>Cálculo I.</p></div><div><p>Otra</p></div></div></div>')
        self.assertEqual(plan_unvime(html), [])


class PlanUgdTest(unittest.TestCase):
    def test_columna_por_anio_y_cuatrimestres(self):
        from rumbo_scraper.parsers.planes_sitios import plan_ugd

        html = """
        <div class="anio-col"><div class="anio-header">1º Año</div>
          <div class="cuatri-bloque"><div class="cuatri-label">Primer cuatrimestre</div>
            <ul><li>Contabilidad I</li><li>Estadística <em>(Anual)</em></li></ul></div></div>
        <div class="anio-col"><div class="anio-header">2º Año</div>
          <div class="cuatri-bloque"><div class="cuatri-label">Primer cuatrimestre</div>
            <ul><li>Práctica Clínica</li><li>Optativa I</li></ul></div>
          <div class="cuatri-bloque"><div class="cuatri-label">Segundo cuatrimestre</div>
            <ul><li>Estadística <em>(Anual)</em></li><li>Dietoterapia II</li></ul></div>
          <div class="cuatri-bloque"><div class="cuatri-label">Materias Optativas</div>
            <ul><li>Nutrición Deportiva</li></ul></div></div>
        """
        self.assertEqual(plan_ugd(html), [
            ("Contabilidad I", 1), ("Estadística", 1), ("Práctica Clínica", 2),
            ("Estadística", 2), ("Dietoterapia II", 2)])

    def test_la_pagina_de_la_carrera_enmarca_su_landing(self):
        from rumbo_scraper.database.planes_documentos import _pagina_html_del_plan

        html = '<iframe src="https://www.googletagmanager.com/ns.html"></iframe>' \
               '<iframe src="https://ugd.edu.ar/landing-carreras/contador-publico/"></iframe>'
        self.assertEqual(_pagina_html_del_plan(html, "https://ugd.edu.ar/es/grado/contador", "ugd.edu.ar"),
                         "https://ugd.edu.ar/landing-carreras/contador-publico/")
        self.assertIsNone(_pagina_html_del_plan(html, "https://otra.edu.ar/x", "otra.edu.ar"))


class PlanFhuUnseIntercultural(unittest.TestCase):
    def test_solo_el_primer_ciclo(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fhu_unse_intercultural

        html = """<div><p>Asignaturas</p><p>Primer Ciclo:</p><p>Tecnicatura Superior en Educación Intercultural Bilingüe</p>
<p>Primer año</p><p>Gramática Castellana</p><p>Antropología</p>
<p>Segundo año</p><p>Antropología de la Educación</p><p>Asignatura Electiva I</p>
<p>Tercer año</p><p>Práctica Profesional</p><p>Título: Técnico/a Superior</p>
<p>Segundo Ciclo – Licenciatura</p><p>Cuarto año</p><p>Etnografía Educativa</p></div>"""
        self.assertEqual(plan_fhu_unse_intercultural(html), [
            ("Gramática Castellana", 1), ("Antropología", 1), ("Antropología de la Educación", 2),
            ("Práctica Profesional", 3)])


class PlanUnlNivelesTest(unittest.TestCase):
    TEXTO = """
    Ciclo Básico
    Nivel 1
    Proyecto y Representación; Diseño, Ciencia y Cultura.

    Nivel 2
    Proyecto de Diseño I; Morfología I.
    Nivel 3
    Proyecto II; Física aplicada al
    Diseño.
    Nivel 4
    Proyecto III.
    Nivel 5
    Proyecto IV.
    Nivel 6
    Proyecto V.
    Nivel 7
    Economía y Costos.
    Nivel 8


    Plan de Estudios LDI - 27
    Legislación y Práctica Profesional; Trabajo Final de Carrera.
    Nivel 1
    Otra cosa.
    """

    def test_niveles_a_anios_y_pie_de_pagina(self):
        from rumbo_scraper.parsers.planes_sitios import plan_unl_niveles

        self.assertEqual(plan_unl_niveles(self.TEXTO), [
            ("Proyecto y Representación", 1), ("Diseño, Ciencia y Cultura", 1),
            ("Proyecto de Diseño I", 1), ("Morfología I", 1),
            ("Proyecto II", 2), ("Física aplicada al Diseño", 2), ("Proyecto III", 2),
            ("Proyecto IV", 3), ("Proyecto V", 3), ("Economía y Costos", 4),
            ("Legislación y Práctica Profesional", 4), ("Trabajo Final de Carrera", 4)])

    def test_sin_los_niveles_completos_no_hay_plan(self):
        from rumbo_scraper.parsers.planes_sitios import plan_unl_niveles

        self.assertEqual(plan_unl_niveles("Nivel 1\nA; B.\nNivel 2\nC."), [])

    def test_econo_unlp_anios_con_ordinal_y_nombres_partidos(self):
        from rumbo_scraper.parsers.planes_sitios import plan_econo_unlp

        filas = ["Año              Nombre de la Asignatura                             Semestre    Carácter",
                 "       Introducción a los estudios universitarios",
                 "1°                                                       Mensual        1°      Obligatoria    12   48",
                 "       en turismo"]
        for n in range(14):
            filas.append(f"{1 + n // 4}º     Materia numero {chr(65 + n)}                    Semestral       1º      Obligatoria    4   64")
        filas.append("       * Los estudiantes eligen 1")
        plan = plan_econo_unlp("\n".join(filas))
        self.assertEqual(plan[0], ("Introducción a los estudios universitarios en turismo", 1))
        self.assertEqual(plan[1], ("Materia numero A", 1))
        self.assertEqual(plan[-1], ("Materia numero N", 4))
        self.assertEqual(plan_econo_unlp("\n".join(filas[:6])), [])


class PlanUnerTests(unittest.TestCase):
    def test_fts_solo_materias_con_creditos(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fts_uner

        html = """<div class="eael-accordion-list"><div class="eael-accordion-header"><span class="eael-accordion-tab-title">Primer año</span></div>
<div class="eael-accordion-content"><ul><li>Teoría Social (6 créditos) <a href="#">VER PROGRAMA</a></li></ul><p>CRÉDITOS LIBRES: 9</p></div></div>
<div class="eael-accordion-list"><div class="eael-accordion-header"><span class="eael-accordion-tab-title">Segundo año</span></div>
<div class="eael-accordion-content"><ul><li><span>Teoría Política II (7 créditos) <a href="#">VER PROGRAMA</a><br/><span><em>Correlativa</em>: Teoría Política I</span></span></li>
<li><span>Derecho </span>Constitucional (6 créditos)</li></ul></div></div>
<div class="eael-accordion-list"><div class="eael-accordion-header"><span class="eael-accordion-tab-title">Acreditación de Idioma extranjero</span></div>
<div class="eael-accordion-content"><ul><li>Inglés – Nivel I</li></ul></div></div>"""
        self.assertEqual(plan_fts_uner(html), [
            ("Teoría Social", 1), ("Teoría Política II", 2), ("Derecho Constitucional", 2)])

    def test_fcal_dos_cuatrimestres_por_fila(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fcal_uner

        html = """<table><tr><td>Primer Año</td></tr>
<tr><td>Cod.</td><td>MODULO 1</td><td>HORAS/ SEM</td><td>HORAS TOTALES</td><td>Cod.</td><td>MODULO 2</td><td>HORAS/ SEM</td><td>HORAS TOTALES</td></tr>
<tr><td>1</td><td>Matemática Básica</td><td>5</td><td>75</td><td>8</td><td>Física I</td><td>6</td><td>90</td></tr>
<tr><td></td><td>25</td><td>375</td><td></td><td>25</td><td>375</td></tr>
<tr><td>Segundo Año</td></tr>
<tr><td>Cod.</td><td>MODULO 3</td><td>HORAS/ SEM</td><td>HORAS TOTALES</td></tr>
<tr><td>6201</td><td>QUIMICA ORGANICA</td><td>6</td><td>90</td></tr></table>
<table><tr><td>Normativa complementaria</td></tr><tr><td>Resolución C.D. N° 410/24</td></tr></table>"""
        plan = plan_fcal_uner(html)
        self.assertEqual([a for _, a in plan], [1, 1, 2])
        self.assertEqual(plan[:2], [("Matemática Básica", 1), ("Física I", 1)])


class PlanUncaUnjuTests(unittest.TestCase):
    def test_arqueologia_unca_bloques_por_anio(self):
        from rumbo_scraper.parsers.planes_sitios import plan_arqueologia_unca

        html = """<div class="ciclo-bloque" data-anio="1"><div class="ciclo-titulo">CICLO BÁSICO COMÚN — Primer Año</div>
<div class="materia-item"><span class="mat-num">1</span><span class="mat-nombre">Antropología general</span><span class="mat-formato">Asignatura</span></div></div>
<div class="ciclo-bloque" data-anio="2"><div class="materia-item"><span class="mat-num">7</span><span class="mat-nombre">Teoría Antropológica I</span></div></div>"""
        self.assertEqual(plan_arqueologia_unca(html), [("Antropología general", 1), ("Teoría Antropológica I", 2)])

    def test_tabla_anio_que_abarca_sus_filas(self):
        from rumbo_scraper.parsers.planes_sitios import plan_tabla_anio_orden

        html = """<table><tr><th>Año</th><th>Orden</th><th>Materia</th><th>Carga Horaria</th></tr>
<tr><td rowspan="2">1°</td><td>01</td><td>Filosofía y Epistemología</td><td>50</td></tr>
<tr><td>02</td><td>Teoría de los Sistemas Operativos</td><td>100</td></tr>
<tr><td rowspan="2">2°</td><td>07</td><td>Didáctica y Currículum</td><td>50</td></tr>
<tr><td></td><td>800</td></tr></table>"""
        self.assertEqual(plan_tabla_anio_orden(html), [
            ("Filosofía y Epistemología", 1), ("Teoría de los Sistemas Operativos", 1), ("Didáctica y Currículum", 2)])

    def test_eco_unca_vista_de_cada_carrera(self):
        from rumbo_scraper.parsers.planes_sitios import plan_eco_unca

        js = ('let A=[{id:"Contador Público",component:Oi}];'
              'Ti=[{Año:"PRIMER AÑO",Código:"151",Asignatura:"Teoría Contable",Horas_Sem:"4"},'
              '{Año:"PRIMER AÑO",Código:"152",Asignatura:"Derecho Civil (Cátedra A)",Horas_Sem:"4"},'
              '{Año:"PRIMER AÑO",Código:"",Asignatura:"Derecho Civil (Cátedra B)",Horas_Sem:"4"},'
              '{Año:"SEGUNDO AÑO",Código:"156",Asignatura:"Derecho Comercial",Horas_Sem:"4"},'
              '{Año:"Optativas",Código:"190",Asignatura:"Marketing",Horas_Sem:"4"},'
              '{Año:"ACREDITACIÓN DE CONOCIMIENTOS AL FINALIZAR EL CICLO BÁSICO",Código:"",Asignatura:"Inglés",Horas_Sem:""}],'
              'x=1;function Oi(l,s){ua(s,!1);let e=na([]);Aa(()=>{j(e,Ti.reduce((d,u)=>d,{}))})}')
        self.assertEqual(plan_eco_unca(js, "Contador Público"), [
            ("Teoría Contable", 1), ("Derecho Civil", 1), ("Derecho Comercial", 2)])
        self.assertEqual(plan_eco_unca(js, "Licenciatura en Economía"), [])

    def test_exactas_unsj_dos_columnas(self):
        from rumbo_scraper.parsers.planes_sitios import plan_exactas_unsj

        texto = "\n".join([
            "  plan de estudios",
            "1º AÑO                                                2º AÑO",
            " 1   Análisis Matemático I        Semestral              4 Física II                        Semestral",
            " 2 Fotointerpretación y                                   5 Biología de Microorganismos,     2do Cuatrimestre",
            "    Sensores Remotos             Cuatrimstral                Protistas y Hongos **",
            " 3 Álgebra y Geometría ** 1er Cuatrimestre                6 Ondas                            Semestral",
            "Facultad de Ciencias Exactas,             Universidad Nacional",
            "requisitos",
            " 9 No es materia                 Semestral"])
        self.assertEqual(plan_exactas_unsj(texto), [
            ("Análisis Matemático I", 1), ("Fotointerpretación y Sensores Remotos", 1), ("Álgebra y Geometría", 1),
            ("Física II", 2), ("Biología de Microorganismos, Protistas y Hongos", 2), ("Ondas", 2)])


class PlanPdfUncaTests(unittest.TestCase):
    def test_codigos_con_anio_y_nombres_partidos(self):
        from rumbo_scraper.parsers.planes_sitios import plan_codigos_con_anio

        texto = "\n".join([
            "AÑO    CÓDIGO                ASIGNATURA            RÉGIMEN    BLQ      HS",
            "      EL-1001   ALGEBRA Y GEOMETRÍA ANALÍTICA I    1° CUATR    CB      75      -",
            "1°    EL-1002   FÍSICA I                           1° CUATR    CB      90      -",
            "                         TOTAL HORAS 1° AÑO                           780",
            "      EL-2001   SISTEMAS DE CONTROL I                1° CUATR     TB    90",
            "                ECONOMÍA Y ORGANIZACIÓN",
            "      EL-2005   INDUSTRIAL                           2° CUATR     C     60",
            "      EL-2006   CAMPOS Y ONDAS ELECTROMAGNÉTICAS 2° CUATR         TA    90",
            "                GESTIÓN AMBIENTAL E HIGIENE Y",
            "      EL-2009                                        2° CUATR     C     60",
            "                SEGURIDAD",
            "                OPTATIVA 1                           1° CUATR     TA     75",
            "                                                          IF-2023-00036495-UNCA-REC",
            "  EL-1001 ALGEBRA Y GEOMETRÍA ANALÍTICA I         7     TB       90"])
        self.assertEqual([n for n, _ in plan_codigos_con_anio(texto)], [
            "Álgebra y Geometría Analítica I", "Física I", "Sistemas de Control I",
            "Economía y Organización Industrial", "Campos y Ondas Electromagnéticas",
            "Gestión Ambiental e Higiene y Seguridad"])

    def test_numerados_bajo_anios(self):
        from rumbo_scraper.parsers.planes_sitios import plan_numerados_bajo_anios

        texto = "\n".join([
            "1º AÑO",
            "Código Asignaturas                                     Régimen       Horas",
            "1       INTRODUCCIÓN A LA GEOLOGÍA                     Anual         7           210",
            "2       MATEMÁTICA                                     Anual         6           180",
            "Cantidad total de horas 1° Año                                                   750",
            "2º AÑO",
            "3       ESTRATIGRAFÍA Y GEOLOGÍA           2º C        6         90    13 y 14",
            "        HISTÓRICA",
            "         GEOLOGÍA ECONÓMICA DE",
            "4                                                   1º C         4           60",
            "         PROYECTOS",
            "5       OPTATIVA I                                  1º C         4           60",
            "6    Metodología profesional Cuatrimestral          4      64",
            "CUADRO I: Asignaturas Optativas",
            "1   RIESGOS GEOLÓGICOS"])
        self.assertEqual(plan_numerados_bajo_anios(texto), [
            ("Introducción a la Geología", 1), ("Matemática", 1), ("Estratigrafía y Geología Histórica", 2),
            ("Geología Económica de Proyectos", 2), ("Metodología profesional", 2)])

    def test_codigos_anio_punto_numero(self):
        from rumbo_scraper.parsers.planes_sitios import plan_codigos_con_anio

        texto = "\n".join([
            "                     PRIMER AÑO                            CARGA HORARIA   CORRELATIVA",
            "Cód.                  Primer cuatrimestre              Semanal     Total",
            "1.01 Introducción a la Contabilidad                         6       84            -",
            "1.03 Instituciones del Derecho I                           4,5      63            -",
            "        Primer cuatrimestre",
            "01.04            Algoritmos                8        128        172       12       Cuatrimestral",
            "              Organización de",
            "01.05          Computadoras                7        112       163         11      Cuatrimestral",
            "  antes de comenzar el cursado de 5to año de la carrera.",
            "2.09    Geografía Turística II        6                 84"])
        self.assertEqual(plan_codigos_con_anio(texto), [
            ("Introducción a la Contabilidad", 1), ("Instituciones del Derecho I", 1), ("Algoritmos", 1),
            ("Organización de Computadoras", 1), ("Geografía Turística II", 2)])


class PlanFcejuFceduTests(unittest.TestCase):
    def test_fcedu_uner_sin_optativas(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fcedu_uner

        texto = "\n".join([
            "         PRIMER AÑO | 1° cuatrimestre                                                Créditos      Horas semanales",
            "             Historia del Pensamiento                                                   6                 4",
            "                             Asignaturas optativas (1/2)",
            "             Lectura, Escritura y Oralidad                                              4                 3",
            "         SEGUNDO AÑO | 1° cuatrimestre",
            "             Epistemología                                                              6                 4",
            "             Créditos Libres del Área de la Formación Práctica                          5                 4"])
        self.assertEqual(plan_fcedu_uner(texto), [("Historia del Pensamiento", 1), ("Epistemología", 2)])

    def test_fce_unju_nombres_partidos_palabra_por_palabra(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fce_unju

        texto = "\n".join([
            "PRIMER AÑO – PRIMER CUATRIMESTRE",
            "L3     CONTABILIDAD    Y Cuatrimestral    64     -              Presencial",
            "       ADMINISTRACIÓN",
            "       PARA",
            "SEGUNDO AÑO – PRIMER CUATRIMESTRE",
            "L25  Metodología de la Cuatrimestral      96   L17, L13 Y L9    Presencial",
            "     investigación",
            "L31  OPTATIVA           Cuatrimestral          96          -                Presencial",
            "OTROS REQUISITOS"])
        self.assertEqual([n for n, _ in plan_fce_unju(texto)][:2], [
            "Contabilidad y Administración para", "Metodología de la investigación"])

    def test_fce_unju_dos_carreras_en_columnas(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fce_unju_columnas

        texto = "\n".join([
            "ESTRUCTURA CURRICULAR",
            " CONTADOR PÚBLICO                                  LICENCIADO EN ADMINISTRACIÓN",
            " 1ER AÑO 1ER CUATRIMESTRE                          1ER AÑO 1ER CUATRIMESTRE",
            " C1    Introducción a la Contabilidad      7       A1    Introducción a la Contabilidad    7",
            " C2    Teoría     General      de     la   7       A2    Teoría     General    de     la   7",
            "       Administración                                    Administración",
            "       Total Horas                         20            Total Horas                       20",
            "2DO AÑO 1ER CUATRIMESTRE                      2DO AÑO 1ER CUATRIMESTRE",
            "C3   Auditoria I                   6         A3    Marketing                      6",
            "C4   Impuestos II                  6",
            "               C1       Introducción a la Contabilidad"])
        self.assertEqual(plan_fce_unju_columnas(texto, 0), [
            ("Introducción a la Contabilidad", 1), ("Teoría General de la Administración", 1),
            ("Auditoria I", 2), ("Impuestos II", 2)])
        self.assertEqual(plan_fce_unju_columnas(texto, 1), [
            ("Introducción a la Contabilidad", 1), ("Teoría General de la Administración", 1), ("Marketing", 2)])


class PlanProgramaFceqynTests(unittest.TestCase):
    def test_tabla_por_anio(self):
        from rumbo_scraper.parsers.planes_sitios import plan_programa_fceqyn

        html = """<h3>1º Año</h3><table><tr><td>Materia</td><td>Profesor Responsable</td><td>Resolución</td></tr>
<tr><td>Algoritmo y Estructura de Datos I</td><td>Vialey, Mario R.</td><td>409-15</td></tr></table>
<h3>2º Año</h3><table><tr><td>Materia</td><td>Profesor Responsable</td></tr>
<tr><td>Matemática III</td><td>Matiauda, Mario</td></tr></table>"""
        self.assertEqual(plan_programa_fceqyn(html), [("Algoritmo y Estructura de Datos I", 1), ("Matemática III", 2)])


class PlanCodigosUnamTests(unittest.TestCase):
    def test_codigo_regimen_y_nombre_en_otro_renglon(self):
        from rumbo_scraper.parsers.planes_sitios import plan_codigos_con_anio

        texto = "\n".join([
            "     CÓD.           RÉG.                                                  PARA CURSAR",
            "                    DICT.                                                 REGULARIZADA",
            "    IN111          ANUAL           ÁLGEBRA Y GEOMETRÍA ANALÍTICA          -",
            "    IN211           1º C.          CÁLCULO 2                              IN111",
            "    IN212                                                                 IN111-IN112-",
            "                    2º C.          MATEMÁTICA APLICADA",
            "",
            "    IN-261          2º C.          INGENIERÍA E INDUSTRIAS                IN121"])
        self.assertEqual(plan_codigos_con_anio(texto), [
            ("Álgebra y Geometría Analítica", 1), ("Cálculo 2", 2), ("Matemática Aplicada", 2),
            ("Ingeniería e Industrias", 2)])

    def test_codigo_anio_guion(self):
        from rumbo_scraper.parsers.planes_sitios import plan_codigos_con_anio

        texto = "\n".join([
            "                                            Primer Año",
            " 1-1    Introducción al conocimiento científico",
            " 1-2    Cultura y Cuidado",
            "                                            Segundo Año",
            " 2-1    Microbiología y parasitología",
            "6.1 RÉGIMEN DE CORRELATIVIDADES"])
        self.assertEqual(plan_codigos_con_anio(texto), [
            ("Introducción al conocimiento científico", 1), ("Cultura y Cuidado", 1), ("Microbiología y parasitología", 2)])


class PlanFcfUnamTests(unittest.TestCase):
    def test_anios_y_cuatrimestres(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fcf_unam

        html = """<h2>PLAN DE ESTUDIO</h2><h3>PRIMER AÑO</h3><p>Primer Cuatrimestre</p><p>Segundo Cuatrimestre</p>
<ul><li>Biología</li><li>Botánica</li></ul><h3>SEGUNDO AÑO</h3><ul><li>Diversidad Animal</li></ul>
<h3>TERCER AÑO</h3><ul><li>Pasantía</li></ul><h3>Contacto</h3><ul><li>Técnico en Producción Agropecuaria</li></ul>"""
        self.assertEqual(plan_fcf_unam(html), [("Biología", 1), ("Botánica", 1), ("Diversidad Animal", 2), ("Pasantía", 3)])

    def test_fio_tabla_por_anio_hasta_las_correlativas(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fio_unam

        html = """<table><tr><td>Cód.</td><td>Rég. Dict.</td><td>Asignatura</td></tr>
<tr><td>1</td><td>1º C.</td><td>MATEMÁTICA</td><td>6</td></tr><tr><td></td><td></td><td>TOTAL</td><td>780</td></tr></table>
<table><tr><td>2</td><td>1º C.</td><td>TALLER II</td><td>6</td></tr></table>
<table><tr><td>1</td><td>1º C.</td><td>MATEMÁTICA</td><td>-</td></tr></table>"""
        self.assertEqual(plan_fio_unam(html), [("Matemática", 1), ("Taller II", 2)])


class PlanHumUnneTests(unittest.TestCase):
    def test_acordeon_por_nivel(self):
        from rumbo_scraper.parsers.planes_sitios import plan_hum_unne

        html = """<div class="elementor-accordion-item"><div class="elementor-tab-title"><a class="elementor-accordion-title">Primer nivel — 2 asignaturas</a></div>
<div class="elementor-tab-content"><ul><li>Lógica I</li><li>Teoría de la Educación 1.º cuatrimestre · 96 hs Sin correlativas.</li></ul></div></div>
<div class="elementor-accordion-item"><div class="elementor-tab-title"><a class="elementor-accordion-title">Segundo año — 9 asignaturas · 726 hs reloj</a></div>
<div class="elementor-tab-content"><ul><li>Taller inicial: La Educación Inicial Introducción · 30 hs Sin correlativas.</li></ul></div></div>
<div class="elementor-accordion-item"><div class="elementor-tab-title"><a class="elementor-accordion-title">Área I</a></div>
<div class="elementor-tab-content"><ul><li>No es de un año</li></ul></div></div>"""
        self.assertEqual(plan_hum_unne(html), [
            ("Lógica I", 1), ("Teoría de la Educación", 1), ("Taller inicial: La Educación Inicial", 2)])


class PlanFceUnpTests(unittest.TestCase):
    def test_tabla_por_cuatrimestre_y_anio(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fce_unp

        html = """<h4>Año 1 · 1° Cuatrimestre</h4><table><tr><th>Código</th><th>Asignatura</th><th>Hs sem.</th></tr>
<tr><td>111</td><td>Contabilidad I +</td><td>6</td></tr></table>
<h4>Año 2 · 1° Cuatrimestre</h4><table><tr><td>2101</td><td>Política Económica · A distancia</td><td>4</td></tr></table>"""
        self.assertEqual(plan_fce_unp(html), [("Contabilidad I", 1), ("Política Económica", 2)])

    def test_ciclos_no_son_anios(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fce_unp

        html = """<h4>Ciclo Inicial · 1° Cuatrimestre</h4><table><tr><td>111</td><td>Introducción a la Administración</td></tr></table>"""
        self.assertEqual(plan_fce_unp(html), [])


class PlanNumeradosUnrnTests(unittest.TestCase):
    def test_codigo_y_termino_al_final(self):
        from rumbo_scraper.parsers.planes_sitios import plan_numerados_bajo_anios

        texto = "\n".join([
            "1º AÑO",
            "1   Fundamentos de Ciencias de la Tierra I (GEO1)      6   96",
            "2   Lectura y Escritura Académica I (CM1) SEGUNDO CUATRIMESTRE",
            "2º AÑO",
            "3   Práctica Profesional Supervisada (GEO51) ANUAL     4   64"])
        self.assertEqual(plan_numerados_bajo_anios(texto), [
            ("Fundamentos de Ciencias de la Tierra I", 1), ("Lectura y Escritura Académica I", 1),
            ("Práctica Profesional Supervisada", 2)])


class PlanLsiUnneTests(unittest.TestCase):
    def test_titulo_intermedio_hasta_su_fila(self):
        from rumbo_scraper.parsers.planes_sitios import plan_lsi_unne

        html = """<table><tr><td>N°</td><td>LSI 2023</td><td>Regimen</td></tr><tr><td>PRIMER AÑO</td></tr>
<tr><td>1</td><td>Álgebra</td><td>Cuatrimestral</td></tr><tr><td>SEGUNDO AÑO</td></tr>
<tr><td>2</td><td>Programación Avanzada</td><td>Cuatrimestral</td></tr>
<tr><td>Obtención del título de pregrado Analista Programador Universitario</td></tr><tr><td>TERCER AÑO</td></tr>
<tr><td>3</td><td>Redes de Datos</td><td>Cuatrimestral</td></tr></table>"""
        self.assertEqual(plan_lsi_unne(html), [("Álgebra", 1), ("Programación Avanzada", 2), ("Redes de Datos", 3)])
        self.assertEqual(plan_lsi_unne(html, True), [("Álgebra", 1), ("Programación Avanzada", 2)])

    def test_vet_unne_materia_antes_de_docentes(self):
        from rumbo_scraper.parsers.planes_sitios import plan_vet_unne

        html = "<p>Primer Año</p><p>Bioestadística</p><p>Docentes:</p><p>SANCHEZ, SEBASTIAN - PROFESOR ADJUNTO</p>" \
               "<p>Segundo Año</p><p>Genética</p><p>Docentes:</p><p>X, Y</p>"
        self.assertEqual(plan_vet_unne(html), [("Bioestadística", 1), ("Genética", 2)])

    def test_lineas_unne_con_errata_y_bimestral(self):
        from rumbo_scraper.parsers.planes_sitios import plan_lineas_unne

        html = "<p>PRIMER AÑO</p><p>PRIMER CUATRIMESTRE</p><p>Química General</p><p>SEGUNDO AÑO</p>" \
               "<p>• Química Física II</p><p>(Bimestral)</p><p>TECERO AÑO</p><p>ANUALES</p>" \
               "<p>Modelado Molecular  (Bimestral)</p><p>Otros requisitos</p><p>Inglés</p>"
        self.assertEqual(plan_lineas_unne(html), [("Química General", 1), ("Química Física II", 2), ("Modelado Molecular", 3)])


class PlanUnseSeccionesTests(unittest.TestCase):
    def test_seccion_de_la_carrera(self):
        from rumbo_scraper.parsers.planes_sitios import plan_seccion_fhu_unse

        html = "<p>PROFESORADO EN EDUCACIÓN PARA LA SALUD</p><p>1° AÑO</p><p>1º Cuatrimestre</p><p>Pedagogía.</p>" \
               "<p>2° AÑO</p><p>Didáctica General I</p><p>TECNICATURA EN EDUCACIÓN PARA LA SALUD</p><p>1° AÑO</p><p>Otra</p>"
        self.assertEqual(plan_seccion_fhu_unse(html, "PROFESORADO EN EDUCACIÓN PARA LA SALUD"),
                         [("Pedagogía", 1), ("Didáctica General I", 2)])

    def test_fcf_unse_solo_lineas_con_codigo(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fcf_unse

        html = "<p>Primer Año</p><p>511 Matemática</p><p>Segundo Año</p><p>519 Física</p><p>×</p><p>Close</p><p>Ingresar</p>"
        self.assertEqual(plan_fcf_unse(html), [("Matemática", 1), ("Física", 2)])


class PlanIngUnrcTests(unittest.TestCase):
    def test_con_codigo_y_sin_electivas(self):
        from rumbo_scraper.parsers.planes_sitios import plan_ing_unrc

        filas = "".join(f"<p>04{n:02d} Materia {chr(65 + n)}</p>" for n in range(10))
        html = "<p>PRIMER AÑO</p><p>Primer Cuatrimestre</p>" + filas + \
               "<p>SEGUNDO AÑO</p><p>0626 Laboratorio de Mediciones</p><p>Redes de Acceso E1</p><p>0700 Radio Comunicación E1</p>"
        plan = plan_ing_unrc(html)
        self.assertEqual(plan[-1], ("Laboratorio de Mediciones", 2))
        self.assertEqual(len(plan), 11)


class PlanUaderUnlpamTests(unittest.TestCase):
    def test_fhaycs_corta_en_las_opciones(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fhaycs_uader

        html = "<p>PLAN DE ESTUDIOS</p><p>1º</p><p>Pedagogía. (1º Cuatrimestre)</p><p>2º</p><p>Semiótica. (Anual)</p>" \
               "<p>Seminarios temáticos optativos</p><p>Sistema Braille</p><p>Inglés</p>"
        self.assertEqual(plan_fhaycs_uader(html), [("Pedagogía", 1), ("Semiótica", 2)])

    def test_fhaycs_un_solo_anio_rotulado(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fhaycs_uader

        self.assertEqual(plan_fhaycs_uader("<p>PLAN DE ESTUDIOS</p><p>1º</p><p>Instrumento I. (Anual)</p><p>Instrumento II</p>"), [])

    def test_programas_salud_unlpam(self):
        from rumbo_scraper.parsers.planes_sitios import plan_programas_salud_unlpam

        html = "<p>1°año</p><p>El cuerpo humano</p><p>- (</p><p>rectificación disponible aquí</p><p>)</p>" \
               "<p>2°año</p><p>Geriatría</p><p>Artículo siguiente: Programas Medicina</p><p>Otra cosa</p>"
        self.assertEqual(plan_programas_salud_unlpam(html), [("El cuerpo humano", 1), ("Geriatría", 2)])


class PlanFceUnlpamTests(unittest.TestCase):
    def test_codigo_anio_punto_y_nombre_centrado(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fce_unlpam

        texto = "\n".join([
            "  Año     Cuat.   Cód.           Obligación curricular               Carácter Cursada",
            "                  1.1    Introducción a la Contabilidad              Teórico",
            "                         Historia Económica y Social,",
            "                  1.4                                                 Teórico",
            "                         General y Argentina",
            "                  2.1    Microeconomía                               Teórico     1.1",
            "  Año     Cuat.   Cód.            Obligación curricular                Carácter",
            "                  1.1     Introducción a la Contabilidad"])
        self.assertEqual(plan_fce_unlpam(texto), [
            ("Introducción a la Contabilidad", 1), ("Historia Económica y Social, General y Argentina", 1), ("Microeconomía", 2)])


class PlanUmazaTests(unittest.TestCase):
    def test_semestres_y_anios(self):
        from rumbo_scraper.parsers.planes_sitios import plan_semestres_umaza

        html = "<p>PRIMER SEMESTRE</p><p>Salud Pública</p><p>TERCER SEMESTRE</p><p>Ética y Bioética</p>" \
               "<p>Horas totales Licenciatura: 1200 horas</p><p>Otra</p>"
        self.assertEqual(plan_semestres_umaza(html), [("Salud Pública", 1), ("Ética y Bioética", 2)])
        html = "<p>Primer año</p><p>Química</p><p>PAFU Programa de Actividad Física Universitaria</p>" \
               "<p>Segundo año</p><p>Dermatología</p><p>Título: Podólogo</p>"
        self.assertEqual(plan_semestres_umaza(html), [("Química", 1), ("Dermatología", 2)])


class PlanFiUnmdpTests(unittest.TestCase):
    def test_nombre_centrado_y_seccion_mayuscula(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fi_unmdp

        texto = "\n".join([
            "                                          PRIMER AÑO",
            "  Algebra I-A                          INGM104 96 6 Introducción a la Ciencia y la Ingeniería",
            "  Sistemas de Representación para",
            "                                       ING2104 48     3 Introducción a la Ciencia",
            "  Ingeniería",
            "                                          SEGUNDO AÑO",
            "2 Física A                              INGF101 96 6",
            "                                                      Algebra I-A"])
        self.assertEqual(plan_fi_unmdp(texto), [
            ("Algebra I-A", 1), ("Sistemas de Representación para Ingeniería", 1), ("Física A", 2)])


class PlanUnqPeriodosTests(unittest.TestCase):
    def test_semestres_y_cuatrimestres(self):
        from rumbo_scraper.parsers.planes_sitios import plan_unq_periodos

        html = """<table><tr><td>Primer Semestre</td></tr><tr><td>Lectura y escritura académica</td><td>10</td></tr>
<tr><td>Total de horas 270 hs.</td></tr><tr><td>Tercer Semestre</td></tr>
<tr><td>Terapia Ocupacional</td><td>Fundamentos Teóricos</td><td>8</td><td>4 hs.</td></tr></table>
<table><tr><td>Nº</td><td>Requisitos</td><td>Cursos 2º Cuatrimestre</td><td>Créditos</td></tr>
<tr><td>4</td><td>—</td><td>Audioperceptiva I.</td><td>8</td></tr>
<tr><td>5</td><td>—</td><td>Cursos ofrecidos por el Área de Comunicación</td><td>8</td></tr>
<tr><td></td><td></td><td>Totales</td><td>40</td></tr></table>"""
        self.assertEqual(plan_unq_periodos(html), [
            ("Lectura y escritura académica", 1), ("Fundamentos Teóricos", 2), ("Audioperceptiva I", 1)])


class PlanExactasUnlpTests(unittest.TestCase):
    def test_codigo_siu_por_anio(self):
        from rumbo_scraper.parsers.planes_sitios import plan_exactas_unlp

        texto = "\n".join([
            "                                                     PRIMER AÑO",
            "                                                    Primer semestre",
            "   A0201        Álgebra, Cálculo Numérico y Geometría Analítica              -                   8h",
            "   A0202                        Análisis Matemático I                        -                   8h",
            "                                                    SEGUNDO AÑO",
            "   A0204                                Física I                      A0201-A0202                8h",
            "   A0299        Materia Optativa: 1 a elección",
            "   A0201        Álgebra"])
        self.assertEqual(plan_exactas_unlp(texto), [
            ("Álgebra, Cálculo Numérico y Geometría Analítica", 1), ("Análisis Matemático I", 1), ("Física I", 2)])


class PlanNumeradosUnajTests(unittest.TestCase):
    def test_pieza_que_abre_el_nombre_y_tabla_siguiente(self):
        from rumbo_scraper.parsers.planes_sitios import plan_numerados_bajo_anios

        texto = "\n".join([
            "                                         Primer Año",
            "  1      Taller de Lectura y Escritura    Cuatrimestral      4          NO",
            "         Desarrollo y Sociedad:",
            "  2      problemas y debates            Cuatrimestral         4              ---",
            "         contemporáneos",
            "         Conocimiento Científico y",
            "  3      Metodología de la                Cuatrimestral      4          NO",
            "         Investigación",
            "                                      Segundo Año",
            "  4      Matemática                       Cuatrimestral      4          NO",
            "  1      Optativa A                       Cuatrimestral      4          NO"])
        self.assertEqual([n for n, _ in plan_numerados_bajo_anios(texto)], [
            "Taller de Lectura y Escritura", "Desarrollo y Sociedad: problemas y debates contemporáneos",
            "Conocimiento Científico y Metodología de la Investigación", "Matemática"])

    def test_letras_en_orden(self):
        from rumbo_scraper.parsers.planes_sitios import plan_letras_bajo_anios

        texto = "\n".join(["PRIMER AÑO", " A                 Biología              Cuatrimestral      4",
                           " B              Salud Pública            Cuatrimestral      4", "SEGUNDO AÑO",
                           " C Enfermería en Cuidados Críticos I Cuatrimestral        8"])
        self.assertEqual(plan_letras_bajo_anios(texto), [
            ("Biología", 1), ("Salud Pública", 1), ("Enfermería en Cuidados Críticos I", 2)])



class PlanFahceAniosTests(unittest.TestCase):
    def test_anios_y_corte_en_las_opciones(self):
        from rumbo_scraper.parsers.planes_sitios import plan_fahce_unlp

        html = "<main><p>1º AÑO</p><p>ANÁLISIS MATEMÁTICO I</p><p>2º AÑO</p><p>FÍSICA GENERAL I</p>" \
               "<p>ANÁLISIS DE DATOS (ex Tratamiento de datos)</p><p>MATEMÁTICA III/PROBABILIDADES Y ESTADÍSTICA</p><p>Una OPTATIVA I a elegir entre</p><p>INVESTIGACIÓN EDUCATIVA II</p></main>"
        self.assertEqual(plan_fahce_unlp(html), [("Análisis Matemático I", 1), ("Física General I", 2), ("Análisis de Datos", 2),
                          ("Matemática III/Probabilidades y Estadística", 2)])

    def test_pedazos_de_celda_no_se_leen_por_anio(self):
        from rumbo_scraper.parsers.planes_sitios import _plan_fahce_anios

        html = "<main><p>1º AÑO</p><p>Sociología General</p><p>2º AÑO</p><p>TALLER I (un</p><p>anual- o dos</p></main>"
        self.assertEqual(_plan_fahce_anios(html), [])


class PlanNivelesEnBloquesTests(unittest.TestCase):
    def test_rotulo_en_cualquier_fila_y_el_ultimo_bloque_es_el_nivel_siguiente(self):
        from rumbo_scraper.parsers.planes_sitios import _plan_niveles_en_bloques

        filas = [["", "Cód.", "Asignatura"], ["Ciclo Inicial", "611", "Arquitectura I"], ["Nivel I", "612", "Teoría I"],
                 ["", "", "", "728"], ["Nivel II", "621", "Arquitectura II"], ["", "", ""],
                 [None, "664", "Trabajo Final de Carrera"]]
        self.assertEqual(_plan_niveles_en_bloques(filas),
                         [("Arquitectura I", 1), ("Teoría I", 1), ("Arquitectura II", 2), ("Trabajo Final de Carrera", 3)])

    def test_dos_rotulos_en_un_bloque_no_se_leen(self):
        from rumbo_scraper.parsers.planes_sitios import _plan_niveles_en_bloques

        self.assertEqual(_plan_niveles_en_bloques([["Nivel I", "611", "Arquitectura I"], ["Nivel II", "621", "Arquitectura II"]]), [])


class PlanExactasUnlpNucleosTests(unittest.TestCase):
    TEXTO = """
                                                  PRIMER AÑO
                                              Primer semestre
   A0201           Álgebra, Cálculo Numérico y Geometría               -                   8h
                                   Analítica
   A0202                      Análisis Matemático I                    -                   8h
                                                  SEGUNDO AÑO
   A0207                              Física II                   A0204-A0205              8h
                                                  TERCER AÑO
   Q0201                      Química Orgánica II                   A0212                  8h
                                               NÚCLEO A
                                               CUARTO AÑO
   Q0232                        Análisis Orgánico                   Q0208                   10 h
   Q0304                       Química Ambiental                  A0208-A0213              4h
                                               QUINTO AÑO
   Q0309                          Trabajo Final                        -                    13 h
                                                                                           totales
                                               NÚCLEO B
                                               CUARTO AÑO
   Q0211                        Electroanalítica I                  Q0207                    6h
   Q0304                       Química Ambiental                  A0208-A0213                4h
                                               QUINTO AÑO
   Q0309                          Trabajo Final                        -                    13 h
"""

    def test_nombre_partido_horas_y_solo_lo_que_cursan_todos(self):
        from rumbo_scraper.parsers.planes_sitios import plan_exactas_unlp

        # (A student takes one orientation: what is in only one is not the plan.)
        self.assertEqual(plan_exactas_unlp(self.TEXTO), [
            ("Álgebra, Cálculo Numérico y Geometría Analítica", 1), ("Análisis Matemático I", 1),
            ("Física II", 2), ("Química Orgánica II", 3), ("Química Ambiental", 4), ("Trabajo Final", 5)])



class PlanUnlCuatrimestresTests(unittest.TestCase):
    def test_cuatrimestres_vineta_suelta_y_notas(self):
        from rumbo_scraper.parsers.planes_sitios import plan_unl

        html = ('<p class="meta-carreras">Plan de estudios</p><div>'
                "PRIMER AÑO<br>Primer cuatrimestre<br>•Piano I (Anual)<br>•Percepción musical y entrenamiento<br>auditivo I<br>"
                "SEGUNDO CICLO<br>SEGUNDO AÑO<br>Segundo cuatrimestre<br>Epidemiología general y nutricional<br>•<br>"
                "Ética (segundo cuatrimestre)<br>•Asignatura Optativa I (4 créditos)*<br>•Estatuto del Martillero Público y Corredor<br>"
                "de Comercio.<br>•Tesina<br>Los alumnos deberán acreditar un idioma<br>descarga de archivos</div>")
        self.assertEqual(plan_unl(html), [
            ("Piano I", 1), ("Percepción musical y entrenamiento auditivo I", 1), ("Epidemiología general y nutricional", 2),
            ("Ética", 2), ("Estatuto del Martillero Público y Corredor de Comercio", 2), ("Tesina", 2)])


class PlanUnlamPdfTests(unittest.TestCase):
    CABECERA = """Plan de Estudios
Carrera          (211) - INGENIERÍA MECÁNICA
Duración         5 AÑOS                        Plan/Versión            (1) - 2015-1
Modalidad:       Presencial                    Cantidad de Materias    {n}
 Código                          Materia          Año       Materias Correlativas       H.Sem H.Tot
"""
    FILAS = """  01023 ANALISIS MATEMATICO I                       1                  ---               8.00   128.00
  01031 FISICA I                                    2                 01023              8.00   128.00
Fecha de Impresión: 21-08-2025                                                            Página 1 de 1
"""

    def test_lee_las_filas_si_son_las_que_declara(self):
        from rumbo_scraper.parsers.planes_sitios import plan_unlam_pdf

        self.assertEqual(plan_unlam_pdf(self.CABECERA.format(n=2) + self.FILAS),
                         [("Análisis Matemático I", 1), ("Física I", 2)])

    def test_si_lista_menos_de_las_que_declara_no_se_lee(self):
        from rumbo_scraper.parsers.planes_sitios import plan_unlam_pdf

        self.assertEqual(plan_unlam_pdf(self.CABECERA.format(n=31) + self.FILAS), [])


class PlanTablasUnajTests(unittest.TestCase):
    def test_nota_al_pie_numeracion_y_anios(self):
        import tempfile, os
        from unittest import mock
        from rumbo_scraper.parsers import planes_sitios as p

        tablas = [[["Primer Año", "", "", ""], ["1", "Matemática", "4", "NO"], ["2", "Taller trabajo integrador (2)", "2", "NO"],
                   ["Segundo Año", "", "", ""], ["3", "Biología General", "6", "1"]]]

        class Pagina:
            def extract_tables(self):
                return tablas

        class Pdf:
            pages = [Pagina()]
            def __enter__(self): return self
            def __exit__(self, *a): return False

        with mock.patch("pdfplumber.open", return_value=Pdf()):
            self.assertEqual(p.plan_tablas_unaj("x.pdf"), [("Matemática", 1), ("Taller trabajo integrador", 1), ("Biología General", 2)])
            tablas[0][4][0] = "5"  # a number missing: not read whole
            self.assertEqual(p.plan_tablas_unaj("x.pdf"), [])


class PlanIngenieriaUnlamTests(unittest.TestCase):
    PAGINA = ("<p>Primer año</p><table><tr><td>2619</td><td>Programación Básica I</td><td>1C</td></tr>"
              "<tr><td>2620</td><td>Informática General</td><td>1C</td></tr></table>"
              "<p>Segundo año</p><table><tr><td>2625</td><td>Programación Web II</td><td>3C</td></tr></table>")

    def test_lee_las_tablas_bajo_cada_anio(self):
        from rumbo_scraper.parsers.planes_sitios import plan_ingenieria_unlam

        self.assertEqual(plan_ingenieria_unlam(self.PAGINA),
                         [("Programación Básica I", 1), ("Informática General", 1), ("Programación Web II", 2)])

    def test_un_anio_salteado_no_se_lee(self):
        from rumbo_scraper.parsers.planes_sitios import plan_ingenieria_unlam

        self.assertEqual(plan_ingenieria_unlam(self.PAGINA.replace("Segundo año", "Tercer año")), [])


class PlanDocxCuatrimestresTests(unittest.TestCase):
    def _docx(self, filas, duracion="3 años"):
        import io, tempfile, zipfile

        def celda(t):
            return f"<w:tc><w:p><w:r><w:t>{t}</w:t></w:r></w:p></w:tc>"
        cuerpo = f"<w:p><w:r><w:t>Duración de la Carrera</w:t></w:r></w:p><w:p><w:r><w:t>{duracion}</w:t></w:r></w:p><w:tbl>"
        cuerpo += "".join("<w:tr>" + "".join(celda(c) for c in f) + "</w:tr>" for f in filas) + "</w:tbl>"
        xml = ('<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
               f"<w:body>{cuerpo}</w:body></w:document>")
        ruta = tempfile.NamedTemporaryFile(suffix=".docx", delete=False).name
        with zipfile.ZipFile(ruta, "w") as z:
            z.writestr("word/document.xml", xml)
        return ruta

    FILAS = [["Cód.", "Asignaturas"], ["Primer cuatrimestre"], ["1", "Organización Industrial"], ["Segundo cuatrimestre"],
             ["2", "Física General"], ["Tercer cuatrimestre"], ["3", "Electrotecnia"], ["Cuarto cuatrimestre"], ["4", "Mecánica"],
             ["Quinto cuatrimestre"], ["5", "Idioma Nivel II"], ["Sexto cuatrimestre"], ["6", "Asignaturas Optativas, Electivas y/o Afines"],
             ["", "Trabajo Final"]]

    def test_dos_cuatrimestres_por_anio_sin_el_casillero_de_optativas(self):
        from rumbo_scraper.parsers.planes_sitios import plan_docx_cuatrimestres

        self.assertEqual(plan_docx_cuatrimestres(self._docx(self.FILAS)), [
            ("Organización Industrial", 1), ("Física General", 1), ("Electrotecnia", 2), ("Mecánica", 2),
            ("Idioma Nivel II", 3), ("Trabajo Final", 3)])

    def test_si_no_llega_a_la_duracion_declarada_no_se_lee(self):
        from rumbo_scraper.parsers.planes_sitios import plan_docx_cuatrimestres

        self.assertEqual(plan_docx_cuatrimestres(self._docx(self.FILAS, duracion="4 años")), [])

    def test_el_verificador_lee_el_texto_de_un_word(self):
        from rumbo_scraper.database.verificar_catalogo import _texto_del_docx

        texto = _texto_del_docx(open(self._docx(self.FILAS), "rb").read())
        self.assertIn("Organización Industrial", texto)
        self.assertIn("Trabajo Final", texto)


class PlanUnlarOcrTests(unittest.TestCase):
    TEXTO = """ANEXO UNICO - ORDENANZA N" 206
PLAN DE ESTUDIOS CARRERA GEOLOGÍA
Primer año
01. Geología general (Anual 120 hs.)
La Tierra en el cosmos. El tiempo en geología.
02. Tecnologías de la computación aplicadas a la geología I (1º cuatrimestre, 60 hs.)
Informática. Concepto.
Lic. Eduardo D. Varas
Secretario Relator Técnico
Segundo año
03. Geomorfología (1º Cuatrimestre, 105 hs.)
Génesis y características de las geoformas.
"""

    def test_asignaturas_numeradas_bajo_cada_anio(self):
        from rumbo_scraper.parsers.planes_sitios import plan_unlar_ocr

        self.assertEqual(plan_unlar_ocr(self.TEXTO), [
            ("Geología general", 1), ("Tecnologías de la computación aplicadas a la geología I", 1), ("Geomorfología", 2)])

    def test_un_numero_perdido_no_se_lee(self):
        from rumbo_scraper.parsers.planes_sitios import plan_unlar_ocr

        self.assertEqual(plan_unlar_ocr(self.TEXTO.replace("03. Geomorfología", "04. Geomorfología")), [])


class PlanUndecColumnasTests(unittest.TestCase):
    def test_columnas_por_anio_con_el_cuatrimestre_en_otra_linea(self):
        from unittest import mock
        from rumbo_scraper.parsers import planes_sitios as p

        def w(texto, x0, top, ancho=60):
            return {"text": texto, "x0": x0, "x1": x0 + ancho, "top": top}

        palabras = [w("1er", 380, 10), w("año", 450, 10), w("2do", 1110, 10), w("año", 1180, 10),
                    w("INTRODUCCIÓN", 140, 40, 200), w("A", 350, 40, 20), w("LA", 380, 40, 30), w("BIOLOGÍA", 420, 40, 100), w("-", 530, 40, 10),
                    w("1º", 560, 46, 20), w("cuatrimestre", 590, 46, 120),
                    w("MICROBIOLOGÍA", 880, 40, 200), w("AGRÍCOLA", 1090, 40, 100),
                    w("1º", 880, 70, 20), w("cuatrimestre", 910, 70, 120),
                    w("OPTATIVA", 880, 100, 100), w("I", 990, 100, 10), w("-", 1010, 100, 10), w("Anual", 1030, 100, 50)]

        class Pagina:
            def extract_words(self, **kw):
                return palabras

        class Pdf:
            pages = [Pagina()]
            def __enter__(self): return self
            def __exit__(self, *a): return False

        with mock.patch("pdfplumber.open", return_value=Pdf()):
            self.assertEqual(p.plan_undec_columnas("x.pdf"), [("Introducción a la Biología", 1), ("Microbiología Agrícola", 2)])


class PlanIusmProgramaTests(unittest.TestCase):
    def _pagina(self):
        def w(texto, x0, top):
            return {"text": texto, "x0": x0, "top": top, "bottom": top + 8}
        return [w("PRIMER", 280, 40), w("AÑO", 330, 40), w("Cód", 62, 60), w("Asignaturas", 100, 60), w("Régimen", 230, 60),
                w("01", 65, 100), w("Derecho", 100, 95), w("Naval", 100, 105),
                w("02", 65, 125), w("Matemática", 100, 125), w("Anual", 228, 125),
                w("CARGA", 100, 150), w("HORARIA", 140, 150), w("SEGUNDO", 280, 160), w("AÑO", 330, 160),
                w("03", 65, 200), w("TRABAJO", 100, 200), w("FINAL", 150, 200)]

    def test_nombres_centrados_en_su_codigo(self):
        from rumbo_scraper.parsers.planes_sitios import _plan_iusm_paginas

        self.assertEqual(_plan_iusm_paginas([self._pagina()]), [("Derecho Naval", 1), ("Matemática", 1), ("Trabajo Final", 2)])

    def test_una_celda_que_no_queda_centrada_no_se_lee(self):
        from rumbo_scraper.parsers.planes_sitios import _plan_iusm_paginas

        pagina = [p for p in self._pagina() if p["text"] != "Naval"]
        self.assertEqual(_plan_iusm_paginas([pagina]), [])


class PlanUcamiPalabrasTests(unittest.TestCase):
    def test_columnas_bajo_cada_anio_sin_optativas(self):
        from rumbo_scraper.parsers.planes_sitios import _plan_ucami_palabras

        def w(texto, x0, top):
            return {"text": texto, "x0": x0, "top": top}
        palabras = [w("-", 280, 20), w("Anatomía", 285, 20), w("Funcional", 330, 20), w("e", 370, 20),
                    w("Imagenológica", 287, 28), w("-", 280, 38), w("Bioquímica", 285, 38), w("-", 280, 48), w("Inglés", 285, 48), w("I", 310, 48),
                    w("-", 280, 120), w("Fisiología", 285, 120), w("-", 280, 130), w("Optativa", 285, 130), w("I", 320, 130),
                    w("-", 280, 140), w("Biofísica", 285, 140), w("-", 280, 150), w("Genética", 285, 150),
                    w("Campus", 280, 220)]
        self.assertEqual(_plan_ucami_palabras(palabras, [(1, 280.0, 10.0), (2, 280.0, 110.0)]), [
            ("Anatomía Funcional e Imagenológica", 1), ("Bioquímica", 1), ("Inglés I", 1),
            ("Fisiología", 2), ("Biofísica", 2), ("Genética", 2)])


class PlanIugnaTests(unittest.TestCase):
    TEXTO = """Perfil del egresado
Plan de estudio
Primer año
NÚMERO ASIGNATURA RÉGIMEN CARGA SEMANAL CARGA TOTAL CORRELATIVIDADES
01 Ética y Derechos Humanos Cuatrimestral 2 32 -
59 Contabilidad Pública Anual 3 96 -
Segundo año
14 Química Analítica 1º C 3 48 203
Carga horaria total: 176 horas reloj
"""

    def test_lee_las_filas_cuando_las_horas_suman_el_total(self):
        from rumbo_scraper.parsers.planes_sitios import plan_iugna

        self.assertEqual(plan_iugna(self.TEXTO), [("Ética y Derechos Humanos", 1), ("Contabilidad Pública", 1), ("Química Analítica", 2)])

    def test_un_nombre_que_sigue_en_el_renglon_siguiente(self):
        from rumbo_scraper.parsers.planes_sitios import plan_iugna

        texto = self.TEXTO.replace("59 Contabilidad Pública Anual 3 96 -\n", "59 Comunicación en las Intervenciones de Anual 3 96 -\n        Gendarmería Nacional\n")
        self.assertIn(("Comunicación en las Intervenciones de Gendarmería Nacional", 1), plan_iugna(texto))

    def test_si_falta_una_fila_las_horas_no_suman(self):
        from rumbo_scraper.parsers.planes_sitios import plan_iugna

        self.assertEqual(plan_iugna(self.TEXTO.replace("59 Contabilidad Pública Anual 3 96 -\n", "")), [])

    def test_las_ligaduras_sin_unicode_por_el_ancho_del_glifo(self):
        from rumbo_scraper.parsers.ligaduras import ROTA, _letras

        self.assertEqual(_letras("ABC+Calibri", 0.557, "co"), "ti")
        self.assertEqual(_letras("ABC+Calibri", 0.529, "sica"), "fí")
        self.assertEqual(_letras("ABC+Calibri-Bold", 0.585, "tulo"), "tí")
        self.assertEqual(_letras("ABC+Arial", 0.557, "co"), ROTA)


class PlanEnDriveAvaladoTests(unittest.TestCase):
    ID = "1NrsbvQGvnU5Ee6a-9Xgq-z7EC-UAHUOV"

    def _fuentes(self, html):
        class Fuentes:
            def leer(self, url, avalada=False):
                return {"ok": True, "html": html, "texto": ""}
        return Fuentes()

    def test_solo_si_la_pagina_oficial_enlaza_ese_archivo(self):
        from rumbo_scraper.database.planes_manuales import enlazado_desde_la_universidad

        link = f"https://drive.google.com/file/d/{self.ID}/view?usp=drive_link"
        pagina = "https://ingresantes.uader.edu.ar/node/19"
        self.assertEqual(enlazado_desde_la_universidad(link, pagina, "https://uader.edu.ar", self._fuentes(f'<a href="{link}">Plan</a>')),
                         f"https://drive.google.com/uc?export=download&id={self.ID}")
        self.assertIsNone(enlazado_desde_la_universidad(link, pagina, "https://uader.edu.ar", self._fuentes("<p>sin enlace</p>")))
        self.assertIsNone(enlazado_desde_la_universidad(link, "https://otro.com/p", "https://uader.edu.ar", self._fuentes(link)))
        self.assertIsNone(enlazado_desde_la_universidad("https://ejemplo.com/plan.pdf", pagina, "https://uader.edu.ar", self._fuentes(link)))

    def test_filas_de_uader_con_menos_de_las_que_muestra_el_texto_no_se_leen(self):
        from rumbo_scraper.parsers.planes_sitios import _plan_uader_paginas

        def w(texto, x0, top):
            return {"text": texto, "x0": x0, "top": top}
        pagina = {"palabras": [w("Bioquímica", 100, 50), w("Anual", 300, 50), w("Teoría", 100, 70), w("Social", 100, 90), w("Anual", 300, 80)],
                  "titulos": [(1, 30)], "requisitos": []}
        self.assertEqual(_plan_uader_paginas([pagina], 2), [("Bioquímica", 1), ("Teoría Social", 1)])
        self.assertEqual(_plan_uader_paginas([pagina], 3), [])


class PlanUnisalTests(unittest.TestCase):
    def test_un_programa_empieza_en_el_codigo_1_y_sus_codigos_van_enteros(self):
        from rumbo_scraper.parsers.planes_sitios import _plan_unisal_filas

        tabla = ("PRIMER AÑO", [["1° CUATRIMESTRE", None, None], ["1 P", "SICOLOGÍA GENERAL", "Cuatrimestral"],
                                ["I\n2\nE", "NGLÉS\nSCRITO", "Cuatrimestral"], ["SEGUNDO AÑO", None, None],
                                ["3", "DERECHO ADMINISTRA-\nTIVO", "Anual"], ["4", "ELECTIVA I", "Cuatrimestral"],
                                ["5", "EXAMEN DE IDIOMA", "—"]])
        self.assertEqual(_plan_unisal_filas([tabla]),
                         [[("Psicología General", 1), ("Inglés Escrito", 1), ("Derecho Administrativo", 2)]])
        self.assertEqual(_plan_unisal_filas([("PRIMER AÑO", [["1", "Álgebra", "Anual"], ["3", "Física", "Anual"]])]), [])
