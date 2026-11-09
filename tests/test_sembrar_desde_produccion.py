import unittest

from rumbo_scraper.database.sembrar_desde_produccion import por_lotes, sin_repetir


class Sembrar(unittest.TestCase):
    def test_una_fila_por_clave(self):
        filas = [{"a": 1, "b": "x", "n": 1}, {"a": 1, "b": "x", "n": 2}, {"a": 1, "b": "y", "n": 3}]
        self.assertEqual([f["n"] for f in sin_repetir(filas, "a", "b")], [1, 3])

    def test_lotes(self):
        self.assertEqual([len(l) for l in por_lotes([{}] * 5, 2)], [2, 2, 1])


class TipoDePosgrado(unittest.TestCase):
    def test_el_nombre_dice_el_tipo(self):
        from rumbo_scraper.database.sembrar_desde_produccion import tipo_de_posgrado

        self.assertEqual(tipo_de_posgrado("Maestría en Historia"), "maestria")
        self.assertEqual(tipo_de_posgrado("Especialización en Cirugía"), "especializacion")
        self.assertEqual(tipo_de_posgrado("Doctorado en Física"), "doctorado")
        self.assertIsNone(tipo_de_posgrado("Programa de actualización"))
