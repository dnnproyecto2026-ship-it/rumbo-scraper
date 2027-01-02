"""Plans of studies copied by hand from the two grids of admision.utalca.cl (Universidad de Talca, Chile, 78) that `mallas_utalca` leaves out,
December 2026.

    python -m rumbo_scraper.paises.mallas_utalca_a_mano SALIDA.tsv

A key is a semester, or "año N" for the boxes as wide as the year. Not here: electives, practices, titulación. The "2" and "3" the grid of
Agronomía prints after "AgTech" and "I&E" are calls to notes, as in the other grids of the university.
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://admision.utalca.cl/wp-content/uploads/2026/09/"
PLANES: dict[str, tuple[str, dict[int | str, str]]] = {
    "AGRONOMIA": ("AGRONOMIA.pdf", {
        1: "Matemáticas Básicas | Biología Celular Vegetal | Introducción a la Química | Sistemas Agropecuarios y Agroalimentarios | "
           "Formación Inicial Transversal",
        2: "Matemática I | Morfoanatomía y Sistemática Vegetal | Química | Física para la Producción Agrícola | "
           "Formación Cultural y Ciudadana",
        3: "Matemática II | Fitomejoramiento | Bioquímica Vegetal | Lengua Extranjera Principiante I",
        4: "Ciencias del Suelo | Cambio Climático | Fisiología Vegetal | Teoría Económica y Políticas Agrarias | "
           "Lengua Extranjera Principiante II",
        5: "Fertilidad del Suelo y Nutrición Vegetal | Gestión de Agronegocios | Ecofisiología Vegetal | Sanidad Vegetal I | "
           "Lengua Extranjera Intermedio I",
        6: "Fundamentos de Riego | Sanidad Vegetal II | Agroecología | Cultivos",
        7: "Innovación y AgTech: Optimización de Recursos Productivos | Bioestadística y Análisis de Datos | Hortalizas | "
           "Postcosecha y Agroindustria | Formulación y Evaluación de Proyectos I&E",
        8: "Sistemas de Riego y Fertirriego | Aplicación de Estrategias AgTech | Vitivinicultura | Frutales | "
           "Formación Colaborativa y Social"}),
    "ARQUITECTURA": ("Malla_Arquitectura.pdf", {
        "año 1": "Taller 1: Espacio, Materia y Lugar | Tecnología 1: Representación y Proyectación | Medio 1: Historia, Arte y Arquitectura | "
                 "Taller de Obra 1 | Matemáticas",
        1: "Formación inicial transversal", 2: "Formación cultural y ciudadana",
        "año 2": "Taller 2: Habitabilidad | Tecnología 2: Sistemas Constructivos | Medio 2: Teoría y Representación Arquitectónica | "
                 "Taller de Obra 2 | Física",
        "año 3": "Taller 3: Asentamientos Humanos | Tecnología 3: Estructuras | Medio 3: Ciudad y Paisaje | Taller de Obra 3",
        5: "Lengua Extranjera Principiante I", 6: "Lengua Extranjera Principiante II",
        "año 4": "Taller 4: Edificio | Tecnología 4: Proyecto Constructivo | Medio 4: Arquitectura y Territorio | Taller de Obra 4",
        7: "Lengua Extranjera intermedio I", 8: "Formación Colaborativa y Social",
        "año 5": "Taller 5: Proyecto Complejo | Tecnología 5: Tecnologías Locales | Medio 5: Investigación y Gestión | Taller de Obra 5"}),
}


def _cuando(clave: int | str) -> tuple[int, str]:
    return (int(clave[-1]), "anual") if isinstance(clave, str) else ((clave + 1) // 2, f"semestre {clave}")


def filas() -> list[list]:
    return [["CHL", "78", programa, "grado", *_cuando(clave), materia.strip(), BASE + archivo]
            for programa, (archivo, partes) in PLANES.items() for clave, materias in partes.items() for materia in materias.split(" | ")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(COLUMNAS)
        w.writerows(filas())
    print(f"{len(filas())} materias, {len(PLANES)} carreras")


if __name__ == "__main__":
    main()
