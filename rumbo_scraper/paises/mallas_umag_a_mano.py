"""Plans of studies copied by hand from the drawn grids that admision.umag.cl links (Universidad de Magallanes, Chile, 77), December 2026:
the four that `mallas_umag` cannot read.

    python -m rumbo_scraper.paises.mallas_umag_a_mano SALIDA.tsv

Not here: electives, practices, levelling ("Nivelación"), graduation seminars, titulación. In Historia the names within a broken line are only
for the mención, which the register does not name. The grids print "Eductivas", "Pesamiento", "Braile" and "Ítmica".
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://admision.umag.cl/wp-content/uploads/"
PLANES: dict[str, tuple[str, dict[int, str]]] = {
    "AGRONOMIA": ("2026/12/AGRONOMIA-11_12-v2-1.pdf", {
        1: "Universidad y Ciudadanía | Comunicación Efectiva | Inglés I | Matemática I | Química | Biología General | "
           "Fundamentos Silvoagropecuarios",
        2: "Matemática II | Innovación y Emprendimiento | Física General | Botánica | Bioquímica",
        3: "Inglés II | Anatomía y Fisiología Animal | Edafología | Bioestadística Agropecuaria | "
           "Introducción a la Fitotecnia y Maquinaria | Agro Climatología",
        4: "Inglés III | Fisiología Vegetal | Producción Animal Sostenible | Microbiología",
        5: "Principios de Tecnologías de la Información Geográfica | Optimización de la Producción Animal | Calidad en Agronegocios | "
           "Riego y Drenaje | Integración Silvoagropecuaria I | Agroecología",
        6: "Forrajeras | Sanidad Vegetal | Horticultura | Conservación y Transformación de los Alimentos | Ovinotecnia",
        7: "Fertilidad de Suelos | Tecnologías de la Información Geográfica Aplicada | Genética | Soberanía Alimentaria en Horticultura | "
           "Bovinotecnia",
        8: "Manejo de Cultivos | Sistemas Forzados en Viverización | Gestión Ambiental | Manejo Fitosanitario | "
           "Economía de los Recursos Naturales | Seminario de Investigación",
        9: "Integración Silvoagropecuaria II | Formulación y Evaluación de Proyectos | Manejo Sostenible de Praderas | "
           "Manejo de los Recursos Hídricos | Mitigación en Sistemas Silvoagropecuarios",
        10: "Ecosistemas Subantárticos | Agronegocios"}),
    "PEDAGOGIA EN EDUCACION DIFERENCIAL": ("2025/03/Pedagogia-en-Ed-Diferencial.pdf", {
        1: "Inglés I | Comunicación Oral y Escrita I | Psicología del Aprendizaje | Análisis de Teorías Educativas | Desarrollo Evolutivo I | "
           "Bases Neurobiológicas del Desarrollo Evolutivo I | Teoría de la Diversidad I | Taller de Intervención en Educación Primaria",
        2: "Inglés II | Comunicación Oral y Escrita II | Orientación y Educación para la Diversidad | "
           "Educación en Contexto Histórico y Social | Desarrollo Evolutivo II | Bases Neurobiológicas del Desarrollo Evolutivo II | "
           "Teoría de la Diversidad II",
        3: "Inglés III | Cultura Escolar y Valores | Neurociencias y Aprendizaje en las Alteraciones del Desarrollo | "
           "Psicología del Desarrollo | Teoría y Desarrollo de la Lectoescritura | Teoría y Desarrollo del Pensamiento Lógico Matemático",
        4: "Currículo | Didáctica con TAC | Neuropsicolingüística | Psicología del Aprendizaje II | Evaluación de la Lectoescritura | "
           "Evaluación en el área Lógicomatemática",
        5: "Metodología de la Investigación I | Evaluación | Procesos Cognitivos e Inteligencias Múltiples | Psicopatología Infanto Juvenil | "
           "Estrategias de Intervención en dificultades de Lectoescritura | "
           "Estrategias de Intervención en dificultades del área Lógico Matemática",
        6: "Metodología de la Investigación II | Gestión y Proyectos | Desarrollo de habilidades Tecnológicas | "
           "Psicología de las relaciones familiares en Educación Especial | Adecuaciones Curriculares I | Didáctica en la NEE",
        7: "Estudio de Caso | Adecuaciones Curriculares II | Estrategias de Trabajo Colaborativo y Co-Enseñanza I | "
           "Taller de Evaluación Multidisciplinaria",
        8: "Desarrollo Profesional en Educación Especial I | Registro de Evaluación y Planificación | "
           "Sistemas aumentativos y/o alternativos de Comunicación I (SAAC) Lengua de Señas | "
           "Estrategias de Trabajo Colaborativo y Co-Enseñanza II",
        9: "Desarrollo Profesional en Educación Especial II | "
           "Sistemas aumentativos y/o alternativos de Comunicación II (Lengua de Señas y Braille) | Inclusión y NEE"}),
    "PEDAGOGIA EN HISTORIA Y CIENCIAS SOCIALES PARA ENSEÑANZA MEDIA": ("2026/12/PedHistoria-2.pdf", {
        1: "Inglés I | Comunicación Oral y Escrita I | Psicología del Aprendizaje | Análisis de Teorías Educativas | "
           "Introducción a la Historia | Introducción a la Geografía",
        2: "Inglés II | Comunicación Oral y Escrita II | Orientación y Educación para la Diversidad | "
           "Educación en Contexto Histórico y Social | Historia Universal I Antigua | Introducción a las Ciencias Sociales",
        3: "Inglés III | Cultura Escolar y Valores | Geografía Física y Matemática | Introducción a la Economía y Desarrollo | "
           "Historia Universal II Medieval",
        4: "Currículo | Didáctica con TAC | Historia de Chile I | Historia Americana S. XV-XVIII | Geografía de Chile | "
           "Historia Universal III Moderna",
        5: "Metodología de la Investigación I | Evaluación | Historia de Chile II | Historia Americana XIX-XX | "
           "Historia Universal IV Contemporánea",
        6: "Metodología de la Investigación II | Gestión y Proyectos | Historia de Chile III | Metodología y Didáctica de la Especialidad I",
        7: "Historia de Chile IV | Monográfico Geografía | Formación ciudadana I | Metodología y Didáctica de la Especialidad II",
        8: "Monográfico Historia de Chile | Formación Ciudadana II | Metodología y Didáctica de la Especialidad III",
        9: "Monográfico Historia / Ciencias Sociales | Metodología y Didáctica de la Especialidad IV"}),
    "PEDAGOGIA EN MUSICA PARA EDUCACION INICIAL BASICA Y MEDIA": ("2025/05/Pedagogia-Musica.pdf", {
        1: "Inglés I | Comunicación Oral y Escrita | Psicología del Aprendizaje | Análisis de Teorías Educativas | "
           "Liderazgo Pedagógico en Educación Musical | Lectoescritura I | Instrumentos Musicales I | Música Historia y Sociedad I",
        2: "Inglés II | Comunicación Oral y Escrita II | Orientación y Educación para la Diversidad | "
           "Educación en Contexto Histórico y Social | Lectoescritura II | Instrumentos Musicales II | Música Historia y Sociedad II",
        3: "Inglés III | Cultura Escolar y Valores | Rítmica y Expresión Corporal | Educación Vocal | "
           "Inclusión y Perspectiva de Género en Educación Musical | Lectoescritura III | Instrumentos Musicales III",
        4: "Currículo | Didáctica con TAC | Música en Chile y Latinoamérica | Práctica Coral I | Lectoescritura y Nuevos Medios | "
           "Instrumentos Musicales IV",
        5: "Metodología de la Investigación I | Evaluación | Práctica Conjunto Escolar | Práctica Coral II | "
           "Didáctica de la Música en Ed. Inicial | Armonía Clásica",
        6: "Metodología de la Investigación II | Gestión y Proyectos | Historia y Análisis Musical I | Dirección Coral | "
           "Didáctica de la Música en Educación Básica | Armonía Popular",
        7: "Dirección Musical I | Historia y Análisis Musical II | Producción Musical y Nuevos Medios | "
           "Didáctica de la Música en Enseñanza Media | Creación y Composición Musical",
        8: "Dirección Musical II | Electroacústica y Sonorización | Gestión Cultural I | Andragogía | Creación y Composición Escolar",
        9: "Diseño de Proyecto I | Gestión Cultural II",
        10: "Diseño Proyecto II | Convivencia Escolar | Interdisciplinariedad y Trabajo Colaborativo"}),
}


def filas() -> list[list]:
    return [["CHL", "77", programa, "grado", (n + 1) // 2, f"semestre {n}", materia.strip(), BASE + archivo]
            for programa, (archivo, semestres) in PLANES.items() for n, materias in semestres.items() for materia in materias.split(" | ")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(COLUMNAS)
        w.writerows(filas())
    print(f"{len(filas())} materias, {len(PLANES)} carreras")


if __name__ == "__main__":
    main()
