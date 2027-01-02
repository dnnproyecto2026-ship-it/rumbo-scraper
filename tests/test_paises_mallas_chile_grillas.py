"""The grid readers of Universidad Central, Universidad de Antofagasta and Universidad de Talca, on small made-up grids."""
import unittest

from rumbo_scraper.paises import mallas_uantof, mallas_ubiobio, mallas_ucentral, mallas_ufro, mallas_utalca, mallas_utem


def _palabra(texto, x0, top, ancho=40):
    return {"text": texto, "x0": x0, "x1": x0 + ancho, "top": top, "bottom": top + 10, "upright": True}


def _figura(x0, top, x1, bottom):
    return {"x0": x0, "top": top, "x1": x1, "bottom": bottom}


class Central(unittest.TestCase):
    def setUp(self):
        self.palabras = []
        for n in range(4):
            self.palabras += [_palabra("SEMESTRE", 200 * n + 40, 10), _palabra(str(n + 1), 200 * n + 85, 10, 8)]
        self.nombres = {(200 * n, 40, 200 * n + 190, 140): f"Materia {n + 1}" for n in range(4)}
        self.nombres[(0, 150, 390, 250)] = "Internado (*)"
        self.nombres[(400, 150, 590, 250)] = "Electivo Disciplinar I"

    def _malla(self):
        return mallas_ucentral.malla(self.palabras, [_figura(*c) for c in self.nombres], lambda c: self.nombres[c])

    def test_semestres_anual_y_electivo(self):
        self.assertEqual(self._malla(), [((1,), "Materia 1"), ((1, 2), "Internado"), ((2,), "Materia 2"), ((3,), "Materia 3"),
                                         ((4,), "Materia 4")])

    def test_palabra_fuera_de_las_cajas(self):
        self.palabras.append(_palabra("suelta", 650, 200))
        with self.assertRaises(ValueError):
            self._malla()


class Antofagasta(unittest.TestCase):
    def _p(self, texto, x0, y, ancho=20):
        return {"text": texto, "x0": x0, "x1": x0 + ancho, "y": y, "alto": 7}

    def test_nombre(self):
        p = self._p
        self.assertEqual(mallas_uantof._nombre([p("Filosof", 0, 10), p("ía", 21, 10), p("(AFI)", 0, 18)]), "Filosofía")
        self.assertEqual(mallas_uantof._nombre([p("Salud", 0, 10), p("del", 21, 10), p("Adul", 42, 10), p("to", 63, 10)]), "Salud del Adulto")

    def test_bandas_y_grilla(self):
        p = self._p
        palabras = [p("SEMESTRE", 0, 5), p("01", 21, 5, 5), p("SEMESTRE", 70, 5), p("02", 91, 5, 5),
                    p("SEMESTRE", 0, 100), p("3", 21, 100, 5), p("Y", 28, 100, 3), p("4", 33, 100, 3),
                    p("Química", 5, 25), p("Física", 75, 25), p("Internado", 5, 125), p("Electivo", 75, 25 + 31)]
        barras = [(15, 18, 0, 60), (15, 18, 70, 130), (46, 49, 70, 130), (115, 118, 0, 60)]
        self.assertEqual(mallas_uantof.malla(palabras, barras), [((1,), "Química"), ((2,), "Física"), ((3, 4), "Internado")])


