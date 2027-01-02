import unittest

from rumbo_scraper.paises.mallas_unmsm import materias, nombre, ultimo


def curso(ciclo, nombre, tipo="O"):
    return {"ciclo": ciclo, "desAsignatura": nombre, "tipoAsignatura": tipo}


class SanMarcos(unittest.TestCase):
    def test_ultimo(self):
        self.assertEqual(ultimo(["1996M", "2004", "2018", "2025", "A"]), "2025")
        self.assertIsNone(ultimo(["77", "2004"]))

    def test_nombre(self):
        self.assertEqual(nombre("AUDITORÍA FINANCIERA II* (NAGA Y NIA)"), "Auditoría financiera II (NAGA y NIA)")
        self.assertEqual(nombre("HISTORIA DEL PERU II."), "Historia del Perú II")

    def test_materias(self):
        cursos = [curso("1", "FÍSICA II"), curso("1", "FÍSICA II"), curso("2", "PRIMEROS AUXILIOS", "E"),
                  curso("9", "INTERNADO EN PEDIATRÍA"), curso("8", "SEMINARIO DE TESIS"), curso("3", "ÉTICA")]
        self.assertEqual(materias(cursos), [(1, "Física II"), (3, "Ética")])


if __name__ == "__main__":
    unittest.main()
