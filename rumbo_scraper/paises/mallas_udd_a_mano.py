"""Plans of studies of seventeen careers of the Universidad del Desarrollo (Chile, 45) that `mallas_udd` discards.

Read from the grid PDF each career page links and checked one by one against the image. `mallas_udd` leaves them out because the
last semesters hold only internships or a specialisation, or because the boxes are drawn another way. Not here: electives, minors
and majors to choose, practices, internships, thesis, induction ("Mi Primer Año", "Semana i"). Diseño (4 menciones), Tecnología
Médica (4 specialities) and Pedagogía Básica (2) have only what is common. Medicina publishes topics per ring, not subjects.

    python -m rumbo_scraper.paises.mallas_udd_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://www.udd.cl/mallas/"
PLANES = [  # (programme, level, file, the subjects of each semester)
    ("KINESIOLOGIA", "grado", "kinesiologia_scl.pdf", [
        "Biofísica|Anatomía I|Biología del Movimiento|Actividad Física y Deporte I|Bienestar y Estilo de Vida|"
        "Comunicación en Salud",
        "Biofísica Aplicada al Movimiento|Anatomía Funcional|Química y Metabolismo|Actividad Física y Deporte II|"
        "Pensamiento Científico y Evidencia en Salud|Alfabetización Científica",
        "Biomecánica y Fisiología Articular|Fisiología Humana|Farmacología Clínica|"
        "Semiología y Razonamiento Kinesiológico|Fundamentos del Entrenamiento Deportivo|"
        "Salud Pública y Determinantes Sociales",
        "Análisis Biomecánico del Movimiento|Control Motor y Neurociencias|Evaluación Kinesiológica|"
        "Psicología de la Salud|Profesionalismo y Ética en Salud|Global Health Communication|"
        "Seguridad y Calidad Asistencial",
        "Neurokinesiología Clínica|Fisiología del Ejercicio|Funcionalidad y Diagnóstico Kinesiológico|"
        "Kinesiología del Deporte|Health Promotion Physical Activity and Prevention|"
        "Transformación Digital e IA en Salud",
        "Kinesiología y Envejecimiento|Fisiología Clínica del Ejercicio|Intervención Musculoesquelética|"
        "Imagenología|Kinesiología en Oncología y Cuidados Paliativos|Investigación e Innovación Aplicada I",
        "Neurorrehabilitación I|Terapia Cardiorrespiratoria I|Rehabilitación Musculoesquelética I|Terapia Manual|"
        "Investigación e Innovación Aplicada II|Gestión y Liderazgo I|Trabajo Interprofesional en Salud",
        "Neurorrehabilitación II|Terapia Cardiorrespiratoria II|Rehabilitación Musculoesquelética II|"
        "Agentes Físicos|Investigación e Innovación Aplicada III|Gestión y Liderazgo II"]),
    ("NUTRICION Y DIETETICA", "grado", "nutricion_scl.pdf", [
        "Ciencias para la Nutrición|Anatomía e Histología|Bases para la Alimentación y Nutrición|"
        "Alimentos y Técnicas Dietéticas|Matemática Aplicada|Comunicación Oral / Comunicación Escrita|"
        "Introducción a la Vida Universitaria",
        "Fisiología y Fisiopatología|Evaluación Nutricional en Adulto y Persona Mayor|"
        "Bioquímica Nutricional y Biología Molecular|"
        "Alimentación y Planificación Alimentaria del Adulto y Persona Mayor|"
        "Lectura Crítica / Pensamiento Crítico|Taller de Habilidades para la Autogestión",
        "Unidad Clínica Adulto y Persona Mayor I|Bioética|Inglés Técnico|Epidemiología y Nutrición Pública|"
        "Gastronomía Saludable y Sustentable",
        "Unidad Clínica del Adulto y Persona Mayor II|Habilidades Clínico Nutricionales I|"
        "Antropología de la Alimentación|Tecnología, Marketing e IA|Administración en Servicios de Alimentación I|"
        "Microbiología y Parasitología",
        "Alimentación y Evaluación del Estado Nutricional Infanto Juvenil|Educación en Alimentación y Nutrición|"
        "Nutrición y Ejercicio|Emprendimiento e Innovación para la Salud|"
        "Administración en Servicios de Alimentación II|Tecnología de los Alimentos",
        "Unidad Clínica Infanto Juvenil I|Estrategias de Promoción de Salud|"
        "Gestión de Calidad en Servicios de Alimentación y Nutrición|Bromatología|"
        "Nutrición Basada en la Evidencia",
        "Unidad Clínica Infanto Juvenil II|Habilidades Clínico Nutricionales II|Nutrición Comunitaria|"
        "Unidad de Industria Alimentaria, Formulación y Gestión de Proyectos",
        "Liderazgo y Comunicación Efectiva en Salud"]),
    ("OBSTETRICIA", "grado", "obstetricia.pdf", [
        "Morfología|Bases Biológicas|Bases Químicas y Bioquímicas para Ciencias de la Salud|"
        "Rol de la Obstetricia en un Mundo Global|Comunicación Oral / Comunicación Escrita",
        "Embriología y Genética|Microbiología e Infectología|Fisiología|"
        "Fundamentos de la Atención Clínica Integral|Atención Clínica y Seguridad en el Entorno Hospitalario|"
        "Lectura Crítica / Pensamiento Crítico",
        "Fisiopatología|Farmacología General y Clínica|"
        "Clínica Atención Integral I: Fundamentos y Entorno Hospitalario|"
        "Salud Mental, Comunicación y Acompañamiento|Salud Pública y Epidemiología",
        "Fisiología y Corporalidad en el Embarazo, Parto y Puerperio|Fisiología del Recién Nacido|"
        "Anticoncepción e Infecciones de Transmisión Sexual|Salud Familiar, Educación y Salud|"
        "Antropología e Interculturalidad",
        "Clínica Atención Integral II: Mujer, Gestación y Recién Nacido|"
        "Fertilidad, Infertilidad y Reproducción Asistida|Salud Ginecológica Integral y Oncoginecología|"
        "Seguridad y Calidad Asistencial",
        "Patología del Embarazo, Parto y Puerperio|Patología del Recién Nacido|"
        "Salud Reproductiva y Sexología Clínica|Gestión de Proyectos y Liderazgo en Salud",
        "Atención del Recién Nacido Crítico|Matronería y Piso Pélvico|"
        "Legislación Sanitaria, Derechos y Responsabilidad Profesional|Profesionalismo y Ética en Salud|"
        "Bioestadística e Investigación Cuantitativa en Salud",
        "Clínica Atención Integral III: Familia, Comunidad y Ciclo Vital|"
        "Principios Básicos de Ultrasonografía Obstétrica y Ginecológica|Inglés Técnico|"
        "Investigación Aplicada y Evidencia en Salud"]),
    ("PEDAGOGIA EN EDUCACION BASICA CON MENCIONES", "grado", "Pedagogia_Basica.pdf", [
        "Desarrollo Psicológico, Emocional y Aprendizaje|Literatura Infantil y Juvenil|"
        "Enseñanza de los Números y Operatoria I|English Phonetics|English Language Learning I|"
        "Leer, Pensar y Escribir",
        "Enseñar con Materiales Curriculares|Aprendizajes Fundamentales para la Enseñanza de la Lengua|"
        "English Grammar|English Language Learning II|Comunicación Oral|Pensamiento Crítico",
        "Evaluar para el Aprendizaje|Enseñanza de la Lectura y Escritura Inicial|"
        "Enseñanza de los Números y Operatoria II|Enseñanza de los Seres Vivos y el Medio|"
        "English Language Learning III",
        "Psicología, Neurociencia y Aprendizaje|Equidad e Inclusión en el Aula|"
        "Fundamentos Filosóficos de la Educación|Enseñanza de la Comunicación Oral|"
        "Enseñanza de los Números y Operatoria III|Enseñanza de la Historia y Ciudadanía I|"
        "English Language Learning IV",
        "Promoviendo la Participación Efectiva en el Aula|Enseñanza de la Lectura|"
        "Enseñanza de la Historia y Ciudadanía II|Enseñanza de las Ciencias de la Tierra|"
        "English Language Learning V",
        "Jefatura de Curso y Trabajo con Familias|Desarrollo del Pensamiento a través del Currículum Escolar|"
        "Enseñanza de la Escritura|Enseñanza del Álgebra, Datos y Azar",
        "Habilidades de Investigación|Enseñanza de la Geometría y Medición|"
        "Enseñanza de las Ciencias Físicas y Químicas",
        "Investigación para Aprender|Taller de Fortalecimiento Docente I|"
        "Políticas Educativas y su Impacto en la Escuela|Enseñanza de la Geografía y Ciencias Sociales|"
        "Artes Creativas",
        "Ética Profesional",
        "Taller de Fortalecimiento Docente II"]),
    ("PEDAGOGIA EN EDUCACION DE PARVULOS", "grado", "parvulos.pdf", [
        "Enseñar con Instrumentos Curriculares|Psicología del Desarrollo y Aprendizaje|"
        "Construcción del Pensamiento Lógico Matemático|Literatura Infantil|English Language Learning I|"
        "Leer, Pensar y Escribir",
        "Desarrollo de Pensamiento a través del Currículum|El Juego en la Educación Parvularia|"
        "Ambientes e Interacciones para el Aprendizaje|Enseñanza de la Apreciación y Expresión Corporal|"
        "English Language Learning II|Fundamentos Filosóficos y Antropológicos de la Educación|Comunicación Oral|"
        "Pensamiento Crítico",
        "Evaluar para el Aprendizaje|Enseñanza de la Matemática Temprana I|"
        "Desarrollo y Enseñanza del Lenguaje Oral|English Language Learning III|Ética profesional",
        "Modelos Curriculares en Educación Parvularia|Desarrollo Socioemocional y Aprendizaje|"
        "Salud y Bienestar del Niño y de la Niña|Enseñanza de la Apreciación y Expresión Musical|"
        "Desarrollo del Pensamiento Científico|English Phonetics",
        "Inclusión y Diversidad en Educación Parvularia|Desarrollo de Identidad, Autonomía y Convivencia|"
        "Desarrollo Corporal y Movimiento|Enseñanza de la Exploración del Entorno Natural|English Grammar",
        "Análisis de Datos y Evidencias para el Aprendizaje|Enseñanza de la Matemática Temprana II|"
        "Enseñanza del Lenguaje Escrito|Enseñanza de la Apreciación y Expresión Artística Visual|"
        "Enseñanza de la Comprensión del Entorno Sociocultural",
        "Experiencias Integrales de Enseñanza Aprendizaje|"
        "Formación Ciudadana y Enfoque de Derechos en la Primera Infancia|"
        "Desarrollo de Habilidades de Investigación|Enseñanza Integrada del Lenguaje Verbal",
        "Familia, Comunidad y Educación|Liderazgo y Gestión Pedagógica del Aula|Seminario de Investigación|"
        "Taller de Fortalecimiento Docente I|Políticas Educativas en Educación Parvularia",
        "",
        "Taller de Fortalecimiento Docente II"]),
    ("CINE Y COMUNICACION AUDIOVISUAL", "grado", "cine.pdf", [
        "Taller de Ficción I|Fotografía y Cámara I|Sonido I|Edición y Montaje I|Fundamentos de la Dramaturgia|"
        "Lenguaje Audiovisual|Movimientos Culturales y Artísticos|Comunicación Escrita / Comunicación Oral",
        "Taller de Documental I|Fotografía y Cámara II|Sonido II|Edición y Montaje II|"
        "Taller de Dirección de Actores I|Guion I|Historia del Documental|Lectura Crítica / Pensamiento Crítico",
        "Taller de Ficción II|Dirección de Fotografía|Teoría del Montaje|Asistencia de Dirección|"
        "Taller de Dirección de Actores II|Taller de Dirección de Arte I|Producción I|Historia de la Ficción",
        "Taller de Nuevos Medios|Banda Sonora|Taller de Dirección de Arte II|Producción II|Guion II|"
        "Teoría de la Comunicación|Cine Chileno y Latinoamericano",
        "Taller de Ficción III|Puesta en Escena|Executive Production I|Film Distribution",
        "Taller de Documental II|Desarrollo de Proyectos|Metodología de la Investigación",
        "Taller de Ficción IV|Contemporary Cinema",
        "Taller de Largometraje I|Ética"]),
    ("PERIODISMO Y COMUNICACION", "grado", "periodismo.pdf", [
        "Alfabetización Mediática 1|Tendencias en el Periodismo y la Comunicación|Redacción Periodística 1|"
        "Taller de Ortografía y Gramática 1|Fotoperiodismo|Comunicación Oral / Comunicación Escrita|"
        "Mundo Contemporáneo",
        "Alfabetización Mediática 2|Redacción Periodística 2|Taller de Ortografía y Gramática 2|"
        "Taller de Lenguaje Audiovisual|Lectura Crítica / Pensamiento Crítico|Chile Contemporáneo",
        "Taller de Periodismo Informativo|Taller de Periodismo Radial|Actualidad Nacional e Instituciones|"
        "Comunicación Organizacional|Pensamiento Económico",
        "Periodismo Audiovisual|Taller de Edición Digital|Lab de Innovación en Comunicaciones|"
        "Actualidad e Instituciones Económicas",
        "Teoría de la Comunicación|Estadística y Opinión Pública|Ética Profesional",
        "Métodos de Investigación en Comunicación|Taller de Análisis y Visualización de Datos",
        "Global View (Inglés)"]),
    ("PUBLICIDAD Y MARKETING", "grado", "publicidad.pdf", [
        "Taller I|Lenguaje Audiovisual|Branding|Sociedad y Cultura|Comunicación Oral / Comunicación Escrita",
        "Taller II|Taller de Creación Escrita|Dirección de Arte|Dinámicas de Marketing|"
        "Lectura Crítica / Pensamiento Crítico",
        "Taller III|Chile en la Actualidad|Herramientas Digitales|Investigación de Mercado",
        "Taller IV|Teoría de la Comunicación|Ética Profesional|Planificación Estratégica de Marketing",
        "Taller V|Storytelling|Global Business|Planificación de Medios|Narrativa Digital",
        "Taller VI|Creativity and Prototype Performance|Herramientas Financieras|Análisis de Datos|"
        "Estrategias Digitales Inmersivas",
        "Seminario de Investigación|Innovation and Seed Capital|Evaluación de Resultados|"
        "Conversión Digital Estratégica"]),
    ("GLOBAL BUSINESS ADMINISTRATION", "grado", "gba.pdf", [
        "Economics 101|Management 101|Desafíos Globales|Álgebra|Comunicación Oral / Comunicación Escrita",
        "Macroeconomics|Business Tech|Contabilidad I|Cálculo|Lectura Crítica / Pensamiento Crítico",
        "Microeconomics|Organizational Behavior - Intercultural Teams|International Business|Contabilidad II|"
        "Probabilidades e Inferencia|Desarrollo Profesional I",
        "Doing Business in Global Markets|Derecho y Empresa|Ética de los Negocios|Marketing I|"
        "Herramientas para el Análisis de Datos|Entrepreneurship I|Métodos Estadísticos",
        "Competitive Strategy and Industrial Organization|Agile Organizations|Business Innovation Technologies|"
        "Visualización de Datos|Finanzas",
        "Global Business Strategy|Marketing II|Proyecto de Análisis de Datos|Entrepreneurship II|"
        "Finanzas Corporativas|Desarrollo Profesional II"]),
    ("DISEÑO", "grado", "diseno.pdf", [
        "Fundamentos del Diseño|Observación y Pensamiento Sistémico|Representación Visual|"
        "Tecnologías para Prototipar|Historia del Diseño|Comunicación Oral",
        "Taller de Ideación y Creatividad|Fundamentos de Investigación|Representación Digital|"
        "Pensamiento Computacional y Programación|Diseño Contemporáneo|Lectura Crítica / Comunicación Escrita",
        "Métodos de Investigación|Innovación desde el Diseño",
        "Investigación Cualitativa|Gestión de la Sostenibilidad en Diseño",
        "Administración y Gestión de Empresas",
        "Taller IV Integrado|Data Driven Design|Mercado y Entorno",
        "Ética, Normativa y Transferencia|Marketing",
        "Seminario de Investigación|Design and Entrepreneurship",
        "Estrategia de Negocios"]),
    ("TECNOLOGIA MEDICA", "grado", "tecmedica_bioanalisis.pdf", [
        "Anatomía|Matemáticas|Identidad Profesional y Competencias digitales|Autogestión y Desarrollo Profesional|"
        "Comunicación en Salud",
        "Fundamentos Biológicos y Químicos|Histología|Fundamentos en Investigación y Data Science|"
        "Pensamiento Científico y Evidencia en Salud|Identificación de Oportunidades en Salud|"
        "Alfabetización Científica",
        "Fisiología|Inmunología General|Salud Pública y Determinantes Sociales|"
        "Gestión de Procesos, Calidad y Seguridad en Salud",
        "Fisiopatología|Bienestar y Estilos de Vida|Profesionalismo y Ética en Salud|"
        "Diseño de Soluciones y Modelos de Negocio en Salud",
        "Gestión de Personas y Equipos en Salud",
        "Investigación e Innovación Aplicada I|Implementación y Escalamiento de Soluciones en Salud",
        "Artificial Intelligence for Scientific and Critical Analysis|Investigación e Innovación Aplicada II|"
        "Trabajo Interprofesional en Salud|Gestión Comercial y de Productos en Salud",
        "Investigación e Innovación Aplicada III|Gestión Financiera y Licitaciones en Salud"]),
    ("INGENIERIA COMERCIAL", "grado", "ingcomercial.pdf", [
        "Introducción a la Economía|Pensamiento y Actualidad Económica|Introducción al Management|Álgebra|"
        "Comunicación Oral / Comunicación Escrita",
        "Macroeconomía|Business Tech|Contabilidad I|Cálculo|Lectura Crítica / Pensamiento Crítico",
        "Microeconomía|Comportamiento Organizacional|Contabilidad II|Probabilidades e Inferencia|"
        "Desarrollo Profesional I",
        "Derecho y Empresa|Ética de los Negocios|Marketing I|Herramientas para el Análisis de Datos|"
        "Emprendimiento I|Métodos Estadísticos",
        "Competencia y Mercados|Organizaciones Ágiles|Business Innovation Technologies|Visualización de Datos|"
        "Finanzas",
        "Estrategia|Marketing II|Proyecto de Análisis de Datos|Emprendimiento II|Finanzas Corporativas|"
        "Desarrollo Profesional II",
        "",
        "",
        "",
        "Inserción Laboral"]),
    ("BACHILLERATO EN DISEÑO", "pregrado", "bachillerato_diseno.pdf", [
        "Fundamentos del Diseño|Representación|Dibujo Técnico|Tecnologías para Prototipar|Historia del Diseño|"
        "Comunicación Oral|Taller de Aprendizaje Estratégico|Taller de Comunicación No Verbal",
        "Taller de Ideación y Creatividad|Observación y Pensamiento Sistémico|Representación Digital|"
        "Responsabilidad Pública|Comunicación Escrita|Lectura Crítica|Taller de Debate y Argumentación|"
        "Chile y el Mundo, Raíces y Futuro"]),
    ("BACHILLERATO EN INGENIERIA COMERCIAL", "pregrado", "bachillerato_ingcomercial.pdf", [
        "Fundamentos de la Economía|Pensamiento Matemático|Principios Contables|Introducción al Management|"
        "Emprendimiento y Liderazgo|Taller de Aprendizaje Estratégico|Chile y el Mundo, Raíces y Futuro|"
        "Comunicación Oral / Comunicación Escrita",
        "Introducción a la Economía|Álgebra|Contabilidad I|Pensamiento y Actualidad Económica|Business Tech|"
        "Análisis de Actualidad|Lectura Crítica / Pensamiento Crítico"]),
    ("BACHILLERATO EN PSICOLOGIA", "pregrado", "bachillerato_psicologia.pdf", [
        "Introducción a la Psicología|Procesos Psicológicos I|Bases Neurofisiológicas del Comportamiento|"
        "Aprendizaje y Transformación I|Comunicación Oral|Comunicación Escrita|Taller de Aprendizaje Estratégico|"
        "Taller de Comunicación No Verbal|Chile y el Mundo, Raíces y Futuro",
        "Antropología Filosófica|Procesos Psicológicos II|Bases Neurológicas|Aprendizaje y Transformación II|"
        "Sociedad Contemporánea|Taller de Debate y Argumentación|Taller de Computación"]),
    ("BACHILLERATO EN DERECHO, CIENCIAS SOCIALES Y HUMANIDADES", "pregrado", "bachillerato_cienciasjuridicas.pdf", [
        "Evolución de las Instituciones Jurídicas|Introducción a la Economía|Derecho Romano I|"
        "Emprendimiento y Liderazgo|Comunicación Oral / Comunicación Escrita|Taller de Aprendizaje Estratégico|"
        "Taller de Comunicación No Verbal",
        "Teoría General del Derecho|Instituciones Políticas|Derecho Romano II|Análisis de Actualidad|"
        "Debate y Argumentación|Pensamiento Crítico / Lectura Crítica|Chile y el Mundo, Raíces y Futuro"]),
]
# From the third year on this grid goes by terms, four a year.
INFORMATICA_IA = ("INGENIERIA CIVIL EN INFORMATICA E INTELIGENCIA ARTIFICIAL", "grado", "ing_informatica_ia.pdf", [
    ("semestre 1", 1, "Desafíos de la Inteligencia Artificial|Taller de Programación|Introducción al Cálculo|Álgebra|"
     "Comunicación Oral / Comunicación Escrita|Introducción a la Vida Universitaria"),
    ("semestre 2", 1, "Taller de Obtención y Preparación de Datos|Bootcamp de Lenguajes de Programación|Cálculo Diferencial|"
     "Geometría|Lectura Crítica / Pensamiento Crítico|Taller de Habilidades para la Autogestión"),
    ("semestre 3", 2, "Taller de Estructuras de Datos y Algoritmos|Taller de Diseño de Servicios y Prototipado|Cálculo Integral|"
     "Álgebra Lineal|Física"),
    ("semestre 4", 2, "Bases de Datos|Taller de Visualización de Datos|Cálculo Multivariable|Ecuaciones Diferenciales|"
     "Probabilidades y Estadística|Taller de Habilidades Socioemocionales"),
    ("trimestre 9", 3, "Análisis de Datos e Inferencia Estadística|Métodos Numéricos|Business Intelligence|"
     "Optimización Aplicada a Negocios"),
    ("trimestre 10", 3, "Computación Paralela y Distribuida|Inteligencia Artificial para los Negocios|"
     "Artificial Intelligence Workshop|Innovación y Emprendimiento Tecnológico"),
    ("trimestre 11", 3, "Taller de Ciencia de Redes|Representación del Conocimiento|Introducción al Machine Learning|"
     "Formulación y Evaluación de Proyectos"),
    ("trimestre 13", 4, "Big Data Engineering|Seguridad y Protección de Datos|Machine Learning Avanzado|"
     "Gestión de Proyectos Informáticos|Taller de Liderazgo"),
    ("trimestre 14", 4, "Ética en Informática"),
    ("trimestre 15", 4, "Introducción al Procesamiento de Lenguaje Natural|Inteligencia Artificial Generativa|"
     "Deep Learning Workshop|Productos y Servicio de IA"),
    ("trimestre 17", 5, "Procesamiento de Lenguaje Natural Avanzado|Robótica|Visión Computacional|Taller de Empleabilidad"),
    ("trimestre 19", 5, "Regulación y Gobernanza en IA|Machine Learning para Big Data")])


def filas() -> list[list]:
    salida = [["CHL", "45", programa, nivel, (n + 1) // 2, f"semestre {n}", materia, BASE + archivo]
              for programa, nivel, archivo, semestres in PLANES
              for n, materias in enumerate(semestres, 1) for materia in materias.split("|") if materia]
    programa, nivel, archivo, periodos = INFORMATICA_IA
    return salida + [["CHL", "45", programa, nivel, anio, periodo, materia, BASE + archivo]
                     for periodo, anio, materias in periodos for materia in materias.split("|")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
