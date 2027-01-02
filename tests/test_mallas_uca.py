import unittest

from rumbo_scraper.paises.mallas_uca import anio_de, leer, leer_codigos, leer_columnas, leer_lineas, leer_pagina, leer_transcriptas, materia

from rumbo_scraper.paises.planes import tipo_de


class MallasUca(unittest.TestCase):
    def test_anio_del_encabezado(self):
        for texto, anio in (("PRIMER CURSO – SEGUNDO SEMESTRE", 1), ("SEGUNDO CURSO - TERCER SEMESTRE", 2), ("9° SEMESTRE", 5),
                            ("CUARTO CURSO - SEMESTRE 7°", 4), ("CARGA HORARIA", None)):
            self.assertEqual(anio_de(texto), anio, texto)

    def test_materia(self):
        for crudo, limpio in (("2. Química Orgánica", "Química Orgánica"), ("ADMINISTRACIÓN DE MIPYMES", "Administración de MIPYMES"),
                              ("Taller de Casos Prácticos (LAE)", "Taller de Casos Prácticos"), ("Antropología Cristriana", "Antropología Cristiana"),
                              ("DERECHO INTERNACIONAL PÚBLICO I I", "Derecho internacional público II"), ("Electiva I: Control Interno", None),
                              ("TOTAL CARGA HORARIA", None), ("Enf – 201", None)):
            self.assertEqual(materia(crudo), limpio, crudo)

    def test_total_cierra_el_semestre_y_no_cuenta_la_admision(self):
        tablas = [[["Lógica Simbólica", "4", "72"], ["Fe y Ciencia", "2", "36"], ["Total", "6", "108"], ["1ro", "1ro", "Biología", "3", "54"],
                   ["Total", "3", "54"], ["Química", "3", "54", "Biología"], ["Total", "3", "54"], ["Anatomía", "3", "54"]]]
        self.assertEqual(leer(tablas, "total"), [(1, "Biología"), (1, "Química"), (2, "Anatomía")])

    def test_dos_semestres_a_la_par(self):
        tablas = [[["Física", "3", "Dibujo", "2"], ["TOTALES", "3", "TOTALES", "2"], ["Cálculo", "4", "", ""]]]
        self.assertEqual(leer(tablas, "par"), [(1, "Física"), (1, "Dibujo"), (2, "Cálculo")])

    def test_tabla_por_curso(self):
        tablas = [[["Curso", "Horas"], ["LAC1", "Biología", "3"]], [["LAC2", "Anatomía", "3"]]]
        self.assertEqual(leer(tablas, "tabla", [1, 3]), [(1, "Biología"), (3, "Anatomía")])

    def test_tipo_del_documento(self):
        for contenido, tipo in ((b"%PDF-1.4", "pdf"), (b"\r\n%PDF-1.4", "pdf"), (b"\x89PNG\r\n", "png"), (b"\n<!DOCTYPE html>", "html")):
            self.assertEqual(tipo_de(contenido), tipo)

    def test_lineas_no_vuelven_atras(self):
        texto = "PRIMER CICLO\nMATEMÁTICAS   4\nTercer Semestre\n  Estadística   1   --   4   72\n Primer Semestre\n  Bioética   --  2  2  36\nHoras reloj: 2.754"
        self.assertEqual(leer_lineas(texto), [(2, "Estadística"), (2, "Bioética")])

    def test_columnas(self):
        tablas = [[["1er. Curso - 1er. Semestre", "1er. Curso - 2do. Semestre"], ["Marketing", "Opinión Pública"], ["Electiva I", None]]]
        self.assertEqual(leer_columnas(tablas), [(1, "Marketing"), (1, "Opinión Pública")])

    def test_columnas_titulos_de_curso(self):
        tablas = [[["PRIMER SEMESTRE", "SEGUNDO SEMESTRE"], ["Comunicación Oral", "Biblia"], ["(Castellano y Guaraní)", None], ["SEGUNDO CURSO", None],
                   ["TERCER SEMESTRE", "CUARTO SEMESTRE"], ["Estadística", "Fisicoquímica"]]]
        self.assertEqual(leer_columnas(tablas), [(1, "Comunicación Oral"), (1, "Biblia"), (2, "Estadística"), (2, "Fisicoquímica")])

    def test_transcriptas(self):
        self.assertEqual(leer_transcriptas("# nota\n## ab12cd | Derecho | Asunción\n1: Lógica|Guaraní\n2: Ética"),
                         [("ab12cd", "Derecho", "Asunción", [(1, "Lógica"), (1, "Guaraní"), (2, "Ética")])])

    def test_codigos(self):
        texto = "ZCA1   METODOLOGÍA    4   16   72\n  PRIMER CURSO\nZASI3    MATEMÁTICA 1     5    20    90\n  SEGUNDO CURSO  CARGA HORARIA\nzasi11  FÍSICA   5  20  90  4"
        self.assertEqual(leer_codigos(texto), [(1, "Matemática 1"), (2, "Física")])

    def test_pagina_sin_curso(self):
        pagina = "<h3>Plan de Estudios</h3><p>Semestre Único</p><p>Biología</p><p>Primer Semestre</p><p>Farmacología I</p><p>Segundo Semestre</p>" \
                 "<p>Electiva I</p><p>Investigación</p><p>Primer Semestre</p><p>Pedagogía</p><p>Años de Estudio:</p><p>Admisión</p>"
        self.assertEqual(leer_pagina(pagina), [(1, "Biología"), (2, "Farmacología I"), (2, "Investigación"), (3, "Pedagogía")])


if __name__ == "__main__":
    unittest.main()
