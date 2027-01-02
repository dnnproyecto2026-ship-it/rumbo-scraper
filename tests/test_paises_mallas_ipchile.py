import unittest

from rumbo_scraper.paises.mallas_ipchile import elegir, mallas, por_anio


def panel(modalidad, n, *nombres):
    return (f'<a href="#malla_{modalidad}_s_{n}" id="malla_{modalidad}_s_{n}-tab"></a>'
            f'<div id="malla_{modalidad}_s_{n}">' + "".join(f'<p class="card-title">{x}</p>' for x in nombres) + "</div>")


class IpChile(unittest.TestCase):
    def test_presencial_primero(self):
        p = "".join(panel("regular_online", n, "Redes") + panel("regular_presencial", n, "Dise&ntilde;o", "Ética") for n in range(1, 5))
        self.assertEqual(elegir(mallas(p)), ("regular_presencial", {n: ["Diseño", "Ética"] for n in range(1, 5)}))

    def test_paneles_por_anio(self):
        def rotulo(n, texto):
            return f"""<a :aria-selected="tabActivo == 'malla_regular_online_s_{n}'"> {texto}<br> {n} </a>"""
        self.assertEqual(por_anio(rotulo(1, "AÑO") + rotulo(2, "AÑO"), "regular_online"), 1)
        self.assertEqual(por_anio(rotulo(1, "SEMESTRE"), "regular_online"), 2)
        self.assertEqual(por_anio(rotulo(1, "AÑO") + rotulo(2, "SEMESTRE"), "regular_online"), 0)

    def test_semestre_vacio_y_continuidad(self):
        self.assertEqual(elegir(mallas(panel("regular_presencial", 1, "Redes") + panel("regular_presencial", 2)))[1], {})
        self.assertEqual(elegir(mallas("".join(panel("continuidad_online", n, "Redes") for n in range(1, 5))))[1], {})


if __name__ == "__main__":
    unittest.main()
