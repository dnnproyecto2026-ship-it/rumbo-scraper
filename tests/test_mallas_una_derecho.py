import unittest

from rumbo_scraper.paises.mallas_una_derecho import leer


class DerechoTest(unittest.TestCase):
    def test_tablas(self):
        fila = "<tr><td>Básica</td><td>{}</td><td>40</td><td>20</td><td>2</td><td>Ninguno</td></tr>".format
        pagina = ("<h3>Tercer semestre</h3><table>" + fila("Asignatura") + fila("Derecho Penal I") + fila("(*) Inglés Jurídico")
                  + "<tr><td>Sub-total</td><td></td><td>360</td></tr></table><h3>Régimen de Correlatividades</h3>" + fila("Para cursar"))
        self.assertEqual(leer(pagina), [(2, "Derecho Penal I")])


if __name__ == "__main__":
    unittest.main()
