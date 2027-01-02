"""Uruguay: the four degrees of UdelaR's Facultad de Ciencias Sociales, copied from its grids.

The first two years are the common initial cycle (120 credits, its own grid) and each degree's grid starts at semester 3.
"+n" are electives. A unit that runs in several semesters is listed in the first one, its later credits as "+n"; so is a unit
that can be taken in either of two. The final work has no semester except in Desarrollo's grid.

Usage: python -m rumbo_scraper.paises.mallas_udelar_fcs OUT.tsv"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_uruguay_copiadas import UDELAR, materias

BASE = "https://cienciassociales.edu.uy/wp-content/uploads/"
INICIAL = BASE + "2026/07/CI-Malla-04062026.pdf"
CREDITOS_INICIAL, CREDITOS_AVANZADO = 120, 240

# (programme, its own unit in the initial cycle, address, [block of semesters 3 to 8], block without semester)
CARRERAS = [
    ("Licenciatura en Trabajo Social", "Introducción al Trabajo Social", BASE + "2025/11/TS-Malla-curricular-PROPUESTA.pdf", [
        "Planificación y Gestión I 6|Metodología Cuantitativa I 8|Metodología Cualitativa I 8",
        "Trabajo Social I 6|Introducción a Proyectos Integrales 3|Laboratorio 6|Planificación y Gestión II 6|Teorías Sociales I 6|"
        "Historia Universal Contemporánea 5",
        "Trabajo Social II 6|Proyectos Integrales I 24|Políticas Sociales 8|Psicología 4|Teorías Sociales II 8",
        "Trabajo Social III 6|Psicología Social 6|Antropología de las Sociedades Contemporáneas 6|Ética Filosófica 6",
        "Trabajo Social IV 6|Proyectos Integrales II 24|Historia del Uruguay Contemporáneo 7|+5|+4|+4|+4|+3",
        "Epistemología 6|+5|+6|+8"], "Monografía Final 30"),
    ("Licenciatura en Ciencia Política", "Políticas públicas", BASE + "2026/12/CP-Malla-2611.pdf", [
        "Medición y Diseño de Investigación 8|Historia del Uruguay Contemporáneo 11|Análisis Económico 4",
        "Sistema Político Nacional I 8|Teoría Política I 8|Técnicas Cualitativas para la Investigación en Ciencia Política 8",
        "Instituciones Políticas y Actores I 8|Estado y Políticas Públicas I 8|Técnicas Cuantitativas 8|"
        "Historia Universal Contemporánea 10|+6",
        "Sistema Político Nacional II 8|Instituciones Políticas y Actores II 8|Estado y Políticas Públicas II 6|Teoría Política II 8|"
        "Método Comparado y Estudio de Caso 7",
        "Instituciones Políticas y Actores III 8|Estado y Políticas Públicas III 6|Métodos de inferencia causal aplicada 8|"
        "Teoría del Derecho 8|+18",
        "Sistema Político Nacional III 8|Estado y Políticas Públicas IV 4|Teoría Política III 8|+18"], "Trabajo Final 30"),
    ("Licenciatura en Sociología", "Teoría sociológica", BASE + "2020/09/malla-SOC-con-programas-modificada-1.pdf", [
        "Metodología cuantitativa I: medición y diseño de la investigación 8|"
        "Metodología cualitativa I: diseños cualitativos de investigación 8",
        "Teoría Sociológica I 10|Metodología cuantitativa II: probabilidad, muestreo y técnicas de investigación 8|"
        "Metodología cualitativa II: técnicas y modalidades de análisis cualitativo 8",
        "Teoría Sociológica II 10|Metodología cuantitativa III: analisis bivariado, asociacion, coorelacion e inferencia 8|"
        "Seminario - Taller 8|+8",
        "Teoría Sociológica III 10|Análisis Sociológico I 8|Sociedad y pensamiento sociológico Latinoamericano 8|"
        "Taller Central de Investigacion 15",
        "Teoría Sociológica IV 10|Análisis Sociológico II 8|Sociología especial 8|+8|+16|+15",
        "Sociedad y pensamiento sociológico del Uruguay 8|Epistemología 6|+14"], "Trabajo final 30"),
    ("Licenciatura en Desarrollo", "Bases teóricas del concepto de desarrollo", BASE + "2023/07/Malla-curricular_LED-2306.pdf", [
        "Análisis macroeconómico 4|Diseños de Investigación 6",
        "El pensamiento sobre el desarrollo (antes del siglo XX) 6|"
        "Objeto y método de los estudios y la acción para el desarrollo 8|Teoría sociológica del desarrollo 8|"
        "Análisis microeconómico 4|Indicadores de Desarrollo 8|+6",
        "Ciencia, tecnología, innovación, sociedad y desarrollo 6|Estado, desarrollo y políticas públicas 6|Población y desarrollo 6|"
        "Teoría del Desarrollo Económico 8|Estadística y sus aplicaciones en ciencias sociales 8|"
        "Herramientas para el Trabajo Interdisciplinario 6",
        "Planificación del Desarrollo y Prospectiva 6|"
        "Sistema Internacional, Gobernanza y Cooperación para el Desarrollo 6|Teoria de las instituciones 8|+8|+8|+11|"
        "Métodos Cuantitativos o Métodos Cualitativos aplicados a los Estudios del Desarrollo 10",
        "Taller de Desarrollo 20|+18|+7", "Trabajo Final 30|+10|+8"], ""),
]


def inicial(propia: str) -> list[str]:
    return ["La cuestión social en la historia 8|Problemas del desarrollo 8|Principios de economía 8|+8",
            "Sociedad moderna y desigualdades sociales 8|Poder, estado y sistema político 8|Estadística social 8|"
            "Metodología de la investigación 10", f"{propia} 10|+8", "Seminario multidisciplinario 8|+28"]


def leer(bloques: list[str], desde: int, declarados: float, url: str, programa: str) -> list[tuple]:
    leidos = [materias(b, True) for b in bloques]
    suma = sum(s for _, s in leidos)
    if suma != declarados:
        raise ValueError(f"{programa}: suma {suma} y declara {declarados}")
    return [("URY", UDELAR, programa, "grado", (k + 1) // 2, f"semestre {k}", n, url)
            for k, (nombres, _) in enumerate(leidos, desde) for n in nombres]


def filas() -> list[tuple]:
    salida = []
    for programa, propia, url, semestres, final in CARRERAS:
        nombres, creditos = materias(final, True) if final else ([], 0)
        salida += leer(inicial(propia), 1, CREDITOS_INICIAL, INICIAL, programa)
        salida += leer(semestres, 3, CREDITOS_AVANZADO - creditos, url, programa)
        salida += [("URY", UDELAR, programa, "grado", "", "", n, url) for n in nombres]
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
