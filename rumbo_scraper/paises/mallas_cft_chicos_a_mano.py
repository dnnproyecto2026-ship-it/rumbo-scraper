"""Plans of studies of five small Chilean institutions, copied by hand from the grids of their own career pages (December 2026):
CFT de la Región de Atacama (909), CFT Manpower (701), CFT INSALCO (241), IP INAF (193) and IP Culinary (676).

    python -m rumbo_scraper.paises.mallas_cft_chicos_a_mano SALIDA.tsv

A plan is a list of variants (daytime, evening, online, by mención), each {semester: "subject | subject"}. Only what every variant has is
loaded: with its semester when all agree, with only the year when they agree on that, and otherwise without either.
Not here: practices, electives, titulación. Spelling slips of the pages are corrected; the verifier then asks for a person's look.
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

ATACAMA = "https://www.cftdeatacama.cl/"
MANPOWER = "https://cftmanpower.cl/wp-content/uploads/"
INSALCO = "https://www.insalco.cl/wp-content/uploads/2026/08/"
INAF = "https://inaf.cl/uploads/carreras/contenido/mallas/"


def _insalco(ramo: str, aleman: str) -> dict[int, str]:
    """INSALCO's plans are yearly: {-year: subjects}."""
    return {-n: " | ".join(f"{m} {r}" for m in [f"Administración de Empresas {ramo}", "Contabilidad e Informática", "Economía y Derecho",
                                              *aleman.split(" | "), "Inglés Comercial"]) for n, r in ((1, "I"), (2, "II"))}


