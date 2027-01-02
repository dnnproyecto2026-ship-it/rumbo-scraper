"""Bolivia: UTEPSA's curricula, a picture inside the PDF each career's page links, transcribed here; and two of UPSA's that its own reader
(mallas_upsa) does not take: Derecho, whose ninth semester is a different one for each mention, and Auditoría y Finanzas. Also UCATEC's two brochures of
careers the registry holds.

The plans do not come from the text of UTEPSA's pages, which has misprints and whole semesters copied from another (Marketing,
Industrial). Only the names the OCR cannot read in the picture, most of them for their final "I", give the page as their source
(`EN_LA_PAGINA`): it has them written. Electives are left out, and so are UPSA's "Modalidad de Graduación" and the subjects of its two Derecho mentions.

    python -m rumbo_scraper.paises.mallas_utepsa SALIDA.tsv
"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_umsa import leer

UTEPSA, UPSA = "universidad-tecnologica-privada-de-santa-cruz", "universidad-privada-de-santa-cruz-de-la-sierra"
UCATEC = "universidad-privada-de-ciencias-administrativas-y-tecnologicas"


def pdf(nombre: str) -> str:
    return f"https://v3.utepsa.edu/images/contenido/Mallas/{nombre}-mallas-pensum-2.pdf"


PLANES = [
    (UTEPSA, "Administración de Turismo", "grado", pdf("admin-de-turismo"), """
1: Expresión Oral y Escrita; Introducción a la Vida Universitaria; Fundamentos de Economía; Fundamentos de Administración; Contabilidad Básica; Fundamentos de Turismo
2: Matemática Empresarial; Constitución y Ciudadanía; Introducción a la Informática; Metodología de la Investigación; Fundamentos de Marketing; Geografía y Patrimonio
3: Estadística Empresarial; Matemática Financiera; Informática Aplicada; Costos I; Análisis EEFF; Destino Turístico I
4: Microeconomía; Investigación de Mercados; Gestión del Talento Humano; Derecho Comercial I; Finanzas I; Destino Turístico II
5: Medio Ambiente; Macroeconomía; Dirección Estratégica I; Derecho Laboral; Finanzas II; Administración Hotelera I; Agencia de Viajes y Turismo
6: Inglés Intermedio; Técnicas de Negociación y Ventas; Legislación Turística; Administración Hotelera II; Gestión de Alimentos y Bebidas; Guía de Turismo
7: Inglés Avanzado; Diseño y Evaluación de Proyectos; Diseño de Productos y Circuitos Turísticos; Marketing Turístico; Gestión de la Calidad Turística; Gestión del Turismo Sostenible e Innovación
8: Desarrollo Emprendedor; Planeación Turística; Taller de Graduación
"""),
    (UTEPSA, "Administración General", "grado", pdf("admin-general"), """
1: Introducción a la Vida Universitaria; Expresión Oral y Escrita; Metodología de la Investigación; Fundamentos de Economía; Contabilidad Básica; Fundamentos de Administración
2: Introducción a la Informática; Constitución y Ciudadanía; Matemática Empresarial; Fundamentos del Marketing; Costos I; Organización
3: Informática Aplicada; Estadística Empresarial; Matemática Financiera; Derecho Comercial I; Análisis de Estados Financieros; Comportamiento Organizacional
4: Planificación y Control de Operaciones I; Investigación de Mercados; Derecho Laboral; Finanzas I; Microeconomía; Gestión del Talento Humano
5: Medio Ambiente; Gestión de la Calidad; Planificación y Control de Operaciones II; Finanzas II; Macroeconomía; Diseño de Estructuras Organizativas; Toma de Decisiones
6: Inglés Intermedio; Investigación Operativa; Presupuesto Empresarial; Finanzas III; Dirección Estratégica I; Administración Pública
7: Diseño y Evaluación de Proyectos; Desarrollo Emprendedor; Sistemas de Información Administrativo; Dirección Estratégica II; Simulación de Negocios; Técnicas de Negociación y Ventas
8: Taller de Graduación; Innovación General; Habilidades Directivas
"""),
    (UTEPSA, "Comercio Internacional", "grado", pdf("comercio-internacional"), """
