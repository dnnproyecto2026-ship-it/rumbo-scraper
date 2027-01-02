"""Dos mallas de las carreras a distancia de la UTP (Perú), transcritas de sus afiches en PDF.

Las demás carreras las lee ``mallas_peru`` de la página. Quedan afuera los electivos.

    python -m rumbo_scraper.paises.mallas_utp_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from . import planes

CODIGO = "65"
MALLAS = {
    "Administración y Recursos Humanos": ("https://www.utp.edu.pe/sites/default/files/mallas/MALLA_Administracion-de-Recursos-y%20Humanos.pdf", """
Fundamentos de Contabilidad y Finanzas; Introducción a la Vida Universitaria; Matemática para los Negocios 1; Introducción a la Administración; Comprensión y Redacción de Textos 1; Problemas y Desafíos en el Perú Actual
Derecho Empresarial; Gestión General; Contabilidad Financiera; Matemática para los Negocios 2; Comprensión y Redacción de Textos 2; Inglés 1
Estadística Aplicada para los Negocios; Informática para los Negocios; Contabilidad Gerencial y de Costos; Individuo y Medio Ambiente; Inglés 2
Diseño Organizacional y Procesos; Fundamentos de Marketing; Microeconomía y Macroeconomía; Ciudadanía y Reflexión Ética; Finanzas Aplicadas; Inglés 3
Investigación Operativa; Reclutamiento de Personal; Investigación Académica; Curso Integrador en Administración y Negocios; Inglés 4
Negocios Digitales; Gestión por Competencias; Comportamiento Organizacional; Derecho Individual del Trabajo; Seguridad y Salud en el Trabajo; Psicología del Individuo
Bienestar y Clima Laboral; Derecho Colectivo del Trabajo; Cultura Organizacional y enfoques modernos para su gestión; Aprendizaje Individual y Organizacional; Bases Biológicas del Comportamiento Humano
Curso Integrador en Administración de Recursos Humanos; Gestión de la Capacitación; Taller de Medición de Clima y Cultura; Administración de Nóminas; Evaluación Psicológica para Procesos de Selección; Formación para la Empleabilidad
Formación para la Investigación - Administración y Negocios; Gestión del Desempeño; Comunicación Interna y Endomarketing; Gestión de las Compensaciones, Beneficios e Incentivos; Selección y Contratación de Personal
Ética Profesional y Responsabilidad Social; Gestión del Desarrollo y Planes de Sucesión; Dirección Estratégica del Factor Humano; Gerencia del Reclutamiento y Selección; Taller de Investigación - Administración de Recursos Humanos"""),
    "Comunicación Corporativa": ("https://www.utp.edu.pe/sites/default/files/mallas/MALLA_Comunicacion_Corporativa_2.pdf", """
Comprensión y Redacción de Textos 1; Principios de la Comunicación Visual; Fundamentos de la Comunicación Audiovisual; Inglés 1; Introducción a la Vida Universitaria (IVU); Fundamentos de la Comunicación Social
Comprensión y Redacción de Textos 2; Comunicación Empresarial; Historia de las Artes Visuales; Inglés 2; Comunicación y Desarrollo; Principios del Marketing
Investigación Académica; Inglés 3; Digitalización 1; Teorías para el Cambio Social; Semiótica Visual; Publicidad
Ciudadanía y Reflexión Ética; Digitalización 2; Investigación y Metodologías Ágiles; Sociología; Inglés 4; Psicología del Consumidor
Comunicación para la Educación y Salud; IA + Data; Taller de Facilitación y Diálogo; Redacción; Individuo y Medio Ambiente; Problemas y Desafíos en el Perú Actual
Curso Integrador 1 - Comunicación Corporativa; Identidad Visual; Articulación de Actores y Comunicación Multisectorial; Relaciones Públicas; Datos, Audiencias y Mercados; Formación para la Empleabilidad
Taller de Relaciones Públicas; Comunicación Digital; Comunicación Interna; Branding; Comunicación Política e Incidencia Pública
Sostenibilidad y Responsabilidad Social; Estrategia y Planeamiento; Comunicación Externa; Diagnóstico de Comunicación Participativo
Curso Integrador 2 - Comunicación Corporativa; Negociación y Comunicación Intercultural; Formación para la Investigación - Comunicación Corporativa; Legislación de las Comunicaciones ON/OFF; Diseño y Estrategia de Proyectos de Comunicación
Infografía; Taller de Evaluación de Proyectos; Riesgo Reputacional y Gestión de Crisis; Taller de Comunicación Empresarial; Taller de Investigación - Comunicación Corporativa"""),
}


def filas() -> list[list]:
    return [["PER", CODIGO, programa, "grado", (ciclo + 1) // 2, f"ciclo {ciclo}", nombre.strip(), url]
            for programa, (url, texto) in MALLAS.items() for ciclo, linea in enumerate(texto.strip().split("\n"), 1) for nombre in linea.split(";")]


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        w.writerows(filas())


if __name__ == "__main__":
    main(sys.argv[1])
