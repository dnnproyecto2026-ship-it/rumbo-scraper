"""Plans of studies of twelve more careers of the Universidad de Concepción (Chile, 87) copied by hand from the grid of each career page.

They are the ones with a grid per campus or per mención, that `mallas_udec` and `mallas_udec_a_mano` leave out. The campuses share the
plan (Los Ángeles only adds an "Evaluación Diagnóstica"), so what is here is what the grids of a career have in common, and the same
for the menciones (Educación General Básica, Tecnología Médica) and for the two degrees of Ingeniería Comercial.
Not here: electives and complementary slots, "Formación General", practices, internships, thesis and titulación.
Geofísica has no grid.

    python -m rumbo_scraper.paises.mallas_udec_pedagogias_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://admision.udec.cl/wp-content/uploads/"
# what every pedagogía shares, by semester
P1, P2, P3, P4 = "Educación, Sociedad y Desarrollo Humano", "La Profesión Docente", "Inclusión y Exclusión Social en Educación", "Psicología Educativa"
P5 = "Teorías y Diseños Curriculares|Análisis Organizacional y Liderazgo Educativo"
P6 = "Evaluación para el Aprendizaje"
P7 = "Fundamentos y Principios Didácticos de la Especialidad|Orientación Educacional"
P8 = "Métodos de la Investigación Educacional|Diseño e Implementación Didáctica en la Especialidad"
PLANES = [  # (programme, level, address, a list of subjects per semester)
    ("INGENIERIA COMERCIAL", "grado", "2020/09/Malla-Ingenieria-Comercial.pdf", [
        "Gestión de Empresas|Cálculo I|Economía I|Álgebra I|Derecho Corporativo I",
        "Gestión de Personas I|Cálculo II|Economía II|Álgebra II|Contabilidad I",
        "Microeconomía I|Cálculo III|Tecnologías de la Información I|Estadística I|Contabilidad II",
        "Macroeconomía I|Cálculo Financiero|Tecnologías de la Información II|Contabilidad de Costos|"
        "Inglés Comunicativo I Nivel Principiante|Estadística II",
        "Finanzas I|Gestión de Marketing I|Derecho Corporativo II|Microeconomía II|Inglés Comunicativo II Nivel Elemental|Métodos Cuantitativos",
        "Finanzas II|Gestión de Operaciones|Econometría I|Macroeconomía II|Inglés Comunicativo III Nivel Básico|Administración Estratégica I",
        "Evaluación de Proyectos|Inglés Comunicativo IV Nivel Básico Alto"]),
    ("PEDAGOGIA EN ARTES VISUALES", "grado", "2020/09/Malla-Pedagogia-ArtesVisuales.pdf", [
        P1 + "|Alfabetización Académica en Pedagogía|Dibujo|Configuración Plano y Espacio|Introducción a la Apreciación Estética|Historia del Arte I",
        P2 + "|Tecnologías de Información en el Aula|Dibujo Figura Humana|Prácticas Plano y Espacio|Introducción a la Estampación|Historia del Arte II",
        P3 + "|Dibujo y Entorno|Introducción a los Lenguajes Pictóricos|Estampación|Arte Moderno",
        P4 + "|Lenguajes Pictóricos|Fotografía Análogo-Digital|Proyectos de Dibujo|Arte Contemporáneo",
        P5 + "|Introducción a los Lenguajes Escultóricos|Fotografía: Procesamiento Digital|Arte Latinoamericano",
        P6 + "|Lenguajes Escultóricos|Diseño y Arquitectura|Arte Chileno I",
        P7 + "|Arte y Patrimonio|Lenguajes Audiovisuales Cine-Video|Arte Chileno II",
        P8 + "|Gestión de Proyectos Educativos Artísticos|Lenguaje Multimedial: Animación|Modelos de Apreciación Estética"]),
    ("PEDAGOGIA EN EDUCACION FISICA", "grado", "2020/09/Malla-Pedagogia-EducacionFisica.pdf", [
        P1 + "|Alfabetización Académica en Pedagogía|Evolución de la Educación Física|Expresión Corporal|"
        "Aptitud Física para el Rendimiento de la Motricidad Humana|Anatomía Humana Funcional",
        P2 + "|Tecnologías de Información en el Aula|Teoría y Práctica de la Motricidad Humana y el Juego|Danzas Tradicionales Chilenas|"
        "Gimnasia Rítmica|Atletismo",
        P3 + "|Aprendizaje de la Motricidad Humana|Natación|Biomecánica del Movimiento Humano|"
        "Fisiología General y Bioenergética de la Actividad Física",
        P4 + "|Actividad Física de Tiempo Libre y en Contacto con la Naturaleza|Desarrollo de las Capacidades Físicas|Fútbol|"
        "Gimnasia Artística|Nutrición para la Actividad Física y la Salud",
        P5 + "|Hándbol|Vóleibol|Administración y Formulación de Proyectos en Actividad Física y Deportiva",
        P6 + "|Promoción y Prescripción de la Actividad Física para la Vida Saludable|Educación Postural y Biotipología|"
        "Fisiología en la Actividad Física",
        P7 + "|Básquetbol|Actividad Física para Grupos Especiales",
        P8 + "|Actividades Físicas y Deportivas Emergentes|Tenis y/o Deportes Afines"]),
    ("PEDAGOGIA EN CIENCIAS NATURALES Y BIOLOGIA", "grado", "2020/09/Malla-Pedagogia-Cs-Natu-Biologia.pdf", [
        P1 + "|Alfabetización Académica|Química General I|Biología Básica y Celular|Matemática I|Introducción a la Geofísica",
        P2 + "|Tecnologías de Información en el Aula|Química General II|Biología Integral|Matemática II|Física I",
        P3 + "|Química Orgánica y Básica|Recursos Naturales|Cálculo en una Variable|Física II",
        P4 + "|Bioquímica|Biología Humana y Salud|Estadística|Ondas y Óptica",
        P5 + "|Zoología|Botánica|Histología Humana", P6 + "|Anatomía Descriptiva|Ecología|Genética General",
        P7 + "|Fisiología Humana I|Biología del Desarrollo|Biología Molecular e Ingeniería Genética",
        P8 + "|Fisiología Humana II|Principios de la Evolución|Fisiología Vegetal|Proyecto Biotecnología en el Aula"]),
    ("PEDAGOGIA EN ESPAÑOL", "grado", "2020/09/Malla-Pedagogia-Espanol.pdf", [
        P1 + "|Obras Clásicas de la Humanidad I|Introducción al Comentario de Textos Narrativos|Lingüística General|Fonética del Español",
        P2 + "|Español Académico para Pedagogía en Español|Obras Clásicas de la Humanidad II|Introducción al Comentario de Textos Líricos|"
        "Morfología|Fonología del Español",
        P3 + "|Literatura Colonial Latinoamericana y Chilena|Introducción al Comentario de Textos Dramáticos-Teatrales|Gramática Oracional I|Semántica",
        P4 + "|Obras Clásicas de la Literatura Hispanoamericana|Temas y Problemas de la Literatura Española Medieval y Clásica|"
        "Gramática Oracional II|Latín",
        P5 + "|Literatura Hispanoamericana Contemporánea|Lingüística del Texto|Historia de la Lengua",
        P6 + "|Temas y Problemas de la Literatura Española: Siglo XIX y XX|Análisis del Discurso y Pragmática|Literatura Europea del Siglo XX|"
        "Aplicaciones Tecnológicas en la Enseñanza del Español",
        P7 + "|Temas y Problemas de Narrativa Chilena|Lingüística Aplicada|Comprensión y Producción del Discurso",
        P8 + "|Temas y Problemas del Teatro Chileno|Temas y Problemas de Poesía Chilena|Sociolingüística"]),
    ("PEDAGOGIA EN INGLES", "grado", "2020/09/Malla-Pedagogia-Ingles.pdf", [
        P1 + "|Alfabetización Académica en Pedagogía|Lengua Inglesa I|Taller de Introducción a la Gramática|Taller de Vocabulario|"
        "Taller de Pronunciación",
        P2 + "|Tecnologías de la Información en el Aula|Lengua Inglesa II|Literatura Infantil y Juvenil en Lengua Inglesa|"
        "Sistema Fonémico de la Lengua Inglesa",
        P3 + "|Lengua Inglesa III|Morfosintaxis: El Sustantivo y sus Estructuras Asociadas|Competencias Literarias en la Lengua Inglesa|"
        "Habla Espontánea",
        P4 + "|Lengua Inglesa IV|Morfosintaxis: El Verbo y sus Estructuras Asociadas|Literatura Contemporánea en Lengua Inglesa|"
        "Cultura de los Pueblos de Habla Inglesa I",
        P5 + "|Lengua Inglesa V|Cultura de los Pueblos de Habla Inglesa II|"
        "Lingüística Aplicada a la Adquisición y al Aprendizaje del Inglés como L2",
        P6 + "|Lengua Inglesa VI|Morfosintaxis: Estructuras Compuestas y Complejas|Entonación de la Lengua Inglesa|"
        "Lingüística Aplicada a la Enseñanza y Evaluación del Inglés como L2",
        P7 + "|Comunicación Oral Avanzada|Comunicación Escrita Avanzada|Teatro en Lengua Inglesa|Análisis del Discurso",
        P8 + "|Comunicación Oral en Contextos Académicos|Comunicación Escrita en Contextos Académicos|"
        "Taller Integrado para el Aprendizaje del Inglés"]),
    ("PEDAGOGIA EN MATEMATICAS", "grado", "2020/09/Malla-Pedagogia-Matematicas.pdf", [
        P1 + "|Tecnologías de la Información en el Aula|Álgebra y Trigonometría|Geometría I|Introducción al Razonamiento Matemático",
        P2 + "|Alfabetización Académica en Pedagogía|Cálculo Diferencial e Integral|Álgebra Lineal|Software Matemático",
        P3 + "|Cálculo en Varias Variables|Matemática Discreta|Enseñanza y Aprendizaje de los Sistemas Numéricos",
        P4 + "|Geometría II|Estructuras Algebraicas|Resolución de Problemas|Multimedios e Hipermedios en Ed. Matemática",
        P5 + "|Educación Matemática I|Estadística|Enseñanza y Aprendizaje de la Geometría para la Enseñanza Media",
        P6 + "|Inferencia Estadística y Muestreo|Enseñanza y Aprendizaje del Álgebra y las Funciones",
        P7 + "|Educación Matemática II|Enseñanza y Aprendizaje de la Estadística y las Probabilidades",
        P8 + "|Resolución de Problemas II|Seminario Historia de la Matemática|Tics en la Enseñanza y Aprendizaje de la Matemática"]),
    ("EDUCACION GENERAL BASICA", "grado", "2026/08/Educacion-Gnral-Basica.pdf", [
        P1 + "|Tecnologías de Información en el Aula|Enseñanza y Aprendizaje de los Números y sus Operaciones|Aprendizaje de Biología Básica|"
        "Desarrollo Lingüístico en Educación Básica",
        P2 + "|Enseñanza y Aprendizaje de las Variaciones Proporcionales|Seres Vivos y su Clasificación|"
        "Didáctica de la Literatura Infantil y Juvenil|Organización del Territorio Nacional",
        P3 + "|Alfabetización Académica en Pedagogía|Formación de la Sociedad Hispanoamericana|Iniciación de la Física|"
        "Didáctica de la Enseñanza Inicial de la Lectura y la Escritura",
        P4 + "|Enseñanza y Aprendizaje de la Geometría|Iniciación a la Química para la Educación Básica|"
        "Enseñanza y Aprendizaje de la Estadística y las Probabilidades|Origen y Evolución del Estado Chileno",
        "Teorías y Diseños Curriculares|Educación Física y su Didáctica",
        "Diseño e Implementación Didáctica en la Educación Básica|Lenguaje Artístico en Educación Básica",
        "Evaluación para el Aprendizaje|Análisis Organizacional y Liderazgo Educativo",
        "Métodos de la Investigación Educacional|Orientación Educacional"]),
    ("TECNOLOGIA MEDICA", "grado", "2026/07/Tecnologia-Medica.pdf", [
        "Anatomía|Biología Celular y Genética|Introducción a la Tecnología Médica|Matemática|Química General",
        "Embriología Humana e Histología|Física General|Inglés Comunicativo I Nivel Básico|Psicología del Desarrollo|Química Orgánica",
        "Introducción a la Bioética|Bioquímica y Biología Molecular|Fisiología|Infecciones Asociadas a la Atención en Salud y Bioseguridad|"
        "Inglés Comunicativo II Nivel Básico|Inmunología y Virología",
        "Bioestadística|Fisiopatología y Farmacología|Microbiología y Parasitología|Taller de Innovación Social|"
        "Comunicación Científica para Tecnología Médica",
        "Fundamentos de Enfermería|Salud Pública", "Bioética y Desarrollo Profesional",
        "Gestión en Salud y Aseguramiento de la Calidad|Vinculación con la Comunidad", "Metodología de la Investigación"]),
    ("TRADUCCION/INTERPRETACION EN IDIOMAS EXTRANJEROS", "grado", "2020/09/Malla-Traduccion-Interpretacion.pdf", [
        "Lengua Extranjera A I|Lengua Extranjera B I|Lingüística General|Literatura Universal en Lengua Española|Lengua Española|"
        "Nueva Tecnologías de Información",
        "",
        "Lengua Extranjera A II|Lengua Extranjera B II|Lingüística del Texto|Introducción a la Literatura en Lengua Extranjera A",
        "Latín y Raíces Griegas|Introducción a la Literatura en Lengua Extranjera B",
        "Lengua Extranjera A III|Lengua Extranjera B III|Translatología|Literatura en Lengua Extranjera A|"
        "Metodología y Práctica Traducción Lengua Extranjera A I|Metodología y Práctica Traducción Lengua Extranjera B I",
        "Terminología|Literatura en Lengua Extranjera B",
        "Lengua Extranjera A IV|Lengua Extranjera B IV|Metodología y Práctica Traducción Lengua Extranjera A II|"
        "Metodología y Práctica Traducción Lengua Extranjera B II|Iniciación Traducción Inversa",
        "Metodología Investigación|Práctica Traducción Inversa",
        "Técnicas Interpretación Consecutivas/simultáneas (Unilateral Lengua Extranjera A/B)|"
        "Técnicas Interpretación Consecutivas/simultáneas (Bilateral Lengua Extranjera A/B)|Técnica de Expresión Oral|Mnemotecnia y Notación",
        "Lenguaje y Memoria"]),
    ("BACHILLERATO EN CIENCIAS E INNOVACION", "pregrado", "2025/08/Bachillerato-en-Ciencias-1.pdf", [
        "Matemáticas I|Química General I|Biología General|TIC e IA para la Ciencia e Innovación|Liderazgo Transformacional",
        "Matemáticas II|Química General II|Física General|Coaching Vocacional|Metodologías de Innovación y Creatividad",
        "Innovación y Emprendimiento en Ciencias", "Ecosistema Emprendedor y Proyectos de Innovación"]),
    ("INGENIERIA CIVIL-PLAN COMUN", "pregrado", "2025/09/Ing-Civil-Plan-Comun.pdf", [
        "Introducción a la Ingeniería Plan Común|Álgebra I Aplicado a la Ingeniería|Cálculo I Aplicado a la Ingeniería|Física I|Química General I",
        "Introducción a la Innovación en Ingeniería|Álgebra II Aplicado a la Ingeniería|Cálculo II Aplicado a la Ingeniería|Física II|"
        "Química General II"]),
]
ANUALES = {"Lingüística General", "Literatura Universal en Lengua Española", "Lengua Española"}  # and every "Lengua Extranjera ... <number>"


def periodo(programa: str, materia: str, n: int) -> str:
    if programa.startswith("TRADUCCION"):
        if materia.startswith("Técnicas Interpretación"):
            return "semestres 9 a 12"  # the same two boxes in the fifth year and in the sixth
        if materia in ANUALES or (n % 2 and "Lengua Extranjera" in materia and materia.endswith(("I", "V"))):
            return f"semestres {n} y {n + 1}"
    return f"semestre {n}"


def filas() -> list[list]:
    return [["CHL", "87", programa, nivel, (n + 1) // 2, periodo(programa, materia, n), materia, BASE + url]
            for programa, nivel, url, semestres in PLANES for n, materias in enumerate(semestres, 1) for materia in materias.split("|") if materia]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
