import unittest

from rumbo_scraper.parsers import planes_sitios


def _modulo(titulo: str, basura: str = "Aa _—_——") -> list[str]:
    return ["promoción en la carrera docente.", "", titulo, basura, "", "Carga horaria: 64 horas reloj",
            "El objetivo general del módulo es introducir al estudiante en los marcos teóricos."]


class ModulosPorCargaHoraria(unittest.TestCase):
    def test_titulos_con_marcas_del_ocr_y_anios_por_formacion_general(self):
        lineas = ["« Salud Pública y Salud Mental", "Salud mental, salud pública y salud comunitaria",
                  "Prácticas Profesionalizantes 1: 128 horas", "Psicología de los Ciclos Vitales o"]
        for titulo in ("CAMPO DE FORMACIÓN GENERAL SALUD PÚBLICA Y SALUDO MENTAL", "PSICOLOGÍA DE LOS CICLOS WITALES UN ''",
                       "CAMPO DE FORMACIÓN GENERAL ÉTICA", "PRÁCTICAS PROFE SIONALIZANTES 2"):
            lineas += _modulo(titulo)
        materias = planes_sitios.modulos_por_carga_horaria("\n".join(lineas))
        self.assertEqual([a for _, a in materias], [1, 1, 1, 2, 2])
        nombres = [n for n, _ in materias]
        self.assertEqual(nombres[0], "Salud Pública y Salud Mental")
        self.assertIn("Prácticas Profesionalizantes 1", nombres)
        self.assertEqual(nombres[-1], "Prácticas Profesionalizantes 2")


if __name__ == "__main__":
    unittest.main()
