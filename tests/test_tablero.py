import unittest

from rumbo_scraper.database.tablero import documentos


class Tablero(unittest.TestCase):
    def test_agrupa_por_catalogo_y_explica_lo_que_falta(self):
        filas = [{"catalogo": "universidades", "clave": "UNR", "nombre": "Universidad Nacional de Rosario", "universidad_id": "a",
                  "url": "https://unr/x", "con_plan": True, "con_titulo": True, "con_duracion": True},
                 {"catalogo": "universidades", "clave": "UNR", "nombre": "Universidad Nacional de Rosario", "universidad_id": "a",
                  "url": "https://unr/y", "con_plan": False, "con_titulo": True, "con_duracion": False},
                 {"catalogo": "terciarios", "clave": "Salta", "nombre": "", "universidad_id": "b",
                  "url": "", "con_plan": False, "con_titulo": False, "con_duracion": False}]
        docs = {d["path"]: d["data"] for d in documentos(filas, {"https://unr/y": "pdf_escaneado"})}
        filas_de = {c: {f["clave"]: f for f in docs[f"catalogos/{c}"]["filas"]} for c in ("universidades", "terciarios")}
        unr = filas_de["universidades"]["UNR"]
        self.assertEqual((unr["ofertas"], unr["con_plan"], unr["con_duracion"]), (2, 1, 1))
        self.assertEqual(unr["motivos"], {"pdf_escaneado": 1})
        self.assertEqual(filas_de["terciarios"]["Salta"]["motivos"], {"sin_pagina": 1})
        self.assertEqual(docs["catalogos/universidades"]["ofertas"], 2)
        self.assertEqual(docs["catalogos/cursos"]["ofertas"], 0)
