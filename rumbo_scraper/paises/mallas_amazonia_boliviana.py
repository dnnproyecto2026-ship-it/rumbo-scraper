"""Bolivia: Universidad de la Amazonía Boliviana (UNAB, Riberalta). The "plan de estudios" table of its career pages, printed in
capitals, copied by hand with its accents and its abbreviations written out.

Practice and degree work are left out. Derecho and Ciencias de la Comunicación are not loaded: their pages carry courses of
Administración de Empresas pasted over their own (Derecho's sixth semester, Comunicación's third), so the plan is not theirs.

    python -m rumbo_scraper.paises.mallas_amazonia_boliviana SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises import planes

CODIGO = "universidad-de-la-amazonia-boliviana"
MALLAS = {
    ("Administración de Empresas", "https://www.unab.edu.bo/carrera-administracion-de-empresas-2/"): """
1: Administración I; Contabilidad Básica; Economía General; Matemática I; Derecho Comercial y Laboral; Técnicas de Investigación y Estudio
2: Administración II; Contabilidad Intermedia; Matemática II; Microeconomía; Liderazgo y Comportamiento Organizacional; Gerencia de Tecnologías de Información y la Comunicación (TIC's)
3: Gerencia Estratégica y Management; Estadística y Probabilidades; Macroeconomía; Gestión de Talento Humano; Inglés I
4: Comportamiento del Consumidor; Administración de la Producción; Contabilidad de Costos I; Muestreo Estadístico Aplicado; Emprendimiento e Innovación; Inglés II
5: Administración de Ventas y Merchandising; Innovación y Desarrollo de Producto; Gestión de Operaciones y Supply Chain Management; Matemática Financiera y Actuariales; Investigación Operativa; Contabilidad de Costos II
6: Finanzas Empresariales; Diseño y Preparación de Proyectos; Fundamentos del Comercio Internacional; Negociación; Gestión de Calidad y Normas ISO
7: Administración y Evaluación de Proyectos; Administración Pública; Mercado de Capitales; Ética y Responsabilidad Social Empresarial; Análisis y Toma de Decisiones
""",
    ("Auditoría", "https://www.unab.edu.bo/carrera-de-auditoria-2/"): """
1: Administración I; Contabilidad Básica; Economía General; Matemática I; Derecho Comercial y Laboral; Técnicas de Investigación y Estudio
2: Administración II; Contabilidad Intermedia; Contabilidad de Sociedades; Microeconomía; Matemática II; Informática Computacional
3: Contabilidad Superior; Contabilidad de Costos I; Macroeconomía; Estadísticas y Probabilidades; Contabilidad de Seguros y Servicios
4: Contabilidad Bancaria; Muestreo Estadístico Aplicado; Contabilidad de Costos II; Contabilidad Minera y Petrolera; Matemática Financiera y Actuariales
5: Auditoría Financiera I; Finanzas I; Contabilidad Gubernamental; Marco Normativo; Presupuesto; Tributación
6: Auditoría Financiera II; Finanzas II; Auditoría Interna y Operativa; Control de Gestión; Auditoría Gubernamental
7: Gabinete de Auditoría Gubernamental; Gabinete de Auditoría Financiera; Productos Derivados; Auditoría de Sistemas; Ética Profesional; Gabinete de Auditoría Operativa
""",
}


def filas() -> list[list]:
    salida = []
    for (programa, url), malla in MALLAS.items():
        for linea in malla.strip().splitlines():
            semestre, cursos = linea.split(": ", 1)
            s = int(semestre)
            salida += [["BOL", CODIGO, programa, "grado", (s + 1) // 2, f"semestre {s}", c, url] for c in cursos.split("; ")]
    return salida


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as archivo:
        w = csv.writer(archivo, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        w.writerows(filas())


if __name__ == "__main__":
    main(sys.argv[1])
