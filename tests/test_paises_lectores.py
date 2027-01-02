import unittest
from unittest import mock

import csv
import os
import tempfile

from rumbo_scraper.paises import bolivia, cargar, chile, peru, uruguay, uruguay_publicas


def _fila(**cambios):
    base = {"Código IES": 1, "Nombre IES": "UNIVERSIDAD X", "Tipo Institución 1": "Universidades", "Nombre Carrera": "MEDICINA",
            "Nivel Carrera": "Profesional Con Licenciatura", "Nombre Título": "MEDICO CIRUJANO", "Grado Académico": "LICENCIADO",
            "Régimen": 1, "Duración formal del Régimen": 14, "Modalidad": "Presencial", "Cine-F 13 Área": "Salud",
            "Acreditación Carrera o Programa": "Acreditada", "Comuna Sede": "SANTIAGO", "Vigencia": chile.ABIERTA,
            "Tipo Carrera": chile.REGULAR, "Plan Especial": "NO APLICA", "Requisito Ingreso": "Educación Media"}
    base.update(cambios)
    return base


class ChileTest(unittest.TestCase):
    def leer(self, filas):
        with mock.patch.object(chile, "_filas", return_value=filas):
            return chile.leer_programas("x")

    def test_la_duracion_es_la_del_plan_que_toma_alumnos_nuevos(self):
        # The old 14-semester version takes no new students; the new 12-semester one does.
        [p] = self.leer([_fila(Vigencia="Vigente sin estudiantes nuevos"), _fila(**{"Duración formal del Régimen": 12})])
        self.assertEqual(p["duracion_anios"], 6.0)
        self.assertEqual(p["observaciones"], "")

    def test_un_programa_cerrado_lo_dice(self):
        [p] = self.leer([_fila(Vigencia="Vigente sin estudiantes nuevos")])
        self.assertEqual(p["observaciones"], "Sin estudiantes nuevos en la oferta 2026 (SIES)")
        self.assertEqual(p["duracion_anios"], 7.0)

    def test_un_plan_especial_dice_que_pide_para_entrar(self):
        [p] = self.leer([_fila(**{"Tipo Carrera": "Plan Especial", "Plan Especial": "PLAN PARA TRABAJADORES",
                                  "Requisito Ingreso": "Título Profesional"})])
        self.assertEqual(p["observaciones"], "Plan Especial: Plan para trabajadores. Requisito de ingreso: Título Profesional")

    def test_un_plan_especial_sin_descripcion_no_la_inventa(self):
        [p] = self.leer([_fila(**{"Tipo Carrera": "Plan Regular de Continuidad", "Requisito Ingreso": "Técnico de Nivel Superior"})])
        self.assertEqual(p["observaciones"], "Plan Regular de Continuidad. Requisito de ingreso: Técnico de Nivel Superior")

    def test_junta_las_modalidades_y_las_sedes_abiertas(self):
        [p] = self.leer([_fila(), _fila(Modalidad="Semipresencial", **{"Comuna Sede": "TEMUCO"}),
                         _fila(Modalidad="No Presencial", Vigencia="Vigente sin estudiantes nuevos", **{"Comuna Sede": "ARICA"})])
        self.assertEqual(p["modalidad"], "Presencial; Semipresencial")
        self.assertEqual(p["sedes"], "Santiago; Temuco")


