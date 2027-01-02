"""Paraguay: Universidad Privada María Serrana, five careers read by eye from the grids behind the "MALLA CURRICULAR" button of each
career page (the "DESCARGAR RESUMEN" one of Administración places some subjects in other years and isn't used).

Left out: the electives' slots, the thesis protocol, seminars and extension. The Contabilidad grid prints "Tributación de Empresas I"
in both halves of the 4th year: it goes once. Psicología isn't here: the registry's career is "Psicología Clínica".

    python -m rumbo_scraper.paises.mallas_serrana_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises import planes

BASE = "https://serrana.edu.py/wp-content/uploads/2026/02/"
# First year and most of the second are common to the three business careers.
PROCESOS = "Procesos y Fundamentos de Gestión de Empresas"
TICS = "Tecnología de la Información y Comunicación (TICs)"
SEGUNDO = ("Matemática Aplicada II; Administración de Recursos Humanos; Derecho Tributario; Informática Aplicada a la Empresa; "
           "Ética en los Negocios; Derecho Laboral - Empresas; Estadística Descriptiva e Inferencial; Inglés para Negocios; "
           "Relaciones Públicas y Marketing; ")
PRIMERO = (f"Metodología de la Investigación; Comunicación Oral y Escrita; Introducción a la Contabilidad; {PROCESOS} I; "
           f"Derecho Civil y Comercial; Matemática Aplicada I; {PROCESOS} II; Microeconomía; Macroeconomía; {TICS}")

# programme: (file, {year: subjects})
ANUALES = {
    "Ingeniería Comercial": ("MALLA_academica-Ing_Comercial.pdf", {
        1: PRIMERO,
        2: SEGUNDO + "Sociología Empresarial",
        3: "Técnicas de Ventas; Contabilidad Aplicada; Gestión Bancaria; Contabilidad Financiera I; Organización y Métodos; "
           "Contabilidad de Costos I; Elaboración y Evaluación de Proyectos; Investigación de Mercado; Administración Pública; "
           "Análisis de Estados Contables",
        4: "Ley de Quiebras; Finanzas Corporativas; Administración y Planificación Financiera; Administración Gerencial; "
           "Contabilidad de Gestión I; Tributación de Empresas I; Geografía Económica; Administración de la Producción; "
           "Control de Gestión; Auditoría Interna",
        5: "Gerencia de Ventas; Gerencia de Marketing; Distribución Comercial; Política de Precios; Plan de Medios; "
           "Planificación Estratégica; Plan de Marketing; Publicidad; Redes Sociales y Mercadotecnia; Sistema de Información Gerencial"}),
    "Licenciatura en Administración de Empresas": ("MALLA_academica-Lic_Administracion.pdf", {
        1: PRIMERO,
        2: SEGUNDO + "Contabilidad Aplicada",
        3: "Cálculo y Geometría Analítica; Contabilidad de Costos I; Gestión Bancaria; Contabilidad Financiera I; "
           "Administración Pública; Sociología Empresarial; Elaboración y Evaluación de Proyectos; Investigación de Mercados; "
           "Organización y Métodos; Análisis de Estados Contables",
        4: "Ley de Quiebras; Tributación de Empresas I; Administración y Planificación Financiera; Administración Gerencial; "
           "Contabilidad de Gestión; Finanzas Corporativas; Geografía Económica; Administración de la Producción; "
           "Control de Gestión; Auditoría Interna"}),
    "Licenciatura en Ciencias Contables y Auditoria": ("MALLA_academica-Lic_Contabilidad.pdf", {
        1: PRIMERO,
        2: SEGUNDO + "Contabilidad Aplicada",
        3: "Cálculo y Geometría Analítica; Contabilidad de Costos I; Gestión Bancaria; Contabilidad Financiera I; "
           "Gabinete Contable II; Organización y Métodos; Sociología Empresarial I; Gabinete Contable I; Contabilidad de Costos II; "
           "Análisis de Estados Contables",
        4: "Ley de Quiebras; Contabilidad Financiera Intermedia II; Administración y Planificación Financiera; "
           "Tributación de Empresas I; Contabilidad de Gestión I; Control Interno Contable; Contabilidad de Gestión II; "
           "Contabilidad Financiera Avanzada III; Auditoría Interna"}),
    "Licenciatura en Análisis de Sistemas": ("malla-analisis-de-sistemas.pdf", {
        1: "Introducción a la Informática; Metodología de la Investigación; Comunicación Oral y Escrita; Álgebra I; Lógica Matemática; "
           "Geometría Plana; Geometría Analítica; Algoritmia; Álgebra II; Cálculo I",
        2: "Álgebra Lineal; Contabilidad Básica; Física I; Administración; Física II; Economía Industrial; Cálculo II; "
           "Ecuaciones Diferenciales; Estadística Aplicada; Teoría y Aplicaciones de la Informática",
        3: "Física III; Arquitectura de Hardware; Programación I; Sistemas Operativos I; Fundamentos Teóricos de la Informática I; "
           "Programación II; Sistemas Operativos II; Programación III; Fundamentos de la Informática II; Cálculo Numérico",
        4: "Diseño y Programación Web; Contabilidad de Costos Computarizados; Base de Datos I; Taller; Base de Datos II; "
           "Organización y Métodos; Análisis y Diseño de Sistemas; Inglés Técnico; Auditoría Informática; Sistemas Distribuidos"}),
}
SEMESTRALES = {
    "Licenciatura en Enfermería": ("MALLA-DE-PRACTICA-PROFESIONAL-Carrera-Enfermeria.pdf", {
        1: "Anatomía I; Fisiología; Biología; Introducción a la Vida Universitaria; Bases Epistemológicas de Enfermería",
        2: "Anatomía II; Microbiología y Parasitología; Bioquímica; Psicología General y Evolutiva; Tecnología en Enfermería",
        3: "Socio-Antropología; Farmacología General; Psicología Social; Salud Pública; Enfermería en Salud Familiar",
        4: "Nutrición y Dietoterapia; Farmacología Aplicada a la Enfermería; Metodología del Trabajo Intelectual; "
           "Enfermería en Salud Pública; Enfermería en Salud del Adulto y Adulto Mayor",
        5: "Comunicación Oral y Escrita; Enfermería en Desastres Naturales y Catástrofe; Enfermería en Salud del Niño y del Adolescente; "
           "Pediatría; Patología Médico Quirúrgico; Enfermería en Enfermedades Infecciosas y Trasmisibles",
        6: "Enfermería Médico Quirúrgico; Enfermería Neonatal y Pediátrica; Gineco-Obstétrica; Investigación en Enfermería I; "
           "Estadística; Salud Ambiental",
        7: "Bioestadística; Enfermería Gineco-Obstetricia; Enfermería en Salud Mental; Ética Profesional; "
           "Investigación en Enfermería II; Enfermería en Terapia Psicofísica y de Rehabilitación",
        8: "Bioética; Enfermería en Cuidados Intensivos; Enfermería en Urgencias y Emergencias; Didáctica General en Enfermería; Guaraní",
        9: "Administración y Gestión de Enfermería en Salud Pública; Administración y Gestión de Enfermería Hospitalaria; "
           "Legislación en Salud; Tecnología de la Información y Comunicación; Inglés"}),
}


def filas() -> list[list]:
    salida = []
    for grupo, semestral in ((ANUALES, False), (SEMESTRALES, True)):
        for programa, (archivo, tramos) in grupo.items():
            for n, materias in tramos.items():
                anio, periodo = ((n + 1) // 2, f"semestre {n}") if semestral else (n, "")
                salida += [["PRY", "universidad-maria-serrana", programa, "grado", anio, periodo, m, BASE + archivo]
                           for m in materias.split("; ")]
    return salida


def main(destino: str) -> None:
    datos = filas()
    with open(destino, "w", encoding="utf-8", newline="") as archivo:
        w = csv.writer(archivo, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        w.writerows(datos)
    print(len(datos), "materias")


if __name__ == "__main__":
    main(sys.argv[1])
