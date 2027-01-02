"""Chile: postgraduate plans of Universidad de Chile (SIES 70), copied by hand from the "Plan de estudios" tab of each
programme's page on uchile.cl/postgrados/<id>/<name>. Each page prints its plan its own way (a grid by semester or trimester,
a table of courses, a list): what goes in is the fixed courses of the plan. Left out: elective slots and the lists of
electives or courses to choose, levelling courses, thesis, AFE and every workshop or seminar of the thesis or of the AFE,
exams, internships and residencies, and generic slots ("Curso obligatorio de especialización I", "Curso Troncal").
A term is written "semestre N" (year N/2 rounded up), "aN <term>" when the page states the year, another term
(trimestre, bimestre) whose year the page does not state, or nothing when the page lists the courses without a term.

Read and left out (a later run should not try them again without news):
- plan printed only as an image: Genética, Sociología de la Modernización, Administración de Salud;
- empty tab: Microbiología, Neurociencias, Marketing, Terapia Ocupacional, MBA, Gestión de Personas, Finanzas,
  Ingeniería Química (mag.), doct. Astronomía; plan on another site: doct. Ciencias Médicas (medicina.uchile.cl);
- plan described without its courses, or a personal plan: doct. Ciencias Biomédicas, Farmacología (mag.), Parasitología,
  Educación en Ciencias de la Salud, Intervención del Patrimonio, Salud Mental y Psiquiatría Comunitaria, doct. Ing.
  Mecánica, Criminología (12 obligatorios sin nombrar), Tributación, Hábitat Residencial, Meteorología, doct. Salud Pública,
  Salud Pública, Bioestadística, Ciencias Biológicas, Ingeniería de Negocios con TI, Gestión y Dirección de Empresas,
  doct. Ing. Química, doct. Ing. Eléctrica, doct. Territorio, doct. Latinoamericanos, doct. Literatura, Derecho (todos:
  solo créditos), Arquitectura, Geografía, Urbanismo, Información Financiera-Contable, Economía;
- three fixed courses or fewer, the rest electives or chosen from a list: Matemáticas Aplicadas, Física (mag.),
  Estructural/Sísmica/Geotécnica, Ciencias Agropecuarias (por área), Antropología Sociocultural (seminarios a elegir),
  Gestión Territorial de RR.NN., Fonoaudiología, Ciencias Odontológicas (mag.), Investigación en Educación, Indagación e
  Innovación, Agroecología, Suelos y Aguas, Psicología Educacional, Tecnologías de la Información, Ciencias Químicas, Química
  (por área), Geología (mag. y doct.), Computación, Eléctrica, Recursos Hídricos (3 y uno a elegir), Ciencias Farmacéuticas
  (mag. 3, doct. 2), Gestión de Operaciones, doct. Minas, doct. Biotecnología Molecular, doct. Modelación Matemática,
  doct. Farmacología, doct. Microbiología, doct. Ecología, doct. Acuicultura, Ciencias Matemáticas, Historia, Astronomía
  (dos de cuatro a elegir), Estudios Latinoamericanos (dos seminarios troncales), doct. Ing. Civil (lista referencial);
- generic names only: Artes Mediales ("Taller A", "Laborarorio A"; créditos del 2.º semestre no cuadran), Artes Visuales,
  Teoría e Historia del Arte ("Seminario de línea A");
- Literatura: áreas de las que se eligen cursos; Lingüística: la base tiene dos menciones y la página un solo plan;
- not in the base: doct. Trabajo Social, Hidrogeología.
Names left out for a misprint on the page: "Tomas en Fluidodinámica" (doct. Fluidodinámica) and "Epidemiología de las
enfermedades crónicas: principiosy métodos" (Nutrición Humana). Gobierno y Gerencia Pública prints "II trimestre" twice in
its first year: the second is written trimestre 3 (the third block of courses, between II and IV).

Usage: python -m rumbo_scraper.paises.mallas_uchile_posgrado_a_mano OUT.tsv"""
import csv
import re
import sys

