import unittest

from rumbo_scraper.paises import mallas_iacc, mallas_uchile

CABEZA = "<tr><th>Asignatura</th><th>Carácter</th><th>Créditos</th></tr>"


def fila(*celdas):
    return "<tr>" + "".join(f"<td>{c}</td>" for c in celdas) + "</tr>"


class UChile(unittest.TestCase):
    def test_semestres(self):
        for texto, espera in (("SEMESTRE Nº2", (2, 2)), ("VIII Semestre", (8, 8)), ("Semestre IX - X", (9, 10)), ("Actividades del primer semestre", (1, 1)), ("Total semestral", None)):
            self.assertEqual(mallas_uchile.semestres(texto), espera, texto)

    def test_deja_afuera_electivos_y_totales(self):
        pagina = "<table>" + fila("Semestre III") + CABEZA + fila("Álgebra II*", "Obligatorio", "5") + fila("Curso X", "Electivo", "3") + fila("TOTAL CRÉDITOS", "", "30") + "</table>"
        self.assertEqual(mallas_uchile.leer(pagina), [(2, "semestre 3", "Álgebra II")])

    def test_columna_de_semestre(self):
        pagina = "<table>" + fila("Segundo Año") + "<tr><th>Asignatura</th><th>Sem.</th><th>Créditos</th></tr>" + fila("Fisiología", "I", "5") + fila("Patología", "IV", "5") + "</table>"
        self.assertEqual(mallas_uchile.leer(pagina), [(2, "semestre 3", "Fisiología"), (2, "semestre 4", "Patología")])

    def test_de_dos_menciones_queda_lo_comun(self):
        pagina = "<table>"
        for semestre, materias in (("Semestre I", ["Base"]), ("Semestre II", ["Común", "De una"]), ("Semestre II", ["Común", "De otra"])):
            pagina += fila(semestre) + CABEZA + "".join(fila(m, "Obligatorio", "5") for m in materias)
        self.assertEqual([m for *_, m in mallas_uchile.leer(pagina + "</table>")], ["Base", "Común"])


class Iacc(unittest.TestCase):
    def test_nombre(self):
        self.assertEqual(mallas_iacc.nombre("Taller Integrado ◆ C I C LO D E T I T U L AC I Ó N"), "Taller Integrado")
        self.assertEqual(mallas_iacc.nombre("Inteligencia Artiﬁcial Aplicada F O R M AC I Ó N C O M P L"), "Inteligencia Artificial Aplicada")
        self.assertEqual(mallas_iacc.nombre("Práctica Laboral 2 Cursos de formación"), "Práctica Laboral")
        self.assertEqual(mallas_iacc.nombre("Proyecto de Título I ◆ C I C LO D E T"), "Proyecto de Título I")


if __name__ == "__main__":
    unittest.main()
