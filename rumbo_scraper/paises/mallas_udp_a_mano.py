"""Plans of studies of 23 careers of the Universidad Diego Portales (Chile, 3) copied by hand from the grid of each career page.

`mallas_udp` discards these grids: shaded bars, headings it cannot read, boxes over two semesters or summer courses between them.
Not here: electives, the "Curso de Formación General" boxes, practices, internships and degree work.

    python -m rumbo_scraper.paises.mallas_udp_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.mallas_udp import NIVEL
from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://admision.udp.cl/cms/wp-content/uploads/2025/"
CIVIL_1 = "Introducción al Álgebra|Introducción al Cálculo|Química|Programación|Introducción a la Ingeniería"
ADOLESCENCIA = "Curriculum en el Sistema Escolar Chileno|Políticas Educativas y Prácticas Docentes en la Enseñanza Media"
# "+" before a subject: its box covers this semester and the next one. "~": it is taught in the summer after this semester.
PLANES = [  # (programme, address, the subjects of each semester)
    ("ARQUITECTURA", "08/ARQUITECTURA_2027.pdf", [
        "+Taller de Experimentación Arquitectónica - Materia|Fundamentos de la Arquitectura|Principios Mecánicos y Termodinámicos|"
        "Sistemas Materiales|Laboratorio FAAD|Inglés General I",
        "Arquitectura Moderna I|Asentamientos y Paisaje|Diseño Informado|Inglés General II",
        "Taller de Experimentación - Programa|Arquitectura Moderna II|Naturaleza y Ciudad|Sistemas Constructivos|Inglés General III",
        "Taller de Experimentación - Contexto|Arquitectura en Latinoamérica y Chile|Paradigmas Urbanos y Territoriales|"
        "Sistemas Estructurales|~Taller Internacional de Verano",
        "Taller de Investigación|Metodologías de la Investigación|Ecología Urbana|Diseño Computacional",
        "Taller de Estrategias Proyectuales|Debates Contemporáneos|Sistemas Infraestructurales",
        "Taller de Diseño Arquitectónico I|Gestión y Planificación Territorial|Diseño y Construcción Avanzada|"
        "Formulación y Gestión de Proyectos",
        "Taller de Diseño Arquitectónico II|Transformaciones Territoriales|Laboratorio de Aplicación Tecnológica|"
        "Marcos Éticos y Legales para el Ejercicio Profesional"]),
    ("ARTES VISUALES", "08/ARTES-VISUALES_2027-1-1.pdf", [
        "+Taller de Operaciones y Procedimientos Visuales|Introducción a las Vanguardias Artísticas|Dibujo y Observación I|"
        "Medios Gráficos|Circuitos Artísticos|Laboratorio FAAD",
        "Introducción al Arte Contemporáneo|Dibujo y Observación II|Técnicas Escultóricas|Medios Digitales|Inglés General I",
        "Taller de Prácticas Artísticas I|Arte Contemporáneo en Chile y Latinoamérica|Técnicas Pictóricas|Lenguajes Escultóricos|"
        "Imagen Fija|Inglés General II",
        "Taller de Prácticas Artísticas II|Teoría de la imagen y visualidad|Lenguajes Pictóricos|Imagen en Movimiento|"
        "Inglés General III",
        "Taller de Prácticas Artísticas III|Cultura Visual e Investigación I|Gestión de Proyectos Colaborativos",
        "Taller de Prácticas Artísticas IV|Cultura Visual e Investigación II|Gestión de Proyectos Artísticos",
        "Seminario Escritura y Visualidad"]),
    ("CONTADOR AUDITOR", "09/CONTADOR-AUDITOR_2027-1.pdf", [
        "Fundamentos de Contabilidad|Administración|Derecho Laboral y Sociedades|Matemáticas para los Negocios",
        "Contabilidad Intermedia|Estadística Aplicada|Tecnologías de Información de Negocios|~Habilidades Comunicacionales",
        "Contabilidad Superior|Entorno Económico|Código Tributario|Procesos de Costos",
        "Contabilidad Avanzada|Finanzas I|Impuesto a la Venta y Servicios|Estrategia y Gestión Empresarial|"
        "~Juego de Integración Técnico",
        "Auditoría I|Finanzas II|Tributaria Empresas|Costo para la Toma de Decisiones",
        "Auditoría II|Preparación y Evaluación de Proyectos|Tributaria Personas|~Liderazgo y Trabajo en Equipo",
        "Auditoría Tributaria", "Sistemas Tecnológicos Contables|Juego de Integración Profesional|Innovación y Emprendimiento"]),
    ("CONTADOR AUDITOR-CONTADOR PUBLICO", "09/CONTADOR-AUDITOR-CONTADOR-PUBLICO_2027-1.pdf", [
        "Sociedad y Entorno Legal de la Empresa|Matemáticas I Administración y Negocios|Sociedad, Organización Empresas y Personas|"
        "Sistemas de Información y Comunicación I|Expresión y Comunicación",
        "Principios de Contabilidad IFRS|Matemáticas II Administración y Negocios|Administración de Empresas|"
        "Sistemas de Información y Comunicación II|Ética Profesional y Responsabilidad Social Empresarial|Inglés General I",
        "Procesos Contabilidad Básica IFRS|Derecho del Trabajo y Seguridad Social|Matemáticas III Administración y Negocios|"
        "Sociedad y Entorno Microeconómico|Inglés General II",
        "Procesos Contabilidad Intermedia IFRS|Derecho Tributario|Contabilidad y Procesos de Costos|"
        "Finanzas de la Empresa Corto Plazo|Sociedad y Entorno Macroeconómico|Inducción Laboral Profesional|Inglés General III",
        "Procesos Contabilidad Superior IFRS|Derecho Tributario Empresas|Gestión y Control Presupuestario|"
        "Estadísticas, Auditoría y Negocios|Comportamiento Organizacional|Inglés Específico IV",
        "Procesos Contabilidad Avanzada IFRS|Derecho Tributario Personas|Gestión en Auditoría I|"
        "Finanzas de la Empresa Largo Plazo|Sistemas de Información y Comunicación III",
        "Auditoría y Seguridad Sistemas de Información (TI)|Auditoría Tributaria|Gestión en Auditoría II|Finanzas Corporativas|"
        "Dirección Estratégica de Empresas",
        "Auditoría Forense Fraude y Delitos Económicos|Auditorías Especiales|Gestión de Riesgos|"
        "Control de Gestión Estratégico y Operacional",
        "Metodología de la Investigación", "Juego de Auditoría Basado en Riesgos"]),
    ("DERECHO", "09/DERECHO_2027.pdf", [
        "Fundamentos Histórico-Sociales del Derecho Privado|Instituciones Políticas y Derechos Humanos|"
        "Taller de Razonamiento Jurídico|Introducción al Sistema de Justicia|Taller de Investigación y Escritural Legal",
        "Persona y Acto Jurídico|Derecho Constitucional Orgánico|Introducción al Derecho I|"
        "Instituciones fundamentales de todo procedimiento|Inglés General I",
        "Derechos Reales y Derecho Inmobiliario|Derechos Fundamentales|Introducción al Derecho II|"
        "Procedimientos Civiles Contenciosos|Inglés General II",
        "Derecho de las Obligaciones|Taller Destrezas Litigación Oral|Derecho Penal Parte General I|Economía y Derecho|"
        "Inglés General III",
        "Derecho de Daños|Derecho Internacional Público|Derecho Penal Parte General II|Derecho Regulatorio|Derecho Comercial",
        "Contratos|Derecho Administrativo|Derecho Penal Parte Especial|Derecho Societario",
        "Derecho de Familia y Sucesorio|Derecho y Medio Ambiente|Proceso Penal|"
        "Taller de Negociación en Procesos Colaborativos|Derecho Tributario|Derecho del Trabajo",
        "Clínica Jurídica I|Comunicación Oral",
        "Clínica Jurídica II|Filosofía del Derecho|Tecnología e Inteligencia Artificial en el Derecho",
        "Ética y Responsabilidad Profesional en la Abogacía|Taller de Inserción y Emprendimiento Profesional"]),
    ("INGENIERIA CIVIL INDUSTRIAL", "09/INGENIERIA-CIVIL-INDUSTRIAL_2027.pdf", [
        CIVIL_1,
        "Álgebra Lineal|Cálculo Diferencial e Integral|Mecánica|Herramientas de Programación en Ingeniería Industrial",
        "Ecuaciones Diferenciales|Cálculo en varias Variables|Calor y Ondas|Introducción a la Economía",
        "Probabilidades y Estadísticas|Electromagnetismo y Física Moderna|Optimización|Ingeniería Económica|Inglés General I",
        "Inferencia Estadística|Mecánica de Fluidos|Modelos Estocásticos|Microeconomía|Inglés General II",
        "Ingeniería de Datos|Termodinámica|Producción|Finanzas|Inglés General III",
        "Econometría|Gestión Energética|Logística|Simulación|Teoría Organizacional",
        "Ciencia de Datos|Organización Industrial|Gestión de Procesos|Evaluación de Proyectos|Gestión Estratégica|"
        "Gestión de Innovación",
        "Taller de Ingeniería I", "Taller de Ingeniería II"]),
    ("INGENIERIA CIVIL EN CIENCIA DE DATOS E INTELIGENCIA ARTIFICIAL",
     "09/INGENIERIA-CIVIL-EN-CIENCIA-DE-DATOS-E-IA_2027.pdf", [
        CIVIL_1,
        "Álgebra Lineal|Cálculo Diferencial e Integral|Mecánica|Programación Avanzada",
        "Ecuaciones Diferenciales|Cálculo en varias Variables|Calor y Ondas|Estructuras de Datos y Algoritmos|"
        "Data Science: Datos y Visualización",
        "Probabilidades y Estadísticas|Fundamentos de Computación|Electromagnetismo y Física Moderna|Bases de Datos|"
        "Redes de Datos|Inglés General I",
        "Optimización|Modelos Estocásticos y Simulación|Proyecto de Integración I|Big Data|Inglés General II",
        "Gestión Organizacional|Algoritmos e Integración de Sistemas|Gestión de Proyectos|Computación Científica|"
        "Introducción a la Economía|Inglés General III",
        "Seguridad y Gobernanza de Datos|Fund. de Ingeniería y Arquitectura de Software|Inferencia Estadística|"
        "Inteligencia Artificial",
        "Evaluación de Proyectos|Arquitecturas para Inteligencia de negocios|Métodos Econométricos|"
        "Inteligencia Artificial Avanzada",
        "DS en Sector Industrial I|DS en Sector Industrial II|Retos en Inteligencia Artificial", "Proyecto de Integración II"]),
    ("INGENIERIA CIVIL EN INFORMATICA Y TELECOMUNICACIONES",
     "09/INGENIERIA-CIVIL-EN-INFORMATICA-Y-TELECOMUNICACIONES_2027.pdf", [
        CIVIL_1,
        "Álgebra Lineal|Cálculo Diferencial e Integral|Mecánica|Programación Avanzada",
        "Ecuaciones Diferenciales|Cálculo en varias Variables|Calor y Ondas|Estructuras de Datos y Algoritmos|Redes de Datos",
        "Probabilidades y Estadísticas|Electrónica y Electrotecnia|Electromagnetismo y Física Moderna|Bases de Datos|"
        "Desarrollo Web y Móvil|Inglés General I",
        "Optimización|Taller de Redes y Servicios|Proyectos en TICs I|Big Data|Inglés General II",
        "Gestión Organizacional|Arquitectura y Organización de Computadores|Señales y Sistemas|Sistemas Operativos|"
        "Introducción a la Economía|Inglés General III",
        "Inteligencia Artificial|Fundamentos de Ingeniería y Arquitectura de Software|Comunicaciones Digitales|"
        "Sistemas Distribuidos",
        "Inteligencia Artificial Avanzada|Tecnologías Inalámbricas|Criptografía y Seguridad en Redes|Evaluación de Proyectos TIC",
        "Redes Avanzadas y Seguridad de la Información|Desarrollo Ágil y QA|Data Science", "Proyectos en TICs II"]),
    ("INGENIERIA CIVIL EN OBRAS CIVILES", "09/INGENIERIA-CIVIL-EN-OBRAS-CIVILES_2027.pdf", [
        CIVIL_1,
        "Álgebra Lineal|Cálculo Diferencial e Integral|Ingeniería de Materiales|Mecánica",
        "Estática|Ecuaciones Diferenciales|Cálculo en varias Variables|Calor y Ondas",
        "Mecánica de Sólidos|Probabilidades y Estadísticas|Edificación|Mecánica de Fluidos|Electromagnetismo y Física Moderna|"
        "Inglés General I",
        "Análisis Estructural|Taller de Ingeniería I|Topografía|Hidráulica|Inglés General II",
        "Diseño Estructural|Ingeniería Ambiental|Tecnología de los Materiales|Hidrología|Inglés General III",
        "Diseño en Hormigón|Mecánica de Suelos|Administración de Proyectos|Hidráulica Urbana|Diseño en Acero",
        "Ingeniería Sísmica|Fundaciones|Planificación de Proyectos|Diseño Hidráulico|Taller de Ingeniería II",
        "Economía y Costos|Tecnologías de la Información", "Diseño de Caminos|Taller de Ingeniería III"]),
    ("INGENIERIA CIVIL PLAN COMUN", "09/INGENIERIA-CIVIL-PLAN-COMUN_2027.pdf", [
        CIVIL_1, "Álgebra Lineal|Cálculo Diferencial e Integral|Mecánica"]),
    ("INGENIERIA EN INDUSTRIA Y LOGISTICA", "09/INGENIERIA-EN-INDUSTRIA-Y-LOGISTICA_2027-.pdf", [
        "Principios de Gestión Estratégica|Introducción a la Cadena de Suministros|Informática para la Logística|Álgebra Aplicada",
        "Gestión y Organización de Centros de Distribución|Gestión de Aprovisionamiento|Cálculo Diferencial|"
        "~Habilidades Comunicacionales",
        "Logística Inversa y Medioambiente|Gestión de Stock|Matemática para Ingeniería",
        "Gestión de Transporte|Sistemas de Información en Logística|Innovación y Emprendimiento|"
        "Introducción al Análisis de Datos|~Pensamiento Estratégico",
        "Sistema Integrado de Gestión de la Cadena de Suministros|Métodos de Optimización en Logística|"
        "Gestión de Comercio Exterior|Análisis de Datos",
        "Gestión de la Producción|Simulación para la Toma de Decisiones|~Liderazgo y Trabajo en Equipo",
        "Innovación en Logística|Diseño de Centros de Distribución en Realidad Virtual|"
        "Planificación Estratégica de la Cadena de Suministros"]),
    ("INGENIERIA EN INFORMATICA Y GESTION", "09/INGENIERIA-EN-INFORMATICA-Y-GESTION_2027-.pdf", [
        "Principios de Gestión Estratégica|Programación|Arquitectura y Sistemas Operativos|Álgebra Aplicada",
        "Redes y Ciberseguridad|Programación y Estructura de Datos|Cálculo Diferencial|~Habilidades Comunicacionales",
        "Arquitectura de Sistemas Informáticos|Lenguaje de Programación|Matemática para Ingeniería",
        "Inteligencia Artificial|Ingeniería de Software|Innovación y Emprendimiento|Introducción al Análisis de Datos|"
        "~Pensamiento Estratégico",
        "Sistemas de Información|Costos y Preparación de Proyectos|Seguridad de la Información|Análisis de Datos",
        "Planificación, Desarrollo y Control de Proyectos|Bases de Datos|Simulación para la Toma de Decisiones|"
        "~Liderazgo y Trabajo en Equipo",
        "Metodologías Ágiles para el Desarrollo de Proyectos|Inteligencia de Negocios"]),
    ("LITERATURA CREATIVA", "09/LITERATURA-CREATIVA-2027.pdf", [
        "Taller de Escritura|Análisis de Textos Literarios|Metodología de la Investigación Literaria|Gramática I|"
        "Seminario Shakespeare|Latín I",
        "Taller de Introducción a la Narrativa|Teoría Literaria I|Literatura Occidental I|Gramática II|Literatura Española I|Latín II",
        "Taller de Ensayo|Teoría Literaria II|Literatura Occidental II|Lingüística I|Seminario del Quijote|Inglés General I",
        "Taller de Introducción a la Poesía|Literatura Hispanoamericana I|Literatura Occidental III|Lingüística II|"
        "Literatura Española II|Inglés General II",
        "Taller de Guión Audiovisual|Literatura Hispanoamericana II|Literatura Occidental IV|Narrativa Chilena|Inglés General III",
        "Taller de Revistas|Literatura Hispanoamericana III|Edición de Textos|Escrituras Avanzadas|Estética General",
        "Traducción Literaria|Poesía Chilena|Producción Editorial|Literaturas Asiáticas", "Taller de Crítica Literaria"]),
    ("MEDICINA", "09/MEDICINA_2027.pdf", [
        "Vivencias de la Medicina 1|Bases Científicas de la Medicina|Mecanismos Celulares en Salud y Enfermedad|Pensamiento Crítico|"
        "Técnicas Avanzadas de Aprendizaje|Inglés General I",
        "Vivencias de la Medicina 2|Bases Estructurales y Funcionales 1|Psicología Médica|Inglés General II",
        "Introducción a la Práctica Clínica|Bases Estructurales y Funcionales 2|Bioestadística|Bioética|Inglés General III",
        "Introducción al Razonamiento Clínico|Bases Estructurales y Funcionales 3|Morfofisiopatología 1|Epidemiología",
        "Semiología|Salud Pública|Morfofisiopatología 2|Metodología de la Investigación Clínica 1",
        "Integrado Médico Quirúrgico 1|Microbiología Clínica|Salud Digital|Metodología de la Investigación Clínica 2",
        "Integrado Médico Quirúrgico 2|Morfofisiopatología 3",
        "Integrado Médico Quirúrgico 3|Salud Sexual y Reproductiva|Administración y Gestión en Salud 1",
        "Pediatría|Especialidades de Órganos de los Sentidos 1|Administración y Gestión en Salud 2|Salud Mental y Psiquiatría 1",
        "Especialidades de Órganos de los Sentidos 2|Medicina Legal|Salud Mental y Psiquiatría 2|Ginecología y Obstetricia",
        "Integrado Médico Quirúrgico 4.a", "Integrado Médico Quirúrgico 4.b",
        "Integrado Médico Quirúrgico 5.a", "Integrado Médico Quirúrgico 5.b"]),
    ("PEDAGOGIA EN EDUCACION DIFERENCIAL CON MENCION EN DESARROLLO COGNITIVO",
     "09/PEDAGOGIA-EN-EDUCACION-DIFERENCIAL_2027-.pdf", [
        "Aprendizaje y desarrollo humano|Identidad, corporalidad y movimiento|"
        "Educación especial y educación inclusiva: dilemas y desafíos|Fundamentos de la práctica docente|Literatura infantil|"
        "Inglés General I",
        "Educación artística como herramienta para la inclusión|Fundamentos para la enseñanza de la lengua I|"
        "Números y su didáctica I|Curriculum y evaluación para la educación inclusiva 1|Inglés General II",
        "Accesibilidad 1: tecnologías asistivas y SCAA|Fundamentos para la enseñanza de la lengua II|"
        "Geometría, medición y su didáctica I|Ciencias naturales y su didáctica|Inglés General III",
        "Accesibilidad 2: Introducción al sistema Braille y lengua de señas|Calidad de vida y autodeterminación|"
        "Números y su didáctica II|Curriculum y evaluación para la educación inclusiva 2|Comunicación oral y su didáctica",
        "Evaluación psicopedagógica dinámica|Desarrollo socioemocional, afectividad y sexualidad|Álgebra y su didáctica|"
        "Alfabetización inicial y su didáctica",
        "Perspectivas actuales sobre discapacidad|Investigación en el contexto educativo|Geometría, medición y su didáctica II|"
        "Lectura y su didáctica",
        "Inclusión educativa en enseñanza media|Educación intercultural e interseccionalidad|Datos y azar y su didáctica|"
        "Escritura y su didáctica",
        "Familias, apoyos y colaboración en educación inclusiva|Sistema y políticas educativas|"
        "Estudios sociales y su didáctica"]),
    ("PEDAGOGIA EN EDUCACION GENERAL BASICA", "09/PEDAGOGIA-EN-EDUCACION-GENERAL-BASICA_2027-.pdf", [
        "Curriculum de la Educación Básica|Literatura Infantil|Formación Ciudadana y Derechos Humanos|"
        "Construcción de la Identidad Docente|Aprendizaje y Desarrollo I|Inglés General I",
        "Aprendizaje y Desarrollo II|Números y su Didáctica I|Fundamentos para la Enseñanza de la Lengua I|"
        "Fundamentos de Enseñanza de las Ciencias Naturales|Inglés General II",
        "Evaluación para el Aprendizaje I|Geometría, Medición y su Didáctica I|Fundamentos para la Enseñanza de la Lengua II|"
        "Ciencias Naturales y su Didáctica: Tierra, Universo y Medio Ambiente|"
        "Estudios Sociales: Fundamentos de la Didáctica de la Historia y las Ciencias Sociales|Inglés General III",
        "Números y su Didáctica II|Comunicación Oral y su Didáctica|Ciencias Naturales y su Didáctica: Ciencias de la vida|"
        "Estudios Sociales: Enseñanza de la Geografía y de Conceptos Económicos en Educación Básica|"
        "Educación Inclusiva y Diversidad",
        "Álgebra y su Didáctica|Alfabetización Inicial y su Didáctica|Ciencias Naturales y su Didáctica: Energía y Materia|"
        "Evaluación para el aprendizaje II",
        "Geometría, Medición y su Didáctica II|Lectura y su Didáctica|"
        "Estudios Sociales: Enseñanza de la Historia en Educación Básica|Investigación en el Contexto Educativo",
        "Datos y Azar y su Didáctica|Escritura y su Didáctica|Proyectos de Investigación en Educación",
        "Política Educativa y Liderazgo Docente|Gestión de Aulas Inclusivas e Interculturales",
        "Jefatura de Curso y Trabajo con Familias", "Orientación para el Bienestar Integral"]),
    ("PEDAGOGIA EN INGLES", "09/PEDAGOGIA-EN-INGLES_2027-.pdf", [
        "English 1|Introduction to Linguistics|Construcción de la Identidad Profesional Docente|Psicología del Desarrollo|"
        "Sistema Educativo & Curriculum Escolar",
        "English 2|Language Foundations 1: Lexical Development|Psicología del Aprendizaje",
        "English 3|Language Foundations 2: Lexico Grammar I|Indagación en el Trabajo Docente y Acercamiento a la Escuela|"
        "EFL Applied Linguistics",
        "English 4|Language Foundations 3: Lexico Grammar II|Language Foundations 4: Phonology|"
        "TEFL Methodology: Theories & Strategies",
        "English 5|TEFL Methodology Diversity and Inclusion|TEFL Methodology Lesson Planning and Formative Assessment",
        "English 6|TEFL Methodology Secondary|TEFL Methodology: Young Learners|Liderazgo Pedagógico en la Escuela",
        "English 7|English Speaking Countries’ Culture I|Assessment for Learning|Gestión de Aula",
        "English 8|English Speaking Countries’ Culture II|Curriculum & Planning|Research Methodology",
        "Writing for Academic Purposes|Applied Research in TEFL"]),
    ("PEDAGOGIA EN HISTORIA Y CIENCIAS SOCIALES", "09/PEDAGOGIA-MEDIA-EN-HISTORIA-Y-CIENCIAS-SOCIALES_2027-.pdf", [
        f"Aprendizaje y Desarrollo en la Adolescencia I|{ADOLESCENCIA}|Didáctica de la Historia, Geografía y Ciencias Sociales I|"
        "Evaluación de la Historia, Geografía y Ciencias Sociales I",
        "Aprendizaje y Desarrollo en la Adolescencia II|Didáctica de la Historia, Geografía y Ciencias Sociales II|"
        "Evaluación de la Historia, Geografía y Ciencias Sociales II"]),
    ("PEDAGOGIA EN LENGUA CASTELLANA Y COMUNICACION",
     "09/PEDAGOGIA-MEDIA-EN-LENGUA-CASTELLANA-Y-COMUNICACION_2027-.pdf", [
        f"Aprendizaje y Desarrollo en la Adolescencia I|{ADOLESCENCIA}|Didáctica de la Escritura, Lectura y Oralidad|"
        "Evaluación de la Escritura, Lectura y Oralidad",
        "Aprendizaje y Desarrollo en la Adolescencia II|Didáctica de la Literatura|Evaluación de la Literatura"]),
    ("PEDAGOGIA MEDIA EN MATEMATICA", "09/PEDAGOGIA-MEDIA-EN-MATEMATICA_2027-.pdf", [  # the full-time route: the registry's one year
        f"Didáctica del Álgebra y Funciones|Didáctica de la Estadística y Probabilidades|{ADOLESCENCIA}|"
        "Aprendizaje y Desarrollo en la Adolescencia",
        "Didáctica de la Geometría|Pensamiento Computacional y Programación|Evaluación en Matemática|Proyecto STEM"]),
    ("PERIODISMO", "09/PERIODISMO_2027.pdf", [
        "Taller de Noticias y Medios|Digital I: Narración Digital|Redacción General|Comunicación y Realidad|"
        "Historia del Periodismo Chileno|Chile Contemporáneo|Actualidad I",
        "Redacción Periodística|Digital II: Multimedia y Redes|Lenguaje Audiovisual y Guion|Paradigmas de la Comunicación|"
        "Instituciones y Democracia|Inglés General I|Actualidad II",
        "Caja de Herramientas Periodísticas|Pensamiento Crítico y Argumentación|Periodismo Radial y Podcast|"
        "Investigación en Comunicación Social I|Ética y Legislación Periodística|Inglés General II|Actualidad III",
        "Laboratorio de Medios I|Periodismo Político|Audiovisual I: Taller de Creación de Contenidos|"
        "Investigación en Comunicación Social II|Inglés General III|Actualidad IV",
        "Taller de Entrevistas y Perfiles|Digital III: Periodismo de Datos|Audiovisual II: Programas y Noticieros|"
        "Comunicación Organizacional|Audiencias y Opinión Pública|Actualidad V",
        "Taller de Crónicas y Reportajes|Periodismo Económico|Audiovisual III: Realización y Producción|Comunicación Estratégica|"
        "Emprendimiento y Gestión|Actualidad VI",
        "Taller de Periodismo de Investigación|Audiovisual IV: Documental Periodístico|Comunicación y Asuntos Públicos|"
        "Creación de Productos Periodísticos|Actualidad VII",
        "Laboratorio de Medios II|Periodismo Internacional|Actualidad VIII", "Medios, Innovación y Futuro"]),
    ("PUBLICIDAD", "09/PUBLICIDAD_2027.pdf", [
        "Laboratorio de Publicidad|Taller de Imagen y Retoque Digital|Imagen y Cultura|Ética y Legislación|Marketing Estratégico|"
        "Inglés General I",
        "Laboratorio de Narrativa de Marca|Taller de Video y Animación Digital|Teoría e Investigación en Comunicación|"
        "Creación y Narrativa|Marketing Metrics|Inglés General II",
        "Laboratorio de Metodologías Creativas|Taller de Integración Gráfica y Audiovisual|"
        "Técnicas Cualitativas y Análisis de la Comunicación Publicitaria|Narrativa Publicitaria|Economía de la Empresa|"
        "Inglés General III",
        "Laboratorio de Branding|Taller de Análisis y Gestión de Contenido Digital|Etnografía del Consumo|Storytelling y Guion|"
        "Gestión de Emprendimientos Publicitarios|Análisis y Estrategia de Branding",
        "Laboratorio Transmedia|Técnicas Cuantitativas y Audiencias|Comunicación Electoral y Gubernamental|"
        "Comunicación Estratégica Interna|Estrategia y Creatividad en Medios",
        "Laboratorio de Comunicación Integrada|Taller de Diseño y Plataformas Digitales I|"
        "Seminario de Investigación Publicitaria|Sostenibilidad y Comunicación Estratégica Externa|Analítica y Audiencias Digitales",
        "Clínica Profesional|Taller de Diseño y Plataformas Digitales II|Portafolio y Marca Personal"]),
    ("BACHILLERATO EN ADMINISTRACION Y ECONOMIA", "08/BACHILLERATO-EN-ADMINISTRACION-Y-ECONOMIA_2027.pdf", [  # what is common
        "Introducción a la Matemática|Introducción a las Tecnologías de Información|Introducción a la Economía|"
        "Taller de Habilidades de Gestión|Inglés General I", "Inglés General II", "Inglés General III"]),
]


def filas() -> list[list]:
    periodo = {"+": "semestres {0} y {1}", "~": "verano"}
    return [["CHL", "3", programa, NIVEL.get(programa, "grado"), (n + 1) // 2,
             periodo.get(materia[0], "semestre {0}").format(n, n + 1), materia.lstrip("+~"), BASE + archivo]
            for programa, archivo, semestres in PLANES
            for n, materias in enumerate(semestres, 1) for materia in materias.split("|")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
