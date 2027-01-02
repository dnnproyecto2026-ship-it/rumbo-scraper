"""Plans of studies of 37 careers of Santo Tomás (Chile) that `mallas_santotomas` does not take: the technical centre (260), the institute (116)
and the university (13). Copied from the grid of the brochure that the page of each career links.

Not here: electives, levelling courses ("nivelación"), integration milestones ("hito"), practices, internships and degree work. Tecnología Médica
has three menciones: only the subjects that all of them have in the same semester are here. Servicio Social has one grid for the classroom and
one online. The online grids go by bimester, five a year.

    python -m rumbo_scraper.paises.mallas_santotomas_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

CFT = "https://www.cftsantotomas.cl/web/wp-content/uploads/sites/7/"
IP = "https://www.ipsantotomas.cl/web/wp-content/uploads/sites/27/"
UST = "https://www.ust.cl/web/wp-content/uploads/sites/6/"
HABILIDADES = "|Taller de Habilidades Comunicativas|Taller de Habilidades TIC"
INICIATIVA, EFECTIVA = "|Iniciativa y Gestión Personal y Social", "|Comunicación Profesional Efectiva"
SOCIAL, EMPLEO = "|Innovación Social", "|Orientación al Empleo y Emprendimiento"
REGIONAL = "|Proyectos Colaborativos de Innovación Regional"
ENFERMERIA = [
    "Modelo de Salud en Contexto de Calidad y Salud Digital|Bioseguridad IAAS y REAS|Cuidador Primario" + HABILIDADES + INICIATIVA,
    "Equipo de Salud y Rol del Técnico|Registros y Comunicación Clínica en la Era Digital|Atención Primaria en Salud|Procesos Fisiológicos Humanos|"
    "Capacitador de Sistemas de Información en Salud|Taller Cuidador Primario|Taller de Habilidades de Matemática" + EFECTIVA,
    "Cuidados Integrales del Adulto Mayor|Hospitalización Domiciliaria|Cuidados de Enfermería Avanzada|Cuidados Materno Infantil|"
    "Salud Mental Comunitaria" + SOCIAL + EMPLEO]
ETICA_SALUD = "|Ética en Salud" + REGIONAL
COMUN_INGENIERIA = [
    "Matemáticas para Ingeniería y Ciencias I|Introducción a las Ciencias|Introducción a las TICs|{}|Persona y Sentido|Taller de Competencias Comunicativas",
    "Matemáticas para Ingeniería y Ciencias II|Estática y Dinámica|Química para Ingeniería y Ciencias"]

PLANES = [  # (institution, level, modality, programme, brochure, the subjects of each semester, or of each bimester if it is online)
    ("260", "tecnicatura", "", "PREPARADOR FISICO", CFT + "2016/02/CFT_Preparador-Fisico_st.pdf", [
        "Evaluación de los Componentes de la Condición Física para la Salud|Anatomía y Fisiología Funcional|Entrenamiento de la Condición Aeróbica|"
        "Dirección del Entrenamiento|Taller de Identidad Personal y Social",
        "Planificación del Entrenamiento Físico para la Salud|Fisiología del Ejercicio|Entrenamiento Neuromotor y Flexibilidad|"
        "Entrenamiento de la Fuerza|Desarrollo de Habilidades Comunicativas|Taller de Desarrollo Personal I",
        "Planificación del Entrenamiento Físico para el Deporte|Evaluación de la Condición Física para el Deporte|"
        "Modalidades de Actividades Físicas Dirigidas|Actividad Física para el Adulto Mayor|Actividad Física Infantil|"
        "Gestión y Servicios Deportivos|Ética Profesional",
        "Biomecánica del Ejercicio Físico|Herramientas Tecnológicas para el Entrenamiento|Nutrición y Suplementación Deportiva|"
        "Actividad Física para Poblaciones Especiales y Deporte Adaptado|Proyectos Colaborativos|Taller de Preparación Laboral"]),
    ("260", "tecnicatura", "", "SERVICIOS AEROCOMERCIALES Y TRANSPORTES TURISTICOS", CFT + "2016/02/CFT_Serv-Aerocomerciales-y-Transportes-Turisticos_st.pdf", [
        "Taller de Entrenamiento de Habilidades Personales|Técnicas de Servicio y Protocolo en el Turismo|Geografía Turística Aplicada|"
        "Inglés Turístico I|Desarrollo de Habilidades Comunicativas",
        "Técnicas de Despacho Aerocomercial|Servicios Logísticos Aeroportuarios|Rutas y Sistemas de Distribución Turísticos|"
        "Empresas de Transportes Turísticos|Inglés Turístico II|Taller de Desarrollo Personal I",
        "Carga y Transporte de Mercancías|Operaciones de Comercio Exterior|Procesos Comerciales y Contables|Inglés Turístico III|"
        "Taller de Desarrollo Personal II",
        "Procesos de Gestión con Empresas Turísticas|Programación y Gestión de Viajes|Marketing y Comercialización Turística|Inglés Turístico IV|"
        "Taller de Preparación Laboral|Ética Profesional"]),
    ("260", "tecnicatura", "", "TECNICO AGRICOLA Y GANADERO", CFT + "2016/02/CFT_Tec-Agricola-y-Ganadero_st.pdf", [
        "Manejo de Suelos y Clima|Sistemas Vegetales de Producción|Desarrollo Rural y Asociatividad|Bioseguridad Pecuaria-Veterinaria"
        + HABILIDADES + INICIATIVA,
        "Equipos y Herramientas de Apoyo Agrícola|Monitoreo Integrado de Plagas|Administración Productiva|Manejo Reproductivo en Animales|"
        "Bases de la Nutrición y Alimentación Animal|Normativa de Calidad e Inocuidad" + EFECTIVA,
        "Riego Eficiente|Producción de Cultivos y Hortalizas|Gestión Tecnológica Administrativa|Sistemas de Producción de Carne|"
        "Procedimientos Sanitarios y Salud Pública|Inocuidad y Trazabilidad" + SOCIAL,
        "Fruticultura|Producción Forzada|Prácticas Agrícolas Primavera|Formulación de Proyectos Productivos|"
        "Sistemas Productivos Pecuarios Regionales|Control de Calidad" + EMPLEO,
        "Manejo de Frutales|Prácticas Agrícolas Otoño|Manejos Productivos Prediales|Tecnología de los Alimentos y Agroindustria|Ética Profesional"
        + REGIONAL]),
    ("260", "tecnicatura", "", "TECNICO EN ENFERMERIA", CFT + "2016/02/CFT_Tecnico-en-Enfermeria_st.pdf", [
        *ENFERMERIA, "Cuidados Paliativos|Cuidados Prehospitalarios|Cuidados de Rehabilitación Integral|Desarrollo Regional en Salud" + ETICA_SALUD]),
    ("260", "tecnicatura", "", "TECNICO EN ENFERMERIA GINECO-OBSTETRICA Y NEONATAL", CFT + "2016/02/CFT_Tecnico-en-Enfermeria-GON_st.pdf", [
        *ENFERMERIA, "Cuidados Avanzados en Obstetricia|Cuidados Gineco-Oncológicos|Cuidados Avanzados del Neonato" + ETICA_SALUD]),
    ("260", "tecnicatura", "", "TECNICO EN ENFERMERIA MENCION TERAPIAS COMPLEMENTARIAS", CFT + "2016/02/CFT_Tecnico-en-Enfermeria-Mencion-TC_st.pdf", [
        *ENFERMERIA, "Técnicas de Masoterapia|Biomagnetismo|Fitoterapia y Aromaterapia" + ETICA_SALUD]),
    ("260", "tecnicatura", "", "TECNICO EN ENFERMERIA Y PROCEDIMIENTOS DE APOYO A LA REHABILITACION", CFT + "2016/02/CFT_Tecnico-en-Enfermeria-PAR_st.pdf", [
        *ENFERMERIA, "Rehabilitación Neurológica y Medular|Cuidados de Rehabilitación Mental|Rehabilitación Respiratoria|Rehabilitación Musculoesquelética"
        + ETICA_SALUD]),
    ("260", "tecnicatura", "", "GASTRONOMIA INTERNACIONAL Y TRADICIONAL CHILENA", CFT + "2016/02/CFT_Gastronomia-Inter-y-Trad-Chilena_st.pdf", [
        "Taller de Técnicas Gastronómicas|Higiene y Seguridad en la Industria Gastronómica|Taller de Técnicas de Pastelería Básica|"
        "Taller de Producción de los Alimentos" + HABILIDADES + INICIATIVA,
        "Taller de Técnicas de Cocina Internacional y Chilena|Gestión y Costos de Alimentos y Bebidas|Taller de Panadería|"
        "Técnicas de Servicio de Alimentos y Bebidas|Taller de Habilidades de Matemática" + EFECTIVA,
        "Gastronomía Chilena|Planificación de la Oferta Gastronómica|Técnicas de Servicio de Bar, Cafetería y Vino|Inglés Básico I" + SOCIAL + EMPLEO,
        "Tendencias Gastronómicas|Diseño de Oferta Gastronómica|Desarrollo de Gastronomía Regional|Inglés Básico II|Ética Profesional" + REGIONAL]),
    ("260", "tecnicatura", "", "TECNICO EN HOTELERIA Y TURISMO", CFT + "2016/02/CFT_Tecnico-en-Hoteleria-y-Turismo_st.pdf", [
        "Estructura del Mercado Turístico y Hotelero|Técnicas de Servicio y Protocolo en el Turismo|"
        "Administración de Empresas de Servicios Turísticos y Hoteleros|Inglés Turístico I|Desarrollo de Habilidades Comunicativas",
        "Técnicas de Servicio de Recepción y Reservas|Técnicas de Servicio de Habitaciones y Pisos|Contabilidad para Empresas de Servicios Hoteleros|"
        "Destinos, Productos y Programación Turística|Inglés Turístico II|Taller de Desarrollo Personal I",
        "Taller de Gastronomía|Técnicas de Servicios en Restaurantes|Técnicas de Servicio de Bar, Vinos y Coctelería|"
        "Sistema de Distribución Turística y Hotelera|Inglés Turístico III|Taller de Desarrollo Personal II",
        "Gestión de Eventos y Banquetería|Técnicas de Sommelería|Control de Gestión de Servicios Hoteleros|"
        "Marketing de Servicios Turísticos y Hoteleros|Inglés Turístico IV|Ética Profesional"]),
    ("260", "tecnicatura", "", "TECNICO EN PRODUCCION ACUICOLA", CFT + "2016/02/CFT_Tec-en-Produccion-Acuicola_st.pdf", [
        "Principios Técnicos Aplicados a la Producción Acuícola|Organismos Hidrobiológicos|Legislación y Normativa Acuícola|"
        "Sistemas y Equipos en Centros de Cultivos y Planta de Proceso" + HABILIDADES + INICIATIVA,
        "Producción de Peces en Agua Dulce|Monitoreo Ambiental y Calidad de Agua|Nutrición y Alimentación en la Producción Acuícola|"
        "Salud y Bienestar de Especies Hidrobiológicas|Operaciones Acuáticas|Seguridad y Gestión del Riesgo" + EFECTIVA,
        "Producción de Peces en Agua Salada|Manejo Práctico Integrado para Producción de Peces|Cultivo de Algas|"
        "Control de Calidad y Bioseguridad en Procesos Acuícolas|Operaciones de Producción Acuícola" + SOCIAL + EMPLEO,
        "Manejo y Producción en Planta de Procesos|Manejo Práctico Integrado para Producción de Algas y Moluscos|Cultivo de Moluscos|"
        "Gestión de Operaciones Productivas|Visita de Reconocimiento Productivo|Optimización de Recursos para la Producción Acuícola|Ética Profesional"
        + REGIONAL]),
    ("260", "tecnicatura", "", "TECNICO EN REGISTROS E INFORMACION BIOMEDICA", CFT + "2016/02/CFT_Tecnico-en-Registros-e-Inf-Biomedica_st.pdf", [
        "Sistema de Salud|Manejo de la Información en Salud|Registros Clínicos Electrónicos" + HABILIDADES + INICIATIVA,
        "Administración en Salud|Herramientas Tecnológicas Intermedias|Codificación de Información de Salud|Bioestadística" + EFECTIVA,
        "Manejo y Resolución de Conflictos|Indicadores de Gestión en Salud|Proyectos Informáticos en Salud" + SOCIAL + EMPLEO,
        "Calidad y Seguridad en la Atención de Salud|Sistemas Informáticos e Interoperabilidad en Salud|Primeros Auxilios" + ETICA_SALUD]),
    ("260", "tecnicatura", "", "TURISMO AVENTURA", CFT + "2025/09/CFT_Turismo-aventura-2026.pdf", [
        "Acondicionamiento Físico|Inglés Turístico I|Estructura del Mercado Turístico|Geografía y Patrimonio Cultural y Natural|"
        "Taller de Desarrollo Personal I",
        "Acondicionamiento Físico para Actividades al Aire Libre|Inglés Turístico II|Primeros Auxilios y Prevención de Riesgos en Turismo Aventura|"
        "Técnicas de Interpretación Patrimonial|Técnicas de Guiado y Animación Turística|Desarrollo de Habilidades Comunicativas|"
        "Taller de Desarrollo Personal II",
        "Senderismo Trekking y su Condición Física|Inglés Turístico III|Administración de Empresas de Turismo|"
        "Comercialización y Programación Turística|Observación de Flora y Fauna Local|Taller de Preparación Laboral",
        "Media Montaña y su Condición Física|Inglés Turístico IV|Herramientas para la Gestión de Recursos Humanos|"
        "Proyectos de Emprendimiento en Ecoturismo|Ecoturismo, Sustentabilidad y Desarrollo Local|Ética Profesional"]),
    ("260", "tecnicatura", "", "TECNICO EN VETERINARIA Y PRODUCCION PECUARIA", CFT + "2016/02/CFT_Tecnico-en-Veterinaria-y-Prod-Pecuaria_st.pdf", [
        "Bioseguridad Pecuaria-Veterinaria|Asistencia en Clínica Veterinaria|Desarrollo Rural y Asociatividad|Taller de Habilidades Matemática"
        + HABILIDADES + INICIATIVA,
        "Manejo Reproductivo en Animales|Bases de la Nutrición y Alimentación Animal|Procedimientos Sanitarios y Salud Pública|"
        "Manejos Productivos Prediales|Laboratorio Clínico Veterinario|Administración Productiva" + EFECTIVA,
        "Inspección y Seguridad Alimentaria|Sistemas de Producción de Carne|Atención en Hospital Veterinario|"
        "Gestión Administrativa de Servicios Veterinarios" + SOCIAL + EMPLEO,
        "Tecnología de los Alimentos Pecuarios|Sistemas Productivos Pecuarios Regionales|Atención en Pabellón|Desarrollo y Evaluación de Proyectos|"
        "Ética Profesional" + REGIONAL]),
    ("116", "tecnicatura", "", "TECNICO EN DISEÑO DE VIDEOJUEGOS", IP + "2026/01/IP_TEC_DISENO_VIDEOJUEGOS_2026.pdf", [
        "Fundamentos del Game Design|Taller de Estructuras Lúdicas|Pre-producción de Videojuegos|Concept Art para Videojuegos I|Inglés Técnico I|"
        "Desarrollo de Habilidades Comunicativas",
        "Taller de Investigación para Videojuegos|Laboratorio de Desarrollo de Videojuegos I|Concept Art para Videojuegos II|"
        "Taller de Coaching para Equipos de Trabajo|Inglés Técnico II",
        "Diseño de Niveles de Videojuegos|Laboratorio de Desarrollo de Videojuegos II|Animación 2D|Innovación y Emprendimiento|"
        "Marketing Digital para Videojuegos y App",
        "Diseño de Proyecto de Juegos|Laboratorio de Desarrollo de Videojuegos III|Animación 3D|Workshop y Portafolio|Taller de Preparación Laboral|"
        "Ética Profesional"]),
    ("116", "tecnicatura", "", "TECNICO EN GESTION TURISTICA", IP + "2026/01/IP_TEC_GESTION_TURISTICA-2026.pdf", [
        "Turismo Sustentable|Hospitalidad y Atención al Cliente|Inglés para el Turismo I|Taller de Habilidades de Matemática" + HABILIDADES + INICIATIVA,
        "Diseño de Experiencias Turísticas|Destinos y Experiencias Locales|Servicios de Guiaje|Seguridad y Primeros Auxilios|"
        "Inglés para el Turismo II|Tarificación de Servicios Turísticos" + EFECTIVA,
        "Gestión de Programas y Servicios Turísticos|Tecnología Aplicada al Turismo|Inglés para el Turismo III" + SOCIAL + EMPLEO,
        "Técnicas de Recepción y Venta de Servicios Turísticos|Destinos y Experiencias Internacionales|Emprendimiento y Comercialización en Turismo|"
        "Inglés para el Turismo IV|Ética Profesional" + REGIONAL]),
    ("116", "grado", "", "INGENIERIA EN QUIMICA INDUSTRIAL", IP + "2016/02/IP_ING-EN-QUIMICA-INDUSTRIAL_st.pdf", [
        "Fundamentos de Prevención de Riesgos y Toxicología|Química General|Cálculo I|Álgebra I|Desarrollo de Habilidades Comunicativas",
        "Física|Biología Básica|Química Orgánica|Cálculo II|Álgebra II|Taller de Desarrollo Personal I",
        "Termodinámica I|Química Analítica|Bioquímica|Electromecánica Industrial|Inglés Básico I|Taller de Desarrollo Personal II",
        "Termodinámica II|Tecnología de los Alimentos|Laboratorio Química Industrial|Interpretación de Planos|Cultura y Valores|Estadística|"
        "Inglés Básico II",
        "Mecánica de Fluidos|Sistemas de Gestión|Microbiología|Administración General|Análisis Instrumental|Inglés Intermedio I",
        "Transferencia de Calor y Masa|Economía|Instrumentación y Control de Procesos|Administración de Recursos Humanos|"
        "Producción Limpia y Gestión de Residuos",
        "Procesos Industriales|Formulación y Evaluación de Proyectos|Biotecnología|Legislación Laboral y Ambiental|Ética Profesional"]),
    ("116", "grado", "distancia", "INGENIERIA EN FINANZAS", IP + "2026/07/IP_Ingenieria-en-Finanzas-2027_online.pdf", [
        "Taller de Habilidades TIC|Taller de Habilidades Comunicativas", "Administración|Contabilidad" + INICIATIVA,
        "Matemática Financiera|Costos y Gestión Contable|Herramientas Digitales para la Gestión", "Economía|Inglés Básico I" + EFECTIVA,
        "Legislación Laboral|Herramientas Digitales para el Análisis de Datos|Probabilidades y Estadísticas",
        "Finanzas Empresariales|Sistemas Presupuestarios|Software ERP", "Inglés Básico II" + EMPLEO,
        "Análisis y Gestión Financiera|Gestión de Operaciones" + SOCIAL, "Gestión de Comercio Internacional|Ética Profesional", REGIONAL,
        "Financiamiento e Inversión|Planificación Estratégica", "Macroeconomía|Herramientas Digitales para la Toma de Decisiones|Inglés Intermedio I",
        "Mercados Financieros|Cálculo I", "Finanzas Corporativas|Sistemas de Control de Gestión",
        "Evaluación de Proyectos|Creatividad en la Innovación y Emprendimiento", "Finanzas Internacionales|Inglés Intermedio II", "Cultura y Valores",
        "Valorización y Creación de Empresas|Proyectos Colaborativos Avanzados de Innovación"]),
    ("116", "grado", "distancia", "INGENIERIA EN LOGISTICA", IP + "2023/12/IP_Ingenieria-en-Logistica_online_st.pdf", [
        "Taller de Habilidades Comunicativas", "Administración para la Logística|Iniciativa y Gestión Personal Social|Taller de Habilidades TIC",
        "Herramientas de Operaciones Logísticas|Cadena de Suministro|Gestión de Inventario y Flujo Documental",
        "Gestión del Almacenamiento|Seguridad y Medio Ambiente|Tecnologías de Operaciones Logísticas I",
        "Operación de Compra y Abastecimiento|Probabilidades y Estadística" + EFECTIVA,
        "Gestión de Distribución y Transporte|Supervisión de Procesos Administrativos|Tecnologías de Operaciones Logísticas II",
        "Procesos de Calidad y Mejora Continua|Inglés Básico I", "Control de Gestión en Logística" + SOCIAL + EMPLEO,
        "Costos Aplicados a Logística|Supervisión de Operaciones Logísticas", "Ética Profesional|Inglés Básico II" + REGIONAL,
        "Economía para la Logística|Tecnologías de Gestión Logística", "Logística Integral|Planificación de Transporte|Contabilidad Operacional",
        "Transporte Intermodal|Cálculo I", "Habilidades Directivas|Optimización de la Cadena de Suministros|Creatividad en la Innovación y Emprendimiento",
        "Métodos y Sistemas de Almacenamiento e Inventario|Tecnologías de Análisis de Datos|Logística Circular",
        "Inglés Aplicado a la Logística|Inferencia Estadística|Cultura y Valores", "Formulación de Proyectos|Calidad y Mejoramiento de Procesos",
        "Proyectos Colaborativos Avanzados de Innovación Regional"]),
    ("116", "grado", "distancia", "INGENIERIA EN MARKETING DIGITAL", IP + "2024/12/IP_Ingenieria-en-Marketing-Digital_Online_st.pdf", [
        "Taller de Habilidades TIC|Taller de Habilidades Comunicativas", "Administración|Herramientas Tecnológicas Ofimática" + INICIATIVA,
        "Marketing Operativo|Introducción de Experiencia UX/UI|Estrategias Multicanal y Contenidos Digitales",
        "Gestión de Cartera y CRM|Marketing Digital|Análisis de Experiencia UX/UI", "Herramientas Tecnológicas Intermedia|Inglés Básico I" + EFECTIVA,
        "Herramientas de Marketing Digital|Diseño y Producción de Contenidos Copywriting - Storytelling|Inglés Básico II",
        "Auditoría y Evaluación de Sitios Web|Herramientas Avanzadas para Análisis de Datos",
        "Investigación de Mercado y Desarrollo de Producto" + SOCIAL + EMPLEO, "E-commerce|Social Media Marketing", "Álgebra|Ética Profesional" + REGIONAL,
        "Marketing Estratégico|Producción de Contenido Integrador", "Marketing Analytics|Fundamentos de Programación",
        "Probabilidades y Estadísticas|Inglés Intermedio I", "Gestión de Plan de Marketing Digital|Administración de Campañas Digitales",
        "Optimización de Experiencia UX/UI|Business Intelligence", "Inglés Intermedio II|Creatividad en la Innovación y Emprendimiento",
        "Negociación|Dirección del Capital Humano", "Omnicanalidad - Multicanalidad", "Cultura y Valores|Proyectos Colaborativos Avanzados de Innovación"]),
    ("116", "grado", "distancia", "INGENIERIA EN PREVENCION DE RIESGOS", IP + "2026/01/IP_Ingenieria-en-Prevencion-de-Riesgos-2026_online_fin_web.pdf", [
        "Marco Legal en la Prevención de Riesgos|Gestión de Riesgos Laborales", "Herramientas de Ofimática",
        "Legislación en Seguridad y Salud Ocupacional|Física Aplicada|Inglés Básico I", "Riesgos Físicos y Biológicos|Química Aplicada|Inglés Básico II",
        "Riesgos Químicos|Técnicas de la Prevención de Riesgos|Salud Ocupacional", "Programa de Prevención de Riesgos|Taller de Preparación Laboral",
        "Legislación Ambiental|Taller de Desarrollo Personal I|Probabilidades y Estadística",
        "Riesgos en Fuentes Energéticas|Materiales Peligrosos|Psicología de la Seguridad y Prevención de Riesgos",
        "Ergonomía|Control de Emergencias|Interpretación de Planos", "Riesgos en Procesos Productivos|Capacitación en Organizaciones|Ética Profesional",
        "Cálculo I|Cultura y Valores", "Sistema de Gestión de Calidad|Inglés Intermedio I",
        "Sistema de Gestión de Seguridad y Salud Ocupacional|Sistema de Gestión Ambiental|Inglés Intermedio II",
        "Sistemas Integrados de Gestión (SIG)|Producción Limpia", "Auditorías Integradas|Manejo de Residuos Industriales",
        "Administración en la Organización|Costos y Presupuesto", "Sistemas de Ventilación Industrial|Formulación y Evaluación de Proyectos",
        "Estrategias de la Prevención de Riesgos"]),
    ("116", "grado", "presencial", "SERVICIO SOCIAL", IP + "2016/02/IP_SERVICIO-SOCIAL_st.pdf", [
        "Fundamentos del Trabajo Social|Personas y Problemáticas Sociales|Psicología del Desarrollo|Taller de Habilidades de Matemática"
        + HABILIDADES + INICIATIVA,
        "Perspectivas Contemporáneas en Familia|Personas Mayores|Niñez y Juventud|Políticas Públicas y Sociales|Fundamentos Sociojurídicos|"
        "Computación Aplicada al Trabajo Social|Ética Profesional" + EFECTIVA,
        "Comunidades y Organizaciones|Diversidad e Inclusión|Perspectivas de Género|Trabajo Social y Salud|Manejo de Información Social" + SOCIAL + EMPLEO,
        "Taller de Estrategias Innovadoras para la Intervención Social|Taller de Manejo Grupal|Gestión de Redes|"
        "Desarrollo Socioterritorial y Medioambiente|Trabajo Social en Contextos Educativos|Técnicas y Estrategias de Recolección de Información" + REGIONAL,
        "Habilidades Directivas|Economía Social|Evaluación para la Intervención Social|"
        "Elementos Teóricos y Metodológicos para la Intervención del Trabajo Social|Estrategias Alternativas para la Resolución de Conflictos|"
        "Métodos Cuantitativos de Investigación Aplicada|Cultura y Valores",
        "Planificación y Gestión Social|Gestión de Personas y Beneficios|Métodos Cualitativos de Investigación Aplicada|"
        "Creatividad en la Innovación y Emprendimiento",
        "Administración de Procesos de Residencias|Intervención Psicosocial en Residencias|Análisis Crítico de Problemáticas Sociales|"
        "Observatorio de Fenómenos Emergentes|Sistematización Aplicada al Trabajo Social|Proyectos Colaborativos Avanzados de Innovación Regional"]),
    ("116", "grado", "distancia", "SERVICIO SOCIAL", IP + "2023/03/IP_Servicio-Social_online_st.pdf", [
        "Fundamentos del Trabajo Social|Taller de Habilidades de Matemática|Taller de Habilidades Comunicativas",
        "Psicología del Desarrollo|Personas y Problemáticas Sociales|Taller de Habilidades TIC" + INICIATIVA,
        "Políticas Públicas y Sociales|Fundamentos Sociojurídico|Ética Profesional" + EFECTIVA,
        "Perspectivas Contemporáneas en Familia|Personas Mayores|Niñez y Juventud",
        "Diversidad e Inclusión|Perspectivas de Género|Computación Aplicada al Trabajo Social",
        "Trabajo Social y Salud|Manejo de Información Social" + SOCIAL,
        "Comunidades y Organizaciones|Técnicas y Estrategias de Recolección de Información",
        "Taller de Estrategias Innovadoras para la Intervención Social|Taller de Manejo Grupal|Gestión de Redes",
        "Desarrollo Socioterritorial y Medioambiente|Trabajo Social en Contextos Educativos" + EMPLEO, REGIONAL,
        "Habilidades Directivas|Planificación y Gestión Social|Gestión de Personas y Beneficios",
        "Economía Social|Evaluación para la Intervención Social|Elementos Teóricos y Metodológicos para la Intervención del Trabajo Social", "",
        "Estrategias Alternativas para la Resolución de Conflictos|Métodos Cuantitativos de Investigación Aplicada|"
        "Métodos Cualitativos de Investigación Aplicada",
        "Sistematización Aplicada al Trabajo Social|Cultura y Valores|Creatividad en la Innovación y Emprendimiento",
        "Administración de Procesos de Residencias|Intervención Psicosocial en Residencias",
        "Análisis Crítico de Problemáticas Sociales|Observatorio de Fenómenos Emergentes", "Proyectos Colaborativos Avanzados de Innovación Regional"]),
    ("13", "grado", "", "AGRONOMIA", UST + "2016/03/UST_Agronomia_st.pdf", [
        "Fundamento de Matemática Básica|Biología General|Taller Integrado en Ciencias|Introducción a la Agronomía|Inglés Básico I|"
        "Taller de Competencias Comunicativas",
        "Matemática|Química|Morfología y Taxonomía Vegetal|Taller de Producción Agrícola|Inglés Básico II",
        "Cálculo I|Bioquímica Vegetal|Microbiología en Sistemas Productivos|Edafología|Taller de Ingeniería Agrícola",
        "Análisis de Datos|Fertilidad y Nutrición Vegetal|Fisiología Vegetal|Entomología|Taller de Multiplicación Vegetal",
        "Conservación de los RR. NN.|Fisiología de Cultivos|Tecnologías de Mecanización Agrícola|Fitopatología|Agroclimatología",
        "Diseño Experimental|Economía, Sostenibilidad y Emprendimiento Agrícola|Producción y Alimentación Animal Sostenible|Horticultura|"
        "Manejo Hídrico|Manejo Integrado de Plagas con Enfoque en “Una Salud”",
        "Análisis de Publicaciones Científicas|Programación Aplicada a Sistemas Agrícolas Inteligentes|"
        "Sistemas de Producción Sostenible con Enfoque en “Una Salud”|Fruticultura General|Sistemas de Riego",
        "Metodología de la Investigación|Optimización, Modelación y Simulación en Sistemas Agrícolas|Fitomejoramiento|Fitotecnia|Persona y Sentido",
        "Ética y Responsabilidad Social|Agricultura Inteligente|Gestión de Negocios Agrícolas Sostenibles|"
        "Gestión de Calidad e Inocuidad de los Alimentos con Enfoque en “Una Salud”",
        "Módulo Integrado de Asesoría y Soluciones Tecnológicas|Formulación y Evaluación de Proyectos Sostenibles|Biotecnología Agrícola|"
        "Postcosecha de Productos Vegetales"]),
    ("13", "grado", "", "CONTADOR PUBLICO Y AUDITOR", UST + "2016/02/UST_Contador-Publico-y-Auditor_st.pdf", [
        "Fundamentos de la Contabilidad|Derecho Comercial|Fundamentos de Gestión Organizacional|Introducción a la Matemática|"
        "Taller de Competencias para el Aprendizaje|Taller de Desarrollo Personal I",
        "Taller Contable|Derecho Laboral|Tecnología y Teoría de Sistemas de Información|Matemática|Cultura y Valores|Taller de Competencias Comunicativas",
        "Contabilidad Intermedia|Impuesto al Valor Agregado|Desarrollo de Sistemas de Información|Cálculo I|Persona y Sentido|Inglés Básico I",
        "Contabilidad de Costos|Microeconomía|Gestión de Base de Datos|Estadística I|Taller de Desarrollo Personal II|Inglés Básico II",
        "Costos para la Toma de Decisiones|Sistema de Información Empresarial|Macroeconomía|Impuesto a la Renta I|Métodos Cuantitativos|"
        "Inglés Intermedio I",
        "Contabilidad Avanzada|Impuesto a la Renta II|Gestión Financiera|Fundamentos de Auditoría|Inglés Intermedio II",
        "Contabilidad Superior|Auditoría Tributaria|Finanzas Corporativas|Auditoría a Sistemas de Información|Auditoría de Estados Financieros",
        "Seminario de Integración|Gobierno Corporativo y RSE|Auditoría Interna y Cumplimiento|Ética Profesional"]),
    ("13", "grado", "", "DERECHO", UST + "2016/03/UST_Derecho-Diurno_st.pdf", [
        "Introducción al Derecho|Historia del Pensamiento Jurídico|Introducción al Análisis Jurídico|Introducción a la Economía|"
        "Taller de Competencias Comunicativas|Taller de Comprensión Lectora y Herramientas para la Oralidad",
        "Acto Jurídico y Sujetos de Derecho|Derecho Político|Introducción al Ejercicio de la Profesión y uso de Inteligencia Artificial|"
        "Derecho Económico|Inglés Básico I",
        "Teoría de los Bienes y el Patrimonio|Derecho Constitucional Orgánico|Derecho Procesal Orgánico|Derecho Internacional Público|Inglés Básico II",
        "Teoría de las Obligaciones|Derechos Fundamentales|Procedimiento Ordinario|Argumentación Jurídica|Contrato Individual de Trabajo",
        "Responsabilidad Civil|Organización y Actividad Formal de la Administración|Procedimiento Ejecutivo|Debate Jurídico|"
        "Ley Penal y Teoría del Delito|Persona y Sentido",
        "Derecho de los Contratos|Responsabilidad del Estado|Recursos Procesales|Actos de Comercio|Ejecución, Autoría y Participación Penal",
        "Derecho de Familia e Infancia|Derecho Medioambiental|Derecho Procesal Penal|Sociedades|Derecho Penal Parte Especial",
        "Derecho Sucesorio|Derecho Tributario|Litigación Oral|Reorganización|Herramientas para el Ejercicio de la Profesión",
        "Integración al Derecho Civil I|Derechos Humanos|Integración al Derecho Procesal I|Clínica Jurídica I|Gestión y Liderazgo",
        "Integración al Derecho Civil II|Taller de Investigación|Integración al Derecho Procesal II|Clínica Jurídica II|Ética Profesional"]),
    ("13", "grado", "", "ENFERMERIA", UST + "2016/03/UST_Enfermeria_st.pdf", [
        "Taller Integrado en Ciencias|Introducción a la Biología para Enfermería|Enfermería: Disciplina y Profesión|Bases Morfológicas para Enfermería|"
        "Atención Básica de Urgencia|Taller de Competencias Comunicativas",
        "Bases Bioquímicas para Enfermería|Microbiología y Parasitología para Enfermería|Fundamentos de la Gestión del Cuidado en Enfermería|"
        "Autoconocimiento y Habilidades Relacionales para el Cuidado en Enfermería|Inglés Básico I",
        "Farmacología para Enfermería I|Fisiología y Fisiopatología de Sistemas I|Gestión Cuidado de Enfermería I|"
        "Educación en Salud para el Buen Vivir|Inglés Básico II",
        "Farmacología para Enfermería II|Fisiología y Fisiopatología de Sistemas II|Gestión Cuidado de Enfermería II|Enfermería en Salud Mental|"
        "Salud y Sociedad",
        "Gestión de Cuidado del Adulto y Persona Mayor Hospitalizado I|Gestión del Cuidado en Adulto y Persona Mayor en APS I|"
        "Promoción de la Salud en la Comunidad|Ética y Salud|Enfermería Intercultural y Medioambiente|Persona y Sentido",
        "Gestión del Cuidado en Adulto y Persona Mayor Hospitalizado II|Gestión del Cuidado en Adulto y Persona Mayor en APS II|"
        "Gestión del Cuidado en Infancia y Adolescencia en APS I|Regulación de la Gestión del Cuidado en Enfermería|Epidemiología y Estadística en Salud",
        "Gestión de Cuidado en Urgencias y Desastres I|Gestión de Cuidado en Infancia y Adolescencia Hospitalizado I|"
        "Gestión del Cuidado en la Infancia y Adolescencia en APS II|Liderazgo y Gestión en Salud|Metodología de la Investigación",
        "Gestión de Cuidado en Urgencias y Desastres II|Gestión de Cuidado en Infancia y Adolescencia Hospitalizado II|"
        "Gestión del Cuidado en la Familia y el Medioambiente|Gestión de Calidad y Seguridad del Cuidado|Seminario de Investigación"]),
    ("13", "grado", "", "GEOLOGIA", UST + "2016/03/UST_Geologia_st.pdf", [
        "Matemáticas para Ingeniería y Ciencias I|Introducción a las TIC|Introducción a las Ciencias|Introducción a la Geología|"
        "Taller de Competencias Comunicativas|Persona y Sentido",
        "Matemáticas para Ingeniería y Ciencias II|Estática y Dinámica|Química para Ingeniería y Ciencias|Geología General",
        "Matemáticas para Ingeniería y Ciencias III|Ondas, Óptica y Calor|Química Inorgánica|Cristalografía y Mineralogía|Inglés Básico I",
        "Matemáticas Avanzadas y Aplicaciones|Probabilidades y Estadística|Fisicoquímica|Petrografía|Inglés Básico II",
        "Geofísica|Algoritmos y Programación|Geoquímica|Microscopía de Silicatos|Investigación, Innovación y Emprendimiento",
        "Geoinformática I|Geomorfología|Estratigrafía|Petrología Ígnea|Paleontología",
        "Geoinformática II|Tectónica y Geología Estructural|Petrología Sedimentaria|Petrología Metamórfica",
        "Geoinformática III|Yacimientos Metálicos|Hidrogeología|Geología de Campo|Ética y Geociencias",
        "Recursos Energéticos y No Metálicos|Geotecnia|Geología de Campo Aplicada|Geología de Chile"]),
    ("13", "grado", "", "INGENIERIA CIVIL INDUSTRIAL", UST + "2016/03/UST_Ingenieria-Civil-Industrial_st.pdf", [
        COMUN_INGENIERIA[0].format("Introducción a la Ingeniería Industrial"), COMUN_INGENIERIA[1] + "|Administración Moderna",
        "Matemáticas para Ingeniería y Ciencias III|Ondas, Óptica y Calor|Algoritmos y Programación|Análisis Exploratorio de Datos|Inglés Básico I",
        "Matemáticas Avanzadas y Aplicaciones|Electricidad y Magnetismo|Probabilidades y Estadística|Modelo de Datos|Inglés Básico II",
        "Termodinámica|Transferencia de Energía y Masa|Elementos de Mecánica y Resistencia de Materiales|Investigación, Innovación y Emprendimiento",
        "Optimización|Automatización Industrial|Innovación Empresarial|Economía Industrial|Taller de Transferencia Tecnológica",
        "Gestión de Incertidumbre|Diseño de Procesos|Inteligencia de Negocios|Econometría|Taller de Innovación Social",
        "Simulación de Procesos|Machine Learning|Finanzas|Sustentabilidad Industrial|Ingeniería de Producción y Servicios",
        "Logística y Cadena de Suministros|Pronósticos de Datos e Inteligencia Artificial (IA)|Control Integrado de Gestión|Taller de Emprendimiento|"
        "Gestión de Calidad",
        "Industria Inteligente|Evaluación y Administración de Proyectos|Modelos de Negocios Sustentables|Gestión del Capital Humano",
        "Ética, Ciudadanía y Sociedad"]),
    ("13", "grado", "", "INGENIERIA CIVIL INFORMATICA Y SISTEMAS INTELIGENTES", UST + "2023/10/UST_Ingenieria-Civil-Informatica-y-Sist-Inteligentes_st.pdf", [
        COMUN_INGENIERIA[0].format("Introducción a la Ingeniería Informática"), COMUN_INGENIERIA[1] + "|Administración Moderna",
        "Matemáticas para Ingeniería y Ciencias III|Ondas, Óptica y Calor|Algoritmos y Programación|Análisis Exploratorio de Datos|Inglés Básico I",
        "Matemáticas Avanzadas y Aplicaciones|Electricidad y Magnetismo|Probabilidades y Estadística|Estructura de Datos y Algoritmos|Inglés Básico II",
        "Termodinámica|Transferencia de Energía y Masa|Elementos de Mecánica y Resistencia de Materiales|Investigación, Innovación y Emprendimiento",
        "Optimización|Señales y Sistemas|Base de Datos|Economía Industrial|Taller de Transferencia Tecnológica",
        "Sistema Operativo|Arquitectura y Organización de Computadores|Inteligencia de Negocios|Teoría de Control I|Taller de Innovación Social",
        "Ingeniería en Software|Machine Learning|Teoría de Control II|Comunicaciones Digitales|Gestión del Capital Humano",
        "Big Data y Cloud Computing|Pronósticos de Datos e Inteligencia Artificial (IA)|Arquitectura de Software|Taller de Emprendimiento|Data Driven",
        "Cyberseguridad|Evaluación y Administración de Proyectos|Modelos de Negocios Sustentables|Robótica", "Ética, Ciudadanía y Sociedad"]),
    ("13", "grado", "", "INGENIERIA CIVIL EN MINAS", UST + "2016/03/UST_Ingenieria-Civil-en-Minas_st.pdf", [
        COMUN_INGENIERIA[0].format("Introducción a la Ingeniería de Minas"), COMUN_INGENIERIA[1] + "|Geología General",
        "Matemáticas para Ingeniería y Ciencias III|Ondas, Óptica y Calor|Topografía de Minas|Mineralogía y Petrografía|Inglés Básico I",
        "Matemáticas Avanzadas y Aplicaciones|Electricidad y Magnetismo|Probabilidades y Estadística|Métodos Mineros de Explotación|Inglés Básico II",
        "Algoritmos y Programación|Geotecnia en Minería|Física de Materiales|Perforación y Tronadura de Rocas|Investigación, Innovación y Emprendimiento",
        "Modelo de Datos|Mecánica de Rocas|Mecánica de Fluidos en Minería|Carguío y Transporte|Administración Moderna",
        "Evaluación de Yacimientos y Geoestadística|Diseño y Planificación Minera a Cielo Abierto|Economía Minera|Procesos Metalúrgicos|"
        "Economía Industrial",
        "Machine Learning en Minería|Diseño y Planificación Minera Subterránea|Sustentabilidad Ambiental Minera|Legislación y Seguridad Minera|"
        "Optimización",
        "Taller de Administración de Contratos Mineros|Evaluación y Administración de Proyectos Mineros|Taller de Sustentabilidad Social en Minería|"
        "Operación Remota y Robótica en Minería|Taller de Innovación en Minería",
        "Gestión del Capital Humano|Cierre de Faenas Mineras|Gestión de Operaciones Mineras|Taller de Emprendimiento en Minería",
        "Ética, Ciudadanía y Sociedad"]),
    ("13", "grado", "", "INGENIERIA COMERCIAL", UST + "2016/03/UST_Ingenieria-Comercial-Diur_y_Vesp_st.pdf.pdf", [
        "Fundamentos de Administración|Economía, Sostenibilidad y Emprendimiento|Introducción al Análisis de Datos|Introducción a la Matemática|"
        "Contabilidad|Taller de Competencias para el Aprendizaje|Taller de Competencias Comunicativas",
        "Administración Estratégica|Matemática|Fundamentos de Microeconomía|Contabilidad Financiera|Taller de Desarrollo Personal I|Cultura y Valores",
        "Estrategia Competitiva|Fundamentos de Marketing|Cálculo I|Fundamentos de Macroeconomía|Taller de Desarrollo Personal II|Inglés Básico I|"
        "Persona y Sentido",
        "Derecho Comercial y Laboral|Innovación en Modelos de Negocio|Estadística I|Microeconomía|Costos para la Toma de Decisiones|Inglés Básico II",
        "Gestión de Personas|Gestión de la Innovación|Métodos Cuantitativos para la Gestión|Macroeconomía|Administración Financiera|Inglés Intermedio I",
        "Comportamiento y Desarrollo Organizacional|Investigación de Mercados|Métodos Avanzados en Estadística|Comercio Internacional|"
        "Mercado de Capitales|Inglés Intermedio II",
        "Gestión de Operaciones|Marketing Estratégico|Econometría|Finanzas Corporativas|Inglés Avanzado I",
        "Gobernanza y Control Estratégico|Consultoría Aplicada a Organizaciones|Análisis de Datos|Formulación y Evaluación de Proyectos|"
        "Inglés Avanzado II",
        "Ética y Responsabilidad Social|Políticas Públicas, Innovación y Emprendimiento|Simulación de Negocios",
        "Seminario de Habilidades para la Gestión|Plan de Negocios"]),
    ("13", "grado", "", "MEDICINA VETERINARIA", UST + "2016/03/UST_Medicina-Veterinaria_st.pdf", [
        "Introducción a la Medicina Veterinaria y Una Salud|Biología Celular|Razonamiento Lógico Matemático|Zoología|"
        "Taller de Competencias Comunicativas|Taller de Desarrollo Personal I",
        "Etología y Bienestar Animal|Anatomía de Animales de Compañía|Química General y Orgánica|Cultura y Valores|"
        "Taller de Competencias para el Aprendizaje|Taller de Desarrollo Personal II",
        "Anatomía de Animales Mayores|Histología y Embriología|Bioquímica General|Estadística para Una Salud|Persona y Sentido|Inglés Básico I",
        "Fisiología Animal|Microbiología|Inmunología|Ecología y Fauna Silvestre|Zootecnia y Genética Aplicada",
        "Fisiopatología|Una Salud I: Enfermedades Parasitarias|Una Salud II: Conservación y Gestión Ambiental|Reproducción Animal|Nutrición Animal|"
        "Inglés Básico II",
        "Gestión de Negocios Veterinarios con un Enfoque Sustentable|Una Salud III: Ética y Legislación Profesional|Patología de Sistemas|Farmacología|"
        "Una Salud IV: Enfermedades Infecciosas|Alimentación Animal",
        "Innovación y Emprendimiento bajo la Mirada de Una Salud|Patología Clínica|Semiología|Una Salud V: Epidemiología y Salud Pública|"
        "Una Salud VI: Inocuidad Alimentaria|Sistemas de Producción de Monogástricos",
        "Medicina Animales de Compañía|Imagenología|Procedimientos Médicos|Una Salud VII: Medicina de la Conservación|"
        "Sistemas de Producción de Rumiantes",
        "Metodología de la Investigación Científica Aplicada a Una Salud|Clínica Animales de Compañía|Cirugía y Anestesiología|Medicina del Equino|"
        "Medicina Animales de Producción",
        "Módulo Integrador en Una Salud"]),
    ("13", "grado", "", "NUTRICION Y DIETETICA", UST + "2016/03/UST_Nutricion-y-Dietetica_st.pdf", [
        "Razonamiento Lógico Matemático|Introducción a la Nutrición y Dietética|Bases de la Química|Psicología de la Salud|Taller Integrado en Ciencias|"
        "Taller de Competencias Comunicativas",
        "Ciencias de los Alimentos|Biología Celular|Química de las Biomoléculas|Atención Básica de Urgencia|Inglés Básico I",
        "Microbiología y Parasitología Alimentaria|Anatomofisiología General|Bioquímica Nutricional I|Salud y Sociedad|Inglés Básico II",
        "Epidemiología y Estadística|Higiene e Inocuidad Alimentaria|Bioquímica Nutricional II|"
        "Fisiología Nutricional y del Comportamiento Alimentario|Antropología Alimentaria",
        "Bioética|Bioquímica de los Alimentos y Bromatología|Técnicas Dietéticas y Planificación Alimentaria|Evaluación Nutricional I|"
        "Educación para la Salud|Persona y Sentido",
        "Metodología de la Investigación|Gestión de Unidades de Producción Alimentaria I|Fisiopatología y Dietoterapia I|Evaluación Nutricional II|"
        "Alimentación Normal en el Curso de la Vida",
        "Seminario de Investigación I|Gestión de Unidades de Producción Alimentaria II|Fisiopatología y Dietoterapia II|"
        "Diseño de Proyectos de Intervención en Salud|Políticas y Programas de Salud",
        "Seminario de Investigación II|Fisiopatología y Dietoterapia III|Intervención Alimentaria Nutricional"]),
    ("13", "grado", "", "PSICOLOGIA", UST + "2016/03/UST_Psicologia-Diurno_y_Vespertino_st.pdf", [
        "Principios y Teorías Psicológicas|Antropología|Cerebro, Mente y Conducta|Taller Disciplinar I: Autoconocimiento|"
        "Taller de Competencias Comunicativas|Pensamiento Matemático para las Cs. Sociales",
        "Epistemología|Desarrollo Humano de la Infancia y Adolescencia|Principios de la Neurociencia Cognitiva|"
        "Taller Disciplinar II: Trabajar con Otros y Autobservación|Inglés Básico I",
        "Cuantitativa I: Metodología|Desarrollo Humano en Adultez y Personas Mayores|Principios de la Neurociencia Socioafectiva|"
        "Taller Disciplinar III: Técnicas de Entrevista|Inglés Básico II",
        "Cuantitativa II: Análisis de Datos|Psicopatología del Adulto y Trastornos de la Personalidad|Psicología Social Comunitaria|"
        "Psicología Organizacional|Programas Psicosociales",
        "Cualitativa I: Metodología|Psicopatología Infantil y Condiciones del Neurodesarrollo|Procesos de Evaluación Cognitiva|"
        "Diagnóstico Organizacional|Diagnóstico Comunitario|Persona y Sentido",
        "Cualitativa II: Análisis de Datos|Psicología Educacional|Procesos de Evaluación Socioafectiva|Gestión de Proyectos|"
        "Metodologías Participativas de Intervención",
        "Diagnóstico Educacional|Diagnóstico Clínico|Intervención Organizacional",
        "Intervención en Convivencia Educativa|Psicoterapia Breve y Protocolos Clínicos|Taller Disciplinar IV: Ética e Identidad Profesional",
        "Taller de Profundización Profesional I",
        "Taller de Profundización Profesional II|Taller Disciplinar V: Autocuidado y Habilitación Profesional"]),
    ("13", "grado", "", "TECNOLOGIA MEDICA", UST + "2019/10/UST_Tecnologia-Medica_st.pdf", [
        "Principios Matemáticos|Biología Celular|Taller Integrado en Ciencias|Introducción a la Tecnología Médica|Inglés Básico I|"
        "Taller de Competencias Comunicativas",
        "Biofísica|Atención Básica de Urgencia|Biomoléculas Estructura y Función|Anatomía|Inglés Básico II",
        "Estadística y Epidemiología|Histología|Fundamentos en Bioquímica|Fisiología|Salud y Sociedad",
        "Bioseguridad y Procesos Preanalíticos|Inmunología Básica|Fisiopatología", "Persona y Sentido", "", "", "Metodología de la Investigación"]),
    ("116", "grado", "presencial", "INGENIERIA EN COMERCIO EXTERIOR", IP + "2016/02/IP_ING-EN-COMERCIO-EXTERIOR_st.pdf", [
        "Fundamentos de Comercio Exterior|Administración|Contabilidad" + HABILIDADES + INICIATIVA,
        "Operaciones de Importaciones y Exportaciones|Economía|Costos y Presupuesto|Herramientas Tecnológicas Ofimática|"
        "Supply Chain Management|Inglés Básico I" + EFECTIVA,
        "Legislación Aduanera|TLC y Certificados de Origen|Clasificación Arancelaria|Herramientas Tecnológicas Intermedia|"
        "Almacenamiento e Inventarios|Inglés Básico II" + SOCIAL + EMPLEO,
        "Operación de Terminales Aduaneros|Transporte y Distribución Nacional e Internacional|Rutas Económicas Nacional e Internacional|"
        "Costos y Distribución Logística Internacional|Gestión y Taller Bancario de Comercio Exterior|Taller Intermedio de Inglés Comex|"
        "Ética Profesional" + REGIONAL,
        "Marketing Internacional|Negociación Estratégica|Envases y Packaging|Taller Avanzado de Inglés Comex|Cálculo I",
        "Sistema Financiero Internacional|Gestión de Transporte Multimodal|Control de Gestión|Legislación y Gestión Medio Ambiental|"
        "Creatividad en la Innovación y Emprendimiento",
        "Derecho Público y Privado Internacional Aplicado|Evaluación de Proyectos|Cultura y Valores|"
        "Proyectos Colaborativos Avanzados de Innovación Regional"]),
    ("116", "grado", "distancia", "INGENIERIA EN INFORMATICA", IP + "2026/01/IP_Ingenieria-en-informatica_2026_online_fin_web.pdf", [
        "Hardware y Conectividad de Equipos Personales" + HABILIDADES, "Sistemas Operativos Windows" + INICIATIVA,
        "Especificación de Requerimientos|Estructura de Datos y Algoritmos", "Diseño de Software|Consulta de Bases de Datos" + EFECTIVA,
        "Fundamentos de Programación Orientada a Objetos|Álgebra",
        "Patrones de Diseño|Diseño de Bases de Datos|Inglés Básico I" + EMPLEO,
        "Sistemas Operativos GNU/Linux|Programación .NET|Programación Web|Ética Profesional",
        "Arquitectura de Sistemas|Programación Android" + SOCIAL, "Computación en la Nube|Internet de las Cosas|Inglés Básico II", REGIONAL,
        "Tecnologías de Conectividad y Redes|Inglés Intermedio I", "Programación de VideoJuegos|Cálculo I|Inglés Intermedio II",
        "Fundamentos de ITIL|Big Data|Probabilidades y Estadística", "Pentesting|Minería de datos",
        "Ciberseguridad|Tecnologías Humanizadas|Creatividad en la Innovación y el Emprendimiento",
        "Gestión de Proyectos y Equipos de Trabajo|Cultura y Valores", "Formulación y Evaluación de Proyectos|Gestión de Procesos de Negocios",
        "Proyectos Colaborativos Avanzados de Innovación Regional"]),
    ("116", "tecnicatura", "presencial", "TECNICO EN TRABAJO SOCIAL", IP + "2016/02/IP_TEC-EN-TRABAJO-SOCIAL-DIURNA_st.pdf", [
        "Fundamentos del Trabajo Social|Personas y Problemáticas Sociales|Psicología del Desarrollo|Taller de Habilidades de Matemática"
        + HABILIDADES + INICIATIVA,
        "Perspectivas Contemporáneas en Familia|Personas Mayores|Niñez y Juventud|Políticas Públicas y Sociales|Fundamentos Sociojurídicos|"
        "Computación Aplicada al Trabajo Social|Ética Profesional" + EFECTIVA,
        "Comunidades y Organizaciones|Diversidad e Inclusión|Perspectivas de Género|Trabajo Social y Salud|Manejo de Información Social"
        + SOCIAL + EMPLEO,
        "Taller de Estrategias Innovadoras para la Intervención Social|Taller de Manejo Grupal|Gestión de Redes|"
        "Desarrollo Socioterritorial y Medioambiente|Trabajo Social en Contextos Educativos|"
        "Técnicas y Estrategias de Recolección de Información" + REGIONAL]),
]


def filas() -> list[list]:
    salida = []
    for codigo, nivel, modalidad, programa, folleto, periodos in PLANES:
        por_anio = 5 if modalidad == "distancia" else 2
        for n, texto in enumerate(periodos, 1):
            salida += [["CHL", codigo, programa, nivel, (n - 1) // por_anio + 1, f"semestre {n}" if por_anio == 2 else "", materia, folleto, modalidad]
                       for materia in texto.split("|") if materia]
    return salida


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([[*COLUMNAS, "modalidad"], *filas()])


if __name__ == "__main__":
    main()
