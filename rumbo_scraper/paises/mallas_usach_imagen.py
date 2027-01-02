"""Plans of studies of six careers of the Universidad de Santiago de Chile (USACH, 71) whose leaflet is a picture, copied by hand.

`usach` reads the leaflets with text; these (second page of the PDF each page of admision.usach.cl/carreras links) are drawings.
Not here: electives, Formación Integral, practices and rotations, degree seminars and projects.
Left out: Pedagogía en Educación General Básica (its leaflet says the plan is pending approval) and Bachillerato en Ciencias y
Humanidades (its second semester depends on the line chosen). The slips of the grids (Ingles II, Estratégias, Ssistencias) are corrected.

    python -m rumbo_scraper.paises.mallas_usach_imagen SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://admision.usach.cl/sites/default/files/"
PLANES = [  # (programme, address, a list of subjects per semester)
    ("GESTION DE PERSONAS", "2026-12/16112_GESTION%20DE%20PERSONAS.pdf", [
        "Introducción a la Gestión de Personas|Administración|Psicología General|Matemáticas I|Uso de Recursos de Información|Inglés I",
        "Formación Ciudadana|Economía de Negocios|Procesos Cognitivos y Afectivos|Matemáticas II|"
        "Ofimática Aplicada a la Gestión de Personas|Inglés II",
        "Gestión I Bienestar y Calidad de Vida|Estrategia Organizacional|Neurociencia|Métodos Cuantitativos I|"
        "Introducción a la Programación Aplicada|Inglés III",
        "Gestión II Capacitación|Responsabilidad Social y Sustentabilidad|Taller de Integración GP|Métodos Cuantitativos II|"
        "Procesamiento y Bases de Datos|Inglés IV",
        "Gestión III Reclutamiento y Selección|Contabilidad|Antropología del Trabajo|Metodología Investigación Cuantitativa|"
        "Visualización Minería de Datos|Legislación Laboral I",
        "Gestión IV Compensación y Desempeño|Finanzas y Presupuesto|Psicología Laboral|Metodología Investigación Cualitativa|"
        "Machine Learning|Legislación Laboral II",
        "Remuneraciones y ERP|Formación y Evaluación de Proyectos de Personas|Sociología del Trabajo|Transformación Digital|"
        "Machine Learning Avanzado|Cambio Organizacional",
        "Control de Gestión|Relaciones Laborales|Comunicación y Negociación|Proyecto de Analítica de Personas|"
        "Gestión de la Innovación"]),
    ("INGENIERIA ESTADISTICA", "2026-09/16048_INGENIERI%CC%81A%20ESTADISTICA_100.pdf", [
        "Introducción a la Probabilidad y Estadística|Cálculo I|Álgebra I|Taller de Desarrollo de Habilidades",
        "Cálculo de Probabilidades|Cálculo II|Álgebra II|Computación I|Inglés I|Técnicas de la Expresión Oral y Escrita",
        "Teoría de Probabilidad|Cálculo III|Introducción a las Ciencias de la Ingeniería|Computación II|Inglés II",
        "Inferencia Estadística|Estadística Bayesiana|Métodos Numéricos|Computación III|Inglés III",
        "Muestreo|Modelos Lineales|Estadística No Paramétrica|Simulación Estadística|Inglés IV",
        "Procesos Estocásticos|Métodos Multivariantes|Ética Estadística|Modelos Lineales Generalizados|"
        "Métodos Computacionales Estadísticos",
        "Series de Tiempo|Psicometría|Aprendizaje Estadístico|Comunicación Integral y Liderazgo",
        "Taller I|Geoestadística|Inducción Laboral|Evaluación de Proyectos",
        "Taller II"]),
    ("MEDICINA", "2026-12/16091_MEDICINA_.pdf", [
        "Ética y Filosofía de la Medicina|Historia de la Medicina y Salud Pública Chilena|Anatomía Humana I|"
        "Estructura y Procesos Celulares|Fundamentos Químicos para la Medicina|Matemática y Física|Inglés I",
        "Herramientas Digitales en Medicina|Bioestadística para Medicina|Anatomía Humana II|Histología General|"
        "Fundamentos Bioquímicos de la medicina|Inglés II",
        "Fisiología I|Histología de Sistemas|Medicina, Sociedad y Cultura|Técnicas de Enfermería|Metodología de la Investigación|Inglés III",
        "Fisiología II|Embriología|Comunicación Efectiva en Salud|Neurociencias|Inglés IV",
        "Semiología|Fundamentos Microbiológicos de las Enfermedades Infecciosas|Fisiopatología Clínica I|Semiología Neurológica|"
        "Farmacología Clínica I|Anatomía Patológica I",
        "Medicina Interna I|Bases Clínicas de las Enfermedades Infecciosas|Fisiopatología Clínica II|Imagenología|"
        "Farmacología Clínica II|Anatomía Patológica II|Semiología Quirúrgica",
        "Medicina Interna II|Salud Pública|Medicina Basada en Evidencia|Neurología|Fisiatría",
        "Cirugía|Geriatría|Ética de la Investigación|Epidemiología|Seminario de Integración Básico - Clínica|Nutrición y Estilo de Vida",
        "Ginecología y Obstetricia|Clínica de Especialidades|Medicina Legal|Psiquiatría Infanto-juvenil|Ética Clínica|Salud Comunitaria",
        "Pediatría|Medicina Familiar|Psiquiatría Adulto|Administración en Salud|Alivio del Dolor y Cuidados Paliativos|"
        "Medicina de Urgencias"]),
    ("PEDAGOGIA EN EDUCACION FISICA", "2026-09/16095_PEDAGOGI%CC%81A%20EN%20EDUCACIO%CC%81N%20FI%CC%81SICA_500.pdf", [
        "Anatomía I|Fundamentos Químicos y Biológicos de la Actividad Física|Fundamentos de la Motricidad Humana|"
        "Bases y Principios del Juego|Fundamentos de Educación y de la Educación Física|Alfabetización de la Escritura y la Oralidad|"
        "Expresión Corporal|Inglés I",
        "Anatomía II|Bases de la Bioenergética y Metabolismo para la Actividad Física|Bases Neurobiológicas del Movimiento|"
        "Recreación Escolar|Formación Ciudadana en la Educación Física|Alfabetización Académica|Iniciación Deportiva|Inglés II",
        "Introducción a la Biomecánica|Fisiología General y de Sistemas|Aprendizaje y Desarrollo Motriz I|"
        "Metodología para una Gimnasia Formativa|Psicología Aplicada a la Actividad Física|"
        "Desarrollo de la Actividad Física Infantil y Juvenil|Deportes Atléticos I|Inglés III",
        "Biomecánica Aplicada a la Técnica en la Actividad Física|Fisiología del Ejercicio I|Aprendizaje y Desarrollo Motriz II|"
        "Actividades Gimnásticas para el Contexto Escolar|Psicología del Aprendizaje|Metodología de la Investigación|"
        "Deportes Atléticos II|Inglés IV",
        "Nutrición Humana|Fisiología del Ejercicio II|Ambientación e Iniciación a Deportes Acuáticos|Actividad Física en la Naturaleza I|"
        "Diseño, Planificación y Evaluación de la Educación Física para la Educación Básica|"
        "Metodología de la Investigación Cualitativa para la Educación",
        "Nutrición en el Ciclo Vital|Bases del Entrenamiento Humano|Metodología para los Deportes Acuáticos|"
        "Actividad Física en la Naturaleza II|Diseño, Planificación y Evaluación de la Educación Física para la Educación Media|"
        "Actividad Física Adaptada para la Diversidad Escolar|Metodología de la Investigación Cuantitativa para la Educación",
        "Danzas Folclóricas y Educativas|Metodología de la Enseñanza del Fútbol|Didáctica General y de la Educación Física|"
        "Políticas Públicas Asociadas a la Actividad Física|Promoción de la Salud en el Ámbito Escolar|"
        "Enfoque de Género en Educación Física",
        "Procesos de Inclusión Escolar y Social|Metodología de la Enseñanza del Voleibol|Didáctica de la Educación Física|"
        "Política y Normativas Educativas|Tecnología Aplicada a la Actividad Física",
        "Metodología de la Enseñanza del Básquetbol|Evaluación en Educación Física|Liderazgo y Gestión Educativa|"
        "Mediación y Convivencia Escolar|Diseño y Gestión de Proyectos de Investigación Pedagógica",
        "Creatividad y Manifestaciones Artístico-Culturales en la Educación Física|Ética y Desempeño Profesional Docente|"
        "Proyectos de Innovación Pedagógica"]),
    ("PEDAGOGIA EN QUIMICA Y BIOLOGIA /LICENCIATURA EN EDUCACION EN QUIMICA Y BIOLOGIA",
     "2026-12/16043_PEDAGOGIA%20EN%20QUIMICA%20Y%20BIOLOGIA_.pdf", [
        "Química General I|Matemáticas I|Biología General|Aprendizaje Autónomo: Lectura y escritura científica|Inglés I",
        "Química General II|Matemáticas II|Biología Celular|Historia, sociedad y filosofía de la ciencia|Inglés II",
        "Química Inorgánica|Física|Biología Vegetal|Pensamiento científico y pensamiento científico escolar|Inglés III",
        "Química Orgánica I|Fisicoquímica I|Biología Animal|Psicología del Aprendizaje de las Ciencias|Inglés IV",
        "Química Orgánica II|Fisicoquímica II|Biología humana y salud|"
        "Didáctica de las Ciencias: indagación e investigación científica escolar",
        "Bioquímica|Genética y Herencia|Didáctica de la Biología|Curriculum para la enseñanza de las Ciencias|"
        "Formación Integral: Inclusión, Género y Diversidad en las Enseñanzas de las Ciencias",
        "Perspectivas sobre ciencia, tecnología e innovación|Ecología|Didáctica de la Química|"
        "Evaluación para el Aprendizaje de las Ciencias|Entornos Digitales para el aprendizaje de las Ciencias",
        "Educación Científica global y ciudadana|Procesos de diversificación Biológica|Metodología de la Investigación Educacional|"
        "Desarrollo profesional docente, liderazgo educativo y convivencia escolar",
        "Proyecto Integrado de Investigación"]),
    ("TERAPIA OCUPACIONAL", "2026-12/16099_TERAPIA%20OCUPACIONAL_600.pdf", [
        "Concepto Histórico de las Terapias Ocupacionales|Pensamiento Crítico|Vida Cotidiana y Subjetivación|Salud Colectiva|"
        "Teoría Social y Problemas Contemporáneos",
        "Reconocimiento y Diferencia|Pensamiento Crítico Sur|Perspectivas y Sistemas Teóricos en Terapia Ocupacional|Biología General|"
        "Anatomía General|Inglés I",
        "Terapias Ocupacionales Desde el Sur|Vida Cotidiana I|Movimiento y Corporalidades Humanas|Fisiología|Inglés II",
        "Procesos de Salud Enfermedad en el Campo de la Salud Mental|Vida Cotidiana II|"
        "Procesos de Salud Enfermedad en el Campo de la Salud Física|Derechos Humanos y Ética del Buen Vivir|Políticas Públicas|Inglés III",
        "Fundamentos y Procesos de Investigación|Proceso de Evaluación en Niñeces|Procesos de Evaluación en Juventudes|"
        "Gestión Pública y Proyectos Sociales|Inglés IV",
        "Investigación Participativa|Procesos de Evaluación en el Trabajo|Procesos de Evaluación en Adulteces|"
        "Procesos de Evaluación en Personas Mayores|Procesos de Evaluación en Comunidades y Territorios",
        "Terapia Ocupacional en Salud Niñeces|Terapia Ocupacional en Salud Juventudes|Accesibilidad y Asistencias Tecnológicas|"
        "Terapia Ocupacional en Comunidades y Territorio|Terapia Ocupacional y Justicia",
        "Terapia Ocupacional en Salud Adulteces|Terapia Ocupacional en Salud Personas Mayores|Asistencias Tecnológicas y Ortesis|"
        "Terapia Ocupacional y Trabajo|Terapia Ocupacional en Educación"]),
]
VARIOS_SEMESTRES = {("MEDICINA", "Clínica de Especialidades"): "semestres 9 y 10"}


def filas() -> list[list]:
    return [["CHL", "71", programa, "grado", (n + 1) // 2, VARIOS_SEMESTRES.get((programa, materia), f"semestre {n}"), materia, BASE + url]
            for programa, url, semestres in PLANES for n, materias in enumerate(semestres, 1) for materia in materias.split("|")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
