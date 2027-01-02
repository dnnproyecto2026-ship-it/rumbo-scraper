import unittest

from rumbo_scraper.paises.mallas_ucb_scz import plan


def h(t):
    return f'<h2 class="elementor-heading-title elementor-size-default">{t}</h2>'


def ul(*ms):
    return "<ul>" + "".join(f'<li><span class="elementor-icon-list-text">{m}</span></li>' for m in ms) + "</ul>"


class Scz(unittest.TestCase):
    def test_semestres_y_fin_en_el_menu(self):
        pagina = ul("Menú") + h("PLAN DE ESTUDIO") + "".join(h(f"Semestre {n}") + ul(f"Cálculo {n}", "&Eacute;tica") for n in range(1, 6))
        pagina += h("Arquitectura") + ul("+591 69194810")
        r = plan(pagina)
        self.assertEqual(len(r), 5)
        self.assertEqual(r[4], ("semestre 5", 3, ["Cálculo 5", "Ética"]))

    def test_por_anio_sin_la_marca(self):
        r = plan(h("PLAN DE ESTUDIO") + "".join(h(f"{n}° AÑO") + ul(f"Cirugía {n} (A)", "Salud Mental*Con la modalidad se opta") for n in range(1, 6)))
        self.assertEqual(r[1], ("año 2", 2, ["Cirugía 2", "Salud Mental"]))

    def test_un_semestre_que_falta_deja_afuera_el_plan(self):
        self.assertEqual(plan(h("PLAN DE ESTUDIO") + "".join(h(f"Semestre {n}") + ul(f"Física {n}") for n in (1, 2, 4, 5))), [])
        self.assertEqual(plan("<p>nada</p>"), [])

    def test_un_semestre_copiado_en_otro_deja_afuera_el_plan(self):
        listas = [("A", "B", "C"), ("D", "E", "F"), ("D", "E", "F"), ("G",)]
        self.assertEqual(plan(h("PLAN DE ESTUDIO") + "".join(h(f"Semestre {n}") + ul(*ms) for n, ms in enumerate(listas, 1))), [])


if __name__ == "__main__":
    unittest.main()
