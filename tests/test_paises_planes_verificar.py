import unittest
from pathlib import Path
from unittest import mock

from rumbo_scraper.paises import planes


CARRERA = {"pais": "CHL", "codigo_institucion": "1", "programa": "DERECHO", "nivel": "grado"}


class Verificar(unittest.TestCase):
    def probar(self, escrito, completo):
        filas = [{**CARRERA, "fuente_url": "https://x/a.pdf", "nombre_materia": n} for n in ("Física I", "Derecho Civil")]
        with mock.patch.object(planes, "descargar", return_value=Path("a.pdf")), \
                mock.patch.object(planes, "texto_escrito", return_value=escrito), \
                mock.patch.object(planes, "texto_de", return_value=completo) as lento:
            buenas, malas = planes.verificar(filas, set())
        return [f["nombre_materia"] for f in buenas], [f["nombre_materia"] for f in malas], lento.call_count

    def test_con_todo_en_el_texto_no_hay_ocr(self):
        self.assertEqual(self.probar("Física I - Derecho Civil", ""), (["Física I", "Derecho Civil"], [], 0))

    def test_lo_que_falta_se_busca_con_la_lectura_completa(self):
        self.assertEqual(self.probar("Física I", "Derecho Civil"), (["Física I", "Derecho Civil"], [], 1))

    def test_lo_que_no_esta_se_rechaza(self):
        self.assertEqual(self.probar("Física I", "otra cosa"), (["Física I"], ["Derecho Civil"], 1))

    def test_una_carrera_con_un_documento_que_no_abre_queda_afuera_entera(self):
        filas = [{**CARRERA, "fuente_url": u, "nombre_materia": n} for u, n in (("https://x/a.pdf", "Física I"), ("https://x/b.pdf", "Química"))]
        filas.append({**CARRERA, "programa": "MEDICINA", "fuente_url": "https://x/a.pdf", "nombre_materia": "Física I"})

        def descargar(url):
            if url.endswith("b.pdf"):
                raise OSError(28, "No space left on device")
            return Path("a.pdf")

        with mock.patch.object(planes, "descargar", side_effect=descargar), \
                mock.patch.object(planes, "texto_escrito", return_value="Física I"), \
                mock.patch.object(planes, "texto_de", return_value="Física I"):
            buenas, malas = planes.verificar(filas, set())
        self.assertEqual([f["programa"] for f in buenas], ["MEDICINA"])
        self.assertEqual(len(malas), 2)


if __name__ == "__main__":
    unittest.main()
