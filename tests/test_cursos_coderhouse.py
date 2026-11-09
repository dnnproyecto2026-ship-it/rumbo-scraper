import unittest

from rumbo_scraper.spiders.cursos_coderhouse import ficha

PAGINA = """<html><script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"WebPage",
"name":"Curso de AI Automation","description":"Automatizá procesos con IA."}]}</script>
<h1>AI Automation</h1><div>DETALLES DEL CURSO: Nivel: Avanzado Duración: 10 semanas Módulos: 10 EN VIVO | | 1 clase semanal de 2 hs
Ver requisitos DIRECTOR/A DE CARRERA: Nahuel Rubio ex VP of AI Engineering AL FINALIZAR, PODRÁS: AL FINALIZAR, PODRÁS:
Relevar procesos con usuarios reales. Construir sistemas de IA en producción. Inicio Cursos</div></html>"""


class CursosCoderhouse(unittest.TestCase):
    def test_lee_la_ficha_del_curso(self):
        f = ficha(PAGINA, "https://www.coderhouse.com/ar/cursos/ai-automation")
        self.assertEqual((f["tipo"], f["nombre"], f["nivel"], f["duracion_semanas"], f["modulos"]),
                         ("curso", "Curso de AI Automation", "Avanzado", 10, 10))
        self.assertEqual(f["frecuencia"], "1 clase semanal de 2 hs")
        self.assertTrue(f["en_vivo"])
        self.assertEqual(f["director"], "Nahuel Rubio ex VP of AI Engineering")
        self.assertEqual(f["al_finalizar"], ["Relevar procesos con usuarios reales.", "Construir sistemas de IA en producción."])

    def test_una_pagina_sin_detalles_no_es_un_curso(self):
        self.assertIsNone(ficha("<html><h1>Blog</h1></html>", "https://www.coderhouse.com/ar/cursos/x"))
