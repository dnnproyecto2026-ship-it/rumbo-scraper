import unittest

from rumbo_scraper.paises import mallas_unitru_farmacia as m


class Farmacia(unittest.TestCase):
    def test_lee_filas_y_deja_afuera_electivos_y_practicas(self):
        def fila(ciclo, nombre):
            return "<tr>" + "".join(f"<td>{c}</td>" for c in (ciclo, nombre, "E", "2", "2", "64", "3", "-")) + "</tr>"
        pagina = fila("I", "QUÍMICA GENERAL") + fila("I", "TÉCNICAS (EL)") + fila("XII", "PRACTICA PREPROFESIONAL EN INDUSTRIAS") + "<tr><td>I</td></tr>"
        self.assertEqual(m.leer(pagina), [(1, "QUÍMICA GENERAL")])


if __name__ == "__main__":
    unittest.main()
