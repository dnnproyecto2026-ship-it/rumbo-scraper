"""Plans of fifteen master's programmes of the Universidad del Desarrollo (Chile, SIES 45), from the malla PDF that each
programme's page on postgrados.udd.cl/programas/<programa>/ shows in its "Malla Curricular" block (the Adobe viewer's
`location.url`). The grids are drawn a different way by each faculty, so they were read from the image, box by box.

Not here: electives ("Electivo", "Bloque Electivo", the elective courses offered), the compulsory law courses ("Curso Ley
N° 21.369", "Módulo Ley N°20.845", "Curso Zigna"), the thesis or graduation line ("Proyecto de Grado", "Proyecto de
intervención", "Tutoría de Intervención Educacional", "Capstone", "Seminario de Grado", "Actividad de grado", examen de
grado), the diplomados' headings and the bars that cross the whole plan (portfolio, colloquia, forum). Marks after a name
("*", "***") are left out. Programmes in bimestres are counted six to a year.

    python -m rumbo_scraper.paises.mallas_udd_posgrado_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import re
import sys

from rumbo_scraper.paises import planes

B = "https://postgrados.udd.cl/files/2024/08/"
MALLAS = f"""
= MAGISTER DE GESTION EN SALUD | {B}malla_mgs_cs_fm_udd_2026.pdf
semestre 1: Registros Públicos para la Gestión en Salud | Dirección de Marketing | Elementos de Salud Pública | Sistemas, Política y Regulación de Salud | Operaciones y Logística | Dirección Estratégica y Casos de Instituciones de Salud | Economía en Salud | Emprendimiento
semestre 2: Modelo de Atención Hospitalaria | Desarrollo Organizacional | Epidemiología Hospitalaria | Contabilidad Financiera Aplicada a Inst. de Salud | Gestión Sanitaria para Instituciones de Salud | Salud Ocupacional en Instituciones de Salud | Habilidades Gerenciales | Elementos de Epidemiología General | Emergencias Sanitarias | Método Cualitativos para la Gestión
semestre 3: Diagnóstico de Situación de Salud | Manejo y Gestión del Clima Laboral | Gestión de las IAAS | Calidad y Acreditación de Servicios de Salud | Finanzas | Evaluación de Proyectos | Finanzas y Control de Gestión | Ética | Taller de Modelos de Gestión
= MAGISTER INTERUNIVERSITARIO DE BIOETICA | {B}malla_academica_mbio.pdf
semestre 1: Historia y fundamentación de la bioética | Fundamentos filosóficos I | Bioética global | Bioética y justicia
semestre 2: Bioética y salud pública | Bioética y derecho / DDHH | Educación en bioética | Bases para la intervención e investigación en Bioética
semestre 3: Ética de la investigación y Comités de Ética Científicos | Fundamentos filosóficos II | Relación clínica y Comités de Ética Asistenciales | Antropología filosófica
semestre 4: Bioética y Genética | Ética clínica del inicio de la vida | Ética clínica del final de la vida | Muerte y morir
= MAGISTER EN INTERVENCION PSICOLOGICA INFANTOJUVENIL: ABORDAJE MULTINIVEL | {B}malla-mipi-2027.pdf
semestre 1: Modelos y políticas públicas para ansiedad, estrés y regulación emocional | Diagnóstico multinivel en ansiedad y estrés infantojuvenil | Habilidades de intervención: Ansiedad | Intervención basada en la evidencia
semestre 2: Modelos y políticas públicas para cuadros depresivos y conductas suicidas | Diagnóstico multinivel en cuadros depresivos infantojuveniles | Habilidades de intervención: Depresión | Modelos psicoterapéuticos
semestre 3: Diagnóstico multinivel en neurodiversidad | Habilidades clínicas y Persona del terapeuta I | Práctica clínica supervisada I
semestre 4: Diagnóstico multinivel en parentalidad | Habilidades clínicas y Persona del terapeuta II | Práctica clínica supervisada II
= MAGISTER EN PSICOLOGIA EDUCACIONAL | {B}malla.pdf
semestre 1: Políticas y Normativas Educativas | Aprendizaje, Cognición y Desarrollo Humano | Innovación Educativa y Tecnologías Emergentes | Intervención Educacional Basada en Evidencia
semestre 2: Bienestar y Salud Mental en Educación | Gestión de la Convivencia Educativa | Diseño de Intervenciones en Aprendizaje Socioemocional | Diagnóstico Educativo Multinivel
semestre 3: Inclusión y Diversidad en Educación | Avances en Neurociencia Educativa | Diseño de Entornos de Aprendizaje Inclusivo
semestre 4: Gestión y Transferencia de Proyectos Educativos
= MAGISTER EN DISEÑO E INNOVACION SOSTENIBLE | {B}malla-madis.pdf
semestre 1: Desafíos globales | Desarrollo sostenible | Diseño de Escenarios futuros | Diseño e Innovación Sostenible | Investigación para la Innovación | Investigación cualitativa y cuantitativa en innovación | Estrategia Empresarial | Innovación y Sostenibilidad Organizacional
semestre 2: Innovación Pública | Economía circular | Innovación Estratégica | Diseño de Sistemas Interactivos | Modelos de negocio | Business Intelligence | Visualización de Datos
semestre 3: Gestión y Financiamiento de proyectos
= MAGISTER EN GOBIERNO CORPORATIVO, SOSTENIBILIDAD Y COMPLIANCE | {B}malla-mgcsc-24-11-2026.pdf
bimestre 1: Introducción al Gobierno Corporativo | Administración: directorio y gerencia | Accionistas
bimestre 2: Información, Transparencia en los Mercados y Buenas Prácticas | Gobierno Corporativo en Instituciones Especiales | Gobierno Corporativo, Inteligencia Artificial y Protección de Datos
bimestre 3: Introducción a la Sostenibilidad | Sostenibilidad Corporativa y Economía Circular | Marketing Sostenible y Greenwashing | Gobierno Corporativo y Compliance como Estrategia de Sostenibilidad | Sustainable Supply Chain
bimestre 4: Análisis de Entorno y Manejo de Crisis | Fundamentos y Marco Legal del Compliance | Diseño e Implementación de Modelos de Cumplimiento
bimestre 5: Taller Prático: Protocolos, Controles y Matrices de Riesgo | Canales de Denuncia e Investigación Internos | Behavioral Compliance y Cultura Ética
bimestre 6: Compliance Sectorial: Laboral; Protección de Datos Personales e IA. | Compliance Sectorial: Tributario; Ambiental; DD.HH; Consumidor y Libre Competencia
bimestre 7: Compliance Sector Público | Delitos Económicos y Responsabilidad Penal de la Persona Jurídica | Delitos Económicos: Parte Especial
= MAGISTER EN DERECHO AMBIENTAL | {B}malla-mda-2026-mda.pdf
a1: Bases del Derecho Ambiental | Política e Institucionalidad Ambiental | Derecho Constitucional, Administrativo, y Procesal Ambiental | Derecho Internacional del Medioambiente | Evaluación de Impacto Ambiental y Otros Instrumentos de Gestión | Derecho Penal Ambiental y Responsabilidad | Derecho Administrativo Sancionador y Permisos Ambientales
a2: Derecho de la Energía | Derecho de la Sustentabilidad | Derecho Minero y Derecho de Aguas | Derecho Económico Ambiental | Métodos de Solución de Conflictos Ambientales | Biodiversidad y Áreas Protegidas | Control de Contaminación y Gestión de Químicos
= MAGISTER EN DERECHO DE LA EMPRESA | {B}malla-24-11-2027-mde-sin-mencion.pdf
semestre 1: Contabilidad y Finanzas Corporativas | Derecho Societario | Reorganización Empresarial | Financiamiento, Empresa y Derecho | Gobierno Corporativo y Sostenibilidad
semestre 2: Libertad Económica y Libre Competencia | Insolvencia y Empresa | Derecho Administrativo y Empresa | Derecho Ambiental | Propiedad Intelectual e Industrial
semestre 3: Derecho del Trabajo y Empresa | Tributación de la Empresa | Compliance en la Empresa
semestre 4: Responsabilidad Penal de la Empresa | Responsabilidad Civil | Incumplimiento Contractual y la Indemnización de Perjuicio | Responsabilidad Civil en Sectores Especiales | Negociación y otros medios alternativos de solución de conflicto
= MAGISTER EN DESARROLLO ORGANIZACIONAL Y DIRECCION DE PERSONAS | {B}malla-mdo-2026.pdf
semestre 1: Claves de la Dirección Estratégica de Personas | Planificacion e Indicadores en Direccion Estrategica de Personas | Atracción y Desarrollo del Talento
semestre 2: Desarrollo Organizacional para el Siglo XXI | Diagnostico Organizacional I | Intervencion Organizacional y Gestion del Cambio | Recursos Tecnologicos para la Gestion de Personas
semestre 3: Diagnostico Organizacional II | Actualizaciones en Desempeño y Compensacion | Analitica de Personas y Decisiones Basadas en Evidencia | Proyectos de Consultoria
semestre 4: Laboratorio de Innovacion | Compromiso, Bienestar y Salud en el Trabajo | Inteligencia Artificial, Neurociencia y Talento Humano | Liderazgo y Equipos en la Sociedad Digital
= MAGISTER EN INNOVACION CURRICULAR Y EVALUACION EDUCATIVA | {B}malla-1-1.pdf
bimestre 1: Tecnologías Educativas, IA y STEM
bimestre 2: Teorías y Modelos Curriculares | Técnicas de Recolección de Datos | Fundamentos de la Innovación Educativa
bimestre 3: Curriculum para la transformación Educativa | Desafíos de la Evaluación
bimestre 4: Instrumentos de Evaluación | Diagnóstico Institucional Focalizado | Gestión Institucional de la Innovación
a2 bimestres 5 y 6: Diseño de Proyectos Educativos Innovadores | Evaluación del Curriculum | Estándares de Calidad y Resultados de Aprendizaje | Diseño e Implementación de la Innovación
= MAGISTER EN INCLUSION EDUCATIVA | {B}malla-mie.pdf
semestre 1: Modelos sociales, políticos y normativos de la educación inclusiva en Chile y el mundo | Gestión del curriculum a través de la experiencia de aprendizaje mediado | Diagnostico institucional focalizado | Prácticas pedagógicas inclusivas desde la educación escolar y la educación superior
semestre 2: Instrumentos de evaluación para el aprendizaje | Diseño e implementación de la innovación | Liderazgo para la inclusión y la convivencia escolar | Diseño curricular desde la óptica inclusiva | Bases neurocientíficas del aprendizaje para todos
semestre 3: Desarrollo de competencias socioemocionales en el docente | Prácticas colaborativas para el trabajo en equipos interdisciplinarios al interior de la escuela y con las comunidades | Inteligencia artificial generativa y recursos tecnológicos aplicados al aula inclusiva | Ecosistema de Inclusión
= MAGISTER EN LIDERAZGO Y GESTION EDUCATIVA | {B}malla-academica-mlge-1.pdf
semestre 1: Liderazgo para el Aprendizaje de Todos los Estudiantes | Contexto de Política Nacional e Internacional: Rol de los Líderes Escolares | Diagnóstico Institucional Focalizado | Uso de Datos para la Toma de Decisiones con Foco en los Aprendizajes
semestre 2: Liderazgo para la Inclusión y la Convivencia Escolar | Desarrollo y Acompañamiento Profesional Docente | Diseño e Implementación de la Innovación | Comunicación Estratégica | Liderazgo para la colaboración y el desarrollo de Comunidades Profesionales Aprendizajes
semestre 3: Gestión de Personas | Gestión Estratégica de Recursos | Proyectos Educativos
= MAGISTER EN DATA SCIENCE | {B}malla-mds.pdf
bimestre 1: Data e IA para los Negocios | Análisis de datos | Liderazgo en las organizaciones-Teoría y Prácticas Avanzadas
bimestre 2: Machine Learning | Visualización de Datos y Storytelling | Diseño de Ecosistemas de datos para Data Science
bimestre 3: Redes y Sistemas Complejos | Deep Learning
bimestre 4: Big Data y Cloud Computing | Procesamiento de lenguaje Natural
bimestre 5: Análisis de Big Data | Entornos Digitales, Servicios de Innovación e Inteligencia Artificial
bimestre 6: Aplicaciones de IA Generativa | Gobierno de Empresas Impulsadas por Datos y Decisiones Éticas
bimestre 7: Desarrollo de Productos de Datos + AutoML
= MAGISTER EN GESTION DE LA SUSTENTABILIDAD | {B}malla-mags.pdf
bimestre 1: Legislación, Política y Ética Ambiental | Liderazgo en las Organizaciones - Teoría y Prácticas Avanzadas | Sustentabilidad Corporativa
bimestre 2: Finanzas Sostenibles | Desafíos en Sustentabilidad Global | Economía de la Sustentabilidad
bimestre 3: Sistemas Energéticos | Sistemas Hídricos | Economía Circular y Producción Sostenible
bimestre 4: Mitigación y Adaptación al Cambio Climático | Sustainable Supply Chain Management | Desarrollo Sustentable
bimestre 5: Entornos Digitales, Servicios de Innovación e Inteligencia Artificial | Taller de Dirección de Empresas
bimestre 6: Visualización de Datos y Storytelling
= MAGISTER EN INGENIERIA INDUSTRIAL Y DE SISTEMAS | {B}malla-miis.pdf
bimestre 1: Logística y Gestión de la Cadena de Abastecimiento | Consultoría en Gestión de Operaciones | Liderazgo en las Organizaciones - Teoría y Prácticas Avanzadas
bimestre 2: Tópicos Avanzados en Mejora Continua | Consultoría en Gestión de Capital Humano y Comportamiento Organizacional | Desafíos en Sustentabilidad Global
bimestre 3: Gestión Financiera y Corporativa | Tópicos en Dirección y Gestión de Proyectos | Planificación, Toma de Decisiones y Estrategia Competitiva
bimestre 4: Proyecto Integrador en la Empresa I | Análisis de Marketing para la Gestión de Innovaciones, Productos y Marcas | Diseño y Gestión de Organizaciones y de Negocios
bimestre 5: Proyecto Integrador en la Empresa II | Entornos Digitales, Servicios de Innovación e Inteligencia Artificial
bimestre 6: Gobierno de Empresas Impulsadas por Datos y Decisiones Éticas
"""


def anio_y_periodo(termino: str) -> tuple:
    explicito = re.match(r"a(\d)\b ?(.*)", termino)
    if explicito:
        return int(explicito[1]), explicito[2]
    numero = re.match(r"(semestre|bimestre) (\d+)", termino)
    if not numero:
        return "", termino
    por_anio = 2 if numero[1] == "semestre" else 6
    return (int(numero[2]) + por_anio - 1) // por_anio, termino


def filas() -> list[tuple]:
    salida, cabeza = [], None
    for linea in MALLAS.strip().splitlines():
        if linea.startswith("= "):
            cabeza = [c.strip() for c in linea[2:].split(" | ")]
            continue
        termino, _, nombres = linea.partition(":")
        programa, url = cabeza
        salida += [("CHL", "45", programa, "maestria", *anio_y_periodo(termino.strip()), n.strip(), url)
                   for n in nombres.split(" | ")]
    return salida


def main() -> None:
    todas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(todas)
    print(len(todas), "filas", len({f[2] for f in todas}), "programas")


if __name__ == "__main__":
    main()
