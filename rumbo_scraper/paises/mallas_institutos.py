"""Plans of studies of five Chilean institutes. Four link a grid PDF with real text and one drawn box per subject: CFT de Arica y
Parinacota (902), CFT Cenco (312), IP Escuela Moderna de Música (129) and IP EATRI (137). CFT de Los Ríos (917) shows pictures: `COPIADAS`.

They differ in the headings: a column per semester in Arica; a column per year with its two halves in the Escuela Moderna, where a box
over both halves lasts the year; a row per term in EATRI; none in the plans for workers of Cenco, whose
subjects go without year. The regular plans of Cenco are drawings: copied by hand, like Los Ríos.

    python -m rumbo_scraper.paises.mallas_institutos SALIDA.tsv CARPETA    # CARPETA: ap/, ce/, em/, ea/ and docs.txt ("ap/enfermeria__0.pdf URL")
"""
from __future__ import annotations

import csv
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_recuadros import ROMANOS, cajas_con_texto
from rumbo_scraper.paises.mallas_uta import palabras_de

TNS = "TECNICO DE NIVEL SUPERIOR EN "
CODIGOS = {"ap": "902", "ce": "312", "em": "129", "ea": "137"}
CARRERAS = {
    "ap": {
        "tns-administracion-empresas": TNS + "ADMINISTRACION DE EMPRESAS", "tns-control-gestion-y-logistica": TNS + "CONTROL DE GESTION Y LOGISTICA",
        "tns-educacion-especial": TNS + "EDUCACION ESPECIAL",
        "tns-educacion-parvularia-primer-ciclo-educacion-basica": TNS + "EDUCACION PARVULARIA Y PRIMER CICLO DE EDUCACION BASICA",
        "tns-gestion-recursos-humanos": TNS + "GESTION DE RECURSOS HUMANOS",
        "tns-laboratorio-clinico-banco-sangre-imagenologia": TNS + "LABORATORIO CLINICO BANCO DE SANGRE E IMAGENOLOGIA|"
                                                             "TNS EN LABORATORIO CLINICO BANCO DE SANGRE E IMAGENOLOGIA",
        "tns-mantenimiento-electromecanico-electromovilidad": TNS + "MANTENIMIENTO ELECTROMECANICO CON MENCION EN ELECTROMOVILIDAD",
        "tns-trabajo-social": TNS + "TRABAJO SOCIAL", "tns-veterinaria": TNS + "VETERINARIA",
        # Not in the registry with these names: tns-enfermeria (there, with a mention in gerontology), ciberseguridad, data science.
    },
    "ce": {  # plans for workers, without periods; the regular ones, in CENCO
        "tecnico-de-nivel-superior-en-operacion-de-transporte-y-transito": TNS + "OPERACION DE TRANSPORTE Y TRANSITO",
        "tecnico-de-nivel-superior-en-prevencion-de-riesgos": TNS + "PREVENCION DE RIESGOS",
    },
    "em": {
        "composicion-2": "COMPOSICION Y ARREGLOS DE MUSICA POPULAR", "interprete-canto": "INTERPRETE EN CANTO POPULAR",
        "interprete-instrumental": "INTERPRETE INSTRUMENTAL MENCION (INSTRUMENTO POPULAR)",
        "interprete-superior": "INTERPRETE MUSICAL SUPERIOR", "produccion": "PRODUCCION MUSICAL Y GESTION ARTISTICA",
        "produccion-modalidad-online": "PRODUCCION MUSICAL Y GESTION ARTISTICA", "tecnico-composicion": "TECNICO/A EN COMPOSICION DE MUSICA POPULAR",
        "tecnico-intrumental": "TECNICO/A EN INTERPRETE INSTRUMENTAL MENCION (INSTRUMENTO POPULAR)",
    },
    "ea": {
        "comercio-exterior-con-ingles-aplicado": "TECNICO EN COMERCIO EXTERIOR CON INGLES APLICADO",
        "gestion-administrativa-y-comunicacion-en-ingles": "TECNICO EN GESTION ADMINISTRATIVA Y COMUNICACION EN INGLES",
    },
}
# Grids that are a picture, or a PDF whose text is not whole: copied by hand. (anio, periodo) -> subjects.
RIOS = "https://cftdelosrios.cl/wp-content/uploads/2026/"
# The modules all the careers of Los Ríos share. Not here: the two electives and the "VAE", an activity required to graduate.
SELLO = ("Nivelación matemática|TIC|Taller de apresto laboral|Inglés I", "Taller de inserción laboral|Inglés II",
         "Análisis y resolución de problemas|Economía para el desarrollo regional",
         "Taller de proyecto aplicado|Taller de comunicación para el liderazgo colaborativo", "Práctica y proceso de titulación")
SELLO_NUEVO = ("Introducción al razonamiento matemático|Habilidades digitales|Comunicación y habilidades socioemocionales",
               "Ciudadanía y territorio|Inglés comunicacional", "Taller de innovación|Inglés técnico",
               "Taller de proyecto aplicado|Taller de empleabilidad y herramientas digitales", "Práctica y proceso de titulación")