class Talca(unittest.TestCase):
    def setUp(self):
        self.textos = {(0, 0, 130, 20): "AÑO 1", (0, 25, 64, 45): "Semestre", (66, 25, 130, 45): "Semestre"}
        for i, (x0, x1) in enumerate([(0, 64), (66, 130)]):
            for j in range(3):
                top = 60 + 50 * j
                self.textos |= {(x0, top, x1, top + 46): "", (x0, top + 36, x1, top + 46): "5 SCT", (x0, top, x1, top + 36): f"Materia {"AB"[i]}{j}"}
            self.textos[(x0, 220, x1, 231)] = "15 SCT"
        self.textos[(66, 160, 130, 196)] = "Electivo 1"

    def _malla(self):
        dibujadas = [c for c, t in self.textos.items() if not t.startswith(("Materia", "Electivo"))]
        return mallas_utalca.malla([_figura(*c) for c in dibujadas], lambda c, zoom=1: self.textos[tuple(c)])

    def test_creditos_cierran(self):
        self.assertEqual(self._malla(), [(1, "semestre 1", "Materia A0"), (1, "semestre 1", "Materia A1"), (1, "semestre 1", "Materia A2"),
                                         (1, "semestre 2", "Materia B0"), (1, "semestre 2", "Materia B1")])

    def test_creditos_no_cierran(self):
        self.textos[(0, 220, 64, 231)] = "20 SCT"
        with self.assertRaises(ValueError):
            self._malla()

    def test_practica_vertical_con_los_creditos_aparte(self):
        self.textos |= {(134, 60, 160, 200): "Práctica !", (134, 201, 160, 212): "6 SCT"}
        self.assertIn((1, "", "Práctica I"), self._malla())

    def test_cajas_contadas(self):
        dibujadas = [_figura(*c) for c, t in self.textos.items() if not t.startswith(("Materia", "Electivo"))]
        self.textos[(0, 220, 64, 231)] = "20 SCT"
        leer = lambda c, zoom=1: self.textos[tuple(c)]
        self.assertEqual(len(mallas_utalca.malla(dibujadas, leer, 6)), 5)
        with self.assertRaises(ValueError):
            mallas_utalca.malla(dibujadas, leer, 7)

    def test_romanos(self):
        for leido, bien in (("Derecho Penal 111", "Derecho Penal III"), ("Formación Dual I1! Centro", "Formación Dual III Centro"),
                            ("Matemáticas |", "Matemáticas I"), ("Taller 2", "Taller 2")):
            self.assertEqual(mallas_utalca._nombre(leido), bien)


class Utem(unittest.TestCase):
    TARJETA = '<h4 class="section__card__title">Semestre {}</h4> <div class="section__card__content"><ul> {} </ul> </div>'

    def test_el_menu_del_pie_no_entra(self):
        pagina = "Duración: 2 Semestres" + self.TARJETA.format("I", "<li>Física</li><li>Electivo I</li>") \
            + self.TARJETA.format("II", "<li>Química</li>") + "<ul><li>Facultad de Ingeniería</li></ul>"
        self.assertEqual(mallas_utem.malla(pagina), [(1, "Física"), (2, "Química")])

    def test_faltan_semestres(self):
        with self.assertRaises(ValueError):
            mallas_utem.malla("Duración: 3 Semestres" + self.TARJETA.format("I", "<li>Física</li>"))


class Biobio(unittest.TestCase):
    TABLA = '<div class="scrollh sumalla"><tr><th class="an">Año 1</th></tr>{}</div><ul><li>Pie de página</li></ul>'
    LISTA = "<table><tr><th>{}</th></tr><tr><td><ul>{}</td></tr></table>"

    def test_malla(self):
        pagina = self.TABLA.format(self.LISTA.format("II SEMESTRE", "<li>Inglés I (FIP)</li><li>Formación Integral Institucional</li>")
                                   + self.LISTA.format("SEMESTRE I", "<li>Física</li><li>Electivo I</li>"))
        self.assertEqual(mallas_ubiobio.malla(pagina), [(1, "Física"), (2, "Inglés I")])

    def test_semestre_que_falta(self):
        with self.assertRaises(ValueError):
            mallas_ubiobio.malla(self.TABLA.format(self.LISTA.format("II SEMESTRE", "<li>Física</li>")))


class Frontera(unittest.TestCase):
    def setUp(self):
        self.palabras, self.figuras = [], []
        for n in range(2):
            self.palabras += [_palabra("NIVEL", 60 * n + 5, 10, 20), _palabra(str(n + 1), 60 * n + 28, 10, 5)]
            self._caja(60 * n, 30, f"Materia{'AB'[n]}", "SCT:5")
        self._caja(0, 80, "Internado*", "SCT:6+6", 104)
        self._caja(60, 130, "Electivo", "SCT:3")

    def _caja(self, x0, top, nombre, creditos, ancho=50):
        self.figuras += [_figura(x0, top, x0 + ancho, top + 30), _figura(x0, top + 32, x0 + ancho, top + 42)]
        self.palabras += [_palabra(nombre, x0 + ancho / 2 - 20, top + 10), _palabra(creditos, x0 + ancho / 2 - 10, top + 32, 20)]

    def _total(self, n):
        self.figuras.append(_figura(200, 200, 250, 220))
        self.palabras += [_palabra("SCT", 205, 205, 10), _palabra(f"Totales:{n}", 217, 205, 25)]

    def test_malla(self):
        self._total(40)
        self.assertEqual(mallas_ufro.malla(self.palabras, self.figuras), [((1,), "MateriaA"), ((1, 2), "Internado"), ((2,), "MateriaB")])

    def test_total_que_no_cierra(self):
        self._total(90)
        with self.assertRaises(ValueError):
            mallas_ufro.malla(self.palabras, self.figuras)

    def test_creditos_sin_materia(self):
        self.palabras = [p for p in self.palabras if p["text"] != "MateriaB"]
        with self.assertRaises(ValueError):
            mallas_ufro.malla(self.palabras, self.figuras)



