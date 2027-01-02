import unittest

from rumbo_scraper.paises import paraguay as py

TD = "<td>{}</td>"


def pagina(*filas):
    cabeza = ("Carrera o Programa", "Tipo", "Sede o Filial", "Facultad/Dependencia", "Documento respaldatorio", "Estado")
    return '<table class="table-carrera"><tbody>' + "".join("<tr>" + "".join(TD.format(c) for c in f) for f in (cabeza, *filas)) + "</table>"


class Paraguay(unittest.TestCase):
    def test_une_sedes_y_modalidades_de_la_misma_carrera(self):
        filas, fuera = py.leer(pagina(("Licenciatura en Enfermer&iacute;a", "Grado", "Asunción", "", "1/20", "-"),
                                      ("Licenciatura en Enfermería (Modalidad Virtual)", "Grado", "Encarnación.", "", "2/20", "-")),
                               "Universidad de Prueba", "https://cones.gov.py/prueba/")
        self.assertEqual(fuera, [])
        self.assertEqual([(f["programa"], f["nivel"], f["sedes"], f["modalidad"], f["codigo_universidad"]) for f in filas],
                         [("Licenciatura en Enfermería", "grado", "Capital/Asunción; Itapúa/Encarnación", "distancia; presencial", "universidad-de-prueba")])
        self.assertEqual(filas[0]["ofertas"], "presencial@Capital/Asunción; distancia@Itapúa/Encarnación")

    def test_inactivas_y_actos_quedan_fuera(self):
        filas, fuera = py.leer(pagina(("Derecho", "Grado", "Central", "", "1/20", "INACTIVO"),
                                      ("Rectificación de la Resolución 5", "Grado", "Central", "", "1/20", "-")), "Universidad X", "u")
        self.assertEqual((filas, len(fuera)), ([], 2))

    def test_nivel(self):
        for nombre, tipo, nivel in (("Maestría en Educación", "Postgrado", "maestria"), ("Doctorado en Derecho", "Postgrado", "doctorado"),
                                    ("Especialización en Pediatría", "Postgrado", "especializacion"), ("Notariado", "Postgrado", None),
                                    ("Notariado", "Grado", "grado"), ("Medicina (Cohorte 2010- 2017)", "Grado", None), ("Técnico Superior en Farmacia", "Pregrado", "tecnicatura"),
                                    ("Doctorado en Derecho", "Grado", "doctorado"), ("Masterado en Letras", "Postgrado", "maestria"), ("Derecho", "-", None)):
            self.assertEqual(py.nivel_de(nombre, tipo), nivel, nombre)

    def test_nombre_sin_tramite_ni_erratas(self):
        for crudo, limpio in (("Contaduría Pública – Rectificación Horas", "Contaduría Pública"),
                              ("Medicina Veterinaria/ Nota MEC N° 32/1983 Ley 663/1960 art. 3°", "Medicina Veterinaria"),
                              ("Kinesiología y Fisioterapia– Pregrado", "Kinesiología y Fisioterapia"), ("Ingemería Informática", "Ingeniería Informática"),
                              ("Lic. En Ciencias de la Educación con Énfasis enIdiomática", "Licenciatura en Ciencias de la Educación con Énfasis en Idiomática"),
                              ("Ingeniería Agronómica", "Ingeniería Agronómica"), ("Ingeniería Agronómic", "Ingeniería Agronómica"),
                              ("Licenciatura en Educación de Ciencias Básicas y", ""), ("Licenciatura en Ciencias Contables", "Licenciatura en Ciencias Contables"),
                              ("Maestría en Zootecnia - Magister Profesional en Zootecnia", "Maestría en Zootecnia")):
            self.assertEqual(py.programa_de(crudo), limpio, crudo)

    def test_ciudades(self):
        for sede, ciudades in (("Caaguazú/Coronel Oviedo", ["Caaguazú/Coronel Oviedo"]), ("Filial Caaguazú", ["Caaguazú/Caaguazú"]),
                               ("Central/Ciuda d del Este", ["Alto Paraná/Ciudad del Este"]), ("Sede Salto Del Guairá", ["Canindeyú/Salto del Guairá"]),
                               ("San Pedro del Paraná", ["Itapúa/San Pedro del Paraná"]), ("Campus Itapúa", []), ("Santa Rita del Monday", []),
                               ("San Juan Bautista – Misiones", ["Misiones/San Juan Bautista"]), ("Itauguá", ["Central/Itauguá"])):
            self.assertEqual(py.ciudades_de(sede), ciudades, sede)

    def test_central_es_la_ciudad_de_la_institucion(self):
        filas, _ = py.leer("Ciudad: Luque URL: x " + pagina(("Derecho", "Grado", "Sede Central", "", "1", "-"), ("Derecho", "Grado", "Campus Itapúa", "", "1", "-")), "Universidad X", "u")
        self.assertEqual((filas[0]["sedes"], filas[0]["observaciones"]), ("Central/Luque", "sede según el registro: Campus Itapúa"))
        self.assertEqual(filas[0]["ofertas"], "presencial@Central/Luque; presencial@Itapúa/")

    def test_nombre_sin_modalidad(self):
        self.assertEqual(py.programa_de("Licenciatura en Administración Publica – Modalidad Educación a Distancia (EaD)"),
                         "Licenciatura en Administración Publica")
        self.assertEqual(py.programa_de("Ciencias de la Educación (Énfasis en Matemática)"), "Ciencias de la Educación (Énfasis en Matemática)")


if __name__ == "__main__":
    unittest.main()
