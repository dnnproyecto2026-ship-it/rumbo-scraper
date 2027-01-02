import unittest

from rumbo_scraper.paises import mallas_institutos as m


class Institutos(unittest.TestCase):
    def test_arica_columna_por_semestre(self):
        cajas = [(0, 100, 0, 20, "I SEMESTRE"), (110, 210, 0, 20, "II SEMESTRE"), (110, 210, 30, 60, "Inglés"), (0, 100, 30, 60, "Química")]
        self.assertEqual(m.por_semestre(cajas), [(1, "semestre 1", "Química"), (1, "semestre 2", "Inglés")])

    def test_arica_recuadro_sin_columna(self):
        with self.assertRaises(ValueError):
            m.por_semestre([(0, 100, 0, 20, "I SEMESTRE"), (300, 400, 30, 60, "Suelta")])

    def test_moderna_medias_columnas_y_anual(self):
        cajas = [(0, 200, 0, 20, "AÑO 1"), (220, 420, 0, 20, "AÑO 2"), (0, 200, 30, 50, "CANTO I"), (0, 90, 60, 80, "CORO I"),
                 (110, 200, 60, 80, "CORO II"), (330, 420, 60, 80, "CORO IV")]
        self.assertEqual(m.por_anio(cajas), [(1, "anual", "CANTO I"), (1, "semestre 1", "CORO I"), (1, "semestre 2", "CORO II"),
                                             (2, "semestre 4", "CORO IV")])

    def test_moderna_en_linea_por_semestre(self):
        cajas = [(0, 100, 0, 20, "SEMESTRE 1"), (110, 210, 0, 20, "SEMESTRE 2"), (110, 210, 30, 60, "MARKETING")]
        self.assertEqual(m.por_anio(cajas), [(1, "semestre 2", "MARKETING")])

    def test_eatri_fila_por_trimestre(self):
        cajas = [(0, 50, 0, 40, "TRIMESTRE 3"), (0, 50, 50, 90, "TRIMESTRE 4"), (60, 120, 50, 90, "Seguros"), (60, 120, 0, 40, "Logística")]
        self.assertEqual(m.por_trimestre(cajas), [(1, "trimestre 3", "Logística"), (2, "trimestre 4", "Seguros")])

    def test_nombre(self):
        self.assertEqual(m.nombre("LENGUAJE MUSICAL Y ENTRENAMIENTO AUDITIVO IV"), "Lenguaje musical y entrenamiento auditivo IV")
        self.assertEqual(m.nombre("Seguridad Insdustrial"), "Seguridad Industrial")
        self.assertEqual(m.nombre("TIC"), "TIC")

    def test_copiadas_completas_y_sin_repetidas(self):
        for codigo, programa, _, _, plan in m.COPIADAS:
            nombres = [t for v in plan.values() for t in v.split("|")]
            self.assertEqual(len(nombres), len(set(nombres)), programa)
            if codigo == "312" and ("", "") not in plan:
                self.assertEqual(len(plan), 12, programa)
                self.assertGreaterEqual(min(len(v.split("|")) for v in plan.values()), 2, programa)


if __name__ == "__main__":
    unittest.main()
