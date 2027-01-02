"""Plans of studies of 34 careers of four Chilean state CFTs, copied by hand from the grid PDF each career page links: Arica y Parinacota
(902, the careers `mallas_institutos` does not read), Antofagasta (908, 2025 leaflets), Valparaíso (911) and Los Lagos (918).

Not here: practices, "Aproximación al medio laboral", degree work, "Taller de demostración de competencias", the milestones ("Hito de evaluación",
"Taller intermedio / terminal de integración de competencias") and electives. Nor Arica's Enfermería and Electricidad: the registry has other
programmes (Enfermería with a mention in gerontology, Proyectos Eléctricos de Distribución). Misprints corrected: "obras viables I",
"trabajo en quipo", "resolusión", "oportuniades", "en e adulto mayor", "herramienta tecnológicas", "planta fotovoltaicas"; and the second
"Experiencia de integración curricular I" of Parvularia, in the fourth semester, is the II of the other careers.

    python -m rumbo_scraper.paises.mallas_cft_estatales_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

TNS = "TECNICO DE NIVEL SUPERIOR EN "
ARICA, VALPO, LAGOS = "https://cfteap.cl/carreras/", "https://tecnologicovalparaiso.cl/", "https://cftregionloslagos.cl/wp-content/uploads/2026/"
DDHH = "|Ética, derechos humanos, formación ciudadana y equidad de género"
SEG, CIV, TIC = "|Legislación y seguridad laboral", "|Educación cívica, ética y responsabilidad social", "|Taller de TIC"
CIV_DE = "|Educación cívica, ética y de responsabilidad social"  # as two of the grids print it
SUS, EMP = "|Sustentabilidad para el desarrollo competitivo", "|Taller de empleabilidad y gestión del cambio"
INN, NEG = "|Taller de innovación", "|Taller de emprendimiento"
ING = ["|Taller de inglés I", "|Taller de inglés II", "|Taller de inglés III", "|Taller de inglés IV"]
HAB, CIU, COM = "|Habilidades iniciales de inglés para la vida y el trabajo", "|Formación ciudadana", "|Comunicación efectiva"
EQUIPO = "|Gestión efectiva del tiempo y trabajo en equipo"
ANTOF = "https://www.cfta.cl/wp-content/uploads/2025/02/FICHA-TNS-"
MAT, OFI, ORAL = "|Principios de matemáticas", "|Herramientas de ofimática", "|Expresión oral y escrita"
INT1, INT2 = "|Experiencia de integración curricular I", "|Experiencia de integración curricular II"
GEN, RES = "|Género y derechos humanos", "|Comunicación y resolución de problemas"
ETI, IMP, INO = "|Ética y responsabilidad social laboral", "|Implementación y desarrollo de equipos de trabajo", "|Emprendimiento e innovación"
LOG, CTE = "|Desarrollo del pensamiento lógico matemático", "|Comunicación y trabajo en equipo"
PLANES = [  # (code, programme, address, the subjects of each semester)
    ("902", TNS + "ADMINISTRACION PUBLICA CON MENCION GESTION JURIDICA", ARICA + "19_malla_curricular_admin_publica_mencion_gestion_juridica_nueva.pdf", [
        "Organización política y administrativa del estado|Gestión administrativa del estado|Taller de matemática|Instituciones prácticas del derecho civil|"
        "Taller de tecnologías de la información y comunicación|Comunicación efectiva con enfoque al cliente" + DDHH,
        "Marco normativo de la función publica|Gestión del recurso humano en la administración del estado|Contabilidad y presupuesto público|"
        "Instituciones practicas del derecho procesal civil|Instituciones funcionales del derecho de familia|Ceremonial y protocolo",
        "Políticas publicas y modernización del estado|Diseño y formulación de políticas públicas|Contabilidad gubernamental|"
        "Aspectos relevantes del código penal y delitos funcionarios|Aspectos relevantes del derecho y procedimiento laboral|Resolución de conflicto",
        "Funcionamiento de la controlaría general de la republica|Mecanismos de fiscalización en la administración pública|Formulación de proyectos públicos|"
        "Funcionamiento de la justicia penal|Administración descentralizada del estado|Clínica jurídica y administrativa",
        "Metodología para la elaboración del informe de práctica"]),
    ("902", TNS + "AGRICOLA", ARICA + "5_malla_curricular_tns_agricola_innovada.pdf", [
        "Morfología y Anatomía Vegetal|Producción y Cultivo Hortícola al Aire Libre|Fitosanidad|Pensamiento Matemático en el Área Agrícola|"
        "Habilidades Digitales y Alfabetización en IA",
        "Manejo Integrado de Plagas|Producción y Cultivo Frutícola Perenne y Caducifolios|Manejo de Suelos Áridos y Salinos|"
        "Sostenibilidad y Sustentabilidad en Recursos Naturales|Comercialización y Liderazgo Agrícola|Relaciones humanas en contextos laborales",
        "Tecnología de Riegos en Zonas Áridas|Enfermedades Agrícolas y Malezas|Cultivo Hortícola Bajo Invernadero|Administración de Procesos Agrícolas|"
        "Innovación y emprendimiento",
        "Post Cosecha Hortofrutícola|Normativa de Calidad e Inocuidad|Semillas: producción, genética y calidad|Cultivos sin suelo|Taller de Asesoría Predial",
        "Metodología de Elaboración de Informe de Práctica"]),
    ("902", TNS + "ESTETICA Y COSMETOLOGIA CON MENCION EN MASOTERAPIA", ARICA + "9_malla_curricular_estetica_y_cosmetologia_mencion_masoterapia_nueva.pdf", [
        "Anatomía y fisiología del sistema tegumentario y anexos|Química cosmética|Técnicas de manicura|Técnicas de pedicura|Taller de primeros auxilios" + DDHH,
        "Fundamentos y técnicas de la cosmetología|Taller de masajes y terapias corporales|Depilación estética mecánica|Nutrición y estética|"
        "Comunicación efectiva con enfoque al cliente",
        "Taller de involución cutánea|De masoterapia linfática y reductiva|Técnicas de maquillaje|Previsión de riesgos en salud|De herramientas computacionales",
        "Tratamientos faciales avanzados|Tratamientos corporales avanzados|Norma y legislación sanitaria|Gestión y administración de centros de estética|"
        "Taller de calidad, emprendimiento, empleabilidad e innovación",
        "Metodología Elaboración de informe de práctica"]),
    ("902", TNS + "FABRICACION Y MONTAJE DE ESTRUCTURAS METALICAS", ARICA + "10_malla_curricular_fabricacion_y_montaje_estructuras_metalicas_nueva.pdf", [
        "Planos y cubicaciones de construcciones metálicas|Prevención de riesgos y tratamiento de residuos en construcciones metálicas|Dibujo asistido AutoCAD|"
        "Mantenimiento de equipos de construcciones metálicas|Tecnología de los materiales" + DDHH,  # Tecnología is printed twice
        "Soldadura y corte I|Trazados en construcciones metálicas|Dibujo técnico de construcciones metálicas|Fabricación de estructuras metálicas livianas|"
        "Cálculo estructural con recursos tecnológicos|Control de calidad de construcciones metálicas",
        "Comunicación efectiva|Protección de estructuras metálicas|Presupuesto y valoración de proyectos de construcciones metálicas|Soldadura y corte II|"
        "Inglés técnico|Montaje en construcciones metálicas I",
        "Fabricación de estructuras metálicas pesadas|Montaje en construcciones metálicas II|Soldadura y corte III",
        "Metodología Elaboración de informe de práctica"]),
    ("902", TNS + "GESTION DE COMERCIO EXTERIOR", ARICA + "11_malla_curricular_gestion_comercio_exterior_nueva.pdf", [
        "Introducción al mercado internacional|Administración y modelos de negocios|Introducción a la contabilidad|Matemática aplicada a la empresa|"
        "Comprensión lectora" + DDHH,
        "Tratamiento aduanero|Diseño empresarial|Taller contable|Estadística empresarial|Taller de Excel empresarial I",
        "Negociación exterior y tratados|Fundamentos de la normativa internacional|Análisis de ambiente empresarial|Costos y presupuestos|"
        "Inglés con enfoque al negocio I|Taller de Excel empresarial II",
        "Taller de exportaciones e importaciones|Taller de análisis empresarial|Taller financiero|Inglés con enfoque al negocio II|Taller de Excel empresarial III",
        "Metodología Elaboración de informe de práctica"]),
    ("902", TNS + "INFORMATICA Y APLICACIONES TECNOLOGICAS", ARICA + "13_malla_curricular_informatica_y_apps_tecnologicas_nueva.pdf", [
        "Introducción a la base de datos|Introducción a la programación|Soporte hardware/software y sistema operativo|Técnicas de desarrollo de software|"
        "Comunicación oral y escrita|Lógica y matemática computacional" + DDHH,
        "Taller de base de datos|Desarrollo de sistemas web dinámicos|Administración de servidores y sistemas operativos libres|"
        "Tecnologías de conectividad y redes|Tecnologías web|Ofimática I",
        "Desarrollo de sistemas con herramientas privadas|Administración de servidores y sistemas operativos Windows|Enrutamiento de la información|"
        "Tecnologías móviles|Inglés I",
        "Ética profesional informática|Taller de proyecto informático|Ofimática II|Inglés II",
        "Metodología Elaboración de informe de práctica"]),
    ("902", TNS + "OBRAS CIVILES", ARICA + "14_malla_curricular_obras_civiles_nueva.pdf", [
        "Interpretación de planos|Materiales de construcción|Aspectos normativos de la construcción|Álgebra y geometría|Sistemas constructivos I|"
        "Habilidades de comunicación en las obras" + DDHH,
        "Cubicación, precio unitario y presupuesto|Tecnología del hormigón|Tecnología del acero|Obras viales|Sistemas constructivos II|Taller AutoCAD",
        "Taller de programación de obras|Obras de construcción de hormigón armado|Obras de construcción en acero estructural|Laboratorio de obras viales I|"
        "Topografía|Taller BIM",
        "Administración de obras|Taller de obras de hormigón armado|Taller de construcción de obras de acero|Laboratorio de obras viales II|"
        "Protocolo de seguridad|Supervisión de obras y aseguramiento de la calidad en la construcción",
        "Metodología Elaboración de informe de práctica"]),
    ("911", TNS + "AUTOMATIZACION, MECATRONICA Y ROBOTICA", VALPO + "wp-content/uploads/2024/10/AUTOMATIZACION-MECATRONICA-Y-ROBOTICA.pdf", [
        "Montaje industrial|Electricidad básica y fundamentos de electrónica|Sistemas de ERNC" + CIV_DE + TIC + ING[0],
        "Mantención de equipos y sistemas industriales|Electrónica análoga y digital|Comunicación de datos|Generación de ERNC avanzado" + SEG + ING[1],
        "Hidráulica y neumática|Instrumentación industrial|Control industrial básico" + INN + SUS + ING[2],
        "Automatización y robótica avanzada|Puesta en marcha de sistemas y equipos|Comunicación industrial avanzada|Control industrial avanzado"
        + NEG + EMP + "|ESP"]),
    ("911", TNS + "CONSTRUCCION", VALPO + "archivos/mallas2023/CONSTRUCCION.pdf", [
        "Lectura de planos en 2D y 3D|Taller de obra gruesa|Materiales de construcción|Taller de simulación estructural" + SEG + TIC + ING[0],
        "Taller de cubicación, presupuesto y estudio de propuestas|Taller de terminaciones|Prevención de riesgos en la construcción|Taller de hormigón|"
        "Taller de topografía" + CIV + ING[1],
        "Planificación y control de partidas en obras de construcción|Instalaciones sanitarias|Obras portuarias|Obras viales" + SUS + INN + ING[2],
        "Metodología BIM aplicada a proyectos|Construcción circular|Instalaciones eléctricas y gas|Mantención y operación de obras portuarias"
        + EMP + NEG + ING[3],
        "Nuevas tendencias en construcción"]),
    ("911", TNS + "ELECTRICIDAD Y ENERGIAS", VALPO + "wp-content/uploads/2026/01/ELECTRICIDADYENERGIAS_2026.pdf", [
        "Circuitos eléctricos 1|Instalaciones eléctricas en BT|Diseño eléctrico asistido por computador" + SEG + TIC + ING[0],
        "Circuitos eléctricos 2|Electrónica analógica y digital|ERNC|Diseño de proyectos eléctricos en baja tensión" + CIV + ING[1],
        "Proyecto eléctrico integrado|Electrónica de potencia y accionamiento|Conversión electromecánica de la energía|"
        "Instalaciones eléctricas inteligentes e instrumentación" + SUS + INN + ING[2],
        "Redes eléctricas y subestaciones|Análisis de proyecto eléctrico|Máquinas eléctricas|Protecciones eléctricas y sistema puesta a tierra"
        + EMP + NEG + "|ESP",
        "Nuevas tendencias en electricidad"]),
    ("911", TNS + "ENFERMERIA", VALPO + "wp-content/uploads/2026/10/ENFERMERIA_2026.pdf", [
        "Microbiología y bioseguridad|Enfermería básica|Educación y salud pública|Salud y cuidados básicos|Primeros auxilios en urgencia y desastres" + SEG,
        "Enfermería en el cuidado integral del paciente|Higiene y salud|Comunicación y relaciones interpersonales|Administración de medicamentos y vacunas|"
        "Atención primaria y salud familiar" + CIV + TIC,
        "Promoción para la vida saludable|Patologías médicas y quirúrgicas|Pediatría|Salud en posta rural" + SUS + ING[0],
        "Salud mental|Atención materno infantil" + EMP + ING[1],
        "Taller de innovación y emprendimiento"]),
    ("911", "GESTION DE EMPRESAS", VALPO + "wp-content/uploads/2026/11/GESTIONDEEMPRESAS.pdf", [
        "Contabilidad y registros financieros|Economía básica|Gestión de ventas y oportunidades comerciales|Administración laboral y ciclo de vida de las personas"
        + SEG + TIC + ING[0],
        "Gestión operativa de facturación, cobranza y tesorería|Marketing y análisis de mercados|Gestión operativa de capacitación, desarrollo y beneficios"
        + CIV + SUS + ING[1],
        "Costos y presupuestos|Atención multicanal y experiencia de servicio|Abastecimiento y gestión de proveedores" + INN + ING[2],
        "Análisis financiero y reportes de gestión|Gestión de servicio y contingencias|Inventarios y operaciones logísticas" + NEG + EMP + "|ESP"]),
    ("911", "GESTION LOGISTICA", VALPO + "wp-content/uploads/2026/01/GESTIONLOGISTICA_2026.pdf", [
        "Fundamentos de la logística|Documentación y tecnología en almacenamiento|Gestión de calidad, seguridad y ambiente" + SEG + CIV + ING[0],
        "Operación de almacenamiento, transporte y distribución|Mantención preventiva de plantas y equipos|Contabilidad, costo y presupuesto|"
        "Gestión de compra e inventario" + TIC + ING[1],
        "Estadística y control de pérdidas|Logística en centros de distribución y transferencia|Operación de carga fragmentada y contenedores"
        + INN + SUS + ING[2],
        "Gestión documental carga fragmentada|Control de gestión|Optimización de operaciones con ERP" + NEG + EMP + ING[3],
        "Nuevas tendencias en gestión logística"]),
    ("911", "GESTION PUBLICA", VALPO + "wp-content/uploads/2026/01/GESTIONPUBLICA_2026.pdf", [
        "Aplicaciones cuantitativas para la gestión pública|Gobierno y administración del estado|Comunicación efectiva en la gestión pública" + TIC,
        "Contabilidad gubernamental|Derecho público y administrativo|Recursos humanos y gestión de personas",
        "Compras públicas|Políticas públicas y desarrollo social|Control de gestión" + SUS + SEG + ING[0],
        "Rol del funcionario público|Formulación y evaluación de proyectos públicos, sociales y comunitarios|Control de procesos y procedimientos públicos"
        + EMP + CIV + ING[1],
        "Taller de innovación y emprendimiento"]),
    ("911", TNS + "INFORMATICA CON MENCION EN CIBERSEGURIDAD", VALPO + "wp-content/uploads/2026/11/INFORMATICA-MENCION-CIBERSEGURIDAD.pdf", [
        "Programación segura de componentes de software|Modelamiento y consulta de base de datos|Infraestructura y redes seguras" + SEG + TIC + ING[0],
        "Integración, pruebas y despliegue seguro|Protección, respaldo y recuperación de datos|Diagnóstico y soporte de servicios tecnológicos"
        + CIV + SUS + ING[1],
        "Implementación de controles de seguridad|Monitoreo y clasificación de eventos de ciberseguridad|Coordinación de soporte y niveles de servicio"
        + INN + ING[2],
        "Análisis de vulnerabilidades y remediación|Respuesta inicial y recuperación de incidentes|Administración operativa segura de nube e identidades"
        + NEG + EMP + "|ESP"]),
    ("911", "GESTION EN OPERACIONES PORTUARIAS", VALPO + "archivos/mallas2023/GESTIONENOPERACIONESPORTUARIAS.pdf", [
        "Protocolos de comunicación en faenas portuarias|Procesos logístico - portuarios|Salud y seguridad ocupacional en faenas portuarias|"
        "Tipos y transferencias de carga" + CIV + TIC + ING[0],
        "Equipos y maquinarias portuarias|Control de faenas para importación y exportación|Legislación aduanera en operaciones portuarias|"
        "Manejo y transferencia de mercancías peligrosas" + SEG + ING[1],
        "Organización y distribución de carga|Logística en almacén portuario|Transporte en faenas logístico - portuarias" + INN + SUS + ING[2],
        "Supervisión de equipos y faenas portuarias|Planificación en faenas portuarias|Operación de consolidado y desconsolidado de contenedores"
        + NEG + EMP + "|ESP",
        "Nuevas tendencias en gestión portuaria"]),
    ("911", TNS + "GESTION INDUSTRIAL Y MANTENIMIENTO PREDICTIVO", VALPO + "wp-content/uploads/2024/10/GESTION-INDUSTRIAL-Y-MANTENIMIENTO-PREDICTIVO.pdf", [
        "Técnicas de mantenimiento de paneles solares|Circuitos eléctricos|Mantenimiento de sistemas e infraestructura industrial|"
        "Lectura de manuales e interpretación de planos" + CIV_DE + TIC + ING[0],
        "Mantenimiento de sistemas de energía renovable|Planificación y control de mantenimiento|Mantenimiento de sistemas hidráulicos y neumáticos|"
        "Metrología industrial" + SEG + ING[1],
        "Gestión de confiabilidad|Mantenimiento de sistemas electrohidráulicos y electroneumáticos|Mantenimiento de máquinas y equipos industriales"
        + INN + SUS + ING[2],
        "Ultrasonido y termografía para el mantenimiento predictivo|Análisis y vibraciones en máquinas y equipos industriales|Gestión de calidad|"
        "Técnicas de puesta en marcha de equipos industriales" + NEG + EMP + "|ESP"]),
    ("918", "ADMINISTRACION DE EMPRESAS", LAGOS + "01/ADMINITRACION-EMPRESAS.pdf", [
        "Administración de empresas|Matemática y resolución de problemas|Entorno económico|Tecnología de la información I" + COM,
        "Comercialización|Estadística aplicada|Contabilidad general|Tecnología de la información II" + HAB + CIU,
        "Legislación comercial|Herramientas de control de gestión|Costo y presupuesto|Gestión de personas|Inglés empresarial I|"
        "Tecnologías de la información aplicadas a la administración" + EQUIPO,
        "Modelo de negocios y emprendimiento|Gestión de calidad|Análisis financiero|Legislación laboral|Inglés empresarial II|Sistema ERP"]),
    ("918", "ADMINISTRACION PUBLICA", LAGOS + "01/ADMINISTRACION-PUBLICA.pdf", [
        "Derecho administrativo|Administración y gestión pública|Finanzas Públicas|Tecnologías de la información I" + CIU + EQUIPO,
        "Institucionalidad pública en Chile|Administración Presupuestaria del estado|Gestión de personas en el sector público|"
        "Matemática y estadística para la gestión de datos|Tecnologías de la información II" + COM,
        "Políticas públicas|Transformación digital del estado|Sistemas de información y procesos|Gestión de compras públicas I|"
        "Gestión de personas en la era digital|Gestión de datos en Excel I",
        "Ejecución de políticas y programas públicos|CGU+Plus ERP|Diseño de procesos administrativos en SIMPLE|Gestión de compras públicas II|"
        "Gobierno abierto|Gestión de datos en Excel II"]),
    ("918", "EDIFICACION", LAGOS + "01/EDIFICACION.pdf", [
        "Introducción al dibujo en construcción|Introducción a la construcción|Matemática y resolución de problemas|Higiene, seguridad y medio ambiente|"
        "Tecnologías de la información I" + COM,
        "Dibujo en construcción e interpretación de planos|Taller de materiales, maquinarias y herramientas de construcción|Geometría aplicada|Topografía|"
        "Tecnologías de la información II" + HAB + CIU,
        "Aplicación de metodología BIM|Mecánica de suelos|Presupuestos, costos y cubicaciones|Obras Viales y de infraestructura|Tecnología del hormigón|"
        "Gestión del tiempo y trabajo en equipo",
        "Administración y control de obras|Instalaciones domiciliarias de agua potable y alcantarillado|Resistencia de estructuras y materiales|"
        "Instalaciones eléctricas y de gas|Legislación de la construcción|Jefatura y control de obra"]),
    ("918", "EDUCACION DE PARVULOS MENCION EN INGLES PARA PARVULOS", LAGOS + "01/PARVULO-INGLES.pdf", [
        "Introducción a la educación parvularia|Psicología del desarrollo|Salud, bienestar y protocolos en la primera infancia|"
        "Matemáticas y resolución de problemas|Tecnología de la información I" + COM,
        "Curriculum de la educación parvularia|Psicología del aprendizaje|Neurodiversidad en educación inicial|Tecnología de la información II" + HAB + CIU,
        "Inglés aplicado a la educación parvularia I|Estimulación motora de la educación inicial|Modalidades curriculares en educación parvularia|"
        "Taller de Educación Musical|Trabajo con familia y comunidad|Lenguaje educacional inicial" + EQUIPO,
        "Inglés aplicado a la educación parvularia II|Interculturalidad e inclusión|Prevención de riesgos, seguridad e higiene escolar|"
        "Lenguajes artísticos del párvulo|Estimulación del pensamiento lógico|Taller de expresión corporal y teatro"]),
    ("918", "EDUCACION ESPECIAL Y DIFERENCIAL", LAGOS + "01/EDUCACION-ESPECIAL-Y-DIFERENCIAL.pdf", [
        "Psicología del desarrollo I|Educación especial en Chile|Musicoterapia en la educación especial|Matemáticas y resolución de problemas|"
        "Tecnología de la información I" + COM,
        "Curriculum y evaluación diagnóstico en educación especial|Psicología del aprendizaje y neurociencias aplicado al aprendizaje|"
        "Psicología del desarrollo II|Estimulación del pensamiento lógico|Tecnología de la información II" + HAB + CIU,
        "Metodología y estrategias de aprendizaje en estudiantes con NEE|Lengua de señas chilenas y aprendizaje escolar|Trastorno específico del lenguaje|"
        "Sistema familiar y redes de apoyo|Discapacidad intelectual y neurodiversidades" + EQUIPO,
        "Discapacidad motora|Metodologías y estrategias del desarrollo del cálculo y para estudiantes con NEE|"
        "Metodologías y estrategias del desarrollo de la lecto-escritura para estudiantes con NEE|Discapacidad visual|"
        "Prevención de riesgos, seguridad e higiene escolar|Gestión de centros educativos"]),
    ("918", "ELECTRICIDAD, ELECTRONICA Y AUTOMATIZACION", LAGOS + "01/ELECTRONICA.pdf", [
        "Análisis de circuitos CC|Matemática aplicada a la electricidad I|Instalaciones eléctricas de baja tensión|Tecnologías de la información I" + CIU + EQUIPO,
        "Análisis de circuitos CA|Sistemas puesta a tierra|Proyectos eléctricos I|Comandos eléctricos industriales|Tecnologías de la información II" + COM,
        "Protecciones eléctricas aplicadas|Automatización industrial I|Proyectos eléctricos II|Electrónica y robótica aplicada|Inglés técnico",
        "Neumática e hidráulica|Automatización industrial II|Instalaciones eléctricas inteligentes|Mantenimiento de máquinas e instalaciones eléctricas|"
        "Gestión del riesgo y medio ambiente|Sistemas fotovoltaicos"]),
    ("918", "INFORMATICA MENCION EN CIBERSEGURIDAD", LAGOS + "01/INFORMATICA-EN-CIBERSEGURIDAD.pdf", [
        "Algebra para TI|Arquitectura de computadores|Tecnologías de la información" + CIU + EQUIPO,
        "Gestión de proyectos informáticos|Programación básica|Base de datos relacionales|Conceptos técnicos de informática" + COM,
        "Seguridad preventiva|Seguridad de redes y periféricos|Hacking ético|Riesgo TI|Seguridad humana y física",
        "Respuesta a incidentes e informática forense|Programación segura|Seguridad IoT / OT|Threat hunting|Comunicación de riesgos"]),
    ("918", "MANTENIMIENTO INDUSTRIAL", LAGOS + "01/MANTENIMIENTO-INDUSTRIAL.pdf", [
        "Tecnología y sistemas de procesos industriales|Dibujo técnico e interpretación de planos|Normativa de higiene, seguridad y medioambiente|"
        "Matemática y resolución de problemas|Tecnologías de la información I" + COM,
        "Mecanismo de transmisión|Elementos de máquinas|Física mecánica|Electricidad industrial|Tecnologías de la información II" + HAB + CIU,
        "Taller de mantenimiento electromecánico I|Turbo máquinas|Operación de taller y soldadura|Sistemas automatizados|Mecánica de fluidos|"
        "Gestión del tiempo y trabajo en equipo",
        "Taller de mantenimiento electromecánico II|Sistemas térmicos y de refrigeración industrial|Sistemas hidráulicos y neumáticos|"
        "Taller de sistemas automatizados|Mantenimiento 4.0|Gestión del mantenimiento y calidad"]),
    ("918", "OPERACIONES LOGISTICAS", LAGOS + "04/OPERACIONES-LOGISTICAS.pdf", [
        "Introducción a operaciones logísticas|Matemáticas y resolución de problemas|Administración General|Tecnología de la información I" + COM,
        "Cadena de suministros|Operaciones de abastecimiento y compras|Estadística descriptiva para la logística|"
        "Operaciones de almacenamiento e inventario|Tecnologías de la información II" + HAB + CIU,
        "Herramientas tecnológicas para la Logística|Gestión de transporte y distribución|"
        "Procesos, calidad y mejora continua, aplicado a la logística|Administración de negocios" + EQUIPO,
        "Seguridad y medio ambiente|Proyecto logístico integral|Logística internacional|Operación portuaria|Taller sistemas ERP|"
        "Innovación y emprendimiento (I+E)"]),
    ("908", TNS + "ADMINISTRACION DE SISTEMAS LOGISTICOS", ANTOF + "ADMINISTRACION-DE-SISTEMAS-LOGISTICOS_2025.pdf", [
        "Planificación del aprovisionamiento|Procesos de control de proveedores y contratos|Introducción a la administración logística" + MAT + OFI + ORAL,
        "Organización de almacenes y bodegas|Control de inventario|Hojas de cálculo aplicadas a la administración" + INT1 + GEN + RES,
        "Transporte de larga distancia|Control de operaciones de bodegaje|Sistemas informáticos de logística|Fundamentos contables" + ETI + IMP,
        "Gestión de operaciones de la cadena logística|Gestión de flotas y rutas de distribución|Gestión de riesgos de la cadena logística|"
        "Proceso de cálculo de costos y presupuestos" + INT2 + INO]),
    ("908", TNS + "ADMINISTRACION PUBLICO PRIVADA", ANTOF + "ADMINISTRACION-PUBLICA-PRIVADA_2025.pdf", [
        "Administración general|Contabilidad|Fundamentos de la economía" + MAT + OFI + ORAL,
        "Gestión administrativa privada|Contabilidad para la gestión|Introducción al derecho administrativo" + INT1 + GEN + RES,
        "Administración de recursos humanos|Costos y presupuestos|Sistema de gestión de calidad|Fundamentos tributarios" + ETI + IMP,
        "Administración de operaciones|Aspectos generales de las políticas públicas|Compras públicas|Finanzas" + INT2 + INO]),
    ("908", TNS + "EDUCACION DIFERENCIAL E INCLUSION", ANTOF + "EDUCACION-DIFERENCIAL-E-INCLUSION_2025.pdf", [
        "Introducción a la educación inclusiva|Psicología del desarrollo|Curriculum nacional" + MAT + OFI + ORAL,
        "Neurociencias del aprendizaje|Estrategias didácticas para el aprendizaje del lenguaje|Diseño universal de aula I" + INT1 + GEN + RES,
        "Estrategias didácticas para el aprendizaje de las matemáticas|Comunicación inclusiva I y lenguaje de señas|Diseño universal de aula II|"
        "Adecuación curricular para NEE transitoria" + ETI + IMP,
        "Estrategias de primeros auxilios en NEE|Comunicación inclusiva II y lenguaje en Braille|"
        "Estrategias de contención conductual individual y grupal|Adecuación curricular para NEE permanentes" + INT2 + INO]),
    ("908", TNS + "EDUCACION PARVULARIA", ANTOF + "EDUCACION-PARVULARIA_2025.pdf", [
        "Fundamentos de la educación parvularia|Pedagogía y neuroaprendizaje|Principios de matemáticas en el ámbito de la educación|"
        "Psicología del desarrollo" + OFI + ORAL,
        "Metodología del aprendizaje infantil y sus principios|Bases curriculares en educación parvularia I|Atención a la diversidad e inclusión"
        + INT1 + GEN + RES,
        "Estrategias para el desarrollo de las matemáticas|Bases curriculares en educación parvularia II|"
        "Creatividad y recursos educativos con las TICS integradas|Lenguaje artístico integrado" + ETI + IMP,
        "Estrategias para el desarrollo del lenguaje oral y escrito|Corporalidad, movimiento y juego en educación infantil|"
        "Proyecto educativo e innovación pedagógica|Salud y cuidado integral infantil" + INT2 + INO]),
    ("908", TNS + "ELECTRICIDAD Y ENERGIA RENOVABLE", ANTOF + "ELECTRICIDAD-Y-ENERGIAS-RENOVABLES_2025.pdf", [
        "Inglés I|Aplicación software y TIC|Física eléctrica para energías renovables|Normas y planos eléctricos" + LOG + CTE,
        "Inglés II|Cálculo|Seguridad y autocuidado|Instalaciones y protecciones eléctricas (C)|Instalación y montaje de sistemas de energías renovables",
        "Inglés III|Electrónica de potencia para energías renovables|Instalaciones de protecciones eléctricas (B) y eficiencia energética|"
        "Mantenimiento eléctrico",
        "Instrumentación, control y máquinas eléctricas|Instalación y mantenimiento de plantas fotovoltaicas|Proyectos en eficiencia energética"]),
    ("908", TNS + "ENFERMERIA", ANTOF + "ENFERMERIA_2025.pdf", [
        "Inglés I|Pensamiento lógico matemático|Herramientas tecnológicas|Orientación profesional y bioética del TENS|Modelo de atención en salud|"
        "Elementos de morfofisiología del cuerpo humano",
        "Inglés II|Comunicación trabajo en equipo|Estrategias de salud digital|Principios básicos de farmacología|"
        "Gestión del cuidado en la atención primaria en salud|Técnicas de primeros auxilios y prevención de riesgos|"
        "Prevención de infecciones asociadas a la atención en salud",
        "Inglés III|Promoción y prevención en salud|Administración de medicamentos|Salud mental|Técnicas de cuidados básicos de enfermería",
        "Inglés IV|Cuidados de enfermería en la población infantil y adolescente|Cuidados de enfermería en el adulto mayor|"
        "Cuidados de enfermería de la mujer y el recién nacido|Cuidados de enfermería médico - quirúrgica"]),
    ("908", TNS + "MANTENIMIENTO ELECTROMECANICO", ANTOF + "MANTENIMIENTO-ELECTROMECANICO_2025.pdf", [
        "Inglés I|Herramientas computacionales|Higiene y seguridad|Interpretación de planos electromecánicos|Análisis de circuitos" + LOG + CTE,
        "Inglés II|Estadística aplicada|Técnicas de mantenimiento|Fundamentos mecánicos y elementos de máquinas|"
        "Fundamentos eléctricos y máquinas eléctricas|Metrología electromecánica|Sensores y actuadores",
        "Inglés III|Mantenimiento avanzado de sistemas eléctricos de equipos móviles|Mantenimiento avanzado de sistemas mecánicos de equipos móviles|"
        "Neumática e hidráulica|PLC y sistemas de control",
        "Inglés IV|Mantenimiento especialista sistemas eléctricos equipos móviles|Mantenimiento especialista sistemas mecánicos equipos móviles|"
        "Electroneumática y electrohidráulica|Gestión del mantenimiento|Diagnóstico de fallas electromecánicas"]),
    ("908", TNS + "OPERACION DE EQUIPOS MINEROS", ANTOF + "OPERACION-DE-EQUIPOS-MINEROS_2025.pdf", [
        "Inglés I|Herramientas tecnológicas|Taller de lectura e interpretación de planos" + LOG + CTE,
        "Inglés II|Fundamentos electromecánicos|Fundamentos hidráulicos neumáticos|Fundamentos de procesos y equipos mineros|"
        "Legislación, seguridad y medio ambiente en minería",
        "Inglés III|Operación de equipo cargador y retroexcavadora frontal|Operación de equipo motoniveladora y bulldozer|"
        "Operación de equipo grúa horquilla|Gestión de riesgos en operación de equipos mineros",
        "Operación de equipo camión de extracción y camión articulado dumper|Operación de equipo pala cargadora scoop|"
        "Operación de equipo jumbo de perforación|Operación de equipo perforadora|Operación de equipo pala de cable"]),
]


def filas() -> list[list]:
    return [["CHL", codigo, programa, "tecnicatura", (n + 1) // 2, f"semestre {n}", materia, direccion]
            for codigo, programa, direccion, semestres in PLANES for n, texto in enumerate(semestres, 1) for materia in texto.split("|")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
