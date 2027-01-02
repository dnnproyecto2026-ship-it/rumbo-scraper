"""Plans of studies of 13 careers of the Universidad de Playa Ancha (Chile, 83) copied by hand from the grid each career's page links:
Nutrición and the technical careers of its Instituto Tecnológico, which `mallas_upla` does not cover.

Not here: "Sello UPLA", "Formación Complementaria", practices, titulación work, milestones ("Hito") and Nutrición's two wide boxes, which
belong to no semester. The obvious misprints of the grids are put right. Without a grid on the site: Pedagogía en Química y Ciencias,
Administración de Empresas and Soporte Tecnológico.

    python -m rumbo_scraper.paises.mallas_upla_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

ITEC = "institutotecnologico/wp-content/uploads/2026/10/20261029_itec_"
MALLA = "_malla-curricular.pdf"
RRHH = [
    "TIC para la Vida Académica|Comunicación Oral y Escrita en Español|Análisis, Diseño y Descripción de Cargos|"
    "Introducción a las Matemáticas|Procesos Administrativos en Organizaciones|Contabilidad para la Administración",
    "Herramientas Digitales para la Gestión de Personal|Taller de Comunicación, Liderazgo y Trabajo en Equipo|"
    "Procesos de Reclutamiento, Selección e Inducción de Personas|Valoración de Cargos y Estructuras Salariales|"
    "Legislación Laboral y Seguridad Social|Entorno Económico y Mercado Laboral",
    "Lengua Extranjera Oral y Escrita (Inglés) Nivel Elemental|Taller de Negociación y Gestión de Conflictos Laborales|"
    "Capacitación y Desarrollo del Talento|Taller de Remuneraciones, Compensaciones y Beneficios|"
    "Gestión del Clima, Diversidad e Inclusión Laboral|Contabilidad de Costos y Presupuestos",
    "Proyección Laboral e Innovación|Gestión del Desempeño y Retroalimentación|Gestión del Cambio y Desarrollo Organizacional|"
    "Control de Procesos y Gestión de Indicadores en Recursos Humanos"]
PLANES = [  # (programme, address, modality, campus, the subjects of each semester); modality and campus only where the registry has others too
    ("NUTRICION Y DIETETICA", "admision/wp-content/uploads/2026/10/20261028_facultad-salud_nutricion-malla-curricular.pdf", "", "", [
        "TIC para la Vida Académica|Introducción a la Nutrición y Dietética|Matemática|Química|Biología Molecular y Genética|Alimentos",
        "Comunicación Oral y Escrita en Español|Salud Pública|Microbiología y Parasitología|Anatomía y Fisiología Funcional|"
        "Fundamentos Bioquímicos de los Nutrientes|Tecnología y Análisis de los Alimentos",
        "Lengua Extranjera Oral y Escrita (Inglés) - Nivel elemental|Promoción de la Salud|Psiconutrición|"
        "Fisiología y Fisiopatología General|Bases de la Nutrición en Macronutrientes|Alimentos Procesados",
        "Lengua Extranjera Oral y Escrita (Inglés) - Nivel básico|Fisiología y Fisiopatología Específica|"
        "Bases de la Nutrición en Micronutrientes|Técnicas Culinarias",
        "Lengua Extranjera Oral y Escrita (Inglés) - Nivel básico superior|Comunicación y Educación en Salud|"
        "Alimentación en Etapa Adulta y Persona Mayor|Evaluación Nutricional Adulto y Persona Mayor|"
        "Seguridad e Inocuidad Alimentaria|Formulación de Proyectos en Salud e Innovación",
        "Gestión en Salud|Alimentación en la Etapa Infanto Juvenil|Dietoterapia Ambulatoria Adulto y Persona Mayor|"
        "Evaluación Nutricional Infanto Juvenil|Administración en Servicios de Alimentación",
        "Lectura y Escritura para el Desarrollo Profesional|Salud Familiar y Comunitaria|Bioética e Introducción a la Investigación|"
        "Dietoterapia Hospitalaria Adulto y Persona Mayor|Nutrición en Actividad Física y Deporte|"
        "Gestión en Servicios de Alimentación y Nutrición",
        "Investigación y Estadística en Salud|Dietoterapia Infanto Juvenil|Emprendimiento en el Área de Alimentación"]),
    ("TECNICO EN ADMINISTRACION LOGISTICA", ITEC + "adm-logistica" + MALLA, "", "", [
        "TIC para la Vida Académica|Comunicación Oral y Escrita|Fundamentos de Logística y Cadena de suministro|"
        "Gestión de Compras y Abastecimiento|Introducción a las Matemáticas|Procesos Administrativos en Organizaciones",
        "TIC para la Gestión Logística|Operaciones de Transporte|Gestión Operativa de Inventarios|"
        "Operaciones de Almacenamiento, Bodega y Despacho|Seguridad y Prevención de Riesgos en Logística|"
        "Gestión Presupuestaria en Logística",
        "Lengua Extranjera Oral y Escrita (Inglés) – Nivel Elemental|Gestión de Distribución y Logística de Transporte|"
        "Sistemas de Información para la Gestión y Control de Inventarios|Comercio Electrónico y Logística de Retorno|"
        "Control de Gestión e Indicadores Logísticos|Liderazgo Operativo y Gestión de Equipos",
        "Servicios Logísticos, Experiencia y Satisfacción de Clientes|Economía Circular y Logística Sostenible|"
        "Proyección Laboral e Innovación|Gestión de Calidad en Logística"]),
    ("TECNICO EN ADMINISTRACION PUBLICA", ITEC + "adm-publica" + MALLA, "", "", [
        "TIC para la Vida Académica|Comunicación Oral y Escrita en Español|Marco Legal y Normativo de la Administración Pública|"
        "Gobierno, Estructura y Funcionamiento del Estado|Matemática de Nivelación|Administración en Organizaciones",
        "Herramientas Digitales Aplicadas a la Administración Pública|Transparencia, Acceso a la Información y Gobierno Abierto|"
        "Procesos Administrativos en el Sector Público|Administración Pública Regional y Municipal|Presupuesto y Finanzas Públicas|"
        "Gestión de Personas",
        "Lengua Extranjera Oral y Escrita (Inglés), Nivel Elemental|Modernización del Estado y Gobierno Digital|"
        "Gestión y Análisis de Datos para la Administración Pública|Políticas Públicas y Desarrollo Social|"
        "Contabilidad Gubernamental|Planificación y Control de Gestión",
        "Proyección Laboral e Innovación en el Sector Público|Ética, Probidad e Integridad en la Función Pública|"
        "Taller de Proyectos Públicos y Sociales|Compras Públicas, Licitación y Gestión Documental"]),
    ("TECNICO EN ADMINISTRACION DE RECURSOS HUMANOS", ITEC + "adm-rrhh" + MALLA, "", "", RRHH),
    ("TECNICO EN ADMINISTRACION EN RECURSOS HUMANOS", ITEC + "adm-rrhh" + MALLA, "", "", RRHH),  # the same career in San Felipe
    ("TECNICO EN ANALISIS QUIMICO", ITEC + "analista-quimico" + MALLA, "", "", [
        "TIC para la Vida Académica|Matemática de Nivelación|Química General|Laboratorio de Química General e Instrumentación Básica|"
        "Biología Aplicada al Laboratorio Químico|Prevención de Riesgos y Manejo de Residuos en Laboratorio Químico",
        "Comunicación Oral y Escrita en Español|Física Aplicada al Laboratorio Químico|Química Analítica Cualitativa y Cuantitativa|"
        "Laboratorio de Química Analítica Cualitativa y Cuantitativa|Bioquímica Aplicada al Laboratorio Químico|"
        "Normativa y Gestión Digital en Laboratorios Químicos",
        "Lengua Extranjera Oral y Escrita (Inglés), Nivel Elemental|"
        "Análisis Integral de Alimentos: Ensayos Fisicoquímicos y Sensoriales|Química Orgánica Aplicada|"
        "Laboratorio de Instrumentación Analítica Aplicada|Microbiología Aplicada al Laboratorio Químico|"
        "Sistemas de Gestión de Calidad y Procesos Industriales",
        "Proyección Laboral e Innovación|Química Ambiental Aplicada y Procesos Industriales Sostenibles|"
        "Laboratorio de Química Orgánica Aplicada|Química Verde y Sostenibilidad en el Laboratorio"]),
    ("TECNICO DE NIVEL SUPERIOR ASISTENTE DE LA EDUCACION", ITEC + "asistente-educacion" + MALLA, "", "", [
        "TIC para la Vida Académica|Comunicación Oral y Escrita en Español|Sistema Escolar y Organización de las Instituciones Escolares|"
        "Procesos Administrativos y Registros Escolares|Prevención de Riesgos y Primeros Auxilios en Contextos Escolares|"
        "Identidad, Ética y Rol del Asistente de la Educación",
        "Lengua Extranjera (Inglés) Oral y Escrita, Nivel Elemental|Elaboración de Materiales Didácticos para el Aula Escolar|"
        "Desarrollo Psicosocial y Emocional del Niño y Adolescente|Comunicación Asertiva y Atención de Público en Contextos Escolares|"
        "Normativa, Reglamentos y Protocolos de Convivencia Escolar|TIC para la Gestión y el Apoyo Educativo",
        "Territorio, Comunidad, Familia y Educación Intercultural|Apoyo Pedagógico en Aula Escolar|"
        "Apoyos Educativos Personalizados e Inclusivos|Gestión de Información y Documentación Escolar|"
        "Derechos y Protección Infantojuvenil en Contextos Escolares",
        "Proyección Laboral e Innovación|Apoyo en Procesos de Evaluación de Aprendizajes en Aula Escolar|"
        "Gestión de Conflictos y Mediación en Contextos Escolares|Supervisión y Gestión de Ambientes Escolares"]),
    ("TECNICO EN CONSTRUCCION", ITEC + "construccion" + MALLA, "", "", [
        "TIC para la Vida Académica|Comunicación Oral y Escrita en Español|Procesos Constructivos de Obra Gruesa|"
        "Taller de Construcción de Obra Gruesa|Introducción a las Matemáticas|Taller de Dibujo e Interpretación de Planos de Construcción",
        "Lengua Extranjera Oral y Escrita (Inglés) – Nivel Elemental|Física Aplicada a la Construcción|"
        "Procesos Constructivos de Terminaciones|Taller de Construcción de Terminaciones|Geometría y Cubicación|"
        "Legislación y Prevención de Riesgos en la Construcción",
        "Obras Civiles y Viales|Comportamiento de Estructuras en la Construcción|Tecnología del Hormigón y Control Técnico|"
        "Taller de BIM|Costos y Presupuestos en la Construcción|Topografía de Obras de Construcción",
        "Instalaciones en Edificación|Taller de Instalaciones en Edificación|Proyección Laboral e Innovación|"
        "Planificación, Control de Obras y Sostenibilidad en la Construcción"]),
    ("TECNICO EN CONTABILIDAD GENERAL", ITEC + "contabilidad" + MALLA, "presencial", "", [
        "TIC para la Vida Académica|Comunicación Oral y Escrita en Español|Legislación Comercial y Tributaria|"
        "Fundamentos de Contabilidad|Matemática Básica Aplicada a la Contabilidad|Procesos Administrativos en Organizaciones",
        "Herramientas Digitales para la Contabilidad|Legislación Laboral y Procedimientos de Contratación|"
        "Impuesto a las Ventas y Servicios|Registro y Control de Operaciones Contables|Contabilidad de Costos|"
        "Economía y Finanzas Aplicadas a la Gestión Contable",
        "Lengua Extranjera Oral y Escrita (Inglés), Nivel Elemental|Taller de Remuneraciones y Cotizaciones Provisionales|"
        "Impuesto a la Renta|Contabilidades Específicas|Presupuestos y Control Financiero|Sistemas de Gestión Contable ERP",
        "Proyección Laboral e Innovación|Taller Integrado de Cumplimiento y Declaración Tributaria|Taller de Estados Financieros|"
        "Fundamentos de Auditoría Contable y Control de Gestión"]),
    ("TECNICO EN EDUCACION PARVULARIA", ITEC + "parvularia" + MALLA, "", "", [
        "TIC para la Vida Académica|Psicología del Desarrollo y Aprendizaje en la Primera Infancia|"
        "Fundamentos de la Educación Parvularia|Bienestar Integral, Buen Trato y Enfoque de Derechos en la Primera Infancia|"
        "Juego como Estrategia de Aprendizaje en la Primera Infancia",
        "Comunicación Oral y Escrita en Español|Currículum y Diseño de Experiencias de Aprendizaje en Educación Parvularia|"
        "Acompañamiento Pedagógico en la Primera Infancia|Desarrollo del Lenguaje y Comunicación en la Primera Infancia|"
        "Pensamiento Lógico-Matemático en la Primera Infancia",
        "Lengua Extranjera Oral y Escrita (Inglés), Nivel Elemental|"
        "Inclusión, Diversidad, Género y Participación en Educación Parvularia|"
        "Diseño de Experiencias de Aprendizaje en Sala Cuna y Nivel Medio|Entorno Natural, Sostenibilidad y Contexto Sociocultural|"
        "Expresión Artística y Corporal en la Primera Infancia",
        "Proyección Laboral e Innovación|Implementación de Experiencias de Aprendizaje en Nivel de Transición|"
        "Familia, Comunidad y Territorio en Educación Parvularia|Evaluación del Aprendizaje en Educación Parvularia"]),
    ("TECNICO EN ELECTRICIDAD", ITEC + "electricidad" + MALLA, "", "", [
        "TIC para la Vida Académica|Matemática Básica y Trigonometría Aplicada a la Electricidad|"
        "Física General, Electricidad y Magnetismo|Corriente Continua y Corriente Alterna Monofásica|"
        "Taller de Circuitos Eléctricos y Normativa Básica|Dibujo e Interpretación de Planos Eléctricos",
        "Comunicación Oral y Escrita en Español|Matemática Aplicada a la Electricidad|Transformadores y Generadores|"
        "Corriente Trifásica y Sistemas de Media Tensión|Taller de Instalaciones Eléctricas Residenciales|"
        "Seguridad Eléctrica y Control de Riesgos",
        "Lengua Extranjera oral y escrita (Inglés) Nivel Elemental|Protecciones Eléctricas en Baja Tensión y Puesta a Tierra|"
        "Motores Eléctricos y Accionamiento|Electrónica Aplicada y Automatización|Líneas Eléctricas de Baja y Media Tensión|"
        "Planificación, Cubicación y Sistemas Tarifarios de Proyectos Eléctricos",
        "Protecciones Eléctricas en Media Tensión y Sistemas SCADA|Energías Renovables y Eficiencia Energética|"
        "Proyección Laboral e Innovación|Automatización Avanzada y Domótica"]),
    ("TECNICO EN INTERPRETACION DE LENGUA DE SEÑAS", ITEC + "lengua-senas" + MALLA, "", "Valparaíso", [
        "TIC para la Vida Académica|Comunicación Oral y Escrita en Español|Lengua de Señas en Nivel Elemental|"
        "Desarrollo e Identidad de la Persona Sorda|Taller de Técnicas Interpretativas Básicas|"
        "Taller de Autocuidado del Intérprete de Lengua de Señas",
        "Lingüística Aplicada General|Lengua de Señas en Nivel Básico|Cultura de la Comunidad Sorda|"
        "Taller de Técnicas Interpretativas Intermedias|Recursos Tecnológicos para la Interpretación y la Accesibilidad Comunicacional",
        "Lengua Extranjera oral y escrita (Inglés) Nivel Elemental|"
        "Variación Sociolingüística y Contextualización de la Lengua de Señas|Lengua de Señas en Nivel Intermedio|"
        "Fundamentos de Traducción|Taller de Técnicas Interpretativas Avanzadas|"
        "Marcos Normativos y Éticos del Intérprete de Lengua de Señas",
        "Proyección Laboral e Innovación|Gestión de Servicios de Interpretación en Lengua de Señas|"
        "Lengua de Señas en Nivel Intermedio Alto|Traducción Aplicada a la Lengua de Señas|"
        "Taller de Interpretación en Ámbitos Especializados"]),
    ("TECNICO EN MINERIA", ITEC + "mineria" + MALLA, "", "", [
        "TIC para la Vida Académica|Comunicación Oral y Escrita en Español|Introducción a la Minería|Geología General|"
        "Introducción a las Matemáticas|Taller de Interpretación de Planos y Diagramas Técnicos",
        "Legislación y Prevención de Riesgos en la Minería|Química y Materiales en Minería|Métodos de Explotación Minera|"
        "Geología Aplicada a la Minería|Física Aplicada a Procesos Mineros|Taller de Topografía y Levantamiento Minero",
        "Lengua Extranjera oral y escrita (Inglés) – Nivel Elemental|Procesos en Plantas de Tratamiento de Minerales|"
        "Procesos de Carguío y Transporte|Procesos de Perforación y Tronadura|Gestión Operativa de Procesos Mineros|"
        "Técnicas de Ventilación y Fortificación",
        "Metalurgia Extractiva y Procesos Industriales Mineros|Gestión Ambiental y Desarrollo Sostenible en Minería|"
        "Proyección Laboral e Innovación|Control de Gestión en Operaciones Mineras"]),
    ("TECNICO EN MECANICA INDUSTRIAL",
     "institutotecnologico/wp-content/uploads/2025/12/20251125_tec-mecanica-industrial-itec.pdf", "", "", [
        "TIC para la Vida Académica|Matemática de Nivelación|Materiales y Procesos Industriales|Instrumentación y Metrología|"
        "Física para la Mecánica Industrial|Dibujo Técnico Industrial e Interpretación de Planos",
        "Comunicación Oral y Escrita en Español|Análisis Geométrico y Trigonométrico Industrial|"
        "Procesos de Corte y Soldadura Industrial|Electrotecnia y Seguridad Eléctrica|"
        "Taller de Operación y Mantenimiento de Máquinas y Herramientas|Dibujo Técnico Industrial Asistido por Computadora",
        "Lengua Extranjera Oral y Escrita (Inglés) – Nivel Elemental|Tecnologías Digitales y Mantenimiento Industrial|"
        "Taller de Mantenimiento Industrial|Automatización y Control de Sistemas Industriales|"
        "Máquinas Eléctricas y Eficiencia Energética|Máquinas Térmicas y Sistemas de Energía",
        "Proyección Laboral e Innovación|Elementos de Máquina y Análisis de Confiabilidad|"
        "Taller de Fabricación y Control de Calidad de Piezas Industriales|"
        "Gestión Digital y Técnicas Avanzadas de Mantenimiento Industrial"]),
]


def filas() -> list[list]:
    return [["CHL", "83", programa, "tecnicatura" if programa.startswith("TECNICO") else "grado", (n + 1) // 2, f"semestre {n}",
             materia, "https://www.upla.cl/" + archivo, modalidad, sede]
            for programa, archivo, modalidad, sede, semestres in PLANES
            for n, materias in enumerate(semestres, 1) for materia in materias.split("|")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([[*COLUMNAS, "modalidad", "sede"], *filas()])


if __name__ == "__main__":
    main()
