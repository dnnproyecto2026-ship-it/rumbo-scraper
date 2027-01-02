"""Plans of studies copied by hand from the grids that eatri.cl shows (IP EATRI, Chile, 137), by trimester, December 2026.

    python -m rumbo_scraper.paises.mallas_eatri_a_mano SALIDA.tsv

Not here: "Práctica Profesional" and "Proyecto de Título". Traducción has the same subjects on site and online.
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://www.eatri.cl/wp-content/uploads/"
COMUN = {1: "Inglés Elemental I | Gramática Inglesa I | Gramática Española I | Técnicas de Comprensión Lectora",
         2: "Inglés Elemental II | Gramática Inglesa II | Gramática Española II | Lectura y Pensamiento Crítico | "
            "Género y DD.HH en el Ámbito Laboral"}
ENLACE = COMUN | {
    3: "Inglés Pre-intermedio I | Gramática Inglesa III | Introducción a la Interpretación | Lectura y Redacción en Español | "
       "Expresión Oral en Español I",
    4: "Inglés Pre-intermedio II | Documentación Aplicada a la Interpretación | Análisis y Producción de Textos Generales Orales en Español | "
       "Expresión Oral en Español II | Herramientas TIC para el Trabajo",
    5: "Inglés Intermedio I | Análisis y Producción de Textos Orales en Inglés | "
       "Análisis y Producción de Textos Específicos Orales en Español | Interpretación de Enlace I | Tecnologías para la Interpretación I"}
PLANES: dict[tuple[str, str], tuple[str, dict[int, str]]] = {
    ("INTERPRETACION SIMULTANEA Y CONSECUTIVA INGLES ESPAÑOL", "grado"): ("2023/09/Traduccion-Interpretacion_Simultanea.pdf", ENLACE | {
        6: "Inglés Intermedio II | Producción Oral en Inglés I | Comprensión Auditiva en Inglés I | Interpretación de Enlace II | "
           "Tecnologías para la Interpretación II",
        7: "Producción Oral en Inglés II | Interpretación Consecutiva I | Comprensión Auditiva en Inglés II | Interpretación Simultánea I",
        8: "Habilidades de Escucha y Habla Integrada I | Interpretación Consecutiva II | "
           "Taller de Comunicación Inclusiva en Interpretación | Interpretación Simultánea II | Innovación para el Emprendimiento",
        9: "Habilidades de Escucha y Habla Integrada II | Interpretación Consecutiva III | "
           "Modelos de Negocio en la Interpretación y Traducción | Interpretación Simultánea III | Gestión de Habilidades Profesionales",
        10: "Oratoria Bilingüe I | Interpretación Consecutiva IV | Ética y Responsabilidad Social Empresarial | "
            "Interpretación Simultánea IV | Marketing Digital para Intérpretes y Traductores",
        11: "Oratoria Bilingüe II | Interpretación Inversa | Ética Profesional en la Interpretación | Gestión de Proyectos"}),
    ("TECNICO EN INTERPRETACION DE ENLACE INGLES ESPAÑOL", "tecnicatura"): (
        "2025/03/Tecnico-en-interpretacion-de-enlace_Online.pdf", ENLACE | {
            6: "Inglés Intermedio II | Producción Oral en Inglés | Comprensión Auditiva en Inglés | Interpretación de Enlace II | "
               "Tecnologías para la Interpretación II",
            7: "Innovación para el Emprendimiento"}),
    ("TRADUCCION INGLES ESPAÑOL INGLES", "grado"): ("2025/03/Traduccion-Ingles_Espanol_Ingles_Presencial.pdf", COMUN | {
        3: "Inglés Pre-intermedio I | Gramática Inglesa III | Introducción a la Traducción | Lectura y Redacción en Español | "
           "Expresión Oral en Español",
        4: "Inglés Pre-intermedio II | Gramática Contrastiva I | Procedimientos Técnicos de Traducción | "
           "Análisis y Producción de Textos Generales en Español | Documentación y Terminología",
        5: "Inglés Intermedio I | Gramática Contrastiva II | Traducción Directa de Textos Generales I | "
           "Análisis y Producción de Textos Específicos en Español | Tecnologías para la Traducción I",
        6: "Inglés Intermedio II | Introducción a la Traducción Inversa | Traducción Directa de Textos Generales II | "
           "Documentación para la Traducción Especializada | Tecnologías para la Traducción II | Herramientas TIC para el Trabajo",
        7: "Análisis y Producción de Textos Escritos en Inglés | Traducción Inversa de Textos Generales I | "
           "Traducción Especializada I (Industria y Tecnología) | Taller de Comunicación Inclusiva en Traducción | "
           "Corrección y Edición en Lengua Española I | Innovación para el Emprendimiento",
        8: "Comprensión Lectora y Redacción en Inglés I | Traducción Inversa de Textos Generales II | "
           "Traducción Especializada II (Salud y Medicina) | Gestión de Habilidades Profesionales | "
           "Corrección y Edición en Lengua Española II",
        9: "Comprensión Lectora y Redacción en Inglés II | Traducción Inversa de Textos Específicos I | "
           "Traducción Especializada III (Economía y Finanzas) | Marketing Digital para Intérpretes y Traductores",
        10: "Corrección de Estilo en Lengua Inglesa I | Traducción Inversa de Textos Específicos II | "
            "Traducción Especializada IV (Jurídica) | Ética Profesional en la Traducción | "
            "Modelos de Negocio en la Interpretación y Traducción",
        11: "Corrección de Estilo en Lengua Inglesa II | Traducción Inversa de Textos Específicos III | Gestión de Proyectos | "
            "Ética y Responsabilidad Social Empresarial"}),
}


def filas() -> list[list]:
    return [["CHL", "137", programa, nivel, (n + 2) // 3, f"trimestre {n}", materia.strip(), BASE + archivo]
            for (programa, nivel), (archivo, trimestres) in PLANES.items() for n, materias in trimestres.items()
            for materia in materias.split(" | ")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(COLUMNAS)
        w.writerows(filas())
    print(f"{len(filas())} materias, {len(PLANES)} carreras")


if __name__ == "__main__":
    main()
