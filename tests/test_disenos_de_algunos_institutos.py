import re
import unittest

from rumbo_scraper.database.planes_disenos import DE_ALGUNOS_INSTITUTOS


class DisenosDeAlgunosInstitutos(unittest.TestCase):
    def test_el_de_inicial_de_ciudad_alcanza_solo_a_los_institutos_de_su_resolucion(self):
        patron = next(p for prov, carrera, _, _, p in DE_ALGUNOS_INSTITUTOS if carrera.endswith("Educación Inicial"))
        for si in ("Instituto Santa Catalina (A-74)", "Escuela Normal Superior N° 04 Estanislao S. Zeballos",
                   "Instituto de Educación Superior Juan B.Justo"):
            self.assertTrue(re.search(patron, si), si)
        for no in ("Instituto Santa Ana y San Joaquin A-252", "Instituto A-740", "Instituto Saint Jean",
                   "Escuela Normal Superior N° 12"):
            self.assertFalse(re.search(patron, no), no)


if __name__ == "__main__":
    unittest.main()
