import unittest

from rumbo_scraper.parsers import planes_posgrado_sitios as L


class PlanesDePosgradoPorSitio(unittest.TestCase):
    def test_derecho_uba_resolves_the_plan_against_base(self):
        html = '<base href="https://www.derecho.uba.ar" /><a href="academica/posgrados/x_plan.php">Plan de estudios</a>'
        self.assertEqual(L.url_derecho_uba(html, "https://www.derecho.uba.ar/academica/posgrados/x.php"), "https://www.derecho.uba.ar/academica/posgrados/x_plan.php")


    def test_derecho_uba_table(self):
        filas = "".join(f"<tr><td>{n}</td><td>30</td></tr>" for n in ("Contratos", "Sociedades", "Derechos reales", "Arbitraje"))
        html = f"<title>Plan de estudios</title><table><tr><td>Asignaturas</td><td>Horas</td></tr>{filas}<tr><td>Total</td><td>120</td></tr></table>"
        self.assertEqual(L.plan_derecho_uba(html), ["Contratos", "Sociedades", "Derechos reales", "Arbitraje"])


    def test_lines_with_hours_leave_the_optional_out(self):
        lineas = ["Seminarios obligatorios", "Teoría social - 32 hs.", "Historiografía - 32 hs.", "Taller de campo (48 horas)",
                  "Epistemología - 32 hs.", "Seminarios optativos", "Urbanismo - 32 hs."]
        self.assertEqual(L._con_horas(lineas), ["Teoría social", "Historiografía", "Taller de campo", "Epistemología"])


    def test_document_table_without_electives(self):
        tabla = [["Asignatura", "Carácter"], ["1. Metodología", "Obligatoria"], ["2. Historia", "Obligatoria"],
                 ["3. Teoría del delito", "Obligatoria"], ["4. Penología", "Obligatoria"], ["5. Cárceles", "Electiva"]]
        self.assertEqual(L._columna_pdf([tabla]), ["Metodología", "Historia", "Teoría del delito", "Penología"])


    def test_a_module_heading_broken_over_the_line_gives_nothing(self):
        texto = "Módulo I. Administración y Estado\nMódulo II. Burocracia y decisión\nMódulo III. Controles de la acción\nMódulo IV. Vínculos con el mercado:\n"
        self.assertEqual(L._modulos(texto), [])


if __name__ == "__main__":
    unittest.main()