def _rios(sello: tuple, *propias: str) -> dict[tuple[int, str], str]:
    return {((n + 1) // 2, f"semestre {n}"): "|".join(filter(None, (*propias[n - 1:n], comun))) for n, comun in enumerate(sello, 1)}


FIN = "Trabajo de Título (Examen de Título)+Práctica Laboral"
GESTION = "Tic|Inglés Aplicado|Estadística|Comunicación Efectiva y Liderazgo"
CENCO = {  # the regular plan: (file, four rows of six; the first two are the bimesters 1 to 6, the others 7 to 12); "+": two in one box
    "COMERCIO EXTERIOR Y MERCADOS DIGITALES": ("11/TNS_en_Comercio_Exterior_PR-1.pdf", [
        "TIC|Administración|Estadística|Introducción al Comercio Exterior|Normativa Sanitaria y Medioambiental|Manejo de Herramientas de Gestión",
        "Matemáticas|Economía|Contabilidad|Inglés Aplicado|Normativa Aduanera|Transporte y logística Internacional",
        "Comunicación Efectiva y Liderazgo|Mercados Digitales|E-commerce|Ética y Responsabilidad|Técnicas de Negociación|Diseño de Proyecto",
        "Valoración Aduanera|Gestión de Proyectos|Tratados Internacionales y Regímenes Especiales|Seguros y Pagos Internacionales|"
        "Emprendimientos COMEX|" + FIN]),
    "FARMACIA": ("11/TNS_en_Farmacia_PR-1-copia-1.pdf", [
        "TIC|Anatomofisiología Humana|Matemática y Bioestadísticas|Comunicación Efectiva y Liderazgo|"
        "Infecciones Asociadas a la Atención en Salud (IAAS)|Farmacología Básica",
        "Ciencias Biológicas y Químicas|Fisiopatología Humana|Inglés Aplicado|Calidad y Seguridad del Usuario|"
        "Primeros Auxilios y Atención Prehospitalaria|Sistema de Salud en Chile",
        "Gestión de Proyectos|Ética y Responsabilidad|Formulario Nacional Farmacológico|Logística Farmacéutica|Recetario Magistral|Diseño de Proyecto",
        "Legislación Farmacéutica|Dispensación Farmacológica y Toxicológica|Farmacología Complementaria|"
        "Procedimientos Administrativos y Comerciales|Insumos Clínicos|Trabajo de titulación+Práctica"]),
    "GESTION DE INSTITUCIONES DE SALUD": ("11/TNS_en_Gestion_de_Instituciones_de_Salud_PR-1.pdf", [
        "TIC|Inglés Aplicado|Comunicación Efectiva y Liderazgo|Calidad y Seguridad del Usuario|Bodegaje y Prevención de Riesgos|Administración",
        "Matemáticas y Bioestadística|Sistemas de Salud en Chile|Gestión de Pacientes|Procedimientos Administrativos y Comerciales|"
        "Documentación Administrativa de Salud|Primeros Auxilios y Atención Prehospitalaria",
        "Gestión de Calidad en Salud|Ética y Responsabilidad|Legislación en la Gestión de Salud|Prestaciones en Red Asistencial de salud|"
        "Gestión y Control de Operaciones|Diseño de Proyecto",
        "Gestión de Proyectos|Salud Pública y Políticas Nacionales de Salud|Tecnologías para la Gestión Administrativa en Salud|"
        "Gestión de Recursos Humanos en Salud|Organización y Financiamiento de los Servicios de Salud|Trabajo de Titulación+Práctica Laboral"]),
    "GESTION SOCIAL Y COMUNITARIA": ("11/TNS_en_Gestion_Social_y_comunitaria-1-1.pdf", [
        "TIC|Economía|Derecho Público|Estructura del Estado|Sistematización y levantamiento de información|Oferta de programas públicos",
        "Fundamentos de Sociología|Psicología Social|Políticas Públicas Sociales en Chile|Normativa chilena de participación ciudadana|"
        "Desarrollo de organizaciones sociales|Inglés Aplicado",
        "Comunicación Efectiva y Liderazgo|Gestión de Proyectos|Comunidades y redes sociales|Ética y Responsabilidad|Gestión cultural|Diseño de Proyecto",
        "Enfoques diversos para la inclusión|Co-construcción de análisis e información|Metodologías participativas|Resolución pacífica de conflictos|"
        "Taller integrado de la especialidad|" + FIN]),
    "TRABAJO SOCIAL": ("11/TNS_en_Trabajo_Social_PR_1-2.pdf", [
        "TIC|Fundamentos de Sociología|Derecho Público|Trabajo Social con Grupos|Economia|Ética y Responsabilidad",
        "Fundamentos del Trabajo Social|Trabajo Social y Familia|Psicología Social|Políticas Públicas Sociales en chile|Gestión Organizacional|"
        "Legislación Laboral y Previsional",
        "Comunicación Efectiva y Liderazgo|Enfoques Diversos para la Inclusión|Desarrollo de organizaciones sociales|"
        "Normativa chilena de participación ciudadana|Metodologías de investigación Social y Herramientas técnicas del Trabajo Social|Diseño de Proyecto",
        "Legislación Familiar|Inglés Aplicado|Mediación y Resolución de Conflictos|Gestión de Proyectos|Taller integrado de la especialidad|"
        "Trabajo de Titulación+Práctica Laboral"]),
    "ADMINISTRACION DE EMPRESAS": ("11/TNS_en_Administracion_de_Empresa_PR-1.pdf", [
        GESTION + "|Legislación Laboral y Comercial|Marketing Estratégico",
        "Matemáticas|Economía|Contabilidad|Administración|Costos y Presupuestos|Gestión de Calidad",
        "Gestión de Proyectos|Legislación Laboral y remuneraciones|Gestión de Recursos Humanos|Ética y Responsabilidad|"
        "Formulación y Evaluación de Proyectos|Diseño de Proyecto",
        "Matemáticas Financieras|Finanzas|Gestión y control de Operaciones|Tecnologías para la gestión administrativa|"
        "Taller de Emprendimiento/ Innovación|" + FIN]),
    "ADMINISTRACION PUBLICA": ("11/TNS_en_Administracion_Publica_PR-1-1.pdf", [
        GESTION.replace("Tic", "TIC") + "|Administración Pública|Ciencias Políticas",
        "Matemáticas|Economía|Contabilidad|Administración|Contabilidad Pública|Derecho Administrativo",
        "Gestión de Proyectos|Políticas Públicas|Gestión de Recursos Humanos|Ética y Responsabilidad|Formulación y Evaluación de Proyectos|Diseño de Proyecto",
        "Costos y Gestión Presupuestaria Pública|Finanzas|Gestión y control de Operaciones|Taller de Gestión de Compras Públicas|"
        "Gestión de Proyectos Públicos|" + FIN]),
    "ADMINISTRACION DE RECURSOS HUMANOS": ("11/TNS_en_Administracion_de_Recursos_Humanos.pdf", [
        GESTION + "|Legislación Laboral y Previsional|Fundamentos de Recursos Humanos",
        "Matemáticas|Economía|Contabilidad|Administración|Psicología Laboral|Bienestar y Seguridad Social",
        "Gestión de Proyectos|Remuneraciones|Gestión de Recursos Humanos|Ética y Responsabilidad|"
        "Evaluación de Desempeño y Sistemas de Compensaciones|Diseño de Proyecto",
        "Costos y Presupuestos|Planificación del Recurso Humano|Seguridad Laboral e Higiene Ambiental|Negociación y Resolución de conflictos|"
        "Desarrollo de Personas|" + FIN]),
    "ASISTENTE DE AULA": ("11/TNS_en_Asistente_de_Aula_PR.pdf", [
        "TIC|Inglés Aplicado|Prevención de Riesgos y Primeros Auxilios en Educación|"
        "Desarrollo de habilidades socioafectivas para la autorregulación en los y las asistentes de educación|"
        "Desarrollo Psicosocial y Emocional del Niño y del Preadolescente|Comunicación Efectiva y Liderazgo",
        "Psicología Educativa|Sistemas Educativos Obligatorios en Chile|Inclusión y Necesidades Educativas Especiales|"
        "Convivencia Escolar y Resolución de Conflictos|Dinámica Laboral del TNS en Asistente de Aula|Orientación Escolar en Educación Básica",
        "Desarrollo de la Lectura y escritura en el primer Ciclo Básico|Aprendizaje de la Matemática en el Primer Ciclo Básico|"
        "Lenguajes Artísticos en Educación Básica|Recursos y Material Didáctico para el Aprendizaje Escolar|"
        "Curriculum y Evaluación en Educación Básica|Diseño de Proyecto",
        "Gestión de Proyectos|Didáctica de las Ciencias Sociales y Naturales|Desarrollo Personal y Autocuidado en Educación Básica|"
        "Ética y Responsabilidad|Estrategias y Metodologías para la Enseñanza en Educación Básica|"
        "Prácticas Laborales+Trabajo de Título (Examen de Título)"]),
    "ADMINISTRACION LOGISTICA": ("10/logistica-2024-PR-1-1-1-1.pdf", [
        "TIC|Administración|Estadística|Comunicación Efectiva y Liderazgo|Gestión de Logística|Administración de Sistemas Productivos",
        "Matemáticas|Economía|Contabilidad|Inglés Aplicado|Inglés para Logística y Comercio Exterior|Comercio Exterior",
        "Gestión de Proyectos|Administración de Inventario y Stock|Envases y Embalajes|Ética y Responsabilidad|Gestión Aduanera|Proyecto de Título",
        "Costo y Presupuesto|Administración de Bodega|Administración de Sistemas de Transporte|Abastecimiento, Licitaciones y Contratos|"
        "Cadena de Suministro y Sistemas Logísticos|" + FIN]),
    "CONTABILIDAD GENERAL": ("11/TNS_en_Contabilidad_General_PR.pdf", [
        GESTION + "|Administración Pública|Matemáticas Financieras",
        "Matemáticas|Economía|Contabilidad|Administración|Contabilidad Pública|Legislación Laboral y Comercial",
        "Gestión de Proyectos|Legislación Tributaria|Gestión de Recursos Humanos|Ética y Responsabilidad|"
        "Formulación y Evaluación de Proyectos|Diseño de Proyecto",
        "Costos y Gestión Presupuestaria Pública|Finanzas|Gestión de Remuneraciones en el Sector Público|Taller de Gestión de Compras Públicas|"
        "Estados Financieros Bajo IFRS y NICSP|" + FIN]),
    "EDUCACION ESPECIAL": ("11/TNS_en_Educaciown_Especial_PR-1.pdf", [
        "TIC|Inclusión y Necesidades Educativas Especiales|Bases Curriculares en el Sistema Educativo|"
        "Políticas y Normativas en Educación Especial|Aplicación de las Normativas en Educación Especial|Necesidades Educativas Especiales Transitorias",
        "Sistemas Educativos Obligatorios en Chile|Psicología Educativa|Convivencia Escolar y Resolución de Conflictos|"
        "Prevención de Riesgos y Primeros Auxilios en Educación|Comunicación Efectiva y Liderazgo|Inglés aplicado",
        "Gestión de Proyectos|Instrumentos Evaluativos|Evaluación Diferenciada|Ética y Responsabilidad|Estimulación Temprana|Diseño de Proyecto",
        "Necesidades Educativas Especiales Permanentes|Elaboración de Recursos Didácticos en la Educación Especial|"
        "Estrategias Didácticas del Niño al Adolescente|Estrategias Didácticas del Adulto y Adulto Mayor|"
        "Integración de Contenidos Relevantes en Educación Especial|" + FIN]),
    "EDUCACION PARVULARIA": ("11/TNS_en_Educacion_Parvularia_PR.pdf", [
        "TIC|Inglés Aplicado|Prevención de Riesgos y Primeros Auxilios en Educación|"
        "Desarrollo de habilidades socioafectivas para la autorregulación en los y las asistentes de educación|"
        "Desarrollo Psicosocial y Emocional del Párvulo|Comunicación Efectiva y Liderazgo+Salud y Nutrición del Párvulo",
        "Psicología Educativa|Sistemas Educativos Obligatorios en Chile|Inclusión y Necesidades Educativas Especiales|"
        "Convivencia Escolar y Resolución de Conflictos|Dinámica Laboral del TNS en Educación Parvularia|Práctica Intermedia",
        "Adquisición y Desarrollo del Lenguaje en el Párvulo|Juego y Psicomotricidad en la Educación Parvularia|Gestión de Proyectos|"
        "Recursos y Material Didáctico en el Aprendizaje en Educación Parvularia|Curriculum y Evaluación en Educación Parvularia|Diseño de Proyecto",
        "Didáctica para la Iniciación Matemática en el Párvulo|Lenguajes Artísticos Integrados en Educación Parvularia|"
        "Literatura Infantil en Educación Parvularia|Ética y Responsabilidad|"
        "Estrategias Metodológicas para el aprendizaje en Educación Parvularia|Trabajo de Titulación+Prácticas Laborales"]),
    "INSPECTOR EDUCACIONAL": ("11/TNS_en_Inspector_Educacional_PR-1-copia-1.pdf", [
        "TIC|Inglés Aplicado|Prevención de Riesgos y Primeros Auxilios en Educación|Curriculum Educacional Chileno|"
        "Desarrollo Psicosocial y Emocional del Niño al adolescente|Comunicación Efectiva y Liderazgo",
        "Psicología Educativa|Sistemas Educativos Obligatorios en Chile|Inclusión y Necesidades Educativas Especiales|"
        "Convivencia Escolar y Resolución de Conflictos|Dinámica Laboral del TNS en Inspector Educacional|"
        "Políticas y Normativas en la Educación Chilena",
        "Gestión y Administración Educacional|Familia y Comunidad Escolar|Orientación Escolar y Desarrollo de la Persona|"
        "Desarrollo personal y Autocuidado en Educación|"
        "Desarrollo de habilidades socioafectivas para la autorregulación en los y las asistentes de educación|Diseño de Proyecto",
        "Gestión de Proyectos|Responsabilidad Penal Adolescente|Deporte, Recreación y Vida Saludable en Etapa Escolar|Ética y Responsabilidad|"
        "Taller de estrategias metodológicas para la convivencia escolar y resolución de conflictos|Trabajo de Titulación+Prácticas Laborales"]),
}


def _cenco(renglones: list[str]) -> dict[tuple[int, str], str]:
    plan: dict[tuple[int, str], str] = {}
    for r, renglon in enumerate(renglones):
        for c, caja in enumerate(renglon.split("|"), 1):
            clave = (1 + r // 2, f"bimestre {c + 6 * (r // 2)}")
            plan[clave] = "|".join(filter(None, (plan.get(clave), *caja.split("+"))))
    return plan


COPIADAS = [("312", TNS + carrera, "tecnicatura", "https://admision.cftcenco.cl/wp-content/uploads/2026/" + archivo, _cenco(renglones))
            for carrera, (archivo, renglones) in CENCO.items()] + [
    ("312", TNS + "ANALISTA PROGRAMADOR", "tecnicatura",
     "https://admision.cftcenco.cl/wp-content/uploads/2026/11/TNS_en_Analista_Programador_PE.pdf", {("", ""):
        "TIC|Inglés Aplicado|Servicio al cliente|Comunicación Efectiva y Liderazgo|Fundamentos de redes|Estructuras de datos estáticas|Matemáticas|"
        "Sistemas operativos Windows|Fundamentos de Hardware y Software|Algoritmos y lógica de programación|Programación básica|"
        "Programación avanzada|Gestión de Proyectos|Modelado de bases de datos|Aplicaciones de bases de datos|Ética y Responsabilidad|"
        "Taller de emprendimiento digital|Diseño de Proyecto|Estructuras de datos dinámicas|Desarrollo y auditoría de software|"
        "Taller de desarrollo Web: Front-end|Taller de desarrollo Web: Back-end|Taller de aplicaciones móviles|"
        "Trabajo de Título (Examen de Título)|Práctica Laboral"}),
    # (institution, programme, level, address, plan)
    ("917", TNS + "ADMINISTRACION PUBLICA PRIVADA", "tecnicatura", RIOS + "10/Captura-de-pantalla-2026-10-06-a-las-9.44.04-a.m.png", _rios(
        SELLO_NUEVO, "Fundamentos y principios de la administración|Contabilidad pública y privada|Administración del Estado y políticas públicas",
        "Gestión administrativa pública privada|Costos y presupuestos|Fundamentos tributarios",
        "Gestión de personas en el ámbito público y privado|Taller de análisis de información financiera|Fundamentos de la economía",
        "Administración de operaciones|Taller de mercado público|Evaluación de proyectos públicos y privados")),
    ("917", TNS + "AGROINDUSTRIA E INNOVACION ALIMENTARIA", "tecnicatura", RIOS + "10/Captura-de-pantalla-2026-10-06-a-las-10.11.47-a.m.png", _rios(
        SELLO, "Bioquímica y microbiología de los alimentos|Higiene y sanidad industrial",
        "Proced. de MMPP de origen vegetal y cereales|Biotecnología|Sistema de gestión de calidad e inocuidad alimentaria",
        "Proced. de MMPP de origen lácteo|Operaciones unitarias y manejo de residuos",
        "Proced. de MMPP de origen cárneo|Principios de operación y mantención de equipos|Mentoring de emprendimiento")),
    ("917", TNS + "AUTOMATIZACION", "tecnicatura", RIOS + "10/Captura-de-pantalla-2026-10-06-a-las-10.25.07-a.m.png", _rios(
        SELLO, "Electricidad industrial|Planos y normas para la automatización",
        "Sistemas electromagnéticos|Sistemas electrohidráulicos y electroneumáticos|Electrónica para la automatización|Matemática aplicada",
        "Taller de automatización y control|Controladores de procesos industriales|Instrumentación industrial",
        "Taller de control de procesos|Sistemas HMI y SCADA|Sistemas de control automático")),
    ("917", TNS + "COMUNICACION AUDIOVISUAL", "tecnicatura", RIOS + "10/Captura-de-pantalla-2026-10-06-a-las-10.30.40-a.m.png", _rios(
        SELLO, "Introducción al sonido|Conceptualización audiovisual",
        "Edición de sonido I|Realización audiovisual|Fotografía e iluminación|Producción ejecutiva audiovisual",
        "Edición de sonido avanzado|Realización audiovisual videos, RRSS y corporativos|Post producción de video I",
        "Montaje y producción técnica|Realización audiovisual streaming|Post producción de video II")),
    ("917", TNS + "CONSTRUCCION MENCION EFICIENCIA ENERGETICA", "tecnicatura",
     RIOS + "10/Captura-de-pantalla-2026-10-06-a-las-10.49.09-a.m-1024x894.png", _rios(
        SELLO_NUEVO, "Introducción a la industria de la construcción|Maquinaria y equipos para movimiento de tierra|"
                     "Dibujo técnico e interpretación de planos",
        "Taller de obra gruesa|Estándares de sustentabilidad en la construcción|Cubicación de procesos constructivos|Topografía",
        "Taller de instalaciones eléctricas y terminaciones|Taller de eficiencia energética|Planificación de procesos constructivos",
        "Taller instalación de gas y sanitarias|Gestión de calidad y supervisión en obras|Modelamiento de proyectos de construcción")),
    ("917", TNS + "ELECTRICIDAD MENCION ENERGIAS RENOVABLES", "tecnicatura",
     RIOS + "10/Captura-de-pantalla-2026-10-22-a-las-11.11.02-a.m-1024x886.png", _rios(
        SELLO, "Electricidad básica|Planos y proyectos eléctricos",
        "Taller de instalaciones eléctricas|Sistemas de control e instrumentación|Prevención de riesgos eléctricos|Matemática aplicada",
        "Taller de energías I|Máquinas y protecciones eléctricas", "Taller de energías II|Sistemas con energía solar|Sistemas eléctricos de potencia")),
    ("917", TNS + "ELECTROMECANICA", "tecnicatura", RIOS + "10/Captura-de-pantalla-2026-10-06-a-las-11.10.30-a.m-1024x881.png", _rios(
        SELLO, "Fundamentos de electricidad industrial|Mecánica básica|Planos y manuales técnicos",
        "Sistemas mecánicos I|Taller de mantenimiento electromecánico|Prevención de riesgos y medioambiente|Matemática aplicada",
        "Sistemas mecánicos II|Taller de mantenimiento de sistemas con energía solar|Control e instrumentación industrial",
        "Sistemas electrohidráulicos y electroneumáticos industriales|Diagnóstico de sistemas electromecánicos|"
        "Sistemas de refrigeración y climatización")),
    ("917", TNS + "ENFERMERIA", "tecnicatura", RIOS + "12/Captura-de-pantalla-2026-12-16-a-las-4.26.37-p.m.png", _rios(
        SELLO, "Anatomofisiología básica|Cuidados generales de enfermería|Primeros auxilios",
        "Atención primaria y salud familiar|Farmacología|Cuidado para personas mayores en domicilio e institucionalizadas|"
        "Microbiología y bioseguridad|Práctica atención primaria y comunitaria",
        "Salud del recién nacido, niño/a adolescente|Cuidados generales intrahospitalario|Práctica/taller intrahospitalario|Práctica/taller pediátrica",
        "Urgencia y atención prehospitalaria|Taller de gerontología|Salud mental|Práctica/taller de urgencia")),
    ("917", TNS + "INFORMATICA Y DATA SCIENCE", "tecnicatura", RIOS + "10/Captura-de-pantalla-2026-10-06-a-las-10.19.36-a.m.png", _rios(
        SELLO, "Fundamentos data science|Introducción a la programación", "Bases de datos relacionales y no relacionales|Programación|Estadística I",
        "Big data|Sistemas de gestión|Taller de analítica", "Software para el análisis de datos|Sistemas operativos")),
    ("917", TNS + "OPERACION DE MAQUINARIAS Y TECNOLOGIAS SILVOAGROPECUARIA", "tecnicatura",
     RIOS + "10/Captura-de-pantalla-2026-10-06-a-las-11.17.18-a.m.png", _rios(
        SELLO, "Maquinaria silvoagropecuaria|Introducción al medio silvoagropecuario|Mecánica básica",
        "Taller de maquinaria silvoagropecuaria aplicada|Tecnología silvoagropecuaria|Electricidad aplicada al sector silvoagropecuario|"
        "Prevención de riesgos y medioambiente",
        "Taller de operaciones de maquinaria silvoagropecuaria|Taller de tecnologías silvoagropecuarias|Automatización en el medio silvoagropecuario",
        "Taller de mantenimiento preventivo de maquinaria|Diagnóstico de fallas de maquinarias o sistemas automatizados|"
        "Sostenibilidad en el sector silvoagropecuario")),
    ("917", TNS + "PODOLOGIA CLINICA", "tecnicatura", RIOS + "10/Captura-de-pantalla-2026-10-06-a-las-11.22.36-a.m-1024x890.png", _rios(
        SELLO, "Introducción a la podología|Patologías podológicas y dermatológicas|Técnicas básicas de enfermería y esterilización|"
               "Anatomofisiología básica",
        "Técnicas básicas de podología clínica|Farmacología general y podología|Atención primaria y salud familiar|"
        "Anatomía de la extremidad inferior|Microbiología y bioseguridad",
        "Técnicas avanzadas de podología clínica|Podología en diabéticos y adultos mayores|Administración y consultas podológicas|"
        "Práctica/taller en podología básica",
        "Técnicas de ortomorfia ungueal|Ortopodología|Atención podológica usuario cardiovascular|Práctica/taller en podología avanzada")),
    ("917", TNS + "REFRIGERACION Y CLIMATIZACION", "tecnicatura", RIOS + "10/Captura-de-pantalla-2026-10-06-a-las-11.31.10-a.m.png", _rios(
        SELLO, "Fundamentos de refrigeración y climatización|Gases industriales y elementos anexos|Fundamentos de electricidad industrial",
        "Interpretación de planos de refrigeración climatización y calefacción|Taller de refrigeración y aire acondicionado I|"
        "Taller de calefacción y ventilación I|Electricidad y automatización para sistemas térmicos|Matemática aplicada",
        "Buenas prácticas en refrigeración (higiene, seguridad y medioambiente)|Taller de refrigeración y aire acondicionado II|"
        "Taller de calefacción y ventilación II",
        "Montaje y puesta en marcha de sistemas de refrigeración y climatización|"
        "Mantenimiento y análisis de fallas en sistemas de refrigeración y aire acondicionado|"
        "Mantenimiento y análisis de fallas en sistemas de calefacción y ventilación")),
    ("917", TNS + "TURISMO DE INTERESES ESPECIALES", "tecnicatura", RIOS + "10/Captura-de-pantalla-2026-10-06-a-las-11.25.12-a.m.png", _rios(
        SELLO, "Introducción al turismo|Integración turística territorial",
        "Cultura y patrimonio|Gestión de calidad en los servicios turísticos|Rol del guía de turismo",
        "Turismo de intereses especiales I|Administración aplicada a la industria del turismo|"
        "Técnicas de servicio en restaurant y recepción|Inglés III",
        "Turismo de intereses especiales II|Comercialización de circuitos y productos turísticos|Inglés IV")),
    # The common trunk: the subjects of the three mentions (choreography, teaching, show dance) are left out.
    ("129", "INTERPRETE EN DANZA", "grado", "https://emoderna.cl/wp-content/uploads/2022/09/Malla_Interprete_Danza_2023.pdf", {
        (1, "anual"): "Técnica académica I|Técnica moderna I|Lenguajes contemporáneos I|Danzas afro|Danzas folclóricas|Acondicionamiento físico|"
                      "Eukinética I|Coreútica I|Improvisación|Rítmica musical|Anatomía|Historia de la danza|"
                      "Ambientes libres de violencia: enfoque de género e introducción a DDHH",
        (2, "anual"): "Técnica académica II|Técnica moderna II|Lenguajes contemporáneos II|Pilates I|Danzas urbanas|Danza espectáculo I|"
                      "Composición coreográfica|Eukinética II|Coreútica II|Técnica vocal|Estética",
        (3, "anual"): "Técnica académica III|Técnica moderna III|Lenguajes contemporáneos III|Técnicas mixtas I|Danza espectáculo II|"
                      "Danza espectáculo III|Ballroom|Práctica escénica I|Pilates II|Teatro|Producción y gestión de proyectos|Análisis del movimiento",
        (4, "anual"): "Técnica académica IV|Técnica moderna IV|Lenguajes contemporáneos IV|Técnicas mixtas II|Danza espectáculo IV|"
                      "Danza espectáculo V|Práctica escénica II|Teatro musical|Metodología de la investigación",
        (5, "anual"): "Técnica académica V|Técnica moderna V|Lenguajes contemporáneos V|Seminario de título|Yoga|Training funcional"}),
    ("137", "TOUR OPERADOR Y GUIA TURISTICO BILINGUE", "tecnicatura",
     "https://www.eatri.cl/wp-content/uploads/2025/10/Malla-Tour-Operador-y-Guia-Turistico-Bilingue.pdf", {
        (1, "trimestre 1"): "Inglés elemental para turismo I|Gramática inglesa I|Lengua española I|Taller guía de turismo y tour operador I",
        (1, "trimestre 2"): "Inglés elemental para turismo II|Gramática inglesa II|Lengua española II|Taller guía de turismo y tour operador II|"
                            "Técnicas de comprensión lectora|Género y DD.HH en el ámbito laboral",
        (1, "trimestre 3"): "Inglés pre-intermedio para turismo I|Técnicas de guiado turístico|Expresión oral en español|"
                            "Taller guía de turismo y tour operador III|Lectura y pensamiento crítico",
        (2, "trimestre 4"): "Inglés pre-intermedio para turismo II|Patrimonio cultural y natural de Chile|Portugués comunicacional I|"
                            "Calidad de servicio en experiencias turísticas|Destinos y recursos turísticos de Chile I|"
                            "Herramientas TIC’s para el trabajo",
        (2, "trimestre 5"): "Inglés intermedio para turismo I|Redacción y comunicación profesional en inglés|Portugués comunicacional II|"
                            "Diseño y gestión de experiencias turísticas|Destinos y recursos turísticos de Chile II",
        (2, "trimestre 6"): "Inglés intermedio para turismo II|Narrativa turística en inglés|Portugués comunicacional III|"
                            "Estrategias de gestión en la operación turística|Ética profesional|Innovación para el emprendimiento",
        (3, "trimestre 7"): "Práctica profesional|Proyecto de título"}),
]
MODALIDAD = {"produccion": "presencial", "produccion-modalidad-online": "distancia"}  # one name in the registry, two plans
# The sites' own slips, and a box of Cenco whose hidden text runs into the name.
ERRATAS = {"coporal": "corporal", "Insdustrial": "Industrial", "operaciónes": "operaciones", "Prevención Y": "Prevención y",
           "Diseño Proyecto de Proyecto Título": "Diseño de Proyecto", "Diseño Proyecto de Proyecto de Título": "Diseño de Proyecto"}
NO_SON = re.compile(r"(?i)^(electiv[oa]s?|optativ[oa]s?)\b")
Caja = tuple[float, float, float, float, str]


def nombre(texto: str) -> str:
    """The name without the grid's marks; one printed in capitals, as a sentence with its numeral."""
    texto = " ".join(re.sub(r"(?<!\S)(?:F[SEB]\s*)+$", "", texto).replace("ﬁ", "fi").replace("ﬂ", "fl").split())
    if texto.isupper() and len(texto) > 4:
        texto = " ".join(p if p.strip(":,.()") in ROMANOS else p.lower() for p in texto.split())
        texto = texto[:1].upper() + texto[1:]
    for mal, bien in ERRATAS.items():
        texto = texto.replace(mal, bien)
    return texto


def por_semestre(cajas: list[Caja]) -> list[tuple[int, str, str]]:
    """Arica: "III SEMESTRE" heads each column."""
    centros = {ROMANOS[t.split()[0]]: (a + b) / 2 for a, b, _, _, t in cajas if re.fullmatch(r"[IVX]+ SEMESTRE", t)}
    techo = max(d for _, _, _, d, t in cajas if t.endswith(" SEMESTRE"))
    salida = []
    for a, b, arriba, _, t in sorted(cajas, key=lambda c: (c[0], c[2])):
        if arriba >= techo - 2:
            n = [n for n, c in centros.items() if a < c < b]
            if len(n) != 1:
                raise ValueError(f"recuadro sin semestre: {t}")
            salida.append(((n[0] + 1) // 2, f"semestre {n[0]}", t))
    return salida


def por_anio(cajas: list[Caja]) -> list[tuple[int, str, str]]:
    """Escuela Moderna: "AÑO 2" heads two half columns; in the online plan, "SEMESTRE 3" heads one."""
    if any(re.fullmatch(r"SEMESTRE \d", t) for *_, t in cajas):
        numero = {str(n): r for r, n in ROMANOS.items()}
        return por_semestre([(a, b, c, d, re.sub(r"^SEMESTRE (\d)$", lambda m: numero[m[1]] + " SEMESTRE", t)) for a, b, c, d, t in cajas])
    anios = {int(t.split()[1]): (a, b, d) for a, b, _, d, t in cajas if re.fullmatch(r"AÑO \d", t)}
    techo = max(d for _, _, d in anios.values())
    salida = []
    for a, b, arriba, _, t in sorted(cajas, key=lambda c: (c[0], c[2])):
        suyo = [(n, x, y) for n, (x, y, _) in anios.items() if x - 4 < (a + b) / 2 < y + 4]
        if arriba < techo - 2 or not suyo:
            continue
        n, x, y = suyo[0]
        periodo = "anual" if b - a > .7 * (y - x) else f"semestre {2 * n - ((a + b) / 2 < (x + y) / 2)}"
        salida.append((n, periodo, t))
    return salida


def por_trimestre(cajas: list[Caja]) -> list[tuple[int, str, str]]:
    """EATRI: "TRIMESTRE 4" heads each row, three to a year."""
    filas = {int(t.split()[1]): (c, d, b) for _, b, c, d, t in cajas if re.fullmatch(r"TRIMESTRE \d", t)}
    salida = []
    for a, _, c, d, t in sorted(cajas, key=lambda c: (c[2], c[0])):
        n = [n for n, (x, y, derecha) in filas.items() if x - 3 < (c + d) / 2 < y + 3 and a >= derecha - 2]
        if n:
            salida.append(((n[0] + 2) // 3, f"trimestre {n[0]}", t))
    return salida


def sin_periodo(cajas: list[Caja]) -> list[tuple[str, str, str]]:
    return [("", "", t) for *_, t in sorted(cajas, key=lambda c: (round(c[0] / 20), c[2]))]


LECTORES = {"ap": por_semestre, "em": por_anio, "ea": por_trimestre, "ce": sin_periodo}


def leer(documento: Path) -> list[tuple]:
    import pdfplumber

    casa = documento.parent.name
    with pdfplumber.open(documento) as pdf:
        n = 0 if casa in ("ap", "ea") else len(pdf.pages) - 1
        pagina = pdf.pages[n]
        figuras = pagina.rects + pagina.curves
        if casa == "ce":  # the drawn frames; the filled ones are backgrounds
            figuras = [f for f in figuras if 60 < f["x1"] - f["x0"] < 110 and 15 < f["bottom"] - f["top"] < 60]
        palabras = [p for p in palabras_de(documento)[n] if p["upright"] and not re.fullmatch(r"F[SEB]|\*+", p["text"])]
        cajas = cajas_con_texto(palabras, figuras)
    vistas, salida = set(), []
    for anio, periodo, t in LECTORES[casa](cajas):
        t = nombre(t)
        if t and t not in vistas and not NO_SON.match(t):
            vistas.add(t)
            salida.append((anio, periodo, t))
    return salida


def main(destino: str, carpeta: Path) -> None:
    urls = dict(l.split(" ", 1) for l in (carpeta / "docs.txt").read_text().splitlines() if l)
    rutas = [carpeta / r for r in urls if r.split("__")[0].split("/")[1] in CARRERAS[r.split("/")[0]]]
    with ProcessPoolExecutor(4) as ex:
        leidas = list(ex.map(_intento, rutas))
    filas = []
    for ruta, plan in zip(rutas, leidas):
        casa, carrera = ruta.parent.name, ruta.stem.split("__")[0]
        print(f"{casa}/{ruta.stem:70} {plan if isinstance(plan, str) else len(plan)}")
        if isinstance(plan, str):
            continue
        for programa in CARRERAS[casa][carrera].split("|"):
            nivel = "grado" if casa == "em" and not programa.startswith("TECNICO") else "tecnicatura"
            filas += [["CHL", CODIGOS[casa], programa, nivel, a, p, t, urls[f"{casa}/{ruta.name}"].strip(), MODALIDAD.get(carrera, "")]
                      for a, p, t in plan]
    filas += [["CHL", codigo, programa, nivel, a, p, t, url, ""] for codigo, programa, nivel, url, plan in COPIADAS
              for (a, p), materias in plan.items() for t in materias.split("|")]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        salida = csv.writer(fh, delimiter="\t", lineterminator="\n")
        salida.writerow([*planes.COLUMNAS, "modalidad"])
        salida.writerows(filas)
    print(len(filas), "filas")


def _intento(ruta: Path) -> list[tuple] | str:
    try:
        return leer(ruta)
    except Exception as e:  # the career is left out and said
        return f"{type(e).__name__} {e}"


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
