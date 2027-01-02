"""Plans of studies copied by hand from the second page of the PDFs that admision.uta.cl links (Universidad de Tarapacá, Chile), December 2026.

    python -m rumbo_scraper.paises.mallas_uta_a_mano CODIGO SALIDA.tsv

Not here: electives, practices, titulación and grade work, evaluations. Antropología and Ingeniería Civil Electrónica split into two paths:
only the common part. Trabajo Social is the same in Arica and Iquique. The grid of Física y Matemática prints "Tierra y Universo" in semesters
8 and 10: loaded once, without semester. The one of Química Ambiental prints "Metereología".
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://admision.uta.cl/wp-content/uploads/2026/10/malla-"
PLANES: dict[str, tuple[str, dict[int, str]]] = {
    "AGRONOMIA": ("agronomia.pdf", {
        1: "Fundamentos Matemáticos para las Ciencias Agronómicas | Química Agrícola | Bases Celulares de la Producción Agroalimentaria | "
           "Introducción a las Ciencias Agrarias | Actividad Física y Salud Integral",
        2: "Análisis Matemático de Procesos Agronómicos | Química Orgánica | Botánica Agrícola | Formación Cívica | "
           "Aplicaciones Computacionales para las Ciencias Agrarias",
        3: "Agricultura Cuantitativa | Bioquímica Agrícola | Taxonomía Vegetal | Física Aplicada a la Agricultura | Edafología | Inglés I",
        4: "Bioestadística para la Agricultura | Microbiología Agrícola | Fundamentos de Agroecología | Fisiología Vegetal | "
           "Nutrición Vegetal | Inglés II",
        5: "Economía Agraria | Patología Vegetal | Genética y Fitomejoramiento | Entomología General | Agroclimatología | Inglés III",
        6: "Administración de Empresas Agroalimentarias | Innovación Digital en Ciencias Agrarias | Fundamentos de Riego | "
           "Sistemas de Producción Frutícola | Entomología Agrícola | Inglés IV",
        7: "Desarrollo Rural | Sistemas de Producción Hortícola | Métodos de Riego | Metodología de la Investigación | "
           "Sistemas de Producción Pecuaria | Inglés Técnico Agronómico",
        8: "Proyectos Agroalimentarios | Ética Agronómica | Conservación de Recursos Naturales | Clínica Agronómica | "
           "Sistemas de Producción Agroecológicos"}),
    "ANTROPOLOGIA": ("antropologia.pdf", {
        1: "Antropología General | Fundamentos del Patrimonio | Comprensión y Producción de Textos Académicos | Geografía y Física Humana | "
           "Historia Latinoamericana",
        2: "Pensamiento Crítico y Teoría Social | Fundamentos de Antropología Sociocultural | Fundamentos de Arqueología | "
           "Fundamentos de Bioantropología | Herramientas Computacionales Aplicadas",
        3: "Teoría en Antropología Social | Teoría en Arqueología | Epistemología e Investigación Antropológica | Prehistoria de América | "
           "Etnografía de América | Inglés I",
        4: "Taller de Integración | Métodos y Técnicas Etnográficas | Métodos y Técnicas Arqueológicas | Cultura Material | Estadística | "
           "Inglés II",
        5: "Inglés III", 6: "Inglés IV"}),
    "DISEÑO MULTIMEDIA": ("diseno-multimedia.pdf", {
        1: "Fundamentos del Diseño | Expresión Gráfica I | Producción Gráfica Digital | Diseño y Desarrollo Web | Fotografía Digital | "
           "Lectura en la Disciplina",
        2: "Taller de Diseño Gráfico | Expresión Gráfica II | Narrativa Audiovisual | Diseño y Producción Web con CMS | "
           "Fotografía Publicitaria | Taller de Comunicación",
        3: "Taller de Diagramación | Ilustración Digital | Taller de Animación | Taller de Proyecto Web | Taller de Sonido | Inglés I",
        4: "Diseño Editorial | Semiótica de la Imagen | Animación Digital y Motion Graphics | Producción Audiovisual | Diseño Sonoro | "
           "Inglés II",
        5: "Seminario de Investigación | Modelado 3D | Laboratorio de Animación Digital 2D | Montaje Audiovisual | Inglés III",
        6: "Identidad e Imagen Corporativa | Animación 3D | Taller de Preproducción de Videojuegos | Diseño de Proyectos Multimedia | "
           "IA Aplicada al Diseño | Inglés IV",
        7: "Marketing y Publicidad | Taller de Experiencias Inmersivas | Taller de desarrollo de Videojuegos | "
           "Desarrollo de Proyectos Multimedia",
        8: "Gestión de Emprendimiento en Diseño | Ética Profesional | Diseño y Desarrollo de Aplicaciones Móviles"}),
    "INGENIERIA CIVIL ELECTRONICA": ("ing-civil-electronica.pdf", {
        1: "Introducción al Cálculo | Introducción al Álgebra | Introducción a la Ingeniería | Taller de Proyectos en Ingeniería | "
           "Lectura y Pensamiento Crítico",
        2: "Cálculo I | Álgebra I | Introducción a la Física | Química General | Comunicación Oral y Escrita",
        3: "Cálculo II | Álgebra II | Mecánica Clásica | Herramientas de Software | Dispositivos Digitales",
        4: "Cálculo III | Ecuaciones Diferenciales | Electromagnetismo | Análisis de Circuitos I | Microcontroladores",
        5: "Matemática Avanzada | Estadística y Probabilidad | Campos Electromagnéticos | Análisis de Circuitos II | Electrónica I | "
           "Tecnología de Taller y Seguridad Industrial",
        6: "Termodinámica | Análisis de Señales | Análisis de Sistemas | Electrónica II | Inglés I",
        7: "Diseño Electrónico | Fundamentos de Control Automático | Electrónica de Potencia | Inglés II",
        8: "Métodos Numéricos | Inglés III",
        9: "Introducción a la Economía | Energías Renovables y Eficiencia Energética",
        10: "Gestión de Empresas | Innovación y Emprendimiento",
        11: "Taller de Inserción Laboral | Ética y Desarrollo Sustentable | Preparación y Evaluación de Proyectos"}),
    "INGENIERIA QUIMICA AMBIENTAL": ("ing-quimica-ambiental.pdf", {
        1: "Mecánica, Calor y Fluidos | Química General I | Álgebra y Trigonometría | Herramientas de Comunicación Oral y Escrita | Inglés I",
        2: "Óptica Electricidad y Magnetismo | Química General II | Cálculo I | Estadística | Inglés II",
        3: "Biología General | Química Orgánica I | Cálculo II | Química Inorgánica | Inglés III | Ética y Moral Profesional",
        4: "Termodinámica | Química Orgánica II | Cálculo III | Introducción a la Ingeniería Química Ambiental | "
           "Fundamentos de Química Analítica",
        5: "Cinética | Fenómeno de Transporte I | Normativas Ambientales | Bioquímica | Tópicos de Química Instrumental",
        6: "Cartografía y Sistemas Información Geográficos | Fenómenos de Transporte II y Operaciones Unitarias | "
           "Evaluación de Impacto Ambiental | Microbiología Industrial | Seguridad e Higiene Industrial | "
           "Técnicas Computacionales para el Análisis de Datos",
        7: "Contaminación Atmosférica | Meteorología y Modelos de Difusión | Contaminación de Aguas y Suelos | "
           "Dibujo de Ingeniería para Proyectos Ambientales | Introducción a la Modelación Ambiental | "
           "Fundamentos de Matemáticas Financieras",
        8: "Métodos de Descontaminación Atmosférica | Metodología de la Investigación | Métodos de Descontaminación de Aguas | "
           "Preparación y Evaluación de Proyectos | Métodos de Descontaminación de Suelos",
        9: "Gestión y Procesos Productivos | Gestión y Manejo de Residuos Sólidos | Evaluación Ambiental de Proyectos | "
           "Sistemas Integrados de Gestión",
        10: "Auditoría Ambiental"}),
    "PEDAGOGIA EN FISICA Y MATEMATICA": ("ped-fisica-matmatica.pdf", {
        0: "Tierra y Universo",
        1: "Introducción a la Mecánica | Geometría Elemental | Álgebra Elemental | Taller de Lenguaje Físico Matemático y uso de IA | "
           "Teorías del Aprendizaje y Neuroeducación | Historia y Filosofía de la Física y Matemática",
        2: "Fluidos y Termodinámica | Cálculo Elemental | Álgebra | Labor Docente y Educación en Chile | "
           "Gestión Curricular para la Enseñanza de la Física y Matemática | Trigonometría y Geometría Analítica",
        3: "Mecánica Newtoniana | Cálculo Diferencial e Integral y sus Aplicaciones | Álgebra Lineal | Sociedad, Educación y Territorio | "
           "Inglés I",
        4: "Electricidad y Magnetismo | Cálculo Infinitesimal | Estadística Descriptiva y Probabilidades | "
           "Taller Simulado de Prácticas de Física y Matemática (Integrador I) | Didáctica de la Física y Matemática I | "
           "Cálculo en Varias Variables y sus Aplicaciones en Física | Inglés II",
        5: "Mecánica Clásica | Didáctica de la Física y Matemática II | Ecuaciones Diferenciales Ordinarias y sus Aplicaciones | Inglés III",
        6: "Ondas y Óptica | Estadística Inferencial | Evaluación para la Enseñanza de la Física y Matemática | "
           "Didáctica de la Física y Matemática III | Metodología de la Investigación Educativa en Física y Matemática | Inglés IV",
        7: "Introducción a la Física Cuántica | Pensamiento y Estructuras Matemáticas | "
           "Taller Simulado de Prácticas de Física y Matemática (Integrador II) | Investigación en Educación en Física y Matemática | "
           "Inclusión y Convivencia Escolar | Métodos de la Física Matemática",
        8: "Introducción a la Física Estadística | Física y Matemática Escolar I | Métodos Numéricos y Programación Científica",
        10: "Física y Matemática Escolar II"}),
    "TRABAJO SOCIAL": ("trabajo-social.pdf", {
        1: "Fundamentos del Trabajo Social I | Epistemología de las Ciencias Sociales | Estado y Sociedad Contemporánea | "
           "Teorías Sociológicas | Gestión en TIC | Taller de Escritura Profesional",
        2: "Fundamentos del Trabajo Social II | Fundamentos de la Investigación Social | Políticas Públicas y Ciudadanía | "
           "Teorías Psicológicas | Taller de Habilidades Profesionales I | Registro de Información y Sistematización",
        3: "Diagnóstico Social | Investigación Social Cuantitativa | Políticas Sociales | Trabajo Social y Educación | Inglés I",
        4: "Enfoques y Modelos para la Intervención Social I | Análisis de Datos Cuantitativos | Territorio, Fronteras y Movilidad | "
           "Trabajo Social y Migración | Diversidad y Derechos Humanos | Inglés II",
        5: "Enfoques y Modelos para la Intervención Social II | Investigación Social Cualitativa | Economía y Sociedad | "
           "Trabajo Social en Salud | Ética Profesional | Inglés III",
        6: "Análisis de Datos Cualitativos | Sistema de Protección Social | Trabajo Social y Familia | Interseccionalidad y Género | "
           "Inglés IV",
        7: "Enfoques y Modelos para la Intervención Social III | Proyecto de Investigación | Diseño de Proyectos Sociales | "
           "Gestión de Recursos Humanos y Bienestar | Taller de Habilidades Profesionales II",
        8: "Evaluación de Proyectos Sociales | Trabajo Social y Organizaciones"}),
}


def filas(codigo: str) -> list[list]:
    return [["CHL", codigo, programa, "grado", (n + 1) // 2 or "", f"semestre {n}" if n else "", materia.strip(), BASE + archivo]
            for programa, (archivo, semestres) in PLANES.items() for n, materias in semestres.items() for materia in materias.split(" | ")]


def main() -> None:
    codigo, salida = sys.argv[1:3]
    with open(salida, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(COLUMNAS)
        w.writerows(filas(codigo))
    print(f"{len(filas(codigo))} materias, {len(PLANES)} carreras")


if __name__ == "__main__":
    main()
