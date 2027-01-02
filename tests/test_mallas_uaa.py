import json
import unittest

from rumbo_scraper.paises.mallas_uaa import leer, materia


class MallasUaa(unittest.TestCase):
    def test_escritura(self):
        for crudo, limpio in (("ADMINISTRACIÓN Y GESTIÓN EDUCATIVA I (AGEI)", "Administración y gestión educativa I"),
                              ("PROGRAMACIÓN SQL", "Programación SQL"), ("REALIDAD SOCIAL DEL PARAGUAY", "Realidad social del Paraguay"),
                              ("INTERVENCIÓN FONOADIOLÓGICA EN LOS TRASTORNOS DE LA VOZ I", "Intervención fonoaudiológica en los trastornos de la voz I"),
                              ("CIRUGÍA I (PRÁCTICA)", "Cirugía I (práctica)")):
            self.assertEqual(materia(crudo), limpio)

    def test_lee_por_semestre_sin_electivas(self):
        anio = {"1": {"Semestre": {"1": ["ÁLGEBRA", "ELECTIVA 1"], "2": ["SUFICIENCIA EN INFORMÁTICA", "FÍSICA I"]}}}
        datos = {"props": {"pageProps": {"carrera": {"Año": anio}}}}
        pagina = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(datos)}</script>'
        self.assertEqual(leer(pagina), [(1, "Álgebra"), (2, "Física I")])


if __name__ == "__main__":
    unittest.main()
