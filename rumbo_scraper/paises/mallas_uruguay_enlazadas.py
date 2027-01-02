"""Uruguay: two degrees whose plan the university's own page links in its cloud folder, copied by semester.

Psicología (Universidad de Montevideo) is checked against the credits printed for each semester; two names are misprinted in the
grid ("Introduccción", "filisofía") and written well here. Diseño de Paisaje (Universidad de la República, CURE) comes from its
diagram of prerequisites, which prints no credits; "Taller Transversal" is there "Taller transversal / Iniciación al diseño de
paisaje", and the final project takes semesters 7 and 8.

Usage: python -m rumbo_scraper.paises.mallas_uruguay_enlazadas OUT.tsv"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_uruguay_copiadas import UDELAR, materias

UM = "universidad-de-montevideo"
PSICOLOGIA = ("https://umontevideo.sharepoint.com/:b:/s/WebUM/IQC_6b-Sz1LlQJE9aHm2ZoSGAfv6Hi9dGjlaCMposLydlAo?e=V8EimF&download=1")
PAISAJE = "https://drive.google.com/uc?export=download&id=1gDFLarXK3Knt9SZ_WpERcslpaYylNRan"

# (institution, programme, address, credits of each semester or None, [block of each semester])
CARRERAS = [
    (UM, "Licenciatura en Psicología", PSICOLOGIA, [36, 34.5, 33.5, 34.5, 40.5, 38, 34.5, 34.5], [
        "Historia de la Psicología 6|Ps. del desarrollo niños y adolescentes 6|Taller de crecimiento personal 3|"
        "Psicología social y comunitaria 6|Neuropsicología I 6|Introducción a la investigación 1.5|Taller redacción 3|"
        "Cuestiones fundamentales de filosofía 4.5",
        "Teorías de la Personalidad 6|Ps. del desarrollo adultos y familia 6|Dinámicas de grupos 1.5|Neuropsicología II 6|"
        "Estadística I 4.5|Antropología 6|Práctica diseño y observación de talleres 4.5",
        "Psicopatología de adultos I 6|Evaluación y entrevista 6|Ps. positiva 6|Seminario afectividad y sexualidad 2|"
        "Neuropsicología afectiva y cognición social 4.5|Metodología de la Investigación 4.5|Ética 4.5",
        "Psicopatología de adultos II 6|Psicopatología de niños y adolescentes 6|Psicología Jurídica y Forense 3|"
        "Psiconeuroinmuno-endocronología 4.5|Estadística II 4.5|Filosofía de la mente 6|Práctica observación y entrevista 4.5",
        "Instrumentos para la evaluación psicológica 7.5|Psicología dinámica 4.5|Psicología cognitivo conductual 6|"
        "Psicología del trabajo y las organizaciones 6|Orientación psicológica 6|Datos y psicometría 4.5|Epistemología 6",
        "Cuestionarios clínicos 6|Psicoanálisis vincular 3|Seminarios: Psicología Analítica, Logoterapia y Gestalt 4.5|"
        "Psicología educacional 6|Seminario orientación vocacional 2|Psicotraumatología 4.5|Taller proyecto final 3|"
        "Cuestiones de teología 4.5|Práctica evaluación psicológica 4.5",
        "Seminarios: T. del consumo y adicciones, Cuidados paliativos, T. del espectro autista 3|"
        "Estrategias de intervención en niños y adolescentes 6|Intervenciones y evaluación laboral 4.5|Psicofarmacología 4.5|"
        "Proyecto final I 3|Ética profesional 4.5|Práctica supervisada en intervenciones primarias de la salud mental I 9",
        "Seminarios: T. de la conducta alimentaria, T. del sueño, Ps. Deportiva 3|Estrategias de intervención en adultos 6|"
        "Vínculos, sexualidad y pareja 4.5|Intervenciones y evaluación educacional 4.5|Neuropsicología clínica 4.5|"
        "Proyecto final II 3|Práctica supervisada en intervenciones primarias de la salud mental II 9"]),
    (UDELAR, "Licenciatura en Diseño de Paisaje", PAISAJE, None, [
        "Taller Transversal|Ecología del Paisaje|Representación Gráfica del Espacio I|Percepción Ambiental y del Espacio",
        "Botánica I|Técnicas y Procedimientos Constructivos I|Diseño de Paisaje I|Representación Gráfica del Espacio II",
        "Botánica II|Técnicas y Procedimientos Constructivos II|Diseño de Paisaje II|Historia del Paisaje I",
        "Botánica III|Interpretación de Paisaje I|Diseño de Paisaje III|Teoría del Paisaje I",
        "Arboricultura|Interpretación de Paisaje II|Diseño de Paisaje IV|Teoría del Paisaje II",
        "Horticultura Ornamental|Interpretación de Paisaje III|Diseño de Paisaje V|Historia del Paisaje II",
        "Hidrología|Clima y Confort|Proyecto Final de Paisaje|Métodos de Investigación en Ciencias Sociales",
        "Gestión y Administración de Áreas Verdes"]),
]


def leer(codigo: str, programa: str, url: str, declarados: list[float] | None, semestres: list[str]) -> list[tuple]:
    leidos = [materias(b, declarados is not None) for b in semestres]
    if declarados is not None and [s for _, s in leidos] != declarados:
        raise ValueError(f"{programa}: suma {[s for _, s in leidos]} y declara {declarados}")
    return [("URY", codigo, programa, "grado", (k + 1) // 2, f"semestre {k}", n, url)
            for k, (nombres, _) in enumerate(leidos, 1) for n in nombres]


def filas() -> list[tuple]:
    return [f for c in CARRERAS for f in leer(*c)]


def main() -> None:
    hechas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(hechas)
    print(len(hechas), "filas")


if __name__ == "__main__":
    main()
