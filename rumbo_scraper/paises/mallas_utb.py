"""Bolivia: Universidad Tecnológica Boliviana. Each career's page shows its grid as a picture; they are transcribed here with the number each
subject's code gives it, and a semester whose numbers are not 1, 2, 3... is an error, so no box can be missed. The two subjects of the
last row ("Asignaturas Optativas": Interculturalidad and Idioma Originario) are left out. Three careers cite the PDF of the same page,
whose grid is written text, and leave out the "Taller de Grado".

    python -m rumbo_scraper.paises.mallas_utb SALIDA.tsv
"""
import csv
import re
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_umsa import leer as leer_malla

UTB = "universidad-tecnologica-boliviana"
FOTO = "https://utb.edu.bo/wp-content/uploads/2026/01/plan-e-{}-01-scaled.webp"
FOLLETO = "https://utb.edu.bo/wp-content/uploads/2026/02/{}.pdf"

# (programme, picture, "semester: number subject; ...")
PLANES = [
    ("Derecho", "derecho", """
1: 1 Teoría General del Derecho y Pluralismo Jurídico; 2 Derecho Romano; 3 Historia del Pensamiento Político y Teoría del Estado; 4 Criminología y Política Criminal; 5 Tecnologías Digitales
2: 1 Organización Judicial y Ministerio Público; 2 Derecho Civil I; 3 Derecho Constitucional y Garantías Constitucionales; 4 Derecho Penal I; 5 Derecho Agroambiental
3: 1 Derecho Laboral y Seguridad Social; 2 Derecho Civil II; 3 Derecho Administrativo y su Procedimiento; 4 Derecho Penal II; 5 Derechos de Autor y Patentes
4: 1 Derecho Autonómico y Municipal; 2 Derecho Civil III; 3 Derecho Procesal Constitucional; 4 Derechos Humanos, Género e Interculturalidad; 5 Derecho de Familia, Niño, Niña y Adolescente
5: 1 Derecho Notarial y Gestión de Documentos Digitales; 2 Derecho Civil IV; 3 Derecho Tributario; 4 Medicina Legal; 5 Derecho Minero y de Hidrocarburos
6: 1 Derecho Informático y Ciberseguridad Legal; 2 Derecho Civil V; 3 Derecho Comercial, Financiero y las Fintech; 4 Derecho Procesal Penal y Litigación; 5 Derecho Internacional e Integración
7: 1 Procedimientos Especiales, Conciliación y Arbitraje; 5 Derecho Aduanero; 2 Derecho Procesal Civil y Gestión de Procesos; 4 Criminalística y Evidencia Digital; 3 Investigación Aplicada
8: 1 Filosofía Jurídica y Ética Profesional; 2 Práctica Forense Civil; 4 Práctica Forense Penal; 3 Taller de Grado
"""),
    ("Ingeniería Civil", "ing-civil", """
1: 1 Dibujo para Ingeniería; 4 Cálculo I; 5 Física I; 3 Álgebra Lineal y Teoría Matricial; 2 Programación para Ingeniería Civil; 6 Tecnologías Digitales
2: 1 Arquitectura y Urbanismo; 4 Cálculo II; 5 Física II; 3 Probabilidad y Estadística; 2 Geología y Geomorfología
3: 1 Topografía; 4 Ecuaciones Diferenciales; 2 Materiales de Construcción; 5 Hidráulica I; 3 Mecánica de Suelos I; 6 Instalaciones Eléctricas
4: 1 Sistemas de Información Geográfica; 3 Resistencia de Materiales I; 4 Estabilidad y Tipología de las Estructuras; 5 Mecánica de Suelos II; 2 Tecnología del Hormigón
5: 1 Resistencia de Materiales II; 5 Análisis Estructural I; 2 Hidráulica II; 3 Hidrología Aplicada; 4 Análisis Numérico y Elementos Finitos
6: 6 Carreteras I; 2 Maquinaria y Equipo; 4 Análisis Estructural II; 1 Planificación y Administración de Obras; 3 Ingeniería Sanitaria I; 5 Hormigón Armado I
7: 1 Carreteras II; 3 Estructuras de Madera; 4 Ingeniería Legal; 2 Ingeniería Sanitaria II; 5 Hormigón Armado II
8: 5 Pavimentos; 2 Estructuras Metálicas; 4 Fundaciones; 1 Investigación Aplicada; 6 Obras Hidráulicas; 3 Estructura de Hormigón Preesforzado
9: 1 Dinámica Estructural y Sismoresistente; 2 Taller de Grado; 3 Plantas PTAR - PTAP; 4 Diseño de Puentes
"""),
    ("Ingeniería Comercial", "ing-comerc", """
1: 1 Economía de Negocios; 3 Gestión Empresarial; 2 Contabilidad Empresarial; 5 Matemática Empresarial; 4 Tecnologías Digitales
2: 1 Microeconomía; 2 Derecho Comercial; 3 Contabilidad Intermedia; 5 Cálculo; 4 Gestión de Talento Humano
3: 1 Macroeconomía; 2 Matemática Financiera; 3 Contabilidad de Costos; 5 Análisis Estadístico I; 6 Marketing; 4 Derecho Laboral
4: 1 Administración de Presupuestos; 2 Contabilidad Bancaria; 3 Administración Financiera I; 4 Análisis Estadístico II; 5 Marketing Estratégico
5: 1 Economía Fiscal; 3 Criptoeconomía y Fintech; 4 Administración Financiera II; 2 Administración de Operaciones; 5 Marketing Digital
6: 1 Ingeniería Económica; 2 Planificación Estratégica; 3 Investigación Operativa; 5 E-Business; 4 Neuromarketing
7: 1 Plan de Negocio; 3 Gerencia Empresarial; 2 Preparación y Evaluación de Proyectos; 4 Gestión y Calidad Total; 5 Econometría; 6 Investigación Aplicada
8: 1 Simulación Digital de Emprendimiento; 2 Sistemas Financieros y Seguros; 3 Negociación Empresarial; 4 Finanzas Electrónicas; 5 Taller de Grado
"""),
    ("Ingeniería de Sistemas", "ing-sistemas", """
1: 1 Álgebra Elemental; 3 Cálculo Diferencial e Integral; 6 Lógica Computacional; 5 Economía Empresarial; 2 Física I; 4 Tecnologías Digitales
2: 1 Álgebra Lineal; 3 Cálculo Vectorial; 4 Planificación Estratégica de Sistemas; 2 Modelo Estadístico y Probabilidad; 5 Estructura de Datos
3: 1 Ecuaciones Diferenciales; 2 Diseño de Base de Datos I; 3 Diseño y Análisis de Sistemas; 4 Programación Web; 6 Fundamentos Electrónicos; 5 Ingeniería de Redes I
4: 1 Computación en la Nube; 2 Diseño de Base de Datos II; 3 Ingeniería de Software; 4 Programación Avanzada y Funcional; 5 Ingeniería de Redes II
5: 6 Investigación de Operaciones I; 2 Aplicación de Sistemas Operativos; 3 Minería de Datos; 4 Internet de las Cosas; 1 Auditoría de Sistemas y Gestión de Calidad; 5 Gestión de Proyectos y Emprendimientos
6: 5 Investigación de Operaciones II; 3 Ingeniería de Sistemas I; 2 Big Data; 4 Ciberseguridad; 1 Programación de Sistemas Inteligentes
7: 5 Ingeniería de Control; 2 Ingeniería de Sistemas II; 1 Investigación Aplicada; 4 Robótica; 3 Ciencia de Datos y Machine Learning; 6 Sistemas Embebidos
8: 2 Inteligencia Artificial; 1 Taller de Grado; 4 Modelado y Simulación; 3 Legislación y Normativas Digitales
"""),
    ("Ingeniería Electrónica", "ing-electro", """
1: 1 Álgebra Elemental; 2 Física I; 3 Cálculo Diferencial e Integral; 5 Programación con Innovación Tecnológica I; 6 Fundamentos Electrónicos; 4 Tecnologías Digitales
2: 1 Álgebra Lineal; 2 Física II; 3 Cálculo Vectorial; 5 Programación con Innovación Tecnológica II; 4 Medidas e Instrumentos
3: 3 Modelado Estadístico y Probabilidad; 1 Ecuaciones Diferenciales; 2 Campos Electromagnéticos; 4 Análisis de Circuitos I; 5 Sistemas Electrónicos Digitales I y Laboratorio; 6 Señales y Sistema de Telecomunicaciones
4: 1 Matemática Aplicada a Electrónica; 3 Antenas; 2 Sistemas Electrónicos Análogos I y Laboratorio; 4 Análisis de Circuitos II; 5 Sistemas Electrónicos Digitales II y Laboratorio
5: 1 Sistemas Electrónicos de Potencia; 6 Investigación de Operaciones; 3 Ingeniería de Control I y Laboratorio; 2 Sistemas Electrónicos Análogos II y Laboratorio; 4 Microcontroladores y Laboratorio; 5 Ingeniería de Redes I
6: 1 Procesamiento Digital de Señales; 2 Sistemas Embebidos; 3 Ingeniería de Control II y Laboratorio; 5 Gestión de Proyectos y Emprendimientos; 4 Comunicaciones Inalámbricas y Redes Móviles
7: 1 Investigación Aplicada; 2 Automatización Industrial; 3 Internet de Las Cosas; 6 Comunicaciones Ópticas; 5 Gestión Empresarial y Seguridad Industrial; 4 Sistemas CAD/CAM
8: 1 Taller de Grado; 2 Control y Robótica Inteligente; 3 Inteligencia Artificial y Aprendizaje Automático; 4 Legislación y Normativas Digitales
"""),
    ("Ingeniería en Ecología y Medio Ambiente", "ing-eco", """
1: 1 Vitalogía; 2 Ecología; 3 Tecnologías Digitales; 4 Fitomórfia; 5 Álgebra; 6 Faunística Avanzada
2: 1 Zoofisiotaxia y Fitoadaptómica; 2 Química Ambiental; 3 Big Data; 4 Fitogenómica Integral; 5 Física
3: 1 Ética y Justicia Ambiental; 2 Inteligencia Climatológica; 3 Bioadministración Sustentable; 4 Terragenética Estructural; 5 Bioestadística; 6 Geomorfología Aplicada
4: 1 Faunagestión Regenerativa; 2 Sistemas Ecofuncionales; 3 Biodiversidad; 4 Sustratología Dinámica; 5 Ciclo Hidrodinámico
5: 1 Nanotecnologías Ambientales; 2 Alfabetización Ambiental; 3 Legislación y Política Ambiental; 4 Evaluación de Impacto Ambiental; 5 Red Regenerativa; 6 Modelos Transformativos
6: 1 Diseños Experimentales; 2 Limnología y Dinámica de Cuencas; 3 Ciclo Regenerativo de Residuos; 4 Sincronización Eco-territorial; 5 Teledetección Geográfica
7: 2 Ecoenergías Disruptivas; 1 Investigación Aplicada; 3 Eco-vigilancia Inteligente; 5 Resiliencia Adaptativa; 4 Fiscalización Ambiental; 6 Simulación Predictiva Climática
8: 1 Taller de Grado; 2 Restitución de Ecosistemas; 3 Protocolo Biosinérgico; 4 Preparación y Evaluación de Proyectos
"""),
    ("Administración de Empresas", FOLLETO.format("Administracion-de-Empresas"), """
1: 1 Administración para los Negocios; 2 Tecnologías Digitales; 3 Contabilidad Básica; 4 Comportamiento Organizacional y Social; 5 Matemática Aplicada
2: 1 Gestión del Talento Humano I; 3 Fundamentos de la Economía; 5 Contabilidad Intermedia; 4 Legislación Empresarial; 2 Estadística y Análisis de Datos
3: 1 Gestión del Talento Humano II; 2 Microeconomía; 5 Contabilidad de Costos; 4 Marketing; 3 Estadística Aplicada
4: 2 Gestión Estratégica y Organizacional; 4 Macroeconomía; 5 Gestión e Inversión Pública; 1 Marketing Estratégico; 3 Derecho Comercial
5: 1 Gestión de Procesos; 5 Investigación Operativa; 2 Matemáticas Financieras; 4 Marketing Digital y Ventas; 3 Comercio y Negocios Internacionales
6: 1 Sistemas de Información Gerencial; 4 Gestión de la Producción I; 2 Finanzas Empresariales; 3 Marketing Internacional; 5 Big Data y Business Intelligence
7: 1 Emprendimiento e Innovación Digital; 2 Gestión de la Producción II; 3 Finanzas Corporativas; 4 Preparación y Evaluación de Proyectos; 5 Investigación Aplicada
8: 4 Gerencia Empresarial; 2 Negociación Empresarial; 1 Decisiones Gerenciales; 3 Taller de Grado
"""),
    ("Comercio Internacional", FOLLETO.format("Comercio-Internacional"), """
1: 1 Gestión Empresarial y Aduanas; 2 Economía General de Negocios; 3 Administración Aduanera; 4 Tecnologías Digitales; 5 Matemática Aplicada
2: 1 Legislación Económica; 3 Destinos Aduaneros Especiales; 4 Clasificación Arancelaria y Merceología I; 5 Metrología; 2 Derecho Internacional e Integración
3: 1 Regímenes Aduaneros y Tributarios; 2 Macroeconomía; 4 Clasificación Arancelaria y Merceología II; 3 Análisis Estadístico; 5 Tratados y Convenios Internacionales
4: 1 Derecho Aduanero; 2 Despacho Aduanero; 3 Normas de Origen; 4 Valoración Aduanera; 5 Matemática Financiera
5: 1 Regímenes Transitorios; 2 Taller de Simulación Aduanera; 3 Comercio Exterior e Internacional; 4 Fiscalización Aduanera; 5 Marketing Internacional
6: 1 Organismos Internacionales; 2 Políticas y Estrategias de Comercio Exterior; 3 E-Business; 4 Derecho Económico Internacional; 5 Econometría
7: 1 Diplomacia Internacional; 2 Preparación y Evaluación de Proyectos; 4 Relaciones Internacionales; 5 Criptoeconomía y Fintech; 3 Investigación Aplicada
8: 1 Distribución Física Internacional; 2 Finanzas Internacionales; 4 Redes Logísticas Comerciales; 3 Taller de Grado
"""),
    ("Contaduría Pública", FOLLETO.format("Contaduria-Publica"), """
1: 3 Contabilidad Básica; 2 Tecnologías Digitales; 1 Administración para los Negocios; 4 Comportamiento Organizacional y Social; 5 Matemática Aplicada
2: 1 Contabilidad Intermedia; 2 Fundamentos de la Economía; 3 Normativa Contable; 4 Comercio Internacional; 5 Estadística Aplicada
3: 1 Contabilidad Internacional; 2 Microeconomía; 4 Contabilidad Gubernamental; 3 Legislación Empresarial; 5 Matemática Financiera
4: 1 Contabilidad de Costos I; 2 Contabilidad de Sociedades; 3 Contabilidad Minera y Petrolera; 5 Contabilidad Agropecuaria; 4 Derecho Tributario
5: 1 Contabilidad de Costos II; 2 Contabilidad de Seguros y Servicios; 3 Contabilidad Bancaria; 4 Análisis e Interpretación de Estados Financieros; 5 Preparación y Evaluación de Proyectos
6: 1 Auditoría Financiera I; 2 Auditoría de Sistemas de Información Tecnológica I; 3 Bancaria y Gestión de Riesgos; 4 Auditoría Ambiental; 5 Auditoría Impositiva
7: 1 Auditoría Financiera II; 2 Auditoría de Sistemas de Información Tecnológica II; 3 Auditoría Operativa; 4 Investigación Aplicada; 5 Auditoría de Proyectos
8: 1 Auditoría Forense; 2 Gabinete de Auditoría; 3 Auditoría Gubernamental; 4 Taller de Grado
"""),
]


def leer(programa: str, foto: str, malla: str) -> list[tuple]:
    lineas = []
    for linea in malla.strip().splitlines():
        semestre, materias = linea.split(": ", 1)
        numeradas = [re.fullmatch(r"(\d) (.+)", m).groups() for m in materias.split("; ")]
        if sorted(int(n) for n, _ in numeradas) != list(range(1, len(numeradas) + 1)):
            raise ValueError(f"{programa}, semestre {semestre}: números {[n for n, _ in numeradas]}")
        lineas.append(f"{semestre}: " + "; ".join(m for _, m in numeradas if not (foto.endswith(".pdf") and m == "Taller de Grado")))
    return leer_malla(UTB, programa, "grado", foto if foto.endswith(".pdf") else FOTO.format(foto), "\n".join(lineas))


def filas() -> list[tuple]:
    return [fila for plan in PLANES for fila in leer(*plan)]


def main() -> None:
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(filas())
    print(len(filas()), "filas,", len(PLANES), "programas")


if __name__ == "__main__":
    main()
