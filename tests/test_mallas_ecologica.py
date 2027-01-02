import unittest

from rumbo_scraper.paises import mallas_ecologica as m


def semestre(nombre, *cursos):
    return f'<h3 style="color:#107B22;">{nombre} SEMESTRE</h3><p>' + "".join(f'<img src="img/check.png">{c}<br/>' for c in cursos) + "</p>"


class Ecologica(unittest.TestCase):
    def test_ordena_semestres_y_deja_afuera_lo_que_no_es_materia(self):
        pagina = "MALLA CURRICULAR" + semestre("PRIMER", "Biología", "Electiva I") + semestre("TERCER", "Biología", "Internado rotatorio", "Idioma guaraní II Salud ocupacional") + semestre("SEGUNDO", "química")
        self.assertEqual(m.leer(pagina), [(1, "Biología"), (2, "Química"), (3, "Idioma guaraní II"), (3, "Salud ocupacional")])

    def test_si_falta_un_semestre_no_se_carga(self):
        self.assertEqual(m.leer("MALLA CURRICULAR" + semestre("PRIMER", "A") + semestre("TERCER", "B")), [])

    def test_mallas_transcritas(self):
        cuentas = {}
        for (programa, _), malla in m.IMAGENES.items():
            cursos = m.transcrita(malla)
            self.assertEqual(sorted({s for s, _ in cursos}), list(range(1, 11)))
            self.assertEqual(len({n.lower() for _, n in cursos}), len(cursos))
            cuentas[programa] = len(cursos)
        # Boxes of the ten semesters, less the electives and Odontología's two internships.
        self.assertEqual(cuentas, {"Medicina": 65 - 4, "Odontología": 60 - 1 - 2})


if __name__ == "__main__":
    unittest.main()
