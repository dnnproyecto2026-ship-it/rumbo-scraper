import unittest

from rumbo_scraper.parsers import planes_sitios


def _filas(hasta: int) -> list[list[str]]:
    filas = [["1° AÑO", "1. Cocina 1*", "2. Seguridad e hi-\ngiene"]]
    for n in range(3, hasta + 1, 2):
        filas.append(["", f"{n}. Materia {n}", f"{n + 1}. Arte Culinario {n + 1}"])
        if n == 7:
            filas.append(["Sub Total", "544"])
    return filas + [["Sub Total", "544"], ["Total", "1632"]]


class UnidadesNumeradas(unittest.TestCase):
    def test_lee_los_numeros_seguidos_y_conserva_el_numero_del_curso(self):
        leidas = planes_sitios.unidades_numeradas_por_anio(_filas(16))
        self.assertEqual(len(leidas), 16)
        self.assertEqual(leidas[0], ("Cocina 1", 1))
        self.assertEqual(leidas[1], ("Seguridad e higiene", 1))
        self.assertEqual(leidas[3], ("Arte Culinario 4", 1))
        self.assertEqual(leidas[-1][1], 2)

    def test_con_un_numero_que_falta_no_lee_nada(self):
        filas = [f for f in _filas(16) if not any(c.startswith("5.") for c in f)]
        self.assertEqual(planes_sitios.unidades_numeradas_por_anio(filas), [])


if __name__ == "__main__":
    unittest.main()
