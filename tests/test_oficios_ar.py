import unittest

from rumbo_scraper.spiders.oficios_ar import (area_de, clasificar, ficha_emad, requisitos_desde_tsv,
                                              sin_mayusculas_gritadas, tarjetas_ipfl)


class Clasificacion(unittest.TestCase):
    def test_oficios(self):
        for nombre in ["Gasista domiciliario", "Electricista en Inmuebles", "Peluquero/a", "SOLDADURA POR ARCO ELECTRICO",
                       "Pastelería para emprendedores", "Mecánico/a de Motos", "Albañil"]:
            self.assertEqual(clasificar(nombre), "oficio", nombre)

    def test_cursos(self):
        for nombre in ["Marketing digital", "Iniciación a la programación con Python", "Teatro", "Fotografía",
                       "Herramientas Digitales para Gastronomía: FUDO", "Gastronomía y turismo", "Diseño UX"]:
            self.assertEqual(clasificar(nombre), "curso", nombre)

    def test_area(self):
        self.assertEqual(area_de("INFORMÁTICA", "Programador"), "tecnologia")
        self.assertEqual(area_de("Construcciones", "Albañil"), "arquitectura")
        # En la Ciudad la peluquería está bajo Salud: no es del área salud.
        self.assertEqual(area_de("SALUD", "Peluquero/a"), "")
        self.assertEqual(area_de("Gastronomía", "Cocinero/a"), "")

    def test_mayusculas(self):
        self.assertEqual(sin_mayusculas_gritadas("ALBAÑIL BÁSICO"), "Albañil básico")
        self.assertEqual(sin_mayusculas_gritadas("Diseño UX"), "Diseño UX")


class Lectores(unittest.TestCase):
    def test_tarjeta_ipfl(self):
        html = ('<a href="/detalle-de-curso/42421" class="card-course"><span class="card-course__family">Construcciones</span>'
                '<h3 class="card-course__title">Gasista Domiciliario</h3><span class="text-primary-400"> CFL 402 - Almirante Brown </span>'
                '<time datetime="2026-09-24">24/09/2026</time><span class="group-title">Lugar de dictado</span>'
                '<span class="flex">Figueroa N° 781 - Almirante Brown</span></a>')
        t = tarjetas_ipfl(html)[0]
        self.assertEqual((t["id"], t["familia"], t["nombre"], t["cfl"]), ("42421", "Construcciones", "Gasista Domiciliario", "CFL 402 - Almirante Brown"))

    def test_requisitos_por_altura(self):
        cab = "level\tpage_num\tpar_num\tblock_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
        filas = [(15, 200, 40, "Albañil"), (460, 200, 40, "Mayor"), (505, 200, 20, "de"), (530, 200, 40, "18."),
                 (15, 230, 40, "Peluquero"), (460, 223, 40, "Mayor"), (460, 237, 60, "Primaria.")]
        tsv = cab + "".join(f"5\t1\t0\t0\t0\t0\t{x}\t{y}\t{w}\t11\t100\t{t}\n" for x, y, w, t in filas)
        r = requisitos_desde_tsv(tsv)
        self.assertEqual(r["albanil"], "Mayor de 18.")
        self.assertEqual(r["peluquero"], "Mayor Primaria.")

    def test_ficha_emad(self):
        html = ('<nav>Curso de Dramaturgia</nav><h1 class="mb-3">Curso de Dramaturgia</h1><p>El Curso de Dramaturgia ofrece escritura.</p>'
                '<p>Compartir en redes</p><p>Información general Certificado que otorga: DRAMATURGO - DRAMATURGA '
                'Duración total del curso(en años): 2 Modalidad: Presencial Gratuita Turnos</p>'
                '<p>Requisitos de ingreso Nivel educativo requerido: Secundario Completo Equipo docente</p>')
        f = ficha_emad(html, "https://x", "2026-11-29")
        self.assertEqual((f["descripcion"], f["duracion"], f["modalidad"], f["gratuito"], f["requisitos"]),
                         ("El Curso de Dramaturgia ofrece escritura.", "2 años", "presencial", "si", "Secundario Completo"))
        self.assertEqual(f["certificacion"], "Certificado: Dramaturgo - Dramaturga")


if __name__ == "__main__":
    unittest.main()
