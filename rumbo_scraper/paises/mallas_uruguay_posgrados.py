"""Uruguay: postgraduate plans of the Universidad de la Empresa, CLAEH, the Universidad de Montevideo and Ciencias Sociales
(Universidad de la República), copied by hand from each programme's own page (same block format as `mallas_uruguay_copiadas`). A page that does not say the year of its
units leaves it empty. From the Universidad de Montevideo, only the units each page calls compulsory: the elective ones
are chosen. Slots ("Optativa I", "Créditos Opcionales II") are not subjects.

Usage: python -m rumbo_scraper.paises.mallas_uruguay_posgrados OUT.tsv"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_uruguay_copiadas import materias

UDE, CLAEH, UM = "universidad-de-la-empresa-ude", "universidad-claeh", "universidad-de-montevideo"
UDELAR = "universidad-de-la-republica"
_UDE = "https://ude.edu.uy/"
_FCS = "https://cienciassociales.edu.uy/"
_FCEA = "https://fcea.udelar.edu.uy/"
_FENF = "https://www.fenf.edu.uy/wp-content/uploads/2025/03/Plan-Maestrias-Programa-"
_FHCE = "https://fhce.edu.uy/wp-content/uploads/"
_ODON = "https://odon.edu.uy/sitio/wp-content/uploads/"
_GRAM = ("Fundamentos de gramática|Sintaxis I|Sintaxis II|Morfología|Fonética y fonología|Historia de la lengua|"
         "El español rioplatense en el contexto hispánico: diacronía y sincronía|Enseñanza de la gramática|"
         "Gramática y actividades lingüísticas")
_LE_LING = ("Adquisición de lenguas extranjeras: teorías e implicaciones didácticas|Sociolingüística del Uruguay|"
            "Análisis lingüístico de la Lengua Extranjera|Análisis del discurso y prácticas discursivas en Lengua Extranjera|"
            "Aprendizaje reflexivo de una lengua no próxima")
_LE_DID = ("Perspectivas actuales en didáctica de las lenguas|Investigación en enseñanza y aprendizaje de lenguas extranjeras|"
           "Enseñanza y aprendizaje de lenguas extranjeras en entornos virtuales")
_MKT = ("Introducción al Marketing|Comportamiento del Consumidor|Investigación del Mercado|Taller de Estadística|Comunicaciones|"
        "Planificación del Producto|Distribución y Precios|Marketing Estratégico|Marketing Internacional|Taller de Marketing")
_TS = (_FCS + "wp-content/uploads/2025/02/"
       "MAESTRIA-EN-TRABAJO-SOCIAL-y-ESPECIALIZACION-EN-FUNDAMENTOS-DEL-TRABAJO-SOCIAL-1.pdf")
_CLAEH = "https://universidad.claeh.edu.uy/"
_UM = "https://www.um.edu.uy/facultad-de-derecho/oferta-academica/master/"
_MATEMATICA = _CLAEH + "educacion/2025/11/14/especializacion-en-ensenanza-de-la-matematica-para-nivel-inicial-y-primaria/"
_MEDIA = _CLAEH + "educacion/2023/02/20/docencia-de-la-educacion-media/"

MATEMATICA = ("", "fase de especialización", None,
              "Aritmética y su enseñanza|Aspectos epistemológicos, psicológicos y didácticos de la enseñanza|Geometría y su enseñanza|"
              "Entornos virtuales de aprendizaje|Lectura y escritura en matemática|Estrategias de enseñanza situada y evaluación|"
              "Generalización como objeto de enseñanza")
MEDIA = ("", "fase de especialización", None,
         "Educabilidad y contexto escolar|Educar en la diversidad|Educación Imaginativa|"
         "Lenguaje oral y escrito en los proceso de enseñar y de aprender|Enseñanza para la comprensión|"
         "Estrategias y recursos para la enseñanza|Epistemología|Grupos, instituciones y clima escolar|"
         "Teorías del currículum y de la evaluación|Elaboración del trabajo final y Coloquio de cierre")

# (institution, programme, level, address, [(year or "", period, credits or hours declared or None, units)])
PLANES = [
    (UDE, "Maestría en Ciencias Criminológico - Forenses", "maestria",
     _UDE + "facultad-de-ciencias-juridicas/maestria-en-ciencias-criminologico-forenses/", [
         (1, "semestre 1", None, "Instituciones del Campo Penal (practicas y discursos)|Etapa Precientífica y comienzos de la Criminología|"
                                 "Criminología|Derecho Penal|Derecho Procesal Penal|Metodología de la Investigación"),
         (1, "semestre 2", None, "Metodología de la Investigación – Elaboración de las Producciones escritas|"
                                 "Análisis de los Sistemas Penitenciarios|Clínica Forense de Familias|"
                                 "Problemas actuales en Psicología y Psicopatología Forense|Jóvenes en conflicto con la Ley Penal|"
                                 "Violencia Familiar"),
         (2, "semestre 3", None, "Victimología- La víctima y el Conflicto Penal|Violencia de Genero|Criminalística|"
                                 "Psiquiatría Forense y Medicina Legal|Control Social Informal y Medios de Comunicación"),
         (2, "semestre 4", None, "Psicopatología de los Procesos Tóxicos y Traumáticos|Delito y Transgresión|Elaboración de Tesis")]),
    (UDE, "Maestría en Derecho de las Relaciones Internacionales y la Integración en América Latina", "maestria",
     _UDE + "facultad-de-ciencias-juridicas/maestria-en-derecho-de-las-relaciones-internacionales-y-de-la-integracion-en-america-latina/", [
         ("", "", None, "Derecho Internacional Publico|Derecho Internacional Privado|Derecho Constitucional Comparado|"
                        "Derecho de la Integración|Derecho y Sociedad en America Latina|Derecho Ambiental|"
                        "Estado y Sociedad en America Latina|Historia de America Latina|Filosofía del Derecho|"
                        "Metodología y Didáctica de la Educación Superior|Metodología de la Investigación en Derecho|Taller de Investigación|"
                        "Teoría de las Relaciones Internacionales|Política Internacional y Bolivarismo|Procesos de Integración|"
                        "Negociación y Solución de Controversias|Panamericanismo y Sistema Interamericano|"
                        "Comercio Exterior en America Latina|Globalización y America Latina|Políticas públicas y Mercosur|"
                        "Derecho del Mercosur|Seminario Permanente de Tesis")]),
    (UDE, "Maestría en Dirección y Administración de Empresas", "maestria",
     _UDE + "facultades-de-ciencias-empresariales/maestria-en-direccion-y-administracion-de-empresas/", [  # hours
         (1, "", 180, "Taller de Escritura Científica y Publicación 15|Análisis del Entorno Económico 15|Contabilidad Gerencial y Costos 24|"
                      "Gestión del Talento y Comportamiento Organizacional 18|Marketing Estratégico 24|"
                      "Business Analytics y Ciencia de Datos para la Gestión 24|Toma de Decisiones y Ciencias del Comportamiento 21|"
                      "Liderazgo y Habilidades Directivas de Alto Impacto 21|+18"),
         (2, "", 192, "Finanzas Corporativas Avanzadas 24|Estrategia Empresarial y Competitiva 24|Ética Empresarial y Sostenibilidad 18|"
                      "Innovación, Tecnología y Transformación Digital 21|Diseño y Evaluación de Modelos de Negocio 21|"
                      "Gestión de Emprendimientos e Intraemprendimientos 21|"
                      "Dirección de Operaciones, Logística y Supply Chain Management 24|"
                      "Capstone: Proyecto Integrador de Gestión Estratégica 21|+18")]),
    (UDE, "Maestría en Marketing y Dirección Comercial", "maestria",
     _UDE + "facultades-de-ciencias-empresariales/maestria-en-marketing-y-direccion-comercial/", [
         (1, "semestre 1", None, "Comportamiento del consumidor y su entorno|Estrategia de Ventas|Costos para la Gestión|"
                                 "Gerencia de Marketing|Métodos Estadísticos|Análisis del Entorno"),
         (1, "semestre 2", None, "Política de Distribución y Logística|Política de Productos y Precios|Marketing Digital y E-Commerce|"
                                 "Planificación y Estrategia Competitiva|Plan de Marketing|Proyectos de Inversión"),
         (2, "semestre 3", None, "Investigación de Mercados|Política de Publicidad|Taller de Liderazgo y Ética Empresarial|"
                                 "Marketing Estratégico"),
         (2, "semestre 4", None, "Marketing Internacional|Taller de Negociación|Seminario de Management|Taller de Trabajo de Titulación")]),
    (UDE, "Maestría en Gestión Ambiental", "maestria", _UDE + "facultades-de-ciencias-empresariales/maestria-en-gestion-ambiental/", [
        ("", "", None, "Introducción a la Problemática Ambiental|Ecotoxicología|Legislación y políticas ambientales|"
                       "Ordenamiento ambiental del territorio|Evaluación de Impacto Ambiental I|"
                       "Monitoreo y laboratorio de Análisis Ambiental|Sistemas de Gestión y Certificación Ambiental|Ecología del paisaje|"
                       "Evaluación de Impacto Ambiental II|Geofísica aplicada a estudios de contaminación|"
                       "Tecnologías e Ingeniería Ambiental|Gestión Ambiental del sector agropecuario|"
                       "Aspectos ambientales de la matriz energética|Gestión ambiental de playas e Ingeniería Costera")]),
    (UDE, "Maestría en Educación", "maestria", _UDE + "facultad-de-ciencias-de-la-educacion/maestria-en-educacion/", [
        ("", "", None, "Fundamentos de la Educación|Didácticas y Teorías del Aprendizaje|Políticas y Sistema Educativo en el Siglo XXI|"
                       "Actores Sociales y el Contexto Educativo|Currículum y Evaluación|"
                       "Gestión de Centros Educativos y Formación de Formadores|Seminario I – Culturas, Saberes y Prácticas en Debate|"
                       "Seminario II – Nuevas Tecnologías, Innovación Educativa|"
                       "Seminario III – Educación y Trabajo. La Construcción de Futuro|Introducción a la Investigación Educativa|"
                       "Escritura Académica|Taller de Investigación I|Taller de Investigación II|Seminario Permanente de Tesis|"
                       "Semillero de Producción Académica")]),
    (UDE, "Maestría en Salud Pública", "maestria", _UDE + "facultad-de-ciencias-de-la-salud/maestria-en-salud-publica/", [
        ("", "", None, "Evolución histórica del concepto de Salud|Salud, Sociedad y Política en América Latina|"
                       "Introducción a los determinantes de Salud|Introducción a la investigación Científica|Estadística I|"
                       "Seminario-Taller “Inequidades en Salud en América Latina y sus determinantes sociales”|"
                       "Introducción a la Epidemiología: Intervenciones Epidemiológicas|Investigación Epidemiológica|"
                       "Medidas de Control Epidemiológico sobre Comunidades|"
                       "Método Epidemiológico: Diseños Estadísticos y Fuente de Datos|Epidemiología, Salud y Gestión|"
                       "Estadísticas en Políticas Públicas y Sociales (SPSS)|"
                       "Seminario-taller Organización Formal de la Epidemiología: Organismos Internacionales|"
                       "Políticas de Salud. Estrategias de atención en salud|Políticas públicas y desigualdades en salud|"
                       "Gestión Estratégica y Planeamiento|Logística en apoyo a las decisiones en Salud|"
                       "Estadística II diseño y análisis de datos|Comunicación y ética en el manejo de la evidencia empírica|"
                       "Sostenibilidad y salud internacional|Epistemología en investigación de salud|"
                       "Investigación en Servicios de Salud|Seminario de Proyecto Final y Tesis|"
                       "Taller de Investigación: progresión de Proyecto Final")]),
    (CLAEH, "Especialización en Enseñanza de la Matemática para Nivel Inicial y Primaria", "especializacion", _MATEMATICA, [MATEMATICA]),
    (CLAEH, "Maestría en Enseñanza de la Matemática para nivel Inicial y Primaria", "maestria", _MATEMATICA, [
        MATEMATICA,
        ("", "fase de maestría", None, "Epistemología|Metodología I - Fundamentos de la investigación educativa|"
                                       "Metodología II - Diseños metodológicos cuantitativos y cualitativos|"
                                       "Metodología III - Técnicas de recolección y análisis de datos|"
                                       "Seminario de elaboración del proyecto de tesis|Elaboración y defensa de la tesis de maestría")]),
    (CLAEH, "Especialización en Docencia de la Educación Media", "especializacion", _MEDIA, [MEDIA]),
    (CLAEH, "Maestría en Docencia de la Educación Media", "maestria", _MEDIA, [
        MEDIA,
        ("", "fase de maestría", None, "Metodología I. Fundamentos de la investigación educativa|"
                                       "Metodología II. Diseño metodológico cuantitativo, cualitativo y mixto|"
                                       "Metodología III. Técnicas de recolección y análisis de datos|"
                                       "Seminario de elaboración del proyecto de tesis|Elaboración y Defensa de la Tesis de Maestría")]),
    (CLAEH, "Maestría en Tecnología Educativa", "maestria", _CLAEH + "educacion/2023/02/20/especializacion-y-maestria-en-tecnologia-educativa/", [
        ("", "fase de especialización", None, "Tecnología, cambio sociocultural, y educación|Ciencia, tecnología y sociedad|"
                                              "Comunicación y tecnología, enfoque histórico|Seminario cognición y tecnología|"
                                              "Mediación pedagógica con TIC|Redes de aprendizaje|Aulas y TIC|"
                                              "Diseño de entornos virtuales de aprendizaje|Tecnologías para el trabajo colaborativo|"
                                              "Diseño de proyectos con base TIC|Memoria de especialización"),
        ("", "fase de maestría", None, "Prácticas educativas y TIC|Epistemología|"
                                       "Diseño, metodología y técnicas de relevamiento y análisis en la investigación social|"
                                       "Taller de proyectos de tesis|Elaboración y defensa de la tesis de maestría")]),
    (CLAEH, "Maestría en Didácticas de la Educación Básica", "maestria",
     _CLAEH + "educacion/2025/11/14/especializacion-y-maestria-en-didactica-de-la-educacion-basica/", [
         ("", "fase de especialización", None, "Escuela, sociedad y TIC, mirada organizacional de la escuela, educabilidad y contexto escolar, "
                                               "sujetos y aprendizajes|Enseñar en la diversidad|Curriculum por contenidos y competencias|"
                                               "Evaluación de aprendizajes|Enseñar en y para la virtualidad|"
                                               "Seminario Modelos de Enseñanza|Didáctica de la lengua|Didáctica de la matemática|"
                                               "Didáctica de las ciencias sociales|Didáctica de las ciencias naturales|"
                                               "Didáctica de educación artística"),
         ("", "fase de maestría", None, "Epistemología|Metodología I, Fundamentos de la Investigación Educativa|"
                                        "Metodología II, Diseños metodológicos cuantitativos y cualitativos|Investigación en el aula|"
                                        "Metodología III, Técnicas de recolección y análisis de datos|"
                                        "Seminario de elaboración del proyecto de tesis|Elaboración y defensa de la tesis de maestría")]),
    (CLAEH, "Maestría en Política y Gestión de la Educación", "maestria", _CLAEH + "educacion/2023/11/08/politica-y-gestion-de-la-educacion/", [
        ("", "", None, "Diseño, planificación y gestión en políticas públicas|Teoría de las organizaciones|Políticas sociales y educación|"
                       "Análisis sociopolítico de la educación en el Uruguay|Calidad, evaluación y acreditación de la educación|"
                       "Planeamiento y gestión de la educación|Política y sistemas educativos|"
                       "La educación y su relación con los ámbitos de ejercicio laboral|"
                       "La educación en el marco de los procesos de integración regional")]),
    (CLAEH, "Maestría en Derecho Contractual – Modalidad Virtual", "maestria",
     _CLAEH + "derecho/2022/04/26/maestria-en-derecho-contractual-en-linea/", [
         ("", "", None, "Introducción al aprendizaje virtual|Teoría general del contrato|Evolución del principio de autonomía privada|"
                        "Derecho del consumo y de la competencia|Contratos y nuevas tecnologías digitales|"
                        "Teoría general de la responsabilidad contractual|Metodología de la investigación|"
                        "Contratos de adquisición de empresas|Responsabilidades contractuales especiales|Contratación administrativa|"
                        "Financiamiento y garantías")]),
    (CLAEH, "Maestría en Derechos Humanos – Modalidad Virtual", "maestria", _CLAEH + "derecho/2022/12/09/maestria-en-derechos-humanos-2/", [
        ("", "", None, "Taller introducción al aprendizaje virtual|Teoría y práctica de los derechos humanos|"
                       "Sistema interamericano de protección de los derechos humanos|Igualdad y no discriminación|"
                       "Sistema universal de protección de los derechos humanos|Taller de investigación y tesis|"
                       "Derechos económicos sociales y culturales|Europa y los sistemas de protección de los derechos humanos|"
                       "Violencia institucional|Medio ambiente y derechos humanos")]),
    (CLAEH, "Maestría en Desarrollo Local y Regional – Modalidad Virtual", "maestria",
     _CLAEH + "desarrollolocal/2020/11/06/maestria-en-desarrollo-local-y-regional/", [
         ("", "módulo 1", None, "Introducción al desarrollo local y la descentralización|"
                                "Tendencias del desarrollo local y gobernanza en América Latina y el Caribe|"
                                "Capacidades para el desarrollo local"),
         ("", "módulo 2", None, "Políticas públicas para el desarrollo local|Políticas sociales territoriales|"
                                "La construcción de la institucionalidad para el desarrollo local"),
         ("", "módulo 3", None, "El enfoque del desarrollo local: sistemas productivos locales y cadenas de valor territorial|"
                                "Turismo y desarrollo local|Seminario: Políticas locales de empleo|"
                                "Comunicación estratégica para el desarrollo"),
         ("", "módulo 4", None, "Metodologías de análisis de la realidad local|El enfoque de proyectos aplicados al desarrollo local|"
                                "La internacionalización de los territorios para el desarrollo local sostenible"),
         ("", "módulo 5", None, "Perspectiva de género: políticas, experiencias|Desarrollo sostenible y desarrollo local|"
                                "Desarrollo urbano y hábitat|Derechos humanos y desarrollo local"),
         ("", "módulo 6", None, "Taller de investigación y tesis")]),
    (CLAEH, "Postgrado en Gestión de Servicios de Salud Especialización en Gestión de Servicios de Salud", "especializacion",
     _CLAEH + "salud/wp-content/uploads/sites/8/2020/10/Dossier_GestionServSalud-2025.pdf", [
         ("", "", None, "Demografía|Situación de Salud en Uruguay|Sector Salud en el Uruguay|Estadística Descriptiva|"
                        "Estadística Inferencial|Epidemiología|Gasto y Financiamiento del Sector Salud|Análisis Organizacional|"
                        "Gestión del Talento|Tendencias del Mundo del Trabajo|Administración de Recursos Humanos|"
                        "Investigación de Mercado|Introducción a la Gestión Clínica|Administración|Transformación Digital|"
                        "Estados Contables y Costos|Elaboración y Formulación de Proyectos|Marco Normativo Sanitario en el Uruguay|"
                        "Control de Costos|Economía de la Salud|Sistemas de Salud")]),
    (CLAEH, "Doctorado en Enseñanza", "doctorado", _CLAEH + "educacion/2023/11/28/doctorado-en-ensenanza/", [
        ("", "", None, "La enseñanza desde la pedagogía crítica|La enseñanza desde una postura onto y epistemológica|"
                       "La enseñanza como objeto de estudio|Talleres de tesis I, II y III|Conversatorios I, II y III")]),
    (CLAEH, "Especialización en Dirección Estratégica del Deporte", "especializacion", _CLAEH + "cultura/plandeestudioseded/", [
        ("", "asignaturas", None, "Dirección política y estratégica|Planeamiento estratégico, monitoreo y evaluación|"
                                  "Gestión financiera y proyectos de inversión|El deporte en el desarrollo local y las políticas públicas|"
                                  "Comunicación, branding y marketing|Derecho y deporte|Gestión de conflictos en el deporte|"
                                  "Gestión humana y liderazgo|Gestión de la educación física y deportes en centros educativos"),
        ("", "seminarios", None, "Gestión de género en la dirección del deporte|"
                                 "Gestión y tendencias de las instalaciones y equipamientos deportivos|Gestión de crisis en las organizaciones|"
                                 "Gestión de las nuevas tecnologías aplicadas al deporte|"
                                 "Desarrollo de redes y relacionamiento con stakeholders|Debates contemporáneos y deporte")]),
    (CLAEH, "Especialización en Historia del Arte y Patrimonio (Modalidad Semipresencial)", "especializacion",
     _CLAEH + "cultura/tee-plan-de-estudio-2/", [
         ("", "", None, "Arte uruguayo en clave regional|El arte y el mundo del arte hoy|Cultura uruguaya en el último medio siglo|"
                        "Patrimonio cultural y museos|Escenarios de enseñanza de la historia del arte y el patrimonio|Gestión cultural|"
                        "Escritura académica y taller de memoria de especialización")]),
    (UM, "Maestría en Integración y Comercio Internacional", "maestria", _UM + "master-en-integracion-y-comercio-internacional", [
        ("", "obligatorias", None, "Historia y Teoría de la Integración|Aspectos Jurídicos de los Procesos de Integración|Política Comercial|"
                                   "Comercio Internacional e Integración|Derecho del Comercio Internacional|Ética Profesional|"
                                   "Metodología de la Investigación|Arbitraje Comercial Internacional|Política Industrial|"
                                   "Política de Servicios")]),
    (UM, "Master en Derecho y Técnica Tributaria (cambio de denominación) Maestría en Tributación", "maestria", _UM + "master-en-tributacion", [
        ("", "obligatorias", None, "Convenios para evitar la doble imposición|Teoría y Normas Generales de la Tributación|"
                                   "Impuestos Indirectos|Ética Profesional|Precios de Transferencia|Metodología de la Investigación|"
                                   "Imposición a la Renta Personal y a los no residentes|"
                                   "Imposición a la Renta y al Patrimonio Empresarial|Contribuciones Especiales de la Seguridad Social")]),
    (UM, "Master en Derecho Administrativo Económico", "maestria", _UM + "master-en-derecho-administrativo-economico", [
        ("", "obligatorias", None, "Contratación Administrativa|Organización Administrativa|Fundamentos de Derecho Administrativo|"
                                   "Recursos Administrativos y Contenciosos Anulatorio y de Inconstitucionalidad|Ética Profesional|"
                                   "Metodología de la Investigación")]),
    (UM, "Maestría en Derecho Procesal y Litigación", "maestria", _UM + "master-en-derecho-procesal-y-litigacion", [
        ("", "obligatorias", None, "Sistemas de Justicia, Políticas Públicas e Introducción al Derecho Procesal|"
                                   "Teoría y Práctica de las Audiencias|Resoluciones judiciales y cosa juzgada|"
                                   "Procesos constitucionales y colectivos|Fases Iniciales del Proceso: Actos de Proposición|"
                                   "Teoría y Práctica de la Prueba|Ética profesional|Metodología de la Investigación|"
                                   "Recursos y otros medios impugnativos")]),
    (UM, "Maestría en Dirección de Comunicación", "maestria",
     "https://www.um.edu.uy/facultad-de-comunicacion/oferta-academica/postgrado/master-en-direccion-de-comunicacion", [
         ("", "comunicación de marketing", None, "Investigación de Mercado|Estrategia de Identidad de Marca|"
                                                 "Costos para la toma de decisiones|Big Data y Comunicación Digital|"
                                                 "Management y Comunicación"),
         ("", "asuntos públicos", None, "Negociación|Responsabilidad Social Empresarial y Sustentabilidad|Política de empresa|"
                                        "Noticias, Medios y Opinión Pública|Comunicación de crisis|Sistemas de información y control|"
                                        "Gestión del Discurso Público y Comunicación Política|Dilemas de la Aparición Pública"),
         ("", "comunicación interna", None, "Gestión de Personas y Relaciones Laborales|Comunicación Política|Comportamiento Humano|"
                                            "Comunicar con Eficacia|Antropología y Ética")]),
    # Universidad de la República, Facultad de Ciencias Sociales: only the compulsory units; thesis and final-paper workshops are left out
    (UDELAR, "Diploma en Análisis Sociodemográfico", "especializacion",
     _FCS + "wp-content/uploads/2026/10/Diploma-de-Analisis-Sociodemografico-2027.pdf", [
         ("", "obligatorias", None, "Análisis demográfico 1|Análisis demográfico 2|Temas demográficos|Indicadores sociodemográficos de bienestar social y desigualdad")]),
    (UDELAR, "Diploma en Discapacidad en lo Social", "especializacion",
     _FCS + "wp-content/uploads/2025/10/Calendario-cursos-2026-2027-Discapacidad-en-lo-social.pdf", [
         ("", "", None, "Pensar la discapacidad desde una perspectiva filosófica|Sociología de cuerpos/emociones: Una mirada hacia la discapacidad|Abordaje interdisciplinar en torno a la discapacidad|Discapacidad y derecho: Análisis crítico de la normativa nacional e internacional|Intervención en lo social|Discapacidad como producción social|Discapacidad y Familia|Políticas Públicas en discapacidad|Historia de la discapacidad en América Latina y Europa|Análisis crítico contemporáneo de la discapacidad|Componentes ideológicos en torno a la discapacidad|Taller de investigación")]),
    (UDELAR, "Diploma en Economía (opción Economía; opción Economía y Gestión Bancaria; y opción Ciencias de Datos)", "especializacion",
     _FCS + "wp-content/uploads/2026/11/Diploma_Economia_2027.pdf", [
         ("", "opción Ciencia de Datos", None, "Introducción al trabajo con datos|Proceso de desarrollo de programación|Datos no estructurados y semiestructurados|Introducción al análisis de datos con Python|Aprendizaje automático I|Aprendizaje automático II"),
         ("", "opción Economía y Gestión Bancaria", None, "Macroeconomía|Microeconomía|Economía Bancaria")]),
    (UDELAR, "Diploma en Estudios Internacionales", "especializacion",
     _FCS + "wp-content/uploads/2024/11/Plan-de-Estudios-Posgrado-de-especializacion-en-Estudios-Internacionales.pdf", [
         ("", "módulo 1", None, "Teoría y Sistema Internacional|Derecho Internacional|Economía Política Internacional|Metodología de la Investigación"),
         ("", "módulo 2", None, "Mercosur|Políticas exteriores sub-regionales|Integración Regional|Temas de la Agenda Internacional")]),
    (UDELAR, "Diploma en Estudios Urbanos e Intervenciones Territoriales", "especializacion",
     _FCS + "wp-content/uploads/2024/11/Especializacion-estudios-urbanos_edicion-2025-21_11_2024-1.pdf", [
         ("", "debates centrales", None, "Corrientes del pensamiento urbano|La actual cuestión urbana|Hábitat y vivienda social|Planificación y gestión territorial|Tópicos urbanos"),
         ("", "talleres", None, "Taller de prácticas profesionales|Taller de escritura académica")]),
    (UDELAR, "Diploma en Género y Políticas Públicas", "especializacion",
     _FCS + "wp-content/uploads/2020/03/informaci%C3%B3n-diploma-g%C3%A9nero.pdf", [
         (1, "semestre 1", None, "Múltiples miradas sobre el género|Desigualdades de género en Uruguay|Democracia, Estado y políticas públicas para la equidad de género"),
         (1, "semestre 2", None, "Diseño y formulación de proyectos y políticas desde la perspectiva de género|Metodología de investigación en género")]),
    (UDELAR, "Diploma en Intervención Familiar", "especializacion",
     _FCS + "wp-content/uploads/2021/09/Malla-curricular-del-Diploma-en-Intervenci%C3%B3n-Familiar.pdf", [
         ("", "primer tramo", None, "Teorías Socio-Humanas sobre las familias|Teorías psicológicas sobre familias|Políticas Sociales de infancia, familias y género|Desigualdad y fragmentación en el Uruguay contemporáneo. Una perspectiva sociodemográfica"),
         ("", "segundo tramo", None, "Análisis interdisciplinario de prácticas profesionales en el campo familiar")]),
    (UDELAR, "Diploma en Investigación Social Aplicada", "especializacion",
     _FCS + "diploma-en-investigacion-social-aplicada/", [
         (1, "semestre 1", None, "Opinión pública|Marketing|Consumo cultural|Elaboración de proyectos de investigación|Satisfacción de consumidores, posición e imagen de marca|Opinión pública y comportamiento electoral"),
         (1, "semestre 2", None, "Técnicas y Análisis cuantitativas y muestreo|Informática aplicada a las ciencias sociales|Técnicas y Análisis Cualitativo|Informática aplicada a las ciencias sociales II")]),
    (UDELAR, "Diploma en Penalidad Juvenil", "especializacion",
     _FCS + "wp-content/uploads/2026/11/Diploma-en-Penalidad-Juvenil-2027.pdf", [
         ("", "socio-jurídico", None, "Problemas sociales y control socio-jurídico de la adolescencia|Criminología y adolescencia: teoría y praxis institucional (perspectiva crítica)|Políticas de seguridad, paradigmas de gestión y adolescentes|Género y criminalidad"),
         ("", "socio-histórico y cultural", None, "Adolescencia, delito y castigo en perspectiva socio-histórica|Etnografía de la adolescencia y las juventudes en Uruguay y América Latina: violencias, protecciones integrales y resistencias"),
         ("", "intervenciones profesionales", None, "Adolescentes mujeres y sistema penal juvenil|Los discursos expertos en la valoración de la infracción adolescente|Justicia juvenil y prácticas restaurativas"),
         ("", "transversal", None, "Seminario Interdisciplinario")]),
    (UDELAR, "Diploma en Políticas de Drogas, Regulación y Control", "especializacion",
     _FCS + "wp-content/uploads/2020/03/Bases_Diploma_2017-.pdf", [
         ("", "políticas públicas", None, "Discursos e imaginarios sobre drogas|Políticas Públicas"),
         ("", "sustancias", None, "Aspectos químicos de las drogas|Plantas visionarias|Antropología de las drogas|Drogas y Salud"),
         ("", "normativo", None, "Derechos Fundamentales|Drogas y ley penal"),
         ("", "metodológico", None, "Metodología de la investigación")]),
    (UDELAR, "Diploma en Políticas Públicas en Crimen e Inseguridad", "especializacion",
     _FCS + "wp-content/uploads/2020/02/bases-2020-crimen-e-inseguridad_compressed.pdf", [
         ("", "", None, "Teorías criminológicas|Métodos, fuentes de información y alfabetización estadística|Castigo penal: fundamentos jurídicos, normativos y sociales|Punitividad|Delito Organizado y Drogas|Policía y prevención del delito|Instituciones penitenciarias, rehabilitación y reingreso|Violencia en América Latina")]),
    (UDELAR, "Diploma en Políticas Sociales", "especializacion",
     _FCS + "departamento-de-trabajo-social/ensenanza-de-posgrado/diploma-en-politicas-sociales/", [
         ("", "", None, "Formación Social del Uruguay|Regímenes de Bienestar y políticas sociales en América Latina|Protección Social y política asistencial|Problemas de integración en la sociedad contemporánea|Economía y Desarrollo|Políticas Sociales, instituciones y profesiones|Formulación y evaluación de proyectos sociales|Expresiones actuales de la cuestión social|Análisis de Políticas Públicas|Brechas de Bienestar en América Latina|Tendencias demográficas y políticas públicas")]),
    (UDELAR, "Especialización en Fundamentos del Trabajo Social", "especializacion",
     _TS, [
         ("", "teoría social", None, "Tópicos especiales de Teoría Social y Trabajo Social"),
         ("", "producción de conocimientos", None, "Metodología de la Investigación y Trabajo Social"),
         ("", "fundamentos socio-históricos", None, "Cuestión social, Políticas Sociales y Trabajo Social|Perspectivas teórico-metodológicas contemporáneas en el Trabajo Social|Formación social del Uruguay en América Latina|Análisis e investigación de prácticas profesionales")]),
    (UDELAR, "Maestría Bimodal de Estudios Contemporáneos de América Latina", "maestria",
     _FCS + "wp-content/uploads/2026/10/Maestria-Bimodal-2027.pdf", [
         ("", "formación básica", None, "Sociología de América Latina|Sociedad y Desarrollo en América Latina|Actores y sistemas políticos de América Latina|Relaciones Internacionales e Integración en América Latina|Geografía del poder en América Latina|Historia Contemporánea de América Latina|Introducción a la economía de América Latina|Pensamiento político de América Latina"),
         ("", "investigación", None, "Taller de Investigación I y II|Taller de Investigación III|Taller intensivo de Investigación IV")]),
    (UDELAR, "Maestría en Demografía y Estudios de Población", "maestria",
     _FCS + "wp-content/uploads/2023/10/Tablas-PP_Maestria-cursos.jpg", [
         (1, "teoría y análisis demográfico", None, "Temas de población|Análisis Demográfico I|Análisis Demográfico II|Indicadores sociodemográficos bienestar social y desigualdad"),
         (2, "teoría y análisis demográfico", None, "Proyecciones de Población")]),
    (UDELAR, "Maestría en Historia Económica", "maestria",
     _FCS + "wp-content/uploads/2024/10/Bases-MyEHE-X-Edicion-1.pdf", [
         ("", "teoría y método", None, "TMHE I|Teorías del desarrollo Económico"),
         ("", "temas y problemas", None, "HE Universal – Pequeña y Gran Divergencia|Historia Económica de América Latina|Historia Económica del Uruguay"),
         ("", "seminarios", None, "Seminarios de investigación")]),
    (UDELAR, "Maestría en Historia Política", "maestria",
     _FCS + "departamento-de-ciencia-politica/ensenanza-de-posgrado/maestria-en-historia-politica/", [
         (1, "semestre 1", None, "Temas y problemas de investigación en historia del mundo contemporáneo|Teoría política|Historiografías"),
         (1, "semestre 2", None, "Temas y problemas de investigación en historia contemporánea de América Latina|Actores y sistema político|Taller de lecturas: historia e historiografías"),
         (2, "semestre 3", None, "Temas y problemas de investigación en historia del Uruguay – siglo XIX|Régimen de gobierno|Taller de proyecto"),
         (2, "semestre 4", None, "Temas y problemas de investigación en historia del Uruguay – siglo XX|Taller de lecturas: política y ciencia política")]),
    (UDELAR, "Maestría en Políticas Públicas", "maestria",
     _FCS + "wp-content/uploads/2026/03/Convocatoria-MPP-2026-2028.pdf", [
         (1, "semestre 1", None, "Introducción a las Políticas Públicas|Fundamentos de Metodología|Diseño de Políticas y Evaluación de Procesos|Regulación"),
         (1, "semestre 2", None, "Análisis de Políticas Públicas|Gestión Pública|Sistemas de Gobierno y Políticas Públicas|Planificación Estratégica|Economía Pública|Derecho Público")]),
    (UDELAR, "Maestría en Sociología", "maestria",
     _FCS + "wp-content/uploads/2025/10/Maestria-Sociologia-EDICION-2026-2027.pdf", [
         (1, "semestre 1", None, "Teoría Sociológica I|Diseños de Investigación"),
         (1, "semestre 2", None, "Teoría Sociológica II")]),
    (UDELAR, "Maestría en Trabajo Social", "maestria",
     _TS, [
         ("", "teoría social", None, "Teoría Social I|Teoría Social II|Teoría Política"),
         ("", "producción de conocimientos", None, "Metodología de la Investigación y Trabajo Social"),
         ("", "fundamentos socio-históricos", None, "Cuestión social, Políticas Sociales y Trabajo Social|Perspectivas teórico-metodológicas contemporáneas en el Trabajo Social|Formación social del Uruguay en América Latina")]),
    # taught by Ciencias Sociales and Ciencias Económicas together; the second-level courses have a version per profile
    (UDELAR, "Maestría en Economía", "maestria", "https://fcea.udelar.edu.uy/plan-de-estudios/estructura-del-programa.html", [
         ("", "obligatorias", None, "Microeconomía I|Macroeconomía I|Econometría I|Microeconomía II|Macroeconomía II|Econometría II|"
                                    "Objeto y Método de la Economía"),
         ("", "perfil investigación", None, "Matemática para la teoría económica")]),
    # Facultad de Derecho: a master's degree shares the semesters of its specialisation and adds its own
    (UDELAR, "Especialización en Derecho de Daños", "especializacion", "https://www.fder.edu.uy/node/5563", [
         (1, "semestre 1", None, "Teoría Gral. del Derecho|Teoría Gral. del Derecho de Daños|La concepción actual del Derecho de Daños|El daño"),
         (1, "semestre 2", None, "Antijuridicidad y acción|Imputabilidad|Legitimación|Daños por hecho del tercero"),
         (2, "semestre 3", None, "Responsabilidad profesional|Daños por productos y servicios defectuos|Responsabilidad del Estado|Responsabilidad de los medios de comunicación|Daños por discriminación|Daños en las obligaciones de dar suma de dinero|Seguros de responsabilidad civil|Daños en el derecho de familia"),
         (2, "semestre 4", None, "Daño ecológico|Daños causados por accidentes de tránsito|Daños en la actividad comercial|Daños en la actividad deportiva")]),
    (UDELAR, "Maestría en Derecho de Daños", "maestria", "https://www.fder.edu.uy/node/5563", [
         (1, "semestre 1", None, "Teoría Gral. del Derecho|Teoría Gral. del Derecho de Daños|La concepción actual del Derecho de Daños|El daño"),
         (1, "semestre 2", None, "Antijuridicidad y acción|Imputabilidad|Legitimación|Daños por hecho del tercero"),
         (2, "semestre 3", None, "Responsabilidad profesional|Daños por productos y servicios defectuos|Responsabilidad del Estado|Responsabilidad de los medios de comunicación|Daños por discriminación|Daños en las obligaciones de dar suma de dinero|Seguros de responsabilidad civil|Daños en el derecho de familia"),
         (2, "semestre 4", None, "Daño ecológico|Daños causados por accidentes de tránsito|Daños en la actividad comercial|Daños en la actividad deportiva"),
         (3, "semestre 5", None, "Cuantificación del daño|Derecho Consitucional y derecho de daños|Daños masivos nacionales e internacionales")]),
    (UDELAR, "Especialización en Derecho del Trabajo y la Seguridad Social", "especializacion", "https://www.fder.edu.uy/node/5567", [
         (1, "semestre 1", None, "Teoría gral. del Derecho|Teoría gral. del Derecho del trabajo|Evolución del pensamiento Juslaborista|Derecho Individual y procesal del trabajo I"),
         (1, "semestre 2", None, "Derecho Individual y procesal del trabajo II|Derecho Colectivo del trabajo I|Derecho Colectivo del trabajo II|Derecho internacional del trabajo"),
         (2, "semestre 3", None, "Derecho de la Seguridad Social I|Derecho de la Seguridad Social II|Sociología del trabajo|Economía del trabajo")]),
    (UDELAR, "Maestría en Derecho del Trabajo y la Seguridad Social", "maestria", "https://www.fder.edu.uy/node/5567", [
         (1, "semestre 1", None, "Teoría gral. del Derecho|Teoría gral. del Derecho del trabajo|Evolución del pensamiento Juslaborista|Derecho Individual y procesal del trabajo I"),
         (1, "semestre 2", None, "Derecho Individual y procesal del trabajo II|Derecho Colectivo del trabajo I|Derecho Colectivo del trabajo II|Derecho internacional del trabajo"),
         (2, "semestre 3", None, "Derecho de la Seguridad Social I|Derecho de la Seguridad Social II|Sociología del trabajo|Economía del trabajo"),
         (2, "semestre 4", None, "Filosofía del derecho con especial referencia al derecho del trabajo|Derecho del trabajo y derechos humanos|Historia del movimiento Sindical|Politica social|Relaciones laborales|Derecho comparado del trabajo con especial referencia a los países del mercosur|Estadísticas del trabajo")]),
    (UDELAR, "Especialización en Derecho Administrativo y Gestión Pública", "especializacion", "https://www.fder.edu.uy/node/5568", [
         (1, "semestre 1", None, "Fundamentos de derecho administrativo|Derecho administrativo de la regulación|Gestión Pública de recursos humanos y financieros|Fundamentos lógicos del derecho"),
         (1, "semestre 2", None, "Teoría del control|Responsabilidad del estado|Gestión patrimonial del estado|Metodología de la investigación"),
         (2, "semestre 3", None, "Contratación pública|Procedimientos administrativos|Estado, Mercado y Economía|Argumentación jurídica")]),
    (UDELAR, "Maestría en Derecho Administrativo y Gestión Pública", "maestria", "https://www.fder.edu.uy/node/5568", [
         (1, "semestre 1", None, "Fundamentos de derecho administrativo|Derecho administrativo de la regulación|Gestión Pública de recursos humanos y financieros|Fundamentos lógicos del derecho"),
         (1, "semestre 2", None, "Teoría del control|Responsabilidad del estado|Gestión patrimonial del estado|Metodología de la investigación"),
         (2, "semestre 3", None, "Contratación pública|Procedimientos administrativos|Estado, Mercado y Economía|Argumentación jurídica"),
         (2, "semestre 4", None, "Taller de ética y administración|Taller de jurisprudencia")]),
    (UDELAR, "Especialización en Derecho Internacional Público", "especializacion", "https://www.fder.edu.uy/posgrado/dipu", [
         (1, "semestre 1", None, "Técnicas Investigación|Concepto, Historia y fundamentos del DIP|Teoría general de las fuentes"),
         (1, "semestre 2", None, "Sujetos y relaciones DIP/DI|Responsabilidad internacional|Litigacion en el DIP|Evolución y nuevos aspectos del DIP"),
         (2, "semestre 3", None, "Papel ser humano en sistema coordinación|Seguridad colectiva: DIP terrorismo|Derecho Internacional Económico|Derecho Internacional Inversiones|Solución pacífica de las controversias: Arbitraje")]),
    (UDELAR, "Maestría en Derecho Internacional Público", "maestria", "https://www.fder.edu.uy/posgrado/dipu", [
         (1, "semestre 1", None, "Técnicas Investigación|Concepto, Historia y fundamentos del DIP|Teoría general de las fuentes"),
         (1, "semestre 2", None, "Sujetos y relaciones DIP/DI|Responsabilidad internacional|Litigacion en el DIP|Evolución y nuevos aspectos del DIP"),
         (2, "semestre 3", None, "Papel ser humano en sistema coordinación|Seguridad colectiva: DIP terrorismo|Derecho Internacional Económico|Derecho Internacional Inversiones|Solución pacífica de las controversias: Arbitraje")]),
    (UDELAR, "Especialización en Derecho Financiero con énfasis en Derecho Tributario", "especializacion", "https://www.fder.edu.uy/posgrado/financiero", [
         (1, "semestre 1", None, "Teorías económicas generales y finanzas públicas|Metodología|Derecho Tributario material 1"),
         (1, "semestre 2", None, "Derecho Tributario material 2|Derecho tributario formal|Imposición indirecta"),
         (2, "semestre 3", None, "Derecho procesal tributario|Imposición a las rentas"),
         (2, "semestre 4", None, "Contribuciones especiales de seguridad social|Derecho fiscal internacional|Derecho tributario sancionatorio y penal")]),
    (UDELAR, "Especialización en Derecho Procesal", "especializacion", "https://www.fder.edu.uy/posgrado/procesal", [
         (1, "semestre 1", None, "Curso introductorio|Normas y situaciones jurídicas procesales|Objeto y sujetos del proceso|Actos e introducción a las funciones procesales"),
         (1, "semestre 2", None, "Prueba|Resoluciones judiciales y modos extraordinarios de conclusión del proceso|Medios impugnativos|Estructuras en general|Estructuras según el objeto"),
         (2, "semestre 3", None, "Distintos tipos de ejecución. Procesos ejecutivos|Procesos constitucionales|Proceso Penal - Introducción y prueba|Proceso Penal - Proceso y ejecución|Metodología de la investigación")]),
    (UDELAR, "Especialización en Derecho Comercial", "especializacion", "https://www.fder.edu.uy/node/5564", [
         ("", "módulo 1", None, "Solución de controversias. Mediación, conciliación y arbitraje|Derecho y Economía|Documentación y Contabilidad|Metodología de la Investigación"),
         ("", "módulo 2", None, "Inserción comercial del Uruguay. OMC, MERCOSUR, acuerdos bilaterales, TLC|Empresario societario, peculiaridades de las PYMES. Aspectos contables y tributarios. Finanzas de las sociedades|Sociedades anónimas. Organización interna y funcionamiento|La reorganización de la estructura empresarial. Transformación, fusión, escisión|Taller de jurisprudencia"),
         ("", "módulo 3", None, "Competencia entre empresarios. Derecho comparado y nacional|Empresarios y consumidores|Propiedad intelectual. Derecho comparado y nacional|La contratación del empresario mercantil en la actualidad y tendencias. Internacionalización y contratos tipo|Funcionamiento, tendencias y negocios financieros. Estandarización e internacionalización")]),
    (UDELAR, "Maestría en Derecho Comercial", "maestria", "https://www.fder.edu.uy/node/5564", [
         ("", "módulo 1", None, "Solución de controversias. Mediación, conciliación y arbitraje|Derecho y Economía|Documentación y Contabilidad|Metodología de la Investigación"),
         ("", "módulo 2", None, "Inserción comercial del Uruguay. OMC, MERCOSUR, acuerdos bilaterales, TLC|Empresario societario, peculiaridades de las PYMES. Aspectos contables y tributarios. Finanzas de las sociedades|Sociedades anónimas. Organización interna y funcionamiento|La reorganización de la estructura empresarial. Transformación, fusión, escisión|Taller de jurisprudencia"),
         ("", "módulo 3", None, "Competencia entre empresarios. Derecho comparado y nacional|Empresarios y consumidores|Propiedad intelectual. Derecho comparado y nacional|La contratación del empresario mercantil en la actualidad y tendencias. Internacionalización y contratos tipo|Funcionamiento, tendencias y negocios financieros. Estandarización e internacionalización"),
         ("", "módulo 4", None, "Disfunciones en el cumplimiento de las obligaciones emergentes de los títulos valores|Remedios legales ante negocios fraudulentos. Derecho comparado y nacional|Problemas prácticos en los institutos del Derecho Concursal|Taller de jurisprudencia sobre módulos objeto de la maestría")]),
    (UDELAR, "Maestría en Relaciones Internacionales", "maestria", "https://www.fder.edu.uy/node/5548", [
         (1, "semestre 1", None, "Bases Epistemológicas del Derecho y las Ciencias Sociales|Taller de Teoría del Estado|Acuerdos de integración de última generación|Economía Teórica I|Política Exterior del Mercosur|Solución de Controversias en la OMC|La Praxis de la Negociación y de la Comercialización|Economía y Derecho en la UE (Unión Económica y Monetaria en la UE)"),
         (1, "semestre 2", None, "Métodos y Técnicas de Investigación en Ciencias Sociales|Historia Comparada de los Países del Mercosur|Arbitraje Comercial|La Región en el Sistema Económico Internacional|Globalización y Regionalización: Teoría y Praxis"),
         (2, "semestre 3", None, "Estadística Descriptiva|Sociedad y Estado en el Mercosur|Derecho Internacional Privado en la Integración|Economía Teórica II|Instrumentos jurídicos y económicos de la Integración / Mercosur|Sistema Multilateral de Comercio y Agricultura"),
         (2, "semestre 4", None, "Economía Descriptiva|Inversiones en Procesos de Integración Económica|Gobernanza en el Mercosur|La Economía en la Integración Regional|Taller de Teoría del Análisis de Coyuntura|Propiedad Intelectual y OMC|Derecho Financiero Internacional")]),
    (UDELAR, "Maestría en Arte Sonoro", "maestria", "https://www.artes.udelar.edu.uy/wp-content/uploads/2026/05/plan-de-estudios-maestria-en-arte-sonoro.pdf", [
         (1, "semestre 1", None, "Paisaje sonoro 1|Epistemología del sonido en el arte|Metodología de la investigación en arte|Proyecto creativo colectivo 1"),
         (1, "semestre 2", None, "Tecnologías del sonido|Historia del arte sonoro|Proyecto creativo colectivo 2")]),
    (UDELAR, "Maestría en Arte y Cultura Visual", "maestria", "https://www.artes.udelar.edu.uy/wp-content/uploads/2023/09/Plan-de-estudios-Maestra-en-Arte-y-Cultura-Visual.pdf", [
         (1, "semestre 1", None, "Epistemologías del Arte y de la Cultura Visual|Metodología de la Investigación en Arte y Cultura Visual"),
         (1, "semestre 2", None, "Estudios de Cultura Visual"),
         (1, "semestre 2, área Abordajes teóricos", None, "Seminario de estrategias de documentación y registro"),
         (1, "semestre 2, área Creación en Arte", None, "Seminario de articulación entre producción artística y producción teórica"),
         (2, "semestre 3", None, "Experiencia estética y prácticas cotidianas")]),
    (UDELAR, "Maestría en Cine Latinoamericano", "maestria", "https://www.artes.udelar.edu.uy/wp-content/uploads/2026/05/plan-de-estudios-maestria-en-cine-latinoamericano.pdf", [
         (1, "semestre 1", None, "Enfoques comparados del cine|Economía del cine y del audiovisual"),
         (1, "semestre 1, trayectoria Realización", None, "Seminario sobre la problemática de la dirección|Seminario sobre los retos de la escritura"),
         (1, "semestre 1, trayectoria Abordajes Teóricos", None, "Introducción a la Economía de la Atención|Infraestructuras, plataformas y nuevos medios"),
         (1, "semestre 2", None, "Historia del cine y economía de la producción|Cine contemporáneo|Plataformización cultural"),
         (1, "semestre 2, trayectoria Realización", None, "Guión y Estructuras dramáticas|Dispositivo y puesta en escena|Metodologías de actuación"),
         (1, "semestre 2, trayectoria Abordajes Teóricos", None, "Cine, Audiovisual y Policy: regulación de plataformas de video on demand en LATAM|Sistemas de gobernanza de datos|Métricas: Plataformas vs. Generadores de Contenido"),
         (2, "semestre 3, trayectoria Realización", None, "Diseño de la imagen|Diseño sonoro|Guión y Montaje|Desarrollo de proyectos y Pitching"),
         (2, "semestre 3, trayectoria Abordajes Teóricos", None, "Nuevos formatos audiovisuales|Presente y futuro de los festivales"),
         (2, "semestre 4", None, "Seminario de Cine Latinoamericano"),
         (2, "semestre 4, trayectoria Realización", None, "Problemáticas de la Realización/Producción|Taller de montaje y postproducción|Dirección de actores"),
         (2, "semestre 4, trayectoria Abordajes Teóricos", None, "Interfaces de consumo audiovisual|Videojuegos y audiovisual")]),
    (CLAEH, "Maestría en Política y Gestión de la Salud", "maestria", _CLAEH + "salud/2020/10/08/maestria-en-politica-y-gestion-de-salud/", [
         ("", "", None, "Demografía|Sector de la salud en Uruguay|Análisis de situación de salud|Evaluación de tecnologías sanitarias|Política de medicamentos|Epidemiología|Sistemas de salud comparados|Metodología de la investigación cualitativa y cuantitativa|Búsquedas bibliográficas en salud|Gasto y financiamiento|Economía de la salud|Sistemas de información en salud|Estrategias de negociación|Administración|Planificación estratégica y operativa|Organización en Instituciones de Salud|Dirección, Evaluación y monitoreo|Gestión de la calidad, Gestión del cambio|Gestión del riesgo en Instituciones de salud|Marco normativo en salud|Formulación y evaluación de proyectos|Control de costos|Transformación digital|Análisis organizacional|Administración del talento humano en servicios de salud|Estados contables y costos|Políticas públicas|Comunicación estratégica|Estadística descriptiva e inferencial|Gestión clínica. Medicina basada en la evidencia|Evaluaciones económicas|Gestión del ambiente|Salud centrada en el valor")]),
    (UM, "Maestría en Derecho LL.M", "maestria", _UM + "llm-master-en-derecho", [
         ("", "obligatorias", None, "Ética Profesional|Metodología de la Investigación|Sistemas legales Anglosajón y Romano-Latino")]),
    # files the university links from each programme's page; the user authorised these three (2026-12-31)
    (UM, "Maestría en Educación y Desarrollo Profesional Docente (Semipresencial)", "maestria",
     "https://umontevideo.sharepoint.com/:b:/s/WebUM/ER0rllhE4b9JquCFstEtB6UB31O0VKxH3xPa6aufe_vcuw?e=h5Jouu&download=1", [
         (1, "semestre 1", None, "Teorías y modelos de enseñanza|Teorías y modelos de aprendizaje|Metodología de la investigación educativa I|Gestión y liderazgo educativo|Taller de escritura académica I"),
         (1, "semestre 2", None, "Diseño y evaluacion curricular|Formación, inducción y desarrollo profesional docente|Entornos y materiales digitales en la educación contemporánea"),
         (2, "semestre 3, perfil profesional", None, "Educación inclusiva: transformación de la escuela y del sistema educativo|La práctica reflexiva como estrategia para el desarrollo profesional docente"),
         (2, "semestre 3, perfil académico", None, "Estadística y Metodología de la investigación educativa II|Tecnología educativa y competencias digitales docentes"),
         (2, "semestre 4", None, "Taller de escritura académica II"),
         (2, "semestre 4, perfil profesional", None, "Formación docente en competencias para la innovación de procesos educativos"),
         (2, "semestre 4, perfil académico", None, "Tecnologías para el análisis de datos")]),
    (UM, "Maestría en Lengua Inglesa y Educación Bilingüe (Semipresencial)", "maestria",
     "https://umontevideo.sharepoint.com/:b:/s/PrensayComunicacin/IQDXZZckpsfAQrbIEUmi1W8WAaBG7TXxUla4Cav1hR7sRVU?download=1", [
         ("", "lingüística aplicada", None, "Academic Writing I|Theories of Language: Bilingualism|Language, Discourse and Intercultural Communication|Developing the Phonological System of English|Teaching the Lexico-Grammar System of English"),
         ("", "gestión de la enseñanza", None, "The Language Arts in the Intercultural Classroom|Curriculum y evaluación|Entornos virtuales|Ética de la gestión y el liderazgo educativo|Seminario STEAM"),
         ("", "formación profesional", None, "Action Research in the Bilingual Classroom|Research Methodology"),
         ("", "interculturalidad", None, "Intercultural Studies I: Teaching the Historical Background of English-Speaking Countries|Intercultural Studies II: Teaching the Literature of English-Speaking Countries|Contact Discourse"),
         ("", "aspectos psico- y neurocognitivos", None, "Psycholinguistic Theories|Neurolinguistics")]),
    (UM, "Maestría en Historia", "maestria",
     "https://umontevideo.sharepoint.com/:w:/s/WebUM/EcVcOHAF1fpErU8_b0ycF-EBMlOuSLtpqpBh4XcGlKXcEg?e=mmbHwt&download=1", [
         ("", "núcleo común", None, "Historiografía contemporánea|Archivos históricos y técnicas de investigación|Fuentes literarias para la historia|Historia socio-cultural|Imagen y Nación"),
         ("", "opción Cultura y Sociedad", None, "Cultura y Política|Historia de la cultura iberoamericana|Historia social de América Latina"),
         ("", "opción Arte y Patrimonio", None, "Conceptos y metodología en la Historia del arte|Patrimonio cultural en el mundo hispanoamericano|Museos y museología")]),
    # Católica: the tabs of these two pages are a common cycle, emphases or kinds of course, not years
    ("universidad-catolica-del-uruguay", "Maestría en Nutrición", "maestria",
     "https://postgrados.ucu.edu.uy/programas/aajax_getcursosobligatorios.aspx?357,100", [
         ("", "ciclo común", None, "Abordaje PNIE de la nutrición|Antropología alimentaria|Bioquímica y Fisiología de la Nutrición|Diseño de intervenciones en Nutrición|Estilo de vida y bienestar|Genómica Nutricional y alimentos funcionales|Metodología de la Investigación|Seminario habilidades comunicacionales en nutrición|Taller de Competencias Profesionales"),
         ("", "énfasis Nutrición Clínica", None, "Inmunología digestiva y patologías asociadas|Interacciones alimento - medicamento|Nutrición terapéutica en enfermedades no trasmisibles|Soporte Nutricional"),
         ("", "énfasis Ejercicio y Deporte", None, "Bioquímica y fisiología del ejercicio|Entrenamiento deportivo|Nutrición en el deporte de alto rendimiento|Valoración del estado nutricional en el deporte"),
         ("", "énfasis Salud Pública", None, "Epidemiología Nutricional|Nutrición en Salud Pública|Políticas y Programas en Salud y Nutrición|Sistemas Alimentarios")]),
    ("universidad-catolica-del-uruguay", "Doctorado en Psicología", "doctorado",
     "https://postgrados.ucu.edu.uy/programas/aajax_getcursosobligatorios.aspx?185,106", [
         ("", "cursos fundamentales", None, "Análisis de Datos|Diseños de investigación avanzados|Investigación Cualitativa avanzada|Psicometría y Construcción de Test")]),
    # Montevideo's medical specialities publish modules, each with its list of topics: the modules are what is loaded
    (UM, "Especialización en Medicina de Emergencia", "especializacion",
     "https://www.um.edu.uy/ciencias-biomedicas/oferta-academica/especialidad/especialidad-en-medicina-de-emergencia", [
         ("", "módulos", None, "Módulo sobre metodología de la investigación|Módulo cardiovascular|Módulo de neurología|Módulo de toxicología|Módulo hemato-oncológico|Módulo respiratorio|Módulo de metabolismo y endocrinología|Módulo renal|Módulo de accidentes ambientales|Módulo de infectología|Módulo de trauma|Módulo de traumatología|Módulo de imagenología|Módulo de laboratorio|Módulo de cirugía|Módulo O.R.L.|Módulo de oftalmología|Módulo de dermatología|Módulo de pediatría|Módulo de ginecología|Módulo de urología|Módulo de gastroenterología|Módulo de ética|Módulo de medicina legal|Módulo de transporte y catástrofe|Módulo de bioseguridad|Módulo de urgencias en geriatría|Módulo de psiquiatría")]),
    (UM, "Especialización en Traumatología y Ortopedia", "especializacion",
     "https://www.um.edu.uy/ciencias-biomedicas/oferta-academica/especialidad/especialidad-en-traumatologia-y-ortopedia", [
         ("", "materias básicas", None, "Anatomía Descriptiva y Topográfica|Histología|Farmacología|Bacteriología|Consideraciones generales de cirugía"),
         ("", "materias clínicas", None, "Traumatología|Traumatología pediátrica|Ortopedia|Ortopedia infantil|Prótesis y ortesis de raquis y miembros")]),
    (UDELAR, "Maestría en Manejo Costero Integrado del Cono Sur", "maestria",
     "https://fcien.edu.uy/maestria-en-manejo-costero-integrado-del-cono-sur/", [
         ("", "módulo obligatorio", None, "Modelos y herramientas para la gestión: del ‘ser al hacer’ en la costa y otros sistemas ambientales|"
                                          "Interdisciplina e interacción de saberes en el Manejo Costero Integrado|"
                                          "Funcionamiento de la zona costera|Transformaciones y Ordenamiento Territorial de la costa")]),
    # Universidad de la República, Facultad de Ciencias Económicas y de Administración: the subjects each plan page lists for the
    # current year; electives, levelling courses, the tax programmes' optional modules and field or thesis work are left out
    (UDELAR, "Especialización en Administración", "especializacion", _FCEA + "plan-estudios-posgrado-administracion.html", [
         ("", "", None, "Dirección y Gerencia de Organizaciones|Economía para Administradores|Contabilidad Gerencial|Recursos Humanos y Comportamiento Organizacional|Estadística para Administradores|Dirección de Marketing|Decisiones de Inversión|Gestión Financiera|Política y Estrategia Empresaria")]),
    (UDELAR, "Especialización en Contabilidad", "especializacion", _FCEA + "plan-estudios-contabilidad.html", [
         ("", "teoría contable", None, "Evolución del pensamiento contable|Contabilidad corporativa y de reporte|Contabilidad avanzada I|Contabilidad avanzada II|Marcos normativos Internacionales|Análisis de Estados Financieros"),
         ("", "sistemas de información y reportes financieros", None, "Controller y Contabilidad|Sistema de información analítica"),
         ("", "contabilidad gerencial", None, "Sistema integrados de Gestión/ERP|Estados Financieros Prospectivos|Taller de Blockchain y Contabilidad"),
         ("", "normas contables y área fiscal", None, "Efectos de normas contables en el área fiscal"),
         ("", "cuestiones contables particulares", None, "Diferencias de NIIF full y NIIF para PYMES|NIC Sector Público|Taller de Valuación de Pasivos Ambientales y Contabilización|Reportes de Sostenibilidad"),
         ("", "derecho comercial y societario", None, "Derecho Digital"),
         ("", "auditoría de estados financieros", None, "Gestión de riesgos|Auditoría de Sistemas|Trabajos especiales de Auditoría")]),
    (UDELAR, "Especialización en Finanzas", "especializacion", _FCEA + "plan-de-estudios-finanzas.html", [
         ("", "", None, "Métodos Cuantitativos|Contexto Macroeconómico de la Firma|Taller de apoyo en Tributación y Sociedades Comerciales|Administración Financiera de la Empresa|Mercados e Instrumentos Financieros|Economía Financiera|Finanzas Internacionales|Administración de la Liquidez y del Capital de Trabajo|Taller de Valuación de Empresas, Fusiones y Adquisiciones|Finanzas de Instituciones Financieras|Riesgos Financieros e Instrumentos Derivados")]),
    (UDELAR, "Especialización en Gestión Cultural", "especializacion", _FCEA + "plan-estudios-esp-gestion-cultural.html", [
         ("", "teoría y procesos culturales", None, "Cultura uruguaya: mitos, genealogías, irrupciones. Una mirada histórica|Sociedad y cultura del capitalismo tardío. Aproximaciones teóricas desde las ciencias sociales|Consumo, mediación y recepción cultural. De públicos, audiencias y usuarios digitales"),
         ("", "legislación y políticas culturales", None, "Política y Gestión Cultural para la equidad|Derecho y marco regulatorio en cultura|Políticas culturales e institucionalidad cultural"),
         ("", "economía y gestión cultural", None, "Tópicos de Administración|Laboratorio Cultural (CLAB I): Gestión de organizaciones, experiencias y proyectos culturales|Economía Creativa|Introducción a la Gestión Cultural"),
         ("", "talleres", None, "Seminario-taller de Actores culturales|Taller de proyectos culturales (CLAB II)")]),
    (UDELAR, "Especialización en Gestión Financiera en Instituciones Públicas", "especializacion", _FCEA + "plan-estudios-gestion-financiera-inst-publicas.html", [
         ("", "módulo 1", None, "Economía del Sector Público|Derecho Público|Análisis Institucional del Sector Público"),
         ("", "módulo 2", None, "Fundamentos y Análisis de Políticas Económicas|Planificación Estratégica aplicada al Sector Público|Presupuesto Público"),
         ("", "módulo 3", None, "Taller: Presupuestación de una política de Gobierno|Normas Internacionales de Contabilidad del Sector Público|Gestión de Recursos Humanos|Análisis de Estadísticas Fiscales|Gestión y Evaluación de Proyectos en el Ámbito Público|Gestión de Contrataciones Públicas"),
         ("", "módulo 4", None, "Auditoría Gubernamental|Tecnologías de la Información")]),
    (UDELAR, "Especialización en Gestión de Servicios de Salud", "especializacion", _FCEA + "plan-estudios-gestion-servicios-salud.html", [
         ("", "", None, "Propedéutico de Estadística y Estadística para Administradores|Dirección y Gerencia de Organizaciones|Teoría de la Salud y Atención a la Salud|Epidemiología|Contabilidad Gerencial|Sistemas de Salud y Enfoque Económico|Los Subsistemas de Salud en el Uruguay y su entorno|Dirección de Recursos Humanos y Comportamiento Organizacional|Seminario Administración servicios hospitalarios I|Sistema de Información Gerencial aplicado a la Salud|Administración de Servicios y Programas de Salud|Gestión Estratégica y Planificación del sector Salud|Decisiones de Inversión en Servicios de Salud|Administración de Recursos Materiales|Seminario Administración servicios hospitalarios II")]),
    (UDELAR, "Especialización en Marketing", "especializacion", _FCEA + "plan-estudios-marketing.html", [
         ("", "", None, _MKT)]),
    (UDELAR, "Especialización en Sistemas de Información de las Organizaciones y Gestión de Empresas de TI", "especializacion", _FCEA + "sist-info-org-ti-plan-estudios.html", [
         (1, "tecnologías de la información", None, "Transformación Digital y Sistemas de Información|El Negocio del Software|Seguridad en Sistemas de Información|Sistemas de Información Analítica|Modelización y Automatización de Procesos"),
         (1, "gestión y estrategia", None, "Gestión Estratégica de las TIC e Innovación|Contratos y Acuerdos de Servicio|Modelos de Negocio basados en Industrias TI|Gestión del Cambio"),
         (1, "proyectos y gestión humana", None, "Relaciones Interpersonales y Dinámicas de Grupo|Gestión de Proyectos")]),
    (UDELAR, "Especialización en Transformación Organizacional", "especializacion", _FCEA + "plan-estudios-posgrado-trasnf-organizacional.html", [
         ("", "gestión de organizaciones", None, "Taller de Inducción|Innovación social para una transformación ecosistémica|Teoría General de las Organizaciones|Ecosistema para la innovación y el desarrollo con sostenibilidad|Cambio organizacional: diagnóstico y planificación|Planificación adaptativa para entornos inciertos"),
         ("", "diseño organizacional", None, "Innovación y creatividad|Teoría sistémica para procesos de transformación|Diseño Organizacional|Modelos organizacionales regenerativos"),
         ("", "psicología organizacional", None, "Cambio a gran escala|Conversaciones estratégicas|Transformación cultural|Teatro organizacional"),
         ("", "relaciones de poder en las organizaciones", None, "El Poder y su uso en las Organizaciones|Esferas de poder conectando la micropolítica y la macropolítica|Liderazgo en contextos complejos|Cerebros en juego: Toma de decisiones, emociones y cambio organizacional")]),
    (UDELAR, "Especialización en Tributaria", "especializacion", _FCEA + "plan-estudios-tributaria.html", [
         ("", "módulo I", None, "Principios de la Tributación|Marco legal del Sistema Tributario"),
         ("", "módulo II", None, "Tributación sobre rentas empresariales|Tributación sobre el capital|Contribuciones Especiales a la Seguridad Social|Impuesto a la Renta de las Personas Físicas|Tributación sobre no residentes|Tributación sobre el consumo"),
         ("", "módulo III", None, "Misión y estructura de la AT. Estructura financiera y administrativa|Servicios de Información y asistencia|Relaciones con los contribuyentes|Procedimientos de gestión"),
         ("", "módulo IV", None, "Tributación y Cooperación administrativa internacional|Introducción a los Convenios para evitar la doble tributación|Precios de Transferencia y sus métodos"),
         ("", "módulo V", None, "Análisis económico de los impuestos"),
         ("", "módulo VI", None, "Tributación de la economía digital|Actividades inmobiliarias y de construcción|Regímenes de incentivos|Actividades de servicios y regímenes especiales y simplificados|Actividades agropecuarias y forestales"),
         ("", "módulo VII", None, "Administración tributaria comparada"),
         ("", "módulo VIII", None, "La fuente territorial de las rentas")]),
    (UDELAR, "Maestría en Tributaria", "maestria", _FCEA + "plan-estudios-tributacion.html", [
         ("", "módulo I", None, "Principios de la Tributación|Marco legal del Sistema Tributario"),
         ("", "módulo II", None, "Tributación sobre rentas empresariales|Tributación sobre el capital|Contribuciones Especiales a la Seguridad Social|Impuesto a la Renta de las Personas Físicas|Tributación sobre no residentes|Tributación sobre el consumo"),
         ("", "módulo III", None, "Misión y estructura de la AT. Estructura financiera y administrativa|Servicios de Información y asistencia|Relaciones con los contribuyentes|Procedimientos de gestión"),
         ("", "módulo IV", None, "Tributación y Cooperación administrativa internacional|Introducción a los Convenios para evitar la doble tributación|Precios de Transferencia y sus métodos"),
         ("", "módulo V", None, "Análisis económico de los impuestos"),
         ("", "módulo VI", None, "Tributación de la economía digital|Actividades inmobiliarias y de construcción|Regímenes de incentivos|Actividades de servicios y regímenes especiales y simplificados|Actividades agropecuarias y forestales"),
         ("", "módulo VII", None, "Administración tributaria comparada"),
         ("", "módulo VIII", None, "La fuente territorial de las rentas")]),
    (UDELAR, "Maestría en Finanzas", "maestria", _FCEA + "plan-estudios-maestria-finanzas.html", [
         ("", "obligatorias", None, "Contexto Macroeconómico de la Firma|Administración Financiera de la Empresa|Taller de apoyo en Tributación y Sociedades Comerciales|Métodos Cuantitativos|Métodos Cuantitativos II|Economía Financiera|Finanzas Internacionales|Riesgos Financieros e Instrumentos Derivados|Finanzas en Países Emergentes|Taller de Metodología de la Investigación|Responsabilidad Social de la Empresa y Ética de las Organizaciones|Proyectos de Inversión")]),
    (UDELAR, "Maestría en Gerencia y Administración (MBA)", "maestria", _FCEA + "plan-estudios-maestria-gerencia-administracion-mba.html", [
         ("", "obligatorias", None, "Contabilidad Gerencial|Neurocomunicación y Storytelling|Decisiones de Inversión|Economía para Administradores|Estadística para Administradores|Gestión de las Organizaciones|Política y Estrategia Empresaria|Recursos Humanos y Comportamiento Organizacional|Desarrollo Emprendedor|Dirección de Marketing|Controller Operativo|Controller Estratégico|Taller de Ética y Responsabilidad Social|Taller de Negociación|Transformación Digital de las Organizaciones|Gestión Financiera|Dirección de Operaciones|Seminario de investigación")]),
    (UDELAR, "Maestría en Marketing", "maestria", _FCEA + "plan-estudios-maestria-marketing.html", [
         ("", "obligatorias", None, _MKT + "|Marketing Digital|Seminario de Metodología de Investigación")]),
    # the page lists the first year, common to both master's degrees
    (UDELAR, "Maestría en Sistemas de Información de las Organizaciones", "maestria", _FCEA + "plan-de-estudio-maestria-sistemas.html", [
         (1, "tecnologías de la información", None, "Transformación Digital y Sistemas de Información|El Negocio del Software|Seguridad en Sistemas de Información|Sistemas de Información Analítica|Modelización y Automatización de Procesos"),
         (1, "gestión y estrategia", None, "Gestión Estratégica de las TIC e Innovación|Contratos y Acuerdos de Servicio|Modelos de Negocio basados en Industrias TI|Gestión del Cambio y Comportamiento Organizacional"),
         (1, "proyectos y gestión humana", None, "Relaciones Interpersonales y Dinámicas de Grupo|Gestión de Proyectos")]),
    (UDELAR, "Maestría en Gestión de Empresas de Tecnologías de la Información", "maestria", _FCEA + "plan-de-estudio-maestria-sistemas.html", [
         (1, "tecnologías de la información", None, "Transformación Digital y Sistemas de Información|El Negocio del Software|Seguridad en Sistemas de Información|Sistemas de Información Analítica|Modelización y Automatización de Procesos"),
         (1, "gestión y estrategia", None, "Gestión Estratégica de las TIC e Innovación|Contratos y Acuerdos de Servicio|Modelos de Negocio basados en Industrias TI|Gestión del Cambio y Comportamiento Organizacional"),
         (1, "proyectos y gestión humana", None, "Relaciones Interpersonales y Dinámicas de Grupo|Gestión de Proyectos")]),
    # Universidad de la República, Facultad de Enfermería: common trunk plus the specific area of each master's (plan of 2011)
    (UDELAR, "Maestría en Salud Mental", "maestria", _FENF + "Salud-Mental-1.pdf", [
         (1, "semestre 1", None, "Investigación I|Epistemología"),
         (1, "semestre 2", None, "Deontología|Administración|Investigación II"),
         (2, "semestre 3", None, "Educación y Salud|Proceso de Salud enfermedad mental|Atención a personas a través del ciclo vital|Modelos de atención a Personas|Atención a Familias|Metodología de Investigación en Salud Mental"),
         (2, "semestre 4", None, "Modelos de Atención a la Familias|Salud Mental Comunitaria|Modelos de Atención en Salud Mental Comunitaria|Psicología Organizacional|Problemas de la investigación")]),
    (UDELAR, "Maestría en Gestión de Servicios de Salud", "maestria", _FENF + "Gestion-de-Servicios-de-Salud.pdf", [
         (1, "semestre 1", None, "Investigación I|Epistemología"),
         (1, "semestre 2", None, "Deontología|Administración|Investigación II"),
         (2, "semestre 3", None, "Administración General|Administración de Servicios de Salud|Práctica de Diagnóstico en Servicios de Salud"),
         (2, "semestre 4", None, "Gestión de Calidad aplicada a Programas Intrahospitalarios|Gestión de Calidad aplicada a Programas Extrahospitalarios")]),
    (UDELAR, "Maestría en Salud Comunitaria", "maestria", _FENF + "Salud-Comunitaria.pdf", [
         (1, "semestre 1", None, "Investigación I|Epistemología"),
         (1, "semestre 2", None, "Deontología|Administración|Investigación II"),
         ("", "área específica", None, "Salud cultura y sociedad|Modelos y teorías aplicadas al campo de la salud comunitaria|Planificación Estratégica aplicada a la atención a la salud en 1er nivel|Implementación de modelos de práctica investigativa|Modelos y teorías aplicadas al campo de la salud colectiva|Implementación de modelos aplicados|Diseños de Investigación aplicados al campo de la salud comunitaria")]),
    # Facultad de Humanidades y Ciencias de la Educación: compulsory courses; each master's includes its specialisation
    (UDELAR, "Especialización en Gramática del Español", "especializacion", _FHCE + "2026/04/Plan-de-estudios-Gramatica-del-Espanol.pdf", [
         ("", "cursos obligatorios", None, _GRAM)]),
    (UDELAR, "Maestría en Gramática del Español", "maestria", _FHCE + "2026/04/Plan-de-estudios-Gramatica-del-Espanol.pdf", [
         ("", "cursos obligatorios", None, _GRAM)]),
    (UDELAR, "Especialización en Enseñanza de Lenguas Extranjeras", "especializacion", _FHCE + "2024/02/PlanDeEstudioMEL.pdf", [
         ("", "área lingüística", None, _LE_LING),
         ("", "área pedagogía y didáctica", None, _LE_DID)]),
    (UDELAR, "Maestría en Enseñanza de Lenguas Extranjeras", "maestria", _FHCE + "2024/02/PlanDeEstudioMEL.pdf", [
         ("", "área lingüística", None, _LE_LING),
         ("", "área pedagogía y didáctica", None, _LE_DID),
         ("", "trayecto profundización", None, "Elaboración y diseño de material didáctico|Evaluación de los aprendizajes de lenguas")]),
    (UDELAR, "Especialización en Lectura y Escritura en Contextos Educativos", "especializacion", _FHCE + "2024/02/Plan-de-estudio-ELyE.pdf", [
         ("", "cursos obligatorios", None, "Modelos de lectura y escritura|Sujeto y lectura|Interacción y aprendizaje|Bases cognitivas de la lectura y la escritura")]),
    (UDELAR, "Especialización en Ciencias Humanas, opción Educación Rural", "especializacion", _FHCE + "2025/06/PlanEstudiosEducacionRural.pdf", [
         ("", "", None, "Ruralidades y educación rural en la historia del Uruguay|Pedagogía rural y didáctica multigrado|Sociedad rural, territorios y educación|Seminario de Metodologías de la investigación social")]),
    # Facultad de Odontología: the thesis and the optional computing courses are left out
    (UDELAR, "Especialización en Cirugía y Traumatología Bucomaxilofacial", "especializacion", _ODON + "2026/05/Programa-Carrera-de-Cirugia-y-Traumatologia-BMF-WEB-1.pdf", [
         ("", "materias básicas", None, "Anatomía, crecimiento y desarrollo|Fisiopatología|Microbiología y Bioseguridad"),
         ("", "cirugía BMF, primer nivel", None, "Técnica quirúrgica|Patología quirúrgica 1|Urgencias 1|Clínica Médica"),
         ("", "cirugía BMF, segundo nivel", None, "Traumatología 1|Cirugía y ortodoncia 1|Patología quirúrgica 2|Cirugía proprotética|Urgencias 2|Traumatología 2|Cirugía y ortodoncia 2")]),
    (UDELAR, "Especialización en Ortodoncia y Ortopedia Dentomaxilofacial", "especializacion", _ODON + "2024/09/Programa-carrera-Ortodoncia-Ortopedia-1.pdf", [
         ("", "módulos", None, "Profundización de conocimientos básicos y de diagnóstico|Tratamiento en pacientes en etapas de dentición caduca y mixta|Diagnóstico y tratamiento en pacientes adolescentes y adultos|Tratamientos de alta complejidad")]),
    (UDELAR, "Maestría en Ciencias Odontológicas, opción Biología Oral", "maestria", _ODON + "2024/11/Biologia-Oral.pdf", [
         (1, "semestre 1", None, "Bioestadística|Salud Pública y Epidemiología|Bioética|Metodología de la investigación 1|Biología Oral 1"),
         (1, "semestre 2", None, "Biología Oral 2|Metodología de la investigación 2"),
         (2, "semestre 3", None, "Bases moleculares de la odontogénesis normal y alterada|Bases moleculares de los tejidos blandos normal y alterada|Bases moleculares de los tejidos esqueléticos normal y alterada"),
         (2, "semestre 4", None, "Regeneración tisular e Ingeniería tisular")]),
    (UDELAR, "Maestría en Ciencias Odontológicas, opción Odontopediatría", "maestria", _ODON + "2024/11/OPCION-ODONTOPEDIATRIA.pdf", [
         (1, "semestre 1", None, "Bioestadística|Salud Pública y Epidemiología|Bioética|Metodología de la Investigación I"),
         (1, "semestre 2", None, "Epidemiología|Metodología de la Investigación II"),
         (2, "semestre 3", None, "Cariología|Otras patologías dentarias (hipomineralizaciones – erosión)|Fluoruros"),
         (2, "semestre 4", None, "Restauración dentaria/tisular")]),
    (UDELAR, "Maestría en Ciencias Odontológicas, opción Salud Colectiva y Epidemiología Bucal", "maestria", _ODON + "2024/11/SALUD-PUBLICA-Y-EPIDEMIOLOGIA-BUCAL.pdf", [
         (1, "semestre 1", None, "Bioestadística|Salud Pública y Epidemiología|Bioética|Metodología de la Investigación I"),
         (1, "semestre 2", None, "Epidemiología|Metodología de la Investigación II"),
         (2, "semestre 3", None, "Epidemiología Bucal|Gestión y odontología comunitaria|Políticas de salud|Metodología Cuantitativa y Estadística avanzada|Investigación cualitativa|Determinantes de la Salud y determinación social"),
         (2, "semestre 4", None, "Manejo de un paquete estadístico|Didáctica|Economía Política en salud")]),
    (UDELAR, "Maestría en Ciencias Odontológicas, opción Función Cráneo-Mandibular y Dolor Orofacial", "maestria", _ODON + "2024/11/MENCION-FUNCION-CRANEO-MANDIBULAR.pdf", [
         (1, "semestre 1", None, "Bioestadística|Salud Pública y Epidemiología I|Bioética|Metodología de la investigación I"),
         (1, "semestre 2", None, "Salud Pública y Epidemiología II|Metodología de la investigación II"),
         (2, "semestre 3", None, "Trastornos témporomandibulares y bruxismo I|Nanotecnología y nano biología. Aspectos teóricos y experimentales|Biomecánica cráneo-mandibular y dolor Orofacial"),
         (2, "semestre 4", None, "Trastornos témporomandibulares y bruxismo II. Clínica")]),
    # Facultad de Ciencias: the compulsory activities (the thesis project workshop is left out); Escuela de Nutrición: its modules
    (UDELAR, "Maestría en Ciencias Ambientales", "maestria", "https://fcien.edu.uy/maestria-en-ciencias-ambientales/", [
         ("", "unidad biofísica", None, "Ecología de Ecosistemas|Ecología del Paisaje"),
         ("", "unidad análisis e integración", None, "Análisis de datos"),
         ("", "unidad socio-económica", None, "Legislación Ambiental|Economía Ambiental")]),
    (UDELAR, "Especialidad en Gerencia de Servicios de Alimentación Colectiva", "especializacion",
     "https://www.nutricion.edu.uy/wp-content/uploads/2022/11/Programa_Especialidad_Administracio%CC%81n_noviembre_2022.pdf", [
         ("", "módulos", None, "Metodología Científica y Gestión de Proyectos|"
          "Situación actual y futura de los Servicios de Alimentación Colectiva|Gestión estratégica de los SAC|"
          "Habilidades gerenciales para la gestión del talento humano|Sistemas de Gestión de calidad en los SAC")]),
]


def filas() -> list[tuple]:
    salida = []
    for institucion, programa, nivel, url, bloques in PLANES:
        for anio, periodo, declarados, bloque in bloques:
            nombres, suma = materias(bloque, declarados is not None)
            if declarados is not None and suma != declarados:
                raise ValueError(f"{programa}, {periodo or anio}: suma {suma} y declara {declarados}")
            salida += [("URY", institucion, programa, nivel, anio, periodo, n, url) for n in nombres]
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
