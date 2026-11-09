import unittest

from rumbo_scraper.database.planes_ia import a_renglones, enlace_candidato, respuesta_a_materias


class PlanesIa(unittest.TestCase):
    def test_lee_el_json_aunque_venga_con_texto_alrededor(self):
        salida = 'Acá va:\n{"completo": true, "materias": [{"anio": 1, "nombre": "Álgebra"}, {"anio": 2, "nombre": " Física  II "}], "motivo": ""}'
        self.assertEqual(respuesta_a_materias(salida), ([("Álgebra", 1), ("Física II", 2)], ""))

    def test_un_plan_no_completo_no_da_materias(self):
        materias, motivo = respuesta_a_materias('{"completo": false, "materias": [], "motivo": "es otra carrera"}')
        self.assertEqual((materias, motivo), ([], "es otra carrera"))

    def test_sin_json_o_con_anios_mezclados_no_se_toma(self):
        self.assertEqual(respuesta_a_materias("no sé")[0], [])
        mezcla = '{"completo": true, "materias": [{"anio": 1, "nombre": "A"}, {"anio": null, "nombre": "B"}]}'
        self.assertEqual(respuesta_a_materias(mezcla)[0], [])

    def test_el_enlace_armado_por_un_script_no_sirve(self):
        self.assertIsNone(enlace_candidato("plan_en_otra_pagina", "https://a", "https://a/' + result_alt[e].archivo + '.pdf"))
        self.assertEqual(enlace_candidato("pdf_con_texto", "https://a", "https://a/plan.pdf"), "https://a/plan.pdf")
        self.assertEqual(enlace_candidato("plan_en_pagina", "https://a/carrera", ""), "https://a/carrera")
        self.assertIsNone(enlace_candidato("js", "https://a", ""))

    def test_renglones_con_y_sin_anio(self):
        self.assertEqual(a_renglones([("A", 1), ("B", 2)]), "1 | A\n2 | B")
        self.assertEqual(a_renglones([("A", None)]), "A")


class CuotaDiaria(unittest.TestCase):
    def test_el_tope_baja_con_lo_gastado_y_se_renueva_cada_dia(self):
        import json
        import tempfile
        from datetime import date, timedelta
        from pathlib import Path

        from rumbo_scraper.database import planes_ia

        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "cuota.json"
            self.assertEqual(planes_ia.cuota_de_hoy(100, ruta), 100)
            planes_ia.DIARIO = 100
            planes_ia.gastar_cuota(30, ruta)
            planes_ia.gastar_cuota(25, ruta)
            self.assertEqual(planes_ia.cuota_de_hoy(100, ruta), 45)
            ruta.write_text(json.dumps({"fecha": str(date.today() - timedelta(days=1)), "usadas": 99}))
            self.assertEqual(planes_ia.cuota_de_hoy(100, ruta), 100)


class LecturaOptimizada(unittest.TestCase):
    def test_el_sobre_de_la_sesion(self):
        from rumbo_scraper.database.planes_ia import leer_sobre

        self.assertEqual(leer_sobre('{"result": "{\\"ok\\": 1}", "is_error": false}'), ('{"ok": 1}', ""))
        self.assertEqual(leer_sobre('{"result": "Not logged in", "is_error": true}'), ("", "Not logged in"))
        self.assertEqual(leer_sobre("no json")[1], "la sesión no devolvió JSON")

    def test_los_caracteres_invalidos_no_rompen_el_envio(self):
        from rumbo_scraper.database.planes_ia import _sin_invalidos

        _sin_invalidos("Materia \ud83d rara").encode("utf-8")

    def test_descarta_sin_gastar_lo_que_no_nombra_la_carrera_o_no_es_un_plan(self):
        from rumbo_scraper.database.planes_ia import vale_la_pena

        plan = "Licenciatura en Enfermería. Plan de estudios. Primer año: Anatomía. Segundo año: Fisiología. Asignaturas."
        self.assertEqual(vale_la_pena(plan, "Licenciatura en Enfermería"), "")
        self.assertIn("no nombra", vale_la_pena(plan, "Licenciatura en Geología"))
        self.assertIn("no parece", vale_la_pena("Enfermería: contacto, teléfono y novedades", "Licenciatura en Enfermería"))

    def test_recorta_desde_donde_empieza_el_plan(self):
        from rumbo_scraper.database.planes_ia import recortar

        texto = "x" * 1000 + " Primer año Anatomía " + "y" * 1000
        self.assertEqual(recortar(texto, 5000), texto)
        corto = recortar("z" * 3000 + " Primer año Anatomía " + "y" * 3000, 1500)
        self.assertIn("Primer año Anatomía", corto)
        self.assertLessEqual(len(corto), 1500)


class FiltroConLaDireccion(unittest.TestCase):
    def test_la_direccion_que_nombra_la_carrera_o_dice_plan_no_se_descarta(self):
        from rumbo_scraper.database.planes_ia import vale_la_pena

        sin_nombre = "Primer año: Anatomía. Segundo año: Fisiología. Tercer año: Asignaturas."
        self.assertEqual(vale_la_pena(sin_nombre, "Medicina", "https://u.edu.ar/carreras/medicina"), "")
        self.assertIn("no nombra", vale_la_pena(sin_nombre, "Medicina", "https://u.edu.ar/carreras/abogacia"))
        self.assertEqual(vale_la_pena("Medicina. Texto muy breve.", "Medicina", "https://u.edu.ar/Plan-Medicina.pdf"), "")
