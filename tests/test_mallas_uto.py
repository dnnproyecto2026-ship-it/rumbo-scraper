import unittest

from rumbo_scraper.paises.mallas_uto import arquitectura, bloques, comunes, por_anio, por_codigo, por_semestre, salud, tecnica


def semestres(total="7"):
    return [f for n in range(1, 9) for f in ([str(n), "MAT 1", f"CÁLCULO\n{n}", "4", "0", "3", "7", "INGRESO"],
                                             [None, "TOTAL HORAS/SEMANA", None, "4", "0", "3", total, None])]


ANIOS = ("Primer", "Segundo", "Tercer", "Cuarto", "Quinto")


class Uto(unittest.TestCase):
    def test_semestres_con_sus_horas(self):
        self.assertEqual(por_semestre(semestres()), {n: [f"CÁLCULO {n}"] for n in range(1, 9)})

    def test_horas_que_no_suman_dejan_afuera_el_plan(self):
        self.assertEqual(por_semestre(semestres("8")), {})

    def test_solo_lo_comun_a_todas_las_menciones(self):
        self.assertEqual(comunes([{1: ["Física", "Puentes"], 2: ["Suelos"]}, {1: ["Física"], 2: ["Vías"]}]), {1: ["Física"], 2: []})
        self.assertEqual(comunes([{1: ["Física"]}, {}]), {})

    def test_solo_el_turno_diurno(self):
        texto = "".join(f"{a} año   1 asignaturas · 5 h/sem.\n A1010{i}   Costos {i}    5   Anual\n" for i, a in enumerate(ANIOS))
        self.assertEqual(por_anio(texto + "Turno vespertino\nPrimer año  9 asignaturas\n"), {i + 1: [f"Costos {i}"] for i in range(5)})
        self.assertEqual(por_anio(texto.replace("1 asignaturas", "2 asignaturas")), {})

    def test_arquitectura_sin_optativas(self):
        texto = "".join(f"   {a.upper()} AÑO\n  {i}   B1DEXP   EXPRESION {i}     6     DISEÑO\nOptativa   B1DTAL   TALLER    4    DISEÑO\n"
                        for i, a in enumerate(ANIOS, 1)) + "SEMANAS POR AÑO    40\nMATERIAS OBLIGATORIAS   1200\n"
        self.assertEqual(arquitectura(texto), {i: [f"EXPRESION {i}"] for i in range(1, 6)})
        self.assertEqual(arquitectura(texto.replace("1200", "1300")), {})

    def test_salud_cuenta_las_materias(self):
        tabla = ("<p>1 materias</p><table><tr><th>SIGLA</th><th>MATERIA</th></tr><tr><td>A1</td><td>ANATOM&Iacute;A</td></tr>"
                 "<tr><td></td><td>TOTAL</td></tr></table>")
        self.assertEqual(salud(tabla * 5), {n: ["ANATOMÍA"] for n in range(1, 6)})
        self.assertEqual(salud(tabla.replace("1 materias", "2 materias") * 5), {})

    def test_tecnica_suma_las_horas(self):
        tabla = ("<table><tr><th>SIGLA</th><th>ASIGNATURA</th><th>HT</th><th>HP</th><th>PRE</th></tr><tr><td>A1</td><td>F&Iacute;SICA</td>"
                 "<td>2</td><td>3</td><td></td></tr><tr><td></td><td></td><td></td><td>5</td><td></td></tr></table>")
        electivas = tabla.replace("<td>5</td>", "<td></td>")
        self.assertEqual(tecnica(tabla * 6 + electivas), {n: ["FÍSICA"] for n in range(1, 7)})
        self.assertEqual(tecnica(tabla.replace("<td>5</td>", "<td>6</td>") * 6), {})

    def test_por_codigo_exige_todos_los_codigos_del_texto(self):
        filas = [f for n in range(1, 6) for f in (["", "SIGLA", "NOMBRE"], [f"CJS {n}01", "", "COMUNI-\nCACIÓN*", "4"])]
        texto = "\n".join(f"CJS {n}01 COMUNICACIÓN" for n in range(1, 6))
        self.assertEqual(por_codigo(filas, texto), {n: ["COMUNICACIÓN"] for n in range(1, 6)})
        self.assertEqual(por_codigo(filas, texto + "\nCJS 502 TESIS"), {})
        self.assertEqual(por_codigo(filas, texto + "\nCJS 502 TESIS 4 3 1 0")[5], ["COMUNICACIÓN", "TESIS"])
        self.assertEqual(por_codigo(filas, texto + "\nTALLER DE\nCJS 502 TESIS 4 3 1 0"), {})

    def test_bloques_con_celdas_pegadas(self):
        filas = [["Nº", "Sigla", "Nombre HT", "HP", "Total"], ["1", "AGRO710\n1", "SUELOS 3", "2 2", "7", "INGRESO"],
                 ["TOTAL HORAS/SEMANA 3", "2 2", "7"], ["Prácticas Laborales", "3", "7", "10"], ["TOTAL HORAS / SEMANA", "3", "7", "10"]]
        self.assertEqual(bloques(filas), [["SUELOS"]])
        otro = [["Asignaturas", "Horas"], ["1", "AGRO8101", "I NTERACCIÓN SOCIAL", "3", "5"], ["Prácticas Laborales", "10"],
                ["TOTAL HORAS / SEMANA", "10"]]
        self.assertEqual(bloques(filas + otro + [["6", "4", "2", "0 12"]]), [["SUELOS"], ["INTERACCIÓN SOCIAL"]])
        self.assertEqual(bloques(filas + otro + [["6", "4", "2", "0 13"]]), [])
        self.assertEqual(bloques(filas[:2] + [["TOTAL HORAS/SEMANA", "8"]]), [])


if __name__ == "__main__":
    unittest.main()