class Austral(unittest.TestCase):
    @staticmethod
    def _tabla(semestre, *materias):
        filas = "".join(f'<tr><td valign="top"><div>COD{i}</div></td><td>{m}</td></tr>' for i, m in enumerate(materias))
        return f'<span class="x text-lg-5"> {semestre}</span></div></td></tr><tr><td><table width="100%">{filas}</table>'

    def test_menciones_y_alternativas(self):
        from rumbo_scraper.paises.mallas_uach import filas_de, plan_de

        pagina = (self._tabla("I SEMESTRE", "&#193;LGEBRA", "NEUROCIENCIAS *") + self._tabla("II SEMESTRE", "OFG 1", "TESIS I (a)")
                  + "<b>Menci&oacute;n: UNA</b>" + self._tabla("III SEMESTRE", "GEOLOG&#205;A", "SUELOS")
                  + "<b>Menci&oacute;n: OTRA</b>" + self._tabla("III SEMESTRE", "SUELOS", "BOSQUES"))
        plan = plan_de(pagina)
        self.assertEqual(plan[-1], (2, "semestre 3", "SUELOS"))
        filas = filas_de("Geología", {"Valdivia": ("9", plan)})
        self.assertEqual([(f[4], f[5], f[6], f[9]) for f in filas],
                         [(1, "semestre 1", "Álgebra", ""), (1, "anual", "Neurociencias", ""), (2, "semestre 3", "Suelos", "")])

    def test_encabezados(self):
        from rumbo_scraper.paises.mallas_uach import plan_de

        self.assertEqual(plan_de(self._tabla("I SEMESTRE", "UNO") + self._tabla("II - III SEMESTRES", "DOS"))[-1], (1, "anual", "DOS"))
        with self.assertRaises(ValueError):
            plan_de(self._tabla("I SEMESTRE", "UNO") + self._tabla("IV SEMESTRE", "DOS"))


class Magallanes(unittest.TestCase):
    @staticmethod
    def _palabra(t, x, y, alto=7.0):
        return {"t": t, "x0": x, "x1": x + 4 * len(t), "y": y, "alto": alto}

    def test_malla(self):
        from rumbo_scraper.paises.mallas_umag import malla_de, nombre

        p = self._palabra
        palabras = [p("SEMESTRE", 40, 80), p("1", 74, 80), p("SEMESTRE", 240, 80), p("2", 274, 80),
                    p("Matemática", 40, 100), p("Taller", 46, 114), p("Inicial", 46, 120),
                    p("Economía", 240, 100), p("de", 250, 106), p("Empresas", 240, 120)]
        self.assertEqual(malla_de(palabras), [(1, "Matemática"), (1, "Taller Inicial"), (2, "Economía de Empresas")])
        self.assertEqual(nombre("Análisis de Teorias Educativas"), "Análisis de Teorías Educativas")

    def test_plantilla_oculta(self):
        from rumbo_scraper.paises.mallas_umag import sin_plantilla

        p = self._palabra
        ocultas = [p("Electivo", 480, 207), p("Electivo", 480, 223.9), p("B*", 503, 223.9), p("Electivo", 480, 239), p("C*", 503, 239),
                   p("Electivo", 480, 254.4), p("D*", 503, 254.4), p("Proyecto", 484, 268.9), p("Titulación", 482, 275.9)]
        self.assertEqual([x["t"] for x in sin_plantilla([p("Proyecto", 361, 221), *ocultas])], ["Proyecto"])


class Talca(unittest.TestCase):
    def test_corregidas(self):
        filas = [(5, "trimestre 14", "Gestión en Clínica II"), (5, "trimestre 15", "Gestión en Clínica II")]
        self.assertEqual([f[2] for f in mallas_utalca.corregidas("fonoaudiologia", filas)], ["Gestión en Clínica II", "Gestión en Clínica III"])
        self.assertEqual(mallas_utalca.corregidas("medicina", filas), filas)


if __name__ == "__main__":
    unittest.main()
