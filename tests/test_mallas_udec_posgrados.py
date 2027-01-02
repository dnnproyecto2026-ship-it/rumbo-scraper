import unittest

from rumbo_scraper.paises.mallas_udec_posgrados import clave, leer_pagina


def bloque(tipo, *materias):
    return f'<h3 class="x">{tipo}</h3><ul id="malla-api-0-list">' + "".join(
        f'<li><p class="text-sm font-semibold leading-snug text-gray-800"> {m} </p></li>' for m in materias) + "</ul>"


class PosgradosUdecTest(unittest.TestCase):
    def test_solo_las_basicas_y_sin_tesis(self):
        pagina = ("<title>Doctorado en Historia – Postgrado UdeC</title> Listado de asignaturas del plan"
                  + bloque("Básica", "métodos ii", "Tesis i", "Examen de calificación", "Teoría del estado") + bloque("Especialidad", "Vaccinología"))
        self.assertEqual(leer_pagina(pagina), ("Doctorado en Historia", ["Métodos II", "Teoría del estado"]))

    def test_nombres_equivalentes(self):
        self.assertEqual(clave("Magíster en Ciencias con Mención en Química - U. de Concepción"), clave("MAGISTER EN CIENCIAS CON MENCION EN QUIMICA"))


if __name__ == "__main__":
    unittest.main()
