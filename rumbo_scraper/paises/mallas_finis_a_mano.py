"""Plans of studies of seventeen careers of the Universidad Finis Terrae (Chile, 2) copied by hand from the grid of each career page.

`mallas_finis` discards these grids: text outside the boxes, headings it cannot read or a PDF without text. Not here: electives,
minors, practices, internships, thesis and the subjects of a mención (only what is common to all of them).

    python -m rumbo_scraper.paises.mallas_finis_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://admision.finis.cl/wp-content/uploads/2026/"
VIDA, PERSONA = "Identidad Personal y Proyecto de Vida", "Persona y Trascendencia|Inglés II"
# "+" before a subject: its box covers this semester and the next one.
TALLER = "+Taller de Pensamiento, Comunicación y Arte"
PLANES = [  # (programme, address, the subjects of each semester)
    ("ACTUACION Y CREACION TEATRAL", "05/malla-actuacion.pdf", [
        f"Taller Integrado I: Percepción|Estudios Teatrales I: Percepción|Historia del Teatro|{VIDA}|{TALLER}",
        "Taller Integrado II: Realismo|Estudios Teatrales II: Realismo|Dramaturgia|Antropología",
        "Taller Integrado III: Teatralidad|Estudios Teatrales III: Teatralidad|Diseño Escénico|Ética|Inglés I",
        f"Taller Integrado IV: Epicidad|Estudios Teatrales IV: Epicidad|Dirección Escénica|{PERSONA}",
        "Laboratorio Integrado I: Giro Performativo|Investigación Artística I: Giro Performativo|Musical Theatre",
        "Laboratorio Integrado II: Autoría|Investigación Artística II: Autoría|Teatro Aplicado",
        "Taller de Actuación Audiovisual: Micrófono", "Taller de Actuación Audiovisual: Cámara"]),
    ("ARQUITECTURA", "06/Arquitectura.pdf", [
        "Taller I: Iniciación y Fundamentos|Geometría Descriptiva|Construcción Espacial I|De Territorio a Ciudad I|"
        f"Introducción a la Arquitectura|Antropología|{TALLER}",
        "Taller II: Experimentación Proyectual Situada|Lenguaje Planimétrico (CAD)|Construcción Espacial II|"
        f"De Territorio a Ciudad II|Arquitectura y Modernidad|{VIDA}",
        "Taller III: Materia, Estructura y Forma|Modelos Estructurales|Lenguaje Digital|Materiales|"
        "Arquitectura en Latinoamérica|Ética|Inglés I",
        "Taller IV: Programa y Colectividad|Materia y Forma|Representación Contemporánea|Ciudad, Patrimonio y Comunidad|"
        f"Paradigma Contemporáneo|{PERSONA}",
        "Taller V: Arquitectura, Territorio y Ambiente|Laboratorio Material I|Representación Territorio|"
        "Operación Sostenible Territorio",
        "Taller VI: Ciudad y Vivienda|Laboratorio Material II|Representación Ciudad|Operación Sostenible Ciudad|"
        "Laboratorio Investigación I",
        "Taller VII: Proyecto Avanzado|Creación Contemporánea I: Tecnología e Innovación Cultural|Política Pública|"
        "Laboratorio Investigación II",
        # The box repeats "Creación Contemporánea I"; the note at the foot names the second one.
        "Taller VIII: Proyecto Complejo|Creación Contemporánea II|BIM|Procesos y Gestión Profesional",
        "Taller IX: Laboratorio de Vinculación Aplicada|Seminario de Investigación"]),
    ("CIENCIA POLITICA", "05/malla-ciencia-politica.pdf", [
        "Introducción a la Filosofía|Historia de la Sociedad Moderna|Introducción a Ciencia Política|Introducción a la Sociología|"
        f"Fundamentos de la Investigación Social: Cualitativa y Cuantitativa|{VIDA}|{TALLER}",
        "Introducción a la Psicología Social|Historia Social y Política de Chile|Teoría Política Clásica y Moderna|"
        "Teoría Sociológica Clásica|Diseño de Investigación Social Cualitativa y Cuantitativa|Antropología",
        "Introducción a la Economía|Historia Social y Política Latinoamericana|Introducción a la Política Comparada|"
        "Teoría Sociológica Moderna I|Estadística Social I: Descriptiva, Tendencia Central|Ética|Inglés I",
        "Taller de Integración|Uso Práctico y Ético de la Inteligencia Artificial para las Ciencias Sociales|Chile Contemporáneo|"
        "Teoría Sociológica Moderna II|Estadística Social II: Inferencia y Regresiones|"
        f"Instrumentos de la Investigación Cualitativa|{PERSONA}",
        "Políticas Públicas|Fundamentos Contemporáneos de Teoría Política y Democracia|Diseño y Análisis de Encuestas Políticas|"
        "Análisis Cualitativo Aplicado|United States and Latin America",
        "Formulación de Proyectos Sociales|Instituciones Políticas|Ciencia de Datos Políticos|"
        "Métodos Mixtos en Investigación Política|Europe and Africa",
        "Evaluación de Proyectos Sociales|Comportamiento Político y Opinión Pública|Big Data|Asia and Middle East",
        "Ética de la Investigación Social|Gestión y Visualización de Datos"]),
    ("INGENIERIA CIVIL BIOMEDICA", "05/malla-ingenieria-civil-biomedica.pdf", [
        f"Matemática|Química General|Introducción a la Física|Introducción a la Ingeniería Biomédica|Antropología|{TALLER}",
        f"Cálculo Diferencial|Química Orgánica|Mecánica|Biología Celular|{VIDA}",
        "Álgebra Lineal|Cálculo Integral|Electricidad y Magnetismo|Programación|Bioquímica|Ética|Inglés I",
        "Ecuaciones Diferenciales|Cálculo Vectorial|Programación Biomédica|Curso Integrado Anatomía/Fisiología I|" + PERSONA,
        "Ondas y Calor|Electrónica Análoga y Digital|Electrotecnia|Administración e Ingeniería Económica|"
        "Research Proposal Preparation|Estadística Aplicada a la Salud|Curso Integrado Anatomía/Fisiología II",
        "Mecánica de Fluidos|Microcontroladores e Interfaces|Bases de Datos Biomédicas y Estándares de Salud|"
        "Logística y Procesos en Salud|Innovation Project Formulation|Curso Integrado Anatomía/Fisiología III|"
        "Introducción a la Genética",
        "Instrumentación y Equipo Clínico|Procesamiento de Señales e Información Biomédica|Evaluación de Proyectos|"
        "Biomateriales|Biofísica",
        "Herramientas de Diseño y Fabricación Digital|Procesamiento de Imágenes|Inteligencia Artificial|Bioética|"
        "Biomecánica y Ortopedia|Taller de Investigación y Desarrollo",
        "Telemedicina y Telemetría|Visualización Avanzada en Biomedicina y Diseño de Interfaces|"
        "Inteligencia Artificial en Procesamiento de Imágenes"]),
    ("INGENIERIA CIVIL EN INTELIGENCIA ARTIFICIAL Y REALIDAD VIRTUAL",
     "05/ingenieria-civil-en-inteligencia-artificial-y-realidad-virtual.pdf", [
        "Matemática|Introducción a la Ingeniería Interdisciplinar|Fundamentos de Interacción Humano-Máquina I|"
        f"Taller I: Arte y Estética|Introducción a la Programación|Antropología|{TALLER}",
        f"Cálculo Diferencial|Álgebra|Diseño e Ilustración|Taller II: Narrativa|Paradigmas de Programación|{VIDA}",
        "Cálculo Integral|Álgebra Lineal|Programación en Entornos Interactivos I|Taller III: Prototipado y Fabricación Digital|"
        "Estructura de Datos y Algoritmos|Ética|Inglés I",
        "Cálculo Vectorial|Mecánica|Programación en Entornos Interactivos II|Fundamentos de Interacción Humano-Máquina II|"
        f"Arquitectura y Sistemas Operativos|{PERSONA}",
        "Ecuaciones Diferenciales|Ondas y Calor|Probabilidad y Estadística|Modeling and Animation|"
        "Inteligencia Artificial y Machine Learning I|Redes de Comunicación para Computación|Proyecto I Software Interactivo",
        "Electrónica|Análisis y Procesamiento de Señales|Desarrollo de Realidad Extendida I|Computación Evolutiva|"
        "Inteligencia Artificial y Machine Learning II|Bases de Datos y Desarrollo en la Nube",
        "Mecatrónica|Reinforcement Learning|Desarrollo de Realidad Extendida II|Deep Learning I|High-Performance Computing|"
        "Large Language Models I",
        "Ingeniería Económica y Evaluación de Proyectos|Robótica e IoT|Deep Learning II|Simulación Computacional|"
        "Ingeniería de Software|Proyecto II Virtualización e Inteligencia Artificial",
        "Computer Vision|Large Language Models II"]),
    ("INGENIERIA CIVIL INFORMATICA Y TELECOMUNICACIONES", "05/malla-ingenieria-civil-informatica.pdf", [
        f"Matemática|Química|Introducción a la Ingeniería|Programación|Taller de Herramientas Computacionales|Antropología|{TALLER}",
        f"Cálculo Diferencial|Álgebra|Mecánica|Introducción a la Electricidad|Programación Avanzada|{VIDA}",
        "Cálculo Integral|Álgebra Lineal|Ondas y Calor|Matemáticas Discretas|Estructura de Datos y Algoritmos|Ética|Inglés I",
        f"Cálculo Vectorial|Ecuaciones Diferenciales|Electrónica de Circuitos|Base de Datos|{PERSONA}",
        "Probabilidad y Estadística|Sistemas Digitales|Arquitectura de Computadores|Ingeniería de Software I|"
        "Teoría de la Computación",
        "Teoría Organizacional|Análisis y Procesamiento de Señales|Redes de Computadores|Sistemas Operativos|Ciencia de Datos",
        "Ingeniería Económica|Comunicaciones Digitales|Business Information Systems|Ingeniería de Software II|"
        "Inteligencia Artificial",
        "Evaluación de Proyectos|Procesamiento Digital de Información|Business Intelligence|Innovación y Emprendimiento|"
        "Machine Learning",
        "Robótica|Minería de Datos"]),
    ("INGENIERIA COMERCIAL", "05/malla-ingenieria-comercial.pdf", [
        f"Fundamentos Matemáticos|Introducción a la Economía|Management|Contabilidad|Taller en Business Analytics I|Antropología|{TALLER}",
        f"Métodos Matemáticos I|Microeconomía I|Marketing I|Contabilidad Financiera|{VIDA}",
        "Métodos Matemáticos II|Microeconomía II|Marketing II|Taller en Business Analytics II|Ética|Inglés I",
        f"Métodos Matemáticos III|Estadística I|Macroeconomía I|Costos y Decisiones|{PERSONA}",
        "Métodos Matemáticos IV|Estadística II|Macroeconomía II|Administración Financiera|Taller en Business Analytics III",
        "Econometría|Aspectos Legales y Tributarios|Investigación de Mercado|Gestión de Talento y Desempeño Organizacional|"
        "Finanzas Corporativas",
        "Análisis Económico|Gestión de Operaciones|Experiencia Cliente|Dirección Estratégica|"
        "Preparación y Evaluación de Proyectos",
        "Economía Internacional|Taller de Habilidades Laborales|Juego de Negocios|International Business|"
        "Emprendimiento, Sostenibilidad y Ética"]),
    ("KINESIOLOGIA", "05/malla-kinesiologia.pdf", [
        f"Anatomía General|Ciencias Biológicas|Introducción a la Kinesiología|Bases para la Formación Profesional|{VIDA}|{TALLER}",
        "Anatomía Neuromusculoesquelética|Bioquímica|Bases Físicas y Mecánicas del Movimiento Humano|"
        "Psicología y Habilidades Relacionales|Antropología",
        "Fisiología Articular y Disfunciones del Movimiento|Neurociencias Aplicadas al Movimiento Humano|Fisiología Humana|"
        "Herramientas de Investigación I|Ética|Inglés I",
        "Deterioro y Disfunción Musculoesquelética|Ciclo Vital y Psicomotricidad|Fisiopatología y Farmacología|"
        f"Fisiología del Ejercicio|{PERSONA}",
        "Valoración y Razonamiento Musculoesquelético|Valoración y Razonamiento en Neurokinesiología|"
        "Valoración y Razonamiento en Cardiorrespiratorio|Fisiología Clínica del Ejercicio|Herramientas de Investigación II",
        "Intervención y Razonamiento Musculoesquelético I|Agentes Físicos|Intervención y Razonamiento en Neurokinesiología I|"
        "Intervención y Razonamiento en Cardiorrespiratorio I|Actividad Física y Salud|Salud Pública y Kinesiología",
        "Intervención y Razonamiento Musculoesquelético II|Intervención y Razonamiento en Neurokinesiología II|"
        "Intervención y Razonamiento en Cardiorrespiratorio II|Ergonomía y Salud Ocupacional|Administración en Salud",
        "Kinesiología Dermatofuncional|Gerontokinesiología|Urgencias y Reanimación|Kinesiología Deportiva"]),
    ("LICENCIATURA EN ARTES VISUALES", "05/malla-artes-visuales.pdf", [
        "+Dibujo Introducción al Pensamiento Artístico: Prehistoria - Primera Modernidad|+Fotografía|+Iniciación a la Escultura|"
        f"+Iniciación al Grabado|+Iniciación a la Pintura|{VIDA}|{TALLER}",
        "Antropología",
        "Dibujo Figura Humana I: Romanticismo - Postimpresionismo|Video Expandido|Estética|Escultura I|Grabado I|Pintura I|"
        "Ética|Inglés I",
        "Dibujo Figura Humana II: Vanguardias - Postvanguardias|Entornos Virtuales|Semiótica|Taller de Color|" + PERSONA,
        "Dibujo Espacio y Contexto: Prácticas y Teorías Contemporáneas I|Interfaz I|Estudio de Campo",
        "Dibujo Espacio y Contexto: Prácticas y Teorías Contemporáneas II|Interfaz II|Investigación-Creación Artística",
        "Dibujo y Experimentaciones: Arte Latinoamericano|+Proyecto de Ensayo Crítico|Art Process",
        "Apoyo Multimedial"]),
    ("MEDICINA", "04/DIGITAL-MALLA-MEDICINA-2027.pdf", [
        f"Anatomía I|Biología Celular|Química - Física|Orientación a los Estudios Médicos|{VIDA}|{TALLER}",
        "Anatomía II|Biología Molecular y Genética|Bioquímica - Biofísica|Habilidades Clínicas I|Antropología",
        "Histología|Embriología Humana|Fisiología I|Habilidades Clínicas II|Microbiología I|"
        "Metodología de la Investigación Médica I|Ética|Inglés I",
        f"Integrado de Ciencias Básicas|Neurociencias|Fisiología II|Semiología I|Microbiología II|{PERSONA}",
        "Semiología II|Patología I|Fisiopatología I|Farmacología I|Psicología Médica",
        "Semiología III|Patología II|Fisiopatología II|Farmacología II",
        "Bioética|Epidemiología|Integrado de Medicina Interna I",
        "Salud Pública / Administración|Metodología de la Investigación Médica II|Integrado de Medicina Interna II",
        "Medicina Legal I|Cirugía General|Especialidades Quirúrgicas|Psiquiatría I",
        "Medicina Legal II|Obstetricia y Ginecología|Pediatría|Psiquiatría II",
        "", "", "+Integrado de Conocimientos en Medicina"]),
    ("NUTRICION Y DIETETICA", "05/malla-nutricion-dietetica.pdf", [
        f"Anatomía|Química General y Orgánica|Biología Celular|Introducción a la Nutrición|{VIDA}|{TALLER}",
        "Bioquímica|Microbiología y Parasitología|Nutrición Básica I|Alimentos|Elementos de Bioestadística|Antropología",
        "Fisiología|Higiene y Control de Alimentos|Nutrición Básica II|Técnicas Dietéticas I|Epidemiología|Ética|Inglés I",
        "Fisiopatología|Evaluación del Estado Nutricional I|Elementos de Psicología|Técnicas Dietéticas II|Salud Pública|" + PERSONA,
        "Farmacología|Evaluación del Estado Nutricional II|Dietética en el Curso de la Vida|"
        "Análisis Químico y Tecnología de Alimentos|Gestión de Proyectos y Educación Alimentaria",
        "Metodología de la Investigación I|Dietoterapia Pediátrica I|Dietoterapia del Adulto y Adulto Mayor I|"
        "Administración y Gestión de Sistemas de Alimentación I|Nutrición Comunitaria",
        "Metodología de la Investigación II|Dietoterapia Pediátrica II|Dietoterapia del Adulto y Adulto Mayor II|"
        "Administración y Gestión de Sistemas de Alimentación II",
        "Integrado en Atención Nutricional|Innovación y Desafíos en la Industria Alimentaria"]),
    ("ODONTOLOGIA", "05/malla-odontologia.pdf", [
        "+Fundamentos Integrados en Ciencias para la Odontología|+Anatomía Humana Normal|Salud Pública I|+Módulo Integrador I|"
        f"{VIDA}|{TALLER}",
        "Salud Pública II|Antropología",
        "+Ciencias Biomédicas Aplicadas a la Odontología|Fisiología General|Salud Familiar|+Módulo Integrador II|"
        "+Simulación Clínica I|Ética|Inglés I",
        f"Fisiología Oral|{PERSONA}",
        "Communication Skills in Academic English and Research I|Medicina Interna para la Odontología|+Imagenología|"
        "+Módulo Integrador III|+Simulación Clínica II",
        "Medicina Estomatológica",
        "Epidemiología|+Clínica de Cirugía Bucal I|+Clínica Preventiva y Conservadora I|+Clínica de Rehabilitación Oral I|"
        "+Clínica de Odontopediatría I",
        "Medicina Legal Odontológica",
        "Communication Skills in Academic English and Research II|Gestión Pública y Privada de la Odontología|"
        "+Clínica de Cirugía Bucal II|+Clínica Preventiva y Conservadora II|+Clínica de Rehabilitación Oral II|"
        "+Clínica de Odontopediatría II",
        "Metodología de la Investigación",
        "+Proyecto de Investigación y Comunicación Científica"]),
    ("PEDAGOGIA EN EDUCACION BASICA", "06/22.10_WEB_FT-Pedag_Basica.pdf", [
        "Teorías del Aprendizaje|Psicología del Desarrollo|Artes Escénicas|Desarrollo Psicomotriz|"
        f"Lenguaje y su Didáctica I: Literatura Infantil y Desarrollo de la Oralidad|{VIDA}|{TALLER}",
        "Diseño Curricular y de Procesos Evaluativos|Ciencias Sociales y su Didáctica I: Formación Ciudadana|"
        "Matemática y su Didáctica I: Números y Operaciones|Ciencias Naturales y su Didáctica I: Materia|Antropología",
        "Neurociencias y Educación Inclusiva|Lenguaje y su Didáctica II: Literacidad Inicial|"
        "Matemática y su Didáctica II: Geometría y Medición|Ética|Inglés I",
        "Contexto Sociocultural y el Rol de la Familia en Educación|Ambientes Propicios para el Aprendizaje|"
        "Ciencias Sociales y su Didáctica II: Geografía|Ciencias Naturales y su Didáctica II: Tierra y Universo|" + PERSONA,
        "Liderazgo Pedagógico y Desarrollo Profesional|Artes Musicales|Lenguaje y su Didáctica III: Comprensión Textual|"
        "Matemática y su Didáctica III: Patrones y Álgebra",
        "Innovación para el Aprendizaje|Ciencias Sociales y su Didáctica III: Historia de Chile|"
        "Lenguaje y su Didáctica IV: Producción Textual|Ciencias Naturales y su Didáctica III: Fuerza y Energía",
        "Seminario de Investigación I|Artes Visuales|Ciencias Sociales y su Didáctica IV: Historia Latinoamericana|"
        "Matemática y su Didáctica IV: Datos y Probabilidades|Ciencias Naturales y su Didáctica IV: Seres Vivos",
        "Seminario de Investigación II|Tecnología e Innovación"]),
    ("PEDAGOGIA EN EDUCACION PARVULARIA", "05/malla-educacion-parvularia.pdf", [
        f"Teorías del Aprendizaje|Psicología del Desarrollo|Lenguajes Artísticos I|Juego en la Primera Infancia|{VIDA}|{TALLER}",
        "Diseño Curricular y de Procesos Evaluativos|Lenguajes Artísticos II|Fundamentos y Didáctica Lenguaje 0-3 años|Antropología",
        "Neurociencias y Educación Inclusiva|Fundamentos y Didáctica Matemáticas 0-3 años|"
        "Fundamentos y Didáctica Lenguaje 3-6 años|Ética|Inglés I",
        "Contexto Sociocultural y el Rol de la Familia en Educación|Ambientes Propicios para el Aprendizaje|"
        f"Fundamentos y Didáctica Matemáticas 3-6 años|Fundamentos y Desarrollo Ciencias Naturales|{PERSONA}",
        "Liderazgo Pedagógico y Desarrollo Profesional|Convivencia y Ciudadanía|Modalidades Investigativas",
        "Innovación para el Aprendizaje|Interacciones Pedagógicas|Fundamentos y Desarrollo Ciencias Sociales",
        "Seminario de Investigación I|Competencias Docentes|Desarrollo Personal, Corporal y Social",
        "Seminario de Investigación II|Metodologías de los Procesos Educativos|Didáctica Entorno Natural y Social"]),
    ("PERIODISMO Y COMUNICACION", "05/malla-periodismo.pdf", [
        "+Lenguaje y Expresión Escrita|+Taller de Actualidad y Dieta Informativa I|Noticias|Taller de Herramientas I|"
        f"Fotografía e Imagen Periodística|Instituciones y Procesos Políticos|{VIDA}|{TALLER}",
        "Taller de Noticias|Taller de Herramientas II|Lenguaje Audiovisual|Instituciones y Procesos Económicos|Antropología",
        "Locución y Expresión Oral|+Taller de Actualidad y Dieta Informativa II|Entrevistas y Perfiles|Periodismo Digital|"
        "Periodismo Audiovisual|Teoría de la Comunicación|Ética|Inglés I",
        "Reportajes|Taller de Periodismo Digital|Taller de Periodismo Audiovisual|Ética y Legislación de la Comunicación|"
        f"Chile Contemporáneo|{PERSONA}",
        "Comunicación en Primera Persona I|Periodismo Sonoro|Social Media y Métricas|Reportaje Audiovisual|"
        "Opinión Pública y Estadística|United States and Latin America|Comunicación Estratégica",
        "Comunicación en Primera Persona II|Taller de Periodismo Sonoro|Periodismo de Datos|Metodologías de la Investigación|"
        "Europe and Africa|Plan de Comunicación Institucional",
        "Narrativa Transmedia|Seminario de Investigación I|Asia and Middle East",
        "Seminario de Investigación II"]),
    ("PSICOLOGIA", "05/malla-psicologia.pdf", [
        "Introducción a la Investigación Científica|Raíces Históricas de la Psicología|Procesos Psicológicos Básicos|"
        f"Psicología del Desarrollo I|Bases Biológicas de la Persona|Principios de la Naturaleza|{TALLER}",
        "Metodología Cuantitativa de Investigación I|Historia de la Psicología|Introducción a la Psicopatología|"
        "Psicología del Desarrollo II|Procesos Neuropsicológicos|Principios del Viviente",
        "Metodología Cuantitativa de Investigación II|Teoría Sistémica|Teoría Humanista|Psicopatología Infantil I|"
        "Psicología del Desarrollo III|Taller de Autoconocimiento|Antropología|Inglés I",
        "Metodología Cualitativa de Investigación|Teoría Psicoanalítica|Teoría Cognitivo-conductual|Psicopatología Infantil II|"
        "Psicopatología Adultos|Mentoría I|Neuropatología y Psicofarmacología|Afectividad Humana|Inglés II",
        "Evaluación de Procesos Cognitivos|Entrevista Clínica Adultos|Teorías de la Personalidad|Psicología Educacional I|"
        "Psicología Organizacional I|Mentoría II|Estructura de la Subjetividad|Persona y Trascendencia",
        "Evaluación de la Personalidad|Psicodiagnóstico Infanto-Juvenil|Psicología Educacional II|Psicología Organizacional II|"
        "Taller: La Persona del Psicólogo|Ética",
        "+Desarrollo de Proyecto de Investigación|Estrategias Psicoterapéuticas Humanistas|Estrategias Psicoterapéuticas Sistémicas|"
        "Estrategias Psicoterapéuticas Infanto-Juvenil|Psicopatología y Mal Moral",
        "Estrategias Psicoterapéuticas Cognitivo-Conductual|Estrategias Psicoterapéuticas Psicoanalíticas|"
        "Seminario de Integración Clínica|Ser Familiar"]),
    ("SOCIOLOGIA", "05/malla-sociologia.pdf", [
        "Introducción a la Filosofía|Historia de la Sociedad Moderna|Introducción a Ciencia Política|Introducción a la Sociología|"
        f"Fundamentos de la Investigación Social: Cualitativa y Cuantitativa|{VIDA}|{TALLER}",
        "Introducción a la Psicología Social|Historia Social y Política de Chile|Teoría Política Clásica y Moderna|"
        "Teoría Sociológica Clásica|Diseño de Investigación Social Cualitativa y Cuantitativa|Antropología",
        "Introducción a la Economía|Historia Social y Política Latinoamericana|Introducción a la Política Comparada|"
        "Teoría Sociológica Moderna I|Estadística Social I: Descriptiva, Tendencia Central|Ética|Inglés I",
        "Taller de Integración|Chile Contemporáneo|Teoría Sociológica Moderna II|"
        f"Estadística Social II: Inferencia y Regresiones|Instrumentos de la Investigación Cualitativa|{PERSONA}",
        "Políticas Públicas|Teoría Sociológica Contemporánea I|Social Data Science|Análisis Cualitativo I",
        "Formulación de Proyectos Sociales|Teoría Sociológica Contemporánea II|Taller de Medición Social por Medio de Encuestas|"
        "Análisis Cualitativo II|Curso de Profesionalización: Asesorías y Consultorías",
        "Evaluación de Proyectos Sociales|Sociología de la Educación|Análisis de Mercado y Opinión Pública|Big Data",
        "Sociología de la Familia|Ética de la Investigación Social|Gestión y Visualización de Datos"]),
]


def filas() -> list[list]:
    return [["CHL", "2", programa, "grado", (n + 1) // 2, f"semestres {n} y {n + 1}" if materia[0] == "+" else f"semestre {n}",
             materia.lstrip("+"), BASE + archivo]
            for programa, archivo, semestres in PLANES
            for n, materias in enumerate(semestres, 1) for materia in materias.split("|") if materia]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
