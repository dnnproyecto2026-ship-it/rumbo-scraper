"""Uruguay: UdelaR's Law degrees, copied from the faculty's tables of curricular units (plan 2016;
Relaciones Laborales, 2012), with their credits; only the compulsory units.

Abogacía's 400 compulsory credits plus 50 of options make the plan's 450. Relaciones Laborales' 44, 90 and 60 are those of its three cycles.

Usage: python -m rumbo_scraper.paises.mallas_udelar_derecho OUT.tsv"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_uruguay_copiadas import UDELAR, materias

FDER = "https://www.fder.edu.uy/"

# (programme, address, [(year, period, credits, block)])
CARRERAS = [
    ("Abogacía", FDER + "node/8446", [
        (1, "semestre 1", 42, "Personas 6|Historia del Derecho 6|Sociedad y Derecho 7|Ideas jurídicas políticas en el Orden "
                              "Moderno 8|Constitucional 15"),
        (1, "semestre 2", 44, "Derechos Humanos 10|Ciencia Política 7|Derecho Informático e Informática Jurídica 1 "
                              "6|Introducción al Derecho Penal 6|Bienes 6|Introducción al Fenómeno Jurídico 4|Taller de Lecto "
                              "Escritura 5"),
        (2, "semestre 3", 44, "Procesal 1 12|Obligaciones y Contratos 14|Introducción a la Metodología de la Investigación "
                              "6|Economía, Derecho e Instituciones 8|Derecho Informático e Informática Jurídica 2 4"),
        (2, "semestre 4", 40, "Trabajo y Seguridad Social 11|Derecho Internacional Público 12|Teoría de la Responsabilidad "
                              "Civil 10|Derecho Penal Parte General 7"),
        (3, "semestre 5", 46, "Derecho Penal Parte Especial 10|Práctica Profesional 1 14|Derecho Registral 4|Administrativo 1 "
                              "6|Contratos especiales 12"),
        (3, "semestre 6", 32, "Derecho Financiero 1 6|Comercial 1 14|Procesal 2 12"),
        (4, "semestre 7", 45, "Derecho Financiero 2 7|Derecho Agrario 10|Seminario del Área de Derecho Público 2|Derecho "
                              "Comercial 2 12|Minoridad, Adolescencia y Familia 6|Familia Personal y Patrimonial 8"),
        (4, "semestre 8", 31, "Administrativo 2 7|Práctica Profesional 2 14|Seminario del Área de Derecho Privado 2|Sucesiones "
                              "8"),
        (5, "anual", 22, "Consultorio Jurídico 22"),
        (5, "semestre 9", 24, "Trabajo y Seguridad Social 2 11|Actividad Integrativa de Extensión e Investigación 3|Teoría del "
                              "Derecho 8|Seminario del Área de Derecho Social Específico 2"),
        (5, "semestre 10", 30, "Situaciones Jurídicas Subjetivas 12|Derecho Internacional Privado 12|Seminario del Área de "
                              "Práctica Profesional 2|Financiamiento Empresarial 4"),
    ]),
    ("Notariado", FDER + "node/8450", [
        (1, "semestre 1", 42, "Personas 6|Historia del Derecho 6|Sociedad y Derecho 7|Ideas jurídicas políticas en el Orden "
                              "Moderno 8|Constitucional 15"),
        (1, "semestre 2", 44, "Derechos Humanos 10|Ciencia Política 7|Derecho Informático e Informática Jurídica 1 "
                              "6|Introducción al Derecho Penal 6|Bienes 6|Introducción al Fenómeno Jurídico 4|Taller de Lecto "
                              "Escritura 5"),
        (2, "semestre 3", 44, "Procesal 1 12|Obligaciones y Contratos 14|Introducción a la Metodología de la Investigación "
                              "6|Economía, Derecho e Instituciones 8|Derecho Informático e Informática Jurídica 2 4"),
        (2, "semestre 4", 40, "Trabajo y Seguridad Social 11|Derecho Internacional Público 12|Teoría de la Responsabilidad "
                              "Civil 10|Derecho Penal Parte General 7"),
        (3, "semestre 5", 48, "Derecho Notarial Práctico 8|Derecho Notarial Teórico 8|Derecho Tributario Práctico 10|Derecho "
                              "Tributario Teórico 4|Administrativo 1 6|Contratos especiales 12"),
        (3, "semestre 6", 42, "Derecho Registral Práctico 6|Derecho Registral Teórico 10|Comercial 1 14|Procesal 2 12"),
        (4, "semestre 7", 45, "Derecho Agrario 10|Seminario del Área del Derecho Público 2|Derecho Comercial 2 12|Derecho "
                              "Administrativo 2 7|Minoridad, adolescencia y familia 6|Familia personal y patrimonial 8"),
        (4, "semestre 8", 31, "Seminario del Área del Derecho Privado 2|Técnica Notarial: Personas y Bienes 14|Técnica "
                              "Notarial: Sociedades Comerciales 7|Sucesiones 8"),
        (5, "semestre 9", 36, "Técnica Notarial: Contratos comerciales 9|Seminario del Área de Derecho Social y Específico "
                              "2|Clínica Notarial 1 6|Técnica Notarial: Contratos civiles 7|Técnica Notarial: Procesal y "
                              "Administrativa 12"),
        (5, "semestre 10", 33, "Clínica Notarial 2 6|Técnica Notarial: Contratos de Garantía y otros 7|Seminario del Área de "
                              "Práctica Profesional 2|Seminario del Área del Derecho Público 2|Derecho Internacional Privado "
                              "12|Financiamiento Empresarial 4"),
    ]),
    ("Licenciatura en Relaciones Laborales", FDER + "node/8456", [
        (1, "semestre 1", 26, "Historia del Derecho 4|Teoría General del Derecho 4|Principios de Derecho Constitucional 9|"
                              "Derechos Sociales 9"),
        (1, "semestre 2", 18, "Fundamentos filosóficos de las RRLL 9|"
                              "Historia del Pensamiento Político y Social 4|Introducción a la Investigación 5"),
        (2, "semestre 3", 32, "Organización del Trabajo 8|Derecho del Trabajo 8|Sociología del Trabajo 8|Estadística 8"),
        (2, "semestre 4", 24, "Teoría de las Relaciones Laborales 8|Derecho Individual del Trabajo 8|Economía del Trabajo 8"),
        (3, "semestre 5", 34, "Técnica 1 6|Negociación Colectiva 8|Derecho de la Integración y las Relaciones Laborales 4|"
                              "Psicología Laboral 8|Gestión Empresarial 8"),
        (3, "semestre 6", 24, "Técnica 2 4|Derecho de las Relaciones Laborales en el Sector Público 4|Derecho de la Empresa 4|"
                              "Teoría y Método de la Investigación 12"),
        (4, "semestre 7", 30, "Técnica 3 4|Empleo y Formación Profesional 8|Sociología del Trabajo 2 6|"
                              "Salud, Seguridad y Prevención 6|Derecho de la Seguridad Social 6"),
        (4, "semestre 8", 6, "Metodología: Investigación, Docencia y Extensión 6")]),
]
# misspelt in the table ("Relacionales"), so taken from the faculty's infographic of the same degree
OTRA_FUENTE = {"Fundamentos filosóficos de las RRLL": FDER + "sites/default/files/2025-05/Infograf%C3%ADa%20RRLL.pdf"}


def leer(programa: str, url: str, bloques: list[tuple]) -> list[tuple]:
    salida = []
    for anio, periodo, declarado, bloque in bloques:
        nombres, suma = materias(bloque, True)
        if suma != declarado:
            raise ValueError(f"{programa}, {periodo}: suma {suma} y declara {declarado}")
        salida += [("URY", UDELAR, programa, "grado", anio, periodo, n, OTRA_FUENTE.get(n, url)) for n in nombres]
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
