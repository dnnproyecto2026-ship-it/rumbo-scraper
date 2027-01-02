"""Chile: postgraduate grids of Diego Portales, Los Andes, Adolfo Ibáñez,
Santiago de Chile and Austral, copied by hand from the image, brochure
or text each programme's page publishes. Left out: elective slots and optional courses, levelling, internships, thesis and graduation work.
A term is written "semestre N" (year N/2 rounded up), "aN <term>" when the grid states the year, or any other term
(trimestre, bimestre, cuatrimestre, módulo) whose year the grid does not state and so stays empty.

Usage: python -m rumbo_scraper.paises.mallas_chile_posgrados_a_mano OUT.tsv"""
import csv
import re
import sys

from rumbo_scraper.paises import planes

_UDP = "https://posgrados.udp.cl/wp/wp-content/uploads/"
_DOC = "https://doctorados.udp.cl/cms/wp-content/uploads/2023/05/"
_UAI = "https://www.uai.cl/postgrados/"
_AND = "https://postgrados.uandes.cl/content/uploads/"

# "= institution | programme | level | address", then "term: subject | subject"
MALLAS = f"""
= 3 | DOCTORADO EN DERECHO | doctorado | {_DOC}malla2021-1-derecho.jpg
semestre 1: Metodología de la Investigación Jurídica | Curso de Profundización Transversal I | Lecturas Guiadas I
semestre 2: Documentación y Escritura I | Curso de Profundización Transversal II | Lecturas Guiadas II
semestre 3: Documentación y Escritura II | Curso de Profundización Transversal III | Lecturas Guiadas III
= 3 | DOCTORADO EN FILOSOFIA | doctorado | {_DOC}2026_Malla_DoctoradosUDP_Filosofia_ESP_2-1.jpg
semestre 1: Seminario de Especialidad I | Investigación I
semestre 2: Seminario de Especialidad II | Investigación II
semestre 3: Seminario de Especialidad III | Investigación III
semestre 4: Investigación IV
semestre 5: Investigación V
semestre 6: Investigación VI
semestre 7: Seminario de Investigación I
semestre 8: Seminario de Investigación II
= 3 | DOCTORADO EN PSICOLOGIA | doctorado | {_DOC}2025_DoctoradosUDP_Psicologia_ESP_Malla.png
semestre 1: Debates Teóricos Contemporáneos en Psicología I | Métodos Avanzados de Investigación Cuantitativa | Simposio de Investigación I | Escritura y Comunicación Científica I
semestre 2: Debates Teóricos Contemporáneos en Psicología II | Métodos Avanzados de Investigación Cualitativas | Simposio de Investigación II | Escritura y Comunicación Científica II
semestre 3: Simposio Doctoral I | Simposio de Investigación III
semestre 4: Simposio Doctoral II | Simposio de Investigación IV
semestre 5: Simposio Doctoral III | Simposio de Investigación V
semestre 6: Simposio Doctoral IV | Simposio de Investigación VI
semestre 7: Simposio Doctoral V | Simposio de Investigación VII
semestre 8: Simposio Doctoral VI | Simposio de Investigación VIII
= 3 | DOCTORADO EN EDUCACION | doctorado | {_DOC}Malla-curricular-Doctorado-1-1.pdf
semestre 1: Seminario Epistemología e Investigación en Educación | Seminario Política educativa y sociedad | Seminario Pedagogía, enseñanza y aprendizaje | Trabajo guiado I
semestre 2: Seminario Centros educativos, sus actores y procesos | Metodología de Investigación Cualitativa I | Metodología de Investigación Cuantitativa I | Trabajo guiado II
semestre 3: Taller Diseño de Proyecto de Investigación I | Metodología de Investigación Cualitativa II | Metodología de Investigación Cuantitativa II | Trabajo guiado III
semestre 4: Taller Diseño de Proyecto de Investigación II | Taller Escritura Académica | Seminario internacional | Trabajo guiado IV
= 3 | MAGISTER EN DESARROLLO COGNITIVO PARA LA INCLUSION EDUCATIVA | maestria | {_UDP}2024/12/Malla-Magister-Inclusio%CC%81n-Educativa-1-scaled.jpg
bimestre 1: Inteligencia, aprendizaje y desarrollo humano | Inclusión y Exclusión en el sistema educativo
bimestre 2: Taller indagación de la práctica educativa | Currículum inclusivo en el sistema educativo
bimestre 3: Experiencia de aprendizaje mediado | Interacciones de calidad en el aula
bimestre 4: Diversificación curricular | Trabajo colaborativo y co-enseñanza para la inclusión
bimestre 5: Evaluación inclusiva para potenciar el aprendizaje
bimestre 7: Taller metodológico
= 3 | MAGISTER EN CLINICA PSICOANALITICA | maestria | {_UDP}2025/05/malla_MagisterenClinicaPsicoanalitica_v3.png
semestre 1: Fundamentos Freudianos del Psicoanálisis | Fundamentos lacanianos del Psicoanálisis | Taller de Primeras Entrevistas | Psicoanálisis y Salud Mental
semestre 2: Fundamentos Post-Freudianos del Psicoanálisis | Supervisión y Atención de Pacientes 1 | Malestares en la Cultura: Sujeto, Sociedad y Poder
semestre 3: Supervisión y Atención de Pacientes 2
= 3 | MAGISTER EN COMUNICACION MENCION EN COMUNICACION ESTRATEGICA Y/U OPINION PUBLICA (EN LINEA) | maestria | {_UDP}2017/11/Imagen-05-03-26-a-las-9.20-a.m.jpeg
semestre 1: Comunicación Estratégica | Teorías y Conceptos para el Estudio de la Comunicación | Opinión Pública y Democracia | Industria de Medios y Economía Digital | Investigación Cualitativa en Comunicación
semestre 2: Investigación Cuantitativa en Comunicación | Interactividad y Redes Sociales
semestre 3: Audiencia y Uso de Medios
semestre 2, mención Comunicación Estratégica: Plan de Comunicación | Estrategias de Comunicación Digital
semestre 3, mención Comunicación Estratégica: Gestión de Crisis y Vocerías | Relato y construcción de Marca | Liderazgo y Comunicación en la Organización | Vinculación con las Comunidades
semestre 2, mención Opinión Pública: Comunicación Política y Campañas Electorales | Diseño y Uso de Instrumentos de Investigación
semestre 3, mención Opinión Pública: Herramientas de Análisis para la Investigación en Comunicación | Redes Sociales, Política y Participación Ciudadana
= 3 | MAGISTER EN CONTROL DE GESTION | maestria | {_UDP}2022/06/MCG-scaled.png
cuatrimestre 1: Contabilidad | Fundamentos económicos de la empresa | Estrategia y Procesos | Modelos de control de gestión | Costos para la toma de decisiones | Taller de estrategia personal y desarrollo profesional I
cuatrimestre 2: Control de gestión financiera | Comportamiento e incentivos | Herramientas de Control de Gestión | Gobierno corporativo | Analítica de datos I | Taller de estrategia personal y desarrollo profesional II
cuatrimestre 3: Desempeño social y medioambiental | Diagnóstico organizacional | Compliance y riesgos | Analítica de datos II
cuatrimestre 4: Gestión y control de proyectos | Taller de profundización
= 3 | MAGISTER EN CURRICULUM Y EVALUACION EDUCATIVA | maestria | {_UDP}2023/10/2025_Magister-UPD_Curriculum-y-Evaluacion-Educativa_Malla.png
a1: Fundamentos del currículum y la evaluación | Gestión integrada del currículum y la evaluación: herramientas curriculares | Rol de los actores educativos para la implementación del currículum y evaluación | Currículum inclusivo en el sistema educativo | Enseñanza, aprendizaje y evaluación para la inclusión en contextos diversos | Evaluación formativa y retroalimentación efectiva | Reflexión pedagógica para la implementación del currículum y la evaluación | Diseño de instrumentos de evaluación para el aprendizaje | Taller Interdisciplina en el currículum
a2: Análisis de resultados de la gestión del currículum y la evaluación | Habilidades investigativas en la escuela | Taller de Gestión de datos cualitativos y cuantitativos
= 3 | MAGISTER EN DERECHO CIVIL PATRIMONIAL (EN LINEA) | maestria | {_UDP}2022/10/2026_Magister-UPD_Derecho-Civil-Patrimonial_Malla.png
semestre 1: Introducción a la Investigación en Derecho Civil | Fundamentos históricos y filosóficos del derecho de los contratos y de la responsabilidad civil | Complejidad de la negociación. Documentos precontractuales, validez y nulidad | Responsabilidad Civil. Tendencias doctrinales y jurisprudenciales
semestre 2: Casos complejos de Derecho Civil Patrimonial. Informes legales | Incumplimiento del contrato y remedios contractuales | Protección del consumidor. Primera parte | Derecho de propiedad. Problemáticas actuales | Regímenes especiales de responsabilidad civil
semestre 3: Redacción de escritos y recursos en casos complejos de Derecho Civil Patrimonial | Cláusulas contractuales relevantes típicas y atípicas | Financiamiento de la Empresa y Contratos | Protección del Consumidor. Segunda parte | Protección actuales de la práctica registral
= 3 | MAGISTER EN DERECHO INTERNACIONAL DE LOS DERECHOS HUMANOS | maestria | {_UDP}2017/11/MALLA_FD_Brochure_DD.HH_.png
semestre 1: Introducción al Derecho Internacional Público y Derecho Internacional de los Derechos Humanos. Sistema Universal de Derechos Humanos | Sistema Interamericano de Derechos Humanos y Sistema Europeo de Derechos Humanos | Temas Trasversales de Derechos Humanos I: Igualdad y No Discriminación, Género y Derechos Humanos | Temas Transversales de Derechos Humanos II: Incorporación Constitucional de los Derechos Humanos en Chile | Derechos Económicos, Sociales y Culturales | Introducción a la Metodología de la Investigación
semestre 2: Democracia y Derechos Humanos: Justicia Transicional, Libertad de Expresión y Acceso a la Información | Diseño de Políticas Públicas en Derechos Humanos y Monitoreo e Instituciones Nacionales de Derechos Humanos | Derechos de los Colectivos Vulnerables I: Pueblos Indígenas; Niños, Niñas y Adolescentes | Taller de Metodología de la Investigación
semestre 3: Derechos de los Colectivos Vulnerables II | Derechos Humanos y Aparato Punitivo del Estado: Derecho Penal, Justicia Criminal, Tortura y Uso de la Fuerza | Medio Ambiente, Empresa y Derechos Humanos
= 3 | MAGISTER EN DIRECCION DE PERSONAS | maestria | {_UDP}2017/11/MALLA-MDP-2026-scaled.jpg
cuatrimestre 1: Dirección Estratégica | Gestión Estratégica de Personas | Estructura y Compensaciones | Relaciones Laborales y Legislación | Taller de Desarrollo Profesional I
cuatrimestre 2: Desafíos Contemporáneos en Gestión de Personas | Motivación y Desempeño | Liderazgo y Gestión de Equipos | Desarrollo Organizacional | Metodologías de Diagnóstico Organizacional
cuatrimestre 3: Taller de Desarrollo Profesional II | Procesos de Gestión de Talentos | Control de Gestión y Métricas | Gestión del Cambio Organizacional
cuatrimestre 4: People Analytics
= 3 | MAGISTER EN DIRECCION DE EMPRESAS MBA | maestria | {_UDP}2017/11/MALLA-MBA-NUEVA-scaled.jpg
: Empresa, Impacto y Entorno | Microeconomía | Comportamiento Organizacional | Macroeconomía y Empresa | Estrategia Competitiva | Análisis Financiero | Taller de Desarrollo de Liderazgo y Trabajo de Equipo I | Marketing Estratégico | Implementación Estratégica | Innovación y Creación de Valor Compartido | Gestión Estratégica de Personas y Desarrollo Organizacional | Operaciones y Tecnología | Proyecto de Negocios I | Taller de Desarrollo de Liderazgo y Trabajo de Equipo II | Marketing Operacional y Digital | Finanzas y Gobierno Corporativo | Proyecto de Negocios II | Taller de Desarrollo de Liderazgo y Trabajo de Equipo III
= 3 | MAGISTER EN EDICION (SEMIPRESENCIAL) | maestria | {_UDP}2017/11/Imagen-05-03-26-a-las-9.17-a.m.jpeg
semestre 1: Edición General | Historia Social y Material del Oficio | Derecho de Autor | Edición Literaria
semestre 2: Edición Textual | El Negocio Editorial | Cultura Gráfica
semestre 3: Literatura Infantil y Juvenil | Perspectivas de la edición moderna | Diseño Editorial
semestre 4: Seminario Internacional de Actualización en Edición
= 3 | MAGISTER EN ESCRITURA CREATIVA | maestria | {_UDP}2022/01/Imagen-13-04-26-a-las-2.13-p.m.jpeg
semestre 1: Reflexión Crítica y Poética | Taller de Escritura | Edición General para escritores
semestre 2: Seminario de Reflexión sobre el oficio I | Taller de Escritura Creativa Género Principal I | Taller de Lectura Género Complementario I | Taller de escritura de ensayo literario
semestre 3: Seminario de Reflexión sobre el oficio II | Taller de Escritura Creativa Género Principal II | Taller de Lectura Género Complementario II
= 3 | MAGISTER EN GESTION DE INSTITUCIONES DE EDUCACION SUPERIOR | maestria | {_UDP}2024/01/2026_Malla_Magister-en-Gestion-de-Instituciones-de-Educacion-Superior.png
bimestre 1: Educación Superior en Chile: políticas, institucionalidad y regulaciones | Escenarios prospectivos para la ES en Chile y sus implicancias para las IES
bimestre 2: La universidad como organización compleja | Organización y gestión del trabajo académico
bimestre 3: Inclusión y desarrollo estudiantil | Gestión del currículum y la docencia
bimestre 4: Gestión del proceso formativo | Tecnologías en la enseñanza en ES: dilemas, tensiones y desafíos | Datos, información y análisis para la toma de decisiones en las IES
bimestre 5: Sistema de Aseguramiento de la Calidad y sus implicancias en las IES | Proyectos y liderazgo en la ES: gestionando el cambio
bimestre 7: Gestión por desempeño de las IES
= 3 | MAGISTER EN GESTION DE INSTITUCIONES DE SALUD | maestria | {_UDP}2022/09/Malla-MGIS-.png
trimestre 1: Salud Pública y Sistemas de Salud | Derecho y Salud | Economía de la Salud | Comunicación Estratégica en Organizaciones de Salud
trimestre 2: Dirección Estratégica | Dirección de Personas | Calidad y Excelencia en Procesos de Salud | Negociación y Gestión de Conflictos en Salud
trimestre 3: Dirección Financiera | Análisis de Datos para la Toma de Decisiones | Gestión Clínica y Seguridad del Paciente | Liderazgo y Ética
trimestre 4: Transformación y Gobernanza Digital en Salud | Implementación Estratégica y Control de Gestión | Gestión de Procesos e Innovación en Salud
trimestre 5: Trabajo en Equipo y Gestión del Cambio
= 3 | MAGISTER EN GESTION DE INVERSIONES FINANCIERAS | maestria | {_UDP}2018/11/MALLA-MGI-2026-1-scaled.jpg
bimestre 1: Bootcamp: Computación para Finanzas | Métodos Cuantitativos para las Finanzas e Inversión | Análisis de Estados Financieros
bimestre 2: Economía para Finanzas e Inversiones | Investment Valuation and Credit Risk
bimestre 3: Renta Fija: Valoración y Estrategias de Inversión | Inversiones en Acciones y Análisis de Valores
bimestre 4: Taller de Ética y Estándares de Conducta Profesional | Taller de Valorización de Instrumentos Financieros | Valoración de Activos Alternativos y Derivados
bimestre 5: Modelos Cuantitativos para las Inversiones | Data Science for Investment
bimestre 6: Administración de Carteras y Patrimonio | Taller de Estrategias de Inversión y Gestión de Portafolio
bimestre 7: Taller de profundización
= 3 | MAGISTER EN GESTION DE NEGOCIOS Y ORGANIZACIONES | maestria | {_UDP}2024/01/Malla-MGNO-Res-32-2023.png
trimestre 1: Administración Estratégica | Marketing Estratégico | Gestión de Personas | Taller de Estrategia Personal y Profesional I
trimestre 2: Gestión de Operaciones y Logística | Contabilidad y Finanzas | Taller de Desarrollo de Competencias Directivas y Emprendedoras I | Taller Design Thinking
trimestre 3: Gestión de Marketing | Control de Gestión | Taller de Desarrollo de Competencias Directivas y Emprendedoras II | Taller de Estrategia Personal y Profesional II
trimestre 4: Gestión de Costos | Evaluación de Proyectos | Taller de Gestión y Control de Proyectos | Fundamentos y Metodología Proyecto Aplicado
trimestre 5: Taller Desarrollo Organizaciones Ágiles | Marketing Digital | Taller Gestión de la Transformación Digital
trimestre 6: Gestión, Visualización y Comunicación de Datos
= 3 | MAGISTER EN GESTION DE VENTAS Y MARKETING | maestria | {_UDP}2025/01/MALLA-MGVM-2026-scaled.jpg
trimestre 1: Fundamentos de Mercado | Estrategia organizacional | Taller de Design Thinking e Innovación en Marketing | Taller de Trabajo en Equipo
trimestre 2: Comportamiento del Consumidor y Segmentación | Propuesta de Valor y Sostenibilidad | Modelos y Procesos de ventas | Desafío organizacional en contextos globales
trimestre 3: Posicionamiento y Branding | Negociación y Técnicas de Ventas | Key Account Manager
trimestre 4: Relacionamiento y Experiencia de Clientes | E-commerce | Herramientas Digitales para las Ventas | Gestión de Equipos de Ventas y Desempeño
trimestre 5: Planificación Comercial y Analítica de métricas
= 3 | MAGISTER EN GESTION FINANCIERA | maestria | {_UDP}2022/07/MGF-1-scaled.png
bimestre 1: Economía para Finanzas e Inversiones | Análisis de Estados Financieros
bimestre 2: Métodos Cuantitativos para las Finanzas | Finanzas Corporativas | Taller de Ética y Estándares de Conducta
bimestre 3: Renta Fija | Mercados de Capitales e Intermediación Financiera
bimestre 4: Análisis de Acciones y Valorización | Activos Alternativos y Fintech | Taller de Liderazgo y Comunicación
bimestre 5: Activos Derivados | Gestión de Riesgo
bimestre 6: Gestión de Portafolios | Behavioral Finance | Taller de Profundización
bimestre 7: Análisis Técnico | Fusiones y Adquisiciones
bimestre 8: Tecnologías para las Finanzas
= 3 | MAGISTER EN LIDERAZGO Y GESTION EDUCATIVA (SEMIPRESENCIAL) | maestria | {_UDP}2017/11/MALLA_FEDU_Brochure_Magister_LGE.png
bimestre 1: Sistemas, políticas y normativa educacional | Comunidad Escolar e Identidad Docente
bimestre 2: Seminario Nacional | Taller de Habilidades Liderazgo I | Mejoramiento Educativo para la Justicia Social
bimestre 3: Liderazgo Educativo | Gestión y Liderazgo para la enseñanza y el aprendizaje
bimestre 4: Gestión del clima, la convivencia escolar y la relación con el entorno | Taller de Habilidades Liderazgo II
bimestre 5: Gestión del Desarrollo Profesional
bimestre 7: Planificación del Mejoramiento Educativo
= 3 | MAGISTER EN METODOS PARA LA INVESTIGACION SOCIAL | maestria | {_UDP}2017/11/Malla-Magister-para-Investigacion-Social_0.2-scaled.jpg
semestre 1: Lógicas y epistemologías de las ciencias sociales | Fundamentos de la investigación cuantitativa | Fundamentos de la investigación cualitativa | Procesamiento y visualización de datos en R | Técnicas estadísticas bivariadas | Teoría y métodos
semestre 2: La política de los métodos | Análisis de regresión lineal y logística múltiple | Estrategias de análisis de datos cualitativos | Uso de software e IA en el análisis cualitativo | Métodos mixtos en investigación social
= 3 | MAGISTER EN NEGOCIOS DIGITALES Y TECNOLOGIAS EMERGENTES | maestria | {_UDP}2022/07/Imagen-21-11-25-a-las-11.14-a.m.jpeg
trimestre 1: Negocios y Tecnologías Digitales | Transformación Digital | Introducción a la Inteligencia Artificial
trimestre 2: Planificación Estratégica | Estrategia Tecnológica | Interoperabilidad y conectividad
trimestre 3: Marketing Digital | Internet de las Cosas | Machine Learning
trimestre 4: Ética, Privacidad y Seguridad de los Datos | FinTech y Moneda Digital | Inteligencia Artificial Generativa
trimestre 5: Evaluación Económica | Taller de profundización
= 3 | MAGISTER EN POLITICAS PUBLICAS | maestria | {_UDP}2017/11/MALLA-MPP-2026_v3.jpg
a1 trimestre 1: Métodos Cuantitativos I | Introducción a las Instituciones y las Políticas Públicas | Microeconomía del Sector Público
a1 trimestre 2: Taller de Comunicación Efectiva de Políticas Públicas | Métodos Cuantitativos II | Economía Política | Macroeconomía
a1 trimestre 3: Taller de Data Science para Políticas Públicas | Diseño de Políticas Públicas | Finanzas Públicas
a2 trimestre 4: Proceso Legislativo y Presupuesto Público
a2 trimestre 5: Evaluación de Políticas Públicas | Formulación de Proyectos Públicos
= 3 | MAGISTER EN PSICOLOGIA JURIDICA Y FORENSE | maestria | {_UDP}2017/11/241010_malla_MagisterenPsicologiaJuridicayForense-scaled-e1768940682262.jpg
semestre 1: Introducción a la Psicología Jurídica y Forense | Derecho Penal y Responsabilidad Penal Adolescente | Derecho Civil y Derecho de Familia | Criminología | Victimología
semestre 2: Diagnóstico y Psicopatología Forense | Peritajes Psicológicos en Familia | Peritajes Psicológicos en Víctimas | Peritajes Psicológicos en Imputados | Litigación y Defensa del Informe Pericial
semestre 3: Intervención en Delitos Sexuales | Intervención en Delitos Violentos | Intervención en Violencia Intrafamiliar | Intervención en Infractores de Ley
= 3 | MAGISTER EN REHABILITACION NEUROPSICOLOGICA DE ADULTOS Y PERSONAS MAYORES | maestria | {_UDP}2024/10/FP_Magister_RehabilitacionNeuropsicologicaAdultos_2025_Malla-scaled-e1768940346151.jpg
semestre 1: Introducción a la Neurociencia Humana | Introducción a la Neuropsicología Humana | Perspectivas y Aproximaciones a la Relación Cerebro/Mundo | Evaluación Neuropsicológica Básica
semestre 2: Razonamiento Clínico y Terapéutico I | Rehabilitación Neuropsicológica Basada en la Evidencia | Modelos y Enfoques en Rehabilitación Neuropsicológica | Evaluación Neuropsicológica Avanzada | Supervisión de Casos I
semestre 3: Razonamiento Clínico y Terapéutico II | Rehabilitación Neuropsicológica en Adultos I | Rehabilitación Neuropsicológica en Personas Mayores | Supervisión de Casos II
semestre 4: Estudio de Caso en Neuropsicología | Rehabilitación Neuropsicológica en Adultos II | Inclusión Comunitaria, Educativa y Laboral | Supervisión de Casos III
= 3 | MAGISTER EN TRIBUTACION | maestria | {_UDP}2025/01/MALLA-MT-2026-scaled.jpg
semestre 1: Economía y Tributación | Sistema Tributario Chileno | Impuesto sobre la Renta I | Contabilidad y Tributación I | Procedimientos y Administración Tributaria
semestre 2: Economía Digital y Tributación | Impuesto sobre la Renta II | IVA | Contabilidad y Tributación II | Reorganizaciones Empresariales y Tributación
semestre 3: Evaluación Financiera y Tributaria de Proyectos | Gerencia Tributaria Compliance | Tributación Internacional | Mercado de Capitales y Tributación
semestre 4: Temas Tributarios Actuales
= 3 | MAGISTER EN BUSSINES ANALYTICS AND DATA SCIENCE | maestria | {_UDP}2024/05/2024_MagisterUDP_Business_Analytics_and_Data_Science-2_Pagina_4-scaled-e1768938991987.jpg
trimestre 1: Introducción a la programación R y Python | Matemáticas para Data Science | Visualización de datos
trimestre 2: Business Analytics I | Business Analytics II | Base de datos
trimestre 3: Modelos econométricos multivariados | People analytics | Marketing y analítica del retail
trimestre 4: Analítica del transporte y logística | Análisis predictivo en finanzas
trimestre 5: Seguridad, privacidad y protección de datos
= 34 | MAGISTER EN ADMINISTRACION Y GESTION EN SALUD | maestria | {_AND}Brochure_MAGS-2027_compressed-1.pdf
semestre 1: Economía en salud | Sistema en salud | Herramientas cuantitativas para la toma de decisiones | Marco regulatorio en salud | Epidemiología | Design thinking - Potenciando comunicaciones efectivas
semestre 2: Estrategia en salud | Gestión estratégica en riesgos sanitarios | Gestión estratégica de operaciones | Gestión contable y costos en salud | Dirección financiera | Formulación y diseño de proyecto de mejora continua en salud
semestre 3: Experiencia del paciente en salud | Humanización en servicio, ética profesional y organizacional | Calidad y seguridad en salud | Transformación digital en salud | Innovación en salud | Evaluación de proyectos
semestre 4: Dirección de personas en salud pública y privada | Liderazgo y competencias directivas | Trabajo en equipo de alto desempeño y gestión del cambio | Comunicación en salud y en tiempos de crisis | Negociación y gestión de crisis | Diseño de proyecto aplicado en salud
= 34 | MAGISTER EN DERECHO ADMINISTRATIVO | maestria | {_AND}Brochure_MDAD2027.pdf
a1 trimestre 1: Fundamentos del Derecho Administrativo | Autorizaciones Administrativas I: Parte General | Autorizaciones Administrativas II: Parte Especial | Concesiones Administrativas I: Parte General | Concesiones Administrativas II: Parte Especial
a1 trimestre 2: Contratación y Licitación Pública | Ejecución Contractual | Extinción Contractual | Probidad Administrativa
a1 trimestre 3: Derecho Administrativo Sancionador: teoría general y principios sustantivos | Derecho Administrativo Sancionador: procedimiento | Derecho Administrativo Sancionador: regímenes sectoriales | Seminario Profesional
a2 trimestre 4: Litigación I: La acción | Litigación II: Tribunales y partes | Litigación III: Procedimientos | Transparencia
a2 trimestre 5: Normas Administrativas | Ética Jurídica
= 34 | MAGISTER EN DERECHO DE DAÑOS Y RESPONSABILIDAD CIVIL | maestria | {_AND}2027BrochureMDRC.pdf
a1 cuatrimestre 1: Teoría del daño: del concepto físico al concepto jurídico | Tendencias sobre el daño extrapatrimonial | Contrato de seguros y derecho de daños | Derecho público y derecho de daños I | Derecho público y derecho de daños II | Indemnización por hecho lícito
a1 cuatrimestre 2: Conceptos fundamentales: delimitación y elementos | Antijuridicidad y causalidad | La culpa como fundamento del derecho general de la responsabilidad civil | Responsabilidad civil por incumplimiento de contrato | La acción de responsabilidad | Seminario de análisis jurisprudencial II
a2 cuatrimestre 3: Estatus especiales de responsabilidad civil y su relación con el derecho común | Responsabilidad por daños en el trabajo | Responsabilidad por falta de servicio | Responsabilidad por daños en la gestión de sociedades | Responsabilidad por daños al consumidor | Seminario de análisis jurisprudencial III
a2 cuatrimestre 4: Elementos para la selección del procedimiento para reclamar daños | La demanda y su contestación en el juicio de responsabilidad | Prueba en el proceso de responsabilidad civil | Estrategias de negociación y litigación en juicios de responsabilidad | La ejecución del crédito de responsabilidad | Seminario de análisis jurisprudencial IV
= 34 | MAGISTER EN DERECHO DE FAMILIA E INFANCIA | maestria | {_AND}ICF_Brochure-MDFI-1.pdf
a1 cuatrimestre 1: Derecho Constitucional y Comparado de Familia | El matrimonio, acuerdo de unión civil, relaciones de hecho y los efectos personales y patrimoniales | Separación, divorcio y nulidad | Derecho sucesorio y partición | Derecho internacional privado de familia: matrimonio y sucesión | Seminario de casos I
a1 cuatrimestre 2: Los derechos del niño en el Derecho Internacional | La institucionalidad jurídica de la infancia | Filiación y acciones | La responsabilidad parental y patria potestad | Derecho internacional privado de infancia y adolescencia: alimentos y la adopción | Seminario de casos II
cuatrimestre 3: Derecho de la Responsabilidad Civil en Familia e Infancia | Derecho Penal de Familia e Infancia | Derecho del Trabajo y de la Seguridad Social de Familia e Infancia | Derecho Comercial y Tributario de Familia e Infancia | Derecho internacional privado: responsabilidad civil y penal de familia e infancia | Seminario de casos III
a2 cuatrimestre 4: Derecho Procesal de Familia e Infancia | Litigación oral en Familia e Infancia | Mecanismos Alternativos de Resolución de Conflictos de Familia e Infancia | Manejo de Conflictos | Derecho Procesal Internacional de Familia | Seminario de casos IV
= 34 | MAGISTER EN DERECHO DEL TRABAJO | maestria | {_AND}Adm_BrochureMDTR2027.pdf
módulo 1: Relaciones individuales
módulo 2: Relaciones colectivas y tributación
módulo 3: Subcontratación
módulo 4: Procedimientos y derechos fundamentales
módulo 5: Fundamentos de derecho del trabajo
módulo 6: Contratación laboral
módulo 7: Relaciones laborales especiales
módulo 8: Condiciones de trabajo
módulo 9: Dimensión empresarial
módulo 10: Terminación del contrato
módulo 11: Procedimiento y recursos
módulo 12: Negociación colectiva y organizaciones sindicales
módulo 13: Seguridad social
= 34 | MAGISTER EN DIRECCION Y GESTION ESCOLAR | maestria | {_AND}Brochure_MDGE-2027-2_compressed.pdf
semestre 1: Sistema educativos comparados | Propósito de la dirección y gestión escolar | La comunidad escolar como sistema centrado en las personas | Visión e implementación estratégica | Dirección de personas: estrategias y subsistemas | Formando líderes escolares | Clima y convivencia
semestre 2: Comportamiento en la organización y toma de decisiones | Liderazgo y cultura colaborativa | Innovación curricular | Gestión pedagógica | Gestión del aprendizaje | Innovación pedagógicas y tecnología
semestre 3: Innovación y Gestión del cambio | Análisis de datos para la toma de decisiones | Legislación y normativa | Gestión de la experiencia educativa en la comunidad escolar | Gestión de finanzas y presupuesto
semestre 4: Modelos para el análisis de información y toma de decisiones | Prevención y gestión de crisis | Coaching profesional | Taller de desarrollo personal
= 34 | MAGISTER EN DOCENCIA UNIVERSITARIA EN CIENCIAS DE LA SALUD | maestria | {_AND}MDUC_Brochure-2027-2.pdf
: Antropología y Ética | Fundamentos de la Educación en Ciencias de la Salud | Enseñanza-Aprendizaje en la Educación de las Ciencias de la Salud I | Enseñanza-Aprendizaje en la Educación de las Ciencias de la Salud II | Metodología de Enseñanza-Aprendizaje en la Clínica | Evaluación del Aprendizaje en Ciencias de la Salud | Educación en Ciencias de la Salud Basada en la Evidencia | Diseño Curricular en Ciencias de la Salud | Ética en Docencia para las Ciencias de la Salud | Liderazgo y Gestión del Proceso Educativo
= 34 | MAGISTER EN EDUCACION | maestria | {_AND}Brochure-MEDU-2027-13.pdf
semestre 1: Evolución del sistema educativo chileno | Cómo aprenden las personas | Filosofía de la educación
semestre 2: Política educacional chilena contemporánea | Análisis y uso de datos educativos
semestre 3: Políticas Educativas Comparadas | Análisis de datos para la efectividad educativa
semestre 4: Liderazgo de instituciones educativas
semestre 2, mención Política Educativa: Diseño e Innovación de Políticas Educativas
semestre 3, mención Política Educativa: Implementación y evaluación de políticas educativas
semestre 2, mención Dirección Estratégica de Proyectos Educativos: Gestión de Proyectos Educativos
semestre 3, mención Dirección Estratégica de Proyectos Educativos: Dirección estratégica de proyectos educativos
= 34 | MAGISTER EN ESTUDIOS POLITICOS | maestria | {_AND}Brochure-MESP-2027-3.pdf
semestre 1: Introducción al Estudio Interdisciplinario de la Política | Filosofía Política I | Introducción a la Sociología
semestre 2: Seminario de Ciencias Sociales | Filosofía Política II | Conceptos Políticos Fundamentales
semestre 3: Metodología y Filosofía de las Ciencias Sociales | Economía Política | Pensamiento Contemporáneo
semestre 4: Seminario de Historia Moderna y Contemporánea | Debate Político de Chile Contemporáneo
= 34 | MAGISTER EN FAMILIA | maestria | {_AND}ICF_Brochure-MAFM.pdf
semestre 1: Antropología y Desarrollo Humano | Psicología de la Persona, Matrimonio y Familia | Familia, Sociedad y Políticas Públicas | Teoría de la Comunicación Humana
semestre 2: Sistema Jurídico Familiar | Intervenciones Sistémicas en Familia | Responsabilidad Social Corporativa y Familia
semestre 3: Comunicación y Relaciones Interpersonales | Psicología Familiar y Herramientas de Evaluación para el trabajo con Familias
semestre 2, mención Coaching Familiar: Seminario de Especialización
semestre 3, mención Coaching Familiar: Modelo Sistémico Estratégico de Coaching | Ética y Construcción del rol del Coach | Liderazgo y Gestión Colaborativa de Grupos
semestre 4, mención Coaching Familiar: Competencias Conversacionales para la Gestión del Cambio | Parentalidad Positiva y Proyecto Familiar | Taller Práctico
semestre 3, mención Mediación Familiar: Bases y Modelos de Mediación | Teoría del Conflicto | Derecho de Familia
semestre 4, mención Mediación Familiar: Encuadre Jurídico de la Mediación | Taller Técnicas y Estrategias de Mediación | Taller de Negociación | Deontología y Ética del Mediador
= 34 | MAGISTER EN PSICOPEDAGOGIA | maestria | {_AND}Brochure-MPSP-2027-6.pdf
a1 trimestre 1: Fundamentos del neurodesarrollo para el aprendizaje | Psicopedagogía del aprendizaje
a1 trimestre 2: Desafío para el desarrollo y el aprendizaje | Psicometría en Psicopedagogía
a1 trimestres 1 y 2: Matemáticas: conceptualizaciones, evaluación y potenciación | Lectura: conceptualizaciones, evaluación y potenciación
a1 trimestre 3: Entorno familiar y escolar del estudiante | Necesidades Educativas Permanentes | Escritura: conceptualizaciones, evaluación y potenciación | Estudio de Campo I
a2 trimestre 4: Acercamiento multidisciplinar | Diferenciación para el aprendizaje | Antropología y Ética | Estudio de Campo II
= 34 | MAGISTER EN TRIBUTACION | maestria | {_AND}Brochure_MTEM2027.pdf
a1: Contabilidad y análisis financiero relevantes | Impuesto al valor agregado (IVA) | Tributación empresarial | Reorganización de empresas: aspectos tributarios | Defensa del Contribuyente | Regímenes Especiales de Tributación | Tributación de los contribuyentes finales en Chile | Tributación del mercado de capitales | Impuesto adicional e inversión extranjera | Tributación de los contratos | Tributación Aduanera y Municipal
a2: Doble tributación internacional y tratados | Fiscalización del SII, infracciones y delitos tributarios | Precios de transferencia | Derecho constitucional tributario | Tributación sectorial | Análisis de estructuras tributarias complejas | Reorganizaciones Patrimoniales | Seminario de Casos
= 34 | MAGISTER EN COMUNICACION E INNOVACION DE CONTENIDOS | maestria | {_AND}Brochure_MCIC-2027-5_compressed.pdf
semestre 1: Audiencias y métricas | Inteligencia Artificial y Visualización de Datos | Inteligencia Artificial Generativa y diseño de Prompts | Posicionamiento de contenidos en buscadores y motores generativos | La audiencia como persona
semestre 2: Audio y pódcast | Narrativa audiovisual para redes sociales | Guion y narrativas multiplataforma | Comunicación y Sociedad | Fact-checking y Desinformación
semestre 3: Innovación y Gestión Estratégica de Contenidos | Estrategia y Modelo de Negocio en comunicación | Liderazgo y Emprendimiento en comunicación | IA Aplicada a Investigación Estratégica | Periodismo de Excelencia
= 34 | MAGISTER EN ECONOMIA | maestria | {_AND}MALLA-MAEC-2026-e1793371172928.png
semestre 1: Teoría Microeconómica | Métodos Empíricos en Economía | Ética de la Empresa
semestre 2: Teoría Macroeconómica
semestre 3: Seminario de Investigación
= 34 | MAGISTER EN EPIDEMIOLOGIA | maestria | {_AND}MALLA-MEPI-Y-DIPLOMADOS-ASOCIADOS-2025.png
semestre 1: Estadística Descriptiva e Inferencial | Epidemiología Poblacional | Salud Digital
semestre 2: Estadística Inferencial Multivariante | Epidemiología Avanzada | Redacción de Proyectos de Salud
semestre 3: Bioética y Regulación | Inteligencia Artificial para Epi | Estudios Clínicos | Gestión Sanitaria y Salud Pública
= 34 | MAGISTER EN FINANZAS | maestria | {_AND}MALLA-MSCF-2026-1.png
semestre 1: Analítica y Proyecciones para Macro | Advanced Corporate Finance | Ética de la Empresa
semestre 2: Asset Pricing | Proyecto de Inversión
semestre 3: Applied Portfolio Management
= 34 | MAGISTER EN INGENIERIA ESTRUCTURAL Y SISMICA | maestria | {_AND}MALLA-MESI-2027-1.png
semestre 1: Dinámica estructural aplicada al Diseño Sísmico | Diseño sísmico de hormigón armado | Diseño de estructuras de madera | Geotecnia sísmica | Análisis y diseño de estructuras con aislación basal | Instrumentación y monitoreo de estructuras
semestre 2: Introducción a metodología PBEE | Amenaza sísmica | Técnicas de modelación y análisis sísmico no lineal de estructuras | Taller de análisis sísmico basado en desempeño de edificaciones de hormigón armado | Taller de análisis sísmico basado en desempeño de estructuras de acero | Análisis y evaluación del comportamiento sísmico de elementos no estructurales | Análisis de pérdidas
semestre 3: Diseño y análisis sísmico industrial | Diseño avanzado en acero | Taller de estructuras industriales | Análisis y diseño de muelles transparentes | Diseño de estructuras especiales | Revisión y reforzamiento | Ética de la Ingeniería
semestre 4: Introducción al diseño estructural | Cargas para el diseño de Líneas de Transmisión | Diseño de estructuras para Líneas de Transmisión | Diseño de torres mediante TOWER | Introducción al diseño sísmico | Validación sísmica de Equipos | Diseño sísmico de estructuras, fundaciones y otras obras civiles
= 34 | MAGISTER EN KINESIOLOGIA DEL DEPORTE Y LA ACTIVIDAD FISICA | maestria | {_AND}Malla-MKDA.png
semestre 1: Fisiología del ejercicio y clínica | Medicina del deporte | Bases del entrenamiento para el rendimiento y la rehabilitación | Innovación en kinesiología deportiva
semestre 2: Neuromecánica | Prevención y reintegro deportivo | Evaluación y tratamiento de lesiones deportivas | Ética en el deporte y la rehabilitación | Investigación en kinesiología deportiva
semestre 3: Ecografía y técnicas de tratamiento invasivas | Vendaje funcional y miofeedback | Terapia manual | Práctica basada en la evidencia
= 34 | MAGISTER EN MARKETING Y DATA ANALYTICS | maestria | {_AND}MALLA-MSCM-2026-e1793371401843.png
semestre 1: Marketing Digital | Métodos Empíricos en Marketing | Creación de Nuevos Productos | Ética de la Empresa
semestre 2: Comunicaciones Integradas en Marketing | Modelos de Decisión en Marketing
semestre 3: Proyecto de Marketing Aplicado
= 34 | MAGISTER EN PRACTICA AVANZADA DE ENFERMERIA | maestria | {_AND}Malla-MPAE-1.png
semestre 1: Profundización en Fisiopatología | Valoración avanzada en Enfermería | Innovaciones Tecnológicas en Salud
semestre 2: Farmacología Clínica para la Práctica Avanzada en Enfermería | Rol Profesional de la EPA | Bases Ético - Jurídicas para la EPA
semestre 3: Evidencia Aplicada en la Práctica Clínica | Práctica Avanzada y Ejercicio del Rol de la EPA I
semestre 4: Liderazgo y Gestión de Personas en Salud | Práctica Avanzada y Ejercicio del Rol de la EPA II
= 34 | MAGISTER EN SALUD PUBLICA ORAL | maestria | {_AND}MALLA_MAGISTER_SALUD_ORAL_2024_2-e1705431916360.png
semestre 1: Bioestadística y Salud Pública Oral | Epidemiología y Salud Oral I | Fundamentos de la Salud Pública Oral | Ética y Salud Pública
semestre 2: Ciencia de Datos y Salud Oral | Epidemiología y Salud Oral II | Métodos para la Salud Pública Oral | Sistema de Salud y Salud Oral
semestre 3: Ciencias Aplicadas y Salud Oral | Calidad, Seguridad y Acreditación en Odontología | Gestión, Administración y Liderazgo en Odontología | Políticas Públicas y Salud Oral
= 34 | MAGISTER EN INVESTIGACION E INNOVACION EN CIENCIAS DE LA ODONTOLOGIA | maestria | {_AND}MALLA_MIIO_2024_2.png
semestre 1: Metodología de la investigación en salud oral | Innovación y transferencia | Seminario I
semestre 2: Análisis y visualización de datos en salud oral | Investigación traslacional | Odontología basada en la evidencia | Seminario II
semestre 3: Antropología y ética de la investigación | Revisiones sistemáticas y metaanálisis | Seminario III
semestre 4: Liderazgo y comunicación en odontología | Seminario IV
= 23 | DOCTORADO EN DATA SCIENCE | doctorado | {_UAI}doctorados/doctorado-en-data-science
semestre 1: Técnicas Estocásticas y Estadísticas en Data Science | Tópicos en Data Management y Data Analytics
semestre 2: Algebra Lineal y Optimización para Data Science | Métodos de Aprendizaje de Máquinas en Data Science
semestre 3: Taller de Investigación I
semestre 4: Taller de Investigación II
semestre 5: Taller de Investigación III
semestre 6: Taller de Investigación IV
a4: Taller de Investigación V
= 23 | DOCTORADO EN FINANZAS | doctorado | {_UAI}doctorados/doctorado-en-finanzas
a1: Teoría de las decisiones individuales | Mercados y precios | Optimización dinámica | Crecimiento económico | Matemáticas para QUANTS | Finanzas corporativas I | Intermediación financiera | Econometría financiera | Valoración de activos I | Finanzas empíricas | Taller de métodos de investigación
a2: Finanzas empíricas II | Finanzas corporativas II | Valoración de activos II | Taller MATLAB para doctorados
= 23 | DOCTORADO EN INGENIERIA DE SISTEMAS COMPLEJOS | doctorado | {_UAI}doctorados/doctorado-en-ingenieria-de-sistemas-complejos
semestre 1: Complejidad y modelamiento en Física y Matemáticas | Métodos estadísticos y computacionales | Taller de manejo y análisis de datos
semestre 2: Teoría de decisiones y complejidad en Ciencias Sociales | Aprendizaje automático | Sistemas biológicos y tópicos aplicados
= 23 | DOCTORADO EN INGENIERIA INDUSTRIAL E INVESTIGACION DE OPERACIONES | doctorado | {_UAI}doctorados/doctorado-en-ingenieria-industrial-e-investigacion-de-operaciones
semestre 1: Optimización lineal avanzada | Análisis predictivo | Logística | Taller de investigación I
semestre 2: Simulación | Planificación y programación de operaciones | Tópicos avanzados en optimización / Modelos estocásticos | Taller de investigación II
semestre 4: Tópicos avanzados en optimización / Modelos estocásticos | Aprendizaje automático
= 23 | DOCTORADO EN NEUROCIENCIA SOCIAL Y COGNICION | doctorado | {_UAI}doctorados/doctorado-neurociencia-social-cognicion
semestre 1: Estadística avanzada | Investigación en ciencias cognitivas y neurociencia social I | Seminarios metodológicos I | Seminarios científicos I
semestre 2: Diseños experimentales | Investigación en ciencias cognitivas y neurociencia social II | Seminarios metodológicos II | Seminarios científicos II
semestre 3: Seminarios metodológicos III | Seminarios científicos III | Profundización de mención
semestre 4: Seminarios metodológicos IV | Seminarios científicos IV
= 23 | MAGISTER EN DERECHO DE LOS NEGOCIOS | maestria | {_UAI}magisteres/llm-magister-derecho-los-negocios
a1: Taller de Habilidades Relacionales | Sociedades de Capital | Contabilidad | Finanzas Corporativas | Tributación Corporativa | Estructura Laboral | Planificación Societaria, Fusiones y Adquisiciones | Financiamiento de la Empresa | Reorganización de Empresas e Insolvencia
a2: Empresa y Medio Ambiente | Gobiernos Corporativos | Derecho del Consumidor | Libre competencia en los mercados | Propiedad Intelectual | Negociación y Transacciones Complejas | Liderazgo | Ética y Responsabilidad penal de la persona jurídica
= 23 | MAGISTER EN BUSINESS ANALYTICS | maestria | {_UAI}magisteres-de-continuidad/mag%C3%ADster-en-business-analytics
a1 bimestre 1: Programación I Python | Sistemas de Bases de Datos I
a1 bimestre 2: Programación II R | Sistemas de Bases de Datos II
a1 bimestre 3: Análisis Descriptivo | Machine Learning | Manejo de Bases de Datos con Servidores Externos | Estadística Computacional
a1 bimestre 4: Marketing Analytics | Introducción a Deep Learning | Finanzas Computacionales | Organización Industrial
a2 bimestre 5: Analytics y E-Commerce | Deep Learning | Series de Tiempo | Estudio de Casos de Análisis de Datos
= 23 | MAGISTER EN INNOVACION Y EMPRENDIMIENTO | maestria | {_UAI}magisteres-de-continuidad/mag%C3%ADster-en-innovacion-y-emprendimiento
a1 bimestre 1: Applied Corporate and Industry Analysis | Entrepreneurial Finance - Private Equity and VC
a1 bimestre 2: Estrategia Corporativa | Project Management
a1 bimestre 3: Design Thinking | Innovation Management | Startup Ecosystem and Entrepreneurship 101 | Contemporary Technology Tools and Trends | Entrepreneurial Leadership Skills
a1 bimestre 4: Prototyping Design and Tools | Marketing for Startup | Needs Finding and Concept Creation | Innovation Portfolio
a2 bimestre 5: Intellectual Property Law for New Businesses | Technology Development and Implementation | Lean Startup Evaluation | Digital Transformation
= 23 | MAGISTER EN COMUNICACION POLITICA Y ASUNTOS PUBLICOS | maestria | {_UAI}magisteres/magister-comunicacion-politica-asuntos-publicos
semestre 1: Teoría de la comunicación y opinión pública | Bases económicas | Ideologías aplicadas | Historia política de Chile | Economía política | Ética pública | Entorno político
semestre 2: Comunicación digital y audiencias | Encuestas y análisis | Poder y redes sociales | Decisiones y democracia | Asuntos públicos | Metodología y diseños de investigación política
semestre 3: Principios de la comunicación política y estratégica | Regulación y Lobby | Campañas políticas | Gestión de crisis | Stakeholders management y comunidades | Branding político | Storytelling | Taller de vocería | Data Mining
= 23 | MAGISTER EN DERECHO LABORAL Y SEGURIDAD SOCIAL | maestria | {_UAI}magisteres/magister-derecho-laboral-seguridad-social
a1: Taller de Integración | Nociones de Derecho Laboral Internacional | Fundamentos del Derecho del Trabajo | Nuevas Tendencias del Derecho del Trabajo | Elementos Críticos del Contrato de Trabajo Individual y Colectivo
a2: Seguridad Social | Procedimiento Laboral y Fiscalización
= 23 | MAGISTER EN DIRECCION Y GESTION TRIBUTARIA | maestria | {_UAI}magisteres/magister-direccion-gestion-tributaria
a1: Fiscalización y actuaciones del SII | Tribunales Tributarios Aduaneros y procedimientos | Análisis general del Impuesto a la Renta | RLI y determinación de capital propio | Tributación de empresas y sus dueños: Artículo 14 LIR | Tributación de las rentas de trabajo | Impuestos Terminales
a2: El Impuesto al Valor Agregado | Convenios Internacionales | Tributación Internacional Inbound | Tributación Internacional Outbound | Precios de Transferencia | Efectos tributarios de la reorganización empresarial | Taller de impuesto a la herencia | Clases Magistrales de Minería | Tributación del mercado de capitales | Nociones elementales de política tributaria | Infracciones y delitos tributarios | Taller de Inversión Extranjera
= 23 | MAGISTER EN ECONOMIA Y POLITICAS PUBLICAS | maestria | {_UAI}magisteres-de-continuidad/magister-economia-politicas-publicas
a1 bimestre 1: Introducción a las Políticas Públicas | Microeconomía Aplicada
a1 bimestre 2: Gestión e Implementación de Políticas Públicas | Microeconometría | Sociología Contemporánea
a1 bimestre 3: Desigualdad y Políticas Públicas | Ciencia de Datos para Políticas Públicas | Introducción a la Ciencia Política
a1 bimestre 4: Institucionalidad Macroeconómica | Evaluación de Impacto | Ética y Políticas Públicas
a2 bimestre 5: Economía Pública | Machine Learning | Historia Política Social
a2 bimestre 6: Desafíos Actuales: Cambio Climático, IA. Género | Economía Política
= 23 | MAGISTER EN ARTES LIBERALES | maestria | {_UAI}magisteres/magister-en-artes-liberales
semestre 1: Historia: Democracia, imperio y cristiandad | Literatura: El héroe como autoconciencia de la sociedad | Filosofía: Ética y política antiguas | Ciencia: El despertar de la racionalidad científica
semestre 2: Historia: Humanismo, racionalismo y revoluciones | Literatura: Tres autores decisivos | Filosofía: El giro moderno | Ciencia: El nuevo paradigma científico
semestre 3: Historia: Guerras mundiales, Guerra fría y el nuevo orden | Literatura: Surgimiento y transformaciones del sujeto moderno | Filosofía: Ideas claves del siglo XX | Ciencia: Líneas actuales del desarrollo científico
= 23 | MAGISTER EN CIBERSEGURIDAD | maestria | {_UAI}magisteres/magister-en-ciberseguridad
Diplomado en Hacking Ético: Criptografía y Blockchain | Privacidad de datos en la era digital | Seguridad de redes de datos | Seguridad de sistemas operativos y bases de datos | Seguridad de aplicaciones web y aplicaciones móviles | Seguridad de Cloud computing e Internet de las cosas (IoT) | Taller de Hacking ético
Diplomado en Gestión en Ciberseguridad: Aspectos estratégicos de la ciberseguridad | Aspectos legales de la ciberseguridad | Alineamiento estratégico y plan director de ciberseguridad | Gestión integral de riesgos y controles | Implementación y gestión de un programa de seguridad de la información | Implementación y gestión de un sistema de Cyber Defense | Respuesta ante incidentes y recuperación ante crisis | Gestión ágil y desarrollo seguro de software
Magíster en Ciberseguridad: Análisis forense de Ciberseguridad | Introducción al modelamiento predictivo para Ciberinteligencia | Liderazgo y comunicación efectiva
= 23 | MAGISTER EN CIENCIAS DE LA INGENIERIA | maestria | {_UAI}magisteres-de-continuidad/magister-en-ciencias-de-la-ingenieria
semestre 1: Seminario I | Ingeniería Avanzada I | Ingeniería Avanzada II | Taller de Investigación y Desarrollo
semestre 2: Seminario II | Taller de Investigación en Ingeniería | Visualización de datos y diseño de experimentos
= 23 | MAGISTER EN DATA SCIENCE | maestria | {_UAI}magisteres/magister-en-data-science
: Programación con Python | Gestión de Datos | Estadística para Ciencia de Datos | Visualización de Datos y Storytelling | Preprocesamiento y Análisis Exploratorio de Datos | Machine Learning I | Cloud Computing para Data Science
Magíster en Data Science: Machine Learning II | Generación de Valor para Negocio | Deep Learning | Modelos Predictivos para Series de Tiempo | Analítica Textual | Analítica Prescriptiva y Optimización | Taller de Casos Aplicados | Ética de los Datos
= 23 | MAGISTER EN DERECHO DE DAÑOS | maestria | {_UAI}magisteres/magister-en-derecho-de-danos
a1 parte 1: Introducción al derecho de daños | Problemas comunes en los regímenes de responsabilidad contractual y extracontractual | Daño y nuevos daños | Problemas actuales del daño moral
a1 parte 2: Defensas | Remedios | Regímenes especiales 1
a2 parte 1: Tendencias recientes en Derecho de Daños | Fronteras entre la responsabilidad contractual y extracontractual
a2 parte 2: Regímenes especiales 2 | Regímenes especiales 3 | Seminario de profundización
= 23 | MAGISTER EN DIRECCION DE PERSONAS Y ORGANIZACIONES | maestria | {_UAI}magisteres/magister-en-direccion-de-personas-y-organizaciones
a1 módulo 1: La empresa y su entorno económico, social y legal
a1 módulo 2: Trabajo y gestión en la era digital
a1 módulo 3: Atracción, integración y desarrollo de personas
a1 módulo 4: Gestión del desempeño y compensaciones
a2 módulo 5: Estrategia y gestión de empresa
a2 módulo 6: Fundamentos del comportamiento: persona y organización
a2 módulo 7: Diagnóstico y administración del cambio
a2 módulo 8: Liderazgo
= 23 | MAGISTER EN DIRECCION ESTRATEGICA DE COMUNICACIONES | maestria | {_UAI}magisteres/magister-en-direccion-estrategica-de-comunicaciones
período 1: Comunicación estratégica en tiempos complejos | Entorno social y comunicación | Historia política de Chile | Estrategia de negocio | Fundamentos de contabilidad y finanzas para la comunicación estratégica
período 2: Marketing estratégico | Análisis social y audiencias digitales | Estrategias Go to Market | Storytelling corporativo | Comunicación y estrategia digital
período 3: Gobierno corporativo y principios ASG | Plan integrado de comunicaciones | Estrategias de participación | Gestión de crisis
período 4: Liderazgo y transformación | Comunicación organizacional | Taller de habilidades directivas | Taller de personal branding
= 23 | MAGISTER EN DIRECCION FINANCIERA | maestria | {_UAI}magisteres/magister-en-direccion-financiera
a1: Taller de Integración | Contabilidad Financiera y Análisis de Estados Financieros | Gestión Financiera de la Necesidades Operativas de Fondos | Finanzas Corporativas | Administración de Instrumentos de Intermediación Financiera | Análisis Macroeconómico | Valuación y Análisis Accionario | Valuación y Análisis de Títulos de Renta Fija | Valuación de Forwards, Futuros y Swaps | Valuación de Opciones
a2: Mercado de Capitales | Finanzas Conductuales | Inversiones en Activos Alternativos | Administración de Carteras de Inversión | Estructura Societaria y Gobierno Corporativo | Monedas Digitales | Fusiones y Adquisiciones | Administración del Riesgo Financiero | Contabilidad de Cobertura | Negociación Financiera | Tributación y Empresa | Tópicos en Finanzas y Tecnología | Tópicos en Finanzas Sostenibilidad y Sociedad
= 23 | MAGISTER EN ECONOMIA | maestria | {_UAI}magisteres-de-continuidad/magister-en-economia
a1 bimestre 1: Análisis Real | Estadística Matemática
a1 bimestre 2: Teoría de Juegos | Optimización Dinámica
a1 bimestre 3: Teoría de las Decisiones Individuales | Crecimiento Económico | Microeconometría I
a1 bimestre 4: Mercados y Precios | Ciclo Económico y Políticas Macroeconómicas | Series Temporales
a2 bimestre 5: Información y Diseño de Mecanismos | Ciclo Económico y Restricciones Financieras en Economía Abierta
a2 bimestre 6: Teoría Asintótica
= 23 | MAGISTER EN TECNOLOGIAS Y GESTION DE ENERGIAS RENOVABLES | maestria | {_UAI}magisteres/magister-en-energias-renovables
: Economía de los mercados de energía | Política de Energía y Regulación | Introducción a la Energía Sostenible | Tecnologías de energías renovables | Redes de distribución eléctricas inteligentes | Modelos de negocio para energías renovables | Evaluación de proyectos de energías renovables | Project Management | Gestión Energética | Tendencias en Energías Renovables
= 23 | MAGISTER EN ESCRITURA CREATIVA | maestria | {_UAI}magisteres/magister-en-escritura-creativa
semestre 1: Crítica Literaria | Taller de Novela I | Taller de Cuento I
semestre 2: Narrativa audiovisual y lenguaje literario | Taller de Novela II | Taller de Cuento II
semestre 3: Escritura no ficción | Circuito editorial | Escritura, medios y tecnología | Crítica sociocultural, documentación e investigación para la escritura
= 23 | MAGISTER EN ESTRATEGIA Y GESTION | maestria | {_UAI}magisteres-de-continuidad/magister-en-estrategia-gestion
a1 bimestre 1: Strategic Management | Decision Theory and Risk Analysis I
a1 bimestre 2: Business Economics | Decision Theory and Risk Analysis II
a1 bimestre 3: The Science of People Management | Marketing for Managers | Financial Accounting | Global Economics
a1 bimestre 4: Leading Hi-Per Teams | Product - Branding and Pricing Management | Advanced Financial Statements Analysis | Corporate Strategy | Supply Chain Management
a2 bimestre 5: Leading Change and Organizational Transf | Global Business Management | Innovation Management | Corporate Governance
= 23 | MAGISTER EN FILOSOFIA CONTEMPORANEA | maestria | {_UAI}magisteres/magister-en-filosofia-contemporanea
semestre 1: Fenomenología | Hermenéutica | Filosofía analítica | Filosofía de la ciencia
semestre 2: Post- humanismo y Humanidades críticas | Feminismos y teoría de género | Estética | Filosofía de la técnica
semestre 3: Seminario de Investigación
= 23 | MAGISTER EN FILOSOFIA ECONOMIA Y POLITICA | maestria | {_UAI}magisteres/magister-en-filosofia-economia-y-politica
semestre 1: Argumentación política y económica | Historia del pensamiento político y económico | Filosofía política y sistemas económicos | Seminario de Investigación 1
semestre 2: Ética y sociedad | Aspectos filosóficos de la economía de mercado | Análisis económico de las instituciones jurídicas | Seminario de investigación 2
semestre 3: Análisis económico de la política | Filosofía y economía conductual | Sociedad y comunidad global
= 23 | MAGISTER EN FINANZAS | maestria | {_UAI}magisteres-de-continuidad/magister-en-finanzas
a1 bimestre 1: Fundamentos de Estrategia Financiera I | Fundamentos de Contabilidad Financiera I
a1 bimestre 2: Fundamentos de Estrategia Financiera II | Fundamentos de Contabilidad Financiera II
a1 bimestre 3: Etica en Finanzas | Renta Fija | Renta Variable | Derivados Financieros I
a1 bimestre 4: Finanzas Corporativas | Programación en Finanzas | Derivados Financieros II | Finanzas para la Sostenibilidad
a2 bimestre 5: Econometria Financiera | Valoración de Activos | Intermediación Financiera
a2 bimestre 6: Administración de Riesgo Financiero
= 23 | MAGISTER EN GESTION Y EMPRENDIMIENTO TECNOLOGICO | maestria | {_UAI}magisteres/magister-en-gestion-y-emprendimiento-tecnologico
a1: Diseño e innovación de prototipos | Estrategia competitiva | Gestión del cambio y liderazgo para la transformación | Gestión de activos intangibles | Gestión de innovación corporativa | Negociación | Transformación digital | Gestión de propiedad intelectual y contratos | Inteligencia Artificial y productividad | Prospectiva de innovación tecnológica | Narrativa de propuesta de valor | Tendencias tecnológicas | Evaluación y financiamiento de proyectos tecnológicos
a2: Modelos y plan de negocio | Economía de la innovación | Venture Capital y valorización de negocios tecnológicos | Emprendimiento tecnológico "Innovation Meetings" del Club de la Innovación | Marketing digital | Comercialización y transferencia tecnológica | Programa de emprendimiento global Babson College - Boston, USA
= 23 | MAGISTER EN HISTORIA ECONOMICA Y EMPRESARIAL | maestria | {_UAI}magisteres/magister-en-historia-economica-y-empresarial
semestre 1: Historia Económica Mundial | Indicadores de desarrollo económico | Historia del pensamiento económico | Historia Económica de Chile | Seminario Metodología de la Investigación I
semestre 2: Historia Económica de América Latina | Tópicos de Historia Financiera | Historia empresarial | Historia Social de Chile | Seminario Metodología de la Investigación II
semestre 3: Seminario de investigación
= 23 | MAGISTER EN HISTORIA | maestria | {_UAI}magisteres/magister-en-historia
semestre 1: Historia y Memoria | Seminario de investigación | Historia y memoria en el mundo Atlántico | Seminario de Teoría y Filosofía de la Historia | Seminario Monográfico de Historiografía
semestre 2: Escritura de la Historia | Seminario de investigación: Las fronteras del relato histórico en los siglos XX y XXI | Seminario Monográfico de Economía y Poder en la Historia | Seminario Monográfico de Historia Cultural y Religiosidad
semestre 3: Historia e Imágenes | Seminario de investigación: Imágenes, imaginario y creación histórica en Europa y América | Seminario Monográfico: El historiador y las imágenes
= 23 | MAGISTER EN INGENIERIA INDUSTRIAL E INVESTIGACION DE OPERACIONES | maestria | {_UAI}magisteres-de-continuidad/magister-en-ingenieria-industrial-e-investigacion-de-operaciones
semestre 1: Planificación y Programación de Operaciones | Optimización Lineal Avanzada | Análisis Predictivo
semestre 2: Logística | Simulación | Aprendizaje Automático
= 23 | MAGISTER EN INGENIERIA INDUSTRIAL | maestria | {_UAI}magisteres/magister-en-ingenieria-industrial
parte 1: Taller de habilidades relacionales I | Taller de habilidades relacionales II | Taller de habilidades relacionales III | Taller de habilidades relacionales IV | Estadísticas y análisis de datos | Modelamiento y optimización | Gestión de operaciones y logística | Transformación digital | Organización industrial | Gestión estratégica | Gestión organizacional | Comportamiento del consumidor y mercado
parte 2: Tendencias | Taller de innovación y emprendimiento tecnológico | Taller de diseño y prototipos | Sostenibilidad | Contabilidad y planificación financiera | Finanzas corporativas | Capital de riesgo | Formulación y evaluación de proyectos
= 23 | MAGISTER EN INTELIGENCIA ARTIFICIAL | maestria | {_UAI}magisteres/magister-en-inteligencia-artificial
a1: Introducción a la IA | Machine Learning I | Machine Learning II | Aprendizaje profundo - Deep Learning | Visión Artificial | Aprendizaje por refuerzo | Procesamiento de lenguaje natural
a2: GenAI y LLMs | Prompt Engineering y Sistemas Multiagentes | Diseño de sistemas y aplicaciones de IA | AI.Ops y Sistemas Cloud | Cómputo Cuántico y Biológico | Ética de la IA | Estrategia de productos y presupuestos
= 23 | MAGISTER EN LITIGACION Y FISCALIZACION TRIBUTARIA | maestria | {_UAI}magisteres/magister-en-litigacion-y-fiscalizacion-tributaria
a1: Taller de Habilidades Relacionales | Teoría Económica de Los Impuestos | Fiscalización Tributaria y Aduanera | Procedimientos Aduaneros | Contencioso Administrativo | Habilidades de Negociación | Litigación Civil Tributaria | Introducción al Derecho Penal Tributario | Litigación ante tribunales Superiores | Litigación y procedimientos especiales
a2: Fundamentos de Derecho Tributario para la Litigación | Derecho Procesal Tributario | Procedimientos de Impugnación Administrativa | Litigación de Controversias Fiscales Internacionales | Nuevas tendencias de la Litigación Fiscal
= 23 | MAGISTER EN MARKETING MANAGEMENT & STRATEGY | maestria | {_UAI}magisteres/magister-en-marketing-management-and-strategy
a1 bimestre 1: Marketing Avanzado I | Métodos Cualitativos Avanzados en Marketing
a1 bimestre 2: Marketing Avanzado II | Métodos Cuantitativos Avanzados en Marketing
a1 bimestre 3: Marketing Analytics | Comportamiento del Consumidor | Marketing Estratégico | Social Movements - Markets and Firms
a1 bimestre 4: Category Management | Customer Experience and Services | Brand Management | Integrated Marketing Communications | Digital and Social Media Marketing I
a2 bimestre 5: Marketing Metrics | Pricing
a2 bimestre 6: Data Science and Business Inteligence | Industrial Marketing | Consultoría en Marketing
= 23 | MAGISTER EN NEUROCIENCIA SOCIAL Y COGNITIVA | maestria | {_UAI}magisteres-de-continuidad/magister-en-neurociencia-social-y-cognitiva
semestre 1, bimestre 1: Neuropsicología: Evaluación de la patología Neuropsicológica | Escritura científica, desarrollo de proyectos y difusión de resultados
semestre 1, bimestre 2: Métodos Conductuales para NCC | Estadística: General Linear Models (GLM)
semestre 2, bimestre 1: Manejo y visualización de datos en R para Neurociencias cognitivas | Perspectivas bio-moleculares de la salud cerebral | Análisis de series de tiempo de datos neurales
semestre 2, bimestre 2: Decisiones Sociales en el Cerebro | Ciencias de la Computación para neurociencias cognitivas
semestre 3, bimestre 1: Tópicos actuales de la Neurociencia Social Cognitiva I | Análisis de Datos Neurocientíficos Avanzados
semestre 3, bimestre 2: Tópicos actuales de la Neurociencia Social Cognitiva II | Neurofenomenología
= 23 | MAGISTER EN PROJECT MANAGEMENT | maestria | {_UAI}magisteres/magister-en-project-management
: Taller de Habilidades Personales y Directivas | Ámbito de competencias de negocios y contextuales | Project Management I. Fundamentos para la gestión de proyectos | Project Management II. Complejidades emergentes en los proyectos | Project Management III. Tópicos de especialización para project managers | Taller de Fundamentos de Power BI | Taller de MS Project | Major Case y seminario de planificación de proyectos reales
Diplomado en Project Management Avanzado: Business Analysis para Gestores de Proyectos | Casos Lecciones Aprendidas y Seminario de Project Management | Integración Multidisciplinaria en proyectos | Six-Sigma | Scrum | Lean | Gestión de las Competencias del Equipo de Proyecto | Gestión de Proyectos BIM
= 23 | MAGISTER EN PSICOLOGIA POSITIVA APLICADA | maestria | {_UAI}magisteres/magister-en-psicologia-positiva-aplicada
a1: Historia y bases conceptuales de la psicología positiva | Fundamentos de neurociencia de la psicología positiva y bienestar | Investigación y evaluación en psicología positiva y bienestar | Intervenciones de psicología positiva y bienestar a lo largo del ciclo vital | Intervenciones de psicología positiva y bienestar en diferentes contextos | Psicología positiva contemporánea, avances y proyecciones | Taller de integración
a2: Fundamentos Epistemológicos de la Psicología Positiva | Bases Neurobiológicas y Modelos de Felicidad y Bienestar | Intervenciones en Psicología Positiva I | Intervenciones en Psicología Positiva II
= 23 | MAGISTER EN REGULACION | maestria | {_UAI}magisteres/magister-en-regulacion
a1: Microeconomía y Organización Industrial | Teoría de la Regulación | Derecho de la Regulación | Aspectos Institucionales y Jurídicos de la Regulación | Regulación Económica y Competencia | Libre Competencia | Economía y Política de Regulación | Regulación Sectorial I
a2: Regulación Comparada | Regulación Sectorial II
= 23 | MAGISTER EN TRASTORNOS ALIMENTARIOS Y DE LA INGESTION DE ALIMENTOS | maestria | {_UAI}magisteres/magister-en-trastornos-alimentarios-ingestion-alimentos
a1: Trastornos alimentarios y de la ingestión de alimentos: diagnóstico, identificación temprana y evaluación | Terapia Cognitivo Conductual para Trastornos Alimentarios (TCC – TCA) | Terapia Dialéctico Conductual (DBT) para Desregulación Emocional y Conductas Impulsivas | Modelos Maudsley (FBT) y MANTRA | Seminarios de Profundización
= 23 | MAGISTER EN DESARROLLO DE HABILIDADES DIRECTIVAS | maestria | {_UAI}magisteres/magister-habilidades-directivas
a1: Taller de Autoliderazgo | Taller de Habilidades Comunicacionales | Dirección Estratégica | Taller de Resiliencia Personal y Organizacional | Organizaciones Saludables y de Alto Rendimiento | Cultura y Clima en Equipos Intergeneracionales | Ética para la Sustentabilidad | Agilidad y Gestión de Proyectos
a2: Modelo de Habilidades Directivas | Evidence Based Management (EBM) | Taller de Comunicación Auténtica | Taller de Gestión Emocional | Taller de Gestión de Crisis y Comunicación Efectiva | Taller de Toma de Decisiones en Contextos de Incertidumbre | Taller de Gestión de Confianza y Seguridad Psicológica | Gestión Inclusiva del Talento | People Analytics | Taller de Flow
= 23 | MAGISTER EN HISTORIA DEL ARTE | maestria | {_UAI}magisteres/magister-historia-del-arte
: Historiografía de la Historia del Arte | Historiografía de la Historia del Arte Latinoamericano | Arte y Circulación | Imagen y Poder | Artificios de lo Visible | Arte, Mecenazgo y Coleccionismo | Seminario Metodológico
= 23 | MAGISTER EN MINDFULNESS RELACIONAL Y COMPASION | maestria | {_UAI}magisteres/magister-mindfulness-relacional-compasion
a1: Sí mismo relacional | Ámbito relacional | Ámbito social
a2: Intervenciones Basadas en Mindfulness y Compasión | Seminario de Investigación y Práctica
= 23 | MAGISTER IN MARKETING MANAGEMENT | maestria | {_UAI}magisteres/master-in-marketing-management
a1: Alignment | Insights | Mining | Value | Behaviour | Experience | Sustainability | Strategy
a2: Branding | Pricing | Digital | E-Commerce | Growth | Metrics | Content | Artificial Intelligence
= 23 | MASTER OF SCIENCE IN DATA SCIENCE | maestria | {_UAI}magisteres-de-continuidad/master-of-science-in-data-science
semestre 1: Técnicas estocásticas y estadísticas en Data Science | Tópicos en Data Management y Data Analytics
semestre 2: Álgebra lineal y optimización para data science | Métodos de aprendizaje de máquinas en data science
= 71 | DOCTORADO EN BIOTECNOLOGIA | doctorado | https://fqyb-doctorado-biotecnologia.usach.cl/sites/doctorado-biotecnologia/files/malla_doctorado_biotec_2024.pdf
semestre 1: Biología Celular y Molecular | Procesos Biológicos | Gestión de Proyectos Propiedad intelectual Bioética y Bioseguridad | Inglés
semestre 2: Seminario | Unidad de Investigación
= 71 | DOCTORADO EN CAMBIO GLOBAL Y MEDIOAMBIENTE | doctorado | https://dga.usach.cl/sites/dga/files/plan.de_.estudio.dcgma_.pdf
semestre 1: Fundamentos científicos avanzados sobre el cambio global | Herramientas de análisis y modelación medioambiental | Unidad de investigación I
semestre 2: Taller de escritura y comunicación científica | Unidad de investigación II
semestre 3: Regulación y ética medioambiental
= 71 | DOCTORADO EN CIENCIA CON MENCION EN MATEMATICA | doctorado | https://www.doctmat.dmcc.usach.cl/malla-curricular/
semestre 1: Álgebra I | Análisis I | Topología y Geometría I
semestre 2: Álgebra II | Análisis II | Topología y Geometría II
semestre 3: Seminario I | Seminario II
semestre 4: Seminario III
semestre 5: Seminario IV
= 71 | DOCTORADO EN CIENCIAS DE LA INGENIERIA, CON MENCION INFORMATICA | doctorado | https://informatica.usach.cl/wp-content/uploads/2025/09/Doctorado-Informa%CC%81tica-Usach-Plan-de-Estudios.pdf
semestre 1: Algoritmos Avanzados y Complejidad Computacional | Formación en Investigación | Seminario de Investigación I | Inglés I
semestre 2: Experimentación Computacional | Seminario de Investigación II | Inglés II
semestre 3: Inglés III
= 71 | DOCTORADO EN CIENCIAS DE LA INGENIERIA MENCION EN AUTOMATICA | doctorado | https://doctoradoautomatica.usach.cl/plan-de-estudios-2026-3/
semestre 1: Sistemas Lineales Avanzados | Control Automático Avanzado | Optimización Avanzada de Procesos
semestre 2: Metodología de la Investigación
= 71 | DOCTORADO EN CIENCIAS DE LA INGENIERIA, MENCION EN CIENCIA E INGENIERIA DE LOS MATERIALES | doctorado | https://metalurgia.usach.cl/wp-content/uploads/2026/08/Plan-de-Estudio_Doctorado3-scaled.png
semestre 1: Ingeniería de Materiales | Caracterización de Materiales | Metodología de la Investigación
= 71 | DOCTORADO EN CIENCIAS DE LA INGENIERIA, MENCION INGENIERIA INDUSTRIAL | doctorado | https://www.dcii.usach.cl/es/plan-de-estudio
semestre 1: Metodología de la Investigación | Gestión de Operaciones | Gestión de Organizaciones
semestre 2: Tópicos Avanzados de Gestión de Operaciones y Organizaciones
= 71 | DOCTORADO EN CIENCIAS DE LA INGENIERIA MENCION SISTEMAS DE ENERGIA SOSTENIBLES | doctorado | https://doctorado.energiasostenible.usach.cl/plan-de-estudios/
semestre 1: Fundamentos de Sistemas de Energía | Metodología de la Investigación y Escritura Científica
semestre 2: Modelamiento de Recursos de Energía Sostenibles | Técnicas de Innovación y Emprendimiento Tecnológico
semestre 3: Integración de Sistemas de Energía Sostenibles
= 71 | DOCTORADO EN HISTORIA | doctorado | https://historia.usach.cl/wp-content/uploads/2024/12/Malla-Doctorado-scaled.jpg
semestre 1: Escuelas y Debates Historiográficos Contemporáneos | Métodos y Técnicas de la Investigación Histórica
semestre 2: Temporalidad e Historicidad
semestre 3: Seminario Intensivo I
semestre 4: Seminario Intensivo II
= 71 | DOCTORADO EN MICROBIOLOGIA | doctorado | https://www.quimicaybiologia.usach.cl/sites/default/files/files/Malla%20Doctorado%20Microbiologia.pdf
semestre 1: Biología Molecular | Microbiología y Biotecnología Ambiental | Seminario I | Unidad de Investigación I
semestre 2: Virología Molecular | Seminario II | Unidad de Investigación II
semestre 3: Seminario III
= 71 | DOCTORADO EN NEUROCIENCIA | doctorado | https://fqyb-doctorado-neurociencia.usach.cl/sites/doctorado-neurociencia/files/resize/malla_doct_neuroc_2027-900x650.png
semestre 1: Bases celulares y moleculares de la Neurociencia | Unidad de investigación I | Métodos electrofisiológicos en Neurociencia
semestre 2: Bases sistémicas de la Neurociencia | Unidad de investigación II | Bioética en Neurociencia
semestre 3: Métodos computacionales en Neurociencia | Métodos celulares y moleculares en Neurociencia | Seminario bibliográfico
= 71 | MAGISTER EN CIENCIA DE DATOS APLICADO A LA GESTION PUBLICA Y PRIVADA | maestria | https://mcd.usach.cl/wp-content/uploads/2023/12/malla64.png
semestre 1: Machine Learning para la Gestión I | Econometría Aplicada I | Métodos y Herramientas Computacionales I
semestre 2: Machine Learning para la Gestión II | Econometría Aplicada II | Métodos y Herramientas Computacionales II
= 71 | MAGISTER EN CIENCIAS DE LA INGENIERIA, MENCION EN INGENIERIA ESTRUCTURAL | maestria | https://www.magisterestructuras.usach.cl/wp-content/uploads/2026/11/Plan-de-estudios-y-trayectoria-curricular.pdf
semestre 1: Elementos Finitos en Ingeniería Estructural | Mecánica No Lineal de Estructuras | Métodos Experimentales para Materiales y Estructuras | Metodología de la Investigación
semestre 2: Seminario de Investigación I | Inglés Técnico I
semestre 3: Seminario de Investigación II | Redacción Científica | Inglés Técnico II
= 71 | MAGISTER EN CIENCIAS DE LA INGENIERIA MENCION INGENIERIA ELECTRICA | maestria | https://magisterelectrica.usach.cl/plan-de-estudios/
Obligatoria: Sistemas Lineales Avanzados | Metodología de la Investigación | Técnicas de Innovación y Emprendimiento Tecnológico
= 71 | MAGISTER EN CIENCIAS DE LA INGENIERIA MENCION INGENIERIA INDUSTRIAL | maestria | https://mcii.usach.cl/sites/mcii/files/res.460_plandeestudiosmcii_170124.pdf
semestre 1: Metodología de la Investigación | Gestión de Operaciones | Gestión de Organizaciones
= 71 | MAGISTER EN CIENCIAS ECONOMICAS | maestria | https://magistereconomia.usach.cl/
semestre 1: Matemáticas para Economistas | Teoría Microeconómica I | Teoría Macroeconómica I | Teoría Econométrica I
semestre 2: Teoría Microeconómica II | Teoría Macroeconómica II | Teoría Econométrica II | Taller de Investigación
= 71 | MAGISTER EN CIENCIAS SOCIALES, MENCION ESTUDIOS DE LA SOCIEDAD CIVIL | maestria | https://idea.usach.cl/wp-content/uploads/2026/06/image-1-1.pdf
semestre 1: Teoría Política y Sociedad Civil | Teoría Sociológica | Metodología de investigación Cualitativa y Mixta | Taller Temático I
semestre 2: Acción Colectiva y Movimientos Sociales | Seminario de Especialización I | Metodología de investigación Cuantitativa | Taller Temático II
semestre 3: Seminario de Especialización II | Seminario de Especialización III | Taller Temático III
= 71 | MAGISTER EN ECONOMIA FINANCIERA | maestria | https://www.mef.usach.cl/index.php/es/
semestre 1: Economía Financiera | Economía Aplicada a los Mercados Financieros | Estadísticas para las Finanzas | Finanzas Corporativas
semestre 2: Tópicos de Economía Financiera | Finanzas Cuantitativas Aplicadas | Econometría Financiera
= 71 | MAGISTER EN EDUCACION MATEMATICA | maestria | https://www.mem.dmcc.usach.cl/malla-curricular/
semestre 1: Profundización en Números y Álgebra | Profundización en Geometría | Teorías y Nuevas Perspectivas en Educación Matemática
semestre 2: Profundización en Probabilidades y Estadística | Análisis Didáctico Matemático | Metodología de Innovación en Investigación en Educación Matemática
semestre 3: Profundización en Análisis Matemático
semestre 4: Entornos de Aprendizaje Matemático
= 71 | MAGISTER EN ESTUDIOS INTERNACIONALES | maestria | https://idea.usach.cl/wp-content/uploads/2026/06/image-3.pdf
semestre 1: Teoría de las Relaciones Internacionales | Especialización Regional I | Espacios y Culturas
semestre 2: Metodología de la Investigación I | Historia de las Relaciones Internacionales | Especialización Regional II | Derecho Internacional
semestre 3: Metodología de la Investigación II | Economía Internacional | Seguridad Internacional
semestre 4: Seminario Específico | Política Mundial
= 71 | MAGISTER EN FINANZAS | maestria | https://mafi.usach.cl/
semestre 1: Análisis del Entorno Económico y Financiero | Reporte y Análisis Financiero | Data Science Aplicado a las Finanzas
semestre 2: Finanzas Corporativas | Inversión en Activos Alternativos | Econometría Financiera | Gestión de Riesgos Financieros
semestre 3: Gestión de Inversiones | Machine Learning en Finanzas
semestre 4: Seminarios Internacionales y Talleres Prácticos
= 71 | MAGISTER EN GERENCIA Y POLITICAS PUBLICAS | maestria | https://www.mgpusach.cl/
semestre 1: Análisis de las Políticas Públicas | Marco Lógico para Programas Públicos | Finanzas Públicas | Procesos de Políticas Públicas
semestre 2: Comportamiento y Cambio Organizacional I | Comportamiento y Cambio Organizacional II | Métodos de Investigación
= 71 | MAGISTER EN HISTORIA | maestria | https://historia.usach.cl/wp-content/uploads/2024/12/Malla-magister.png
semestre 1: Debates Historiográficos | Especialización Chile / América I
semestre 2: Metodología de la Historia | Especialización Chile / América II
semestre 3: Especialización Chile / América III
= 71 | MAGISTER EN HISTORIA ECONOMICA | maestria | https://mhe.usach.cl/
semestre 1: Debates en Historia Económica Mundial | Enfoques y Métodos Cuantitativos en Historia Económica
semestre 2: Historia Económica de América Latina | Historia Empresarial
semestre 3: Historia Económica de Chile Moderno | Historia Económica y Social de la Agricultura Chilena
= 71 | MAGISTER EN INGENIERIA INFORMATICA | maestria | https://informatica.usach.cl/postgrado/magister-ingenieria-informatica/
semestre 1: Inteligencia Computacional | Optimización en Ingeniería
semestre 2: Computación de Alto Rendimiento | Metodologías de Investigación Aplicadas
semestre 3: Gestión I+D
= 71 | MAGISTER EN MEDIO AMBIENTE, MENCION INGENIERIA EN TRATAMIENTOS DE RESIDUOS | maestria | https://mma.ingenieria.usach.cl/sites/magister-medio-ambiente/files/plan_estudios_mma_itr_1.pdf
semestre 1: Ciencia e Ingeniería en Medio Ambiente | Remediación de Suelos | Calidad de Agua y Contaminación | Fenómenos de Transporte en Procesos de Tratamiento de Afluentes
semestre 2: Diseño y Gestión de Tratamiento de Control de Emisiones Gaseosas | Diseño y Gestión de Tratamiento de Residuos Industriales Líquidos (RILES) | Diseño, Gestión y Disposición de Lodos y Residuos Sólidos (RISES)
semestre 3: Gestión Ambiental de Residuos: Minimización, Prevención y Tecnologías Limpias | Evaluación de Proyectos de Descontaminación y Estudios del Impacto Ambiental | Tópicos Especiales de Medio Ambiente
= 71 | MAGISTER EN PSICOLOGIA EDUCACIONAL | maestria | https://psicologia.usach.cl/wp-content/uploads/2024/04/Plan-de-Estudios-Magister-en-Psicologia-Educacional.png
semestre 1: Discusiones contemporáneas en Psicología educacional | Políticas educativas, currículum y psicología | Co-laboratorio de prácticas situadas I: comprensión del contexto educativo
semestre 2: Enfoques teóricos-metodológicos de intervención psicosocial en contextos educativos | Tecnologías e Innovación psicosocial en contextos educativos | Co-laboratorio de prácticas situadas II: proyecto de intervención y/o innovación psicosocial en contextos educativos
semestre 3: Co-laboratorio de prácticas situadas III: Intervención y/o innovación psicosocial en contextos educativos
semestre 4: Co-laboratorio de prácticas situadas IV: Sistematización, evaluación y reporte
= 71 | MAGISTER EN QUIMICA | maestria | https://fqyb-magister-quimica.usach.cl/wp-content/uploads/2025/05/Malla_Mag_Qca_2027.jpg
semestre 1: Formación general I | Metodología de la Investigación | Seminario Bibliográfico | Inglés I
semestre 2: Formación general II | Inglés II
= 71 | MAGISTER EN SALUD PUBLICA | maestria | https://msp.usach.cl/sites/magister-salud/files/documentos/brochure_2026-2.pdf
semestre 1: Salud Pública y Salud Global | Enfoque de Derechos en Salud y Ética | Epidemiología Básica | Bioestadística
semestre 2: Sistemas y Servicios de Salud | Políticas Públicas en Salud y Territorio | Epidemiología Social
semestre 3: Salud Pública basada en evidencia | Ambiente y Salud | Salud de los Trabajadores | Economía de la Salud
semestre 4: Redes Integradas de Servicios de Salud Basadas en APS | Gestión de Instituciones de Salud | Gestión y Desarrollo de las Personas en Instituciones de Salud
= 90 | DOCTORADO EN BIOLOGIA MARINA | doctorado | https://www.postgradociencias.uach.cl/wp-content/uploads/2026/11/Brochure-Doctorado-en-Biologia-Marina.pdf
semestre 1: Biología marina avanzada
semestre 3: Unidad de investigación | Seminario bibliográfico
= 90 | DOCTORADO EN CIENCIA DE LOS ALIMENTOS | doctorado | https://postgradoagrarias.uach.cl/wp-content/uploads/2025/05/Malla_Doctorado-en-Ciencia-de-los-Alimentos-04-2025.pdf
Obligatoria: Tópicos avanzados en ciencia y tecnología de los alimentos | Análisis avanzado de alimentos | Diseños experimentales | Seminario bibliográfico | Unidad de Investigación
= 90 | DOCTORADO EN CIENCIAS AGRARIAS | doctorado | https://postgradoagrarias.uach.cl/wp-content/uploads/2025/10/A3-Reglamento-interno-DCA.pdf
semestre 1: Metodología de la investigación | Relación suelo-planta-animal
semestre 2: Estadística aplicada; métodos clásicos, geostadísticos y multivariados | Seminario
semestre 3: Unidad de investigación
= 90 | DOCTORADO EN CIENCIAS DE LA INGENIERIA | doctorado | https://ingenieria.uach.cl/wp-content/uploads/2026/09/Cursos-Electivos-y-Obligatorios-Doctorado-en-Ciencias-de-la-Ingenieria.pdf
semestre 1: Modelamiento avanzado en Ciencias de la Ingeniería | Seminario de Investigación I | Taller de Tópicos Especiales I
semestre 2: Seminario de Investigación II | Taller de Tópicos Especiales II | Idioma: Inglés
semestre 3: Seminario de Investigación III | Taller de Tópicos Especiales III
semestre 5: Unidad de Investigación
= 90 | DOCTORADO EN CIENCIAS HUMANAS MENCION DISCURSO Y CULTURA | doctorado | https://postgradohumanidades.uach.cl/wp-content/uploads/2026/11/RESOL-054-2026-Reglamento-Interno-DCH_Cohorte2027.pdf
semestre 1: Ciencias Humanas | Perspectivas sobre el Discurso
semestre 2: Discurso, Cultura y Sociedad | Seminario Teórico Metodológico
= 90 | DOCTORADO EN CIENCIAS MEDICAS | doctorado | https://medicina.uach.cl/doctorado-ciencias-medicas/
semestre 1: Biología Celular y Molecular en Biomedicina
semestre 2: Metodología de Investigación Clínica | Fisiopatología Integrativa
semestre 3: Unidad de Investigación
= 90 | DOCTORADO EN CIENCIAS MENCION BIOLOGIA CELULAR Y MOLECULAR | doctorado | https://www.postgradociencias.uach.cl/wp-content/uploads/2025/10/Doctorado-en-Ciencias-mencion-Biologia-Celular-y-Molecular.pdf
semestre 1: Biología molecular y celular avanzada
semestre 2: Seminarios Bibliográficos | Unidades de Investigación
= 90 | DOCTORADO EN CIENCIAS MENCION ECOLOGIA Y EVOLUCION | doctorado | https://www.postgradociencias.uach.cl/wp-content/uploads/2025/10/Doctorado-en-Ciencias-mencion-Ecologia-y-Evolucion.pdf
Obligatoria: Ecología y evolución | Seminario bibliográfico | Unidad de investigación
= 90 | DOCTORADO EN CIENCIAS VETERINARIAS | doctorado | https://veterinaria.uach.cl/wp-content/uploads/2024/01/plan-estudios-DCV.png
semestre 1: Diseño Experimental y Análisis de Datos | Seminario Bibliográfico | Idioma Inglés
semestre 2: Comunicación Científica | Formulación de Proyectos Científicos | Unidad de Investigación
= 90 | ESPECIALIZACION EN MEDICINA DE URGENCIA | especializacion | https://medicina.uach.cl/wp-content/uploads/2024/10/Plan-de-Estudios-Medicina-de-Urgencia.jpg
Obligatoria: Atención médica en servicios de urgencia hospitalaria I | Atención médica en servicios de urgencia hospitalaria II | Atención médica en servicios de urgencia hospitalaria III | Bases de anestesiología en medicina de urgencia | Urgencias traumatológicas | Cirugía menor de urgencia | Medicina prehospitalaria | Urgencias gineco obstétricas | Imagenología básica de urgencia | Atención paciente crítico I | Atención paciente crítico II | Urgencias cardiológicas | Urgencias neurológicas | Urgencias en Pediatría | UTI quirúrgica | Tópicos integradores en Medicina de Urgencia I | Tópicos integradores en Medicina de Urgencia II | Tópicos integradores en Medicina de Urgencia III | Bioética aplicada a la atención integral en salud | Investigación clínica y epidemiológica aplicada | Escritura y análisis de publicaciones científicas biomédicas | Escritura y comunicación científica
= 90 | MAGISTER EN ACUSTICA Y VIBRACIONES | maestria | https://ingenieria.uach.cl/postgrados/mav/
Obligatoria: Vibroacústica | Instrumentación en Acústica y Vibraciones | Métodos Matemáticos en Ingeniería | Seminario de Investigación e Innovación en Ingeniería
= 90 | MAGISTER EN ANTROPOLOGIA | maestria | https://postgradohumanidades.uach.cl/wp-content/uploads/2025/07/Mg.-Antropologia-scaled.webp
semestre 1: Teoría antropológica contemporánea I: Diversidades | Laboratorio Etnográfico I
semestre 2: Teoría antropológica contemporánea II: Ambiente y Territorio | Laboratorio Etnográfico II
= 90 | MAGISTER EN ATENCION A LA DIVERSIDAD EN CONTEXTOS EDUCATIVOS | maestria | https://madce.uach.cl/wp-content/uploads/2026/05/mallamadce.jpg
semestre 1: Bases Filosóficas, Políticas y Normativas de la Educación Inclusiva | Contextos Educativos - Contextos de Aprendizaje
semestre 2: Atención a la Diversidad dentro del Aula | Seminario de la Investigación
= 90 | MAGISTER EN CIENCIA DE LOS ALIMENTOS | maestria | https://postgradoagrarias.uach.cl/wp-content/uploads/2026/03/Plan-de-Estudios-MCA-2025.docx
semestre 1: Bioquímica Avanzada de Alimentos | Procesos y Tecnología Avanzada de Alimentos | Seminario bibliográfico
semestre 2: Inocuidad Alimentaria
= 90 | MAGISTER EN CIENCIAS DEL SUELO | maestria | https://postgradoagrarias.uach.cl/wp-content/uploads/2025/05/Plan_Estudios_MCS_Act_2025_2.pdf
semestre 1: Funciones del Sistema Suelo en Ecosistemas
semestre 2: Metodologías Cuantitativas y Numéricas en Suelos y Recursos Naturales
Obligatoria: Seminarios
= 90 | MAGISTER EN CIENCIAS MENCION MICROBIOLOGIA | maestria | https://www.postgradociencias.uach.cl/wp-content/uploads/2026/04/magister-en-ciencias-mencion-microbiologia.pdf
semestre 1: Bacteriología general | Micología general | Virología general
semestre 2: Tópicos experimentales en Microbiología
= 90 | MAGISTER EN CIENCIAS MENCION RECURSOS HIDRICOS | maestria | https://www.postgradociencias.uach.cl/wp-content/uploads/2026/08/Plan-de-estudios-Mg-Recursos-Hidricos-768x994.png
semestre 1: Hidrología avanzada | Planificación y gestión de los recursos hídricos
semestre 2: Limnología | Taller de método científico | Inglés
= 90 | MAGISTER EN COMUNICACION | maestria | https://postgradohumanidades.uach.cl/wp-content/uploads/2024/01/Mg.-Comunicacion-1.jpg
semestre 1: Semiótica de la Comunicación | Comunicación, Educación y Desarrollo | Teorías de la Comunicación
semestre 2: Estrategias de Investigación en Comunicación | Comunicación y Cultura
semestre 3: Seminario de proyectos de Investigación
= 90 | MAGISTER EN DERECHO PENAL Y PROCESAL PENAL | maestria | https://derecho.uach.cl/index.php/26-postgrado/4298-magisterderechopenalprocesalpenal2026.html
Módulo: Problemas fundamentales de la parte general del Derecho Penal | Delitos contra las personas y delitos sexuales | Problemas fundamentales del proceso penal | Derechos fundamentales en el proceso penal y sistema de impugnación de decisiones judiciales y administrativas | Delitos contemplados en leyes especiales | Nuevas reformas legales y cambios de jurisprudencia en materia penal | Nuevas reformas legales y cambios de jurisprudencia en materia procesal penal
= 90 | MAGISTER EN DESARROLLO RURAL | maestria | https://postgradoagrarias.uach.cl/wp-content/uploads/2021/04/MALLA-MDR.pdf
Obligatoria: Preparación y Evaluación de Proyectos de Desarrollo Rural | Actores y Cambio Social Rural | Métodos de Investigación Social | Gestión del Desarrollo Territorial Rural | Gobernanza para el Desarrollo Rural
= 90 | MAGISTER EN DISEÑO DE ENTORNOS SOSTENIBLES | maestria | https://arquitectura-artes.uach.cl/wp-content/uploads/2023/09/Plan-de-Estudios-MADE-UACh.jpg
semestre 1: Teoría y Diseño Contextual | Gestión del Diseño Ambiental
semestre 2: Diseño y Planificación Participativa | Seminario Metodológico
= 90 | MAGISTER EN EDUCACION MENCION POLITICA Y GESTION EDUCATIVAS | maestria | https://postgradohumanidades.uach.cl/wp-content/uploads/2024/03/Mg.-Educacion.jpg
semestre 1: Bases epistemológicas de los procesos de gestión en educación | Micro-macro política educativa | Introducción a la investigación en ciencias de la educación
semestre 2: Proyectos educativos y transformación cultural | Diseños de investigación en ciencias de la educación
semestre 3: Análisis e Interpretación de datos
= 90 | MAGISTER EN ELECTRICIDAD Y ELECTRONICA APLICADA | maestria | https://ingenieria.uach.cl/postgrados/me2a/
Obligatoria: Electricidad y Electrónica Aplicada | Herramientas Informáticas en Electricidad y Electrónica | Seminario de Investigación e Innovación en Ingeniería
= 90 | MAGISTER EN ESTUDIOS DEL PAISAJE | maestria | https://arquitectura-artes.uach.cl/wp-content/uploads/2026/10/DIPTICO_MEP_2026_2.pdf
semestre 1: Teoría del paisaje | Metodologías de análisis del paisaje | Taller de investigación y proyectos
semestre 2: Estética del paisaje | Taller experimental del Paisaje
= 90 | MAGISTER EN ESTUDIOS DEL PATRIMONIO | maestria | https://arquitectura-artes.uach.cl/wp-content/uploads/2026/01/MEPAT-UACh_Admision2026.pdf
semestre 1: Perspectivas críticas para el estudio del patrimonio | Dimensiones inmateriales del patrimonio | Seminario metodológico de investigación
semestre 2: Sistemas patrimoniales de las arquitecturas y los objetos | Patrimonios, comunidades y desarrollo territorial
= 90 | MAGISTER EN HISTORIA DEL TIEMPO PRESENTE | maestria | https://postgradohumanidades.uach.cl/wp-content/uploads/2025/03/RESOL-009-2025-Aprueba-Reglamento-Interno-Magister-en-Historia-del-Tiempo-Presente.pdf
Obligatoria: Historiografía actual | Sociedad latinoamericana | Teoría Social Contemporánea | Estado y mercado en el mundo global | Seminario I: Metodologías de investigación | Seminario II: Taller de investigación interdisciplinar | Seminario III: Elaboración monografía
= 90 | MAGISTER EN INCLUSION SOCIAL | maestria | https://medicina.uach.cl/magister-inclusion-social/
semestre 1: Investigación en Inclusión Social | Controversias paradigmáticas en Inclusión Social
semestre 2: Seminario de Investigación | Ámbitos de la Inclusión Social
= 90 | MAGISTER EN INFORMATICA | maestria | https://ingenieria.uach.cl/postgrados/min/
Obligatoria: Minería y aprendizaje con datos | Computación de alto rendimiento | Seminario de Investigación e Innovación en Ingeniería | Herramientas estadísticas para la investigación
= 90 | MAGISTER EN INGENIERIA MECANICA Y MATERIALES | maestria | https://ingenieria.uach.cl/postgrados/mimm/
Obligatoria: Ciencia e Ingeniería de los Materiales | Métodos numéricos en Ingeniería | Seminario de Investigación e Innovación en Ingeniería
= 90 | MAGISTER EN LITERATURA HISPANOAMERICANA CONTEMPORANEA | maestria | https://postgradohumanidades.uach.cl/wp-content/uploads/2026/03/Anexo-Resol-005-2026-Reglamento-Mag.-Literatura-Hispanoamericana-Contemporanea.pdf
semestre 1: Problemas fundamentales de literatura hispanoamericana contemporánea | Problemas actuales de teoría literaria
semestre 2: Seminario de investigación I
semestre 3: Seminario de investigación II
= 90 | MAGISTER EN MATEMATICAS | maestria | https://www.postgradociencias.uach.cl/wp-content/uploads/2026/07/Magister-en-Matematicas.pdf
semestre 1: Álgebra: introducción a anillos, módulos y sus categorías | Análisis
semestre 2: Geometría
= 90 | MAGISTER EN MEDIO AMBIENTE Y BIOSEGURIDAD EN ACUICULTURA | maestria | https://maba.uach.cl/plan-de-estudios/
Obligatoria: Bioseguridad en la Acuicultura | Sustentabilidad Ambiental en la Acuicultura | Políticas y Regulaciones aplicables a la Acuicultura: Tendencias, Realidades y Desafíos | Métodos cuantitativos aplicados a la Acuicultura | Estrategias para el desarrollo de la Acuicultura | Seminario de Magister
= 90 | MAGISTER EN NUTRICION ACUICOLA | maestria | https://mna.uach.cl/plan-de-estudios/
semestre 1: Fundamentos y herramientas en bioquímica, fisiología y biomarcadores en Nutrición | Fundamentos y herramientas en Tecnología de producción de alimentos formulados
semestre 2: Métodos cuantitativos aplicados a la acuicultura | Gestión de la alimentación para la sostenibilidad del cultivo de salmónidos | Seminario Tópicos de Nutrición Acuícola
semestre 3: Aplicación práctica en dietas acuícolas en planta extrusora | Bioensayo nutricional
= 90 | MAGISTER EN PALEONTOLOGIA | maestria | https://www.postgradociencias.uach.cl/wp-content/uploads/2026/04/Plan-Paleontologia.jpg
semestre 1: Bases Biológicas de la Macropaleontología | Bases Conceptuales de la Paleontología | Normas, leyes y procedimientos del Patrimonio Paleontológico
= 90 | MAGISTER EN PENSAMIENTO CONTEMPORANEO | maestria | https://postgradohumanidades.uach.cl/wp-content/uploads/2024/01/Mg.-Pensamiento-scaled.jpg
semestre 1: Corrientes actuales del pensamiento | Fenomenología, Hermenéutica y Posestructuralismo
semestre 2: Estética y teoría de las artes | Ética y política en el mundo contemporáneo
= 90 | MAGISTER EN PSICOLOGIA CLINICA DE ADULTOS: PERSPECTIVAS CRITICAS CONTEMPORANEAS | maestria | https://mapsi.spm.uach.cl/wp-content/uploads/2026/11/plan-de-Estudios-malla.pdf
semestre 1: Filosofía de la Clínica | Aspectos Técnicos de la Clínica I
semestre 2: Sociedad, Cultura y Subjetividad | Actualizaciones en Psicología Clínica | Aspectos Técnicos de la Clínica II | Supervisión de Casos Clínicos I
semestre 3: Contextos en Salud Mental: Problemas y Políticas Públicas | Seminario de Investigación Clínica | Supervisión de Casos Clínicos II
= 90 | MAGISTER EN QUIMICA APLICADA | maestria | https://www.postgradociencias.uach.cl/wp-content/uploads/2025/11/Quimica-Aplicada.pdf
semestre 1: Química aplicada a materiales | Química analítica y ambiental
semestre 2: Publicar/patentar resultados de investigación
= 90 | MAGISTER EN REGULACION Y LITIGACION PUBLICA | maestria | https://derecho.uach.cl/index.php/26-postgrado/4297-magisterregulacionlitigacionpublica2026.html
semestre 1: Derecho administrativo general | Derecho regulatorio | Cumplimiento regulatorio: Fiscalización y sanciones | Estatuto de la propiedad | Derechos humanos en la actividad empresarial
semestre 2: Litigación pública | Responsabilidad del Estado | Regulación urbanística | Institucionalidad ambiental | Nuevas tecnologías y derecho público
"""


def anio_y_periodo(termino: str) -> tuple:
    explicito = re.match(r"a(\d)\b ?(.*)", termino)
    if explicito:
        return int(explicito[1]), explicito[2]
    semestre = re.match(r"semestre (\d+)", termino)
    return ((int(semestre[1]) + 1) // 2 if semestre else ""), termino


def filas() -> list[tuple]:
    salida, cabeza = [], None
    for linea in MALLAS.strip().splitlines():
        if linea.startswith("= "):
            cabeza = [c.strip() for c in linea[2:].split(" | ")]
            continue
        termino, _, nombres = linea.partition(":")
        codigo, programa, nivel, url = cabeza
        salida += [("CHL", codigo, programa, nivel, *anio_y_periodo(termino.strip()), n.strip(), url) for n in nombres.split(" | ")]
    return salida


def main() -> None:
    todas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(todas)
    print(len(todas), "filas", len({f[1:3] for f in todas}), "programas")


if __name__ == "__main__":
    main()