1: Introducción a la Vida Universitaria; Expresión Oral y Escrita; Introducción a la Informática; Contabilidad Básica; Fundamentos de Economía; Fundamentos de Administración
2: Matemática Empresarial; Costos I; Constitución y Ciudadanía; Metodología de la Investigación; Teoría del Comercio Internacional; Fundamentos del Marketing
3: Estadística Empresarial; Informática Aplicada; Matemática Financiera; Análisis de Estados Financieros; Integración Económica; Instrumentos Operativos del Comercio Internacional
4: Planificación y Control de Operaciones I; Derecho Comercial I; Medio Ambiente; Microeconomía; Derecho Internacional; Aduana
5: Derecho Laboral; Finanzas I; Macroeconomía; Normas de Origen y Acuerdos; Logística y DFI; Regímenes de Exportación e Importación; Nomenclatura Arancelaria
6: Inglés Intermedio; Finanzas II; Dirección Estratégica I; Comercio Electrónico; Negociación Internacional; Internacionalización de la Empresa
7: Inglés Avanzado; Simulación de Negocios; Desarrollo Emprendedor; Marketing Internacional; Finanzas Internacionales; Investigación de Mercados Internacionales
8: Taller de Graduación; Plan de Exportación
"""),
    (UTEPSA, "Derecho", "grado", pdf("derecho"), """
1: Introducción a la Vida Universitaria; Derecho Civil I; Criminología; Derecho Romano; Teoría del Estado; Introducción al Derecho; Introducción a la Informática
2: Expresión Oral y Escrita; Derecho Civil II; Economía Política; Derecho Penal I; Constitución y Ciudadanía; Ética; Sociología del Derecho
3: Oratoria; Derecho Civil III; Filosofía del Derecho; Derecho Penal II; Derecho Administrativo; Derecho Comercial I; Metodología de la Investigación
4: Medio Ambiente; Derecho Civil IV; Medicina Forense; Derecho Tributario; Derecho Orgánico y del Ministerio Público; Derecho Internacional Público; Derecho Comercial II
5: Derecho Civil V; Derecho Minero y de Hidrocarburos; Derecho Aduanero; Derecho Agrario; Derecho Internacional Privado; Derecho de Integración; Derecho Bancario
6: Derecho de la Familia y el Menor; Derecho Procesal Civil I; Derecho Procesal Penal I; Defensa Legal del Estado; Derecho Procesal Constitucional; Derecho Laboral
7: Derecho Procesal Civil II; Derecho Procesal Penal II; Resolución Alternativa de Conflictos; Derecho de la Seguridad Social; Derecho Informático; Método de la Investigación Aplicada
8: Derecho Procesal Civil III; Derecho Procesal Penal III; Taller de Graduación
"""),
    (UTEPSA, "Relaciones Internacionales", "grado", pdf("relaciones-internacionales"), """
1: Introducción a la Vida Universitaria; Constitución y Ciudadanía; Introducción a la Sociología; Fundamentos de Economía; Historia Política y Social del Mundo Contemporáneo I; Teoría del Estado
2: Metodología de la Investigación; Expresión Oral y Escrita; Teoría del Comercio Internacional; Estructura Económica Mundial; Historia Política y Social de América Latina I; Política Internacional; Introducción a las RRII
3: Oratoria; Medio Ambiente; Estructura Económica de Bolivia; Historia de las RRII de Bolivia; Resolución Alternativa de Conflictos; Estadística Empresarial
4: Derecho Internacional Público; Protocolo y Ceremonial; Macroeconomía; Geopolítica; Historia Política y Social de América Latina II; Historia Política y Social del Mundo Contemporáneo II
5: Logística y Distribución Física Internacional; Inglés Intermedio; Integración Económica; Política Exterior de Bolivia; Teoría y Práctica de las RRII I; Resolución de Conflictos Interculturales
6: Inglés Avanzado; Desarrollo Humano; Teoría y Práctica de las RRII II; Organismos Internacionales; Negociación Internacional
7: Diseño y Evaluación de Proyectos Sociales; Tratados y Acuerdos Internacionales; Taller de Análisis Crítico I; Simulación de la OEA; Internacionalización de la Empresa
8: Taller de Graduación; Taller de Análisis Crítico II
"""),
    (UTEPSA, "Ingeniería Comercial", "grado", pdf("ing.-comercial"), """
