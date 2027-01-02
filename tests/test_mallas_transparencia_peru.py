import unittest

from rumbo_scraper.paises import mallas_transparencia_peru as m


class Nombres(unittest.TestCase):
    def test_se_escriben_como_en_el_catalogo(self):
        for crudo, sale in (("CENTRALES HIDROELECTRICAS", "Centrales hidroeléctricas"), ("GEOLOGIA DEL PERU", "Geología del Perú"),
                            ("GESTIÓN DE MYPE", "Gestión de MYPE"), ("DERECHO PROCESAL PENAL II:ESTRUCT. PROCESO PENAL", "Derecho procesal penal II: estruct. proceso penal"),
                            ("CIRUGÍA II: NEUROCIRUGÍA (3), UROLOGÍA (3)", "Cirugía II"), ("FILOSOFÍA y ÉTICA", "Filosofía y ética"),
                            ("Evaluación Y Planeamiento Educativo I", "Evaluación y Planeamiento Educativo I")):
            self.assertEqual(m.limpio(crudo), sale)

    def test_lo_que_no_es_materia(self):
        for n in ("Electivo 1", "Criminología (e)", "Práctica I", "Práctica pre profesional II en Educación Inicial", "Seminario de tesis I",
                  "Internado en pediatría", "Actividades artísticas y deportivas", "Taller met. inv. III: tesis", "Curso de Especialidad 2"):
            self.assertFalse(m.es_materia(n), n)
        for n in ("Seminario de investigación I", "Derecho procesal civil III: práctica forense", "Prácticas complementarias de campo"):
            self.assertTrue(m.es_materia(n), n)

    def test_los_cortados_a_cincuenta_letras_se_completan(self):
        filas = m.materias([(5, "CUIDADO ENFERMERO EN LA SALUD DE LA MUJER Y NEONAT")])
        self.assertEqual(filas, [(5, "Cuidado enfermero en la salud de la mujer y neonato")])
        self.assertTrue(all(len(c) == 50 for c in m.CORTADOS if c not in ("EVALUACIÓN DEL EMPRENDIMINETO", "E-COMERCE")))


if __name__ == "__main__":
    unittest.main()
