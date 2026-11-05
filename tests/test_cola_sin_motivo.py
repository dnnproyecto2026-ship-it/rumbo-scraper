"""The work queue: careers with no subjects and no reason on file, matched by name."""

import unittest

from rumbo_scraper.database.cola_sin_motivo import normalizar, sin_plan_ni_motivo


class ColaSinMotivo(unittest.TestCase):
    def setUp(self):
        self.universidades = {"u1": "UNC", "u2": "UNR"}
        self.carreras = [
            {"id": "c1", "nivel": "grado", "nombre_carrera": "Licenciatura en Historia", "universidad_id": "u1"},
            {"id": "c2", "nivel": "grado", "nombre_carrera": "Medicina", "universidad_id": "u1"},
            {"id": "c3", "nivel": "posgrado", "nombre_carrera": "Maestría en Historia", "universidad_id": "u1"},
            {"id": "c4", "nivel": "pregrado", "nombre_carrera": "Diplomatura en Culturas Queer", "universidad_id": "u2"},
            {"id": "c5", "nivel": "grado", "nombre_carrera": "Medicina", "universidad_id": "u2"},
        ]
        self.materias = [{"carrera_id": "c2"}, {"carrera_id": None}]
        self.registro = [{"universidad": "UNC", "carrera": "Licenciatura en Historia"}]

    def test_sin_materias_ni_motivo_solo_grado_y_pregrado(self):
        faltan = sin_plan_ni_motivo(self.carreras, self.materias, self.universidades, self.registro)
        self.assertEqual(faltan, [("UNR", "Diplomatura en Culturas Queer"), ("UNR", "Medicina")])

    def test_el_motivo_se_cruza_por_universidad_y_nombre(self):
        # Same name, other university: it is not the registered one.
        faltan = sin_plan_ni_motivo(self.carreras, [], self.universidades, [{"universidad": "UNR", "carrera": "Medicina"}])
        self.assertIn(("UNC", "Medicina"), faltan)
        self.assertNotIn(("UNR", "Medicina"), faltan)

    def test_normalizar_ignora_tildes_mayusculas_y_signos(self):
        self.assertEqual(normalizar("Licenciatura en Gestión  Universitaria."), "licenciatura en gestion universitaria")


if __name__ == "__main__":
    unittest.main()