class BoliviaTest(unittest.TestCase):
    def test_modalidades_de_la_guia(self):
        self.assertEqual(bolivia.MODALIDADES[bolivia._sin_acentos("Semipresencial")], "Semipresencial")
        self.assertIsNone(bolivia.MODALIDADES.get(bolivia._sin_acentos("-")))

    def test_duracion_en_meses(self):
        self.assertEqual(bolivia.anios_de("18 MESES"), 1.5)

    def test_marcas_de_notas_al_pie(self):
        self.assertEqual(bolivia.sin_marcas("DERECHO *"), ("DERECHO", ["*"]))
        self.assertEqual(bolivia.sin_marcas("ECONOMÍA (2)"), ("ECONOMÍA", ["2"]))
        self.assertEqual(bolivia.sin_marcas("INDUSTRIAS ALIMENTARÍAS *, **"), ("INDUSTRIAS ALIMENTARÍAS", ["*", "**"]))
        self.assertEqual(bolivia.sin_marcas("INGENIERÍA AGROPECUARIA4"), ("INGENIERÍA AGROPECUARIA", ["4"]))
        self.assertEqual(bolivia.sin_marcas("5 AÑOS (5)"), ("5 AÑOS", ["5"]))
        self.assertEqual(bolivia.sin_marcas("***"), ("", ["***"]))
        self.assertEqual(bolivia.sin_marcas("PEDAGOGÍA SOCIAL PRODUCTIVA (*)"), ("PEDAGOGÍA SOCIAL PRODUCTIVA", ["*"]))
        self.assertEqual(bolivia.sin_marcas("MEDICINA"), ("MEDICINA", []))

    def test_notas_y_duracion_de_una_nota(self):
        notas = bolivia.notas_al_pie(["* Programa actualmente no vigente", "** Carrera en etapa de cierre",
                                      "(*) Cambio de nombre:", "• Lic. en Auditoría por Contaduría Pública.",
                                      "*** 5 años + 12 meses de internado rotatorio + 3 meses de servicio rural obligatorio"])
        self.assertEqual(notas["*"], "Programa actualmente no vigente")
        self.assertEqual(bolivia.notas_al_pie(["(**) Carreras no ofertadas temporalmente."]), {"**": "Carreras no ofertadas temporalmente."})
        self.assertTrue(bolivia.CERRADA.search(notas["**"]))
        self.assertEqual(bolivia.anios_de_nota(notas["***"]), 6.25)
        self.assertEqual(bolivia.anios_de_nota("5 años + 1 semestre turno vespertino"), "")

    def test_sede_de_la_columna_de_unidad(self):
        self.assertEqual(bolivia.lugar_de_unidad("HUANUNI"), "Huanuni")
        self.assertEqual(bolivia.lugar_de_unidad("BATALLAS (LA PAZ)"), "Batallas")
        self.assertEqual(bolivia.lugar_de_unidad("CRU-NA SEDE UNIVERSITARIA LOCAL IXIAMAS"), "Ixiamas")
        self.assertEqual(bolivia.lugar_de_unidad("CONO SUR(AIQUILE)"), "Aiquile")
        self.assertEqual(bolivia.lugar_de_unidad("FACULTAD DE MEDICINA"), "")
        self.assertEqual(bolivia.lugar_de_unidad("CIENCIAS PURAS Y NATURALES"), "")

    def test_universidad_que_empieza_a_mitad_de_pagina(self):
        lineas = ["ZOOTECNIA LICENCIATURA 5 AÑOS R.S. No. 283 14/07/1997",
                  "UNIVERSIDAD BOLIVIANA DE INFORMÁTICA – SUBSEDE LA PAZ",
                  "RESOLUCIÓN DE APERTURA: R.M. No. 350 DEL 12/10/2005",
                  "UNIVERSIDAD ADVENTISTA DE BOLIVIA ........ 64"]
        self.assertIsNone(bolivia.cabecera_en(lineas, 0))
        self.assertEqual(bolivia.cabecera_en(lineas, 1), ("UNIVERSIDAD BOLIVIANA DE INFORMÁTICA", "La Paz"))
        self.assertIsNone(bolivia.cabecera_en(lineas, 3))


