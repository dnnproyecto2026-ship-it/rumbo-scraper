import unittest

from rumbo_scraper.paises import mallas_adventista_bolivia as m

GUION = r'var w=[{title:"Primer Semestre",subjects:["Epistemolog\xEDa","CPsicometr\xEDa","Electiva I"]},{title:"Segundo semestre",subjects:["Auditor\xEDa II","Pr\xE1ctica Profesional I","Bioestadistica","Epistemolog\xEDa","Internado"]}],R=["tesis"]'


class Adventista(unittest.TestCase):
    def test_lee_los_semestres_del_guion(self):
        self.assertEqual(m.listas(GUION)[0], (1, ["Epistemología", "CPsicometría", "Electiva I"]))

    def test_deja_afuera_lo_que_no_es_materia_y_lo_ajeno(self):
        self.assertEqual(m.leer("Psicología", m.listas(GUION)), [(1, "Epistemología"), (1, "Psicometría"), (2, "Bioestadística")])
        self.assertIn((2, "Auditoría II"), m.leer("Contaduría Pública", m.listas(GUION)))

    def test_si_falta_un_semestre_no_se_carga(self):
        self.assertEqual(m.leer("Psicología", [(1, ["A"]), (3, ["B"])]), [])

    def test_el_documento_guarda_los_nombres_como_se_publican(self):
        self.assertIn("<li>CPsicometría</li>", m.documento(m.listas(GUION)))


if __name__ == "__main__":
    unittest.main()
