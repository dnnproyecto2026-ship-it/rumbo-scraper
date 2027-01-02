import unittest

from rumbo_scraper.paises.mallas_udec import ROMANOS, SIN_CARGAR, _limpia, malla


def p(texto, x0, top, ancho=12):
    return {"text": texto, "x0": x0, "x1": x0 + ancho, "top": top, "bottom": top + 6}


class Udec(unittest.TestCase):
    def setUp(self):
        self.palabras, self.cajas = [p("Información", 429, 344)], []
        for n in range(4):
            x = 70 + 47 * n
            self.palabras += [p("SEM", x + 10, 134), p(ROMANOS[n], x + 23, 134, 6)]
            self.cajas.append({"x0": x, "x1": x + 45, "top": 145, "bottom": 170, "width": 45, "height": 25})

    def test_una_materia_por_caja(self):
        textos = [q for n in range(4) for q in (p("Cálculo", 75 + 47 * n, 150, 22), p("II", 100 + 47 * n, 150, 5))]
        self.assertEqual(malla(self.palabras + textos, self.cajas), {n: ["Cálculo II"] for n in range(1, 5)})

    def test_palabra_fuera_o_semestre_vacio(self):
        textos = [p("Física", 75 + 47 * n, 150) for n in range(4)]
        self.assertEqual(malla(self.palabras + textos, self.cajas[:3]), {})
        self.assertEqual(malla(self.palabras + textos[:3], self.cajas), {})

    def test_palabra_debajo_de_las_cajas(self):
        textos = [p("Física", 75 + 47 * n, 150) for n in range(4)] + [p("Ética", 75, 190)]
        self.assertEqual(malla(self.palabras + textos, self.cajas), {})

    def test_el_ultimo_semestre_solo_con_el_trabajo_de_titulacion(self):
        textos = [p("Física", 75 + 47 * n, 150) for n in range(3)]
        ancha = {"x0": 164, "x1": 256, "top": 180, "bottom": 204, "width": 92, "height": 24}
        titulo = [p("Trabajo", 180, 190), p("de", 194, 190, 5), p("Titulación", 201, 190, 20)]
        self.assertEqual(malla(self.palabras + textos + titulo, self.cajas[:3] + [ancha]), {n: ["Física"] for n in range(1, 4)})
        otra = [p("Taller", 180, 190), p("Anual", 194, 190)]
        self.assertEqual(malla(self.palabras + textos + otra, self.cajas[:3] + [ancha]), {})

    def test_informacion_dentro_de_una_materia_no_es_el_pie(self):
        textos = [p("Información", 75 + 47 * n, 150, 30) for n in range(4)] + [p("Física", 75, 185)]
        abajo = {**self.cajas[0], "top": 180, "bottom": 204}
        self.assertEqual(malla(self.palabras + textos, self.cajas + [abajo])[1], ["Información", "Física"])

    def test_caja_sin_palabras(self):  # its name is a drawing
        textos = [p("Física", 75 + 47 * n, 150) for n in range(4)]
        self.assertEqual(malla(self.palabras + textos, self.cajas + [{**self.cajas[0], "top": 180, "bottom": 204}]), {})

    def test_sin_cargar(self):
        for nombre in ("Electivo", "Asignatura Electiva", "Complementario", "Práctica Profesional en la Especialidad", "Memoria de Título",
                       "Práctica III: Gira de Estudios", "Proyecto de Título"):
            self.assertTrue(SIN_CARGAR.match(nombre), nombre)
        for nombre in ("Práctica de la Investigación I", "Taller de Investigación I", "Electricidad", "Seminario de Historia",
                       "Práctica y Dirección Coral I", "Complemento de Física I (Mecánica y Fluidos)"):
            self.assertFalse(SIN_CARGAR.match(nombre), nombre)

    def test_limpia(self):
        self.assertEqual(["Cálculo II", "Taller I", "Modernidad-Postmodernidad", "Biología celular"],
                         [_limpia(m) for m in ("Cálculo lI", "Taller l", "Modernidad- Postmodernidad", "Biología celular")])


if __name__ == "__main__":
    unittest.main()
