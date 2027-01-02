import unittest

from rumbo_scraper.paises import mallas_ort as ort

FICHA = '<div class="content-title{}">\n <h2>{}</h2></div>'


def pagina(*piezas):
    n = 0
    salida = []
    for p in piezas:
        if p.startswith("<h"):
            salida.append(p)
        else:
            n += 1
            salida.append(FICHA.format(n, p))
    return "".join(salida)


GRADO = pagina("<h3>1.<sup>er</sup> año</h3>", "<h2>1.<sup>er</sup> semestre</h2>", "<b>Taller 1*</b>", "C&aacute;lculo 1*",
               "<h2>2.° semestre</h2>", "<b>Taller 2</b>", "Electiva 1*", "Pasantía o Electiva 7", "Aclaratoria de plan")


class MallasOrt(unittest.TestCase):
    def test_semestres_y_huecos(self):
        self.assertEqual(ort.materias(GRADO), [(1, "Taller 1"), (1, "Cálculo 1"), (2, "Taller 2")])

    def test_titulo_intermedio_en_negrita(self):
        self.assertEqual(ort.materias(GRADO, solo_negrita=True), [(1, "Taller 1"), (2, "Taller 2")])

    def test_semestre_diez(self):
        p = pagina(*[x for n in range(1, 11) for x in (f"<h2>{n}.º semestre</h2>", f"Proyecto {n}")])
        self.assertEqual(ort.materias(p)[-1], (10, "Proyecto 10"))

    def test_plan_cortado_no_entra(self):
        with self.assertRaises(ValueError):
            ort.filas(GRADO, "X", "grado", "u", 4)

    def test_posgrado_por_trimestres(self):
        p = pagina("<h3>1.er año</h3>", "<h2>Cursos nivelatorios</h2>", "Repaso", "<h2>Abril-Junio</h2>", "Finanzas",
                   "Electiva 1", "<h3>B2B</h3>", "<h3>2.do año</h3>", "<h2>Julio (intensivo)</h2>", "Semana internacional (opcional)",
                   "Memoria final", "<h2>Título final: Master</h2>", "Otra cosa")
        self.assertEqual(ort.materias_posgrado(p), [(1, "", "Finanzas"), (2, "", "Memoria final")])

    def test_posgrado_por_modulos(self):
        p = "<h2>Módulo 1</h2><h3>1. Arquitectura y clima</h3><h2>Módulo 2</h2><h3>2. Luz</h3><h2>Solicitá más información</h2><h3>Contacto</h3>"
        self.assertEqual(ort.materias_posgrado(p), [(1, "módulo 1", "Arquitectura y clima"), (1, "módulo 2", "Luz")])


if __name__ == "__main__":
    unittest.main()
