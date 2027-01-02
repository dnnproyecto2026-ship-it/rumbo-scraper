import unittest

from rumbo_scraper.paises import mallas_unior as m


def etapa(titulo, *materias):
    return f"<h3 class='x'> {titulo} </h3> <ul>" + "".join(f"<li>{n}</li>" for n in materias) + "</ul>"


class Unior(unittest.TestCase):
    def test_semestres_internado_y_optativas(self):
        pagina = "Plan de Estudios" + etapa("Primer Semestre", "Cálculo I", "Optativa I") + etapa("Segundo Semestre", "Cálculo II") \
            + etapa("Internado Rotatorio", "Internado Rotatorio") + etapa("Taller de Grado", "Taller de Grado") + etapa("Oportunidades", "Juez")
        self.assertEqual([f[4:7] for f in m.leer("X", "u", pagina)],
                         [(1, "semestre 1", "Cálculo I"), (1, "semestre 2", "Cálculo II"), (2, "internado", "Internado Rotatorio")])

    def test_por_anio_y_errata(self):
        pagina = "Plan de Estudios" + etapa("Primer Año", "Derecho del Trabajo y Segurida Social")
        self.assertEqual(m.leer("Derecho", "u", pagina)[0][4:7], (1, "", "Derecho del Trabajo y Seguridad Social"))

    def test_semestre_que_falta(self):
        with self.assertRaises(ValueError):
            m.leer("X", "u", "Plan de Estudios" + etapa("Segundo Semestre", "Cálculo II"))


if __name__ == "__main__":
    unittest.main()
