import unittest
from pathlib import Path

from rumbo_scraper.paises import mallas_umsa


class Umsa(unittest.TestCase):
    def test_todos_los_planes_se_leen(self):
        cuentas = {plan[1:3]: len(mallas_umsa.leer(*plan)) for plan in mallas_umsa.PLANES}
        self.assertEqual(len(mallas_umsa.PLANES), 44)
        self.assertEqual(len(cuentas), 41)  # both universities have Enfermería, Economía and Administración de Empresas
        self.assertEqual(cuentas[("Economía", "grado")], 46)  # Saracho: without electives and options
        self.assertEqual(cuentas[("Administración de Empresas", "grado")], 44)  # Saracho: without electives and options
        self.assertEqual(cuentas[("Ingeniería Química", "grado")], 52)  # 57 less three options and two electives
        self.assertEqual(cuentas[("Contaduría Pública", "grado")], 43)  # 8 + 7 + 9 + 8 + 11, as the document lists them
        self.assertEqual(cuentas[("Catastro y Ordenamiento Territorial", "tecnicatura")], 36)  # six a semester
        self.assertEqual(cuentas[("Electromecánica", "grado")], 52)  # the document numbers them 1 to 52
        self.assertEqual(cuentas[("Arqueología", "grado")], 52)  # 55 less three electives
        self.assertEqual(cuentas[("Antropología", "grado")], 42)  # 45 less three electives
        self.assertEqual(cuentas[("Arquitectura", "grado")], 30)  # levels 1 to 4; the fifth is the degree work
        self.assertGreaterEqual(min(cuentas.values()), 20)

    def test_semestres_y_anios(self):
        filas = mallas_umsa.leer("c", "p", "grado", "u", "1: A\n2: B\n3: C")
        self.assertEqual([(f[4], f[5]) for f in filas], [(1, "semestre 1"), (1, "semestre 2"), (2, "semestre 3")])
        self.assertEqual(mallas_umsa.leer("c", "p", "grado", "u", "año 1: A")[0][4:6], (1, ""))

    def test_plan_en_dos_documentos(self):
        self.assertEqual([f[7] for f in mallas_umsa.leer("c", "p", "grado", "u", "1: A\nhttp://b\n2: B")], ["u", "http://b"])

    def test_economia_de_la_umsa(self):
        filas = [f for f in mallas_umsa.filas() if f[1:3] == (mallas_umsa.UMSA, "Economía")]
        self.assertEqual(len(filas), 57 - 4 - 2)  # the 57 it declares, less four of a mention and two degree seminars

    def test_repetida_o_con_hueco_se_rechaza(self):
        for malla in ("1: A; a", "1: A\n5: B"):
            with self.assertRaises(ValueError):
                mallas_umsa.leer("c", "p", "grado", "u", malla)

    def test_nombres_corregidos_aceptados(self):
        aceptados = set(Path("data/correcciones/nombres_aceptados_bolivia_2026-12-27.txt").read_text().splitlines())
        nombres = {(f[2], f[6]) for f in mallas_umsa.filas()}
        for par in (("Ingeniería Civil", "Hormigón Armado I"), ("Electricidad", "Emprendimiento empresarial"), ("Filosofía", "Ontología")):
            self.assertIn(par, nombres)
            self.assertIn(par[1], aceptados)


if __name__ == "__main__":
    unittest.main()
