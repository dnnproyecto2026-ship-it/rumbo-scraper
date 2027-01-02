"""Publication, with rumboi's real importer and a local base with its schema. Without them, skipped.

It leaves that base as it found it: what it writes, it undoes, and that is half of what is being tested.
"""

import json
import os
import shutil
import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from rumbo_scraper.agentes import publicador
from rumbo_scraper.agentes.despachador import configuracion
from rumbo_scraper.agentes.huecos import padron
from rumbo_scraper.agentes.staging import Staging

URL = os.environ.get("RUMBO_STAGING_DATABASE_URL", "")
IMPORTADORES = Path(os.environ.get("RUMBO_APP", "/no")) / "database" / "scripts"
LISTO = urlsplit(URL).hostname in ("localhost", "127.0.0.1") and (IMPORTADORES / "importar_paises.py").exists() and shutil.which("psql")


class PermisoTest(unittest.TestCase):
    """The gates of production: none of these opens a connection."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.ok = Path(t.name)
        self.cfg = configuracion(local=Path("/no/hay"))
        self.lote = {"id": "BO-1", "estado": "ensayado", "informe": {"destino": "base.ejemplo"}}

    def motivos(self, hora=3, quien="PUB", url="postgres://u@base.ejemplo/x"):
        return publicador.permiso(self.lote, url, self.cfg, quien, self.ok, datetime(2027, 1, 2, hora))

    def test_apagada_de_fabrica(self):
        self.assertTrue(any("apagada" in m for m in self.motivos()))

    def test_habilitada_pide_ensayo_hora_persona_y_ser_el_publicador(self):
        self.cfg["produccion"]["habilitada"] = True
        self.assertEqual(self.motivos(), ["falta que una persona apruebe este lote"])
        (self.ok / "BO-1.ok").touch()
        self.assertEqual(self.motivos(), [])
        self.assertTrue(self.motivos(hora=12))
        self.assertTrue(self.motivos(quien="BO-GRA"))
        self.assertTrue(self.motivos(url="postgres://u@otra.base/x"))
        self.lote["estado"] = "observado"
        self.assertTrue(self.motivos())

    def test_argentina_no_va_por_aca(self):
        with self.assertRaises(publicador.NoPublica):
            publicador.generar_sql(None, "AR-20270101-x", "postgres://localhost/x", Path("/no"))


@unittest.skipUnless(LISTO, "hace falta RUMBO_STAGING_DATABASE_URL local y RUMBO_APP")
class LoteTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.staging = Staging(Path(t.name))
        self.addCleanup(self.staging.cerrar)
        self.cfg = configuracion(local=Path("/no/hay"))

    def aprobar(self, programas, campo, valor):
        for p in programas:
            self.staging.db.execute("insert into observaciones values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,null)", (
                p.clave, campo, json.dumps(valor(p)), p.pais, p.codigo, p.universidad, p.programa, p.nivel, p.archivo, "https://a.edu.bo/x", "línea", "h", time.time(),
                "BO-GRA", "AUD", time.time(), "t"))

    def test_ensaya_sin_dejar_nada_aplica_repite_y_vuelve_atras(self):
        self.aprobar([p for p in padron("BO") if p.nivel == "grado" and not p.fila["titulo"]][:12], "titulo", lambda p: f"Licenciado de prueba en {p.programa}"[:80])
        antes = publicador.foto(URL, "BO")
        lote = self.staging.lotear("BO", 8)
        self.assertIsNone(self.staging.lotear("BO", 0))
        informe = publicador.ensayar(self.staging, lote, URL, IMPORTADORES, self.cfg)
        self.assertEqual(publicador.foto(URL, "BO"), antes)
        self.assertEqual(informe["datos_pisados"], 0)
        with self.assertRaises(publicador.NoPublica):
            publicador.aplicar(self.staging, lote, URL, self.cfg, quien="BO-GRA")
        publicador.aplicar(self.staging, lote, URL, self.cfg)
        una = publicador.foto(URL, "BO")
        self.assertNotEqual(una["ofertas"], antes["ofertas"])
        self.assertFalse([v for v in una["ofertas"].values() if v[5] == "publicada"])
        publicador._psql(URL, (self.staging.carpeta / "lotes" / lote / "lote.sql").read_text())   # the same batch again
        self.assertEqual(publicador.foto(URL, "BO"), una)
        publicador.deshacer(self.staging, lote, URL, self.cfg)
        self.assertEqual(publicador.foto(URL, "BO"), antes)

    def test_un_sql_que_borra_no_pasa(self):
        for malo in ("delete from ofertas;", "  DROP table ofertas;", "truncate ofertas;"):
            self.assertTrue(publicador._PROHIBIDO.search("begin;\n" + malo + "\ncommit;"))


if __name__ == "__main__":
    unittest.main()
