"""Plans of studies copied by hand from the grids that admision.uandes.cl links (Universidad de los Andes, Chile, 34; most are drawn, without
text), and the one of Ingeniería Comercial of the Universidad de Chile (70), December 2026.

    python -m rumbo_scraper.paises.mallas_uandes_a_mano SALIDA.tsv

Not here: electives, "Minor", "PEG" (general studies slots), "Libre", practices.
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://admision.uandes.cl/docs/default-source/carreras/"
BACH = BASE + "programas-bachillerato/"
PLANES: dict[tuple[str, str, str], tuple[str, dict[int, str]]] = {
    ("34", "ADMINISTRACION DE SERVICIOS", "grado"): (
        BASE + "documentos-area-ingenieria-y-administracion/administracion-de-servicios/malla_administracion_de_servicios.pdf", {
            1: "Introducción a la Administración | Taller de Trabajo en Equipo I | Introducción a los Servicios | Taller de Comunicación | "
               "Álgebra | Contabilidad | Antropología",
            2: "Gestión de Servicios | Salud Ocupacional | Inglés I | Taller de Herramientas Informáticas | Cálculo | "
               "Contabilidad de Costos | Teología I",
            3: "Dirección de Personas | Introducción al Marketing | Inglés II | Estadística I | Economía I | Teología II",
            4: "Creación de Negocios I | Taller de Trabajo en Equipo II | Introducción a la Gestión de Operaciones | Estadística II | "
               "Economía II",
            5: "Gestión de Operaciones de Servicio I | Comportamiento Organizacional | Investigación de Mercados | Diseño de Espacios | "
               "Finanzas | Ética",
            6: "Administración Estratégica | Gestión de Operaciones de Servicio II | Desarrollo Organizacional y Gestión del Cambio | "
               "Comportamiento del Consumidor",
            7: "Innovación y Emprendimiento | Habilidades Directivas | Marketing Estratégico | Diseño de Experiencia de Servicios | "
               "Tecnología en los Servicios | Evaluación de Proyectos | Teología III",
            8: "Creación de Negocios II | Derecho Laboral | Ética Profesional | Administración de Instalaciones"}),
    ("34", "LICENCIATURA EN LITERATURA", "grado"): (
        BASE + "documentos-area-humanidades/documentos-literatura/malla-literatura-uandes.pdf", {
            1: "Literatura Griega Antigua I | Metodología de la Investigación | Introducción a la Literatura | "
               "Historia de la Cultura Occidental | Gramática I | Lingüística General | Teología I",
            2: "Literatura Griega Antigua II | Literatura Latina | Estética I | Gramática II | Antropología",
            3: "Literatura Universal Medieval | Literatura Española Medieval | Monográfico Dante | Estética II | Latín I | "
               "Lingüística Histórica | Ética",
            4: "Literatura Universal de los Siglos XVII y XVIII | Literatura Española del Siglo de Oro I | Monográfico Shakespeare | "
               "Teoría Literaria I | Latín II",
            5: "Literatura Española del Siglo de Oro II | Literatura Hispanoamericana y Chilena Colonial | Monográfico Cervantes | "
               "Teoría Literaria II | Teología Profundizada",
            6: "Literatura Romántica Universal | Literatura Española de los Siglos XIX y XX | Literatura Hispanoamericana del Siglo XIX | "
               "Semántica",
            7: "Poesía Universal del Siglo XIX | Narrativa Universal del Siglo XIX | Teatro Universal de los Siglos XIX y XX | "
               "Narrativa Chilena | Lengua y Cultura Mapuche | Lingüística del texto",
            8: "Poesía Universal del Siglo XX | Narrativa Universal del Siglo XX | Literatura Hispanoamericana del Siglo XX | "
               "Poesía Chilena | Seminario de Investigación"}),
    ("34", "BACHILLERATO EN DERECHO", "pregrado"): (BACH + "bachillerato-de-derecho/bachillerato_derecho.pdf", {
        1: "Lógica y Argumentación Jurídica | Introducción al Derecho I | Introducción a la Economía I | Comunicación Escrita I | "
           "Pensamiento Crítico I | Introducción a la Filosofía | Historia de Occidente | Comunicación Oral",
        2: "Derecho Natural I | Introducción al Derecho II | Introducción a la Economía II | Comunicación Escrita II | "
           "Pensamiento Crítico II | Literatura | Historia de Roma | Taller de vocación y servicio"}),
    ("34", "BACHILLERATO EN INGENIERIA CIVIL", "pregrado"): (
        BACH + "bachillerato-de-ingenieria-civil/bachillerato_ingenieria-civil.pdf", {
            1: "Fundamentos de Álgebra | Taller de Proyectos de Ingeniería | Introducción a la Física | Comunicación Escrita I | "
               "Pensamiento Crítico I | Antropología | Historia de Occidente",
            2: "Fundamentos de Cálculo | Taller de Computación para Ingeniería | Fundamentos de Química | Comunicación Escrita II | "
               "Pensamiento Crítico II | Comunicación Oral | Historia de la Ciencia | Taller de vocación y servicio"}),
    ("34", "BACHILLERATO EN INGENIERIA COMERCIAL", "pregrado"): (
        BACH + "bachillerato-de-ingenieria-comerial/bachillerato_ingenieria_comercial.pdf", {
            1: "Precálculo | Introducción a la Economía I | Propósito y Marca Personal | Comunicación Escrita I | Pensamiento Crítico I | "
               "Antropología y Economía | Comunicación Oral",
            2: "Cálculo | Introducción a la Economía II | Taller de Vocación y Servicio | Comunicación Escrita II | "
               "Pensamiento Crítico II | Management | Programación con Inteligencia Artificial"}),
    ("34", "BACHILLERATO EN MEDICINA", "pregrado"): (BACH + "bachillerato-de-medicina/bachillerato-de-medicina.pdf", {
        1: "Introducción a la Biología | Introducción a la Química | Introducción a la Matemática | Comunicación Oral | "
           "Comunicación Escrita I | Pensamiento Crítico I | Antropología | Historia de Occidente",
        2: "Introducción a la Neurobiología | Afectividad y Sexualidad | Introducción a la Bioquímica | Fundamentos de Morfología | "
           "Comunicación Escrita II | Pensamiento Crítico II | Taller de Vocación y Servicio | Historia de la Ciencia"}),
    ("34", "BACHILLERATO EN ODONTOLOGIA", "pregrado"): (BACH + "bachillerato-de-odontologia/bachillerato_odontologia.pdf", {
        1: "Preclínico y Simulación en Odontología | Bases Matemáticas I | Introducción a las Ciencias Biomédicas | "
           "Comunicación Escrita I | Pensamiento Crítico I | Antropología | Historia de Occidente | Taller de vocación y servicio",
        2: "Prevención Clínica en Odontología | Bases Matemáticas II | Ciencias Biomédicas | Comunicación Escrita II | "
           "Pensamiento Crítico II | Psicología y Comunicación en Odontología | Historia de la Ciencia | Comunicación Oral"}),
    ("34", "BACHILLERATO EN PSICOLOGIA", "pregrado"): (BACH + "bachillerato-de-psicologia/bachillerato_psicologia.pdf", {
        1: "Historia de la Psicología | Introducción a la Filosofía | Psicología del Desarrollo Infantil I | Taller de vocación y servicio | "
           "Comunicación Escrita I | Pensamiento Crítico I | Historia del Occidente | Antropología I",
        2: "Introducción a la Neurobiología | Psicología Social | Psicología del Desarrollo Infantil II | Comunicación Oral | "
           "Comunicación Escrita II | Pensamiento Crítico II | Apreciación del Arte | Antropología II"}),
    ("70", "INGENIERIA COMERCIAL", "grado"): ("https://admisionfen.cl/wp-content/uploads/2026/12/malla_ic_le2027.pdf", {
        1: "Introducción a la Economía | Gestión y Empresas | Comunicación | Programación para Analítica de Datos | Métodos Matemáticos I",
        2: "Introducción a la Microeconomía | Gestión de Personas | Contabilidad | Tecnología y Sistemas de Información | "
           "Métodos Matemáticos II | Inglés I",
        3: "Introducción a la Macroeconomía | Marketing | Introducción al Pensamiento Económico y Político | Estadística I | "
           "Métodos Matemáticos III | Inglés II",
        4: "Economía Aplicada | Finanzas | Razonamiento Basado en Datos | Estadística II | Métodos Matemáticos IV | Inglés III",
        5: "Métodos Cuantitativos I | Historia Económica | Macroeconomía I | Microeconomía I | Inglés IV | Comunicación II",
        6: "Métodos Cuantitativos II | Taller de Política Pública | Macroeconomía II | Microeconomía II",
        7: "Taller Práctico Profesional/Social I | Taller Práctico Profesional/Social II | Macroeconomía III | Microeconomía III",
        8: "Macroeconomía IV | Microeconomía IV"}),
}
# Enfermería and Obstetricia share their year
PLANES |= {("34", programa, "pregrado"): (BACH + archivo, {
    1: "Introducción a la Biología | Química | Taller de Vocación y Servicio | Bases Matemáticas | Comunicación Escrita I | "
       "Pensamiento Crítico I | Historia de Occidente | Antropología",
    2: "Introducción a la Fisiología | Bioquímica | Primeros Auxilios | Microbiología y Parasitología | Comunicación Escrita II | "
       "Pensamiento Crítico II | Comunicación Oral"}) for programa, archivo in (
    ("BACHILLERATO EN ENFERMERIA", "bachillerato-de-enfermeria/bachillerato_enfermeria.pdf"),
    ("BACHILLERATO DE OBSTETRICIA Y PUERICULTURA", "bachillerato-de-obstetricia/bachillerato_obstetricia.pdf"))}


def filas() -> list[list]:
    return [["CHL", codigo, programa, nivel, (n + 1) // 2, f"semestre {n}", materia.strip(), url]
            for (codigo, programa, nivel), (url, semestres) in PLANES.items() for n, materias in semestres.items()
            for materia in materias.split(" | ")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(COLUMNAS)
        w.writerows(filas())
    print(f"{len(filas())} materias, {len(PLANES)} carreras")


if __name__ == "__main__":
    main()
