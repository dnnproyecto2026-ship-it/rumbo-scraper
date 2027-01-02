"""Plans of studies of three careers of Universidad Mayor (Chile, 10) that `mallas_mayor` does not take, copied by hand from their grids.

Psicología and Tecnología Médica have one grid for Santiago and one for Temuco, with the same subjects. Tecnología Médica has three menciones:
only the subjects common to them are here. Psicología and Entrenador Deportivo are also taught "semipresencial": the grids are of the day careers.
Not here: electives, certifications, practices, internships and degree work.

    python -m rumbo_scraper.paises.mallas_mayor_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://www.umayor.cl/um/bundles/umayor/descargables/mallas/"
PLANES = [  # (programme, file, modality, the subjects of each semester)
    ("PSICOLOGIA", "psicologia.pdf", "presencial", [
        "Introducción y praxis de la psicología|Constructivismo I: conversaciones y emociones|Psicobiología I|"
        "Bases socioantropológicas de la psicología|Epistemología|Métodos de investigación en ciencias sociales",
        "Procesos psicológicos individuales y relacionales|Psicobiología II|Enfoques psicoanalítico y humanista|Metodología cuantitativa",
        "Psicología del desarrollo I|Psicología Social I|Psicología cognitiva y conductual|Psicología sistémica|Análisis de datos cuantitativos",
        "Psicología del desarrollo II|Psicología Social II|Psicología de la comunicación|Metodología cualitativa",
        "Psicopatología adulto|Evaluación y procesos psicodiagnósticos adulto I|Psicopatología y psicodiagnóstico infanto juvenil I|"
        "Procesos psicosociales en organizaciones|Análisis de datos cualitativos",
        "Psiquiatría|Evaluación y procesos psicodiagnósticos adulto II|Psicopatología y psicodiagnóstico infanto juvenil II|"
        "Análisis y diagnóstico del trabajo y organizaciones|Constructivismo II: entrevistas psicológicas",
        "Evaluación y procesos psicodiagnósticos adulto III|Análisis y comprensión de procesos educativos|"
        "Constructivismo III: construcción de problemas|Formulación y evaluación de proyectos psicosociales",
        "Taller de intervención en psicología clínica|Taller de intervención en psicología educacional|"
        "Taller de intervención en psicología organizacional|Taller de intervención en psicología jurídica y sociocomunitaria"]),
    ("TECNOLOGIA MEDICA", "tecnologia-medica.pdf", "", [
        "Introducción a la tecnología médica|Procedimientos clínicos básicos en tecnología médica|Anatomía humana|Fundamentos de la química|"
        "Biología celular y molecular|Matemática",
        "Enfermedades infecciosas|Inmunología general|Genética y genómica humana|Bioquímica general|Histoembriología",
        "Herramientas digitales en salud|Salud pública, epidemiología y bioestadística|Fisiología",
        "Inteligencia artificial aplicada a la salud|Fundamentos de patología integral|Gestión en sistemas de salud",
        "Psicología para la atención en salud|Bioética",
        "Métodos de investigación en salud y bioestadística aplicada",
        "",
        "Gestión e investigación en salud"]),
    ("ENTRENADOR DEPORTIVO", "entrenador-deportivo.pdf", "presencial", [
        "Deporte individual y colectivo|Política pública y normativa del deporte|Bases anatómicas, biológicas y motrices del movimiento humano|"
        "Prevención de lesiones y primeros auxilios en la práctica deportiva",
        "Entrenamiento y planificación en deporte individual|Didáctica en deportes|Principios del entrenamiento con enfoque en salud y prevención|"
        "Anatomía funcional y biomecánica|Fisiología general",
        "Entrenamiento y planificación en deporte colectivo I|Entrenamiento y valoración de las cualidades físicas|"
        "Práctica y programación en deporte formativo|Fisiología del ejercicio",
        "Entrenamiento y planificación en deporte colectivo II|Gestión y liderazgo en el deporte|"
        "Inteligencia artificial y tecnología aplicada al deporte",
        "Actividad física en poblaciones con necesidades especiales|Actividad física inclusiva y adaptada|"
        "Práctica y programación en deporte colectivo|Psicología y coaching en el deporte",
        "Deportes acuáticos|Deportes emergentes y en contacto con la naturaleza|Gestión deportiva|Nutrición, actividad física y deporte I",
        "Entrenamiento, género y cronobiología|Métodos de investigación en salud|Práctica y programación en deportes competitivos",
        "Proyecto e innovación en deporte"]),
]


def filas() -> list[list]:
    return [["CHL", "10", programa, "grado", (n + 1) // 2, f"semestre {n}", materia, BASE + archivo, modalidad]
            for programa, archivo, modalidad, semestres in PLANES for n, texto in enumerate(semestres, 1) for materia in texto.split("|") if materia]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([[*COLUMNAS, "modalidad"], *filas()])


if __name__ == "__main__":
    main()
