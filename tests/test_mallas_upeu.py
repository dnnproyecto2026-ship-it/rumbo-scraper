import unittest

from rumbo_scraper.paises import mallas_upeu as m


def tarjeta(titulo, cursos, sub=""):
    lista = "".join(f'<li class="p1">{c}</li>' for c in cursos)
    return (f'<div class="et_pb dsm_card_carousel_child dsm_card_carousel_child_0 swiper-slide"><h1 class="dsm_card_title x">{titulo}</h1>'
            f'<div class="dsm_card_carousel_child_subtitle">{sub}</div><div class="dsm_card_carousel_child_description"><ul>{lista}</ul></div></div>')


class Upeu(unittest.TestCase):
    def test_lee_ciclos_y_no_arrastra_el_resto_de_la_pagina(self):
        pagina = tarjeta("PRIMER CICLO", ["Física I", "Fundamentos de Enfermería", "Clínica"]) + tarjeta("CICLO", ["Química"], "02") + "<ul><li>Banca y Finanzas</li></ul>"
        self.assertEqual(m.leer(pagina), [(1, "Física I"), (1, "Fundamentos de Enfermería Clínica"), (2, "Química")])

    def test_si_falta_un_ciclo_no_se_carga(self):
        self.assertEqual(m.leer(tarjeta("PRIMER CICLO", ["A"]) + tarjeta("TERCER CICLO", ["B"])), [])


if __name__ == "__main__":
    unittest.main()