1: Introducción a la Vida Universitaria; Introducción a la Informática; Expresión Oral y Escrita; Fundamentos de Administración; Fundamentos de Economía; Contabilidad Básica
2: Constitución y Ciudadanía; Informática Aplicada; Matemática Empresarial; Costos I; Metodología de la Investigación; Fundamentos de Marketing
3: Medio Ambiente; Estadística Empresarial; Matemática Financiera; Teoría del Comercio Internacional; Organización; Análisis EEFF
4: Planificación y Control de Operaciones I; Microeconomía; Derecho Laboral; Finanzas I; Derecho Comercial I; Investigación de Mercados
5: Gestión de la Calidad; Macroeconomía; Gestión del Talento Humano; Finanzas II; Marketing Estratégico e Innovación; Comportamiento del Consumidor; Dirección de Ventas
6: Inglés Intermedio; Finanzas III; Estrategia de Producto y Precio; Estrategia de Distribución; Estrategia de Comunicación; Dirección Estratégica I
7: Técnicas de Negociación y Ventas; Diseño y Evaluación de Proyectos; Simulación de Negocios; Desarrollo Emprendedor; Marketing Digital; Dirección Estratégica II
8: Taller de Graduación; Plan de Marketing; Habilidades Directivas
"""),
    (UTEPSA, "Ingeniería en Marketing y Publicidad", "grado", pdf("ing-mkt-y-publicidad"), """
1: Introducción a la Vida Universitaria; Introducción a la Informática; Expresión Oral y Escrita; Fundamentos de Administración; Fundamentos de Economía; Contabilidad Básica
2: Constitución y Ciudadanía; Informática Aplicada; Matemática Empresarial; Metodología de la Investigación; Fundamentos de Marketing; Taller de Creatividad y Comunicación
3: Medio Ambiente; Estadística Empresarial; Matemática Financiera; Costos I; Fundamentos de Publicidad; Técnicas de Expresión Publicitaria
4: Microeconomía; Derecho Comercial I; Análisis EEFF; Investigación de Mercados; Medios Publicitarios I; Diseño Gráfico Publicitario
5: Macroeconomía; Derecho Laboral; Finanzas I; Marketing Estratégico e Innovación; Comportamiento del Consumidor; Medios Publicitarios II; Dirección de Ventas
6: Inglés Intermedio; Estrategia de Producto y Precio; Estrategia de Distribución; Estrategia de Comunicación; Dirección Estratégica I; Marketing de Servicios y Relacional
7: Simulación de Negocios; Desarrollo Emprendedor; Técnicas de Negociación y Ventas; Gestión de Campañas Publicitarias; Merchandising; Marketing Digital
8: Taller de Graduación; Plan de Marketing; Imagen Corporativa
"""),
    (UTEPSA, "Ingeniería Industrial y Comercial", "grado", pdf("ing-industrial-y-comercial"), """