from rumbo_scraper.paises import planes

_U = "https://uchile.cl/postgrados/"

# "= programme | level | page", then "term: subject | subject"
MALLAS = f"""
= DOCTORADO EN CIENCIAS ODONTOLOGICAS | doctorado | {_U}106876/doctorado-ciencias-odontologicas
semestre 1: Biología celular, Molecular y Genética avanzada aplicadas al sistema Estomatognático | Bases metodológicas y ética de la investigación científica | Unidad de investigación I
semestre 2: Microbiología e inmunología avanzada del sistema Estomatognático | Patología Estomatológica | Unidad de investigación II
= DOCTORADO EN ADMINISTRACION DE NEGOCIOS | doctorado | {_U}112780/administracion-de-negocios
: Negocios | Métodos Estadísticos | Microeconomía | Métodos de Investigación en Negocios | Medición y Encuestas | Econometría | Métodos Multivariados | Métodos de Enseñanza en Negocios
= MAGISTER EN INTERPRETACION MUSICAL | maestria | {_U}122779/interpretacion-musical
semestre 1: Seminario de Interpretación Musical I | Seminario de Música de Cámara I | Análisis musical avanzado I | Cronología histórica de los estilos musicales I
semestre 2: Seminario de Interpretación Musical II | Seminario de Música de Cámara II | Análisis musical avanzado II | Cronología histórica de los estilos musicales II
semestre 3: Seminario de Interpretación Musical III | Seminario de Música de Cámara III
= MAGISTER EN TRABAJO SOCIAL | maestria | {_U}142796/trabajo-social
semestre 1: Debates y Tendencias Contemporáneas en Trabajo Social | Teoría Social y Política Contemporánea | Metodología Avanzada de Investigación Social I
semestre 2: Epistemología y Trabajo Social | Análisis Comparado de Políticas Públicas | Metodología Avanzada de Investigación Social II
= MAGISTER EN GESTION EDUCACIONAL | maestria | {_U}142867/gestion-educacional
semestre 1: Gestión Curricular | Gestión de Recursos | Políticas Educativas
semestre 2: Gestión y Liderazgo educativo | Seminario taller investigación aplicada al ejercicio profesional | Taller habilidades de desarrollo socioemocionales
semestre 3: Gestión de la convivencia escolar
= MAGISTER EN DESARROLLO Y COOPERACION INTERNACIONAL | maestria | {_U}149193/desarrollo-y-cooperacion-internacional
trimestre 1: Teorías del Desarrollo I | Cooperación Internacional para el Desarrollo I | Organismos Internacionales | Políticas Públicas
trimestre 2: Teorías del Desarrollo II | Cooperación Internacional para el Desarrollo II | Diseño y Metodología de la Investigación I | Política Exterior
trimestre 3: Economía Política del Desarrollo | Sistema Global de Cooperación | Desarrollo y Cooperación en América Latina | Diseño y Metodología de la Investigación II | Negociación Internacional
trimestre 4: Tópicos del Desarrollo | Gestión y Evaluación de Proyectos I | Diseño y Metodología de la Investigación III
trimestre 5: Gestión y Evaluación de Proyectos II
= MAGISTER EN ENOLOGIA Y VITIVINICULTURA | maestria | {_U}166980/enologia-y-vitivinicultura
: Química Enológica | Vinificación | Fisiología de la vid de interés enológico | Innovación y emprendimiento en la industria enológica
= MAGISTER EN INNOVACION Y EMPRENDIMIENTO EN CIENCIA Y TECNOLOGIA | maestria | {_U}172711/innovacion-y-emprendimiento-en-ciencia-y-tecnologia
: Seminario de innovación y emprendimiento científico-tecnológico (I) | Seminario de innovación y emprendimiento científico-tecnológico (II) | Seminario de innovación y emprendimiento científico-tecnológico (III) | Estrategia para la innovación y el emprendimiento de base tecnológica | Formulación y gestión de proyectos de innovación y emprendimiento tecnológicos | Financiamiento y sustentabilidad económica de los proyectos | Dimensión social de la innovación y el emprendimiento | Apropiabilidad y gestión de la innovación
= MAGISTER EN CIENCIA DE DATOS | maestria | {_U}176028/ciencia-de-datos
: Estadística: Teoría y Aplicaciones | Minería de Datos | Bases de Datos | Aprendizaje de Máquinas | Proyecto de Ciencia de Datos | Laboratorio de Programación Científica para Ciencia de Datos
= MAGISTER EN GESTION Y DESARROLLO REGIONAL Y LOCAL | maestria | {_U}177325/gestion-y-desarrollo-regional-y-local
a1 trimestre 1: Introducción a las Políticas Públicas | Introducción a la Gestión Pública | Marco Normativo
a1 trimestre 2: Finanzas sub nacionales | Economía Regional y Local
a1 trimestre 3: Análisis Cuantitativo I | Desarrollo Regional y Local
a1 trimestre 4: Análisis Cuantitativo II | Descentralización y Desarrollo
a2 trimestre 5: Evaluación de Proyectos | Planificación Regional y Local
a2 trimestre 6: Gestión de Servicios Locales
a2 trimestre 7: Gestión Ambiental
= MAGISTER EN ESTUDIOS INTERDISCIPLINARIOS EN INFANCIAS | maestria | {_U}179150/estudios-interdisciplinarios-en-infancias
semestre 1: Las infancias en las Ciencias Sociales y Humanidades | Derechos de la Niñez y Sistemas de Protección Universal
semestre 2: Infancias: Sujetos, Vínculos e Instituciones | Innovaciones en Políticas Públicas y Programas de Infancia
= DOCTORADO EN EDUCACION | doctorado | {_U}183330/educacion
semestre 1: Teoría y Ética de la Investigación en Educación | Metodología Cualitativa de Investigación en Educación | Unidad Tutorial
semestre 2: Metodología Cuantitativa de Investigación en Educación
= MAGISTER EN SISTEMAS DE INFORMACION E INTELIGENCIA DE NEGOCIOS | maestria | {_U}183745/sistemas-de-informacion-e-inteligencia-de-negocios
bimestre 1: Arquitectura integral de sistemas | Modelos de negocios y planificación estratégica
bimestre 2: Ciencias de las decisiones | Inteligencia de negocios y gestión del conocimiento
bimestre 3: Gestión de portafolio de proyectos de Sistemas y Tecnologías de Información | Innovación y vigilancia tecnológica | Datos masivos y Minería de datos
bimestre 4: Gestión de procesos y operaciones
= MAGISTER EN ALIMENTACION Y NUTRICION INFANTO-JUVENIL | maestria | {_U}192460/alimentacion-y-nutricion-infanto-juvenil
: Bases Biológicas, Psicológicas y Socioculturales de la Alimentación y nutrición | Introducción a la Epistemología | Metodología de la Investigación | Herramientas Cuantitativas para la Investigación | Epidemiología | Salud Pública | Herramientas Cualitativas para la Investigación | Evaluación Biológica, Psicológica y Sociocultural de la Alimentación y Nutrición | Seminarios Integradores de Bases biológicas, Psicológicas y Socioculturales de la Alimentación y Nutrición | Seminarios de Salud Pública Basados en Problemas
= MAGISTER EN GESTION TERRITORIAL DEL RIESGO DE DESASTRES | maestria | {_U}207885/gestion-territorial-del-riesgo-de-desastres
semestre 1: Teoría del Riesgo. Componentes y Paradigmas | Factores Desencadenantes y Latentes del Riesgo: Amenazas Socio-Naturales, Biológicas y Antrópicas | Territorio, Vulnerabilidad, Exposición y Resiliencia
semestre 2: Gobernanza y Gestión del Riesgo | Percepción Social del Riesgo y Comunicación de Riesgo
= MAGISTER EN ESTUDIOS SOBRE ASIA | maestria | {_U}208730/estudios-sobre-asia
trimestre 1: Teorías Relaciones Internacionales | Historia de las Relaciones Internacionales | Fundamentos de la Economía | Metodología de Investigación I
trimestre 2: Relaciones Internacionales en Asia | Historia de Asia I | Regímenes y Sistemas Políticos en Asia | Economía Internacional | Metodología de Investigación II
trimestre 3: Seguridad y Defensa en Asia | Historia de Asia II | Economía de Asia | Seminario Negociaciones | Metodología de Investigación III
trimestre 4: Escuelas de Pensamiento Político de Asia | Cultura en Asia | Tecnología e Innovación en Asia | Gestión y Evaluación de Proyectos | Metodología de Investigación IV
trimestre 5: Gestión de Negocios con Asia
= MAGISTER EN ANALITICA DE NEGOCIOS | maestria | {_U}209117/analitica-de-negocios
: Métodos Estadísticos y Probabilidades | Administración de Base de Datos | Taller de Aplicaciones en R/Python | Introducción a la Analítica de Negocios y Datos Masivos | Métodos Experimentales y Analítica de Datos | Ética y Privacidad en el Manejo de Datos | Aprendizaje de Máquinas | TI para la Gestión y Toma de Decisiones | Toma de Decisiones Basadas en Datos | Casos Aplicados en Analítica de Datos | Estrategia de Negocios y Analítica de Datos
= DOCTORADO EN ESTUDIOS INTERNACIONALES | doctorado | {_U}217031/estudios-internacionales
semestre 1: Teorías Contemporáneas Estudios Internacionales | Métodos Cualitativos en Estudios Internacionales | Diseño de Investigación I
semestre 2: Métodos Cuantitativos en Estudios Internacionales | Diseño de Investigación II
= MAGISTER EN ENVEJECIMIENTO Y CALIDAD DE VIDA | maestria | {_U}21906/envejecimiento-y-calidad-de-vida
: Bioestadística | Epidemiología Geriátrica | Biología del envejecimiento | Calidad de vida en el adulto mayor | Bioética
= MAGISTER EN EDUCACION CON MENCION EN CURRICULO Y COMUNIDAD EDUCATIVA | maestria | {_U}22026/educacion-mencion-curriculo-y-comunidad-educativa
: Teoría Socio antropológica y Bases Epistemológicas | Teoría del Currículo | Comunidad Educativa | Capacidades de Desarrollo Local | Metodología Cualitativa | Metodología Cuantitativa y Estadística
= DOCTORADO EN CREACION ARTISTICA | doctorado | {_U}229576/creacion-artistica
semestre 1: Taller I | Seminario Teórico I
semestre 2: Taller II | Seminario Teórico II
semestre 3: Taller III | Seminario Teórico III
semestre 4: Taller IV
= DOCTORADO EN ENVEJECIMIENTO | doctorado | {_U}236195/envejecimiento
: Tópicos avanzados en envejecimiento y calidad de vida de personas mayores I | Tópicos avanzados en envejecimiento y calidad de vida de personas mayores II | Metodología de la investigación del envejecimiento y calidad de vida | Bioética y buenas prácticas en investigación | Bioestadística | Unidad de investigación | Seminario I | Seminario II | Seminario III
= MAGISTER EN ESTUDIOS DE GENERO Y CULTURA CON MENCION EN CIENCIAS SOCIALES | maestria | {_U}35544/estudios-de-genero-y-cultura-mencion-ciencias-sociales
semestre 1: Introducción a los Estudio de Género y Ciencias Sociales | Género y Modelos de Desarrollo y Planificación para las Políticas Públicas
semestre 2: Construcción Simbólica del género: hacia una teoría del género en América Latina
semestre 3: Fundamentos Teóricos de los estudios de Género
= MAGISTER EN PSICOLOGIA CLINICA DE ADULTOS | maestria | {_U}40703/psicologia-clinica-de-adultos
semestre 1: Fundamentos de la Práctica Clínica I | Módulo de Supervisión Clínica I | Metodología e Intervención Clínica I
semestre 2: Fundamentos de la Práctica Clínica II | Teoría y Prácticas Clínicas Avanzadas | Módulo de Supervisión Clínica II | Unidad Tutorial de Indagación Clínica I
semestre 3: Dimensiones Socioculturales en las prácticas clínicas y la Salud Mental | Módulo de Supervisión Clínica III | Metodología e Intervención Clínica II | Unidad Tutorial de Indagación Clínica II
semestre 4: Módulo de Supervisión Clínica IV | Unidad Tutorial de Indagación Clínica III
= MAGISTER EN GESTION CULTURAL | maestria | {_U}44173/gestion-cultural
semestre 1: Antropología cultural y patrimonios | Artes, sociedad e industrias creativas | Gestión en administración y finanzas
semestre 2: Gestión y producción cultural | Taller de proyectos
= DOCTORADO EN PSICOTERAPIA | doctorado | {_U}44230/psicoterapia
semestre 1: Métodos cuantitativos en la investigación de resultados | Práctica en investigación I | Aportes de la investigación a la psicoterapia | Seminario de profundización teórica I
semestre 2: Métodos cualitativos para la investigación de procesos y resultados terapéuticos | Práctica en investigación II | Seminario de profundización teórica II
semestre 3: Coloquio Doctoral I | Aspectos transculturales de la psicología, psiquiatría y psicoterapia
semestre 4: Coloquio Doctoral II
semestre 5: Coloquio Doctoral III
semestre 6: Coloquio Doctoral IV
semestre 7: Coloquio Doctoral V
semestre 8: Coloquio Doctoral VI
= MAGISTER EN ANALISIS SISTEMICO APLICADO A LA SOCIEDAD | maestria | {_U}48815/analisis-sistemico-aplicado-a-la-sociedad
semestre 1: Sistemas Socioculturales y Complejidad | Teoría de la Cultura | Metodologías de Investigación I
semestre 2: Metodologías de Investigación II | Cambio Social, Modernidad y Sociedad Mundial | Marginación y Exclusión Social
semestre 3: Análisis y Cambio Organizacional | Intervención Social y Políticas Públicas
= MAGISTER EN ARTES CON MENCION EN COMPOSICION MUSICAL | maestria | {_U}5345/artes-mencion-composicion-musical
semestre 1: Seminario análisis musical comparado | Taller de práctica Musical I
semestre 2: Seminario música en Chile y América | Taller de práctica Musical II
= MAGISTER EN MINERIA | maestria | {_U}5524/mineria
semestre 1: Trabajo Dirigido en Minería | Fundamentos de la Ingeniería de Minas | Minería, Medio Ambiente y Comunidades | Análisis de datos en Sistemas y Procesos Mineros
semestre 2: Taller de Liderazgo en el Negocio Minero | Emprendimiento e Innovación en Minería
= MAGISTER EN ECONOMIA APLICADA | maestria | {_U}5531/economia-aplicada
semestre 1: Microeconomía I | Macroeconomía I | Econometría
semestre 3: Taller de Economía Aplicada
= MAGISTER EN CIENCIAS DE LA INGENIERIA MENCION TRANSPORTE | maestria | {_U}5544/ciencias-de-la-ingenieria-mencion-transporte
: Teoría de Flujos Vehiculares | Redes de Transporte | Economía de Transporte | Demanda de Transporte
= MAGISTER EN CIENCIAS DE LA INGENIERIA MENCION MECANICA | maestria | {_U}5534/ciencias-de-la-ingenieria-mencion-mecanica
: Mecánica de Medios continuos | Transferencia de Calor y Masa | Comportamiento Mecánico de los Materiales | Métodos Matemáticos en Ingeniería | Métodos numéricos en sistemas Mecánicos
= MAGISTER EN GESTION Y POLITICAS PUBLICAS | maestria | {_U}5575/gestion-y-politicas-publicas
: Gestión Pública | Economía y Políticas Públicas | Métodos Cuantitativos | Etica y Gobierno | Análisis Político y Gobernabilidad | Rol del Estado Aspectos Sociopolíticos | Rol del Estado Aspectos Económicos | Evaluación de Proyectos
= MAGISTER EN PSICOLOGIA CON MENCION EN PSICOLOGIA COMUNITARIA | maestria | {_U}5678/psicologia-mencion-psicologia-comunitaria
semestre 1: Fundamentos en comunidad y Praxis | Investigación I
semestre 2: Diseño y evaluación de programas y proyectos sociales desde una perspectiva comunitaria | Estrategias de acción desde un enfoque comunitario | Investigación II
= MAGISTER EN PSICOLOGIA MENCION PSICOLOGIA CLINICA INFANTO JUVENIL | maestria | {_U}5683/psicologia-mencion-psicologia-clinica-infanto-juvenil
semestre 1: Teorías del Desarrollo Humano | Metodologías de la Investigación Aplicada I | Teoría Clínica | Habilidades Clínicas | Módulo de Supervisión Clínica I
semestre 2: Psicopatología Infanto-Juvenil | Metodologías de la Investigación Aplicada II | Intervenciones Clínicas | Profundización en la Práctica Clínica | Módulo de Supervisión Clínica II
semestre 3: Consideraciones Sociopolíticas para la Intervención en Infancia y Adolescencia | Módulo de Supervisión Clínica III
semestre 4: Módulo de Supervisión Clínica IV
= MAGISTER EN CIENCIAS ANIMALES Y VETERINARIAS | maestria | {_U}5708/ciencias-animales-y-veterinarias
: Biología de sistemas | Diseño de experimentos y fundamentos de análisis de datos | Formulación y evaluación de proyectos de innovación | Metodología de la investigación
= MAGISTER EN CINE DOCUMENTAL | maestria | {_U}61702/cine-documental
semestre 1: Taller de Creación Documental | Sonido/Fotografía | Historia y Estilos del Documental
semestre 2: Taller de Desarrollo de Proyectos | Montaje Documental | Imagen y Construcción de Realidad
semestre 3: Taller de Realización de Obra I | Producción Documental
semestre 4: Taller de Realización de Obra II | Postproducción
= MAGISTER EN GESTION Y PLANIFICACION AMBIENTAL | maestria | {_U}62305/gestion-y-planificacion-ambiental
semestre 1: Sistemas socio-ecológicos | Contaminación y degradación ambiental
semestre 2: Análisis jurídico e institucional | Gestión y planificación ambiental
= DOCTORADO EN CIENCIAS MENCION MATEMATICAS | doctorado | {_U}6266/ciencias-mencion-matematicas
semestre 1: Álgebra I | Análisis I
semestre 2: Álgebra II | Análisis II
= MAGISTER EN ESTUDIOS COGNITIVOS | maestria | {_U}6271/estudios-cognitivos
: Ciencias Cognitivas y Filosofía | Ciencias Cognitivas y Lingüística | Ciencias Cognitivas, Psicología y Neurociencia | Ciencias Cognitivas e Inteligencia Artificial
= DOCTORADO EN CIENCIAS DE LA INGENIERIA MENCION FLUIDO DINAMICA | doctorado | {_U}6306/ciencias-de-la-ingenieria-mencion-fluidodinamica
: Mecánica de Medios Continuos | Métodos Computacionales en Fluidodinámica | Métodos Experimentales en Fluidodinámica | Proyecto de investigación en Fluidodinámica
= DOCTORADO EN PSICOLOGIA | doctorado | {_U}6324/psicologia
semestre 1: Tendencias y debates contemporáneos en investigación psicológica | Metodologías cualitativas de investigación en Psicología I | Metodologías cuantitativas de investigación en Psicología I | Tutoría I. Campo y problema de investigación | Seminario de línea I
semestre 2: Revisiones de literatura y metaanálisis | Tutoría II. Revisión de literatura | Unidad de Investigación I | Seminario de línea II
semestre 3: Estrategias de comunicación del conocimiento | Unidad de Investigación II | Seminario de línea III
semestre 4: Unidad de Investigación III | Seminario de línea IV
semestre 5: Seminario de línea V
semestre 6: Seminario de línea VI
semestre 7: Seminario de línea VII
semestre 8: Seminario de línea VIII
= MAGISTER EN GOBIERNO Y GERENCIA PUBLICA | maestria | {_U}6325/gobierno-y-gerencia-publica
a1 trimestre 1: Introducción a las Políticas Públicas | Introducción a las técnicas de Argumentación | Introducción a la Economía | Introducción a la Gestión Pública
a1 trimestre 2: Economía del Sector Público | Políticas Públicas | Herramientas de Análisis Cuantitativo I
a1 trimestre 3: Gestión Estratégica del Sector Público | Presupuesto y Finanzas Públicas | Herramientas de Análisis Cuantitativo II
a1 trimestre 4: Innovación en la Gestión Pública | Desarrollo de Habilidades Directivas
a2 trimestre 1: Desafíos del Desarrollo Latinoamericano | Diseño y Evaluación de Proyectos | Planificación estratégica y gestión de procesos | Gobierno Abierto | Gestión de Riesgos
a2 trimestre 2: Pobreza y Política Social | Gestión de Organizaciones y Recursos Humanos | Comunicación estratégica | Herramientas de análisis cuantitativo para la gestión
= MAGISTER EN COMUNICACION SOCIAL | maestria | {_U}6329/comunicacion-social
semestre 1: Debates contemporáneos en comunicación social y digital | Enfoques interdisciplinarios de investigación
semestre 2: Comunicación pública y cambio social
semestre 3: Políticas, identidad y cultura
= MAGISTER EN NUTRICION Y ALIMENTOS MENCION NUTRICION HUMANA | maestria | {_U}6330/nutricion-y-alimentos-mencion-nutricion-humana
: Bioestadística | Necesidades nutricionales | Enfermedades crónicas asociadas a la nutrición | Absorción y metabolismo de nutrientes | Unidad de investigación | Programa de seminarios en nutrición humana
= MAGISTER EN NUTRICION Y ALIMENTOS MENCION ALIMENTOS SALUDABLES | maestria | {_U}6333/nutricion-y-alimentos-mencion-alimentos-saludables
: Bioestadística | Bases Bioquímicas y Fisiológicas de la Nutrición | Aplicaciones Tecnológicas en el Análisis y Aseguramiento de la Inocuidad de los Alimentos | Inocuidad Biológica de los Alimentos, Microbiología de los Alimentos, Prerrequisitos, HACCP | Toxicología Nutricional y de Alimentos | Unidad de Investigación
= MAGISTER EN NUTRICION Y ALIMENTOS MENCION PROMOCION DE LA SALUD Y PREVENCION DE ENFERMEDADES CRONICAS ASOCIADAS A LA NUTRICION | maestria | {_U}9324/nutricion-y-alimentos-mencion-promocion-de-la-salud
: Bioestadística | Epidemiología de las Enfermedades Crónicas: Principios y Métodos | Necesidades Nutricionales | Enfermedades Crónicas Asociadas a la Nutrición | Comunicación y Educación en Nutrición | Planificación Local y Políticas Públicas | Formulación y Evaluación de Programas de Promoción de la Salud y Enfermedades Crónicas | Metabolismo de Nutrientes | Evaluación del Estado Nutricional | Promoción de la Salud | Salud Pública
= DOCTORADO EN CIENCIAS CON MENCION EN FISICA | doctorado | {_U}6343/ciencias-mencion-en-fisica
: Mecánica Clásica | Electrodinámica | Mecánica Cuántica II | Mecánica Estadística
= DOCTORADO EN CIENCIAS SILVOAGROPECUARIAS Y VETERINARIAS | doctorado | {_U}6344/ciencias-silvoagropecuarias-y-veterinarias
semestre 1: Inglés | Problemas Silvoagropecuarios y veterinarios: Una mirada Integradora | Bioestadística | Seminario I
semestre 2: Seminario II
: Unidad de Investigación
= DOCTORADO EN FILOSOFIA CON MENCION EN FILOSOFIA | doctorado | {_U}6352/filosofia-mencion-en-filosofia
: Filosofía | Filosofía y estética | Seminario de Filosofía I | Seminario de Filosofía II | Seminario de Filosofía III
= DOCTORADO EN FILOSOFIA CON MENCION EN ESTETICA Y TEORIA DEL ARTE | doctorado | {_U}6355/filosofia-mencion-estetica-y-teoria-del-arte
semestre 1: Seminario de Filosofía y Estética | Seminario de Mención I
semestre 2: Seminario de Mención II | Seminario de mención III
= MAGISTER EN ESTRATEGIA INTERNACIONAL Y POLITICA COMERCIAL | maestria | {_U}72728/estrategia-internacional-y-politica-comercial
trimestre 1: Economía política | Instrumentos jurídicos de las relaciones económicas internacionales | Métodos cuantitativos I
trimestre 2: Principios de Economía Internacional | Regionalismo | Métodos Cuantitativos II
trimestre 3: Sistema Multilateral de Comercio | Gestión de negocios internacionales | Análisis de riesgo
trimestre 4: Regímenes preferenciales de comercio | Gestión y evaluación de proyectos | Estrategia Internacional
trimestre 5: Regímenes para el tratamiento de disputas comerciales y de inversión | Simulación de negociaciones comerciales
= MAGISTER EN ESTUDIOS DE GENERO Y CULTURA CON MENCION EN HUMANIDADES | maestria | {_U}7671/estudios-de-genero-y-cultura-mencion-en-humanidades
semestre 1: Seminario teórico I | Metodologías y epistemologías feministas para la investigación
semestre 2: Seminario teórico II
semestre 3: Taller de escritura académica
= MAGISTER EN COMUNICACION POLITICA | maestria | {_U}9321/comunicacion-politica
semestre 1: Comunicación y Espacio Público | Sociología Política
semestre 2: Discurso Político y Comunicación | Filosofía Política
semestre 3: Psicología Política
semestre 4: Comunicación Política | Taller Modelos y Campañas
= MAGISTER EN ARQUEOLOGIA | maestria | {_U}93979/arqueologia
semestre 1: Teoría Arqueológica General | Problemas en Arqueología General
semestre 2: Metodología Arqueológica General | Patrimonio y Arqueología General
= MAGISTER EN AREAS SILVESTRES Y CONSERVACION DE LA NATURALEZA | maestria | {_U}12367/areas-silvestres-y-conservacion-de-la-naturaleza
: Biología y Ecología de la Conservación | Conservación de Flora y Vegetación | Visión Cultural de la Naturaleza | Conservación y Estudio de Poblaciones Animales | Políticas acerca de Biodiversidad, Vida Silvestre y Áreas Protegidas | Gestión y Manejo de Áreas Silvestres
= MAGISTER EN CIENCIAS DEL MOVIMIENTO HUMANO | maestria | {_U}233904/ciencias-del-movimiento
: Ciencias del Movimiento Humano | Metodologías Cuantitativas de Investigación en Salud | Metodologías Cualitativas de Investigación en Salud | Bioética de la Investigación | Unidad de Investigación
= MAGISTER EN BIOETICA | maestria | {_U}48137/bioetica
: Conceptos fundamentales de Ética I | Conceptos fundamentales de Ética II | Fundamentos de Bioética I | Fundamentos de Bioética II | Bioética Clínica I | Bioética Clínica II | Metodología de la Investigación en Salud y Ética de la Investigación I | Ética de la Investigación II | Unidad de Investigación I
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
        programa, nivel, url = cabeza
        salida += [("CHL", "70", programa, nivel, *anio_y_periodo(termino.strip()), n.strip(), url) for n in nombres.split(" | ")]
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
