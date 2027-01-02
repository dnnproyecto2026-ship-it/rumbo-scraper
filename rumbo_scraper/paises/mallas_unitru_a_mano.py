"""Plans of studies copied by hand from the curricular grids of the Universidad Nacional de Trujillo (Peru, 4), December 2026.

Each career's page at its Dirección de Admisión (admisionunt.info/carreraDetalle/NN, linked from the faculties' own pages) links a
one-page grid PDF with one box per course and a row per cycle. The names are copied as the grid prints them, abbreviations included.

    python -m rumbo_scraper.paises.mallas_unitru_a_mano SALIDA.tsv

Not here: electives and the workshops to choose from (Taller de Música, de Deporte...), pre-professional practices, thesis courses and
thesis seminars. Not loaded: grids drawn as an image whose reading is unreliable, and Farmacia y Bioquímica (10 cycles against the
registry's 6 years).
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://admisionunt.info/docs/"
PLANES: dict[str, tuple[str, dict[int, str]]] = {
    "Ingeniería Ambiental": ("ingenieriaambiental.pdf", {
        1: "Química General | Introducción a la Ingeniería | Desarrollo Personal | Desarrollo del Pensamiento Lógico y Matemático | "
           "Introducción al Análisis Matemático | Lectura Crítica y Redacción de Textos Académicos",
        2: "Química Orgánica | Biología General | Sociedad, Cultura y Ecología | Ética, Convivencia Humana y Ciudadanía | Análisis Matemático | "
           "Cultura Investigativa y Pensamiento Crítico",
        3: "Química Ambiental | Ecología, Biodiversidad y Recursos Naturales | Física General | Metodología de la Investigación Científica | "
           "Métodos Numéricos | Topografía Aplicada a la Ingeniería Ambiental",
        4: "Química Analítica | Edafología y Geomorfología | Fenómenos de Transporte | Balance de Materia y Energía | Meteorología y Climatología | "
           "Diseño Asistido por Computadora",
        5: "Fisicoquímica | Bioquímica Ambiental | Mecánica de Fluidos | Estadística Aplicada | Economía y Valoración Ambiental | "
           "Cartografía y Teledetección",
        6: "Análisis Instrumental | Contaminación y Remediación de Suelos | Hidrología y Gestión de Cuencas Hidrográficas | "
           "Seguridad e Higiene Industrial | Costos y Presupuestos en Ingeniería Ambiental | Sistemas de Información Georeferenciada",
        7: "Gestión de Riesgos y Desastres | Microbiología Ambiental | Manejo Integral de Residuos Sólidos | Saneamiento Ambiental | Ecoeficiencia | "
           "Caracterización y Monitoreo Ambiental",
        8: "Derecho Ambiental | Biotecnología Ambiental | Control de la Contaminación Atmosférica | Contaminación y Tratamiento de Agua | "
           "Gestión de Proyectos Ambientales | Planificación Urbana y Ordenamiento Territorial",
        9: "Ing. de Procesos Industriales Sostenibles | Modelamiento y Simulación Ambiental | Sistemas Integrados de Gestión",
        10: "Diseño de Plantas de Tratam. de Aguas Residuales | Diseño de Relleno Sanitario y de Bioseguridad | Instrumentos de Gestión Ambiental | "
            "Energías Renovables | Auditoría Ambiental"}),
    "Ingeniería Industrial": ("ingenieriaindustrial.pdf", {
        1: "Desarrollo del Pensamiento Lógico | Lectura Crítica y Redacción de Textos | Desarrollo Personal | Introducción al Análisis Matemático | "
           "Química General | Introducción a la Ingeniería Industrial | Expresión Gráfica en Ingeniería",
        2: "Ética, Convivencia Humana y Ciudadanía | Sociedad, Cultura y Ecología | Cultura Investigativa y Pensamiento Crítico | "
           "Análisis Matemático I | Física General I | Álgebra Lineal",
        3: "Dibujo de Ingeniería I | Química Industrial | Física General II | Análisis Matemático II | Lenguaje de Programación | Microeconomía",
        4: "Diseño de Ingeniería II | Estadística I | Mecánica de Sólidos | Ecuaciones Diferenciales | Macroeconomía | Termodinámica",
        5: "Ingeniería Eléctrica | Estadística II | Metodología de la Investigación | Materiales Industriales | Contabilidad Empresarial | "
           "Operaciones y Procesos Industriales",
        6: "Estudio del Trabajo I | Investigación de Mercados | Maquinarias y Equipos Industriales | Base de Datos | Costos Industriales | "
           "Procesos Industriales | Métodos Numéricos Computacionales",
        7: "Marketing | Investigación de Operaciones I | Seguridad y Salud Ocupacional | Estudio del Trabajo II | Gestión de Procesos | "
           "Ingeniería Económica y Financiera",
        8: "Logística | Investigación de Operaciones II | Ingeniería Ambiental | Planeamiento y Control de Operaciones | Control de Calidad | "
           "Diseño de Productos",
        9: "Simulación de Sistemas | Gestión de Calidad | Ingeniería de Software | Formulación y Evaluación de Proyectos | "
           "Sistemas Integrados de Gestión | Sistemas de Producción Avanzados",
        10: "Gestión Estratégica de Organizaciones | Administración de Recursos Humanos | Diseño de Plantas Industriales | Gerencia de Proyectos | "
            "Sistema de Información Gerencial | Gerencia de Operaciones"}),
    "Historia": ("historia.pdf", {
        1: "Desarrollo Personal y Orientación Vocacional | Desarrollo del Pensamiento Lógico Matemático | "
           "Gestión de los Aprendizajes y Estrategias de Estudio | Lectura Crítica y Redacción de Textos Académicos | Historia de la Cultura | "
           "Introducción a la Historia",
        2: "Sociedad, Cultura y Ecología | Cultura Investigativa y Pensamiento Crítico | Fundamentos de Filosofía | "
           "Identidad Cultural Regional, Nacional e Internacional | Fuentes Históricas I | Ética, Convivencia Humana y Ciudadanía",
        3: "Historia Mundial I | Arqueología Peruana | Historia de América I | Fuentes Históricas II | Teoría Social | Historia del Arte I",
        4: "Historia Mundial II | Historia del Perú I | Historia del Arte II | Historia de América II | Paleografía Hispanoamericana | "
           "Historiografía General",
        5: "Historia Mundial III | Historia del Perú II | Metodología Investigación Histórica | Historia de América III | "
           "Sem. de Etnohistoria Rural Andina | Historiografía Peruana",
        6: "Historia Mundial IV | Historia del Perú III | Archivística | Historia Ambiental Andina | Seminario de Historia Colonial",
        7: "Historia Cultural | Historia del Perú IV | Museología | Historia de la Mujer y el Género | Seminario de Historia Republicana",
        8: "Historia del Perú V | Conservación del Patrimonio Cultural | Didáctica de la Historia | Seminario de Historia Regional",
        9: "Seminario de Investigación I",
        10: "Seminario de Investigación II"}),
    "Arqueología": ("arqueologia.pdf", {
        1: "Antropología General | Historia de la Cultura | Desarrollo Personal | Desarrollo del Pensamiento Lógico Matemático | "
           "Gestión de los Aprendizajes | Lectura Crítica y Redacción de Textos Académicos",
        2: "Sociedad, Cultura y Ecología | Cultura Investigativa y Pensamiento Crítico | Ética, Convivencia Humana y Ciudadanía | "
           "Identidad Cultural Regional, Nacional e Internacional | Fundamentos de Filosofía | Arqueología General",
        3: "Biología General | Teoría de las Formaciones Sociales | Historia del Arte | Deontología Arqueológica | Prehistoria General | "
           "Arqueología del Viejo Mundo",
        4: "Arquitectura General | Arqueología Peruana I | Métodos y Técnicas de Investigación en Arqueología I | Arqueología Americana I | "
           "Estadística Aplicada a la Arqueología",
        5: "Arqueología Peruana II | Métodos y Técnicas de Investigación en Arqueología II | Escuelas y Teorías Arqueológicas I | Etnohistoria | "
           "Arqueología Americana II",
        6: "Arqueología Peruana III | Métodos y Técnicas de Investigación en Arqueología III | Escuelas y Teorías Arqueológicas II | "
           "Arqueobiología | Antropología Física",
        7: "Arqueología Peruana IV | Métodos y Técnicas de Investigación en Arqueología IV | Etnografía Andina | Cerámica para Arqueólogos | "
           "Seminario: Origen del Estado Prehispánico",
        8: "Tecnología Andina | Seminario: Diseño y Evaluación de Proyectos | Geología para Arqueólogos | "
           "Conservación y Gestión del Patrimonio Cultural | Estilística e Iconografía",
        9: "Seminario de Investigación I",
        10: "Seminario de Investigación II"}),
    "Antropología": ("antropologia.pdf", {
        1: "Antropología General I | Lectura Crítica y Redacción de Textos Académicos | Gestión de los Aprendizajes y Estrategias de Estudio | "
           "Historia de la Cultura | Desarrollo del Pensamiento Lógico Matemático | Desarrollo Personal",
        2: "Antropología General II | Cultura Investigativa y Pensamiento Crítico | Sociedad, Cultura y Ecología | "
           "Identidad Cultural, Regional, Nacional e Internacional | Fundamentos de Economía | Ética Convivencia Humana y Ciudadanía",
        3: "Antropología Filosófica | Antropología de la Educación Intercultural | Epistemología de la Ciencia | Antropología Psicológica | "
           "Estado y Sociedad Prehispánica y Colonial | Antropología de la Salud",
        4: "Simbolismo y Ritual | Estadística Demográfica | Teoría Social | Estructura Social y Parentesco | Historia Republicana | "
           "Antropología Biológica y Física",
        5: "Etnografía y Etnología | Legislación y Políticas de Desarrollo Social | Escuelas y Teorías Antropológicas I | Antropología Económica | "
           "Antropología Lingüística | Antropología Forense",
        6: "Etnología Comparada | Planificación Estratégica | Escuelas y Teorías Antropológicas II | La Antropología en el Perú | "
           "Antropología y Género | Antropología Amazónica",
        7: "Métodos y Técnicas de Investigación Social I | Diseño y Gestión de Proyectos de Desarrollo | Tecnología y Cambio Sociocultural | "
           "Antropología de las Organizaciones | Antropología Política | Antropología Urbana",
        8: "Métodos y Técnicas de Investigación Social II | Monitoreo y Evaluación de Proyectos de Desarrollo | Antropología Aplicada | "
           "Antropología Empresarial | Métod. y Técnic. de Formación y Capacitación Comunitaria | Gestión y Promoción del Patrimonio Cultural"}),
    "Contabilidad y Finanzas": ("contabilidad.pdf", {
        1: "Doctrina Contable | Desarrollo Personal | Gestión de los Aprendizajes | Desarrollo del Pensamiento Lógico Matemático | "
           "Lectura Crítica y Redacción de Textos Académicos | Fundamentos de Economía",
        2: "Contabilidad I | Ética, Convivencia Humana y Ciudadana | Cultura Investigativa y Pensamiento Crítico | Análisis Matemático | "
           "Sociedad, Cultura y Ecología | Identidad Cultural Regional Nacional e Internacional",
        3: "Contabilidad II | Microeconomía | Metodología de la Investigación Científica | Matemáticas Financieras | Introducción al Derecho | "
           "Fundamentos de Administración y Gestión de Negocios",
        4: "Contabilidad de Sociedades | Macroeconomía | Contabilidad de Costos I | Estadística Aplicada | Derecho Laboral y Empresarial",
        5: "Presupuestos Empresariales | Comercio Internacional | Contabilidad de Costos II | Contabilidad Sectorial | Informática Contable",
        6: "Contabilidad Superior I | Contabilidad Gerencial | Sistemas de Información Gerencial | Planeamiento Estratégico | Finanzas I",
        7: "Contabilidad Superior II | Auditoría I | Seminario Taller | Tributación I | Finanzas II | Peritaje Contable y Valoración de Empresas",
        8: "Contabilidad Gubernamental | Auditoría II | Contabilidad de Instituciones Financieras | Tributación II | Administración de Operaciones",
        9: "Presupuesto Público | Auditoría Gubernamental | Auditoría Tributaria | Análisis de Estados Financieros",
        10: "Finanzas Públicas | Elaboración y Evaluación de Proyectos de Inversión | Auditoría Interna | "
            "Solución de Conflictos y Negociación en la Empresa"}),
    # Without the "Optativo" boxes of cycles 1 and 2 (Química General, Biología General).
    "Ingeniería Agroindustrial": ("ingenieriaagroindustrial.pdf", {
        1: "Desarrollo del Pensamiento Lógico - Matemático | Lectura Crítica y Redacción de Textos Académicos | Desarrollo Personal | "
           "Introducción al Análisis Matemático | Introduc. a la Ing. Agroindustrial",
        2: "Ética, Convivencia Humana y Ciudadanía | Sociedad Cultura y Ecología | Cultura Investigativa y Pensamiento Crítico | "
           "Análisis Matemático | Química Orgánica",
        3: "Física General | Geometría Descriptiva y CAD | Cálculo Integral | Bioquímica General | Estadística General | Química Analítica",
        4: "Termodinámica | Química y Análisis de los Prod. Agroind. | Ecuaciones Diferenciales | Fisiología Postcosecha y Animales de Beneficio | "
           "Microbiología General | Principios de Electricidad y Electrónica",
        5: "Lenguaje de Programación | Métodos Estadísticos para la Investigación | Fenómenos de Transporte | Fisicoquímica Agroindustrial | "
           "Microbiología Agroindustrial | Economía General",
        6: "Resistencia de Materiales en Agroindustria | Sensometría | Ingeniería de Operaciones I | Principios de Control y Automatización | "
           "Métodos de Conservación de Alimentos | Contabilidad General y Costos",
        7: "Control y Aseguramiento de la Calidad | Metodología de la Investigación | Ingeniería de Operaciones II | "
           "Tecnología de Refrigeración y Congelación | Tecnología Agroindustrial I | Administración y Finanzas de Empresas",
        8: "Gestión de Calidad e Inocuidad | Biotecnología y Bioingeniería | Sistemas de Envase y Embalaje | Agronegocios | "
           "Tecnología Agroindustrial II | Contrataciones del Estado",
        9: "Sistemas Integrados de Gestión | Logística | Gestión de la Innovación e Investigación | Tecnología Agroindustrial III | "
           "Diseño y Formulación de Proyectos Agroindustriales",
        10: "Auditorias de Sistemas de Gestión | Gestión de la Información Científica | Planeamiento y Control de la Producción"}),
    "Trabajo Social": ("trabajosocial.pdf", {
        1: "Desarrollo del Pensamiento Lógico Matemático | Desarrollo Personal | Gestión de Aprendizaje y Estrategias de Estudio | "
           "Lectura Crítica y Redacción de Textos Académicos | Estadística Social I | Antropología General",
        2: "Cultura Investigativa y Pensamiento Crítico | Ética Convivencia Humana y Ciudadana | "
           "Identidad Cultural y Regional, Nacional e Internacional | Fundamentos de Economía Política | Introducción al Trabajo Social | "
           "Sociedad, Cultura y Ecología",
        3: "Investigación en TS I | Método del Trabajo Social I | Fundamentos Filosóficos de TS | Promoción Social | "
           "Habilidades de Comunicación Interpersonal y Colectiva | Realidad Peruana",
        4: "Investigación en TS II | Método del Trabajo Social II | Trabajo Social Comunitario | Animación Sociocultural | "
           "Planificación Estratégica | Antropología Urbana y Rural Peruana",
        5: "Trabajo Social Individual y Familiar | Psicología Social | Derecho de Familia | Proyectos Sociales | Trabajo Social y Derechos Humanos",
        6: "Trabajo Social con Grupos | Legislación Laboral | Administración en Trabajo Social | Sociología de la Familia | Psicología Evolutiva",
        7: "Trabajo Social, Consejería y Conciliación | Gerencia Social | Trabajo Social y Políticas Sociales | Vulnerabilidad y Riesgo Social | "
           "Gestión del Bienestar Social",
        8: "Responsabilidad Social | Terapia Familiar en Trabajo Social | Ética Profesional en Trabajo Social | Trabajo Social y Minorías | "
           "Gestión del Talento Humano",
        9: "Sistematización I | Manejo de Conflictos Laborales y Socioambientales",
        10: "Sistematización II | Peritaje Social"}),
    "Ingeniería de Materiales": ("ingenieriamateriales.pdf", {
        1: "Lectura Crítica y Redacción de Textos Académicos | Introducción al Análisis Matemático | Desarrollo Personal | "
           "Desarrollo del Pensamiento Lógico Matemático | Química General | Introducción a la Ingeniería de Materiales",
        2: "Cultura Investigativa y Pensamiento Crítico | Análisis Matemático | Ética Conviven. Humana y Ciudadanía | Sociedad, Cultura y Ecología | "
           "Química General II | Física General I",
        3: "Seguridad y Salud en el Trabajo | Análisis Matemático II | Física General II | Gestión Ambiental | Química Analítica Cuantitativa",
        4: "Mecánica de los Materiales | Física Cuántica y Óptica | Termodinámica de los Materiales | Métodos Numéricos | Química Orgánica",
        5: "Estructura de los Materiales | Fenómenos de Transporte | Caracterización de Materiales | Estadística Aplicada a la Ingeniería | "
           "Metodología de la Investigación",
        6: "Transformaciones de Fases | Materiales Poliméricos | Diseño Asistido por Computadora | Materiales Cerámicos | "
           "Propiedades Eléctricas, Magnéticas y Ópticas",
        7: "Materiales Metálicos | Procesamiento de Polímeros | Procesamiento de Cerámicos | Tecnología del Concreto | Materiales Semiconductores",
        8: "Mecánica de Fractura | Materiales Compuestos | Procesamiento de Metales | Reciclado de Materiales | Corrosión y Degradación de Materiales",
        9: "Selección de Materiales | Procesamiento de Materiales Compuestos | Unión de Materiales | Ensayos No Destructivos",
        10: "Diseño de Materiales | Análisis de Falla e Integridad Estructural | Evaluación y Control de Calidad | "
            "Simulación y Análisis de Elementos Finitos"}),
    "Ciencia Política y Gobernabilidad": ("cienciaspoliticas.pdf", {
        1: "Desarrollo Personal | Desarrollo del Pensamiento Lógico Matemático | Gestión de los Aprendizajes y Estrategias de Estudio | "
           "Lectura Crítica y Redacción de Textos Académicos | Antropología General | Introducción a la Ciencia Política",
        2: "Sociedad, Cultura y Ecología | Cultura Investigativa y Pensamiento Crítico | Ética, Convivencia Humana y Ciudadanía | "
           "Identidad Cultural Regional, Nacional e Internacional | Fundamentos de Filosofía | Regionalismo e Integración",
        3: "Economía General | Teoría del Poder Político | Estadística para el Análisis Político | Derecho Constitucional I | Ecología Política | "
           "Teoría del Estado",
        4: "Derechos Humanos y Derecho Humanitario | Economía Política Internacional | Geopolítica y Gobernanza Global | Derecho Constitucional II | "
           "Reforma del Estado y Descentralización | Estado y Política en el Perú",
        5: "Administración Pública y Gestión | Relaciones Internacionales | Teoría Política Clásica Medioeval | "
           "Diseño y Metodología de la Investigación Política I | Derecho Administrativo | Estadística para el Análisis Político II",
        6: "Planificación y Presupuesto Público | Teoría Política Moderna | Diseño y Metodología de la Investigación Política II | Política Comparada",
        7: "Derecho Parlamentario | Teoría Política Contemporánea | Partidos y Sistemas de Partidos | Sistema Electoral Peruano | "
           "Servicios Públicos y Reguladoras | Delitos contra la Administración Pública",
        8: "Procesos Políticos | Teoría de la Democracia | Teoría de las Decisiones y Estrategia Política | Ética Profesional y Política | "
           "Política Comercial y Negociaciones Internacionales (UE Perú) | Derecho Internacional y Derecho de Integración",
        9: "Comunicación Política I",
        10: "Comunicación Política II"}),
}


def filas() -> list[list]:
    return [["PER", "4", programa, "grado", (n + 1) // 2, f"ciclo {n}", materia.strip(), BASE + archivo]
            for programa, (archivo, ciclos) in PLANES.items() for n, materias in ciclos.items() for materia in materias.split(" | ")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(COLUMNAS)
        w.writerows(f + [""] * (len(COLUMNAS) - 8) for f in filas())
    print(f"{len(filas())} materias, {len(PLANES)} carreras")


if __name__ == "__main__":
    main()
