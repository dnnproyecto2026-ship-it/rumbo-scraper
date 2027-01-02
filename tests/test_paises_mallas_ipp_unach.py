import unittest

from rumbo_scraper.paises import mallas_ipp, mallas_losleones, mallas_udalba, mallas_unach


class Providencia(unittest.TestCase):
    PAGINA = """<h3>Malla curricular de Técnico en X</h3><p>Primer Año</p><p>Primer Semestre</p><p>Bimestre 1:</p><ul><li><span>• Sistema</span>
      <span>Contable</span></li><li>• Organización del tiempo y<br>del trabajo</li></ul><p>Bimestre 2 :</p><p>• Práctica Laboral (asignatura semestral)</p>
      <p>Certificado Intermedio: Asistente</p><a>Descargar Malla</a><p>• Otra cosa</p>"""

    def test_bimestres_y_nombres_partidos(self):
        self.assertEqual(mallas_ipp.leer(self.PAGINA), [(1, "Sistema Contable"), (1, "Organización del tiempo y del trabajo"), (2, "Práctica Laboral")])


class Adventista(unittest.TestCase):
    def test_nombre(self):
        for leido, espera in (("Anatomía Humana PR", "Anatomía Humana"), ("Finanzas II DI 4 6", "Finanzas II"), ("Investigación SociaI PR", "Investigación Social"),
                              ("Taller de Integración (HITO 2 ) DI", "Taller de Integración"), ("Prática Intermedia II PR", "Práctica Intermedia II")):
            self.assertEqual(mallas_unach.nombre(leido), espera)

    def test_recuadro_doble(self):
        texto = "TFC PR Nutrición Comunitaria DI"
        self.assertEqual([mallas_unach.nombre(t) for t in mallas_unach.partes(texto, 55, 28)], ["TFC", "Nutrición Comunitaria", ""])
        self.assertEqual(mallas_unach.partes("Bioética PR", 28, 28), ["Bioética PR"])

    def test_no_son_materias(self):
        for texto in ("Complementario IV", "Mención I", "Profundización II", "CURRICULAR ÁREAS DE FORMACIÓN"):
            self.assertTrue(mallas_unach.NO_SON.search(texto), texto)
        self.assertFalse(mallas_unach.NO_SON.search("Práctica Mención I"))


class DelAlbaYLosLeones(unittest.TestCase):
    def test_numerales_mal_leidos(self):
        for leido, espera in (("Cirugía Il", "Cirugía II"), ("Derecho Penal !11", "Derecho Penal III"), ("Física |", "Física I"), ("Biología (Plan Común)", "Biología")):
            self.assertEqual(mallas_udalba.nombre(leido), espera)

    def test_letras_del_pdf_con_espacios_del_ocr(self):
        self.assertEqual(mallas_losleones.con_espacios("TallerdeRedesII", "Taller de Redes"), "Taller de Redes II")
        self.assertIsNone(mallas_losleones.con_espacios("TallerdeRedes", "Taller de Costos"))


if __name__ == "__main__":
    unittest.main()
