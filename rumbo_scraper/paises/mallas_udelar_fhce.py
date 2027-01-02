"""Uruguay: degrees of UdelaR's Facultad de Humanidades y Ciencias de la Educación, from the suggested grids the faculty
publishes by semester (July 2026), copied with their credits: each semester adds up to the total printed under it.

"+n" are the credits of electives, of extension activities to choose and of the "IVU" (named only by its initials), which
are not entered as subjects. Where a unit is printed in two semesters, it goes in the one that credits it.

Usage: python -m rumbo_scraper.paises.mallas_udelar_fhce OUT.tsv"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_uruguay_copiadas import UDELAR, materias

FHCE = "https://fhce.edu.uy/wp-content/uploads/"

# (programme, the grid's file, [(credits declared by the semester, block)])
PLANES = [
    # only the units compulsory in its three options (biological, social, archaeology), whose grids share them
    ("Antropología", "2025/07/Antropologia-Biologica-por-semestre.pdf", [
        (40, "Introducción a la Antropología 15|Estadística General 11|Etnografías 12|+2"),
        (42, "Metodología y técnicas 14|Prehistoria general 12|Evolución humana 8|+8"),
        (48, "Teoría Antropológica 12|Comprensión Lectora de Lengua Extranjera 8|+28")]),
    ("Educación", "2026/07/EDUCACION-Por-Semestre-julio-2026.pdf", [
        (42, "Taller de Introducción a los estudios en Educación y al Trabajo Académico 16|Historia de la Educación 8|"
             "Ciencias Sociales y Educación 8|Comprensión Lectora Lengua extranjera 8|+2"),
        (44, "Epistemología, Ética y Educación 8|Educación, Economía y Sociedad 12|Teorías de la Enseñanza 12|+12"),
        (44, "Filosofía de la Educación 12|Teorías del Aprendizaje y del Sujeto 12|Educación, Pedagogía y Política 12|+8"),
        (47, "Historia de la Educación en Uruguay y América Latina 12|Investigación Educativa 1 11|+24"),
        (42, "Investigación Educativa 2 12|+30"),
        (46, "Taller de Investigación 1 10|+36"),
        (46, "Taller de Investigación 2 10|+36"),
        (49, "Taller de Investigación 3 15|Defensa de Tesina 16|+18")]),
    ("Filosofía", "2026/07/FILOSOFIA-por-semestre-julio-2026-1.pdf", [
        (41, "Historia de la Filosofia Antigua 13|Lógica I 13|Historia y Filosofia de la Ciencia I 13|+2"),
        (47, "Historia de la Filosofia Medieval 13|Metodologia de la Investigación Filosofica I 13|Ética I 13|"
             "Comprensión lectora de lengua extranjera 8"),
        (52, "Historia de la Filosofía Moderna 13|+39"),
        (52, "Historia de la Filosofía Contemporánea 13|Filosofía Teórica I 13|Estética I 13|+13"),
        (47, "Filosofía Latinoamericana y Uruguaya 13|+34"),
        (49, "Taller Integral 20|+29"),
        (34, "Seminario de Tesina 13|+21"),
        (38, "Tesina 25|+13")]),
    ("Historia", "2026/07/HISTORIA-por-semestre-julio-2026.pdf", [
        (40, "Historia Antigua 13|Técnicas de la Investigación Histórica 13|Formación en Extensión 6|+8"),
        (46, "Historia Medieval 13|Historia Americana I 13|+20"),
        (43, "Historia Moderna 13|Historia del Uruguay I 13|Teoría y Metodología de la Historia I 13|+4"),
        (47, "Historia Americana II 13|Historia del Uruguay II 13|Comprensión lectora de lengua extranjera 8|+13"),
        (42, "Historia Americana III 13|Historia del Uruguay III 13|Historia de la Historiografía 13|+3"),
        (39, "Historia del Arte 13|Historia Contemporánea 13|+13"),
        (48, "Seminario de tesis 15|+33"),
        (55, "Tesis 25|+30")]),
    ("Letras", "2026/11/LETRAS-por-semestre-julio-2026.pdf", [
        (42, "Introducción a la Teoría Literaria 10|Literatura Latinoamericana I 10|Literatura Uruguaya I 10|"
             "Literatura Grecolatina 10|+2"),
        (46, "Comprensión Lectora de Lengua Extranjera 8|Literatura Medieval y de la Modernidad Temprana 10|"
             "Teorías Literarias de los siglos XX y XXI 10|+18"),
        (43, "Literatura Uruguaya II 10|Literatura Moderna y Contemporánea 10|+23"),
        (53, "Gramática Básica del Español 13|Teorías Históricas de la Poética y la Retórica 10|"
             "Literatura Latinoamericana II 10|Metodología de la Investigación Literaria 10|+10"),
        (46, "+46"),
        (47, "Literatura Española 10|+37"),
        (42, "Taller de Tesina 10|+32"),
        (44, "Tesina 20|+24")]),
    ("Lingüística", "2026/07/Malla-curricular-LINGUISTICA-Por-semestre-julio-2026.pdf", [
        (55, "Introducción a la Vida Universitaria 2|Psicolingüística 13|Semántica 13|Fonética y Fonología 13|"
             "Introducción a la Gramática del Español 13|Taller de Orientación a la Generación de Ingreso 1"),
        (46, "Gramática Básica del Español 13|Lengua latina y cultura occidental 7|Lingüística Histórica 13|Sociolingüística 13"),
        (44, "Sintaxis I 9|Pragmática y discurso 9|+26"),
        (37, "Teoría Lingüística I 13|Filosofía del lenguaje 13|Sintaxis II 7|Actividades de Extensión 4"),
        (30, "Metodología de la investigación lingüística 13|Historia de la Lengua Española I 9|+8"),
        (52, "Teoría Lingüística II 13|Historia de la Lengua Española II 10|Taller de Investigación 8|+21"),
        (45, "Seminario I 23|+22"),
        (57, "Seminario II 23|+34")]),
    ("Dramaturgia", "2026/07/TUD-por-SEMESTRE-julio-2026.pdf", [
        (44, "Introducción a la Vida Universitaria 2|Taller de Dramaturgia I 15|Historia y análisis del drama 9|"
             "Comprensión lectora lengua extranjera 4|+14"),
        (46, "Taller de Dramaturgia II 15|Espacio escénico 9|+22"),
        (49, "Taller de Dramaturgia III 15|Historia de las prácticas escénicas 9|Pasantía 15|+10"),
        (41, "Taller de Dramaturgia IV 15|Análisis crítico de los espectáculos 9|+17")]),
    ("Interpretación Lsu-español-lsu", "2025/07/ILSU-Malla-curricular-junio2025.pdf", [
        (48, "Introducción a la Vida Universitaria 2|Estudios Sordos 13|Extension de la LSU I o Extensión del Español I 10|"
             "Estructura de la LSU 13|+10"),
        (46, "Extension de la LSU II o Extension del Español II 10|"
             "Tecnicas de videograbación, subtitulado y textualidad diferida I 10|Teoria de la interpretacion y traducción 13|"
             "Lingüistica de las lenguas de señas y orales I 13"),
        (43, "Extensión de la LSU III o Extensión del Español III 10|"
             "Técnicas de videograbación, subtitulado y textualidad diferida II 10|"
             "Metodología y práctica de la traducción y la interpretación I 10|Lingüística de las lenguas de señas y orales II 13"),
        (46, "Extensión de la LSU IV o Extensión del Español IV 10|"
             "Metodología y práctica de la traducción y la interpretación II 10|Pasantía I 13|+13"),
        (41, "Metodología y práctica de la traducción y la interpretación III 10|Pasantía II 13|+18"),
        (47, "Metodología y práctica de la traducción y la interpretación IV 10|Pasantía III 13|+24")]),
]


def filas() -> list[tuple]:
    salida = []
    for programa, archivo, semestres in PLANES:
        for numero, (declarados, bloque) in enumerate(semestres, 1):
            nombres, suma = materias(bloque, True)
            if suma != declarados:
                raise ValueError(f"{programa}, semestre {numero}: suma {suma} y declara {declarados}")
            salida += [("URY", UDELAR, programa, "grado", (numero + 1) // 2, f"semestre {numero}", n, FHCE + archivo) for n in nombres]
    return salida


def main() -> None:
    hechas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(hechas)
    print(len(hechas), "filas")


if __name__ == "__main__":
    main()