1: Introducción a la Vida Universitaria TEC; Fundamentos de las Ciencias de la Computación; Introducción a las Matemáticas; Física I; Química General e Inorgánica; Dibujo Técnico
2: Expresión Oral y Escrita TEC; Cálculo I; Álgebra Lineal; Física II; Química Inorgánica; Dibujo Técnico Computarizado
3: Constitución y Ciudadanía TEC; Gestión del Talento Humano; Informática Aplicada; Estadística Empresarial; Cálculo II; Electricidad y Magnetismo
4: Medio Ambiente TEC; Fundamentos de Marketing; Organización y Métodos; Ecuaciones Diferenciales; Termodinámica; Estudio de Materiales
5: Contabilidad Financiera; Ingeniería Ambiental; Metodología de la Investigación Tecnológica; Investigación Operativa; Operaciones Unitarias; Tecnología Mecánica
6: Contabilidad de Costos; Investigación de Mercados; Gestión de la Calidad; Higiene y Seguridad Industrial; Procesos Industriales I; Mantenimiento Industrial
7: Dirección Estratégica; Producción I; Desarrollo Empresarial Tecnológico; Inglés Técnico I; Procesos Industriales II
8: Legislación Industrial TEC; Producción II; Preparación y Evaluación de Proyectos; Construcciones e Instalaciones Industriales
9: Simulación de Negocios; Gestión de Proyectos; Taller de Graduación
"""),
    (UTEPSA, "Ingeniería de Sistemas", "grado", pdf("ing.-de-sistemas"), """
1: Introducción a las Matemáticas; Física I; Introducción a la Vida Universitaria TEC; Matemáticas Discretas; Ciencias de la Computación
2: Cálculo I; Álgebra Lineal; Expresión Oral y Escrita TEC; Probabilidad y Estadística; Organización y Arquitectura de Computadoras; Algoritmos y Programación
3: Cálculo II; Constitución y Ciudadanía TEC; Investigación Operativa; Fundamentos del Diseño Interactivo; Sistemas Operativos; Base de Datos; Algoritmos y Estructura de Datos
4: Desarrollo de Videojuegos; Redes I; Administración y Programación de Base de Datos; Algoritmos y Complejidad
5: Metodología de Investigación Tecnológica; Redes Inalámbricas; Computación Paralela y Distribuida; Análisis y Modelado de Sistemas; Desarrollo de Aplicaciones Web; Programación Lógica y Funcional
6: Medio Ambiente TEC; Administración de Sistemas Operativos; Sistema de Información Geográfica; Ingeniería de Software; Lenguajes Formales y Autómatas; Inteligencia Artificial
7: Inglés Técnico I; Legislación para Ingenieros TEC; Seguridad de la Información; Calidad y Prueba de Software; Proyecto de Aplicaciones Móviles
8: Inglés Técnico II; Desarrollo Empresarial Tecnológico; Infraestructura de TI y Tecnologías Emergentes; Gestión de Servicios de TI; Diseño de Compiladores; Análisis de Datos
9: Taller de Graduación; Proyecto Integrador de Desarrollo de Soluciones Empresariales
"""),
    (UTEPSA, "Ingeniería Electrónica y Sistemas", "grado", pdf("ing-electronica-y-sistemas"), """
1: Introducción a las Matemáticas; Física I; Introducción a la Vida Universitaria TEC; Ciencias de la Computación; Introducción a la Electrónica
2: Cálculo I; Álgebra Lineal; Expresión Oral y Escrita TEC; Algoritmos y Programación; Circuitos Eléctricos
3: Cálculo II; Electricidad y Magnetismo; Constitución y Ciudadanía TEC; Fundamentos de Comunicación; Dibujo Técnico Computarizado; Electrónica Analógica I
4: Cálculo III; Ecuaciones Diferenciales; Física II; Redes I; Algoritmos y Estructura de Datos; Electrónica Analógica II
5: Metodología de Investigación Tecnológica; Cableado Estructurado; Teoría de Control I; Base de Datos; Electrónica de Potencia; Electrónica Digital
6: Medio Ambiente TEC; Inglés Técnico I; Teoría de Control II; Análisis de Señales; Instrumentación y Comunicaciones Industriales; Sistemas Digitales Programables
7: Legislación para Ingenieros TEC; Inglés Técnico II; Electricidad y Automatismos; Ingeniería Biomédica; Microprocesadores y Microcontroladores
8: Desarrollo Empresarial Tecnológico; Sistemas de Control Distribuido; Equipamiento Biomédico; Robótica; Taller de Microcontroladores
9: Taller de Graduación; Taller de Automatización
"""),
    (UTEPSA, "Ingeniería en Redes y Telecomunicaciones", "grado", pdf("ing.-redes-y-telecom"), """
