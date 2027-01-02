"""Plans of studies of six careers of the Universidad Adolfo Ibáñez (Chile, 23) copied by hand from the grids its page
admision/mallas-curriculares-y-folletos links; `mallas_uai` does not take them (bimesters, two titles, a common plan).

A career that ends in one of two titles or degrees has only what its two grids share: Comunicación Estratégica/Periodismo (the six
semesters of the licenciatura and the courses "comunes a ambos títulos") and Ingeniería Comercial + Sociología (Administración de
Empresas/Economía), where a subject that each grid puts in a different semester goes without year. Ingeniería Comercial, Plan Común is
what the grids mark so: semesters 1 to 3.
Not here: electives, "Disciplinar ..." and "Major ..." (slots), concentrations, "Taller de Lanzamiento", practice and titulación.

    python -m rumbo_scraper.paises.mallas_uai_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://uai.cdn7pm.net/documentos/"
CIVILIZACION, LITERATURA = ((1, 2), "Civilización Contemporánea"), ((3, 4), "Literatura y Humanidades")
# (programme, level, grid, a list of subjects per semester, those that last two semesters or, with None, have no fixed one)
PLANES = [
    ("COMUNICACION ESTRATEGICA PERIODISMO, DOBLE TITULO", "grado", "malla-comunicacion-estrategica-uai.pdf", [
        "Escritura Argumentativa|Comportamiento Humano, Emociones y Cognición|Ciencias de la Comunicación|Contenidos Creativos|Redacción|"
        "Industrias de la Comunicación y Poder|Deporte I",
        "Cambio y Procesos Sociales|Sociedad y Cultura Digital|Razonamiento con Datos|Media Lab: Narrativas Sonoras|"
        "Reporteo y Relatos Informativos|Comunicación Estratégica y Stakeholders|Deporte II",
        "Cambio y Procesos Políticos|Comportamiento Humano, Experiencia Digital|Métodos Cuantitativos en Comunicación|"
        "Media Lab: Narrativas Audiovisuales|Comunicaciones Integradas de Marketing|Deporte III",
        "Cambio y Procesos Globales|Comunicación Política y Entorno Digital|Métodos Cualitativos en Comunicación|"
        "Media Lab: Narrativas Escritas|Deporte IV",
        "Ciencias|Ética|Métodos y Análisis de Plataformas y Audiencias Digitales|Storytelling Transmedial|"
        "Principios de la Estrategia Corporativa|Deporte V",
        "Arte y Humanidades|Ética y Regulación: Desafíos Actuales y Futuros|Proyecto Aprendizaje de Servicio|"
        "Estrategia Digital y Redes Sociales|Liderazgo|Deporte VI",
        "Emprendimiento|Tendencias y Formatos Emergentes en Comunicación|Diseño de Experiencias de Comunicación",
        "Gestión de Proyectos en Ecosistemas Digitales|Gestión Integrada de Medios de Comunicación|Comunicación de Datos",
    ], [CIVILIZACION, LITERATURA]),
    ("DOBLE GRADO DERECHO INGENIERIA COMERCIAL", "grado", "malla-doble-grado-derecho-e-ing-comercial.pdf", [
        "Escritura Argumentativa|Razonamiento Cuantitativo I|Teoría del Derecho|Constitucional: El Estado|Historia del Derecho|"
        "Destrezas Forenses: Introducción a la Resolución de Casos|Deporte I",
        "Razonamiento Cuantitativo II|Management|Persona y Negocio Jurídico|Organización Judicial|Derecho Internacional Público|"
        "Taller de Expresión Oral I|Deporte II",
        "Matemáticas Avanzadas I|Introducción a la Microeconomía|Obligaciones|Derechos Constitucionales|Deporte III",
        "Matemáticas Avanzadas II|Introducción a la Macroeconomía|Personas y Organizaciones|Procesos y Procedimientos|Liderazgo|Deporte IV",
        "Ética|Estadísticas y Data Science|Marketing|Procesos Declarativos Civiles|Penal I|Contratos|Deporte V",
        "Arte y Humanidades|Ciencias|Econometría|Microeconomía|Taller de Emprendimiento Tecnológico|Contabilidad|"
        "Taller de Expresión Oral II|Deporte VI",
        "Organización Industrial|Taller de Introducción a los Negocios|Reales|Recursos y Procedimientos de Ejecución|Comercial I|Penal II",
        "Psicología Social|Managerial Economics|Finanzas|Taller de Derecho y Tecnología|Comercial II|Responsabilidad Civil|Derecho del Trabajo",
        "Sociedad, Cultura y Política|Análisis Macroeconómico Global|Estrategia|Familia|Derecho Administrativo|Ética Profesional|Procesal Penal",
        "Gestión de Operaciones|Sucesorio|Tributario|Comercial III|Régimen y Control del Estado",
        "Fundamentos Teóricos I|Fundamentos Teóricos II|Fundamentos Metodológicos I: Cuantitativo|Fundamentos Metodológicos II: Cualitativo|Teoría de la Organización|"
        "Comportamiento Organizacional|Performance Measure and Strategy|Business Analytics|Aprendizaje Experiencial",
    ], [CIVILIZACION, LITERATURA]),
    ("DOBLE TITULO INGENIERIA COMERCIAL SOCIOLOGIA", "grado",
     "malla-doble-titulo-ingeneria-comercial-sociologia-administracion-de-empresas.pdf", [
        "Perspectiva Sociológica|Seminario Interdisciplinar I|Desafiando Nuestras Intuiciones: Razonando a Partir de Datos|Management|"
        "Introducción a la Microeconomía|Deporte I",
        "Escritura Argumentativa|Historia y Sociedad|Descripción y Visualización de Datos|"
        "Taller de Emprendimiento Tecnológico y Sustentabilidad|Introducción a la Macroeconomía|Deporte II",
        "Teoría Social I: Grandes Preguntas de la Sociología|Matemáticas Avanzadas I|Introducción a los Métodos Cualitativos|"
        "Personas y Organizaciones|Taller de Expresión Oral I|Deporte III",
        "Teoría Social II: Grandes Preguntas de la Sociología|Matemáticas Avanzadas II|Razonamiento Cuantitativo con Datos II|Contabilidad|"
        "Liderazgo|Deporte IV",
        "Ética|Sociología y Administración|Estadísticas y Data Science|Programación|Finanzas|Deporte V",
        "Ciencias|Sociología Política|Sociología y Economía|Taller de Expresión Oral II|Deporte VI",
        "Arte y Humanidades|Negocios, Política y Sociedad|Seminario Interdisciplinar II|Encuestas: Teoría y Aplicaciones|"
        "Taller de Introducción a los Negocios",
        "Sociología y Cambio Tecnológico: Irrupción de la IA|Sociología de la Población|Fundamentos Matemáticos de la IA y Aplicaciones|"
        "Profundización en Métodos Cualitativos",
        "Estado y Políticas Públicas|Management en la Era de la IA",
        "Taller Práctico: Resolución de Problemas Basados en Evidencia|Teoría de la Organización",
        "Sociología de las Crisis|Seminario Interdisciplinar III|Fundamentos Teóricos I|Fundamentos Teóricos II",
    ], [CIVILIZACION, LITERATURA, (None, "Microeconomía"), (None, "Marketing"), (None, "Estrategia"), (None, "Inferencia Causal"),
        (None, "Derecho e Institucionalidad")]),
    ("INGENIERIA COMERCIAL, PLAN COMUN", "pregrado", "malla-licenciatura-administracion-de-empresas.pdf", [
        "Matemáticas Avanzadas I|Razonamiento Cuantitativo con Datos I|Introducción a la Microeconomía|Management|Deporte I",
        "Escritura Argumentativa|Matemáticas Avanzadas II|Razonamiento Cuantitativo con Datos II|Introducción a la Macroeconomía|"
        "Taller de Emprendimiento Tecnológico y Sostenibilidad|Deporte II",
        "Estadísticas & Data Science|Microeconomía|Taller de Introducción a los Negocios|Personas y Organizaciones|Deporte III",
    ], [CIVILIZACION, LITERATURA]),
    ("INGENIERIA EN NEGOCIOS Y TECNOLOGIA", "grado", "malla-pregrado-ingenieria-en-negocios-y-tecnologia.pdf", [
        "Escritura Argumentativa|Razonamiento Cuantitativo con Datos I|Álgebra Lineal y Optimización|Management|Business Economics|Deporte I",
        "Razonamiento Cuantitativo con Datos II|Introducción a las Tecnologías de Información|Personas y Organizaciones|Economía Global|Deporte II",
        "Estadística y Data Science|Programación en Python|Contabilidad|Innovación en Organizaciones|Taller de Expresión Oral I|Deporte III",
        "Introducción a la Inteligencia Artificial|Finanzas|Tecnología y Cambio Social|Managerial Economics|Taller de Expresión Oral II|Deporte IV",
        "Ética|Aplicaciones en Negocios I: Machine Learning|Tecnología en Operaciones y Negocios|Comunicaciones, Marketing y Relaciones|"
        "Economía Digital|Deporte V",
        "Ciencias|Arte y Humanidades|Aplicaciones en Negocios II: Análisis Predictivo|"
        "Taller de Emprendimiento Tecnológico y Sostenibilidad|Regulación y Gobierno Corporativo en la Era Digital|"
        "Innovación y Estrategia Digital en la Nueva Economía|Deporte VI",
        "Programación I (Python)|Programación II (R)|Sistemas de Bases de Datos I|Sistemas de Bases de Datos II|Liderazgo",
        "Análisis Descriptivo|Marketing Analytics|Machine Learning (Análisis Predictivo)|Introducción a Deep Learning|"
        "Manejo de Bases de Datos con Servidores Externos|Finanzas Computacionales|Estadística Computacional|Organización Industrial|"
        "Proyecto en Negocios I",
        "Analytics y E-Commerce|Deep Learning|Series de Tiempo|Estudios de Casos de Análisis de Datos|Proyecto en Negocios II",
    ], [CIVILIZACION, LITERATURA]),
    ("INTERNATIONAL MANAGEMENT", "grado", "malla-international-management-2025.pdf", [
        "Advanced Mathematical Analysis I|Analytical Reasoning with Data I|Principles of Microeconomics|Global Management|Oral Expression I|Deporte I",
        "Escritura Argumentativa|Advanced Mathematical Analysis II|Analytical Reasoning with Data II|Principles of Macroeconomics|"
        "International Business|Deporte II",
        "Statistics and Data Science|Microeconomics|International Law and Institutions|Talent and Organizations|Deporte III",
        "Accounting|Technological Entrepreneurship and Sustainability Workshop|Industrial Organization|Marketing|Oral Expression II|Deporte IV",
        "Ética|Econometrics|Introduction to doing Business Workshop|Managerial Economics|Finance|Liderazgo|Deporte V",
        "Ciencias|Arte y Humanidades|Operations Management|Introduction to Leadership: Skills and Practice|Global Macroeconomic Analysis|"
        "Strategy|Deporte VI",
        "Organization Theory|Organizational Behavior|Performance Measure and Strategy|Business Analytics",
        "International Business Strategy|Analytics and Complexity Modelling|Sustainability Strategy",
        "Global Marketing Strategy|Digital Transformation and Technology|International Project Management",
    ], [CIVILIZACION, LITERATURA]),
]


def filas() -> list[list]:
    salida = []
    for programa, nivel, malla, semestres, aparte in PLANES:
        base = ["CHL", "23", programa, nivel]
        for n, materias in enumerate(semestres, 1):
            salida += [[*base, (n + 1) // 2, f"semestre {n}", m, BASE + malla] for m in materias.split("|")]
        for cuando, materia in aparte:
            salida.append([*base, cuando[1] // 2 if cuando else "", f"semestres {cuando[0]} y {cuando[1]}" if cuando else "", materia, BASE + malla])
    return salida


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(COLUMNAS)
        w.writerows(filas())


if __name__ == "__main__":
    main()
