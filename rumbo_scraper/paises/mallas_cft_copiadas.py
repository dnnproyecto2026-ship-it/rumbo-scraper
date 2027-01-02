"""Plans of studies of four Chilean CFTs whose grids are pictures, copied by hand from the document each career page links:
CFT de la Región del Maule (914), CFT Juan Bohon (257), CFT Estatal de Aysén (919)
and CFT Estatal del Biobío (915).

Biobío's grids print the same number twice in some careers ("Identidad y Cultura I" in two semesters): the repeated one is here once.
Not here: Aysén's "Sello I" to "Sello IV" (a slot, without a subject's name) and its "Titulación" (the step after the last subject).
The slips of the grids (PRESICIÓN, TRANSMICIÓN, INYECIÓN, Lesgilación...) are corrected: the verifier does not find those names, the user accepts them.

    python -m rumbo_scraper.paises.mallas_cft_copiadas SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

TNS = "TECNICO DE NIVEL SUPERIOR "
MAULE = "https://2.cftmaule.cl/wp-content/uploads/"
BOHON = "https://juanbohon.cl/wp-content/uploads/2025/10/"
BIOBIO = "https://cftestatalbiobio.cl/wp-content/uploads/2026/"
AYSEN = "https://cftestataldeaysen.cl/wp-content/uploads/"

SELLO = ("Educación cívica y cultura en valores", "Equidad, género e inclusión", "Medio ambiente y desarrollo sustentable", "Innovación")
INTEGRADOR = ("Proyecto integrador (aprendizaje basado en la indagación)", "Proyecto integrador: práctica I (aprendizaje basado en retos)",
              "Proyecto integrador: práctica II (aprendizaje basado en problemas)", "Proyecto integrador: práctica III (A + S)")
FORMACION = ("Formación I: nivelación competencias básicas", "Formación II: nivelación competencias técnicas", "Formación III: vida sana",
             "Formación IV: habilidades blandas para el futuro")


def _maule(*propias: str, integrador: tuple = INTEGRADOR, formacion: tuple = FORMACION) -> list[str]:
    comunes = zip(SELLO, propias, integrador, formacion, strict=True)
    return ["|".join(filter(None, partes)) for partes in comunes] + ["Práctica laboral", "Proceso de titulación"]


def _bohon(*propias: str, primero: str = "Comunicación Efectiva") -> list[str]:
    segundo = "Tecnologías de la Información" if primero == "Comunicación Efectiva" else "Comunicación Efectiva"
    comunes = (primero, segundo, "Taller de Habilidades Sociales", "Innovación y Creatividad")
    return [f"{p}|{c}" for p, c in zip(propias, comunes, strict=True)] + ["Práctica Laboral|Examen de Competencias"]


def _aysen(*propias: str) -> list[str]:
    return [*propias, "Trabajo de título|Práctica profesional"]


def _biobio(*propias: str, sello: tuple = ("Identidad y Cultura I", "Identidad y Cultura II", "Identidad y Cultura III", "Identidad y Cultura IV"),
            final: str = "Práctica Técnico de Nivel Superior|Informe de Práctica") -> list[str]:
    return ["|".join(filter(None, partes)) for partes in zip(propias, sello, strict=True)] + [final]


TIC = "Tecnologías de la Información"
SABERES = tuple(f"Identidad Territorial y Diálogo de Saberes {n}" for n in ("I", "II", "III", "IV"))
PLANES = [  # (institution, programme, address, a list of subjects per semester)
    ("914", TNS + "EN ADMINISTRACION DE LAS ORGANIZACIONES", MAULE + "2024/11/ador.pdf", _maule(
        "Taller de administración|Herramientas computacionales|Contabilidad básica|Taller de economía|Matemática",
        "Taller de aplicaciones informáticas I|Taller dirección de personas|Marketing digital y estratégico|Taller de legislación laboral y comercial|"
        "Matemática aplicada y estadística",
        "Taller de aplicaciones informáticas II|Taller de dirección estratégica|Taller de costos, presupuesto y control de gestión|Taller tributario",
        "Taller de herramientas tecnológicas avanzadas|Taller de finanzas aplicadas|Taller elaboración y evaluación de proyectos|"
        "Taller de compras públicas")),
    ("914", TNS + "EN ADMINISTRACION PUBLICA", MAULE + "2024/11/apu.pdf", _maule(
        "Herramientas computacionales|Matemática y estadísticas|Herramientas financieras|Organización política y administrativa del Estado|"
        "Taller de inglés|Taller de comunicación efectiva",
        "Taller de las tecnologías de la información I|Elementos de la economía|Contabilidad y presupuesto público I|"
        "Gestión administrativa del Estado|Derecho administrativo en procedimientos del sector público I|Liderazgo",
        "Taller de las tecnologías de la información II|Contabilidad gubernamental|Contabilidad y presupuesto público II|"
        "Gestión administrativa del Estado: procesos y procedimientos|Derecho administrativo en procedimientos del sector público II|"
        "Políticas públicas y modernización del Estado",
        "Taller de calidad, emprendimiento, empleabilidad e innovación|Taller elaboración y evaluación de proyectos|"
        "Gestión de calidad en la administración pública|Ética, probidad y transparencia pública|Gestión del desarrollo regional y local")),
    ("914", TNS + "AGRICOLA", MAULE + "2025/08/agri.pdf", _maule(
        "Matemáticas|Equipo y maquinaria agrícola|Fisiología y morfología vegetal|Propiedades y fertilidad de suelo|Control de plagas y enfermedades",
        "Herramientas computacionales|Fundamentos de la apicultura|Técnica en producción de plantas|Riego y fertirrigación|Horticultura",
        "Inglés aplicado I|Sistemas de conducción y poda|Cultivos y praderas|Métodos de riego|Administración y contabilidad agrícola",
        "Inglés aplicado II|Control de calidad y post cosecha|Tecnología aplicadas a la producción agrícola|"
        "Buenas prácticas agrícolas y buenas prácticas de manufactura|Control de materias primas para procesos de packing",
        formacion=(*FORMACION[:3], "Competencias personales para el futuro"))),
    ("914", TNS + "EN EDUCACION GENERAL BASICA", MAULE + "2024/11/TNS-EDUCACION-GENERAL-BASICA.pdf", _maule(
        "Matemática|Expresión oral y escrita|Convivencia escolar en aula|Psicología del desarrollo|Promoción de los derechos de los niños y niñas",
        "Herramientas computacionales|Rol del docente en contexto educativo|Técnicas básicas de primeros auxilios|"
        "Inclusión escolar y atención a la diversidad|Bases curriculares educación básica",
        "Didáctica lenguaje y comunicación|Didáctica historia, geografía y ciencias sociales|Tecnología y plataforma para el aprendizaje|"
        "Didáctica artes visuales|Taller de preparación material didáctico",
        "Didáctica matemática|Didáctica ciencias naturales|Didáctica tecnología|Didáctica música|Taller de preparación material didáctico")),
    ("914", TNS + "EN EDUCACION PARVULARIA INCLUSIVA", MAULE + "2024/11/TNS-EDUCACION-PARVULARIA-INCLUSIVA.pdf", _maule(
        "Matemática|Psicología del desarrollo|Convivencia escolar en aula|Expresión oral y escrita|Promoción de los derechos de los niños y niñas",
        "Herramientas computacionales|Desarrollo y aprendizaje en E. Parvularia|Taller de interpretación curricular para la E. Parvularia|"
        "Inclusión y atención a la diversidad en E. Parvularia|Técnicas básicas de primeros auxilios",
        "Tecnología y plataforma para el aprendizaje|Taller desarrollo del lenguaje inicial|Comunicación integral: lenguaje verbal y artístico|"
        "Sala cuna y atención temprana|Desarrollo personal y social en E. Parvularia",
        "Taller expresión artística y musical|Taller de apoyo al proceso de enseñanza - aprendizaje NT1 y NT2|"
        "Exploración del entorno natural y sociocultural|Didáctica de la expresión psicomotriz|"
        "Taller de pensamiento matemático y resolución de problemas")),
    ("914", TNS + "EN EDUCACION DIFERENCIAL E INCLUSIVA", MAULE + "2024/11/TNS-EDUCACION-DIFERENCIAL-E-INCLUSIVA.pdf", _maule(
        "Matemática|Psicología del desarrollo|Convivencia escolar en aula|Expresión oral y escrita|Promoción de los derechos de los niños y niñas",
        "Herramientas computacionales|Taller expresión artística y musical|Técnicas básicas de primeros auxilios|"
        "Inclusión escolar y atención a la diversidad|Interpretación curricular para la educación básica",
        "Tecnología y plataforma para el aprendizaje|Modelos de apoyo para la discapacidad intelectual|Creación de material didáctico adaptado|"
        "Comunicación inclusiva (lengua de señas)|N.E.E. permanentes y transitorias",
        "Diseño universal para el aprendizaje|Modelos de apoyo para trastornos del lenguaje|Comunicación inclusiva (lenguaje braille)|"
        "N.E.E. sensoriales y motoras")),
    ("914", TNS + "EN ELECTRICIDAD MENCION ENERGIAS RENOVABLES", MAULE + "2024/11/TNS-ELECTRICIDAD.pdf", _maule(
        "Matemática|Tecnología de los materiales eléctricos|Electricidad|Taller I de electricidad|Inglés",
        "Gestión empresarial|Fundamentos de computación|Electrotecnia|Taller II de circuitos eléctricos|Seguridad y normativa técnica eléctrica",
        "Accionamientos industriales|Maquinarias eléctricas|Instalaciones eléctricas I|Taller III de instalaciones industriales|"
        "Preservación del medio ambiente",
        "Protecciones eléctricas|Luminotecnia|Instalaciones eléctricas II|Taller IV de circuitos de control y fuerza|"
        "Dispositivos eléctricos y electrónicos")),
    ("914", TNS + "EN ENFERMERIA", MAULE + "2024/11/TNS-ENFERMERIA.pdf", _maule(
        "Matemática|Técnicas de enfermería básicas|Taller de técnicas de enfermería|Anatomía y fisiología|Atención de primeros auxilios|"
        "Bioseguridad en salud",
        "Herramientas computacionales|Administración de medicamentos|Taller de administración de medicamentos|Prevención y promoción de la salud|"
        "Salud familiar y comunitaria",
        "Atención en salud al adulto mayor|Enfermería médico quirúrgico|Taller enfermería médico quirúrgico|Salud mental|"
        "Atención maternal y neonatal",
        "Gestión en salud|Atención de enfermería en urgencias|Taller de atención de enfermería en urgencias|Salud rural|"
        "Atención de salud infantil y adolescente",
        integrador=("", "Práctica clínica I: ELEAM", "Práctica clínica II: CESFAM", "Práctica clínica III: intrahospitalaria"))),
    ("914", TNS + "EN INFORMATICA", MAULE + "2024/11/TNS-INFORMATICA.pdf", _maule(
        "Matemática|Herramientas computacionales|Fundamentos de la informática y la computación|Introducción a la programación|"
        "Instalación y configuración de equipos informáticos",
        "Redes y seguridad|Administrador de base de datos|Inglés aplicado I|Programación I|Sistemas operativos",
        "Mantención de redes|Desarrollo de software / Gestión de contenidos web|Inglés aplicado II|Programación II",
        "Seguridad informática|Ambientes virtuales y redes sociales|Administración y servicio al cliente|Programación III")),
    ("914", TNS + "EN LOGISTICA", MAULE + "2024/11/TNS-LOGISTICA.pdf", _maule(
        "Gestión de proveedores y abastecimiento|Herramientas computacionales|Operaciones logísticas|Normas de seguridad, medio ambiente y calidad|"
        "Matemática",
        "Gestión de abastecimiento e inventario|Taller de aplicaciones informáticas I|Control de distribución|Control y procedimiento documental|"
        "Matemática aplicada y estadística",
        "Inglés aplicado a la logística|Taller de aplicaciones informáticas II|Gestión de ruta|Recepción y servicio al cliente",
        "Servicio de flota|Taller de herramientas tecnológicas avanzadas|Supervisión de operaciones logísticas|Control de gestión")),
    ("914", TNS + "EN MANTENCION Y REPARACION DE MAQUINARIA PESADA",
     MAULE + "2024/11/TNS-MANTENCION-Y-REPARACION-DE-MAQUINARIA-PESADA.pdf", _maule(
        "Matemática|Mecánica y mantenimiento de motores|Introducción a la hidráulica y neumática|Inglés aplicado a la mecánica|"
        "Herramientas de precisión",
        "Taller de física aplicada y electricidad|Introducción a las transmisiones|Dirección y suspensión de frenos|Uso de herramientas de diagnóstico|"
        "Herramientas computacionales",
        "Taller de sistema de lubricación|Taller de sistema de tracción o transmisión|Taller de electricidad aplicada|"
        "Taller de diagnóstico, equipos pesados y agrícolas",
        "Sistema de gestión, mantenimiento y orientación al cliente|Taller de motores y maquinaria agrícola|Taller de chasis, seguridad y confort|"
        "Taller de sistema inyección a diesel")),
    ("914", TNS + "EN MECANICA AUTOMOTRIZ", MAULE + "2024/11/TNS-MECANICA-AUTOMOTRIZ.pdf", _maule(
        "Matemática|Herramientas de precisión|Mecánica y mantenimiento de motores|Inglés (aplicado a la mecánica)|"
        "Introducción a la hidráulica y neumática",
        "Taller de física aplicada y electricidad|Introducción a las transmisiones|Herramientas computacionales|Uso de herramientas de diagnóstico|"
        "Dirección, suspensión y frenos",
        "Taller práctico electricidad|Taller de transmisiones|Taller motos y equipos menores|Taller electrónica",
        "Taller electromovilidad|Seguridad en la industria, sistemas de gestión y mantenimiento automotriz|Taller autotrónica|"
        "Taller de sistemas de inyección")),
    ("914", TNS + "EN VETERINARIA", MAULE + "2024/11/malla-veterinaria.pdf", _maule(
        "Herramientas computacionales|Matemáticas|Técnicas de enfermería general|Taller de ciencias básicas|Anatomía y fisiología animal|"
        "Producción agropecuaria con identidad cultural",
        "Comunicación efectiva con enfoque al cliente|Asistencia clínica de animales|Nutrición y producción animal|Patología animal|"
        "Calidad e inocuidad alimentaria",
        "Administración y contabilidad|Asistencia clínica en laboratorio|Reproducción animal|Farmacología veterinaria|"
        "Tecnología alimentaria pecuaria|Estética y cuidado animal",
        "Asistencia clínica en pabellón|Manejo y control de plagas|Administración de medicamentos y vacunas|Producción de forraje y alimentación|"
        "Tenencia responsable")),
    ("257", "ADMINISTRACION DE PROCESOS MINEROS", BOHON + "pmi_malla_admision.pdf", _bohon(
        "Introducción a los Procesos Mineros|Seguridad, Salud y Medio Ambiente en Minería|Administración General|"
        "Herramientas Digitales para la Gestión Administrativa|Matemática Básica",
        "Administración de Bodegas e Inventarios|Gestión de Operaciones Mineras|Portafolio Certificación de Competencias|"
        "Logística y Cadena de Suministro en Minería|Sistemas ERP en la Gestión Minera",
        "Liderazgo e Inclusión en Contextos Mineros|Gestión de Proyectos en Minería|Sistema de Gestión de Calidad en Minería|"
        "Gestión de Recursos Humanos y Remuneraciones|Sustentabilidad y Sostenibilidad en Minería",
        "Sistemas de Control y Monitoreo de Procesos Mineros|Legislación Laboral y Seguridad Social|Formulación y Evaluación de Proyectos Mineros|"
        "Ética Profesional y Responsabilidad Social en Minería|Inglés Técnico")),
    ("257", "ASISTENTE DE EDUCACION DIFERENCIAL", BOHON + "aed_malla_admision.pdf", _bohon(
        "Introducción a la Educación Especial|Desarrollo Humano y Ciclos Vitales|Políticas y Legislación de Inclusión y Diversidad|"
        "Curriculum Educativo|Diversidad e Inclusión Social",
        "Adaptaciones Curriculares y Acceso al Aprendizaje|Inglés Técnico|Autonomía y Habilidades para la Vida|"
        "Manejo de Conducta y Habilidades Socioemocionales|Materiales Didácticos y Tecnologías de Apoyo",
        "Taller de Psicomotricidad y Sensorialidad|Ética y Rol Profesional|Planificación Didáctica y Estrategias Evaluativas|"
        "Neurodiversidad y Neurodivergencia|Familia y Comunidad",
        "Técnicas de Manejo de Grupo|Evaluación Psicopedagógica y Funcional|Gestión y Planificación de Proyectos de Inclusión|"
        "Aprendizaje Visible y Diversidad en el Aula|Pasantía de Trabajo Multidisciplinar")),
    ("257", "COSMETOLOGIA", BOHON + "cos_malla_admision_10022025-scaled-1.pdf", _bohon(
        "Cosmetología Básica|Química Cosmética|Teoría del Color y Visagismo|Anatomofisiología General|Asepsia y Bioseguridad",
        "Taller de Cosmetología|Primeros Auxilios|Taller de Maquillaje|Anatomofisiología Aplicada a la Cosmetología|Técnicas de Cuidado de Manos y Uñas",
        "Taller de Alteraciones Cutáneas|Taller de Cejas y Pestañas|Taller de Caracterización y Maquillaje Artístico|Electrocosmética|"
        "Taller de Manicura y Pedicura",
        "Taller Integrado de Cosmetología|Taller de Epilación|Asesoría de Imagen|Psicología General y Atención al Cliente|"
        "Taller de Manicura Acrílico y Gel", primero=TIC)),
    ("257", "ELECTRICIDAD Y ELECTRONICA INDUSTRIAL", BOHON + "eei_malla_admision_10022025-scaled-1.pdf", _bohon(
        "Electricidad en Corriente Continua|Matemática Básica|Física Aplicada a la Electricidad|"
        "Diseño e Interpretación de Planos Eléctricos y Electrónicos|Prevención de Riesgos Eléctricos",
        "Electricidad en Corriente Alterna|Instalaciones Eléctricas Domiciliaria y Comerciales|Electrónica Básica|Fundamentos de Electromecánica|"
        "Inglés Técnico",
        "Máquinas y Comandos Eléctricos I|Instalaciones Eléctricas Industriales|Electrónica Digital|Controladores Lógicos Programables (PLC)|"
        "Microprocesadores",
        "Máquinas y Comandos Eléctricos II|Protecciones y Sistemas Eléctricos|Electrónica de Potencia|Redes Industriales|Automatismo Industrial")),
    ("257", "ELECTRICIDAD Y ENERGIAS RENOVABLES", BOHON + "eer_malla_admision.pdf", _bohon(
        "Introducción a las Energías Renovables y Eficiencia Energética|Electrónica Básica|Diseño e Interpretación de Planos Eléctricos|"
        "Prevención de Riesgos Eléctricos|Física Aplicada a la Electricidad",
        "Normativa de Energías Renovables y Electricidad|Electricidad en Corriente Continua|Instalaciones Eléctricas Domiciliarias e Industriales|"
        "Termodinámica|Sistemas de Iluminación Eficiente",
        "Protecciones Eléctricas y Puesta a Tierra|Electricidad en Corriente Alterna|Montaje y Mantención de Instalaciones de Energía Fotovoltaica|"
        "Máquinas Eléctricas y Comandos|Montaje y Mantención de Instalaciones de Energía Solar Térmica",
        "Taller de Proyectos de Sistemas Eléctricos y Energías Renovables|Sistemas de Evaluación de Impacto Ambiental|"
        "Mantención de Instalaciones Eólicas|Inglés Técnico|Sistemas de Automatización", primero=TIC)),
    ("257", "ELECTROMECANICA", BOHON + "eme_malla-1-scaled-1.pdf", _bohon(
        "Sistemas Electromecánicos|Neumática e Hidráulica|Sistemas Eléctricos|Matemática Básica|Metrología Aplicada",
        "Técnicas de Diagnóstico en Sistemas Electromecánicos|Sistemas Electroneumáticos y Electrohidráulicos|Protección de Sistemas Eléctricos|"
        "Sistemas Electrónicos|Interpretación de Planos",
        "Mantenimiento Preventivo de Máquinas y Equipos Electromecánicos|Montaje de Elementos y Sistemas Electromecánicos|"
        "Circuitos de Control en Sistemas Electromecánicos|Interpretación de Manuales Técnicos|Prevención de Riesgos y Medioambiente",
        "Mantenimiento Correctivo de Sistemas Electromecánicos|Taller Integrado de Puesta en Marcha y Eficiencia Operativa|"
        "Automatización de Sistemas Electromecánicos|Gestión de Control y Monitoreo")),
    ("257", "ESTETICA INTEGRAL", BOHON + "esi_malla_admision_10022025-scaled-1.pdf", _bohon(
        "Taller de Corte I|Tricología Capilar|Primeros Auxilios|Anatomía y Fisiología Aplicada|Taller de Cejas y Pestañas",
        "Taller de Corte II|Taller de Peinado|Asepsia y Bioseguridad|Taller de Masaje de Relajación y Descontracturante|Inglés Técnico",
        "Colorimetría Capilar I|Taller de Maquillaje|Taller de Manicura|Nutrición y Vida Saludable|Psicología General y Atención al Cliente",
        "Colorimetría Capilar II|Taller de Epilación|Taller de Pedicura|Taller de Masoterapia Reductiva|Asesoría de Imagen", primero=TIC)),
    ("257", "GASTRONOMIA Y COCINA INTERNACIONAL", BOHON + "gci_malla_admision_10022025-scaled-1.pdf", _bohon(
        "Técnicas de Cocina|Técnicas de Pastelería|Seguridad Alimentaria y HACCP|"
        "Prevención de Riesgos y Primeros Auxilios en la Industria Gastronómica|Matemática Básica",
        "Taller de Cocina Industrial|Taller de Panadería|Análisis y Tecnología de los Alimentos|Taller de Servicios de Comedor y Protocolo|"
        "Inglés Técnico I",
        "Taller de Cocina Chilena y Regional|Taller de Repostería|Nutrición y Dietética|Administración de Restaurant|Inglés Técnico II",
        "Taller de Cocina Contemporánea y de Vanguardia|Taller de Pastelería Avanzada y Chocolatería|Taller de Servicio de Bar, Vinos y Coctelería|"
        "Diseño y Planificación de Eventos|Técnicas de Vanguardia Gastronómica", primero=TIC)),
    ("257", "INSTRUMENTACION, AUTOMATIZACION Y CONTROL INDUSTRIAL", BOHON + "iac_malla_admision_10022025-scaled-1.pdf", _bohon(
        "Taller de Instrumentación|Sensores y Acondicionamiento de Señales|Electricidad en Corriente Continua|Matemática Básica|"
        "Física Aplicada a la Electricidad",
        "Control de Procesos e Instrumentos|Programación de Microcontroladores Lógicos|Electrónica Básica|Transmisión y Recepción de Datos|"
        "Prevención de Riesgos Industriales",
        "Control de Procesos y Calibración|Electrónica Aplicada a la Automatización|Electricidad en Corriente Alterna|Aplicaciones PLC y HMI I|"
        "Interpretación de Planos Eléctricos P&ID",
        "Taller de Automatización y Control Industrial|Proyecto de Titulación|Máquinas y Comandos Eléctricos|Aplicaciones PLC y HMI II|"
        "Automatización Hidráulica y Neumática")),
    ("257", "LOGISTICA INDUSTRIAL", BOHON + "tli_malla_admision_10022025-scaled-1.pdf", _bohon(
        "Herramientas para Análisis Contable Básico|Administración de Personal en el Área Logística|"
        "Introducción a la Cadena de Suministros Logísticos|Inglés Técnico|Matemática Básica",
        "Herramientas Básicas de Costos y Presupuestos|Gestión de Adquisiciones y Abastecimiento|Taller de Procesos Industriales|"
        "Herramientas de Estadísticas Aplicada a la Logística|Herramientas de Excel Intermedio",
        "Gestión de Inventario|Medio Ambiente y Seguridad Industrial|Operación de Transporte y Distribución I|Operaciones de Almacenamiento|"
        "Liderazgo en Logística",
        "Control de Pérdidas|Sistemas de Gestión de Calidad|Operación de Transporte y Distribución II|Logística Internacional|"
        "Sistema de Gestión Logística", primero=TIC)),
    ("257", "MANTENIMIENTO MECANICO INDUSTRIAL", BOHON + "mmi_malla_admision_10022025.pdf", _bohon(
        "Electricidad Aplicada|Procesos Industriales|Metrología e Interpretación de Planos|Dibujo Técnico Industrial|Matemática Básica",
        "Sistemas Mecánicos, Neumáticos e Hidráulicos|Soldaduras y Técnicas de Unión|Máquinas y Herramientas|Inglés Técnico|Física Aplicada",
        "Mantención, Reparación y Manipulación de Equipos Fijos|Elementos de Máquinas|Técnicas de Supervisión|Automatización y Control Industrial|"
        "Mantenimiento Industrial",
        "Mantenimiento, Reparación y Manipulación de Equipos Móviles|Montaje y Mantenimiento Mecánico|Alineación y Balanceo|"
        "Prevención de Riesgos y Medio Ambiente|Mantenimiento Preventivo", primero=TIC)),
    ("257", "TECNICO MECANICO EN MAQUINARIA PESADA", BOHON + "mmp_malla_admision_10022025-scaled-1.pdf", _bohon(
        "Introducción a la Oleohidráulica y Neumática|Metrología|Interpretación de Planos|Electricidad Básica|Matemática Básica",
        "Sistema Oleohidráulico de Levante e Implementos|Motores de Combustión Interna|Tribología|Taller de Electricidad Aplicada|Física Mecánica",
        "Sistema Oleohidráulico de Dirección y Frenos|Control Electrónico de Motores Diesel|Inglés Técnico|Taller de Electrónica|"
        "Prevención de Riesgos y Medio Ambiente",
        "Taller Integrado de Oleohidráulica y Neumática|Sistema de Tren de Fuerza|Taller Integrado de Mantenimiento de Equipo Pesado|"
        "Operación de Maquinaria Pesada Básica|Interpretación de Manuales Técnicos", primero=TIC)),
    ("257", "TECNICO EN OPERACION Y MANTENCION DE MAQUINARIA PESADA", BOHON + "omp_malla_admision_10022025-scaled-1.pdf", _bohon(
        "Operación de Maquinaria Pesada Inicial|Sistemas Eléctricos|Metrología|Inglés Técnico|Matemática Básica",
        "Operación de Maquinaria Pesada Básica|Introducción a la Oleohidráulica y Neumática|Tribología|Sistema de Tren de Fuerza|"
        "Motores de Combustión Interna",
        "Operación de Maquinaria Pesada Intermedia|Sistema Oleohidráulica y Neumática|Mantención de Equipos Estacionarios|"
        "Prevención de Riesgos y Medio Ambiente|Sistemas Electrónicos",
        "Operación de Maquinaria Pesada Avanzada|Taller de Oleohidráulica y Neumática|Mantención de Equipos Móviles|Taller Integrado de Mecánica|"
        "Interpretación de Manuales Técnicos", primero=TIC)),
    ("257", "MINERIA Y METALURGIA", BOHON + "mme_malla_admision.pdf", _bohon(
        "Introducción a la Minería y Metalurgia|Seguridad Industrial|Máquinas y Equipos Industriales|Física|Legislación y Medioambiente",
        "Fundamentos de Perforación y Tronadura|Geomecánica Básica|Topografía aplicada a la Minería|Dibujo Técnico e Interpretación de Planos|"
        "Matemática Básica",
        "Proceso de Conminución y Concentración de Minerales|Equipos de Carguío y Transporte|Sistemas de Control y Monitoreo de Procesos Mineros|"
        "Ética Profesional y Responsabilidad Social en Minería|Herramientas Digitales para Procesos Minero-Metalúrgicos",
        "Operación y Control de Procesos de Tratamiento de Minerales|Gestión de Procesos Mineros|Liderazgo e Inclusión en Contextos Mineros|"
        "Supervisión de Operaciones Mineras|Inglés Técnico")),
    ("257", "TOPOGRAFIA", BOHON + "top_malla_admision_10022025-scaled-1.pdf", _bohon(
        "Topografía Básica|Taller de Dibujo Topográfico Digital|Matemática Básica|Trigonometría Aplicada a la Topografía|"
        "Prevención de Riesgos y Medioambiente",
        "Altimetría y Nivelación|Sistema de Información Geográfica (SIG)|Matemática Aplicada a la Topografía|Herramientas de Geología|"
        "Excel Aplicado a la Topografía",
        "Levantamiento Planimétrico|Taller de Fotogrametría|Catastro y Planificación|Taller de Cartografía y Geodesia Satelital|"
        "Herramientas Digitales Topográficas",
        "Taller de Topografía para Obras Viales|Taller de Topografía de Minas|Taller de Topografía para Construcción|Taller de Topografía Agrícola|"
        "Inglés Técnico")),
    ("919", TNS + "EN ENFERMERIA", AYSEN + "2025/07/Brochure-TNS-Enfermeria_compressed.pdf", _aysen(
        "Técnicas básicas de enfermería|Inglés básico|Procesos fisiológicos humanos|Rol del técnico nivel superior en enfermería|"
        "Herramientas matemáticas",
        "Enfermería maternoneonatal|Manejo de insumos clínicos|Biodiversidad, IAAS y REAS|Preparación y administración de medicamentos|"
        "Técnicas de primeros auxilios",
        "Enfermería del niño y el adolescente|Atención de enfermería en salud familiar y comunitaria|Salud digital|"
        "Cuidados de enfermería médico quirúrgicos|Calidad y seguridad del paciente",
        "Enfermería del adulto mayor|Promoción de la salud y prevención de la enfermedad|Salud rural|Enfermería de urgencias|"
        "Cuidados de enfermería en salud mental")),
    ("919", TNS + "EN TURISMO", AYSEN + "2025/06/Folleto-Digital-TNS-Turismo-comprimido.pdf", _aysen(
        "Introducción a la industria del turismo|Historia y geografía local|Administración general|Herramientas computacionales|Herramientas matemáticas",
        "Diseño de experiencias turísticas|Patrimonio, cultura y recursos turísticos|Servicios y productos turísticos|Inglés básico|"
        "Costos y presupuestos",
        "Taller de experiencias turísticas|Diseño y evaluación de proyectos turísticos|Política y legislación en la industria del turismo|"
        "Inglés turístico I|Gestión contable y financiera",
        "Taller integrado de turismo|Gestión de proyectos turísticos|Taller de turismo local, nacional e internacional|Inglés turístico II|"
        "Gestión comercial y márketing")),
    ("919", TNS + "EN CONSTRUCCION Y OBRAS CIVILES", AYSEN + "2025/06/Folleto-Digital-TNS-Construccion-Civil-compressed.pdf", _aysen(
        "Introducción a la construcción y a las obras civiles|Materiales de construcción|Lectura de manuales e interpretación de planos|"
        "Herramientas computacionales|Herramientas matemáticas",
        "Taller de obra gruesa|Cubicación y presupuesto|Dibujo de planos|Inglés básico|Matemáticas aplicadas a la construcción",
        "Taller de terminaciones|Instalaciones eléctricas y de gas|Taller de BIM|Inglés técnico|Topografía",
        "Taller de suelos, hormigón, maderas y acero|Instalaciones sanitarias|Taller integrado de construcción|Taller integrado de obras civiles|"
        "Legislación aplicada a la construcción y las obras civiles")),
    ("919", TNS + "EN ELECTRICIDAD", AYSEN + "2025/06/Folleto-Digital-TNS-Electricidad-compressed.pdf", _aysen(
        "Seguridad industrial y riesgos eléctricos|Introducción a los sistemas, instalaciones y proyectos eléctricos|Circuitos de corriente continua|"
        "Lectura de manuales e interpretación de planos|Herramientas matemáticas",
        "Electrónica aplicada|Instalaciones eléctricas residenciales y comerciales|Circuitos de corriente alterna|Diseño de planos eléctricos|"
        "Inglés básico",
        "Electrónica industrial|Instalaciones eléctricas industriales|Máquinas eléctricas|Protecciones eléctricas y puestas a tierra|Inglés técnico",
        "Control, automatización y programación de PLC|Proyectos eléctricos|Energías renovables y eficiencia energética|"
        "Inspección de obras eléctricas|Seguridad e higiene industrial y prevención de riesgos")),
    ("919", TNS + "EN PROCESOS ACUICOLAS", AYSEN + "2025/06/Folleto-Digital-TNS-Procesos-Acuicolas-comprimido.pdf", _aysen(
        "Introducción a la acuicultura|Administración general|Ciencias aplicadas a la acuicultura|Herramientas computacionales|Herramientas matemáticas",
        "Procesos de cultivo|Legislación vigente|Sistemas y procesos acuícolas|Herramientas estadísticas|Inglés básico",
        "Producción de peces|Administración de centros de producción acuícola I|Monitoreo y control de variables ambientales|"
        "Operaciones acuícolas I|Inglés técnico",
        "Salud de peces|Administración de centros de producción acuícola II|Sistemas de gestión de calidad|Operaciones acuícolas II|"
        "Seguridad e higiene industrial y prevención de riesgos")),
    ("919", TNS + "EN VETERINARIA Y PRODUCCION AGROPECUARIA", AYSEN + "2026/09/TNS_Veterinaria_Brochure_Corregido.pdf", _aysen(
        "Anatomía y fisiología clínica básica|Ciencias básicas (química y biología)|Cálculo general|Introducción a la veterinaria|"
        "Introducción a la producción agropecuaria",
        "Técnicas básicas de enfermería|Bioseguridad, manejo y sujeción de animales|Aplicaciones informáticas|"
        "Primeros auxilios y manejo de urgencias|Tenencia responsable de mascotas y salud pública",
        "Nutrición y alimentación animal|Introducción clínica, laboratorio y hospital|Técnicas avanzadas de enfermería|"
        "Cuidados del medio ambiente y sostenibilidad|Calidad e inocuidad alimentaria",
        "Técnicas de asistencia clínica en pabellón|Técnicas de laboratorio e imagenología|Manejo y control de plagas|Enfermedades comunes|"
        "Comunicación efectiva con tutores y equipo")),
    ("919", TNS + "EN EDUCACION DE PARVULOS Y PRIMER CICLO DE EDUCACION GENERAL BASICA",
     AYSEN + "2025/07/Brochure-TNS-Educacion-de-Parvulos.pdf", _aysen(
        "Introducción a la educación parvularia y al primer ciclo de educación general básica|Diversidad, inclusión e interculturalidad|"
        "Escuela, familia, comunidad y redes de apoyo|Psicología del desarrollo evolutivo|Herramientas computacionales",
        "Literatura infantil y teatro|Metodología y evaluación|Creatividad y recursos didácticos|Teoría del aprendizaje|Psicomotricidad infantil|"
        "Taller práctico integrativo",
        "Taller de estimulación temprana con VLPT|Aplicaciones curriculares I|Estrategias para el desarrollo del pensamiento matemático|"
        "Taller de expresión corporal y musical|Fundamentos de atención a la diversidad",
        "Estrategias para el desarrollo de las ciencias|Aplicaciones curriculares II|Estrategias para el desarrollo de la lectoescritura|"
        "Taller de expresiones artísticas|Taller de técnicas pedagógicas para la atención a la diversidad e inclusión con VLPT")),
    ("919", TNS + "EN EDUCACION DIFERENCIAL", AYSEN + "2025/07/Brochure-TNS-Educacion-Diferencial.pdf", _aysen(
        "Introducción a la educación diferencial|Psicología del aprendizaje|Diversificación curricular|Actividad física NEE|"
        "Herramientas computacionales",
        "Recursos del diseño universal de aprendizaje en sala y dinámica|Psicología del desarrollo infantil y del adolescente|"
        "Taller de recursos didácticos para la estimulación temprana|Neurociencias pedagógicas y aprendizaje|Instrumentos de evaluación|"
        "Taller práctico integrativo",
        "Discapacidad intelectual|Psicología de la adultez|Taller de recursos didácticos de las matemáticas|"
        "Escuela, familia, comunidad y redes de apoyo|Taller de estrategias para NEE derivadas a AVD",
        "Taller de estrategias para NEE derivadas a discapacidad visual|Taller de estrategias para NEE derivadas a discapacidad auditiva|"
        "Taller de recursos didácticos del lenguaje y comunicación|Estrategias de apoyo conductual y socioemocional|"
        "Trastornos del desarrollo TEL-TDH")),
    ("915", TNS + "EN ADMINISTRACION DE EMPRESAS", BIOBIO + "08/TNS-ADMINISTRACION-EMPRESAS-MALLA-2048x1366.jpg", _biobio(
        "Administración de Organizaciones|Contabilidad|Comunicación Laboral|Herramientas Digitales para la Gestión de Organizaciones|"
        "Introducción a las Matemáticas",
        "Gestión de Procesos Administrativos|Economía|Matemáticas y Análisis de Datos|Inglés Comunicativo para Negocios|Taller Integrado I",
        "Gestión de Personas|Innovación y Emprendimiento|Gestión de Operaciones|Finanzas|Derecho Empresarial",
        "Control de Gestión|Plan de Negocios|Marketing|Taller de Software de Gestión Operacional|Taller Integrado II", sello=SABERES)),
    ("915", TNS + "EN ADMINISTRACION PUBLICA", BIOBIO + "08/TNS-ADMINISTRACION-PUBLICA-MALLA-2048x1366.jpg", _biobio(
        "Aplicaciones Cuantitativas para la Gestión Pública|Gobierno y Administración del Estado|Comunicación Efectiva en la Gestión Pública|"
        "Matemáticas y Estadística Aplicada I|Taller de TIC",
        "Contabilidad Gubernamental|Derecho Administrativo y Público|Recursos Humanos y Gestión de Personas|Taller Integrado II",
        "Compras Públicas|Políticas Públicas y Desarrollo Social|Control de Gestión|Principios de Economía|Inglés I",
        "Rol del Funcionario Público|Formulación y Evaluación de Proyectos Públicos Sociales y Comunitarios|"
        "Control de Procesos y Procedimientos Públicos", sello=("Identidad y Cultura I", "", "Identidad y Cultura III", "Identidad y Cultura IV"))),
    ("915", TNS + "EN ENFERMERIA", BIOBIO + "10/TNS-ENFERMERIA-MALLA-2048x1366.jpg", _biobio(
        "Fundamentos de Enfermería y Sistema de Salud|Anatomofisiología Humana|Habilidades Comunicativas en Contextos Sanitarios|Salud Mapuche|"
        "Procedimientos de Enfermería y Primeros Auxilios",
        "Salud Familiar y Comunitaria I|Farmacología y Recursos Terapéuticos I|Procedimientos de Enfermería en Cuidados Avanzados|"
        "Herramientas Digitales en Contextos Sanitarios|Taller Integrado I",
        "Salud Familiar y Comunitaria II|Farmacología y Recursos Terapéuticos II|Cuidados de Adulto Mayor y Persona con Dependencia|"
        "Complementariedad en Salud|Enfermería Médico - Quirúrgica del Adulto",
        "Enfermería en Infancia y Adolescencia|Salud Mental y Socioemocional en el Cuidado|Urgencia y Soporte Vital|"
        "Educación Comunitaria, Promoción y Prevención en la Salud|Taller Integrado II", sello=(SABERES[0], SABERES[1], "", SABERES[3]))),
    ("915", TNS + "EN GASTRONOMIA INTERCULTURAL", BIOBIO + "08/TNS-GASTRONOMIA-INTERCULTURAL-MALLA-2048x1366.jpg", _biobio(
        "Técnicas Culinarias Básicas|Higiene y Manipulación de Alimentos|Taller de Cocina Intercultural I|Expresión Oral y Escrita|"
        "Herramientas Computacionales",
        "Técnicas Intermedias (Chilena e Internacional)|Taller de Cocina Intercultural II (Lafkenche)|Servicio de Comedor y Atención|"
        "Gestión Gastronómica I (Costos y Abastecimiento)|Inglés Técnico I",
        "Taller de Cocina Intercultural III (Pewenche)|Panadería y Repostería Intercultural|Gestión Gastronómica II (Recursos y Eventos)|"
        "Inglés Técnico II|Proyecto Integrador I",
        "Taller de Cocina Intercultural IV (Innovación/Rescate)|Ética Profesional y Legislación|Emprendimiento y Plan de Negocios|"
        "Diseño de Cartas y Menús|Proyecto Integrador II", sello=("Identidad y Cultura I", "Identidad y Cultura II", "", "Identidad y Cultura IV"),
        final="Práctica Técnico de Nivel Superior|Portafolio")),
    ("915", TNS + "EN LOGISTICA Y ABASTECIMIENTO", BIOBIO + "08/TNS-LOGISTICA-Y-ABASTECIMIENTO-MALLA-2048x1366.jpg", _biobio(
        "Fundamentos de la Logística|Documentación y Tecnología en Almacenamiento|Gestión de Calidad, Seguridad y Ambiente|"
        "Legislación y Seguridad Laboral",
        "Operaciones de Almacenamiento, Transporte y Distribución|Mantención Preventiva de Plantas y Equipos|Contabilidad, Costo y Presupuesto|"
        "Gestión de Compra e Inventario|Taller de TIC|Taller Integrado I",
        "Estadística y Control de Pérdidas|Logística en Centros de Distribución y Transferencia|Operación de Carga Fragmentada y Contenedores|"
        "Taller de Innovación|Sustentabilidad para el Desarrollo Competitivo",
        "Gestión Documental Carga Fragmentada|Control de Gestión|Optimización de Operaciones|Taller de Emprendimiento|Taller Integrado II")),
    ("915", TNS + "EN MANTENIMIENTO INDUSTRIAL", BIOBIO + "08/TNS-MANTENIMIENTO-INDUSTRIAL-MALLA-2048x1366.jpg", _biobio(
        "Normas y Estándares para el Mantenimiento Industrial|Circuitos Eléctricos|Introducción al Mantenimiento Industrial|Inglés I|Taller TIC",
        "Metrología|Técnicas de Izaje|Taller Mantenimiento Mecánico|Inglés II|Taller Integrado I",
        "Especificaciones Técnicas y Planes de Ingeniería|Mantenimiento de Sistemas Neumáticos|Inglés III",
        "Software de Mantenimiento|Mantenimiento de Instalaciones Industriales|Mantenimiento de Sistemas Hidráulicos|Inglés IV|Taller Integrado II")),
    ("915", TNS + "EN TECNOLOGIAS DIGITALES Y CIBERSEGURIDAD", BIOBIO + "08/TNS-TECNOLOGIAS-DIGITALES-MALLA-2048x1366.jpg", _biobio(
        "Algoritmos y Estructura de Datos|Base de Datos|Taller TIC|Soporte Computacional|Inglés I",
        "Diseño y Desarrollo de Software|Gestión de Base de Datos|Redes Computacionales|Administración de Sistemas Operativos|Inglés II|"
        "Taller Integrado I",
        "Programación Back End|Desarrollo de Software Seguro|Ethical Hacking|Administración de Servicios Web|Inglés III",
        "Programación Front End|Calidad de Software|Análisis Forense|Gestión de la Seguridad|Inglés IV|Taller Integrado II",
        final="Práctica Técnica de Nivel Superior|Portafolio")),
    ("915", TNS + "EN TRABAJO SOCIAL", BIOBIO + "10/TNS-TRABAJO-SOCIAL-MALLA-2048x1366.jpg", _biobio(
        "Fundamentos del Trabajo Social|Políticas Públicas y Sociales|Psicología General|Comunicación Oral y Escrita en Trabajo Social|"
        "Herramientas Digitales|Taller de Desarrollo Personal en Contextos de Trabajo Social",
        "Psicología del Desarrollo en el Ciclo Vital|Diagnóstico Social|Ética Profesional y Derechos Humanos|"
        "Herramientas Digitales para la Gestión Social|Derecho Aplicado al Trabajo Social",
        "Problemáticas Sociales y Territoriales|Intervención Social|Formulación de Proyectos Sociales|"
        "Grupos de Atención Prioritaria y Vulnerabilidad Social|Taller Integrado I",
        "Intervención Social en Grupos Vulnerables|Resolución de Conflictos y Mediación Comunitaria|Trabajo en Redes y Recursos Territoriales|"
        "Modelos de Intervención y Prevención del Consumo|Taller Integrado II", sello=SABERES)),
]


def filas() -> list[list]:
    return [["CHL", codigo, programa, "tecnicatura", (n + 1) // 2, f"semestre {n}", materia, url]
            for codigo, programa, url, semestres in PLANES for n, materias in enumerate(semestres, 1) for materia in materias.split("|")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
