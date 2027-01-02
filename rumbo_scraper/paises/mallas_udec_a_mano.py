"""Plans of studies of twelve careers of the Universidad de Concepción (Chile, 87) copied by hand from the grid of each career page.

`mallas_udec` discards these grids: notes under the boxes, menciones, boxes of odd sizes or names that come out letter by letter.
Not here: electives and complementary slots, practices, internships, thesis. A career that splits into menciones has only what is
common to all of them (Antropología, Arquitectura, Artes Visuales, Ciencias Físicas, Ingeniería Civil Matemática).

    python -m rumbo_scraper.paises.mallas_udec_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://admision.udec.cl/wp-content/uploads/"
PLANES = [  # (programme, address, a list of subjects per semester)
    ("DERECHO", "2025/09/Derecho.pdf", [
        "Instituciones Políticas|Economía y Contabilidad|Introducción al Derecho I|Derecho Romano I",
        "Fundamentos del Derecho Internacional Público|Persona y Acto Jurídico|Fundamentos del Derecho Procesal|"
        "Introducción al Derecho II|Derecho Romano II|Historia Constitucional de Chile",
        "Fundamentos de Derecho Constitucional I|Derechos Reales|Derecho Procesal Orgánico|Régimen Económico|"
        "Teoría General del Derecho del Trabajo|Historia del Derecho",
        "Fundamentos de Derecho Constitucional II|Teoría General de las Obligaciones|Normas Comunes a Todo Procedimiento|"
        "Introducción al Derecho Penal|Contrato de Trabajo|Expresión Jurídica I",
        "Teoría General de los Derechos Fundamentales|Responsabilidad Civil y Prueba|Procedimientos Declarativos Comunes|"
        "Teoría del Delito|Derecho Colectivo del Trabajo|Negocios Jurídicos Mercantiles",
        "Derecho Administrativo I|Contratos Civiles|Medios de Impugnación|"
        "Iter Crimen, Participación Criminal y Determinación de la Sanción Penal|Derecho Procesal del Trabajo|Derecho Societario",
        "Derecho Administrativo II|Derecho de Familia|Ejecución y Procedimientos Especiales|"
        "Delitos Contra la Vida, la Integridad Corporal y la Libertad|Seguridad Social|Títulos de Crédito",
        "Derecho Tributario I|Derecho Sucesorio|Proceso Penal|Delitos Contra la Propiedad|Expresión Jurídica II|Derecho Concursal",
        "Derecho Tributario II|Derecho Internacional Privado y Comparado|Litigación|Derecho Ambiental|Investigación Jurídica|"
        "Derecho Urbano",
        "Resolución Alternativa de Conflictos|Filosofía del Derecho"]),
    ("EDUCACION PARVULARIA", "2020/09/Malla-Educacion-Parvularia.pdf", [
        "Educación, Sociedad y Desarrollo Humano|Alfabetización Académica en Pedagogía|Formación de Personal y Social de los Párvulos|"
        "Salud Materno Infantil y Primeros Auxilios",
        "La Profesión Docente|Tecnologías de la Información en el Aula|Psicomotricidad, Juego y su Didáctica en Ed. Parvularia|"
        "Sociedad, Familia y Comunidad",
        "Inclusión y Exclusión Social en Educación|Expresión Artístico Musical y su Didáctica en Ed. Parvularia|"
        "Bases Teóricas para el Pensamiento Lógico Matemático|Neurociencias y Estimulación Temprana",
        "Psicología Educativa|Artes Plásticas y Visuales y su Didáctica en Ed. Parvularia|"
        "El Aprendizaje Matemático de los Párvulos y su Didáctica I",
        "Teorías y Diseños Curriculares|Análisis Organizacional y Liderazgo Educativo|Literatura Infantil y su Didáctica|"
        "El Aprendizaje Matemático de los Párvulos y su Didáctica II",
        "Evaluación para el Aprendizaje|Ética Pedagógica para Docentes|Ciencias Naturales y su Didáctica en Ed. Parvularia|"
        "Psicolingüística",
        "Fundamentos y Principios Didácticos de la Ed. Parvularia|Orientación Educacional|Evaluación para el Niño y Niña de 0 a 6 Años|"
        "Lenguaje Oral y Escrito y su Didáctica en Ed. Parvularia I",
        "Métodos de la Investigación Educacional|Diseño e Implementación Didáctica en Ed. Parvularia|"
        "Ciencias Sociales y su Didáctica en Ed. Parvularia|Lenguaje Oral y Escrito y su Didáctica en Ed. Parvularia II"]),
    ("KINESIOLOGIA", "2025/05/Kinesiologia.pdf", [
        "Anatomía Humana I|Habilidades para la Vida Universitaria|Matemática Básica y Cálculo|Química General y Orgánica|"
        "Inglés Comunicativo I Nivel Principiante|Socioantropología",
        "Biología Celular y Molecular|Anatomía Humana II|Introducción a la Kinesiología|Física General|"
        "Inglés Comunicativo II Nivel Elemental",
        "Fisiología General|Neurociencia|Salud Pública|Análisis de Movimiento Humano|Fundamentos de la Evaluación Kinesiológica",
        "Infecciones Asociadas a la Atención de Salud y Primeros Auxilios|Fisiopatología|Administración y Gestión en Salud|"
        "Bioética Clínica|Biomecánica y Control Motor|Técnicas Kinésicas de Evaluación",
        "Evaluación Kinesiológica Integral y Razonamiento Clínico|Fisiología del Ejercicio|Kinesiología del Curso de Vida I|"
        "Neurología Niños y Adultos|Ortopedia y Traumatología|Patología Médico-Quirúrgica",
        "Farmacología Aplicada a la Kinesiología|Fisiología Clínica del Ejercicio|Geriatría y Gerontología|"
        "Kinesiología del Curso de Vida II|Metodología de la Investigación I|Técnicas Kinesiológicas de Tratamiento",
        "Agentes Electrofísicos y Tecnológicos en Rehabilitación|Ejercicio Terapéutico Aplicado|Kinesiología Cardiorrespiratoria I|"
        "Kinesiología Musculoesquelética I|Metodología de la Investigación II|Neurokinesiología I",
        "Atención Primaria y Salud Familiar|Especialidades en Kinesiología|Kinesiología Cardiorrespiratoria II|"
        "Kinesiología Musculoesquelética II|Neurokinesiología II|Seminario de Investigación"]),
    ("MEDICINA", "2020/09/Malla-Medicina.pdf", [
        "Química General y Orgánica Básica|Biología Celular|Introducción a la Práctica Médica|Anatomía Integrada|"
        "Autocuidado y Desarrollo para el Rol Profesional",
        "Bioquímica y Biología Molecular|Histología Humana|Salud Pública y Promoción de la Salud",
        "Fisiología I|Embriología Humana|Bioética I: Relación Clínica|Herramientas Básicas para la Investigación|Microbiología|"
        "Inglés comunicativo 1 Nivel Básico",
        "Fisiología II|Inmunología|Investigación en Salud|Desarrollo Biopsicosocial y Salud Mental|Inglés comunicativo 2 Nivel Básico Alto",
        "Fisiopatología Medicina|Farmacología|Semiología|Patología General|Inglés comunicativo 3 Nivel Preintermedio",
        "Medicina Interna I|Anatomía Patológica|Taller de Integración Biomédica|Prevención Clínica y Salud Familiar",
        "Medicina Interna II|Geriatría y Gerontología|Epidemiología",
        "Administración en Salud|Patología Quirúrgica|Bioética II: Problemas Bioéticos al Final y al Inicio de la Vida",
        "Especialidades Médicas|Integrado de Obstetricia y Ginecología|Integrado de Pediatría|Integrado de Salud Mental"]),
    ("INGENIERIA ESTADISTICA", "2026/01/Ingenieria-Estadistica.pdf", [
        "Álgebra|Cálculo|Análisis Exploratorio de Datos I|Introducción a la Ingeniería Estadística",
        "Álgebra Lineal|Cálculo Diferencial e Integral|Análisis Exploratorio de Datos II|Habilidades Comunicativas en Ciencia de Datos",
        "Cálculo III|Probabilidades I|Lenguaje de Programación para Estadísticos|Inglés Comunicativo 1 Nivel Principiante|"
        "Escritura Académica y Profesional en Ciencia de Datos",
        "Inferencia Estadística I|Probabilidades II|Gestión y Arquitectura de Bases de Datos|Inglés Comunicativo 2 Nivel Elemental|"
        "Investigación de Operaciones",
        "Inferencia Estadística II|Muestreo y Encuestas|Gestión y Control Estadístico de la Calidad|Inglés Comunicativo 3 Nivel Básico|"
        "Storytelling con Datos",
        "Modelos Lineales|Métodos de Simulación y Optimización en Estadística|Métodos no Paramétricos|Ciencia de Datos I",
        "Modelos Lineales Generalizados|Series de Tiempo|Diseño de Experimentos|Ciencia de Datos II",
        "Proyecto Integrador en Ciencia de Datos Aplicada|Estadística Espacial|Econometría|Análisis Bayesiano|"
        "Análisis de Datos Multivariados",
        "Taller de Consultoría Estadística|Comunicación Profesional"]),
    ("INGENIERIA CIVIL MATEMATICA", "2025/05/Ingenieria-C-Matematica.pdf", [
        "Taller I de Razonamiento Matemático|Física I|Álgebra I|Cálculo I|Química General I",
        "Introducción a la Innovación en Ingeniería|Física II|Álgebra II|Cálculo II|Química General II",
        "Programación|Cálculo III|Álgebra III|Ecuaciones Diferenciales I: Ecuaciones Diferenciales Ordinarias|"
        "Inglés Comunicativo 1 Nivel Básico",
        "Cálculo IV|Análisis Numérico I|Taller II de Razonamiento Matemático|Ecuaciones Diferenciales II|"
        "Inglés Comunicativo 2 Nivel Básico Alto",
        "Termodinámica|Probabilidades|Análisis Real I: Espacios Métricos|Optimización I: Optimización Lineal|"
        "Inglés Comunicativo 3 Nivel Preintermedio",
        "Electromagnetismo Ingen|Inferencia Estadística y Regresión|Análisis Real II: Medida e Integración|Estructuras Discretas|"
        "Análisis Numérico II",
        "Análisis Funcional|Procesos Estocásticos|Algoritmos Discretos|Economía",
        "Análisis Numérico III|Modelos Lineales|Optimización II: Optimización no Lineal|Introducción a la Mecánica del Medio Continuo|"
        "Mecánica de Fluidos",
        "Taller Innovación en Ingeniería Matemática|Introducción a la Sustentabilidad en Ingeniería|Formulación y Evaluación de Proyectos",
        "Taller Modelación de Procesos Industriales"]),
    ("ANTROPOLOGIA", "2026/07/Antropologia.pdf", [
        "Antropología Física|Antropología Sociocultural|Arqueología General|Fundamentos de la Investigación Científica|"
        "Redacción y Análisis de Textos|Inglés Funcional I",
        "Evolución Humana|Teorías Sociológicas|Prehistoria de América|Metodología I: Metodología de las Cs. Sociales|Etnografía I|"
        "Inglés Funcional II",
        "Crecimiento y Desarrollo Humano|Teoría Antropológica I|Prehistoria de Chile|Metodología II: Metodología Cualitativa|Etnología|"
        "Etnohistoria",
        "Antropología del Cuerpo|Teoría Antropológica II|Historia Social de Chile|Metodología III: Metodología Cuantitativa|"
        "Etnografía II: Trabajo de Campo y Análisis Etnográfico|Antropología Lingüística",
        "Antropología del Género|Derechos Humanos|Interculturalidad y Patrimonio",
        "Metodología IV: Formulación y Evaluación de Proyectos|Antropología Ecológica"]),
    ("ARTES VISUALES", "2025/10/Artes-Visuales.pdf", [
        "Taller de Iniciación al Dibujo|Taller de Iniciación en Color|Taller de Iniciación en Volumen|Introducción a la Teoría del Arte|"
        "Español Académico para Humanidades",
        "Taller de Croquis|Taller de Color|Taller de Volumen|Taller de Procesamiento Digital de la Imagen|"
        "Introducción a la Historia del Arte|Nociones Proyectuales",
        "Taller de Ejercicios de Aplicación|Teorías del Análisis Visual|Arte Moderno|Arte Chileno y Latinoamericano|Recursos Proyectuales",
        "Taller de Proyectos de Aplicación|Arte Contemporáneo|Arte Chileno Contemporáneo",
        "Taller de Producción Visual 1|Teoría de la Producción Visual|Metodología de la Investigación",
        "Taller de Producción Visual 2|Seminario de Teoría 1|Museología y Mediación",
        "Taller de Grado 1|Seminario de Teoría 2",
        "Taller de Grado 2|Discurso Escrito de la Producción Artístico-visual|Bases para la Gestión Cultural|"
        "Comunicación y Circulación del Arte"]),
    ("CIENCIAS FISICAS", "2025/05/Ciencias-Fisicas.pdf", [
        "Física Computacional I|Mecánica I|Álgebra I|Cálculo I",
        "Laboratorio de Mecánica I|Mecánica II|Álgebra II|Cálculo II",
        "Física Ondulatoria|Laboratorio de Mecánica II|Ecuaciones Diferenciales Ordinarias|Cálculo III",
        "Electromagnetismo|Física Computacional II|Termodinámica|Tópicos en Física I",
        "Física Matemática I|Laboratorio de Óptica y Termodinámica|Óptica|Teoría de Circuitos",
        "Física Matemática II|Laboratorio de Electromagnetismo y Circuitos|Laboratorio de Instrumentación|Mecánica Clásica I|"
        "Filosofía de las Ciencias",
        "Electrodinámica I|Física Computacional III|Laboratorio de Física Contemporánea|Mecánica Cuántica I|Mecánica de Fluidos",
        "Física del Estado Sólido|Física Estadística I|Laboratorio de Investigación|Tópicos en Física II"]),
    ("QUIMICO ANALISTA", "2020/09/Malla-Quimico-Analista.pdf", [
        "Química General I|Técnicas Básicas de Laboratorio Químico|Matemáticas I|Física I (Mecánica y Calor)|Técnicas de la Comunicación",
        "Química General II|Orientación Profesional y Responsabilidad Social|Matemáticas II|"
        "Física II (Electricidad, Magnetismo y Óptica)|Inglés Funcional I",
        "Química Inorgánica|Química Orgánica I|Físico Química|Inglés Funcional II",
        "Química Analítica I|Química Orgánica II|Físico Química Experimental|Manejo Seguro de Sustancias Peligrosas",
        "Química Analítica II|Química Industrial|Estadística y Quimiometría|Microorganismos y Ambiente",
        "Análisis Instrumental I|Validación de Métodos Analíticos|Análisis de Materiales Poliméricos|"
        "Aseguramiento de la Calidad en Laboratorios Químicos",
        "Análisis Instrumental II|Análisis de Minerales|Análisis Químico Ambiental|Gestión de Laboratorio",
        "Análisis Orgánico|Liderazgo y Competencias Emprendedoras"]),
    ("TEATRO", "2020/09/Malla-Teatro-2.pdf", [
        "Prácticas de Actuación I|Cuerpo y Movimiento I|Visualidad y Espacio I|Voz y Sonido I|Teoría de las Artes Escénicas|"
        "Teatro Clásico y Moderno",
        "Prácticas de Actuación II|Cuerpo y Movimiento II|Visualidad y Espacio II|Voz y Sonido II|"
        "Teoría de las Artes Escénicas en Latinoamérica|Teatro Contemporáneo",
        "Prácticas de Actuación III|Cuerpo y Movimiento III|Visualidad y Espacio III|Voz y Sonido III|Semiología del Espectáculo|"
        "Teatro Latinoamericano",
        "Proyecto Integral de Actuación|Laboratorio: Visualidad y Multimedia|Laboratorio: Sonoridad y Multimedia|"
        "Laboratorio de Fundamentos Teóricos|Teatro chileno",
        "Prácticas de Interpretación I|Diseño Integral I|Métodos Escénicos del Teatro Latinoamericano|Pedagogía Teatral I",
        "Prácticas de Interpretación II|Diseño Integral II|Métodos Escénicos del Teatro chileno|Pedagogía Teatral II",
        "Prácticas de Interpretación III|Diseño Integral III|Dramaturgia|Mediación Escénica y Comunidad I|Producción y Gestión I",
        "Proyecto Integral de Interpretación|Laboratorio Escénico de Raíz Indígena|Mediación Escénica y Comunidad II|"
        "Producción y Gestión II",
        "Taller de Arte|Producción y Gestión Profesional"]),
    ("ARQUITECTURA", "2020/09/Malla-Arquitectura.pdf", [
        "Arquitectura Contemporánea|Análisis de Proyecto|Expresión Arquitectónica I|Arquitectura y Estructuras|Orientación Profesional|"
        "Comunicación",
        "Arquitectura en Chile|Introducción al Proyecto|Expresión Arquitectónica II|Arquitectura y Medio Ambiente|Matemática Aplicada|Tic´s",
        "Conceptos Básicos de Ciudad|Proyecto 1 Hombre, Arquitectura y Ciudad|Expresión Arquitectónica III|Arquitectura y Energías|"
        "Inglés I|Física de los Materiales",
        "Ciudad y Territorio|Proyecto 2 Hombre, Arquitectura y Territorio|Sistemas I: La Estructura|"
        "Principios de Administración y Contratos|Inglés II",
        "Teoría de la Arquitectura|Proyecto 3 Arquitectura, Barrio y Espacio Público|Sistemas II: La Envolvente|Conceptos Estructurales I|"
        "Legislación y Normativas",
        "Teoría del Urbanismo|Proyecto 4 Arquitectura, Ciudad y Sistemas|Sistemas III: Instalaciones|Conceptos Estructurales II|"
        "Gestión de Proyectos",
        "Metodologías de la Investigación|Proyecto 5 Arquitectura y Estándares Ambientales I|Proyecto Constructivo I: la Estructura|"
        "Materiales, Cálculos y Costos",
        "Seminario de Investigación|Proyecto 6 Arquitectura y Estándares Ambientales II|Proyecto Constructivo II: la Envolvente"]),
]
VARIOS_SEMESTRES = {
    ("MEDICINA", "Anatomía Integrada"): "semestres 1 y 2", ("TEATRO", "Taller de Arte"): "semestres 9 y 10",
    ("TEATRO", "Producción y Gestión Profesional"): "semestres 9 y 10", ("MEDICINA", "Especialidades Médicas"): "semestres 9 y 10",
    ("MEDICINA", "Integrado de Obstetricia y Ginecología"): "semestres 9 y 10", ("MEDICINA", "Integrado de Pediatría"): "semestres 9 y 10",
    ("MEDICINA", "Integrado de Salud Mental"): "semestres 9 y 10"}


def filas() -> list[list]:
    return [["CHL", "87", programa, "grado", (n + 1) // 2, VARIOS_SEMESTRES.get((programa, materia), f"semestre {n}"), materia, BASE + url]
            for programa, url, semestres in PLANES for n, materias in enumerate(semestres, 1) for materia in materias.split("|")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
