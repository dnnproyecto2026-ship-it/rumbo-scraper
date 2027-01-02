import unittest

from rumbo_scraper.paises.mallas_uninorte_py import materias


def p(x0, top, texto, size=8.0):
    return {"x0": x0, "top": top, "text": texto, "size": size}


class MallasUninorte(unittest.TestCase):
    def test_upright_titles_in_two_columns(self):
        hoja = [p(28, 281, "3", 10.6), p(219, 281, "4", 11.6), p(59, 439, "5", 10.5),
                p(65, 184, "- Derecho Civil"), p(65, 195, "  y Comercial"), p(258, 194, "- Finanzas"), p(65, 332, "- Inglés Jurídico"),
                p(98, 378, "- Medicina Legal"), p(239, 374, "- Estudio de Casos"), p(239, 396, "- Optativa III"), p(165, 516, "- Pasantía Supervisada", 9.7)]
        self.assertEqual(materias(hoja, 8.0), [(3, "Derecho Civil y Comercial"), (3, "Inglés Jurídico"), (4, "Finanzas"), (5, "Estudio de Casos"), (5, "Medicina Legal")])

    def test_titles_with_ordinal(self):
        hoja = [p(24, 80, "1ER.", 15.6), p(232, 80, "2DO.", 15.6), p(60, 40, "- Física I", 8.3), p(270, 130, "- Física III", 8.3)]
        self.assertEqual(materias(hoja, 8.3), [(1, "Física I"), (2, "Física III")])

    def test_subject_far_from_any_year_stops(self):
        with self.assertRaises(ValueError):
            materias([p(28, 100, "1", 10.6), p(65, 400, "- Química")], 8.0)


if __name__ == "__main__":
    unittest.main()
