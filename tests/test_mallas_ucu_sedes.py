import unittest

from rumbo_scraper.paises import mallas_ucu as u


class MallasUcuSedes(unittest.TestCase):
    def test_sede_de_la_direccion(self):
        base = "https://carreras.ucu.edu.uy/programas/ver/carrera-en-notariado--"
        self.assertEqual([u.sede_de(base + s + "--presencial") for s in ("mvd", "pde", "salto")], ["Montevideo", "Maldonado", "Salto"])

    def test_filas_sin_huecos_ni_repetidas(self):
        filas = u.filas_de("Notariado", "grado", "f", {1: ["Derecho", "Derecho", "Créditos Electivos"], 2: ["Obligaciones"]}, "Salto")
        self.assertEqual([(f[4], f[6], f[9]) for f in filas], [(1, "Derecho", "Salto"), (2, "Obligaciones", "Salto")])

    def test_posgrado_sin_electivos_ni_trabajo_final(self):
        grilla = {1: ["Liderazgo", "Taller"], 2: ["Diseño", "Trabajo Final de Maestría", "Actividades formativas electivas"], 3: ["Negociación"]}
        self.assertEqual([(f[4], f[6]) for f in u.filas_posgrado("M", 2, "f", grilla)], [(1, "Liderazgo"), (1, "Taller"), (2, "Diseño")])
        self.assertEqual({f[4] for f in u.filas_posgrado("M", None, "f", grilla)}, {""})


class PosgradosDeUnaSolaPestana(unittest.TestCase):
    def test_sin_practicas_ni_trabajo_final_y_sin_anio(self):
        grilla = {1: ["Fisiopatología", "Práctica clínica fundamental", "Práctica Clínica Basada en la Evidencia", "Trabajo Final de Maestría"]}
        filas = u.filas_posgrado("X", None, "u", grilla, "especializacion")
        self.assertEqual([(f[3], f[4], f[6]) for f in filas],
                         [("especializacion", "", "Fisiopatología"), ("especializacion", "", "Práctica Clínica Basada en la Evidencia")])


if __name__ == "__main__":
    unittest.main()
