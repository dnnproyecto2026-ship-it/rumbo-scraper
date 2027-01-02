import unittest

from rumbo_scraper.paises import chile


def fila(modalidad, comuna, periodos, tipo="Plan Regular", requisito="Educación Media"):
    return {"Modalidad": modalidad, "Comuna Sede": comuna, "Régimen": 1, "Duración formal del Régimen": periodos, "_nivel": "tecnicatura",
            "Tipo Carrera": tipo, "Requisito Ingreso": requisito}


class Ofertas(unittest.TestCase):
    def test_cada_sede_con_su_modalidad_y_su_duracion(self):
        self.assertEqual(chile._ofertas([fila("Presencial", "ARAUCO", 5), fila("No Presencial", "PROVIDENCIA", 4)]),
                         "No Presencial@Providencia@2.0; Presencial@Arauco@2.5")

    def test_la_fila_solo_para_titulados_no_es_una_oferta(self):
        continuidad = fila("No Presencial", "TALCA", 3, "Plan Regular de Continuidad", "Técnico de Nivel Superior")
        self.assertEqual(chile._ofertas([fila("Presencial", "TALCA", 5), continuidad]), "Presencial@Talca@2.5")
        self.assertEqual(chile._ofertas([continuidad]), "No Presencial@Talca@")


if __name__ == "__main__":
    unittest.main()
