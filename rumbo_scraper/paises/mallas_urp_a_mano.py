"""Economía and Turismo, Hotelería y Gastronomía of the Universidad Ricardo Palma (SUNEDU 30), copied by eye.

Their grids are drawn boxes joined by arrows; the loader confirms every name against the PDF's own text. Not loaded: electives and
thesis seminars.

    python -m rumbo_scraper.paises.mallas_urp_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises import planes

PDF = "https://file.urp.edu.pe/file-urp-{}.pdf"
MALLAS = {
    ("Economía", PDF.format("20260601-094932-211-4846a1d9bfc236ea")): """
Taller de métodos del estudio universitario; Taller de argumentación oral y escrita; Matemáticas; Actividades artísticas y deportivas; Inglés I; Economía I; Contabilidad Financiera I; Administración
Psicología General; Taller de interpretación y redacción de textos; Formación histórica del Perú; Filosofía y Ética; Inglés II; Economía II; Matemática II; Procesos gerenciales y diseños organizacionales
Recursos naturales y medio ambiente; Realidad Nacional; Globalización e integración; Teoría Microeconómica I; Economía Matemática I; Estadística General; Matemática Financiera
Teoría Macroeconómica I; Teoría Microeconómica II; Economía Matemática II; Estadística Aplicada; Informática aplicada; Planeamiento estratégico para el desarrollo sostenible
Teoría Macroeconómica II; Fundamentos de la econometría; Costos y presupuestos; Creatividad e innovación; Investigación de mercados; Derecho Empresarial
Historia del pensamiento económico; Organización industrial y teoría de juegos; Econometría de series de tiempo; Gestión del talento humano; Formulación y evaluación de proyectos privados y gestión de impactos ambientales; Marketing
Teoría del crecimiento económico y desarrollo sostenible; Teoría del comercio internacional; Economía de la información y regulación de los mercados; Economía pública; Formulación y evaluación de proyectos de desarrollo sostenible
Diseño de las políticas fiscales; Economía Ambiental; Finanzas corporativas; Taller de formulación y evaluación de proyectos de inversión e impactos ambientales; Teoría de investigación teórico inductiva
Diseño de las políticas monetarias; Ingeniería financiera; Gestión de proyectos de asociación público privada (APP)
Gestión ambiental y empresarial""",
    ("Turismo, Hotelería y Gastronomía", PDF.format("20250918-030142-211-79768cc65260d7e4")): """
Actividades Artísticas y Deportivas; Taller de Métodos de Estudio Universitario; Taller de Argumentación Oral y Escrita; Lógica; Fundamentos de Turismo, Hotelería y Gastronomía; Matemática básica; Administración
Taller de Interpretación y Redacción de textos; Filosofía y Ética; Psicología General; Formación Histórica del Perú; Geografía turística y medio ambiente; Economía; Operaciones de recepción y reservas (Front desk)
Recursos Naturales y Medio Ambiente; Realidad Nacional; Globalización e integración; Matemática financiera; Estadística general; Patrimonio cultural y natural
Contabilidad; Desarrollo de destinos y productos turísticos; Informatica aplicada; Derecho turístico y hotelero; Taller de restaurantes; Taller de software hotelero
Costos y presupuestos turísticos, hoteleros y gastronómico; Inteligencia de mercado Turísticos; Turismo y desarrollo sostenible; Operación de Agencia de Viaje; Gestión de operación de alojamiento; Taller creativo de cocina nacional e internacional
Marketing Turístico y hotelero; Sistemas globales de distribución GDS; Diseño y matenimiento de empresas turísticas; Congresos, eventos y convenciones; Gestión del talento humano; Inglés aplicado al sector turístico I
Gestión financiera; Marketing comercial E-comerce; Relaciones públicas y negociaciones internacionales; Diseño Organizacional y procesos turísticos; Inglés aplicado al sector turístico II; Taller de Panadería y pastelería
Planificación turística; Administración de operaciones turísticas; Metodología de investigación; Inglés aplicado al sector turístico III; Taller de Bar y enología
Gestión de ingresos hoteleros revenue management; Gestión hotelera; Emprendimiento turístico; Taller de investigación aplicada al Turismo I; Inglés aplicado al sector turístico IV
Proyectos de inversión turística; Gestión de Alimentos y Bebidas; Gestión estrategica en empresas turísticas; Taller de investigación aplicada al Turismo II; Profesional Competences""",
}


def filas() -> list[list]:
    return [["PER", "30", programa, "grado", (n + 1) // 2, f"ciclo {n}", materia.strip(), url]
            for (programa, url), malla in MALLAS.items() for n, linea in enumerate(malla.strip().splitlines(), 1) for materia in linea.split(";")]


if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas())
