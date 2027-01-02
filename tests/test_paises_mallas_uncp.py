import unittest

from rumbo_scraper.paises.mallas_uncp import NO, unir


class CentroDelPeru(unittest.TestCase):
    def test_unir(self):
        self.assertEqual(unir("Economía Interna-\ncional"), "Economía Internacional")
        self.assertEqual(unir("Proyecto arquitectónico\n8(A, B Y C)"), "Proyecto arquitectónico 8")
        self.assertEqual(unir("Idiomas II\n(el que haya elegido)"), "Idiomas II")

    def test_no_son_materias(self):
        for m in ("Electivo 1", "Curso electivo", "Taller de tesis I", "Actividades formativas", "Actividades: Música – Danza o Deporte", "XI CICLO", "SOIDUTSE ED NALP"):
            self.assertTrue(NO.search(m), m)
        for m in ("Actividades deportivas", "Sociología urbana"):
            self.assertFalse(NO.search(m), m)


if __name__ == "__main__":
    unittest.main()