PLANES: dict[tuple[str, str, str], tuple[str, list[dict[int, str]]]] = {
    ("909", "ADMINISTRACION DE EMPRESAS", "tecnicatura"): (ATACAMA + "administraciondeempresas.html", [{
        1: "Administración Moderna | Legislación Laboral | Contabilidad General | Comunicación Técnica y Formal | Matemática Aplicada | "
           "TIC's en la Empresa",
        2: "Economía y Negocios | Legislación Tributaria | Control de Procesos y Presupuestos | Relación Cívica y Equidad Social | "
           "Estadística Aplicada | Marketing",
        3: "Planificación Estratégica | Administración RR.HH | Mercado Financiero | Prevención de Riesgo y Medioambiente | "
           "Inglés Básico Comunicacional | Software de la Especialidad",
        4: "Calidad y Mejora Continua | Cálculo Remuneraciones | Finanzas de Corto y Largo Plazo | Innovación y Emprendimiento | "
           "Inglés Aplicado a la Especialidad | Marketing Digital"}]),
    ("909", "ADMINISTRACION DE SISTEMAS LOGISTICOS", "tecnicatura"): (ATACAMA + "administraciondesistemaslogisticos.html", [{
        1: "Taller de Integración I: Logística de Aprovisionamiento | Planificación del Aprovisionamiento | Control de Inventarios | "
           "Proceso de Control de Proveedores y Contratos | Lenguaje y Estrategias Comunicativas | "
           "Desarrollo del Pensamiento Lógico Matemático",
        2: "Taller de Integración II: Logística de Bodegas y Almacenes | Organización de Almacenes y Bodegas | "
           "Gestión de Equipos de Trabajo | Control de Operaciones de Bodega | Interpretación de Información Técnica en Inglés | "
           "Vocación y Mercado Laboral",
        3: "Taller de Integración III: Logística de Distribución | Gestión de Flotas y Rutas de Distribución | "
           "Transporte de Larga Distancia | Sistemas Informáticos en Logística | Comunicación Oral Técnica en Inglés | "
           "Taller Transdisciplinario",
        4: "Taller de Integración IV: Optimización de la Cadena Logística | Gestión de Operaciones de la Cadena Logística | "
           "Proceso de Cálculo de Costos y Presupuestos | Gestión de Riesgos de la Cadena Logística | "
           "Elaboración de Documentación Técnica en Inglés | Emprendimiento y Autogestión"}]),
    ("909", "TECNICO DE NIVEL SUPERIOR EN MANTENIMIENTO ELECTROMECANICO DE EQUIPOS MOVILES", "tecnicatura"): (
        ATACAMA + "mantenimiento.html", [{
            1: "Inglés Básico Comunicacional | TIC en la Empresa | Matemática Aplicada | Interpretación de Planos Electromecánicos | "
               "Metrología Electromecánica | Comunicación Técnica y Formal | Taller Integrado de Mantenimiento Electromecánico I",
            2: "Inglés Aplicado a la Especialidad | Diseño Asistido por Computador | Gestión del Mantenimiento | "
               "Fundamentos Mecánicos y Elementos de Máquinas | Fundamentos Eléctricos y Máquinas Eléctricas | Relación Cívica | "
               "Taller Integrado de Mantenimiento Electromecánico II",
            3: "Estadística Aplicada | Neumática e Hidráulica | Mantenimiento de Sistemas Mecánicos de Equipos Móviles | "
               "Mantenimiento de Sistemas Eléctricos de Equipos Móviles | Mantenimiento de Sistemas Electrónicos de Equipos Móviles | "
               "Higiene, Seguridad y Medioambiente | Taller Integrado de Mantenimiento Electromecánico III",
            4: "Electroneumática y Electrohidráulica | Procesos de Soldadura | Técnicas de Mantenimiento Predictivo | "
               "Diagnóstico de Fallas Electromecánicas | Proyecto de Especialidad | Innovación y Emprendimiento | "
               "Taller Integrado de Mantenimiento Electromecánico IV"}]),
    # the page writes "Diseño Universal de Aprendizaje II" in the second and again in the third semester
    ("909", "TECNICO DE NIVEL SUPERIOR EN EDUCACION DIFERENCIAL E INCLUSION", "tecnicatura"): (ATACAMA + "eddiferencial.html", [{
        1: "Habilidades Comunicativas y Trabajo en Equipo | Principios de la Matemática | Desarrollo y Aprendizaje I | "
           "Introducción a la Educación Inclusiva | Diseño Universal de Aprendizaje | Taller de Desarrollo Personal y Liderazgo",
        2: "Estrategia Didáctica para el Aprendizaje del Lenguaje | Estrategias Didácticas para el Aprendizaje de la Matemática | "
           "Desarrollo y Aprendizaje II | Diseño Universal de Aprendizaje II | Adecuaciones Curriculares I | "
           "Diseño y Elaboración de Materiales Didácticos",
        3: "Evaluación Psicopedagógica y Trabajo Multidisciplinario | Comunicación Inclusiva I y Lenguaje de Señas | "
           "Herramientas Computacionales I | Adecuaciones Curriculares II | Relación Cívica y Equidad Social",
        4: "Monitoreo de Aprendizajes en Distintos Contextos | Comunicación Inclusiva II y Lenguaje de Braille | "
           "Herramientas Computacionales II | Técnicas de Estudio en Contexto Familiar y Escolar | "
           "Estrategias Didácticas para el Aprendizaje Universal | Innovación y Emprendimiento"}]),
    ("909", "TECNICO DE NIVEL SUPERIOR EN EDUCACION PARVULARIA PRIMERO Y SEGUNDO BASICO", "tecnicatura"): (ATACAMA + "parvulo.html", [{
        1: "Bases Curriculares de la Educación Parvularia | Uso de TICs en la Enseñanza | Expresión oral y escrita | "
           "Psicología del Desarrollo en la Infancia I | Ciencias Naturales I | Taller de Desarrollo Personal y Liderazgo",
        2: "Sala Cuna | Educación Parvularia Segundo Ciclo | Lenguaje Verbal | Didáctica de las Matemáticas I | Ciencias Naturales II | "
           "Didáctica del Desarrollo Personal y Social",
        3: "Promoción de los Derechos de la Infancia | Ciencias Sociales I | Lenguaje Verbal y Escrito | Didáctica de las Matemáticas II | "
           "Didáctica de la Expresión Corporal | Relación Cívica y Equidad Social",
        4: "Didáctica de las Artes Visuales y Escénicas | Ciencias Sociales II | Inglés para el Desempeño en Aula | "
           "Salud y Primeros Auxilios en el Párvulo | Diseño y Elaboración de Material Didáctico | Innovación y Emprendimiento"}]),
    ("909", "TECNICO DE NIVEL SUPERIOR EN ENFERMERIA", "tecnicatura"): (ATACAMA + "tens.html", [{
        1: "Intervenciones Educativas en Salud | Anatomofisiología Humana | Microbiología Básica Aplicada | "
           "Procedimientos Básicos de Enfermería | Modelo de Salud Familiar y Rural | Orientación Profesional del Técnico en Enfermería",
        2: "Enfermería Médico Quirúrgica | Calidad, Bioseguridad en Salud | Farmacología Básica, Administración Médica y Vacunas | "
           "Cuidados en Atención Primaria de Salud | Primeros Auxilios, Prevención de Riesgos y Medioambiente",
        3: "Cuidado Materno Neonatal | Infecciones Asociadas a la Atención de Salud | Rol del Técnico en Pabellón | "
           "Cuidados de Enfermería Pediátrica",
        4: "Salud Mental y Cuidados de Adulto Mayor | Relación Cívica y Equidad Social | Innovación y Emprendimiento"}]),
    # daytime, evening, online
    ("701", "ASISTENTE EJECUTIVO BILINGÜE", "tecnicatura"): (MANPOWER + "2019/10/Malla-curricular-AEB-2026.pdf", [
        {1: "Herramientas Tecnológicas I | Aplicaciones Matemáticas | Basic English I | Comunicación Oral y Escrita | Administración | "
            "Digitación | Ética",
         2: "Herramientas Tecnológicas II | Técnicas Contables | Basic English II | Redacción Comercial | "
            "Habilidades Relacionales y Trabajo en Equipo | Gestión de Documentos",
         3: "Herramientas Tecnológicas III | Calidad de Servicio | Grammar English | Phonetics | Oral Skills",
         4: "Herramientas Tecnológicas ERP | Taller de Desarrollo de Habilidades Laborales | Business Written Communication | Laboratory | "
            "Oral Business | Cultura y Desarrollo Organizacional"},
        *[{1: "Digitación | Herramientas Tecnológicas I | Aplicaciones Matemáticas | Comunicación Oral y Escrita | Gestión de Documentos | "
              "Ética",
           2: "Basic English I | Herramientas Tecnológicas II | Técnicas Contables | Redacción Comercial | "
              "Habilidades Relacionales y Trabajo en Equipo",
           3: "Basic English II | Herramientas Tecnológicas III | Calidad de Servicio | Administración | "
              "Cultura y Desarrollo Organizacional | Taller de Desarrollo de Habilidades Laborales",
           4: "Grammar English | Phonetics | Oral Skills",
           5: "Business Written Communication | Laboratory | Oral Business | Herramientas Tecnológicas ERP"}]]),
    ("701", "ASISTENTE EJECUTIVO Y DE GESTION", "tecnicatura"): (MANPOWER + "2019/09/Malla-curricular-AEG-2026-1.pdf", [{
        1: "Digitación | Herramientas Tecnológicas I | Aplicaciones Matemáticas | Comunicación Oral y Escrita | Gestión de Documentos | Ética",
        2: "Basic English I | Herramientas Tecnológicas II | Técnicas Contables | Redacción Comercial | "
           "Habilidades Relacionales y Trabajo en Equipo",
        3: "Basic English II | Herramientas Tecnológicas III | Cultura y Desarrollo Organizacional | Redacción para la Gestión | "
           "Administración | Calidad de Servicio",
        4: "Taller de Desarrollo de Habilidades Laborales | Políticas de Compensación y Beneficios | Protocolo y Gestión de Eventos | "
           "Derecho Comercial, Laboral y Tributario | Gestión de Personas",
        5: "Innovación y Emprendimiento | Prevención de Riesgos | Herramientas Tecnológicas ERP | Reclutamiento y Selección de Personas"}]),
    ("701", "COMERCIO EXTERIOR", "tecnicatura"): (MANPOWER + "2022/10/Malla-Curricular-COMEX-2026-2.pdf", [{
        1: "Matemáticas Básicas Aplicadas | Administración | Introducción al Comercio Exterior | Comunicación Efectiva | "
           "Herramientas Tecnológicas I | Ética",
        2: "Análisis Estadístico | Derecho Comercial | Logística y Gestión en Comercio Exterior | Basic English I | "
           "Herramientas Tecnológicas II",
        3: "Contabilidad General | Legislación y Operatoria Aduanera | Basic English II | Herramientas Tecnológicas III | "
           "Habilidades Relacionales y Trabajo en Equipo",
        4: "Contabilidad de Costos y Presupuestos | Innovación y Emprendimiento | Gestión y Transporte Internacional | "
           "Foreign Trade Approaching | Taller de Inserción Laboral | Marketing Internacional",
        5: "Integración Económica | Comercio Electrónico, Almacenaje y Distribución | Supply Chain Management | English for Foreign Trade | "
           "Herramientas Tecnológicas para el Comercio Exterior"}]),
    # online, daytime
    ("701", "CONTABILIDAD TRIBUTARIA", "tecnicatura"): (MANPOWER + "2019/09/Malla-Curricular-CT-2026-2.pdf", [
        {1: "Matemáticas Básicas Aplicadas | Administración | Comunicación Efectiva | Contabilidad IFRS | Herramientas Tecnológicas I",
         2: "Basic English I | Matemáticas Financieras Aplicadas | Remuneraciones y Código Laboral | Taller Contabilidad IFRS | "
            "Herramientas Tecnológicas II",
         3: "Basic English II | Habilidades Relacionales y Trabajo en Equipo | Código Tributario | Contabilidad de Costos y Presupuesto | "
            "Herramientas Tecnológicas III",
         4: "ESP Approaching | Taller de Desarrollo de Habilidades Laborales | Taller de IVA | Taller de Renta | Contabilidad Tributaria",
         5: "ESP Accounting | Finanzas Corporativas | Innovación y Emprendimiento | Taller Integrado | Aplicaciones Contables en ERP | Ética"},
        {1: "Basic English I | Matemáticas Básicas Aplicadas | Administración | Comunicación Efectiva | Contabilidad IFRS | "
            "Herramientas Tecnológicas I | Ética",
         2: "Basic English II | Matemáticas Financieras Aplicadas | Habilidades Relacionales y Trabajo en Equipo | Código Tributario | "
            "Taller Contabilidad IFRS | Herramientas Tecnológicas II",
         3: "ESP Approaching | Remuneraciones y Código Laboral | Taller de IVA | Taller de Renta | Contabilidad de Costos y Presupuesto | "
            "Herramientas Tecnológicas III",
         4: "ESP Accounting | Taller de Desarrollo de Habilidades Laborales | Innovación y Emprendimiento | Taller Integrado | "
            "Contabilidad Tributaria | Aplicaciones Contables en ERP | Finanzas Corporativas"}]),
    ("701", "GESTION LOGISTICA INTEGRAL", "tecnicatura"): (MANPOWER + "2019/09/Malla-Curricular-GLI-2026-2.pdf", [{
        1: "Matemáticas Básicas Aplicadas | Introducción al Comercio Exterior | Administración y Marketing Internacional | "
           "Comunicación Escrita | Herramientas Informáticas I",
        2: "Basic English I | Matemáticas Financieras Aplicadas | Operatoria Aduanera | Contabilidad, Costos y Presupuestos | "
           "Herramientas Informáticas II",
        3: "Basic English II | Estadísticas Aplicadas | E-Commerce | Administración de Bodega | Herramientas Informáticas III",
        4: "ESP Approaching | Logística y Transporte | Prevención de Riesgos | Derecho Comercial, Laboral y Tributario | "
           "Aplicaciones Logísticas en ERP",
        5: "ESP Logistics Management | Taller Inserción Laboral | Habilidades Relacionales y Comunicación Efectiva | Ética Aplicada | "
           "Innovación y Emprendimiento | Taller Integrado"}]),
    # the two menciones the site publishes (Marketing y Ventas, Gestión del Capital Humano), online and daytime
    ("701", "ADMINISTRACION DE EMPRESAS MENCION MARKETING Y VENTAS O COMERCIO EXTERIOR O GESTION DEL CAPITAL HUMANO", "tecnicatura"): (
        MANPOWER + "2020/10/Malla-Curricular-TAD-2026-2.pdf", [
            {1: "Basic English I | Matemáticas Básicas Aplicadas | Ética | Contabilidad Básica | Administración | Herramientas Tecnológicas I",
             2: "Basic English II | Comunicación Efectiva | Costos | Administración de Personas | Herramientas Tecnológicas II",
             3: "ESP Approaching | Matemáticas Financieras Aplicadas | Estadísticas Aplicadas | Fundamentos de Marketing | "
                "Herramientas Tecnológicas III",
             4: "Habilidades Relacionales y Trabajo en Equipo",
             5: "Innovación y Emprendimiento | Herramientas Tecnológicas en ERP | Taller de Desarrollo de Habilidades Laborales"},
            {1: "Basic English I | Matemáticas Básicas Aplicadas | Ética | Contabilidad Básica | Administración | "
                "Herramientas Tecnológicas I | Comunicación Efectiva",
             2: "Basic English II | Matemáticas Financieras Aplicadas | Fundamentos de Marketing | Costos | Administración de Personas | "
                "Herramientas Tecnológicas II | Habilidades Relacionales y Trabajo en Equipo",
             3: "ESP Approaching | Estadísticas Aplicadas | Herramientas Tecnológicas III",
             4: "Innovación y Emprendimiento | Taller de Desarrollo de Habilidades Laborales | Herramientas Tecnológicas en ERP"}]),
    ("241", "COMERCIO MAYORISTA Y EXTERIOR BILINGÜE", "tecnicatura"): (
        INSALCO + "Malla-Comercio-Mayorista-y-Exterior-B.-V-Chile-4.0.pdf", [_insalco("Comercio Mayorista", "Alemán Comercial | Alemán")]),
    ("241", "COMERCIO NAVIERO BILINGÜE", "tecnicatura"): (
        INSALCO + "Malla-Comercio-Naviero-B.-V-Chile-4.0.pdf", [_insalco("Comercio Naviero", "Alemán Comercial | Alemán")]),
    ("241", "TECNICO BILINGÜE EN COMERCIO Y TRANSPORTE INTERNACIONAL", "tecnicatura"): (
        INSALCO + "Malla-Curricular-Comercio-y-Transporte-B.-V.-Chile-4.0.pdf",
        [_insalco("Comercio y Transporte", "Alemán Comercial | Alemán")]),
    ("241", "TECNICO EN COMERCIO Y TRANSPORTE INTERNACIONAL", "tecnicatura"): (
        INSALCO + "Malla-Curricular-Comercio-y-Transporte-E.-V.-Chile-4.0.pdf", [_insalco("Comercio y Transporte", "Alemán")]),
    ("193", "ENTRENADOR DE FUTBOL", "grado"): (INAF + "entrenadorfutbol/1%20Malla-E-FUTBOL-2023-oct%2011%202024.jpg", [{
        1: "Fútbol Iniciador I | Reglas del Juego | Desarrollo y Aprendizaje Motor | Bioenergética | Expresión Oral y Escrita",
        2: "Fútbol Iniciador II | ECOF Iniciador I | Psicología del Desarrollo | Anatomía Humana | Técnicas de la Información",
        3: "Fútbol Iniciador III | ECOF Iniciador II | Psicología Deportiva | Fisiología del Ejercicio | Gestión Deportiva",
        4: "Fútbol Iniciador IV | Taller de Interven. Iniciador | Deporte y Salud | Planif. del Entren. en el Fútbol | Inglés Instrumental I",
        5: "Fútbol Monitor I | ECOF Monitor I | Biomecánica | Tecnología Aplicada al Fútbol | Inglés Instrumental II | "
           "Relaciones Interpersonales",
        6: "Fútbol Monitor II | Taller de Interven. Monitor | Estadística | Observación y Anál. de Partidos | Form. y Entren. de Arqueros | "
           "Relación con los Medios de Com.",
        7: "Fútbol Entrenador I | ECOF Entrenador I | Coaching Deportivo | Metodología de la Investigación | "
           "Form. de Proyecto y Emprendimiento",
        8: "Fútbol Entrenador II | Taller de Interven. Entrenador | Ética Profesional"}]),
    ("193", "TECNICO DE FUTBOL", "tecnicatura"): (INAF + "tecnicoenfutbol/2%20Malla-TECNICO-oct%2011%202024.jpg", [{
        1: "Fútbol Infantil I | Reglas de Juego | Desarrollo y Aprendizaje Motor | Psicología del Desarrollo | Expresión Oral y Escrita",
        2: "Fútbol Infantil II | Derechos Humanos, Ética, Políticas y Normativas Deport. | Entrenamiento Condición Física Infantil | "
           "Bioenergética | Técnicas de la Información",
        3: "Fútbol Juvenil I | Fisiología del Ejercicio | Psicología Deportiva | Liderazgo Deportivo",
        4: "Fútbol Juvenil II | Planificación del Entrenamiento en el Fútbol | Entrenamiento Condición Física Juvenil | Deporte y Salud | "
           "Analítica Deportiva",
        5: "Fútbol Pro I | Tecnología Aplicada al Fútbol | Formulación de Proyectos | Relación con los Medios de Comunicación",
        6: "Fútbol Pro II | Entrenamiento Condición Física PRO | Coaching Deportivo"}]),
    ("193", "ARBITRO DE FUTBOL", "tecnicatura"): (INAF + "arbitrodefutbol/Malla%20ARBITRO%20REGULAR%20jul%208%202025.jpg", [{
        1: "Reglas de Juego I | Fundamentos del Fútbol Aplicados al Arbitraje I | Preparación Física I | Habilidades Psicológicas I | "
           "Habilidades Comunicativas I",
        2: "Reglas de Juego II | Fundamentos del Fútbol Aplicados al Arbitraje II | Preparación Física II | Habilidades Psicológicas II | "
           "Habilidades Comunicativas II",
        3: "Análisis de Partidos I | Inglés Instrumental I | Preparación Física III | Ética Profesional I | Liderazgo",
        4: "Análisis de Partidos II | Inglés Instrumental II | Preparación Física IV | Ética Profesional II",
        5: "Reglas de Juego: Futsal | Preparación Física V",
        6: "Reglas de Juego: Fútbol Playa | Preparación Física VI"}]),
    # its grid says "18 asignaturas obligatorias"
    ("676", "TECNICO EN ARTES CULINARIAS", "tecnicatura"): ("https://culinary.cl/app/uploads/2024/08/TAC-2027.pdf", [{
        1: "Taller de Cocina Fundamental | Inocuidad y Seguridad Alimentaria | Gastronomía Sostenible | "
           "Hospitalidad y Experiencia del Cliente | English for Culinary Communication | Matemática Aplicada a las Artes Culinarias",
        2: "Taller de Pastelería | Nutrición y Gastronomía Funcional | Contabilidad Aplicada a Negocios Gastronómicos | "
           "Herramientas Digitales e IA para la Gastronomía | English for Culinary Arts | Formación para una Convivencia Inclusiva",
        3: "Cocina de Territorio e Identidad | Panadería y Bollería de Especialidad | Gestión de Alimentos, Bebidas y Costos | "
           "Creación de Negocios Gastronómicos | Professional English for Culinary Arts | Comunicación y Expresión Profesional"}]),
}


def comunes(variantes: list[dict[int, str]]) -> list[tuple[int | str, str, str]]:
    """(year, period, subject) of what every variant has."""
    donde = [{m.strip(): n for n, materias in v.items() for m in materias.split(" | ")} for v in variantes]
    salida = []
    for materia in donde[0]:
        if not all(materia in d for d in donde):
            continue
        semestres = {d[materia] for d in donde}
        anios = {-n if n < 0 else (n + 1) // 2 for n in semestres}
        n = min(semestres)
        salida.append((anios.pop() if len(anios) == 1 else "", f"semestre {n}" if len(semestres) == 1 and n > 0 else "", materia))
    return salida


def filas() -> list[list]:
    return [["CHL", codigo, programa, nivel, anio, periodo, materia, url]
            for (codigo, programa, nivel), (url, variantes) in PLANES.items() for anio, periodo, materia in comunes(variantes)]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(COLUMNAS)
        w.writerows(filas())
    print(f"{len(filas())} materias, {len(PLANES)} carreras")


if __name__ == "__main__":
    main()