1: Introducción a la Vida Universitaria TEC; Física I; Introducción a las Matemáticas; Ciencias de la Computación; Introducción a la Electrónica
2: Expresión Oral y Escrita TEC; Cálculo I; Álgebra Lineal; Algoritmos y Programación; Circuitos Eléctricos
3: Constitución y Ciudadanía TEC; Electricidad y Magnetismo; Cálculo II; Algoritmos y Estructura de Datos; Organización y Arquitectura de Computadoras; Redes I
4: Cálculo III; Electrónica Digital; Sistemas Operativos; Redes II
5: Metodología de Investigación Tecnológica; Ópticas y Ondas; Análisis de Señales; Fundamentos de Comunicación; Diseño de Cableado Estructurado; Redes III
6: Medio Ambiente TEC; Líneas y Medios de Transmisión; Comunicación Digital; Telefonía IP y Redes Convergentes; Redes IV
7: Inglés Técnico I; Desarrollo Empresarial; Comunicación Óptica; Antenas y Sistemas de Radio; Redes Inalámbricas; Seguridad de la Información
8: Legislación para Ingenieros TEC; Inglés Técnico II; Comunicación Satelital; Tecnologías Móviles; Seguridad y Gestión de Redes
9: Taller de Graduación; Gestión de Servicios de TI; Taller de Diseño de Redes
"""),
    (UTEPSA, "Ingeniería Mecánica Automotriz y Agroindustrial", "grado", pdf("ing-mecanica-autom-y-agro"), """
1: Introducción a la Vida Universitaria TEC; Fundamentos de Ciencias de la Computación; Dibujo Técnico; Introducción a las Matemáticas; Química General e Inorgánica
2: Expresión Oral y Escrita TEC; Informática Aplicada; Dibujo Técnico Computarizado; Probabilidad y Estadística; Física I; Cálculo I; Estudios de Materiales
3: Constitución y Ciudadanía TEC; Álgebra Lineal; Electricidad y Magnetismo; Cálculo II; Termodinámica; Tecnología Mecánica
4: Metodología de la Investigación Tecnológica; Higiene y Seguridad Industrial; Mecánica de Fluidos; Ecuaciones Diferenciales; Máquinas Térmicas; Resistencia de Materiales
5: Medio Ambiente TEC; Mantenimiento Industrial; Circuitos Eléctricos; Análisis de Vibraciones; Elementos de Máquinas y Mecanismos
6: Legislación Industrial TEC; Suspensión, Dirección y Frenos; Transmisión y Caja de Cambio; Construcciones e Instalaciones; Diseño de Máquinas; Mecánica Agroindustrial
7: Inglés Técnico I; Gestión de Taller; Electrónica Analógica Automotriz; Electrónica Digital Automotriz; Maquinaria Agrícola
8: Desarrollo Empresarial Tecnológico; Taller de Motores; Inyección Electrónica; Taller de Electricidad Automotriz; Sistemas de Riego
9: Preparación y Evaluación de Proyectos; Taller de Graduación
"""),
    (UPSA, "Derecho", "grado", "https://www.upsa.edu.bo/wp-content/uploads/2026/12/DER_2026.pdf", """
