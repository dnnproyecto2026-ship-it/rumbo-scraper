"""Plans of studies of the Universidad de Aconcagua (Chile, 46), copied by hand from the grid each career page links on uac.cl.

Not here: optional slots, internships and professional practices, degree seminars and projects, and the exam's preparation.
Left out: Psicología and Técnico en Mecánica Industrial (the registry has another entry with the same name and another modality, which
would take this plan too), Agronomía for technicians (6 semesters in the grid, 2 years in the registry), Técnico en Agronomía (two
entries, none with the grid's length and modality) and Kinesiología (a file of more than 50 MB).
The slips of the grids (DERECCHO CONCURSAL, DESRROLLO, ENFEMERÍA, Olehidraúlica) are corrected.

    python -m rumbo_scraper.paises.mallas_aconcagua SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://uac.cl/wp-content/uploads/"
PLANES = [  # (programme, level, address, a list of subjects per semester)
    ("DERECHO", "grado", "2024/03/MALLA-DERECHO-2024.pdf", [
        "Sistema Político|Introducción al Derecho|Fundamentos Filosóficos|Derecho Romano I|Historia del Derecho|"
        "Comunicación Efectiva y Resolución de Problemas",
        "Teoría de Gobierno|Conceptos de Derecho Privado|Introducción a la Economía|Derecho Romano II|Historia del Derecho Chileno|"
        "Trabajo en Equipo y Liderazgo",
        "Bases de la Constitucionalidad|Teoría del Acto Jurídico y Persona|Derecho Procesal Orgánico|Derecho Internacional Público|"
        "Derecho Individual del Trabajo|Introducción al Derecho Penal|Derechos Humanos y Ciudadanía",
        "Garantías Fundamentales|Teoría de los Bienes y Derechos Reales|Normas Comunes a Todo Procedimiento|Investigación Jurídica|"
        "Derecho Colectivo del Trabajo|Teoría del Delito, del Sujeto y de la Pena",
        "Bases del Derecho Administrativo|Teoría de las Obligaciones|Procedimientos Civiles Ordinarios|Redacción de Documentos Jurídicos I|"
        "Seguridad Social|Derecho Penal Especial I|Desarrollo Humano Sostenible",
        "Actos, Control y Responsabilidad Administrativa|Teoría de los Contratos|Procedimientos Civiles Especiales|"
        "Redacción de Documentos Jurídicos II|Actos de Comercio y Títulos de Créditos|Derecho Penal Especial II",
        "Introducción al Derecho Económico|Responsabilidad Extracontractual y Cuasicontratos|Procedimientos Especiales Orales|"
        "Análisis Jurisprudencial|Derecho Societario|Ética Profesional",
        "Derecho Económico Especial|Derecho de Familia|Recursos|Análisis Doctrinal|Derecho Concursal|Filosofía del Derecho",
        "Derecho Tributario I|Derecho Sucesorio|Derecho Procesal Penal|Metodología de la Investigación I|"
        "Contratación Comercial y Contratos Mercantiles|Clínica Jurídica I",
        "Derecho Tributario II|Derecho Internacional Privado|Litigación Oral|Metodología de la Investigación II|Clínica Jurídica II"]),
    ("ENFERMERIA", "grado", "2024/01/Enfermeria.pdf", [
        "Biología Celular|Química General y Orgánica|Anatomía General|Matemáticas Aplicadas a la Salud|Inglés Aplicado a la Salud|"
        "Introducción a la Enfermería|Comunicación Efectiva y Resolución de Problemas",
        "Bioquímica|Histoembriología|Anatomía Aplicada a la Enfermería|Fisiología General y de Sistemas|Proceso de Enfermería Básica|"
        "Trabajo en Equipo",
        "Bases de la Investigación Científica|Psicología General|Primeros Auxilios|Fisiopatología|Farmacología General|"
        "Proceso de Enfermería Aplicada|Derechos Humanos y Ciudadanía",
        "Psicología Evolutiva|Microbiología y Parasitología|Fisiopatología de Sistemas|Enfermería en Salud Familiar y Comunitaria I|"
        "Farmacología Clínica para Enfermería|Enfermería Integral I",
        "Bioestadística|Enfermería Médico-Quirúrgico I|Enfermería en Salud Familiar y Comunitaria II|"
        "Gestión del Cuidado del Niño y Adolescente I|Alimentación y Nutrición|Desarrollo Humano Sostenible",
        "Metodología de la Investigación|Epidemiología e IAAS|Enfermería Médico-Quirúrgico II|"
        "Gestión del Cuidado del Niño y Adolescente II|Gestión del Cuidado Geriátrico I",
        "Enfermería en Urgencia Adulto y Niño|Salud Ocupacional|Gestión y Administración en Enfermería|Gestión del Cuidado Geriátrico II",
        "Enfermería en Salud Mental y Psiquiatría|Salud Digital|Gerencia en Enfermería|Enfermería Integral II|Ética Profesional"]),
    ("TERAPIA OCUPACIONAL", "grado", "2024/12/Malla-Curricular-Terapia-Ocupacional.pdf", [
        "Introducción a la Terapia Ocupacional|Biología Celular|Desarrollo del pensamiento creativo|Matemáticas Aplicadas a la Salud|"
        "Socioantropología|Comunicación Efectiva y Resolución de Problemas",
        "Ocupación Humana I Fundamento y Epistemología|Neurociencias|Anatomía General|Psicología General|"
        "Fisiología Aplicada a la Terapia Ocupacional|Trabajo en Equipo",
        "Inglés Aplicado a la Salud|Bases de la Investigación Científica|Anatomía funcional y biomecánica I|Patología General|"
        "Ocupación Humana II Modelos de Intervención|Psicología Social|Derechos Humanos y Ciudadanía",
        "Farmacología para la Terapia Ocupacional|Ocupación Humana III Estrategias de Intervención|Neurología|"
        "Anatomía Funcional y Biomecánica II|Psicología Evolutiva y del desarrollo|"
        "Integrado Clínico I Procesos de Intervención en Terapia Ocupacional",
        "Bioestadística|Tecnología de Apoyo y Ortesis I|Psicomotricidad y juego|Psicopatología Infantojuvenil|"
        "Proceso de enfermedad Neuromusculoesquelética|Integrado Clínico II Intervención en Terapia de Ocupacional|"
        "Desarrollo Humano Sostenible",
        "Metodología de la Investigación|Tecnología de apoyo y Ortesis II|Salud Mental y Psiquiatría Adulto|Salud Ocupacional y Ergonomía|"
        "Proceso de enfermedad neuromusculoesquelética infantojuvenil|Integrado Clínico en Salud Física",
        "Estrategias de Intervención en Salud Física Infanto juvenil|Administración y Gestión en Salud|"
        "Estrategias de Intervención en salud física adulto|Ética Profesional|Integrado Clínico en Salud mental",
        "Estrategias de intervención en Salud Mental y Psiquiatría Adulto|"
        "Estrategias de Intervención en Salud Física Adulto Mayor y Gerontología|Estrategias de intervención Comunitaria RBC|"
        "Integrado Clínico en Estrategias de Evaluación e Intervención en Terapia Ocupacional|Deontología Profesional"]),
    ("TECNICO NIVEL SUPERIOR EN ENFERMERIA", "tecnicatura", "2024/03/TNS-Enfermeria_2024.pdf", [
        "Introducción a la Bioquímica|Matemáticas Aplicadas|Anatomía General|Introducción al Rol del TNSE y Bioética|Inglés Técnico|"
        "Comunicación Oral y Escrita",
        "Primeros Auxilios|Atención de Enfermería en Salud Familiar y Comunitaria|Fisiología General y Fisiopatología Básica|"
        "Manejo Digital en la Atención Clínica de Salud|Farmacología y Administración de Medicamentos|Taller de Formación General",
        "Rol del TNSE en Salud Mental|TNSE en el Proceso de Enfermería y Gestión del Riesgo|Rol del TNSE en la Atención del Adulto Mayor|"
        "Rol del TNSE en la Atención Gineco Obstétrica|Intervención Clínica Integrada",
        "Intervención de Enfermería Médico Quirúrgico|Técnicas en Enfermería Aplicada a la Simulación|"
        "Rol del TNSE en la Atención del Paciente en Infancia y Adolescencia|Atención en Enfermería en Urgencia y Prehospitalaria|"
        "Intervención Clínica en Paciente Hospitalizado|Taller de Sello Institucional"]),
    ("INGENIERIA INDUSTRIAL (PLAN DE CONTINUIDAD)", "grado", "2024/12/Malla-Curricular-Ingenieria-Industrial-PCE.pdf", [
        "Álgebra|Física General|Ofimática|Inglés I|Introducción a la Ingeniería y sus Procesos|Prevención de Riesgos|"
        "Derechos Humanos y Ciudadanía",
        "Cálculo|Física Superior|Computación Aplicada|Inglés II|Gestión y Dirección de Organizaciones|Probabilidad y Estadística",
        "Ecuaciones Diferenciales|Mecánica de Fluidos y Termodinámica|Mecánica y Resistencia de Materiales|Inglés III|"
        "Operaciones Unitarias|Economía General|Administración Financiera y de Costos|Desarrollo Humano Sostenible",
        "Metodología de la Investigación|Análisis y Control de Procesos Productivos|Mantenimiento e Indicadores en la Industria|"
        "Ingeniería Económica|Diseño y Evaluación de Proyectos|Emprendimiento, Innovación y Tecnología",
        "Métodos de Optimización|Administración de la Producción y las operaciones|Planificación Estratégica|Teorías de Decisiones|"
        "Gestión Logística|Ética Profesional"]),
    ("INGENIERIA EN MECANICA (PLAN DE CONTINUIDAD)", "grado", "2025/02/Malla-Curricular-Ingenieria-Mecanica-PCE2x.pdf", [
        "Álgebra|Física|Olehidráulica y Neumática Aplicada|Gestión del Mantenimiento|Computación Aplicada|CAD en Ingeniería|"
        "Derechos Humanos y Ciudadanía",
        "Cálculo|Fluidos y Termodinámica|Probabilidad y Estadística|Instrumentación y Control Industrial|Mantenimiento Predictivo",
        "Ecuaciones Diferenciales|Mecánica y Resistencia de Materiales|Inspección y Control del Mantenimiento|Análisis de Vibraciones|"
        "Elementos de Máquinas|Mantenimiento Electromecánico|Desarrollo Humano Sostenible",
        "Economía General|Diseño y Evaluación de Proyectos|Análisis de Fallas y Confiabilidad|Diseño Mecánico|"
        "Emprendimiento, Innovación y Tecnología|Metodología de Investigación",
        "Dirección y Gestión de Empresas|Métodos de Optimización|Técnicas Avanzadas de Prevención de Riesgos para Procesos Industriales|"
        "Gestión y Control de Calidad|Deontología Profesional"]),
    ("INGENIERIA EN MINAS (PLAN DE CONTINUIDAD)", "grado", "2025/02/Malla-Curricular-Ingenieria-en-Minas-PCE2x-1-1.pdf", [
        "Álgebra|Física|Computación Aplicada|Introducción a la Ingeniería en Minas|Procesamiento de Minerales|"
        "Derechos Humanos y Ciudadanía",
        "Cálculo|Fluidos y Termodinámica|Probabilidad y Estadística|Geología Estructural y de Minas|Topografía de Minas",
        "Ecuaciones Diferenciales|Mecánica y Resistencia de Materiales|Sistemas de Explotación Subterráneo|"
        "Cálculo y Balance Metalúrgico|Prospección y Evaluación de Yacimientos Mineros|Desarrollo Humano Sostenible",
        "Mecánica de Rocas|Diseño y Evaluación de Proyectos|Sistemas de Explotación a Rajo Abierto|"
        "Parámetros y Circuitos de Ventilación de Minas|Metodología de Investigación",
        "Legislación Laboral y Minera|Servicios Mineros|Proyecto Minero|Seguridad Minera y Salud Ocupacional|Deontología Profesional"]),
    ("INGENIERIA EN ELECTRICIDAD (PLAN DE CONTINUIDAD)", "grado", "2025/02/Malla-Curricular-Ingenieria-en-Electricidad-PCE2x.pdf", [
        "Álgebra|Física|Electricidad en Corriente Continua|Computación Aplicada|Instrumentación y Calibración Industrial|"
        "Derechos Humanos y Ciudadanía",
        "Cálculo|Fluidos y Termodinámica|Probabilidad y Estadística|Energías Renovables|Electricidad en Corriente Alterna|"
        "Reglamentación Eléctrica",
        "Ecuaciones Diferenciales|Mecánica y Resistencia de Materiales|Aplicación y Proyectos de Energías Renovables|Máquinas Eléctricas|"
        "Planos Eléctricos - CAD|Electrónica de Potencia|Desarrollo Humano Sostenible",
        "Sistemas de Control Eléctrico|Redes de Comunicación Industrial|Prevención de Riesgos Eléctricos|"
        "Centrales de Generación y Energía|Subestaciones Eléctricas|Administración de Personas y Empresas|Metodología de Investigación",
        "Sistemas Eléctricos de Potencia|Protecciones y Puesta a Tierra|Líneas de Distribución de Energía|"
        "Diseño y Evaluación de Instalaciones Eléctricas|Mantenciones Eléctricas|Deontología Profesional",
        "Proyectos de Ingeniería Eléctrica"]),
    ("TECNICO DE NIVEL SUPERIOR EN MINERIA Y METALURGIA", "tecnicatura", "2025/02/Malla-Curricular-TNS-en-Mineria-y-Metalurgia2x.pdf", [
        "Matemáticas I|Física General|Química|Introducción a la Minería y Metalurgia|Ofimática y Herramientas Computacionales|"
        "Prevención de Riesgos|Comunicación Oral y Escrita",
        "Matemáticas II|Geología y Mineralogía|Bases de las Operaciones Mineras|Fundamentos de Metalurgia Extractiva|"
        "Diseño Asistido por Computadora|Taller de Habilidades Laborales",
        "Perforación y Tronadura en Minería Subterránea|Métodos de Explotación en Minería Subterránea|Minería y Medio Ambiente|"
        "Topografía e Interpretación de Planos|Procesos Metalúrgicos|Electrotecnia",
        "Perforación y Tronadura en Minería a Rajo Abierto|Métodos de Explotación en Minería a Rajo Abierto|Ventilación de Minas|"
        "Normativa en la Minería|Procesos Hidrometalúrgicos|Tecnologías de Innovación en Minería y Metalurgia|"
        "Taller de Habilidades Ciudadanas"]),
]


def filas() -> list[list]:
    return [["CHL", "46", programa, nivel, (n + 1) // 2, f"semestre {n}", materia, BASE + url]
            for programa, nivel, url, semestres in PLANES for n, materias in enumerate(semestres, 1) for materia in materias.split("|")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
