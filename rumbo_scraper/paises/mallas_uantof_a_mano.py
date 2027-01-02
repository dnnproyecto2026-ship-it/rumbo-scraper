"""Plans of studies of 11 careers of the Universidad de Antofagasta (Chile, 73) copied by hand from the leaflet of each career page.

`mallas_uantof` does not cover them. Not here: electives, practices, internships, thesis and the evaluation milestones ("Hito").
The obvious misprints of the leaflets are put right. Left out: the Bachilleratos en Ciencias de la Salud and en Ciencias Sociales y
Artes, whose second year is made of subjects of the career chosen, and Metalurgia, without a leaflet.

    python -m rumbo_scraper.paises.mallas_uantof_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://www.uantof.cl/wp-content/uploads/"
TECNICO = "TECNICO DE NIVEL SUPERIOR EN "
PLANES = [  # (programme, address, the subjects of each semester); "+": the subject covers this semester and the next one
    (TECNICO + "ADMINISTRACION DE EMPRESAS", "2022/01/ADMINISTRACION-2026-FINAL-WEB.pdf", [
        "Herramientas Computacionales|Taller de Inglés|Administración General|Matemáticas Empresariales|"
        "Taller de Comunicación Efectiva|Taller de Creatividad e Innovación",
        "Contabilidad|Legislación Laboral|Gestión de Personas|Legislación Tributaria y Comercial|Taller de Integración I",
        "Comercio Exterior|Planificación Estratégica|Economía|Taller de Emprendimiento|Taller de Proyecto",
        "Estadística|Costos y Presupuestos|Gestión Financiera|Taller de Evaluación de Proyectos|Taller de Integración II"]),
    (TECNICO + "ENFERMERIA", "2022/01/ENFERMERIA-2027-FINAL-WEB.pdf", [
        "Anatomía y Fisiología Humana|Educación para la Salud y el Autocuidado|Enfermería y Primeros Auxilios|"
        "Farmacología y Administración de Medicamentos|Comunicación y Habilidades Interpersonales",
        "Enfermería Medicoquirúrgicos I|Enfermería Infanto Juvenil I|Psicología y Salud Mental|Inglés Instrumental",
        "Gestión de Insumos y Equipamiento|Enfermería Medicoquirúrgicos II|Enfermería Infanto Juvenil II|Taller de Integración I",
        "Enfermería en la Comunidad|Bioética y Marco Regulatorio en Salud|Enfermería en Urgencias|Taller de Integración II"]),
    (TECNICO + "PREVENCION DE RIESGOS", "2022/01/PREVENCION-2027-WEB.pdf", [
        "Introducción a la Prevención de Riesgos|Herramientas Computacionales|Legislación de Prev. de Riesgos y Medio Ambiente|"
        "Taller de Higiene Industrial|Matemática Aplicada|Taller de Creatividad e Innovación",
        "Taller de Gestión Ambiental y Normas ISO 14001|Taller de Gestión de Salud y Seguridad Normas ISO 45001|"
        "Taller de Gestión de Calidad y Normas ISO 9001|Taller de Comunicación Integral y Liderazgo|"
        "Control Estadístico de Calidad|Taller de Emprendimiento",
        "Fundamentos de Prevención de Riesgos|Técnicas de Prevención de Riesgos|Técnicas de Control de Riesgos|"
        "Técnicas de Control Operacional|Psicología de la Emergencia",
        "Protección y Control de Incendios|Prevención de Riesgos y Seguridad Industrial|"
        "Prevención de Riesgos y Control de Emergencias|Gestión de Riesgos y Plan de Mejora|Taller de Proyecto"]),
    (TECNICO + "MANTENIMIENTO INDUSTRIAL", "2022/01/MANTENIMIENTO-2026-WEB.pdf", [
        "Matemática Aplicada|Inglés Aplicado|Herramientas Computacionales|Fundamentos de Mantenimiento|"
        "Diagnóstico de Fallas y Análisis Predictivo|Taller de Apresto Laboral",
        "Higiene, Seguridad Operacional y Ambiente|Máquinas, Materiales y Herramientas|"
        "Mantenimiento de Componentes Mecánicos y Elem. de Desgaste|"
        "Mantenimiento de Elem. Hidráulicos y Sistemas de Lubricación|Operación de Puente Grúa|Taller de Integración I",
        "Formulación de Planes de Mantenimiento|Programación de Actividades de Mantenimiento|"
        "Coordinación de Actividades de Mantenimiento|Gestión de Personas",
        "Gestión de Riesgos Operacionales|Confiabilidad Operacional|Mantenimiento Electromecánico|Taller de Integración II"]),
    (TECNICO + "LOGISTICA", "2025/09/TEC.-LOGISTICA-.pdf", [
        "Introducción a la Logística|Matemática Aplicada|Contabilidad para la Logística|Estadística Descriptiva|"
        "Herramientas Computacionales para la Logística|Sistema de Gestión, Calidad y Medio Ambiente",
        "Procesos de Abastecimiento|Almacenaje e Inventario|Tecnología Aplicada a la Logística|Administración Logística|"
        "Taller de Integración I",
        "Transporte y Distribución|Coordinación de Flotas|Comercio Exterior|Diseño de Operaciones Logísticas",
        "Taller de Liderazgo|Supervisión de Operaciones Logísticas|Control de Gestión Logístico|Taller de Integración"]),
    ("INGENIERIA EN BIOTECNOLOGIA", "2022/01/Ciencias-del-Mar_Ingenieria-en-Biotecnologia.pdf", [
        "Introducción a la ingeniería en biotecnología|Álgebra|Química General|Fundamentos de Biología, Fisiología y Ecología|"
        "Fund. de Bioseguridad Bioética y Legislación Biotecnológica|Computación e informática",
        "Fundamentos de física|Cálculo Diferencial e integral|Técnicas Analíticas e Instrum. Básica en Biotecnología|"
        "Biología celular y Genética|Metodología de la Investigación|Inglés I",
        "Física en la Biotecnología|Cálculo vectorial y ecuaciones diferenciales|Química Orgánica|Biología Molecular|"
        "Fisiología Animal y Vegetal|Fundamentos de Bionegocios|Inglés II",
        "Fundamentos Operaciones unitarias|Introducción a los bioprocesos|Química analítica|Bioquímica y metabolismo|"
        "Microbiología general",
        "Operaciones Unitarias Aplicadas|Bioestadística Aplicada|Fisiología celular y molecular|"
        "Producción limpia en biotecnología",
        "Bioprocesos industriales|Bioinformática|Formulación y evaluación de proy. Tecnológicos|Biotecnología analítica|"
        "Microbiología aplicada|Diseño Experimental en Biotecnología",
        "Modelado, simulación y escalamiento de bioprocesos|Administración industrial|Ingeniería Genética y Metabólica|"
        "Taller de integración de competencias biotecnológicas",
        "Desarrollo de Bioproductos|Desarrollo y Gestión de Proyectos Biotecnológicos", "Emprendimiento biotecnológico"]),
    ("PEDAGOGIA EN EDUCACION FISICA", "2022/01/Pedg-en-Educ-Fisica.pdf", [
        "Política Educativa|Fundamentos Sociológicos de la Educación|Fundamentos de la Educación Física y el juego|"
        "Expresión Corporal y Creatividad|Anatomía para el Movimiento Humano|Habilidades Comunicativas",
        "Currículum|Psicología para el Aprendizaje|Desarrollo y Aprendizaje Motor|Análisis del Movimiento Humano|"
        "Vida Activa y Saludable|Metodología del Atletismo",
        "Investigación Educativa|Estrategias Metodológicas y evaluativas en Educación Física I|Metodología del Balonmano|"
        "Metodología de la Natación|Sistemas Energéticos y control motor en Educación Física",
        "Estrategias Metodológicas y evaluativas en Educación Física II|Educación para la Democracia|"
        "Metodología de la Gimnasia Artística|Fisiología de la Actividad Física|Metodología del Baloncesto",
        "Integración Curricular de TIC|Estrategias Metodológicas y evaluativas en Educación Física III|Taller de Orientación|"
        "Metodología del Hockey|Actividades Físico Recreativas|Educación Postural y Antropometría",
        "Implementación de Estrat. Didácticas y de Evaluación en EFI I|Danzas Tradicionales y Latinoamericanas|"
        "Actividades en el Medio Acuático|Deportes de Raqueta",
        "Implementación de Estrat. Didácticas y de Evaluación en EFI II|Inclusión y Diversidad en Educación Física|"
        "Proyectos Deportivos, Educativos y Sociales|Metodología del Voleibol|Planificación y Evaluación del Entrenamiento",
        "Implementación de Estrat. Didácticas y de Evaluación III|Metodología del Futbol|"
        "Gestión de la Actividad Física y el Deporte",
        "Seminarios de Profundización I|Seminarios de Profundización II|Metodología del Rugby|"
        "Investigación Aplicada a la Actividad Física y el Deporte|Primeros Auxilios, Salvatajes y lesiones deportivas|"
        "Actividades Físicas en el Medio Desértico y Costero"]),
    ("PEDAGOGIA EN INGLES PARA EDUCACION BASICA Y MEDIA", "2026/07/Pedg.-en-Ingles-1.pdf", [
        "Política Educativa|Fundamentos Sociológicos de la Educación|Introducción a la Fonética|"
        "Habilidades Comunicativas en Inglés I|Estudios Culturales I|Alfabetización Académica en Español|"
        "Expresión Teatral y Artística para el Inglés",
        "Currículum|Psicología para el Aprendizaje|Habilidades Comunicativas en Inglés II|Lingüística General I|"
        "Fundamentos de la Enseñanza del Idioma Inglés|Estudios Culturales II",
        "Investigación Educativa|Estr. Metodológicas y Evaluativas I en Educación Básica|Fonética y Fonología|"
        "Habilidades Comunicativas en Inglés III|Psicología para el Aprendizaje del Inglés",
        "Educación para la Democracia|Estr. Metodológicas y Evaluativas II en Educación Media|Literatura Inglesa Infantil|"
        "Lingüística General II|Habilidades Comunicativas en Inglés IV",
        "Integración Curricular de TIC|Taller de Orientación|Estrategias Metodológicas y Evaluativas III|"
        "Habilidades Comunicativas en Inglés V|Impl. de Estrategias Didácticas y de Evaluación I en Educación Básica|"
        "Literatura inglesa juvenil",
        "Habilidades Comunicativas en Inglés VI|Gramática Comparada|Didáctica para la enseñanza del inglés en Educación Básica",
        "Impl. de Estrategias Didácticas y de Evaluación II en Educación Media|Seminario de Profundización I|"
        "Seminario de Profundización II|Habilidades Comunicativas en Inglés VII|Inglés Académico|"
        "Didáctica para la Enseñanza del inglés en Educación Media|Lingüística Aplicada a la Enseñanza del Idioma Inglés",
        "Impl. de Estrategias Didácticas y de Evaluación III|Habilidades Comunicativas en Inglés VIII",
        "Habilidades Comunicativas en Inglés IX"]),
    ("TECNOLOGIA MEDICA EN IMAGENOLOGIA Y FISICA MEDICA", "2026/09/Tec.-medica-en-imagenologia-1.pdf", [
        "Biología Celular|Introducción a la Imagenología|Anatomía Humana|Química General|Biomatemáticas|Expresión Oral y Escrita",
        "Fisiología|Física para Ciencias de la Salud|Bioética|Química Orgánica|Matemática Aplicada|Inglés I",
        "Fisiopatología|Física de las Radiaciones Ionizantes|Técnicas Básicas de Manejo Clínico|"
        "Farmacología y Medios de Contraste|Salud Pública|Psicología y Manejo del Paciente|Inglés II",
        "Metodología de Diagnóstico I|Física de la Resonancia y Sonido|Protección Radiológica|Equipamiento de Imagenología|"
        "Bioestadística",
        "Metodología de Diagnóstico II|Tomografía Computada|Anatomía Patológica por Imágenes I|Imagenología Mamaria y Ecografía|"
        "Epidemiología|Promoción y Educación en Salud",
        "Resonancia Magnética|Anatomía Patológica por Imágenes II|Oncología|Métodos de Investigación Científica",
        "Radioterapia|Imagenología Compleja|Medicina Nuclear", "Administración en Unidades de Imagenología|Trabajo Comunitario"]),
    ("TECNOLOGIA MEDICA EN LABORATORIO CLINICO, HEMATOLOGIA Y MEDICINA TRANSFUSIONAL", "2026/09/Tec.-medica-en-Laboratorio.pdf", [
        "Introducción al Laboratorio Clínico y Medicina Transfusional|Biología Celular|Química General|"
        "Física para las Ciencias de la Salud|Biomatemáticas|Expresión Oral y Escrita",
        "Fisiología|Histología y Embriología|Química Orgánica|Anatomía Humana|Bioética|Inglés I",
        "Fisiopatología|Técnicas Básicas de Manejo Clínico|Bioquímica|Biología Molecular y Genética|Salud Pública|"
        "Promoción y Educación en Salud|Inglés II",
        "Farmacología y Toxicología|Agentes Infecciosos de las Enfermedades|Inmunología|Psicología y Manejo del Paciente|"
        "Bioestadística y Epidemiología|Métodos de Investigación Científica",
        "Parasitología I|Microbiología I|Diagnóstico Molecular I|Hematología I|Bioquímica Clínica I",
        "Parasitología II|Microbiología II|Medicina Transfusional I|Hematología II",
        "Medicina Transfusional II|Bioquímica Clínica II", "Gestión y Administración I",
        "Gestión y Administración II|Acreditación y Aseguramiento de la Calidad|Diagnóstico Molecular II|Trabajo Comunitario"]),
    ("BACHILLERATO EN CIENCIAS", "2021/11/BACHILLERATO-CIENCIAS.pdf", [
        "+Matemática|+Química|+Física|+Introducción a las tecnologías de la Información y Comunicación|"
        "+Orientación para la vida Universitaria"]),
]


def filas() -> list[list]:
    def nivel(programa: str) -> str:
        return "tecnicatura" if programa.startswith(TECNICO) else "pregrado" if programa.startswith("BACH") else "grado"

    return [["CHL", "73", programa, nivel(programa), (n + 1) // 2,
             f"semestres {n} y {n + 1}" if materia[0] == "+" else f"semestre {n}", materia.lstrip("+"), BASE + archivo]
            for programa, archivo, semestres in PLANES
            for n, materias in enumerate(semestres, 1) for materia in materias.split("|")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
