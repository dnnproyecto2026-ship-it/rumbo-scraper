"""Plans of studies of 11 careers of the Universidad Alberto Hurtado (Chile, 69) copied by hand from the grid PDF of each career page.

`mallas_uah` only reads the grids made by the university's generator; these have another layout. Not here: optativos, electives,
practices and degree work. Ingeniería Comercial and Educación Básica: only the subjects common to every mención.
Left out: Bachillerato en Humanidades, almost all electives and subjects to choose between.

    python -m rumbo_scraper.paises.mallas_uah_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://admision.uahurtado.cl/wp-content/uploads/"
PREGRADO = {"BACHILLERATO EN FILOSOFIA", "INGENIERIA CIVIL PLAN COMUN"}
PLANES = [  # (programme, address, the subjects of each semester)
    ("DERECHO", "2023/03/uah_Derecho_ad24_2.pdf", [
        "Introducción al Derecho|Teoría Política y Constitucional|Expresión Oral|Escritura Académica e Investigación Jurídica|"
        "Historia de la Cultura Moderna|Inglés I",
        "Introducción al Derecho Privado|Derecho Constitucional I: Derechos Fundamentales|Introducción a la Abogacía|"
        "Teoría General del Derecho|Historia de las Ideologías en Chile|Inglés II",
        "Derecho Civil I: Personas y Bienes|Derecho Constitucional II: Recursos|Derecho Procesal I: Instituciones Procesales|"
        "Teoría de la Justicia|Sociología",
        "Derecho Civil II: Acto Jurídico|Derecho Constitucional III: Orgánico|Derecho Procesal II: Procedimiento Ordinario|"
        "Derecho y Justicia Social|Economía Política",
        "Derecho Civil III: Obligaciones|Derecho Administrativo I: Parte General|"
        "Derecho Procesal III: Jurisdicción Cautelar y Juicio Ejecutivo|Derecho Laboral I: Derecho Individual del Trabajo|"
        "Derecho Económico|Derecho Penal I: Parte General I",
        "Derecho Civil IV: Responsabilidad|Derecho Administrativo II: Parte Especial|Derecho Procesal IV: Recursos|"
        "Derecho Laboral II: Derecho Colectivo del Trabajo|Derecho Comercial I: Regulación del Comercio|"
        "Derecho Penal II: Parte General y Especial",
        "Derecho Civil V: Actos Jurídicos Parte Especial|Derecho Internacional Público|Derecho Procesal V: Proceso Penal|"
        "Derecho Tributario|Derecho Comercial II: Derecho Societario|Derecho Penal III: Parte Especial",
        "Derecho Civil VI: Derecho de Familia y Derecho Sucesorio|Derecho Comparado|Derecho Probatorio|"
        "Ética y Profesiones Jurídicas|Derecho Concursal|Derecho Internacional Privado",
        "Clínica Jurídica I|Método de Análisis de Casos I: Problemas Jurídicos|"
        "Litigación Estratégica I: Teoría del Caso y Litigación Penal|Investigación Jurídica Aplicada",
        "Clínica Jurídica II|Método de Análisis de Casos II: Análisis de Sentencias|"
        "Litigación Estratégica II: Litigación Aplicada y Negociación"]),
    ("PSICOLOGIA", "2023/03/UAH_psicologia_AD24_2.pdf", [
        "Bases Socioculturales de la Psicología|Introducción Histórica a la Psicología|Neurobiología|Filosofía de la Psicología|"
        "Comunicación Académica y Pensamiento Científico|Inglés I",
        "Psicología Social I|Teoría Psicológica I|Neurociencia Cognitiva y Afectiva|Desarrollo Humano en la Infancia|"
        "Taller de Ética y Convivencia Democrática",
        "Psicología Social II|Teoría Psicológica II|Neurociencia Clínica|Desarrollo Humano en la Adolescencia y la Juventud|"
        "Taller de Relaciones Humanas y Desarrollo Personal|Inglés II",
        "Análisis Psicosocial|Teoría Psicológica III|Psicología de la Personalidad|Desarrollo Humano en la Adultez Media y Mayor|"
        "Epistemología y Metodología",
        "Teoría Psicológica IV|Psicopatología y Psiquiatría I|Introducción a la Evaluación Psicológica|Metodología Cuantitativa|"
        "Taller de Desarrollo Profesional y Trabajo en Equipo",
        "Psicología Laboral-Organizacional|Psicología Social-Comunitaria|Psicopatología y Psiquiatría II|Evaluación Psicológica I|"
        "Metodología Cualitativa",
        "Psicología Educacional|Psicología Clínica|Psicopatología Infanto-Juvenil|Evaluación Psicológica II|"
        "Taller de Investigación",
        "Políticas Públicas y Psicología|Diseño y Evaluación de Proyectos de Intervención|Ética y Rol Profesional|"
        "Estrategias de Acompañamiento en Crisis"]),
    ("CONTADOR PUBLICO AUDITOR", "2023/03/UAH_Contador_Publico_Auditor_AD24_2.pdf", [
        "Fundamentos de Contabilidad|Fundamentos de Matemáticas|Fundamentos de Economía|Tecnología Informática I|"
        "Empresas y Sistemas de Información|Expresión Oral y Escrita",
        "Procesos Contables|Derecho Comercial, Laboral e Informático|Álgebra|Micro Economía|Matemáticas Financieras|"
        "Tecnología Informática II",
        "Contabilidad Intermedia|Derecho Tributario I|Cálculo|Finanzas I|Gestión de Personas|Inglés Técnico I",
        "Contabilidad Superior|Derecho Tributario II|Estadística|Gestión de Costos|Análisis y Diseño de Procesos de Negocios BPM",
        "Contabilidad Sectorial|Fundamentos de Auditoría y Control Interno|Planificación Tributaria y Reorganización Empresarial|"
        "Macro Economía|Finanzas II|Bases de Datos",
        "Contabilidad Integrada y Presupuesto|Auditoría de Estados Financieros I|Computación Estadística para Auditoría I|"
        "Planificación Estratégica y Control de Gestión|Inglés Técnico II|Ética General y Empresarial",
        "Gobierno Corporativo, Compliance y RSE|Auditoría de Estados Financieros II|Auditoría Tributaria|"
        "Formulación y Evaluación de Proyectos|Computación Estadística para Auditoría II",
        "Reportes Integrados de Desarrollo Sostenible|Finanzas Corporativas|"
        "Métodos de Investigación para Auditoría Analítica Predictiva|Auditoría de Procesos Tecnológicos"]),
    ("GESTION DE INFORMACION, BIBLIOTECOLOGIA Y ARCHIVISTICA",
     "2023/03/UAH_Gestion_Informacion_Bibliotecologia_Archivistica_AD24_2.pdf", [
        "Introducción a la Bibliotecología|Razonamiento Matemático|Introducción a la Archivística|Sociedad de la Información|"
        "Comunicación Oral y Escrita|Inglés I",
        "Clasificación Bibliográfica|Descripción Bibliográfica I|Introducción a la Administración|"
        "Introducción a las TICs y Ofimática|Inglés II",
        "Análisis de Contenido|Descripción Bibliográfica II|Identificación y Clasificación Archivística I|Bases de Datos",
        "Fuentes y Recuperación de Información|Descripción Archivística|Identificación y Clasificación Archivística II|"
        "Arquitectura de la Información|Administración Pública",
        "Fomento Lector|Repositorios y Metadatos|Valoración y Retención|Desarrollo de Sitios Web|"
        "Gestión Estratégica y de la Calidad|Formulación y Gestión de Proyectos",
        "Educación de Usuarios e Infoalfabetización|Conservación de Soportes Tradicionales|Ética|Automatización de Bibliotecas|"
        "Contabilidad|Gestión del Patrimonio Cultural",
        "Desarrollo de Colecciones Bibliográficas|Preservación Digital|Gestión Documental|Automatización de Archivos|"
        "Derecho de la Información|Estadística Aplicada a la Gestión",
        "Bibliometría|Acceso y Difusión|Sistemas de Gestión Documental|Sistemas y Servicios de Información|Gestión de Personas|"
        "Metodología de la Investigación",
        "Seminario de Investigación Aplicada"]),
    ("PEDAGOGIA EN EDUCACION BASICA", "2023/03/15-pedagogia-en-educacion-basica.pdf", [
        "Taller de Pensamiento Matemático I|Leer y Escribir para Aprender|Inglés I|Lenguaje Artístico Visual|"
        "Enfoques y Teorías Pedagógicas|Desarrollo y Aprendizaje de las Infancias",
        "Taller de Pensamiento Matemático II|Leer y Escribir en la Era de la IA|Inglés II|Lenguaje Artístico Musical|"
        "Filosofía Social|Desarrollo y Aprendizaje de las Juventudes",
        "Lenguaje Artístico Corporal|Lenguaje Artístico Literario y Audiovisual|Convivencia e Inclusión Educativa|"
        "Ciudadanía y Cuidado del Medio Ambiente|Currículum en Educación Básica",
        "Fundamentos Disciplinares de la Matemática y su Enseñanza|Fundamentos Disciplinares del Lenguaje y su Enseñanza|"
        "Fundamentos Disciplinares de las Ciencias Naturales y su Enseñanza|"
        "Fundamentos Disciplinares de las Ciencias Sociales y su Enseñanza|Política Educativa para la Justicia Social",
        "Didáctica de la Matemática I|Didáctica del Lenguaje I|Didáctica de las Ciencias Naturales I|"
        "Didáctica de las Ciencias Sociales I|Evaluación para el Aprendizaje",
        "Didáctica de la Matemática II|Didáctica del Lenguaje II|Didáctica de las Ciencias Naturales II|"
        "Didáctica de las Ciencias Sociales II|Ética Profesional Docente",
        "Bienestar Socioemocional y Jefatura de Curso|Diseño de Experiencias Educativas Colaborativas en Aulas Inclusivas|"
        "IA al Servicio de la Resolución de Problemas Educativos Complejos",
        "Investigación para la Transformación Educativa", "Investigación Didáctica"]),
    ("INGENIERIA COMERCIAL", "2023/03/Ingenieria-Comercial-mencion-Economia-y-Administracion.pdf", [
        "Introducción a la Microeconomía|Matemática I|Introducción a la Administración I|Habilidades de Aprendizaje I|Ética General|"
        "Habilidades de Aprendizaje II",
        "Introducción a la Macroeconomía|Matemática II|Introducción a la Administración II|Contabilidad I|"
        "Habilidades de Aprendizaje III|Inglés I",
        "Microeconomía I|Matemática III|Pensamiento Estratégico|Contabilidad II|Tecnologías de la Información|Inglés II",
        "Macroeconomía I|Matemática IV|Estadística I|Personas y Organizaciones|Marketing I",
        "Microeconomía II|Estadística II|Finanzas I|Habilidades de Aprendizaje IV|Inglés III",
        "Macroeconomía II|Habilidades Profesionales I|Habilidades Profesionales II",
        "Organización Industrial|Finanzas II|Habilidades Profesionales III", "Evaluación de Proyectos",
        "Ética en los Negocios y en la Economía", "Habilidades Profesionales IV"]),
    # The grid prints "Solfeo Superior I" in semesters 7 and 8: the second is II, as in the grid of Mención Canto
    ("INTERPRETACION SUPERIOR EN DIRECCION CORAL", "2023/03/UAH_Interpretacion-Superior-en-Direccion-Coral_ad24.pdf", [
        "Teoría y Solfeo I|Dirección Coral I|Educación de la Voz Cantada I|Práctica Coral I|Piano Funcional I|"
        "Expresión Oral y Escrita I",
        "Teoría y Solfeo II|Dirección Coral II|Educación de la Voz Cantada II|Práctica Coral II|Piano Funcional II|"
        "Expresión Oral y Escrita II",
        "Teoría y Solfeo III|Dirección Coral III|Educación de la Voz Cantada III|Música y Cultura Occidental I|Práctica Coral III|"
        "Instrumento Principal I",
        "Teoría y Solfeo IV|Dirección Coral IV|Educación de la Voz Cantada IV|Música y Cultura Occidental II|Práctica Coral IV|"
        "Instrumento Principal II",
        "Dirección Coral V|Fonética para Cantantes I|Música y Cultura Latinoamericana I|Taller Coral I|Instrumento Principal III|"
        "Oficio Musical I",
        "Dirección Coral VI|Fonética para Cantantes II|Música y Cultura Latinoamericana II|Taller Coral II|"
        "Instrumento Principal IV|Oficio Musical II",
        "Solfeo Superior I|Dirección Coral VII|Fonética para Cantantes III|Seminario de Investigación|Oficio Musical III|Inglés I",
        "Solfeo Superior II|Dirección Coral VIII|Fonética para Cantantes IV|Oficio Musical IV|Inglés II",
        "Dirección Coral IX: Proyecto de Título|Taller de Manejo Grupal|Gestión Cultural",
        "Dirección Coral X: Proyecto de Título|Ética Profesional"]),
    # The grid prints "Expresión Oral y Escrita I" in semesters 1 and 2: the second is II, as in the grid of Dirección Coral
    ("INTERPRETACION SUPERIOR EN MUSICA ANTIGUA", "2023/03/uah_Interpretacion-Superior-en-Musica-Antigua_ad24.pdf", [
        "Instrumento Principal I|Teoría y Solfeo I|Danzas Antiguas I|Introducción a la Música Antigua|Inglés I|"
        "Expresión Oral y Escrita I",
        "Instrumento Principal II|Teoría y Solfeo II|Danzas Antiguas II|Tratados Musicales Históricos|Inglés II|"
        "Expresión Oral y Escrita II",
        "Instrumento Principal III|Teoría y Solfeo III|Música de Cámara I|Bajo Continuo I|Música y Cultura Occidental I",
        "Instrumento Principal IV|Teoría y Solfeo IV|Música de Cámara II|Bajo Continuo II|Música y Cultura Occidental II",
        "Instrumento Principal V|Armonía I|Música de Cámara III|Bajo Continuo III|Música y Cultura Latinoamericana I",
        "Instrumento Principal VI|Armonía II|Música de Cámara IV|Bajo Continuo IV|Música y Cultura Latinoamericana II",
        "Instrumento Principal VII|Análisis I|Recursos de Producción Musical I|Acústica y Temperamentos|Ornamentación|"
        "Seminario de Investigación",
        "Instrumento Principal VIII|Análisis II|Recursos de Producción Musical II|Improvisación",
        "Instrumento Principal IX: Proyecto de Título|Gestión Cultural|Herramientas para la Enseñanza Instrumental",
        "Instrumento Principal X: Proyecto de Título|Ética Profesional"]),
    ("INTERPRETACION SUPERIOR MENCION CANTO",
     "2023/03/Malla_Interpretacio%CC%81n-Superior-Mencio%CC%81n-Canto_2026.pdf", [
        "Teoría y Solfeo I|Canto I|Práctica Coral I|Fonética para Cantantes I|Piano Funcional I|Fisiología Vocal|"
        "Expresión Rítmico Corporal I",
        "Teoría y Solfeo II|Canto II|Práctica Coral II|Fonética para Cantantes II|Piano Funcional II|Expresión Rítmico Corporal II",
        "Teoría y Solfeo III|Canto III|Práctica Coral III|Fonética para Cantantes III|Piano Funcional III|"
        "Música y Cultura Occidental I|Expresión Oral y Escrita I",
        "Teoría y Solfeo IV|Canto IV|Práctica Coral IV|Fonética para Cantantes IV|Piano Funcional IV|"
        "Música y Cultura Occidental II|Expresión Oral y Escrita II",
        "Solfeo Superior I|Canto V|Inglés I|Armonía I|Piano Funcional V|Música y Cultura Latinoamericana|Taller de Artes Escénicas I",
        "Solfeo Superior II|Canto VI|Inglés II|Armonía II|Piano Funcional VI|Taller de Artes Escénicas II",
        "Canto VII|Análisis I|Música de Cámara I|Seminario de Investigación|Artes Escénicas y Ópera I",
        "Canto VIII|Análisis II|Música de Cámara II|Artes Escénicas y Ópera II",
        "Canto IX|Correpetición I|Música de Cámara III|Gestión Cultural|Artes Escénicas y Ópera III",
        "Canto X|Correpetición II|Música de Cámara IV|Ética Profesional|Artes Escénicas y Ópera IV"]),
    ("BACHILLERATO EN FILOSOFIA", "2023/03/Malla_Bachillerato_en_filosofia.pdf", [
        "Filosofía Antigua|Lógica|Idioma I|Expresión Escrita y Metodología", "Filosofía Medieval|Antropología|Idioma II",
        "Filosofía Moderna|Ética|Metafísica",
        "Filosofía Contemporánea|Filosofía Política|Filosofía de la Religión|Teoría del Conocimiento"]),
    # The basic cycle of Ingeniería Civil en Informática: the grid says that it is the Plan Común
    ("INGENIERIA CIVIL PLAN COMUN", "2024/09/ICPC_2025_MallaCurricular.pdf", [
        "Álgebra y Trigonometría|Cálculo Diferencial|Fundamentos de Programación|Sostenibilidad I|Ingeniería y Sociedad|"
        "Introducción a la Ingeniería",
        "Álgebra Lineal|Cálculo Integral|Física I|Sostenibilidad II|Filosofía de la Tecnología",
        "Ecuaciones Diferenciales Ordinarias|Cálculo Multivariable|Física II|Probabilidad y Estadística|"
        "Arte y Creatividad en Ingeniería",
        "Teoría de Sistemas|Electromagnetismo|Fundamentos de Ciencia de Datos|Ingeniería y Políticas Públicas Digitales"]),
]


def filas() -> list[list]:
    return [["CHL", "69", programa, "pregrado" if programa in PREGRADO else "grado", (n + 1) // 2, f"semestre {n}", materia,
             BASE + archivo]
            for programa, archivo, semestres in PLANES
            for n, materias in enumerate(semestres, 1) for materia in materias.split("|")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