1: Derecho de la Innovación Tecnológica; Lenguaje y Oratoria; Historia del Derecho; Teoría General del Derecho; Derecho Civil I; Criminología
2: Economía Política; Pensamiento Crítico; Derecho Constitucional I; Derecho Penal I; Derecho Civil II; Inglés
3: Análisis Económico del Derecho; Derecho Procesal; Derecho Constitucional II; Derecho Penal II; Derecho Civil III; Ciencia Política
4: Derecho Agrario y Forestal; Ética Jurídica; Ciudadanía y Derechos Humanos; Pluralismo Jurídico; Derecho Civil IV; Derecho Procesal Penal
5: Derecho Ambiental; Sociología Jurídica; Derecho Laboral y de la Seguridad Social; Derecho Administrativo; Derecho Procesal Civil; Medicina Legal y Psiquiatría Forense
6: Derecho Comercial I; Lógica y Argumentación Jurídica; Derecho Internacional Privado; Derecho Municipal y Autonómico; Derecho de Familia y de la Niñez; Práctica Forense Penal
7: Derecho Comercial II; Legal English; Derecho Internacional Público; Derecho Procesal Constitucional; Práctica Forense Civil; Pasantía Profesional
8: Derecho de Energías; Investigación Jurídica; Derecho Financiero y Tributario; Defensa Legal del Estado; Derecho Civil V; Filosofía Jurídica
10: Guaraní
"""),
    (UPSA, "Auditoría y Finanzas", "grado", "https://www.upsa.edu.bo/wp-content/uploads/2026/12/AYF_2026.pdf", """
1: Contabilidad General I; Fundamentos de Administración de Empresas; Introducción a la Economía; Fundamentos de Matemática; Álgebra I; Pensamiento Crítico
2: Contabilidad General II; Herramientas Digitales; Macroeconomía I; Cálculo I; Álgebra II
3: Costos para la Toma de Decisiones I; Organización y Métodos; Estadística I; Microeconomía I; Ciudadanía y Derechos Humanos; Inglés
4: Costos para la Toma de Decisiones II; Contabilidad de Entidades Financieras; Estadística II; Microeconomía II; Matemáticas Financieras; Derecho Laboral y de la Seguridad Social
5: International Accounting I; Contabilidad y Costos Especializados; Tributación I; Métodos de Optimización Empresarial; Administración Financiera I; Ética y Sostenibilidad Empresarial
6: Principios y Normas de Auditoría; International Accounting II; Presupuesto Estratégico y Control Financiero; Tributación II; Business Skills; Métodos y Técnicas de Investigación
7: Auditorías Especializadas; Big Data y Visualización de Datos; Corporate Governance & Risk Management; Gabinete Contable y Tributario; Administración Financiera II
8: Tecnología y Base de Datos de Auditoría; Auditoría Gubernamental; Startup Design; Strategic Management; Elaboración y Evaluación de Proyectos
9: Ciberseguridad y Auditoría; Pasantía Profesional y Social
"""),
    (UCATEC, "Ingeniería Comercial", "grado", "https://ucatec.edu.bo/pensums/ingenieria-comercial.pdf", """
1: Administración General; Álgebra Superior; Introducción a la Economía; Contabilidad I; Informática I; Técnicas de Estudio e Investigación
2: Administración II; Álgebra Lineal y Matricial; Derecho Comercial y Tributario; Cálculo; Microeconomía I; Contabilidad II; Informática II
3: Administración III; Matemática Financiera; Estadística; Microeconomía II; Marketing I; Contabilidad de Costos I; Informática III
4: Administración de Recursos Humanos I; Marketing II; Macroeconomía; Finanzas I; Presupuesto y Control Presupuestario; Derecho Laboral; Publicidad
5: Psicología del Consumidor; Economía Monetaria y Banca; Administración Pública; Investigación de Mercados I; Finanzas II; Planificación Estratégica; Análisis e Interpretación de Estados Financieros
6: Comercio Exterior I; Investigación de Operaciones I; Análisis y Desarrollo Financiero; Proyectos I; Producción I; Econometría; Marketing de Servicios
7: Gerencia y Toma de Decisiones; Producción II; Bolsa de Valores; Investigación de Operaciones II; Proyectos II; Comercio Exterior II; Sistemas de Distribución y Ventas
8: Lenguas Originarias I; Gestión Estratégica de Empresas; Sistemas de Información Gerencial I; Sistemas Informáticos Aplicados a la Ingeniería Comercial; Práctica Empresarial; Seminario de Grado
"""),
    (UCATEC, "Ingeniería de Sistemas", "grado", "https://ucatec.edu.bo/pensums/ingenieria-en-sistemas.pdf", """
