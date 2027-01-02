"""Plans of studies copied by hand from the drawn grids that www.umce.cl links (Universidad Metropolitana de Ciencias de la Educación, Chile,
82), December 2026.

    python -m rumbo_scraper.paises.mallas_umce_a_mano SALIDA.tsv

Not here: electives, practices, thesis and degree seminars, and in Biología the four boxes of the mención.
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://www.umce.cl/files/uploads/2025/05/"
PLANES: dict[str, tuple[str, dict[int, str]]] = {
    "KINESIOLOGIA": ("malla-kinesiologia-curvas-dic-2024.pdf", {
        1: "Taller de Integración | Epistemología e Investigación | Pensamiento Lógico y Matemático | Biokinesiología I | "
           "Anatomía Humana y Movimiento I | Corporalidad y Comunicación I | Inglés Técnico I",
        2: "Unidad de Investigación I | Actividad Física, Salud y Educación | Biokinesiología II | Anatomía Humana y Movimiento II | "
           "Corporalidad y Comunicación II | Inglés Técnico II",
        3: "Unidad de Investigación II | Atención Primaria de Salud y Actividad Física | Movimiento y Funcionalidad | "
           "Neuromecánica del Movimiento Humano | Cognición y Desarrollo Humano | Segundo Idioma I",
        4: "Métodos de Investigación en Movimiento Humano | Intervención en Actividad Física y Salud | Diseño de Acciones Profesionales | "
           "Movimiento y Funcionalidad Limitada | Comportamiento y Aprendizaje Motor | Segundo Idioma II",
        5: "Proyecto de Investigación | Modelos de Intervención y Diseño de Proyectos en Salud | Acción Profesional Integrada I | "
           "Género, Salud e Interculturalidad | Kinesiología y Educación | Segundo Idioma III",
        6: "Proceso de Investigación I | Gestión en Proyectos | Acción Profesional Integrada II | Kinesiología y Envejecimiento | "
           "Intervención en Contextos Educativos | Actividad Física y Rendimiento Deportivo",
        7: "Proceso de Investigación II | Innovación Disciplinar | Acción Profesional Integrada III | "
           "Intervención Funcional en Personas Mayores | Deportes e Inclusión"}),
    "PEDAGOGIA EN BIOLOGIA CON MENCION": ("Malla_Biologia.pdf", {
        1: "Introducción a Las Ciencias Biológicas | Ciencias Integradas I | Matemática I | "
           "Reflexión Crítica y Filosófica de los Procesos Educativos | Identidad y Ética Profesional Docente | Sexualidad y Género",
        2: "Biología del Desarrollo | Biología Celular | Ciencias Integradas II | Química Orgánica | Matemática Aplicada | "
           "Contextos Socioculturales de los Procesos Educativos",
        3: "Zoología de Invertebrados | Biología Vegetal I | Anatomía Humana | Bioquímica | Estadística Aplicada | "
           "Desarrollo Evolutivo y Psicológico del Aprendizaje | Segundo Idioma I",
        4: "Zoología de vertebrados y etiología | Biología Vegetal II | Genética | Epistemología de la Ciencia y de la Biología | "
           "Curriculum Educacional | Segundo Idioma II",
        5: "Neurofisiología | Fisiología Vegetal | Microbiología e Inmunología | Aprendizaje y Desarrollo del Pensamiento Científico | "
           "Segundo Idioma III",
        6: "Fisiología de Sistemas | Ecología de Poblaciones | Biología Molecular | Didáctica de las Ciencias",
        7: "Ecología de Comunidades | Enfoques Metodológicos en Investigación | Didáctica de la Biología y Complejidad | "
           "Evaluación Educacional | Gestión e Innovación Educativa",
        8: "Evolución | Unidad Investigación | Seminario de Conocimiento Didáctico del Contenido de Biología e Innovación | "
           "Orientación y Convivencia Educacional",
        9: "Taller de Fortalecimiento de las Competencias del Perfil de Egreso"}),
}


def filas() -> list[list]:
    return [["CHL", "82", programa, "grado", (n + 1) // 2, f"semestre {n}", materia.strip(" :"), BASE + archivo]
            for programa, (archivo, semestres) in PLANES.items() for n, materias in semestres.items() for materia in materias.split(" | ")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(COLUMNAS)
        w.writerows(filas())
    print(f"{len(filas())} materias, {len(PLANES)} carreras")


if __name__ == "__main__":
    main()
