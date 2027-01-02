import unittest
from types import SimpleNamespace

from rumbo_scraper.paises import mallas_inacap as inacap


def escrito(texto, x, y, fuente="MyriadPro-Regular", codigos=None):
    codigos = codigos or {v: k for k, v in inacap.ACENTOS.items() if len(v) == 1}
    return [{"text": f"(cid:{codigos.get(c, ord(c) - 31)})", "fontname": fuente, "size": 10, "x0": x + i * 5, "x1": x + i * 5 + 5, "top": y, "bottom": y + 10}
            for i, c in enumerate(texto)]


def caja(x, y, alto=60):
    return {"x0": x, "x1": x + 200, "top": y, "bottom": y + alto, "width": 200, "height": alto}


class Inacap(unittest.TestCase):
    def test_dos_filas_de_ciclos_y_nombre_en_dos_renglones(self):
        pagina = SimpleNamespace(width=1000, height=1000, rects=[caja(10, y) for y in (10, 100, 200, 300)], curves=[], chars=[
            *escrito("CICLO 1", 20, 30), *escrito("Cálculo", 20, 110), *escrito("Diferencial", 20, 130), *escrito("CICLO 2", 20, 230),
            *escrito("Economía", 20, 320), *escrito("fuera de las cajas", 500, 320)])
        self.assertEqual(inacap.materias_de(pagina), [("ciclo", 1, "Cálculo Diferencial"), ("ciclo", 2, "Economía")])

    def test_ni_rotulos_verticales_ni_notas_al_pie(self):
        vertical = [{**c, "upright": False} for c in escrito("SEMESTRE", 20, 320)]
        pagina = SimpleNamespace(width=1000, height=1000, rects=[caja(10, y) for y in (10, 100, 200, 300)], curves=[], chars=[
            *escrito("SEMESTRE 1", 20, 30), *escrito("Finanzas", 20, 110), *escrito("(*) Las electivas", 20, 210), *vertical])
        self.assertEqual(inacap.materias_de(pagina), [("semestre", 1, "Finanzas")])

    def test_un_tecnico_solo(self):
        materias = [("semestre", n, f"Materia {n}") for n in range(1, 5)]
        self.assertEqual(list(inacap.planes_de([("GASTRONOMÍA", 4)], materias)), [("GASTRONOMIA", "tecnicatura")])

    def test_texto_dibujado_dos_veces(self):
        self.assertEqual(inacap.texto(escrito("Finanzas II", 20, 100) + escrito("Finanzas II", 33, 104)), "Finanzas II")
        self.assertEqual(inacap.texto(escrito("Coco", 20, 100)), "Coco")

    def test_letra_desconocida(self):
        with self.assertRaises(ValueError):
            inacap.letra({"text": "(cid:199)", "fontname": "MyriadPro-Regular"})

    def test_titulos(self):
        codigos = {v: k for k, v in inacap.TITULO.items()}
        letras = escrito("CONTADOR (4 SEMESTRES)", 10, 10, "BarlowCondensed-Bold", codigos)
        self.assertEqual(inacap.titulos_de(SimpleNamespace(width=1000, height=1000, chars=letras)), [("CONTADOR", 4)])

    def test_el_tecnico_es_la_primera_mitad(self):
        materias = [("ciclo", n, f"Materia {n}") for n in range(1, 17)] + [("ciclo", 8, "Electivo de Tendencias I *")]
        planes = inacap.planes_de([("COMERCIO EXTERIOR", 8), ("INGENIERÍA EN DISEÑO", 16)], materias)
        self.assertEqual([len(p) for p in planes.values()], [8, 16])
        self.assertEqual(list(planes), [("COMERCIO EXTERIOR", "tecnicatura"), ("INGENIERIA EN DISEÑO", "grado")])
        self.assertEqual({a for a, p, _ in planes["INGENIERIA EN DISEÑO", "grado"] if p in ("ciclo 5", "ciclo 8")}, {2})
        with self.assertRaises(ValueError):
            inacap.planes_de([("COMERCIO EXTERIOR", 8)], materias[:5])


if __name__ == "__main__":
    unittest.main()
