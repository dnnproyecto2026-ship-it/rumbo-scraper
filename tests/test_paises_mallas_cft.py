import re
import unittest

from rumbo_scraper.paises import mallas_araucania as ar
from rumbo_scraper.paises import mallas_cft_copiadas as cop
from rumbo_scraper.paises import mallas_idma as idma

TABLA = """<table><tr><th>I Semestre</th><th>II Semestre</th><th>III Semestre</th></tr>
<tr><td colspan="" rowspan=""><span> Ciclo <b>Vital</b> </span></td><td>Ética</td><td rowspan="2">Internado</td></tr>
<tr><td>Networking</td><td></td></tr><tr><td>Costos</td><td>Finanzas</td><td>Portafolio</td></tr></table>"""


class Araucania(unittest.TestCase):
    def test_celda_de_varias_filas(self):
        self.assertEqual(ar.plan_de_tabla(TABLA), [(1, "Ciclo Vital"), (1, "Networking"), (1, "Costos"), (2, "Ética"), (2, "Finanzas"),
                                                   (3, "Internado"), (3, "Portafolio")])

    def test_celda_de_mas(self):
        with self.assertRaises(ValueError):
            ar.plan_de_tabla(TABLA.replace("<td>Networking</td>", "<td>Networking</td><td>Otra</td>"))

    def test_lista_para_telefonos(self):
        lista = "".join(f"<p>{r} SEMESTRE</p><p>Materia {r}</p>" for r in ("I", "II", "III", "IV", "V"))
        self.assertEqual(ar.plan_de(lista + "<h2>Perfil de Egreso</h2><p>La persona titulada</p>"),
                         [(n, f"Materia {r}") for n, r in enumerate(("I", "II", "III", "IV", "V"), 1)])


class Copiadas(unittest.TestCase):
    def test_semestres_y_sin_repetidas_en_uno(self):
        for codigo, programa, url, semestres in cop.PLANES:
            self.assertEqual(len(semestres), 6 if codigo == "914" else 5, programa)
            self.assertTrue(url.endswith((".pdf", ".jpg")), programa)
            for semestre in semestres:
                materias = semestre.split("|")
                self.assertEqual(len(materias), len(set(materias)), programa)
                self.assertTrue(all(re.match(r"[A-ZÁÉÍÓÚÑ]", m) for m in materias), programa)


class Idma(unittest.TestCase):
    def test_diez_bimestres_son_dos_anios(self):
        filas = idma.filas()
        self.assertEqual({f[4] for f in filas if f[5] in ("bimestre 6", "semestre 1", "semestre 2")}, {1})
        self.assertEqual({f[4] for f in filas if f[5] in ("bimestre 7", "bimestre 10", "semestre 4")}, {2})
        self.assertEqual({len(t) for _, _, t in idma.PLANES}, {5, 10})

    def test_sin_repetidas(self):
        for programa in {f[2] for f in idma.filas()}:
            materias = [f[6] for f in idma.filas() if f[2] == programa]
            self.assertEqual(len(materias), len(set(materias)), programa)
            self.assertNotIn("", materias)


if __name__ == "__main__":
    unittest.main()
