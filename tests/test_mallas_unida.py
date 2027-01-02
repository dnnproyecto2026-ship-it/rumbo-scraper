import unittest

from rumbo_scraper.paises.mallas_unida import FUERA, bloques, partir, romanos, unir, vinietas


class UnidaTest(unittest.TestCase):
    def test_semestres_por_lugar(self):
        reglas = [(328, 166), (60, 167), (60, 292), (328, 291)]
        renglones = [(64, 179, "Álgebra"), (331, 179, "Química"), (64, 304, "Derecho Romano l"), (331, 304, "Derecho Constitucional"), (331, 316, "y Comparado")]
        self.assertEqual(bloques(reglas, renglones), [(1, "Álgebra"), (2, "Química"), (3, "Derecho Romano I"), (4, "Derecho Constitucional y Comparado")])

    def test_columnas(self):
        palabras = [{"x0": x0, "x1": x1, "top": 179, "text": t} for x0, x1, t in ((64, 100, "Física"), (103, 107, "I"), (331, 380, "Química"))]
        self.assertEqual([t for _, _, t in partir(palabras)], ["Física I", "Química"])

    def test_vinietas(self):
        filas = ((39, 191, "Primer Semestre"), (306, 191, "Segundo Semestre"), (39, 216, "• Gestión de la Función"), (312, 216, "• Guaraní"), (39, 230, "Pública"),
                 (39, 307, "Tercer Semestre"), (39, 320, "• Ética"), (39, 700, "Créditos Totales: 219"))
        palabras = [{"x0": x + 30 * i, "top": y, "text": t} for x, y, texto in filas for i, t in enumerate(texto.split())]
        for palabra in palabras:
            palabra["top"] += 3 * (palabra["text"] == "Semestre")
        self.assertEqual(vinietas(palabras, 295), [(1, "Gestión de la Función Pública"), (2, "Guaraní"), (3, "Ética")])

    def test_nombres(self):
        self.assertEqual(romanos("Derecho Civil lV, Contratos"), "Derecho Civil IV, Contratos")
        self.assertEqual(unir(["Relaciones Internacionales de", "América Latina", "Inglés"]), ["Relaciones Internacionales de América Latina", "Inglés"])
        self.assertTrue(FUERA.match("Pasantía-Enfermería Neonatal"))
        self.assertFalse(FUERA.match("Seminario de Investigación II"))


if __name__ == "__main__":
    unittest.main()
