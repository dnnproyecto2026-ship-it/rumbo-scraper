import unittest

from rumbo_scraper.paises import mallas_unades as m


def tabla(n, *materias):
    return f"<h3>{n}º Semestre</h3><table><tr><td>ASIGNATURA</td><td>HS</td></tr>" + "".join(
        f"<tr><td>{x}</td><td>45</td></tr>" for x in materias) + "<tr><td>TOTAL HORAS POR CICLO</td><td>90</td></tr></table>"


class DelSol(unittest.TestCase):
    def test_cada_semestre_una_vez_y_sin_internado(self):
        pagina = tabla(1, "Anatomía I", "Bioetica") + tabla(11, "Cirugia III") + tabla(2, "Comunicación oral y<br>escrita") + tabla(1, "Anatomía I", "Bioetica")
        self.assertEqual(m.leer(pagina), [(1, "Anatomía I"), (1, "Bioética"), (2, "Comunicación oral y escrita")])


if __name__ == "__main__":
    unittest.main()
