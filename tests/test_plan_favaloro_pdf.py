import unittest

from rumbo_scraper.parsers.planes_sitios import plan_favaloro_pdf


class PlanFavaloroPdf(unittest.TestCase):
    TEXTO = """
ORGANIZACIÓN DEL PLAN DE ESTUDIOS

PRIMER AÑO

Matemática General (01)
Consistirá en un repaso de conceptos (ver más adelante).
Carga académica (en horas): 64.

Módulo de Investigación I (A1)
Introducción a la investigación científica.

SEGUNDO AÑO

Anatomía, Embriología y Fisiología Animal Comparada I (14)
Texto.

CUARTO AÑO

Bioinformática (32)
Texto.

Ecología Aplicada (AE1)
Texto.
"""

    def test_year_blocks_and_electives(self):
        self.assertEqual(plan_favaloro_pdf(self.TEXTO), [
            ("Matemática General", 1), ("Módulo de Investigación I", 1),
            ("Anatomía, Embriología y Fisiología Animal Comparada I", 2), ("Bioinformática", 4)])

    def test_text_without_years(self):
        self.assertEqual(plan_favaloro_pdf("Matemática General (01)\n"), [])
