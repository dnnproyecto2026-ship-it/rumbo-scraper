"""Plans of studies of four careers of the Universidad de La Frontera (Chile, 76) that `mallas_ufro` does not take: the grids of Ingeniería Civil
Eléctrica and Medicina, copied by hand, and Medicina Veterinaria and Pedagogía en Historia, whose pages draw the grid from a spreadsheet of
the university ("mallas-xls").

Not here: electives, practices, internships, degree work, exams and extracurricular activities. In Medicina "Fisiología Integrada I" is printed
in levels 3 and 4: the second is the II. Psicología waits: its spreadsheet cuts three names at 60 letters.

    python -m rumbo_scraper.paises.mallas_ufro_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://admision.ufro.cl/wp-content/uploads/"
PLANES = [  # (programme, file, the subjects of each level: a level is a semester)
    ("INGENIERIA CIVIL ELECTRICA", "2026/04/INGENIERIA-CIVIL-ELECTRICA.pdf", [
        "Ingeniería y Sociedad|Fundamentos de Cálculo|Álgebra|Introducción a la Química|Habilidades Comunicativas en Ingeniería",
        "Introducción al Diseño de Ingeniería|Cálculo en una variable|Matemática para la Computación|Física I|Laboratorio de Ciencias",
        "Fundamentos de Ecodiseño|Cálculo Multivariable|Álgebra Lineal|Física II|Taller de Programación",
        "Taller de Diseño de Ingeniería|Probabilidad y Estadística para Ingeniería|Ecuaciones Diferenciales|Física III|Ciencia y Tecnología de Materiales",
        "Economía y Finanzas Empresariales|Optimización y Métodos Numéricos|Matemática Aplicada|Termodinámica|Teoría de Redes Eléctricas",
        "Formulación y Evaluación de Proyectos|Modelación y Análisis de Sistemas Lineales|Electrónica Analógica y Digital|Análisis de Redes Eléctricas|"
        "Máquinas Eléctricas",
        "Diseño de Negocios Innovadores|Gestión en Seguridad y Prevención de Riesgos|Electrónica de Potencia|Análisis de Máquinas Eléctricas|"
        "Sistemas Eléctricos de Potencia I|Gestión Ambiental y Social de Proyectos",
        "Taller de Empresas Tecnológicas|Control Automático|Generación Eléctrica Renovable|Sistemas Eléctricos de Potencia II|Regulación y Mercado Eléctrico",
        "Diseño Proyecto de Ingeniería|Eficiencia Energética|Accionamientos Eléctricos|Protecciones Eléctricas",
        "Capstone Multidisciplinario|Taller de Proyecto Eléctrico|Comunicaciones SEP"]),
    ("MEDICINA", "2026/05/MEDICINA.pdf", [
        "Biología Celular|Anatomía I|Introducción a los Estudios Médicos|Fundamentos y Métodos de Investigación en Salud I|"
        "Desarrollo Personal e Interpersonal I|Salud, Cultura y Sociedad I",
        "Introducción a la Bioquímica y Biología Molecular|Anatomía II|Histología I|Embriología Humana|Desarrollo Personal e Interpersonal II|"
        "Salud, Cultura y Sociedad II|Inglés Principiante",
        "Bioquímica y Genética Médica|Neuroanatomía|Fisiología Integrada I|Histología II|Inmunología General|Formación en Pilares I|Inglés Básico",
        "Bioética I|Psicología Médica|Fisiología Integrada II|Fundamentos y Métodos de Investigación en Salud II|Microbiología General|"
        "Formación en Pilares II|Inglés Pre Intermedio",
        "Patología General|Semiología|Fisiopatología Integrada I|Fundamentos y Métodos de Investigación en Salud Pública y Colectiva|Farmacología General|"
        "Formación en Pilares III",
        "Anatomía Patológica|Medicina Interna I|Fisiopatología Integrada II|Gestión y Administración en Salud I|Formación en Pilares IV",
        "Bioética II|Medicina Interna II|Fisiopatología Integrada III|Gestión y Administración en Salud II|Inglés Intermedio",
        "Patología Quirúrgica|Neurología|Dermatología|Gestión y Administración en Salud III|Medicina Legal",
        "Obstetricia, Ginecología y Salud Pública|Oftalmología|Psicopatología|Urología",
        "Pediatría, Cirugía Pediátrica y Salud Pública|Otorrinolaringología|Psiquiatría|Medicina de Urgencia Adultos|Una Salud"]),
    ("MEDICINA VETERINARIA", "mallas-xls/MedVeterinaria.xlsx", [
        "Historia de la Medicina Veterinaria|Biología Celular y Molecular|Bases Matemáticas|Química General y Orgánica|Zoología y Ecología",
        "Anatomía Veterinaria|Histoembriología|Bioquímica|Genética|Introducción Práctica a la Medicina Veterinaria",
        "Bienestar y Comportamiento Animal|Anatomía Veterinaria Aplicada|Inmunología|Microbiología Veterinaria|Fisiología|Módulo Inglés Principiante",
        "Fisiopatología Veterinaria|Enfermedades Infecciosas en Animales|Parasitología Veterinaria|Fisiología Reproductiva|Nutrición y Alimentación Animal",
        "Semiología Veterinaria|Bioestadística|Enfermedades Transmitidas por Animales|Reproducción Animal|"
        "Sistemas de Conservación de Fauna Silvestre|Inglés Básico",
        "Medicina Interna|Epidemiología|Seguridad e Inocuidad de los Alimentos|Genética y Mejoramiento Animal|"
        "Manejo de Fauna Silvestre y Animales Exóticos|Módulo Inglés Pre Intermedio",
        "Farmacología y Toxicología|Salud Pública y Veterinaria|Producción de Rumiantes|Patología Clínica|Inglés Intermedio",
        "Clínica de Animales Mayores|Cirugía y Anestesiología|Clínica de Animales Menores|Producción de no Rumiantes|"
        "Manejo Sustentable de Residuos Animales",
        "Legislación y Ética Profesional|Administración y Gestión Veterinaria"]),
    ("PEDAGOGIA EN HISTORIA Y GEOGRAFIA Y EDUCACION CIVICA", "mallas-xls/Ped-Historia.xlsx", [
        "Educación y Desarrollo Profesional Docente|Pensamiento Histórico|Introducción a la Historia|Introducción a la Geografía|"
        "Técnicas de Análisis Geográfico|Epistemología de las Ciencias Sociales",
        "Psicología Evolutiva del Adolescente|TICs para la Labor Docente|Cultura, Interculturalidad y Territorio|Geografía Física|"
        "Historia de América Indígena|Historia Antigua",
        "Fundamentos del Aprendizaje|Inclusión y Diversidad|Historia Constitucional y Formación Cívica|Geografía de la Población|Historia Medieval|"
        "Historia de América Colonial",
        "Teorías de la Educación|Historia Moderna|Historia Chile Colonial|Naturaleza y Sociedad|Geografía Económica",
        "Diseño del Curriculum|Gestión Educativa y Comunidad Escolar|Historia Contemporánea|Historia Latinoamericana Siglos XIX - XX|Geosistemas|"
        "Relaciones Urbano - Rurales|Inglés Principiante",
        "Inglés Básico|Evaluación para el Aprendizaje|Didáctica de la Historia, Geografía y Cs. Sociales I|"
        "Historia Política y Relaciones Internacionales|Historia de Chile S. XIX|Geografía de América|Economía y Ciudadanía",
        "Inglés Pre Intermedio|Metodología de la Investigación|Didáctica de la Historia, Geografía y Cs. Sociales II|"
        "Metodología de la Investigación en Historia o Geografía|Historia de Chile S.XX|Geografía de Chile",
        "Inglés Intermedio|Geografía Regional y Desarrollo Local"]),
]


def filas() -> list[list]:
    return [["CHL", "76", programa, "grado", (n + 1) // 2, f"semestre {n}", materia, BASE + archivo]
            for programa, archivo, niveles in PLANES for n, texto in enumerate(niveles, 1) for materia in texto.split("|")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