1: Informática I; Programación Estructurada; Administración General; Álgebra Superior; Contabilidad I; Técnicas de Estudio e Investigación
2: Programación Avanzada; Diseño de Bases de Datos; Álgebra Lineal y Matricial; Cálculo; Inglés Técnico I; Administración II
3: Arquitectura del Computador; Gestión y Manejo de Base de Datos I; Inglés Técnico II; Administración III; Estadística; Marketing I
4: Gestión y Manejo de Base de Datos II; Estructura de Datos I; Marketing II; Sistemas Operativos; Análisis y Desarrollo de Sistemas I; Teoría de Probabilidades
5: Redes I; Estructura de Datos II; Análisis y Desarrollo de Sistemas II; Investigación de Mercados I; Investigación de Operaciones I; Taller de Diseño Gráfico I
6: Redes II; Programación Internet I; Ingeniería de Software I; Lenguas Originarias I; Investigación de Operaciones II; Proyectos I
7: Sistemas de Información Gerencial I; Ingeniería de Software II; Auditoría de Sistemas; Inteligencia Artificial y Sistemas Expertos; Tecnología Internet; Proyectos II
8: Sistemas de Información Gerencial II; Calidad de Software; Sistemas Distribuidos; Práctica Profesional I; Lenguajes de Programación; Legislación Informática
9: Práctica Profesional II; Actualización I; Tecnologías Cliente Servidor; Seminario de Grado I
10: Actualización II; Seminario de Grado II
"""),
]

_EMPRESARIALES = "https://v3.utepsa.edu/index.php/facultades/ciencias-empresariales/"
_TECNOLOGIA = "https://v3.utepsa.edu/index.php/facultades/ciencias-y-tecnologia/"
EN_LA_PAGINA = {
    "Administración de Turismo": (_EMPRESARIALES + "administracion-de-turismo",
                                  {"Matemática Empresarial", "Derecho Comercial I", "Dirección Estratégica I", "Administración Hotelera I"}),
    "Administración General": (_EMPRESARIALES + "administracion-general", {"Derecho Comercial I"}),
    "Comercio Internacional": (_EMPRESARIALES + "comercio-internacional", {"Derecho Comercial I", "Dirección Estratégica I"}),
    "Ingeniería Comercial": (_EMPRESARIALES + "ingenieria-comercial", {"Derecho Comercial I", "Dirección Estratégica I"}),
    "Ingeniería en Marketing y Publicidad": (_EMPRESARIALES + "ingenieria-en-marketing-y-publicidad",
                                             {"Derecho Comercial I", "Dirección Estratégica I"}),
    "Ingeniería Industrial y Comercial": (_TECNOLOGIA + "ingenieria-industrial-y-comercial", {"Procesos Industriales I"}),
    "Ingeniería Electrónica y Sistemas": (_TECNOLOGIA + "ingenieria-electronica-y-sistemas",
                                          {"Electrónica Analógica I", "Teoría de Control II"}),
}


def filas() -> list[tuple]:
    hechas = [fila for plan in PLANES for fila in leer(*plan)]
    paginas = {(UTEPSA, programa, nombre): url for programa, (url, nombres) in EN_LA_PAGINA.items() for nombre in nombres}
    return [(*f[:7], paginas.get((f[1], f[2], f[6]), f[7])) for f in hechas]


def main() -> None:
    hechas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(hechas)
    print(len(hechas), "filas,", len({f[1:4] for f in hechas}), "programas")


if __name__ == "__main__":
    main()
