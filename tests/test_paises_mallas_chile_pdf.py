import unittest
from pathlib import Path
from unittest.mock import patch

from rumbo_scraper.paises.mallas_chile_pdf import _legible, _nombre, _palabras_de_poppler, malla_autonoma, malla_uss


def p(texto, x0, top, size=5.5, ancho=20):
    return {"text": texto, "x0": x0, "x1": x0 + ancho, "top": top, "bottom": top + size, "size": size}


class Uss(unittest.TestCase):
    def setUp(self):
        self.base = [q for n in range(4) for q in (p(f"0{n + 1}", 125 + 90 * n, 93, 11), p("Semestre", 125 + 90 * n, 104, 6))]
        self.pie = [p("GRADO", 300, 400, 8), p("ACADÉMICO:", 325, 400, 8)]

    def test_renglones_seguidos_son_una_materia(self):
        cuerpo = [q for n in range(4) for q in (p("Taller", 100 + 90 * n, 128), p("Uno", 100 + 90 * n, 134.6), p("Ética", 100 + 90 * n, 160))]
        cuerpo += [p("Formación", 22, 128), p("H", 260, 300, 3.8, 3)]
        self.assertEqual(malla_uss(self.base + cuerpo + self.pie), {n: ["Taller Uno", "Ética"] for n in range(1, 5)})

    def test_semestre_vacio(self):
        self.assertEqual(malla_uss(self.base + [p("Taller", 100, 128)] + self.pie), {})


class Legible(unittest.TestCase):
    def test_letras_sueltas(self):
        self.assertFalse(_legible({1: ["U n i d a d de Investigación II"]}))
        self.assertTrue(_legible({1: ["Taller de Animación II", "Educación y TIC"]}))


class Marcas(unittest.TestCase):
    def test_marcas_de_la_autonoma_no_son_nombre(self):
        self.assertEqual(_nombre([p("Título", 100, 100), p("Bimestral", 100, 107)]), "Título")
        self.assertEqual(_nombre([p("Práctica", 100, 100), p("Ev", 100, 107), p("Ciclo", 122, 107), p("Bimestral", 100, 114)]), "Práctica")
        self.assertEqual(_nombre([p("Ciclo", 100, 100), p("Vital", 122, 100)]), "Ciclo Vital")


class Poppler(unittest.TestCase):
    def test_conserva_los_numeros_romanos(self):
        def w(texto, ancho, alto):
            return f'<word xMin="10.0" yMin="10.0" xMax="{10 + ancho}.0" yMax="{10 + alto}.0">{texto}</word>'
        with patch("rumbo_scraper.paises.mallas_chile_pdf.subprocess.run") as run:
            run.return_value.stdout = w("Química", 24, 8) + w("II", 3, 8) + w("INTEGRATIVO", 5, 60) + w("HITO", 8, 13)
            self.assertEqual([p["text"] for p in _palabras_de_poppler(Path("x.pdf"), 1)], ["Química", "II"])


class Nombre(unittest.TestCase):
    def test_numero_romano_pegado(self):
        self.assertEqual(_nombre([p("ContextoI", 10, 10)]), "Contexto I")
        self.assertEqual(_nombre([p("Electivo", 10, 10), p("lI", 40, 10)]), "Electivo lI")


class Autonoma(unittest.TestCase):
    def setUp(self):
        self.palabras = [p(str(n + 1), 150 + 90 * n, 155, 13.5) for n in range(4)]
        self.cajas = [{"x0": 118 + 90 * n, "x1": 203 + 90 * n, "top": 172, "bottom": 212, "width": 85, "height": 40} for n in range(4)]

    def test_guion_y_caja(self):
        textos = [q for n in range(4) for q in (p("Proce-", 122 + 90 * n, 178), p("dimientos", 122 + 90 * n, 186))]
        self.assertEqual(malla_autonoma(self.palabras + textos, self.cajas), {n: ["Procedimientos"] for n in range(1, 5)})

    def test_palabra_fuera_de_caja(self):
        textos = [p("Arte", 122 + 90 * n, 178) for n in range(4)]
        self.assertEqual(malla_autonoma(self.palabras + textos, self.cajas[:3] + [dict(self.cajas[3], top=190, height=22)]), {})


if __name__ == "__main__":
    unittest.main()
