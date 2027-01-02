"""Uruguay: UdelaR's Medicine, Occupational Health technicature and the three short Dentistry degrees, copied from their pages.

Medicine is checked by its credits (741 in all) and Occupational Health by its hours (3069). Dentistry prints no credits by subject:
its subjects are those of the prerequisites' table in force; the introductory course that the assistants' and hygienists' tables
only name by its initials (IO) and the optional units are left out.

Usage: python -m rumbo_scraper.paises.mallas_udelar_medicina OUT.tsv"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_uruguay_copiadas import UDELAR, materias

FMED = "https://www.fmed.edu.uy/"
PREVIATURAS = FMED + "gestion/bedelia/dr-en-medicina/sistema-de-previaturas"
ODON = "https://odon.edu.uy/sitio/wp-content/uploads/"
SALUD = FMED + "ensenanza/carreras-de-grado/tecnicatura-en-salud-ocupacional/plan-de-estudio"
PRIMERO = ("La Salud|Bases Biológicas Odontológicas|Instrumental de uso odontológico|"
           "Clínica Odontológica I e Iniciación a práctica clínica|Bioética|Enfermedades del Sistema Estomatognático|"
           "Biomateriales de prevención y restauración|Fármacos de uso odontológico|Bioseguridad en la clínica odontológica|"
           "Informática|Iniciación a la investigación|Aspectos psicológicos en la asistencia odontológica|Administración y gestión")

# (programme, level, address, [(year, period, credits or hours or None, block)])
CARRERAS = [
    ("Doctor en Medicina", "grado", PREVIATURAS, [
        (1, "semestre 1", 40, "Introducción a la biología Celular y Molecular 10|Introducción a la Bioestadistica 5|"
                              "Salud Pública y Humanidades 11|Aprendizaje en Territorio 1 14"),
        (1, "semestre 2", 45, "Biología Celular Y Molecular 37|Aprendizaje en Territorio 2 8"),
        (2, "semestre 3", 45, "Anatomía 34|Biología del Desarrollo y de los Tejidos 11"),
        (2, "semestre 4", 45, "Histología y Embriología de Sistemas y Aparatos 6|Neurociencias 21|Cardiovascular y Respiratorio 18"),
        (3, "semestre 5", 45, "Digestivo Renal, Endocrino, Metabólico, Reproductor y Desarrollo 45"),
        (3, "semestre 6", 45, "Hematología Inmunobiología 27|Metodologia Científica 1 18"),
        (4, "anual", 110, "Medicina en el Primer Nivel de Atención 20|Bases Científicas de la Patología 35|Pediatría 27|"
                          "Ginecología Y Neonatología 28"),
        (5, "anual", 110, "Clínica Médica 87|Patología Médica y Terapéutica 23"),
        (6, "anual", 110, "Clínica Quirúrgica 57|Patología Quirúrgica 11|"
                          "MFC – Salud Mental En Comunidad – Psicología Médica 17|Metodologia Científica 2 25"),
        (7, "anual", 146, "Internado Rotatorio 146")]),
    ("Tecnicatura en Salud Ocupacional", "tecnicatura", SALUD, [
        (1, "", 857, "Anatomía 95|Biología celular y tisular 90|Neurobiología 50|Cardiovascular y respiratorio 61|"
                     "Digestivo renal y endócrino 55|Reproductor y desarrollo 49|Psicología I 60|Metodología científica 80|"
                     "Enfermería I 100|Salud Pública 100|Introducción a la Salud Ocupacional 117"),
        (2, "", 888, "Computación 60|Salud Ocupacional I 768|Ecología I 60"),
        (3, "", 1324, "Deontología y legislación laboral 30|Administración hospitalaria 60|Legislación laboral 20|Ecología II 120|"
                      "Salud Ocupacional II 694|Monografía 400")]),
    ("Asistente en Odontología", "tecnicatura", ODON + "2024/12/PREVIATURAS-2017-MALLA-2022-asistentes.pdf", [
        (1, "", None, PRIMERO),
        (2, "", None, "Procedimientos técnicos paraclínicos|Materiales dentales de clínica y laboratorio|Clínica Odontológica II|"
                      "Block quirúrgico|Nociones de contabilidad y uso de software aplicados a odontología|"
                      "Procedimientos técnicos clínicos|Práctica en Servicios")]),
    ("Higienista en Odontología", "grado", ODON + "2024/12/PREVIATURAS-2017-MALLA-2022-higienistas.pdf", [
        (1, "", None, PRIMERO),
        (2, "", None, "Programación de la atención y actividad clínica|"
                      "Procedimientos de prevención, promoción y educación para la salud|"
                      "Procedimientos técnicos educativos comunitarios|Educación para la Salud|Dieta y nutrición|"
                      "Práctica en Posgrado|Práctica en Servicios")]),
    ("Laboratorista en Odontología", "grado", ODON + "Previaturas-nueva-malla-2.pdf", [
        (1, "", None, "Introducción a la Odontología|Materiales y Biomateriales de uso en el Laboratorio|"
                      "Bases Biológicas de la Odontología|Prótesis Fija I|Prótesis Completa I|Prótesis Parcial Removible I|"
                      "Ortopedia I|La Salud"),
        (2, "", None, "Ortopedia II|Prótesis Parcial Removible II|Prótesis Completa II|Prótesis Fija II|"
                      "Administración en el Laboratorio|Iniciación a la Investigación"),
        (3, "", None, "Servicio de Práctica de Laboratorio|Prótesis Fija III")]),
]
# names that the programme's main document only abbreviates, and the page that prints them whole
OTRA_FUENTE = {
    "Digestivo Renal, Endocrino, Metabólico, Reproductor y Desarrollo":
        FMED + "gestion/bedelia/dr-en-medicina/calendario-cursos?page=1",
    "Bases Biológicas de la Odontología": ODON + "Plan-Estudio-Carrera-de-Laboratorista-en-Odontologia-copia.pdf",
}


def leer(programa: str, nivel: str, url: str, bloques: list[tuple]) -> list[tuple]:
    salida = []
    for anio, periodo, declarado, bloque in bloques:
        nombres, suma = materias(bloque, declarado is not None)
        if declarado is not None and suma != declarado:
            raise ValueError(f"{programa}, año {anio} {periodo}: suma {suma} y declara {declarado}")
        salida += [("URY", UDELAR, programa, nivel, anio, periodo, n, OTRA_FUENTE.get(n, url)) for n in nombres]
    return salida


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
