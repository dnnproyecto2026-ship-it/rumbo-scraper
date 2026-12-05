import unittest

from rumbo_scraper.database.exportar_catalogo import sin_planes_repartidos


def _plan(carrera):
    return [{"carrera_o_programa": carrera, "nombre_materia": f"Materia {i}"} for i in range(12)]


class DosNombresDeUnaCarrera(unittest.TestCase):
    def test_los_dos_nombres_de_administracion_conservan_el_plan(self):
        filas = _plan("Profesorado de Administración") + _plan("Profesorado de Ciencias de la Administración")
        self.assertEqual(sin_planes_repartidos(filas), filas)

    def test_dos_carreras_distintas_con_el_mismo_plan_se_quitan(self):
        self.assertEqual(sin_planes_repartidos(_plan("Profesorado de Administración") + _plan("Profesorado de Historia")), [])


if __name__ == "__main__":
    unittest.main()
