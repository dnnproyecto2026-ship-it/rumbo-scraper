"""The encoding a page declares in its own ``<meta>`` when the server's header names none."""

import unittest

import httpx

from rumbo_scraper.database.verificar_catalogo import _con_la_codificacion_de_la_pagina as leer

META = '<meta http-equiv="Content-Type" content="text/html; charset=iso-8859-1" /><li>Capacitación</li>'


def pagina(contenido: bytes, tipo: str = "text/html") -> httpx.Response:
    return httpx.Response(200, headers={"content-type": tipo}, content=contenido)


class CodificacionDeLaPagina(unittest.TestCase):
    def test_la_que_declara_la_pagina(self):
        self.assertIn("Capacitación", leer(pagina(META.encode("latin-1"))))

    def test_el_encabezado_manda(self):
        self.assertIsNone(leer(pagina(META.encode("latin-1"), "text/html; charset=iso-8859-1")))

    def test_utf8_aunque_declare_otra(self):
        self.assertIsNone(leer(pagina(META.encode("utf-8"))))

    def test_sin_declaracion_o_desconocida(self):
        self.assertIsNone(leer(pagina("<li>Capacitación</li>".encode("latin-1"))))
        self.assertIsNone(leer(pagina(META.replace("iso-8859-1", "nada-9").encode("latin-1"))))


if __name__ == "__main__":
    unittest.main()
