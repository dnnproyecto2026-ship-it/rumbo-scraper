import unittest

from importar_planes_paises import elegir, generar


class Esc:
    def nombre(self, t):
        return t[:1].upper() + t[1:].lower()


UNIS = {("CL", "Usach"): "usach"}


def fila(materia, anio="1", programa="Derecho", **k):
    return {"pais": "CL", "universidad": "USACH", "programa": programa, "nivel": "grado", "anio": anio,
            "periodo": "", "materia": materia, "fuente_url": "https://x", **k}


COMPLETO = [fila(f"M{i}") for i in range(5)]


class Planes(unittest.TestCase):
    def setUp(self):
        from nombre_carrera import clave
        self.carreras = {clave("Derecho"): ("Derecho", "grado"), clave("Turismo"): ("Turismo", "pregrado")}

    def test_repetida_queda_en_su_primer_anio(self):
        planes, afuera = elegir([fila("Electivo", "3"), fila("Electivo", "2"), *COMPLETO], Esc(), UNIS, self.carreras)
        self.assertEqual(planes[("usach", "Derecho", "", "")], {"Electivo": (2, "https://x"), **{f"M{i}": (1, "https://x") for i in range(5)}})
        self.assertEqual(afuera, {})

    def test_un_plan_a_medio_leer_no_entra(self):
        for filas in (COMPLETO[:4], COMPLETO + [fila("Z", "3")]):
            planes, afuera = elegir(filas, Esc(), UNIS, self.carreras)
            self.assertEqual((planes, sum(afuera.values())), ({}, 1))

    def test_lo_que_no_esta_se_informa(self):
        _, afuera = elegir([fila("A", universidad="Otra"), fila("A", programa="Magia"), fila("A", programa="Turismo")],
                           Esc(), UNIS, self.carreras)
        self.assertEqual(sum(afuera.values()), 3)

    def test_el_sql_no_borra_ni_pisa(self):
        sql = generar({("usach", "Derecho", "", ""): {"Electivo": (2, "https://x")}}).lower()
        for prohibido in ("delete", "update", "drop table", "truncate"):
            self.assertNotIn(prohibido, sql.replace("on commit drop", ""))

    def test_cada_modalidad_tiene_su_plan(self):
        online = [fila(f"O{i}", modalidad="distancia", sede="") for i in range(6)]
        planes, afuera = elegir([*COMPLETO, *online], Esc(), UNIS, self.carreras)
        self.assertEqual({k[2:]: len(v) for k, v in planes.items()}, {("", ""): 5, ("distancia", ""): 6})
        self.assertEqual(afuera, {})

    def test_el_alcance_vacio_no_viaja_como_nulo(self):
        self.assertIn("('usach', 'Derecho', '', '', 'Electivo'", generar({("usach", "Derecho", "", ""): {"Electivo": (2, "https://x")}}))


if __name__ == "__main__":
    unittest.main()
