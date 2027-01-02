"""Paraguay: Universidad Leonardo Da Vinci (Salto del Guairá), from the two PDF grids its career pages link ("Descargar Malla de la
Carrera", version 2011, the only ones published). Copied by eye: the cycle's label floats beside its rows, so the cycles are told apart
by their "TOTAL DE HORAS POR CICLO".

Left out: supervised internships, the "Núcleo de Investigación" (thesis work), the Universa exam and the certified cultural weeks. The
two modules of Comunicación and of Metodología are one subject each.

    python -m rumbo_scraper.paises.mallas_uldv_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises import planes

CODIGO = "universidad-leonardo-da-vinci"
PDF = "https://uldv.edu.py/mallas/{}.pdf"
MALLAS = {
    ("Licenciatura en Administración de Empresas", "ADMINISTRACION_DE_EMPRESAS"): """
Comunicación Aplicada a la Investigación; Metodología de la Investigación y Producción de Conocimiento; Relaciones Humanas y Públicas; Matemática Básica
Principios Administrativos en la Gestión de Empresas; Administración de los Recursos Humanos; Marketing Estratégico y Publicidad; Contabilidad General 1; Microeconomía
Derecho Civil y Comercial; Economía Ambiental y Desarrollo Sustentable; Derecho Laboral; Controles Internos Básicos en la Empresa; Derecho y Práctica Tributaria; Estadística
Contabilidad General 2; Macroeconomía; Organización Sistemas y Métodos; Matemática Financiera; Principios Generales de la Auditoría
Presupuesto y Administración Presupuestaria; Técnicas de Análisis Organizacional; Gestión Estratégica de los Recursos Humanos; Administración y Planificación Financiera; Gestión de Empresas y sus Técnicas
Gestión de Empresas Comerciales y de Servicios; Gestión de Empresas Públicas; Gestión de Empresas Agropecuarias y Agroindustriales; Gestión de Empresas de la Producción; Análisis de los Estados Contables
Preparación y Evaluación de Proyectos de Inversión; PYMES y Las Entidades de Crédito; Principios y Operaciones del Comercio Internacional; Mercosur: Integración y Comercio Internacional; Investigación de Mercados
Logística Empresarial; Principios de la Calidad Aplicados a la Empresa; Planificación Estratégica; Gerenciamiento de Proyectos; Ética Profesional y Responsabilidad Social
""",
    ("Licenciatura en Ciencias de la Educación", "CIENCIAS_DE_LA_EDUCACION"): """
Comunicación Aplicada a la Investigación; Metodología de la Investigación y Producción de Conocimiento; Relaciones Humanas y Públicas; Fundamentos de la Educación
Psicología General; Historia de las Ideas y Prácticas Pedagógicas; Estadística Aplicada a la Educación 1; Historia de la Educación en Paraguay 1
Estadística Aplicada a la Educación 2; Historia de la Educación en Paraguay 2; Psicología Educativa I; Filosofía de la Educación I; Psicología Educativa 2; Filosofía de la Educación II
Política Educativa Paraguaya I; Sociología de la Educación 1; Política Educativa Paraguaya II; Sociología de la Educación II; Antropología y Educación; Organización Escolar I
Didáctica General; Organización Escolar II; Práctica Pedagógica I; Investigación Social y Educativa; Práctica Pedagógica II
Medición y Evaluación Educativa; Práctica Pedagógica III; Tecnología y Educación; Currículum y Programación 1-EEB; Currículum y Programación 2-EM; Diversidad e Inclusión Educativa
Fundamentos Psicogenéticos del Aprendizaje; Ética Cristiana; Elaboración y Gestión de Proyectos Educativos; Gestión Educativa 1; Principios y Métodos de la Orientación Educativa 1
Gestión Educativa 2; Principios y Métodos de la Orientación Educativa 2; Fundamentos de la Psicopedagogía; Educación y Cultura
""",
}


def filas() -> list[list]:
    return [["PRY", CODIGO, programa, "grado", (ciclo + 1) // 2, f"semestre {ciclo}", materia, PDF.format(archivo)]
            for (programa, archivo), malla in MALLAS.items()
            for ciclo, linea in enumerate(malla.strip().splitlines(), 1) for materia in linea.split("; ")]


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as archivo:
        w = csv.writer(archivo, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        w.writerows(filas())
    print(len(filas()), "materias")


if __name__ == "__main__":
    main(sys.argv[1])
