"""Uruguay: five degrees of the Universidad de Montevideo's business school, copied from its brochures (plans of 2026), and its
Licenciatura en Informática (plan 2025).

Each semester's credits are checked against the printed ones and the total against "Total asignaturas". Elective slots ("+n") are
not subjects. Two misprints: Marketing's semesters 5 and 6 print 33 with electives that add up to more, so they are checked without
them; Política, Filosofía y Economía's semester 4 prints 33.5 (and so the total 242) but its subjects add up to 35.
Informática prints 27 in semester 8 and its subjects add up to 24; its total here leaves out the internship (20) and social (5) credits.

Usage: python -m rumbo_scraper.paises.mallas_um OUT.tsv"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_uruguay_copiadas import materias

UM = "universidad-de-montevideo"
DOCS = "https://www.um.edu.uy/sites/default/files/documentos/"
PRACTICAS = [f"Práctica profesional {n}" for n in ("I", "II", "III", "IV")]

SIN_PRACTICAS = {"Licenciatura en Informática"}  # its plan names no "Práctica profesional" I to IV

# (programme, address, credits of all subjects, [credits of each semester], [block of each semester])
CARRERAS = [
    ("Licenciatura en Marketing", DOCS + "2026-12/Marketing_0.pdf", 237, [33, 31.5, 39, 36, 28.5, 25.5, 22.5, 21], [
        "Introducción al Marketing 6|Comunicación Estratégica I 6|Comunicación Profesional 6|Principios de Administración 6|"
        "Cálculo Básico Aplicado 9",
        "Introducción a la Publicidad 6|Introducción a la Contabilidad 7.5|Introducción a la Economía 6|"
        "Introducción a la Analítica Empresarial 6|Antropología 6",
        "Estrategia Publicitaria 6|Comunicación Digital Interactiva 6|Retórica 6|Microeconomía I 6|Investigación de Mercado 6|"
        "Probabilidad y Estadística en Negocios 9",
        "Desarrollo de Producto y Estrategia de Marca 6|Ecommerce 6|Comportamiento del consumidor 6|"
        "Análisis Financiero Internacional 7.5|Comportamiento Humano en la Organización 6|Ética Profesional I 4.5",
        "Psicología del Marketing 6|Marketing de Servicios/ Marketing Relacional 6|Estrategias de Marketing Digital 6|"
        "Gestión y presupuesto 6|Cuestiones de Teología 4.5",
        "Distribución y Logística 6|Política de Precios 6|Estrategia de Dirección I 6|Pasantía Social 1.5|"
        "Introducción a las Finanzas 6",
        "Experiencia del Cliente 6|Tecnologías Aplicadas al Marketing 6|Marketing Estratégico 6|Ética Profesional II 4.5",
        "Administración de Ventas 6|Proyecto Final 9|Derecho Privado I 6"]),
    ("Licenciatura en Finanzas", DOCS + "2026-12/Finanzas.pdf", 256, [33, 37.5, 37.5, 33.5, 33, 33, 24.5, 24], [
        "Álgebra 7.5|Cálculo Básico 6|Introducción a la Contabilidad 7.5|Introducción a la Economía 6|Introducción a las Finanzas 6",
        "Análisis Financiero Internacional 7.5|Cálculo 9|Derecho Privado I 6|Introducción a la Analítica Empresarial 6|"
        "Macroeconomía I 6|Finanzas personales 3",
        "Principios de Administración 6|Antropología 6|Programación Analítica I 6|Matemática Financiera 6|Coyuntura Financiera 3|"
        "Probabilidad 7.5|Instrumentos financieros 3",
        "Microeconomía I 6|Estadística I 9|Ética Profesional I 4.5|Finanzas de la Empresa I 8|Comunicación Profesional 6",
        "Gestión y Presupuesto 6|Costos para la toma de decisiones 6|Estadística II 6|Planificación Tributaria 6|"
        "Finanzas Internacionales y Derivados 4.5|Modelación y simulación en Finanzas 4.5",
        "Banca y Finanzas Públicas 6|Econometría I 9|Mercados Financieros 6|Cuestiones de Teología 4.5|Pasantía Social 1.5|"
        "Introducción a la ciencia de datos 6",
        "Tópicos de Investigación en Finanzas Corporativas 3|Finanzas de la Empresa II 8|Gestión de Riesgo 4.5|"
        "Valuación de Empresas 3|Banca y bolsa 6",
        "Fusiones y Adquisiciones 3|Coyuntura Económica Mundial 6|Ética Profesional II 4.5|Gestión de Portafolios 3|"
        "Proyectos de inversión 4.5|Fintech 3"]),
    ("Licenciatura en Gestión del Talento Humano", DOCS + "2026-12/Gestion%20de%20talento%20humano.pdf", 238.5,
     [33, 36, 37.5, 37.5, 27, 21, 21, 25.5], [
         "Cálculo Básico Aplicado 9|Introducción a la Contabilidad 7.5|Introducción a la Economía 6|Iniciativa Emprendedora 4.5|"
         "Principios de Administración 6",
         "Antropología 6|Comunicación Profesional 6|Derecho Privado I 6|Introducción a la Analítica Empresarial 6|"
         "Introducción al Marketing 6|Psicología Positiva 6",
         "Comportamiento Humano de la Organización 6|Comunicación Estratégica I 6|Creatividad e Innovación 4.5|"
         "Matemática Financiera 6|Probabilidad y Estadística en Negocios 9|Transformación de las Organizaciones 6",
         "Análisis Financiero Internacional 7.5|Derecho Laboral 6|Ética Profesional I 4.5|Gestión del Talento Humano 6|"
         "Marketing Personal 3|Psicología de las Organizaciones 6|Pensamiento politico y social 4.5",
         "Analítica de Datos aplicada a Capital Humano 6|Coaching, Mentoring, Dinámicas de Grupo 6|Cuestiones de Teología 4.5|"
         "Dirección de Personal y RRLL 4.5|Sistema de información gerencial 6",
         "Cross Cultural Business 4.5|Gestión de Proyectos 4.5|Negociación Colectiva 4.5|Pasantía Social 1.5|"
         "Tecnología de Avanzadas 6",
         "Estrategia de la Dirección I 6|Ética Profesional II 4.5|Intervenciones y evaluación laboral 4.5|Liderazgo 3|"
         "Taller de Negociación 3",
         "Gestión de Compensaciones Beneficios y Liquidaciones 6|Gestión y Presupuesto 6|Proyecto Final 9|Relaciones Laborales 4.5"]),
    ("Licenciatura en Negocios Digitales", DOCS + "2026-07/PDE%20NNDD.pdf", 252.5, [34.5, 28.5, 31.5, 36, 38, 30, 25.5, 28.5], [
        "Cálculo Básico Aplicado 9|Comunicación Profesional 6|Introducción al Marketing 6|Introducción a la Contabilidad 7.5|"
        "Principios de Administración 6",
        "Antropología 6|Comunicación Digital Interactiva 6|Introducción a la Analítica Empresarial 6|Introducción a la Economía 6|"
        "Iniciativa Emprendedora 4.5",
        "Creatividad e Innovación 4.5|Investigación de Mercado 6|Microeconomía I 6|Probabilidad y Estadística en Negocios 9|"
        "Programación Analítica I 6",
        "Análisis Financiero Internacional 7.5|Derecho Privado I 6|Desarrollo de Producto y Estrategias de Marca 6|E-commerce 6|"
        "Ética Profesional I 4.5|Matemática Financiera 6",
        "Cuestiones de Teología 4.5|Diseño de base de datos 7.5|Derecho Empresarial 6|Estrategias de Marketing Digital 6|"
        "Finanzas de la Empresa I 8|Gestión y Presupuesto 6",
        "Comportamiento Humano de la Organización 6|Distribución y logística 6|Estrategia de Dirección I 6|Gestión de Proyectos 4.5|"
        "Pasantía Social 1.5|Política de Precios 6",
        "Ética Profesional II 4.5|Experiencia del Usuario 6|Inteligencia de Negocios 6|Modelo de Negocios Digitales 3|"
        "Tecnologías aplicadas al Marketing 6",
        "Administración de Ventas 6|Proyectos de Inversión 4.5|Proyecto Final 9|Sistemas de Información Gerencial 6|"
        "Transformación Digital de los Negocios 3"]),
    ("Licenciatura en Política, Filosofía y Economía", DOCS + "2026-12/Pol%C3%ADtica%2C%20Filosof%C3%ADa%20y%20Econom%C3%ADa_0.pdf",
     243.5, [33.5, 35, 35, 35, 30, 31.5, 10.5, 33], [
         "Introducción a la Economía 6|Expresión Oral y Escrita 6|Introducción a la Metodología de la investigación 3|"
         "Historia de la Filosofía: grandes autores I 6|Introducción a la Teoría Política 6|Cálculo Básico 6|Sem. de Actualidad 0.5",
         "Pensamiento Político y Social 4.5|Antropología 6|Cálculo 9|Macroeconomía I 6|Lógica y Argumentación 6|"
         "Taller de Retórica 3|+0.5",
         "Microeconomía I 6|Historia Contemporánea 6|Probabilidad 7.5|Sociología 4.5|Historia de la Filosofía: grandes autores II 6|"
         "Ética General 4.5|Sem. de Actualidad 0.5",
         "Estadística I 9|Microeconomía II 6|Teoría del Conocimiento 6|Filosofía de la Historia 6|Álgebra 7.5|+0.5",
         "Kno & Reality I 6|Cuestiones de Teología 4.5|Estadística II 6|Historia Económica del Uruguay 6|Capstone seminar I 3|"
         "Filosofía Política 4.5",
         "Derecho Privado 6|Economía y Finanzas Públicas 6|Methodology of Political Sociology 4.5|Kno & Reality II 6|Econometría I 9",
         "Tópicos de Política y Actualidad 6|Capstone seminar II 3|Pasantía Social 1.5",
         "Economía Ambiental 6|Teoría del Conocimiento Exterior e Int. 6|Int. Relations and Organisations 6|Desarrollo Económico 6|"
         "Filosofía y Economía 4.5|Sistemas de Ética 4.5"]),
    ("Licenciatura en Informática", DOCS + "2026-04/PLAN%20DE%20ESTUDIO%20LIC%20INFORMA%CC%81TICA%20%282%29.pdf",
     212, [22, 27, 25, 28, 30, 27, 29, 24], [
         "Matemáticas I 6|Algebra Lineal 8|Pensamiento Computacional 4|Introducción a la Licenciatura 4",
         "Matemáticas II 6|Sistemas Digitales 8|Creatividad e Innovación 4|Programación I 6|Antropología 3",
         "Introducción a la Matemática Discreta 4|Programación II 6|Redes de datos I 6|Diseño de Base de Datos I 6|"
         "Historia contemporánea 3",
         "Introducción Probabilidad 4|Ingeniería de Software I 6|Diseño de Base de Datos II 6|Sistemas operativos 8|"
         "Investigación Operativa 4",
         "Análisis y Diseño de Algoritmos 6|UI/UX 4|Ingeniería de Software II 8|Sistemas distribuidos 6|Análisis de datos 4|Teología 2",
         "+27",
         "Infraestructura Informática 6|Arquitectura de aplicaciones 8|Ética general 2|Contabilidad y Costos 3|+10",
         "Teoría de la computación 6|Testing 4|Proyecto TIC 8|Liderazgo y gestión de personas 3|Elementos de gestión empresarial 3"]),
]


def leer(programa: str, url: str, total: float, declarados: list[float], semestres: list[str]) -> list[tuple]:
    leidos = [materias(b, True) for b in semestres]
    sumas = [s for _, s in leidos]
    if sumas != declarados or sum(sumas) != total:
        raise ValueError(f"{programa}: suma {sumas} y declara {declarados}, total {total}")
    return [("URY", UM, programa, "grado", (k + 1) // 2, f"semestre {k}", n, url)
            for k, (nombres, _) in enumerate(leidos, 1) for n in nombres] + [
        ("URY", UM, programa, "grado", "", "", n, url) for n in PRACTICAS if programa not in SIN_PRACTICAS]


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
