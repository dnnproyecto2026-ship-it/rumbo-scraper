import unittest

from rumbo_scraper.parsers import ocr

COLUMNAS = """PLAN DE ESTUDIOS
Primeraño
o Sistema de información contable
o Matemática
o Principios de derecho
o Administración general
o Historia económica y social
o Filosofía
O Derecho comercial
O Contabilidad gerencial
O Microeconomía
O Estadística inferencial
Tercer año
O Comercialización
O Finanzas de empresas
O Informática aplicada
O Investigación operativa
O Macroeconomía
O Recursos humanos
O Optativa I
Optativa 1 - Complementación de
O Análisis Sector Bancos
ALCANCES DEL TÍTULO
O Asesorar y diseñar las funciones directivas
"""
PLANO = """PLAN DE ESTUDIOS O Calidad Total
Segundo año
O Derecho comercial oEmprendedorismo / Desarrollo
O Contabilidad gerencial Emprendedor
"""
NOMBRES = {"Sistema de información contable", "Matemática", "Principios de derecho", "Administración general",
           "Administracion general", "Historia económica y social", "Filosofía", "Derecho comercial", "Contabilidad gerencial",
           "Microeconomía", "Estadística inferencial", "Comercialización", "Finanzas de empresas", "Informática aplicada",
           "Investigación operativa", "Macroeconomía", "Recursos humanos"}


class OcrPorColumnas(unittest.TestCase):
    def test_el_rotulo_pegado_se_separa(self):
        self.assertEqual(ocr.normalizar_rotulos("Primeraño\nCuarto año ODiagnosticar algo").splitlines(),
                         ["Primer año", "Cuarto año", "ODiagnosticar algo"])

    def test_el_rotulo_perdido_vuelve_antes_de_su_fila(self):
        unido = ocr.unir_rotulos(COLUMNAS, PLANO).splitlines()
        self.assertEqual(unido[unido.index("Segundo año") + 1], "O Derecho comercial")
        self.assertLess(unido.index("Primer año"), unido.index("Segundo año"))
        self.assertLess(unido.index("Segundo año"), unido.index("Tercer año"))

    def test_el_plan_se_corta_en_las_optativas_y_en_otra_seccion(self):
        voc = ocr.vocabulario(NOMBRES)
        plan = ocr.plan_escaneado(ocr.unir_rotulos(COLUMNAS, PLANO), voc)
        self.assertEqual(len(plan), 16)
        self.assertEqual({a for _, a in plan}, {1, 2, 3})
        self.assertNotIn("Análisis Sector Bancos", [n for n, _ in plan])

    def test_de_dos_formas_de_escribir_un_nombre_gana_la_que_tiene_tildes(self):
        self.assertEqual(ocr.vocabulario({"Administracion general", "Administración general"})[ocr.comparison_key("Administración general")],
                         "Administración general")

    def test_la_vineta_leida_como_letra_no_queda_en_el_nombre(self):
        self.assertEqual(ocr._candidata("C Investigación Operativa"), "Investigación Operativa")


if __name__ == "__main__":
    unittest.main()


class PlanDeFilas(unittest.TestCase):
    TEXTO = "\n".join(
        ["PLAN DE ESTUDIOS", "Primer año"] + [f"{n}   Materia numero{chr(96 + n)} de prueba   -   Cuatrimestral" for n in range(1, 5)]
        + ["Segundo año"] + [f"{n}   Otra materia{chr(96 + n)} de estudio   {n - 1}   Anual" for n in range(5, 9)])

    def test_filas_numeradas_bajo_rotulos_de_anio(self):
        plan = ocr.plan_de_filas(self.TEXTO)
        self.assertEqual(len(plan), 8)
        self.assertEqual({a for _, a in plan}, {1, 2})

    def test_un_salto_en_la_numeracion_no_se_toma(self):
        self.assertEqual(ocr.plan_de_filas(self.TEXTO.replace("\n6   ", "\n9   ")), [])

    def test_una_fila_ilegible_no_se_toma(self):
        self.assertEqual(ocr.plan_de_filas(self.TEXTO.replace("Materia numeroa", "ťýƩōǽĚýĚōŻŰ")), [])

    def test_una_fila_sin_rotulo_de_anio_antes_no_cuenta_y_el_plan_no_arranca_en_uno(self):
        self.assertEqual(ocr.plan_de_filas("\n".join(self.TEXTO.splitlines()[:1] + self.TEXTO.splitlines()[2:])), [])
