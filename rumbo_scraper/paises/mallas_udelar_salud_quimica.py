"""Uruguay: UdelaR's degrees in Nutrition, Nursing and Chemistry, copied from the grid each school publishes.

"+n" are electives and units left out by name: Nutrition's final work, which its grid prints only as "TFG". Nursing takes the full
names and credits from the student guide and the semester from the plan's diagram. "Licenciatura en Tecnologías de la Química"
carries what its two profiles share; "Gestión Tecnológica" has no semester because each profile puts it in a different one.

Usage: python -m rumbo_scraper.paises.mallas_udelar_salud_quimica OUT.tsv"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_uruguay_copiadas import UDELAR, materias

FQ = "https://www.fq.edu.uy/sites/default/files/carreras/"

# (programme, address, credits its units must add up to, [block of each semester], block without semester)
CARRERAS = [
    ("Licenciatura en Nutrición",
     "https://www.nutricion.edu.uy/wp-content/uploads/2026/12/Malla-curricular-Licenciatura-en-Nutricion-Plan-2014.pdf", 360, [
         "Curso introductorio 1|Bases biológicas de la nutrición humana 11|Microbiología alimentaria 8|Química Alimentaria 8|"
         "Fundamentos de la nutrición humana 10|Metodología de las prácticas articuladoras 3",
         "Bioquímica Nutricional 13|Normativa alimentaria 4|Seguridad alimentaria nutricional y soberanía alimentaria 11|"
         "Administración aplicada al ejercicio de la profesión 5|Práctica articuladora I 5",
         "Bioestadística y métodos de investigación 10|Diagnóstico y evaluación del estado nutricional 5|Salud pública 5|"
         "Nutrición y alimentación en el ciclo de la vida 10|Práctica articuladora II 5",
         "Producción e industrialización de alimentos 8|Epidemiología nutricional 6|"
         "Transformaciones físico- química de los alimentos 11|"
         "Educación en alimentación y nutrición: fundamentos y praxis 11|Práctica articuladora III 5",
         "Nutrición clínica I 11|Nutrición poblacional 10|Diseño de alimentos 4|Ética de la alimentación 3|"
         "Práctica articuladora IV 8",
         "Nutrición Clínica II 11|Gestión de servicios de alimentación colectiva 11|Práctica articuladora V 17",
         "Práctica Profesional 45", "+45|+40"], ""),
    ("Licenciatura en Enfermeria", "https://www.fenf.edu.uy/wp-content/uploads/2025/11/GUIA-DEL-ESTUDIANTE-.pdf", 360, [
        "Orientación a la Universidad 5|Estructura de las Funciones Normales (ESFUNO) 20|Microbiología 5|Enfermería Fundamental 10",
        "Enfermería en Salud Individual y Colectiva 25|Ciencias Sociales Aplicadas a la Salud 5|+10",
        "Herramientas Metodológicas 20|Atención de Enfermería a adulto y anciano I 15|+5",
        "Atención de Enfermería a adulto y anciano II 40",
        "Enfermería en Salud sexual y reproductiva 30|Bioética 5|+5",
        "Atención en Enfermería a niño, niña y adolescente 30|Administración 5|+5",
        "Enfermería en Salud mental y psiquiatría 20|Administración de los Servicios de Salud 20|Ética 5|"
        "Protocolo de Investigación 10|+5",
        "Enfermería Comunitaria 20", "Internado 35|Redacción Trabajo Final de Investigación 5"], ""),
    ("Licenciatura en Química", FQ + "licenciatura-quimica-res-112-cfq-2026.pdf", 174, [
        "Matemática A 10|Química General I 7|Introducción a las Ciencias Biológicas I 5|Prevención de Riesgos en el Laboratorio 4",
        "Matemática B 6|Matemática C 8|Química General II 8|Introducción a las Ciencias Biológicas II 5|Física 101 7",
        "Química Orgánica 101 11|Química Analítica 1 10|Química Inorgánica 6|Laboratorio de Química Inorgánica 5|Física 102 7",
        "Química Orgánica 102 6|Química Analítica 2 10|Fisicoquímica 102 13",
        "Química Orgánica 103 5|Química Orgánica 104 4|Química Analítica 3 10|Fisicoquímica 103 12|Bioquímica Opción II 10|"
        "Laboratorio de Bioquímica 5"], ""),
    # 300 credits are fixed in each profile; 59 of them are the profile's own
    ("Licenciatura en Tecnologías de la Química", FQ + "licenciatura-tecnologias-quimica-bio-res-112-cfq-2026.pdf", 300, [
        "Matemática 01 14|Matemática 03 7|Química General I 7|Introducción a las Ciencias Biológicas I 5|"
        "Prevención de Riesgos en el Laboratorio 4",
        "Matemática 04 17|Química General II 8|Introducción a las Ciencias Biológicas II 5|Física 101 7|Sistemas de Gestión 4",
        "Química Orgánica 101 11|Química Analítica 1 10|Química Inorgánica 6|Física 102 7",
        "Química Orgánica 102 6|Química Analítica 2 7|Fisicoquímica 102 13|Matemática C 8",
        "Química Orgánica 103 5|Fisicoquímica 103 12|Bioquímica Opción II 10|Laboratorio de Bioquímica 5",
        "Microbiología General 6|Biofísica 5|Propiedad intelectual y Tecnología 3",
        "Nanotecnología aplicada a la microbiología 5", "", "Proyecto específico del título 40|+59"], "Gestión Tecnológica 4"),
]


def leer(programa: str, url: str, declarados: float, semestres: list[str], sin_semestre: str) -> list[tuple]:
    leidos = [materias(b, True) if b else ([], 0) for b in semestres]
    sueltas, creditos = materias(sin_semestre, True) if sin_semestre else ([], 0)
    suma = creditos + sum(s for _, s in leidos)
    if suma != declarados:
        raise ValueError(f"{programa}: suma {suma} y declara {declarados}")
    return ([("URY", UDELAR, programa, "grado", (k + 1) // 2, f"semestre {k}", n, url)
             for k, (nombres, _) in enumerate(leidos, 1) for n in nombres]
            + [("URY", UDELAR, programa, "grado", "", "", n, url) for n in sueltas])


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
