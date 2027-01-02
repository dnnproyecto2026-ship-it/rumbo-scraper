import unittest

from rumbo_scraper import verificacion as v

from rumbo_scraper.database.verificar_catalogo import ERRATAS_ACEPTADAS, _errata_aceptada

(CLAVE, (URL, ERRATA)), = ERRATAS_ACEPTADAS.items()


class ErrataAceptada(unittest.TestCase):
    def test_solo_con_la_pagina_que_la_dice(self):
        self.assertEqual(_errata_aceptada(*CLAVE, {URL: v.plano(f"Finanzas I {ERRATA} Impuestos")}), ("verificado", URL))
        self.assertIsNone(_errata_aceptada(*CLAVE, {URL: v.plano("Finanzas I Impuestos")}))
        self.assertIsNone(_errata_aceptada(*CLAVE, {"https://otra": v.plano(ERRATA)}))

    def test_ninguna_otra_materia(self):
        self.assertIsNone(_errata_aceptada(CLAVE[0], CLAVE[1], "Auditoría operativa", {URL: v.plano(ERRATA)}))
        self.assertIsNone(_errata_aceptada("uba", *CLAVE[1:], {URL: v.plano(ERRATA)}))


if __name__ == "__main__":
    unittest.main()
