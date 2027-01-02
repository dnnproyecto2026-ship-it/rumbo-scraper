"""Plans of studies of 17 careers of the IP Los Leones (Chile, 155) copied by hand from the grid behind each page's "Ver malla curricular".

They are pictures (Analista Programador's and Minería's, drawings) that `mallas_losleones` does not read. The terms are called "Avance", three
a year. Not here: "Práctica Laboral" and "Práctica Profesional", and Conectividad y Redes, whose page links no grid.

    python -m rumbo_scraper.paises.mallas_losleones_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

LECTORA, LOGICO = "Comprensión Lectora y Producción de Textos I", "Razonamiento Lógico Matemático"  # terms 1 and 2 of every career
ETICA, INTEGRADO = "Formación Ética para el Desempeño Laboral", "Taller Integrado"
PLANES = [  # (programme, address, the subjects of each term)
    ("ANALISTA PROGRAMADOR", "https://ipleones.cl/tecnico-en-analista-programador-malla-2026/", [
        ["Fundamentos de Programación", "Sistemas Información Administrativas", LECTORA],
        ["Programación I", "Matemática Aplicada", LOGICO],
        ["Programación II", "Sistemas Operativos"],
        ["Estructura de Datos", "E-commerce"],
        ["Taller de Aplicaciones Móviles", "Base de Datos"],
        ["Desarrollo Web", "Taller de Programación"],
        ["Networking Essential", ETICA],
        [INTEGRADO],
    ]),
    ("CONTADOR GENERAL", "https://ipleones.cl/wp-content/uploads/2026/10/CONTADOR-GENERAL.pdf", [
        ["Contabilidad Básica", "Aplicaciones Matemáticas", LECTORA],
        ["Contabilidad Intermedia bajo IFRS", "Análisis Estadístico de Datos", LOGICO],
        ["Contabilidad Superior bajo IFRS", "Legislación"],
        ["Herramientas Tecnológicas Avanzadas", "Derecho Tributario I"],
        ["Software Contable", "Derecho Tributario II"],
        ["Taller de Integración de Casos Contables", "Taller Tributario"],
        [INTEGRADO, ETICA],
    ]),
    ("LABORATORISTA DENTAL", "https://ipleones.cl/wp-content/uploads/2026/10/LABORATORISTA-DENTAL.pdf", [
        ["Introducción al Laboratorio Protésico", "Anatomía Bucodentaria y Oclusión", LECTORA],
        ["Ortodoncia Preventiva", "Prótesis Fija Provisoria", LOGICO],
        ["Prótesis Fija Unitaria", "Prótesis Removible Total y Parcial"],
        ["Prótesis Fija Plural", "Resinas y Cerámicas"],
        ["Prótesis Bases Metálicas", "Cerámica"],
        ["Prótesis Híbrida", "Planificación y Diseño Digital"],
        ["Ortodoncia Interceptiva, Correctiva y Activadores", ETICA],
        [INTEGRADO],
    ]),
    ("MASOTERAPIA", "https://ipleones.cl/wp-content/uploads/2026/11/TECNICO-EN-MASOTERAPIA.pdf", [
        ["Introducción a la Medicina China", "Anatomofisiología", LECTORA],
        ["Meridianos y Puntología", "Primeros Auxilios y Hábitos de Vida Saludable", LOGICO],
        ["Masaje Tuina", "Terapias Complementarias y Masaje Estético"],
        ["Taller de Integración de la Medicina Oriental", "Conceptos Básicos de Aparatología y Relación Paciente Terapeuta"],
        ["Taller Experimental Taichi Qi Gong", "Patologías Músculo Esquelético y Crónicas"],
        ["Taller Avanzado Taichi Qi Gong", "Masaje Clínico y Terapéutico"],
        [INTEGRADO, ETICA],
    ]),
    ("PSICOPEDAGOGIA", "https://ipleones.cl/wp-content/uploads/2026/11/PSICOPEDAGOGIA.pdf", [
        ["Bases Teóricas de la Psicopedagogía", "Fundamentos Socio-antropológicos de la Psicopedagogía", LECTORA],
        ["Bases Biológicas y Neurociencias", "Desarrollo Curricular y Psicopedagogía", LOGICO],
        ["Psicología del Desarrollo y del Aprendizaje", "Contextos Preventivos del Aprendizaje"],
        ["Evaluación de Variables Socioemocionales", "Evaluación de Procesos Cognitivos"],
        ["Informática Educativa", "Evaluación de los Aprendizajes"],
        ["Diseño de Recursos Informáticos", "Evaluación de Habilidades de Lecto-escritura"],
        ["Evaluación de Habilidades Matemáticas", ETICA],
        ["Intervención de Procesos Cognitivos", "Intervención de Variables Socio-emocionales"],
        ["Estadística Aplicada", "Intervención en Habilidades Matemáticas", "Comprensión Lectora y Producción de Textos II"],
        ["Metodología de la Investigación Cuantitativa", "Intervención en Habilidades Lecto-escritura"],
        ["Metodología de la Investigación Cualitativa", "Normativa Legal y Políticas Sociales", "Innovación y Emprendimiento"],
        ["Taller Integrado de la Profesión", "Competencias para la Empleabilidad"],
    ]),
    ("TECNICO EN ADMINISTRACION DE RRHH", "https://ipleones.cl/wp-content/uploads/2026/10/TECNICO-EN-ADMINISTRACION-DE-RR.HH_.pdf", [
        ["Reclutamiento, Selección e Inducción de Personas", "Matemáticas para la Gestión de Recursos Humanos", LECTORA],
        ["Desarrollo Organizacional y Productividad", "Administración y Principios de Gestión de Personal", LOGICO],
        ["Herramientas de Software para los Recursos Humanos", "Gestión de Prevención de Riesgos"],
        ["Tecnologías de la Información (E.R.P.)", "Contabilidad, Costos y Presupuestos"],
        ["Legislación Laboral y Previsional", "Capacitación, Desarrollo y Bienestar"],
        ["Relaciones Sindicales y Conflictos Laborales", "Remuneraciones y Tributación"],
        [INTEGRADO, ETICA],
    ]),
    ("TECNICO EN CIBER SEGURIDAD", "https://ipleones.cl/wp-content/uploads/2026/10/TECNICO-EN-CIBERSEGURIDAD.pdf", [
        ["Redes", "Administración de Servidores", LECTORA],
        ["CCNA Security", "Inglés Técnico", LOGICO],
        ["Programación", "Operaciones Matemática de Redes"],
        ["Gestión de Riesgo Informático", "Cibersecurity Essentials"],
        ["Implementación y Control de Políticas", "Aspectos Legales de Seguridad"],
        ["Hacking Ético", "Monitoreo y Correlación de Incidentes"],
        [INTEGRADO, ETICA],
    ]),
    ("TECNICO EN CONSTRUCCION", "https://ipleones.cl/wp-content/uploads/2026/10/TECNICO-EN-CONSTRUCCION.pdf", [
        ["Obras Civiles", "Taller de Matemáticas", LECTORA],
        ["Laboratorio de Hormigón", "Taller de Autocad", LOGICO],
        ["Taller de Materiales", "Interpretación de Planos"],
        ["Geometría en Obras Civiles", "Estudio de Proyectos"],
        ["Edificaciones Sismoresistentes", "Taller de Mecánica de Suelos"],
        ["Gestión de Oficina Técnica", "Instalación de Obras Civiles"],
        ["Taller de Topografía", ETICA],
        [INTEGRADO],
    ]),
    ("TECNICO EN EDUCACION PARVULARIA", "https://ipleones.cl/wp-content/uploads/2026/10/TECNICO-EN-EDUCACION-PARVULARIA.pdf", [
        ["Educación Parvularia e Identidad Profesional", "Educación Socioemocional del Párvulo y el Educador", LECTORA],
        ["Contextos para el Aprendizaje en Educación Parvularia", "Desarrollo Biopsicosocial del Párvulo", LOGICO],
        ["Comunicación y Recursos Digitales", "Trabajo en Contextos Familiares y Comunitarios Diversos"],
        ["Juego, Expresión y Movimiento", "Salud y Bienestar del Párvulo"],
        ["Expresión Artística Integrada", "Estrategias para el Desarrollo del Pensamiento del Párvulo"],
        ["Estrategias para el Desarrollo del Lenguaje del Párvulo", "Formación Personal y Ciudadana del Párvulo"],
        [INTEGRADO, ETICA],
    ]),
    ("TECNICO EN ESTETICA INTEGRAL", "https://ipleones.cl/wp-content/uploads/2026/10/TECNICO-EN-ESTETICA-INTEGRAL.pdf", [
        ["Fundamentos de la Cosmetología", "Taller de Manicure y Pedicure", LECTORA],
        ["Taller de Cosmetología Aplicada", "Bases Biológicas de la Estética", LOGICO],
        ["Taller de Cosmetología para Afecciones Cutáneas", "Taller de Masoterapia Aplicada"],
        ["Taller de Depilación", "Taller de Masofilaxia y Aparatología Estética"],
        ["Taller de Maquillaje Social", "Taller de Estética Integral"],
        ["Taller de Maquillaje Artístico", "Marco Legal y Herramientas para el Emprendimiento en Estética"],
        [INTEGRADO, ETICA],
    ]),
    ("TECNICO EN FARMACIA", "https://ipleones.cl/wp-content/uploads/2026/10/TECNICO-EN-FARMACIA.pdf", [
        ["Legislación Farmacéutica", "Taller de Farmacia Científico I", LECTORA],
        ["Matemáticas Comerciales", "Taller de Farmacia Científico II", LOGICO],
        ["Tecnología de la Informática", "Educación Sanitaria"],
        ["Logística Farmacéutica", "Taller Productos Dermocosméticos"],
        ["Taller de Dispensación de Especialidades Farmacéuticas I", "Taller de Atención Farmacéutica al Cliente"],
        ["Taller de Dispensación de Especialidades Farmacéuticas II", "Administración Farmacéutica"],
        [INTEGRADO, ETICA],
    ]),
    ("TECNICO EN GESTION DE EMPRESAS", "https://ipleones.cl/wp-content/uploads/2026/11/TECNICO-EN-GESTION-DE-EMPRESAS.pdf", [
        ["Administración y Planificación de Empresas", "Economía y Modelos de Negocios", LECTORA],
        ["Gestión Organizacional y Productividad", "Matemáticas y Aplicaciones Computacionales", LOGICO],
        ["Contabilidad, Costos y Presupuestos", "Análisis Estadístico de Datos"],
        ["Formulación y Evaluación de Productos", "Gestión en Recursos Humanos"],
        ["Planificación Estratégica y Emprendimiento", "Legislación Laboral, Previsional y Tributaria"],
        ["E-commerce y Plataformas Comerciales", "Business English"],
        [INTEGRADO, ETICA],
    ]),
    ("TECNICO EN MINERIA", "https://ipleones.cl/wp-content/uploads/2025/10/Tecnico-en-Mineria-Malla-2026.pdf", [
        ["Introducción a la Minería", "Geología y Mineralogía", LECTORA],
        ["Perforación y Tronadura", "Módulos de Ciencias Básicas I", LOGICO],
        ["Introducción a la Mineralurgia", "Módulos de Ciencias Básicas II"],
        ["Extracción, Carguío y Transporte", "Dibujo Técnico e Interpretación de Planos"],
        ["Procesos Metalúrgicos", "Servicios Operativos para la Minería"],
        ["Proc. Concent. e Hidrometalúrg.", "Topografía Minera"],
        ["Prev. de Riesgos e Impacto Amb. Minero", ETICA],
        [INTEGRADO],
    ]),
    ("TECNICO EN NATUROPATIA Y TERAPIAS NATURALES", "https://ipleones.cl/wp-content/uploads/2026/11/TECNICO-EN-NATUROPATIA.pdf", [
        ["Bases de la Naturopatía", "Integrado de Ciencias I", LECTORA],
        ["Botánica y Herbolaria", "Integrado de Ciencias II", LOGICO],
        ["Fitoterapia", "Terapias Naturales"],
        ["Terapia Floral Inicial", "Salud Pública"],
        ["Terapia Floral Aplicada", "Hábitos de Vida Saludable"],
        ["Evaluación Naturopática", "Taller de Nutrición Natural"],
        [INTEGRADO, ETICA],
    ]),
    ("TECNICO EN NEGOCIOS Y GESTION COMERCIAL", "https://ipleones.cl/wp-content/uploads/2026/10/TECNICO-EN-NEGOCIOS-Y-GESTION-COMERCIAL.pdf", [
        ["Administración y Control de Gestión", "Aplicaciones Matemáticas", LECTORA],
        ["Aplicaciones Tecnológicas", "Economía de Mercado", LOGICO],
        ["Marketing de Negocios y Ventas", "Contabilidad para los Negocios"],
        ["Aplicaciones Estadísticas", "Presupuesto Comercial"],
        ["Redes Sociales", "Desarrollo Económico"],
        ["Gestión del Cliente", "E-commerce"],
        [INTEGRADO, ETICA],
    ]),
    ("TECNICO EN PREVENCION DE RIESGOS", "https://ipleones.cl/wp-content/uploads/2026/10/TECNICO-EN-PREVENCION-DE-RIESGOS.pdf", [
        ["Introducción a la Prevención de Riesgos", "Módulos de Ciencias Básicas I", LECTORA],
        ["Salud Ocupacional", "Módulos de Ciencias Básicas II", LOGICO],
        ["Técnicas Preventivas", "Legislación Laboral"],
        ["Seguridad Industrial y EPP", "Procesos Industriales"],
        ["Investigación de Accidentes", "Administración y Transferencia de Riesgos"],
        ["Higiene Industrial, Agentes Químicos y Biológicos", "Incendio y Planes de Emergencia"],
        ["Higiene Industrial Agentes Físicos", "Sistemas de Gestión SSO"],
        [INTEGRADO, ETICA],
    ]),
    ("TECNICO EN SERVICIO SOCIAL", "https://ipleones.cl/wp-content/uploads/2026/10/TECNICO-EN-SERVICIO-SOCIAL.pdf", [
        ["Fundamento del Servicio Social y la Intervención Social", "Marco Jurídico para el Servicio Social", LECTORA],
        ["Servicio Social con Personas y Familias", "Comportamiento Psicosocial", LOGICO],
        ["Servicio Social con Grupos", "Servicio Social y Salud Mental"],
        ["Servicio Social con la Comunidad", "Bases Filosóficas de las Ciencias Sociales"],
        ["Políticas Sociales y Sectoriales", "Taller de Resolución de Conflictos"],
        ["Seguridad Social", "Modelo Socioeducativo"],
        [INTEGRADO, ETICA],
    ]),
]


def filas() -> list[list]:
    return [["CHL", "155", programa, "grado" if programa == "PSICOPEDAGOGIA" else "tecnicatura", (n + 2) // 3, f"avance {n}", materia, direccion]
            for programa, direccion, avances in PLANES for n, materias in enumerate(avances, 1) for materia in materias]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
