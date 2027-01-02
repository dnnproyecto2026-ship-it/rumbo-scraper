import unittest

from rumbo_scraper.paises.mallas_unapol import leer, semestre


def pestania(numero: int, titulo: str, contenido: str) -> tuple[str, str]:
    return f'<button id="e-n-tab-title-{numero}" role="tab">{titulo}</button>', f'<div class="x" id="e-n-tab-content-{numero}" role="tabpanel">{contenido}</div>'


class PolitecnicaTest(unittest.TestCase):
    def test_semestre(self):
        self.assertEqual([semestre(t) for t in ("SÉptimo Semestre", "Decimo Semestre", "Quinto Semestre - énfasis", "5 Años")], [7, 10, 5, None])

    def test_titulos(self):
        pagina = "<p>Presentación</p><h4>Primer Semestre</h4><li>Cálculo I</li><h4>Tercer Semestre</h4><li>Optativa I</li><li>Química.</li><p>Director de la</p><p>Carrera</p>"
        self.assertEqual(leer(pagina), {"": [(1, "Cálculo I"), (2, "Química")]})

    def test_plan_nuevo_en_pestanias(self):
        partes = [pestania(1, "Primer Semestre", "<li>Álgebra</li>"), pestania(2, "Electivas I", "<li>Robótica</li>")]
        pagina = "".join(b for b, _ in partes) + "".join(d for _, d in partes) + "<p>Programas de</p><h4>Primer Semestre</h4><li>Plan viejo</li>"
        self.assertEqual(leer(pagina), {"": [(1, "Álgebra")]})

    def test_orientaciones(self):
        partes = [pestania(1, "Primer Semestre", "<li>Álgebra</li>"), pestania(2, "Orientación en Mecatrónica", "<h4>Quinto Semestre</h4><li>Robótica</li>")]
        pagina = "".join(b for b, _ in partes) + "".join(d for _, d in partes) + "<p>Programa de</p><h4>Sexto Semestre</h4><li>Plan viejo</li>"
        self.assertEqual(leer(pagina), {"Mecatrónica": [(1, "Álgebra"), (3, "Robótica")]})


if __name__ == "__main__":
    unittest.main()
