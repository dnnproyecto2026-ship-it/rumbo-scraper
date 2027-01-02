import unittest

from rumbo_scraper.paises import mallas_ureal as m


def tarjeta(semestre, *materias):
    return f'<div class="semestre-card"><h4><i class="x"></i>{semestre}° SEMESTRE </h4>' + "".join(f"<li><i></i>\n  {x}  </li>" for x in materias) + "</div>"


class Real(unittest.TestCase):
    def test_lee_las_tarjetas_y_escribe_entero_dcho(self):
        pagina = tarjeta(1, "Dcho. Romano", "DD.HH., Pluralismo") + tarjeta(8, "Taller de Grado II", "Electiva I (Mención)", "Práctica Forense Penal", "Práctica Pre-Profesional")
        self.assertEqual(m.leer(pagina), [(1, "Derecho Romano"), (1, "Derechos Humanos, Pluralismo"), (8, "Práctica Forense Penal")])


if __name__ == "__main__":
    unittest.main()