class UruguayTest(unittest.TestCase):
    def test_toma_la_duracion_del_sitio_y_dice_de_donde(self):
        filas = [{"codigo_universidad": "u", "programa": "Medicina", "nivel": "grado", "titulo": "Doctor en Medicina",
                  "duracion_anios": "", "observaciones": "planes: 2010"},
                 {"codigo_universidad": "u", "programa": "Odontología", "nivel": "grado", "titulo": "Odontólogo",
                  "duracion_anios": "", "observaciones": ""}]
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "dur.tsv")
            with open(ruta, "w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh, delimiter="\t")
                w.writerow(["codigo_universidad", "programa", "nivel", "titulo", "duracion_anios", "lo_que_dice", "url"])
                w.writerow(["u", "Medicina", "grado", "Doctor en Medicina", "6.0", "6 años", "https://u.edu.uy/medicina"])
            self.assertEqual(uruguay.con_duraciones(filas, ruta), 1)
        self.assertEqual(filas[0]["duracion_anios"], "6.0")
        self.assertEqual(filas[0]["observaciones"], "planes: 2010; duración: https://u.edu.uy/medicina")
        self.assertEqual(filas[1]["duracion_anios"], "")


class PeruTest(unittest.TestCase):
    def test_duracion_modalidad_y_cursos_de_sunedu(self):
        filas = [{"codigo_universidad": "1", "programa": "Administración", "nivel": "grado"},
                 {"codigo_universidad": "1", "programa": "Gastronomía", "nivel": "grado"}]
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "tuni.tsv")
            with open(ruta, "w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh, delimiter="\t")
                w.writerow(["codigo_universidad", "programa", "nivel", "duracion_anios", "modalidad", "cursos", "autorizacion"])
                w.writerow(["1", "ADMINISTRACIÓN", "grado", "5", "Presencial/Semi-Presencial", "66", "Reconocido por Lic."])
                w.writerow(["1", "Gastronomía", "grado", "", "", "", "Declarado por la universidad"])
            self.assertEqual(peru.con_tuni(filas, ruta), 1)
        self.assertEqual((filas[0]["duracion_anios"], filas[0]["modalidad"], filas[0]["observaciones"]),
                         ("5", "Presencial; Semipresencial", "66 cursos (SUNEDU)"))
        self.assertEqual((filas[1]["duracion_anios"], filas[1]["observaciones"]),
                         ("", "declarado por la universidad, no revisado en el licenciamiento"))

    def test_grados_y_titulos_de_sunedu(self):
        filas = [{"codigo_universidad": "1", "programa": "Administración", "nivel": "grado"},
                 {"codigo_universidad": "1", "programa": "Física", "nivel": "grado"}]
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "menc.tsv")
            with open(ruta, "w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh, delimiter="\t")
                w.writerow(["codigo_universidad", "programa", "nivel", "mencion"])
                w.writerow(["1", "ADMINISTRACIÓN", "grado", "Bachiller en Ciencias Administrativas"])
                w.writerow(["1", "Administración", "grado", "Licenciado en Administración"])
                w.writerow(["1", "Administración", "grado", "Licenciado en Administración"])
            self.assertEqual(peru.con_menciones(filas, ruta), 1)
        self.assertEqual([f["grado_academico"] for f in filas],
                         ["Bachiller en Ciencias Administrativas; Licenciado en Administración", ""])

    def test_duracion_del_sitio_solo_donde_sunedu_no_la_da(self):
        filas = [{"codigo_universidad": "14", "programa": "Programa de Segunda Especialidad Profesional en Pediatría",
                  "nivel": "especializacion", "duracion_anios": "", "observaciones": "declarado por la universidad"},
                 {"codigo_universidad": "14", "programa": "Neuropsicología", "nivel": "especializacion",
                  "duracion_anios": "1.0", "observaciones": ""}]
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "sitios.tsv")
            with open(ruta, "w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh, delimiter="\t")
                w.writerow(["codigo_universidad", "programa", "nivel", "duracion_anios", "lo_que_dice", "url"])
                w.writerow(["14", "Programa de Segunda Especialidad Profesional en Pediatría", "especializacion", "3.0", "Duración: 3 años", "https://u/pediatria/"])
                w.writerow(["14", "Neuropsicología", "especializacion", "2.0", "Duración: 2 años", "https://u/n/"])
            self.assertEqual(peru.con_sitios(filas, ruta), 1)
        self.assertEqual([(f["duracion_anios"], f["observaciones"]) for f in filas],
                         [("3.0", "declarado por la universidad. duración: https://u/pediatria/"), ("1.0", "")])


def _udelar(nombre, meses, creditos):
    return (f"<html><body><a>Menú</a><h1>{nombre}</h1><div>{nombre}</div><div>Área Ciencias de la Salud</div><div>Facultad de Medicina</div>"
            f"<p>Texto.</p><div>Duración (meses)</div><div>{meses}</div><div>Créditos</div><div>{creditos}</div>"
            "<div>Sede</div><div>Facultad de Medicina</div><div>Sede Paysandú</div><div>Enlace externo</div><div>https://x</div>"
            "<div>Anterior</div></body></html>")


class UruguayPublicasTest(unittest.TestCase):
    def test_udelar_meses_creditos_y_sedes(self):
        f = uruguay_publicas.leer_udelar(_udelar("LICENCIATURA EN NUTRICIÓN", "48", "360"), "https://udelar.edu.uy/carrera/n")
        self.assertEqual((f["programa"], f["nivel"], f["duracion_anios"], f["observaciones"], f["sedes"]),
                         ("Licenciatura en Nutrición", "grado", "4", "360 créditos", "Facultad de Medicina; Sede Paysandú"))

    def test_udelar_meses_que_no_cuadran_con_los_creditos_no_se_usan(self):
        f = uruguay_publicas.leer_udelar(_udelar("TECNÓLOGO EN MADERA", "60", "270"), "u")
        self.assertEqual((f["nivel"], f["duracion_anios"], f["observaciones"]), ("tecnicatura", "", "270 créditos. la página dice 60 meses"))

    def test_udelar_deja_afuera_los_ciclos(self):
        self.assertIsNone(uruguay_publicas.leer_udelar(_udelar("CIO AREA SALUD", "12", "90"), "u"))

    def test_utec_tarjeta(self):
        html = ('<h5 class="card-title fw-bold">Tecnólogo en Control Ambiental</h5><p class="card-footer bg-transparent">'
                '<span class="fw-bold">DURACIÓN:</span> 1 año y medio<br><span class="fw-bold">UBICACIÓN:</span> Paysandú · Rivera</p>'
                '<a href="/es/que-estudiar/carreras/tecnologo-en-control-ambiental/" class="stretched-link"></a>')
        [f] = uruguay_publicas.leer_utec(html)
        self.assertEqual((f["nivel"], f["duracion_anios"], f["sedes"], f["fuente_url"]),
                         ("tecnicatura", "1.5", "Paysandú; Rivera", "https://utec.edu.uy/es/que-estudiar/carreras/tecnologo-en-control-ambiental/"))

    def test_posgrados_udelar(self):
        p1 = "<h1>x</h1><p>Requisitos: graduados de una carrera de al menos cuatro años de duración</p><p>Duración: 24 meses</p>"
        filas = uruguay_publicas.posgrados_udelar([
            ("Facultad de Derecho", "Especialización y Maestría en Derecho Comercial", "u1", "<p>Duración: 5 semestres</p>"),
            ("Facultad de Ciencias Sociales", "Maestría en Ciencia Política", "u2", p1),
            ("Facultad de Derecho", "Especialización de Derecho Procesal", "u3", ""),
            ("Facultad de Derecho", "Especialización en Derecho Procesal", "u4", ""),
            ("Facultad de Ciencias Sociales", "Diploma en Economía abre inscripciones", "u5", ""),
            ("Facultad de Ciencias", "Doctorado", "u6", "")])
        self.assertEqual([(f["programa"], f["nivel"], f["duracion_anios"]) for f in filas],
                         [("Especialización en Derecho Comercial", "especializacion", ""), ("Maestría en Derecho Comercial", "maestria", ""),
                          ("Maestría en Ciencia Política", "maestria", "2"), ("Especialización en Derecho Procesal", "especializacion", "")])
        self.assertEqual(filas[2]["observaciones"], "Facultad de Ciencias Sociales; duración: Duración: 24 meses")

    def test_el_cargador_usa_la_pagina_de_cada_carrera(self):
        sql = cargar.sql(".")
        self.assertIn("https://udelar.edu.uy/carrera/abogacia", sql)
        self.assertIn("URY,universidad-tecnologica-del-uruguay,Universidad Tecnológica del Uruguay,Universidad pública,Pública,"
                      "https://utec.edu.uy/es/que-estudiar/carreras/", sql)


class UruguayPublicasCompletarTest(unittest.TestCase):
    def test_completa_solo_lo_vacio(self):
        completar = uruguay_publicas.completar
        filas = [{"codigo_universidad": "u", "programa": "Maestría en X", "nivel": "maestria", "titulo": "", "duracion_anios": "3"}]
        datos = [{"universidad": "u", "programa": "Maestría en X", "nivel": "", "campo": "titulo", "valor": "Magíster en X"},
                 {"universidad": "u", "programa": "Maestría en X", "nivel": "maestria", "campo": "duracion_anios", "valor": "2"},
                 {"universidad": "u", "programa": "Maestría en X", "nivel": "doctorado", "campo": "titulo", "valor": "otro"}]
        self.assertEqual(completar(filas, datos), 1)
        self.assertEqual((filas[0]["titulo"], filas[0]["duracion_anios"]), ("Magíster en X", "3"))



class DuracionesCorregidas(unittest.TestCase):
    def test_chile_regimen_4_usa_los_semestres(self):
        self.assertEqual(chile._anios({"Régimen": 4, "Duración formal del Régimen": 20, "Duración Estudios": 8}), 4.0)
        self.assertEqual(chile._anios({"Régimen": 2, "Duración formal del Régimen": 5, "Duración Estudios": 4}), 1.67)

    def test_bolivia_descarta_las_erratas_de_la_guia(self):
        self.assertEqual(bolivia.duracion_creible(9.42, "doctorado"), "")
        self.assertEqual(bolivia.duracion_creible(0.25, "maestria"), "")
        self.assertEqual(bolivia.duracion_creible(0.25, "especializacion"), 0.25)
        self.assertEqual(bolivia.duracion_creible(9.0, "grado"), 9.0)

    def test_uruguay_la_facultad_gana_sobre_el_catalogo(self):
        filas = [{"codigo_universidad": "u", "programa": p, "nivel": "tecnicatura", "duracion_anios": "5"} for p in "AB"]
        datos = [{"universidad": "u", "programa": p, "nivel": "tecnicatura", "campo": "duracion_corregida", "valor": v} for p, v in (("A", "3"), ("B", ""))]
        self.assertEqual(uruguay_publicas.completar(filas, datos), 2)
        self.assertEqual([f["duracion_anios"] for f in filas], ["3", ""])


if __name__ == "__main__":
    unittest.main()
