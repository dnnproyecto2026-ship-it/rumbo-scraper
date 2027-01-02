"""The status file: its shape, what it must never carry, and its way out."""

import json
import os
import re
import unittest
from unittest import mock

import httpx

from rumbo_scraper.agentes import tablero
from rumbo_scraper.agentes import cola as c
from tests.test_agentes import RAIZ
from tests.test_agentes_rondas import Rondas


def forma(x):
    """The keys all the way down; a list is the shape of its items, and None fits anywhere."""
    if isinstance(x, dict):
        return {k: forma(v) for k, v in x.items()}
    if isinstance(x, list):
        return [forma(v) for v in x]
    return None


class TableroTest(Rondas):
    def igual(self, a, b, donde=""):
        if isinstance(a, dict) and isinstance(b, dict):
            if "sitio" not in donde.split(".")[-1] or a and b:
                self.assertEqual(set(a), set(b), donde)
            for k in a:
                self.igual(a[k], b[k], f"{donde}.{k}")
        elif isinstance(a, list) and isinstance(b, list) and a and b:
            self.igual(a[0], b[0], donde + "[]")

    def test_la_forma_es_la_del_ejemplo_y_no_lleva_nada_de_mas(self):
        d = self.armar(lambda s, i, n: self.RARA(s, i, n), paises=("BO",))
        d.correr(hasta_vaciar=True)
        d.cola.db.execute("insert into intentos (ronda_id, pais, decision, sitio, porque, resultado, momento) values (1, 'BO', 'mejorar_lector', 'u0.edu.bo', ?, null, 1)",
                          ("falla /home/juan/rumbo/.env de juan@correo.com en 10.0.0.4:5432 con postgres://a:b@c/d",))
        d.cola.db.execute("insert into lectores values ('u0.edu.bo', 'BO', 'a_prueba', 1, 'x', 'y', 1)")
        d.cola.evento("GES", "necesita una persona", detalle="mirar https://u0.edu.bo/x")
        t = d.cola.agregar("leer:z", "leer", "BO-GRA", "BO", {"clave": "z", "programa": "Derecho", "universidad": "U", "url": "https://z.edu.bo/"}, dominio="z.edu.bo")
        self.assertEqual(d.cola.tomar("x")["id"], t)
        archivo = tablero.escribir(d.cola, d.staging, d.cfg)
        texto = archivo.read_text()
        hoy, ejemplo = json.loads(texto), json.loads((RAIZ / "agentes" / "estado.ejemplo.json").read_text())
        self.igual(forma(hoy), forma(ejemplo))
        self.assertEqual(hoy["version"], ejemplo["version"])
        self.assertEqual(len(hoy["agentes"]), 34)
        self.assertEqual([a["haciendo"]["programa"] for a in hoy["agentes"] if a["haciendo"]], ["Derecho"])
        self.assertEqual((hoy["turno"]["nombre"], hoy["turno"]["estado"]), ("Bolivia", "no_llega"))
        for secreto in ("/home/", "juan@", "10.0.0.4", "postgres://", str(self.tmp)):
            self.assertNotIn(secreto, texto)
        self.assertIn("https://u0.edu.bo/x", texto)
        self.assertIsNone(re.search(r"Duración estándar", texto))   # the pages' words are not in it, only the proofs of what was approved

    RARA = staticmethod(lambda s, i, n: f"<html><main><h1>{n}</h1><p>Título que otorga: Licenciado en {n}</p><p>Duración estándar del cursado: 5 años</p></main></html>")

    def test_se_manda_solo_con_direccion_segura_y_secreto_y_no_frena_nada(self):
        cola, recibidos = c.Cola(self.tmp / "cola.sqlite"), []
        archivo = self.tmp / "estado.json"
        archivo.write_text('{"version": 1}')

        def web(codigo):
            return httpx.Client(transport=httpx.MockTransport(lambda p: (recibidos.append(p), httpx.Response(codigo, headers={"Location": "https://otro.com"}))[1]))
        for entorno, manda in (({}, 0), ({"RUMBO_ESTADO_URL": "http://a.com", "RUMBO_ESTADO_SECRETO": "x" * 30}, 0), ({"RUMBO_ESTADO_URL": "https://a.com/x", "RUMBO_ESTADO_SECRETO": "corto"}, 0),
                               ({"RUMBO_ESTADO_URL": "https://a.com/x", "RUMBO_ESTADO_SECRETO": "x" * 30}, 1)):
            recibidos.clear()
            with mock.patch.dict(os.environ, entorno):
                e = tablero.Envio(cola, http=web(302))
            with mock.patch.object(tablero.time, "monotonic", return_value=5.0):   # a machine that has just started
                e.mandar(archivo)
                if e.hilo:
                    e.hilo.join()
                e.mandar(archivo)   # (within the minute: not again)
            self.assertEqual(len(recibidos), manda, entorno)
        self.assertEqual((recibidos[0].headers["authorization"], recibidos[0].content), (f"Bearer {'x' * 30}", b'{"version": 1}'))
        self.assertEqual(cola.db.execute("select detalle from eventos").fetchone()["detalle"], "contesta 302")
        cola.cerrar()


if __name__ == "__main__":
    unittest.main()
