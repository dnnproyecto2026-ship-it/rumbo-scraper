"""Plans of studies of Universidad de los Andes (Chile), from the grid each career's admission page links.

    python -m rumbo_scraper.paises.mallas_uandes SALIDA.tsv

writes the rows `planes cargar` reads. Most grids are PDFs with text: a heading "5 semestre" over a column of painted boxes,
one subject in each (a box over two columns lasts both semesters). The engineering and teaching ones are drawings with no
text: they are transcribed here by eye, and `planes cargar` checks each name against its own reading of the drawing.

Left out: what the student chooses (minors, electives, the optional general studies "PEG", the optional seminars) and the
boxes of one mención, painted white. The fourth year of International Business names no subjects. Ingeniería Civil Química is
not loaded: the registry gives it 3.5 years (after a common plan of two) and the grid shows the eleven semesters.
"""
from __future__ import annotations

import csv
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_ucn import _palabras, _paginas
from rumbo_scraper.paises.wiener import _lineas

CODIGO = "34"
DOCUMENTOS = "https://admision.uandes.cl/docs/default-source/carreras/documentos-area-"
MALLAS = {  # the grid -> the programme as the registry names it (level "grado")
    "comunicacion/documentos-periodismo/malla_periodismo_y_comunicacion_estrategica_uandes.pdf?sfvrsn=8c1a79be_8":
        "PERIODISMO Y COMUNICACION ESTRATEGICA",
    "comunicacion/documentos-publicidad/malla_marketing_publicidad_uandes.pdf?sfvrsn=70d7f490_4": "MARKETING Y PUBLICIDAD",
    "humanidades/documentos-derecho/malla_derecho_uandes.pdf": "DERECHO",
    "humanidades/documentos-derecho-filosofia/malla-derecho-y-filosofia.pdf": "DOBLE LICENCIATURA EN DERECHO Y FILOSOFIA",
    "humanidades/documentos-derecho-e-historia/malla_derecho_e_historia_uandes.pdf": "DOBLE LICENCIATURA EN DERECHO E HISTORIA",
    "humanidades/documentos-filosofia/malla-filosofia-uandes.pdf": "FILOSOFIA",
    "humanidades/documentos-historia/malla-historia-uandes.pdf": "HISTORIA",
    "ingenieria-y-administracion/international-business/malla-international-business.pdf?sfvrsn=79eb8e2d_7": "INTERNATIONAL BUSINESS",
    "salud/documentos-enfermeria/malla_enfermeria_uandes.pdf": "ENFERMERIA",
    "salud/documentos-kinesiologia/malla_kinesiologia_uandes.pdf?sfvrsn=caf1ca7e_11": "KINESIOLOGIA",
    "salud/documentos-medicina/malla_medicina_uandes.pdf": "MEDICINA",
    "salud/documentos-obstetricia-y-puericultura/malla_obstetricia_y_puericultura_uandes.pdf": "OBSTETRICIA Y PUERICULTURA",
    "salud/documentos-odontologia/malla-odontologia-uandes.pdf": "ODONTOLOGIA",
    "salud/documentos-psicologia/malla_psicologia_uandes.pdf": "PSICOLOGIA",
    "salud/documentos-terapia-ocupacional/malla_terapia_ocupacional_uandes.pdf?sfvrsn=cfb40237_16": "TERAPIA OCUPACIONAL",
}

_CIVIL = [  # the four semesters every engineering shares
    "Introducción al Cálculo; Introducción al Álgebra y Geometría; Fundamentos de Química; Programación; "
    "Bases para el Estudio de Ingeniería; Taller de Proyectos de Ingeniería; Teología I; Antropología Filosófica",
    "Álgebra Lineal; Cálculo I; Introducción a la Mecánica; Fundamentos de Economía; Teología II; Inglés ALTE 3",
    "Ecuaciones Diferenciales; Cálculo II; Mecánica y Ondas; Teoría de Probabilidades",
    "Estadística Aplicada; Electricidad y Magnetismo; Termodinámica; Estática; Ética",
]
DIBUJADAS = {  # one string per semester
    "ingenieria-y-administracion/ingenieria-civil-electrica/malla-ingenieria-civil-electrica-uandes.pdf": ("INGENIERIA CIVIL ELECTRICA", _CIVIL + [
        "Análisis de Circuitos; Señales y Sistemas; Sistemas Digitales; Métodos Numéricos; Filosofía de las Ciencias",
        "Sistemas Electrónicos; Procesamiento de Señales; Optical Systems; Diseño de Sistemas Embebidos; Arquitectura de Computadores; "
        "Pre-Professional Practice",
        "Sistemas Electrónicos Avanzados; Introducción a las Comunicaciones; Conversión de Energía; Pensamiento Algorítmico Aplicado; "
        "Pensamiento de Diseño Aplicado a Ingeniería",
        "Proyecto de Diseño Eléctrico; Control Automático; Potencia Eléctrica; Comunicaciones Digitales",
        "Electrónica de Potencia; Sistemas de Potencia; Artificial Intelligence; Mercados Eléctricos",
        "Fundamentos de Energías Renovables; Redes de Comunicación; Proyecto de Título I; Proyecto Eléctrico; Seminario Ética Profesional; "
        "Professional Practice",
        "Proyecto de Título II"]),
    "ingenieria-y-administracion/ingenieria-civil-en-ciencias-de-la-computacion/malla-ingenieria-civil-en-ciencias-de-la-computacion.pdf": (
        "INGENIERIA CIVIL EN COMPUTACION", _CIVIL + [
            "Paradigmas de Programación; Programación de Bajo Nivel; Bases de Datos; Métodos Estadísticos; Filosofía de las Ciencias",
            "Sistemas Operativos y Redes; Arquitectura de Computadores; Estructura de Datos y Algoritmos; Web Technologies; "
            "Taller de Diseño Digital y Fabricación 3D; Pre-Professional Practice",
            "Algorithms and Competitive Programming; Fundamentos de Ciberseguridad; Artificial Intelligence; "
            "Diseño y Desarrollo de Sistemas IoT; Pensamiento de Diseño Aplicado a Ingeniería",
            "Proyecto de Desarrollo de Software; Aplicaciones Móviles; Almacenamiento y Procesamiento Masivo de Datos; "
            "Introducción a la Ingeniería de Software",
            "Software Design; User Experience Design; Inteligencia Artificial Aplicada; Sistemas Embebidos",
            "Gestión de Proyectos de Software; Software Architecture; Proyecto de Título I; Seminario Ética Profesional; Professional Practice",
            "Emprendimiento e Innovación en Software; Proyecto de Título II"]),
    "ingenieria-y-administracion/ingenieria-civil-en-obras-civil/malla-ingenieria-civil-obras-civiles.pdf": (
        "INGENIERIA CIVIL EN OBRAS CIVILES", _CIVIL + [
            "Mecánica de Materiales; Topografía Aplicada; Métodos Numéricos; Taller de Diseño Digital y Fabricación 3D; Filosofía de las Ciencias",
            "Análisis Estructural; Sistemas de Transporte; Fluid Mechanics; Materiales de Construcción; Taller de Inteligencia Artificial; "
            "Pre-Professional Practice",
            "Hormigón Armado; Dynamics of Structures; Hidráulica; Pensamiento Algorítmico Aplicado; Pensamiento de Diseño Aplicado a Ingeniería",
            "Diseño por Simulación de Obras Civiles; Métodos y Técnicas de Construcción; Hidrología; Introducción a la Geomecánica",
            "Diseño en Acero; Evaluación de Proyectos de Ingeniería",
            "Tecnología del Hormigón; Proyecto de Título I; Seminario Ética Profesional; Professional Practice",
            "Proyecto Civil; Proyecto de Título II"]),
    "ingenieria-y-administracion/ingenieria-civil-industrial/malla-ingenieria-civil-industrial.pdf": ("INGENIERIA CIVIL INDUSTRIAL", _CIVIL + [
        "Optimización; Microeconomía; Contabilidad y Estados Financieros; Pensamiento Algorítmico Aplicado; Filosofía de las Ciencias",
        "Modelos Estocásticos; Programación Matemática; Macroeconomía; Métodos Estadísticos; Métodos Numéricos; Pre-Professional Practice",
        "Simulación; Econometría; Finanzas I; Taller de Inteligencia Artificial; Pensamiento de Diseño Aplicado a Ingeniería",
        "Diseño y Evaluación de Proyectos Industriales; Gestión de Operaciones; Finanzas II; Series de Tiempo",
        "Organización Industrial; Marketing; Logistics",
        "Gestión Estratégica; Gestión de Personas y Desarrollo Organizacional; Proyecto de Título I; Seminario Ética Profesional; "
        "Professional Practice",
        "Proyecto de Título II"]),
    "ingenieria-y-administracion/ingenieria-comercial/malla-ingenieria-comercial.pdf?sfvrsn=2c94990a_10": ("INGENIERIA COMERCIAL", [
        "Cálculo I; Programación con IA; Introducción a la Economía; Management; Propósito y Marca Personal; Antropología y Economía",
        "Cálculo II; Evidencia Basada en Datos; Microeconomía; Contabilidad I; Pensamiento Crítico; Fe y Razón",
        "Álgebra Lineal; Probabilidad y Datos para Decisiones; Macroeconomía; Marketing; Storytelling; Grandes Libros",
        "Optimización; Inferencia y Predicción con Datos; Tópicos en Economía para Organizaciones; Finanzas; Pensamiento Global; Teología",
        "Econometría; Contabilidad II; Historia del Pensamiento Económico",
        "IA Aplicada; Estrategia para los Negocios; Data Storytelling; Inglés Profesional I",
        "Inglés Profesional II; Actualidad Internacional",
        "Ética de la Empresa",
        "Capstone Mención; Liderazgo y Desarrollo Profesional; Derecho de la Empresa; Inserción Laboral; "
        "Actividades de Formación Complementaria; Pensamiento Social Cristiano",
        "Negociación y Trabajo en Equipo; Mentoring Profesional; Práctica Profesional"]),
    "educacion/documentos-educacion-de-parvulos/malla_educacion_de_parvulos_uandes.pdf": ("EDUCACION DE PARVULOS CON MENCIONES", [
        "Desarrollo Profesional Docente I; Lenguaje y Pensamiento; Juego en Educación Inicial; Modelos Curriculares y Planificación; "
        "Fundamentos Biológicos del Aprendizaje; Teología I",
        "Desarrollo Profesional Docente II; Literatura Infantil; Pedagogía para la Diversidad; Planificación y Evaluación de los Aprendizajes; "
        "Desarrollo y Aprendizaje I; Antropología; Teología II",
        "Docencia Aplicada I; Lenguaje y Alfabetización I; Relación con el entorno Natural 1er Ciclo; Lenguajes Artísticos en Educación Inicial; "
        "Metodología de Educación Inicial",
        "Docencia Aplicada II; Relación con el entorno Cultural y Social 1er Ciclo; Razonamiento Lógico Matemático 1er Ciclo; "
        "Desarrollo y Aprendizaje II; Ética",
        "Docencia Aplicada III; Lenguaje y Alfabetización II; Relación con el entorno Cultural y Social 2do Ciclo; "
        "Razonamiento Lógico Matemático 2do Ciclo; Neuromotricidad",
        "Docencia Aplicada IV; Lectura y Escritura: Una Mirada Integradora; Relación con el entorno Natural 2do Ciclo; "
        "Aprendizaje de la Matemática en Kínder y 1°; Evaluación y Estadística",
        "Docencia Aplicada V; Indagación Educativa",
        "Docencia Aplicada VI; Familia en Educación Inicial; Investigación Acción",
        "Práctica Profesional I; Filosofía de la Educación",
        "Práctica Profesional II"]),
    "educacion/documentos-pedagogia-basica/malla_pedagogia_basica.pdf": ("PEDAGOGIA BASICA CON MENCIONES", [
        "Desarrollo Profesional Docente I; Lenguaje y Pensamiento; Manifestaciones Artísticas; Currículum y Planificación; "
        "Fundamentos Biológicos del Aprendizaje; Antropología; Teología I",
        "Desarrollo Profesional Docente II; Literatura Infantil; Pedagogía para la Diversidad; Planificación y Evaluación; "
        "Desarrollo y Aprendizaje I; Teología II",
        "Docencia Aplicada I; Aprendizaje del Lenguaje I; Aprendizaje de la Matemática I; "
        "Aprendizaje de la Historia, Geografía y Ciencias Sociales I; Ética",
        "Docencia Aplicada II; Aprendizaje de la Matemática II; Aprendizaje de las Ciencias Naturales I; Desarrollo y Aprendizaje II",
        "Docencia Aplicada III; Aprendizaje del Lenguaje II; Aprendizaje de la Matemática III; Aprendizaje de las Ciencias Naturales II; "
        "Aprendizaje de la Historia, Geografía y Ciencias Sociales II",
        "Docencia Aplicada IV; Aprendizaje del Lenguaje III; Aprendizaje de la Matemática IV; Aprendizaje de las Ciencias Naturales III; "
        "Aprendizaje de la Historia, Geografía y Ciencias Sociales III",
        "Docencia Aplicada V; Profesor como Formador",
        "Docencia Aplicada VI; Indagación Docente; Filosofía de la Educación",
        "Práctica Profesional I; Investigación en acción",
        "Práctica Profesional II"]),
    "educacion/documentos-pedagogia-basica-bilingue/malla_pedagogia_basica_bilingue_uandes.pdf": ("PEDAGOGIA BASICA BILINGÜE INGLES/ESPAÑOL", [
        "Desarrollo Profesional Docente I; Fundamentos Biológicos del Aprendizaje; Currículum y Planificación; English I; Teología I; Antropología",
        "Desarrollo Profesional Docente II; Desarrollo y Aprendizaje I; Planificación y Evaluación; English II; Teología II",
        "Teaching Practice I; Aprendizaje del Lenguaje I; Teaching and Learning a 2nd Language I; English III",
        "Teaching Practice II; Pedagogía para la Diversidad; Aprendizaje del Lenguaje II; Teaching and Learning a 2nd Language II; English IV",
        "Teaching Practice III; Literacy Development; Teaching and Learning Math I; Teaching and Learning Natural Sciences I; English V; Ética",
        "Teaching Practice IV; Desarrollo y Aprendizaje II; Literacy: Literature; Teaching and Learning Math II; "
        "Teaching and Learning Social Sciences I",
        "Teaching Practice V; Literacy: Writing; Teaching and Learning Math III; Teaching and Learning Social Sciences II; "
        "Teaching and Learning Natural Sciences II",
        "Teaching Practice VI; Teacher Research; Teaching and Learning Math IV; Teaching and Learning Social Sciences III; "
        "Teaching and Learning Natural Sciences III; Filosofía de la Educación",
        "Professional Practicum I; Action Research in the Classroom; English VI",
        "Professional Practicum II; Teacher as Professional"]),
}

A_ELEGIR = re.compile(r"^(Minor\b|Optativo\b|Programa Optativo|Seminario Optativo|Seminario Filosofía$|PEG\b|Asignatura (Optativa|de Profundización)"
                      r"|Electivo$|Diplomado en |During the 4th year|“Semester Abroad|To (be a candidate|sit the Degree))|/ Seminario Optativo", re.I)
CORREGIDAS = {  # misprints, and the general studies courses that are not optional
    "Derech Civil III": "Derecho Civil III",
    "Factcheking y desinformación": "Factchecking y desinformación",
    "Derecho Internacional Publico": "Derecho Internacional Público",
    "Integración Jurídica: Preparación Exámen de Grado": "Integración Jurídica: Preparación Examen de Grado",
    "PEG Teológico (Teología III)": "Teología III",
    "PEG / Teología I": "Teología I",
    "Teología Profundizada HUM310": "Teología Profundizada",
}


def _semestres(palabras: list[dict]) -> list[tuple[list[int], float, float]]:
    """The headings: (its semesters, left edge, bottom). "9-10 semestre" heads two."""
    salida = []
    for p in palabras:
        if p["text"] not in ("semestre", "semester") or p["top"] > 90:  # further down, a note
            continue
        antes = [q for q in palabras if re.match(r"\d", q["text"]) and abs(q["bottom"] - p["bottom"]) < 8 and 0 < p["x0"] - q["x0"] < 40]
        if antes:
            numero = max(antes, key=lambda q: q["x0"])
            salida.append(([int(n) for n in re.findall(r"\d+", numero["text"])], numero["x0"], p["bottom"]))
    return sorted(salida, key=lambda t: t[1])


def malla(documento: Path) -> tuple[list[tuple[tuple[int, ...], str]], str]:
    """([(semesters, subject)], why the grid was not taken)."""
    import pdfplumber

    n = _paginas(documento)
    palabras = _palabras(documento, n)
    titulos = _semestres(palabras)
    numeros = [s for t in titulos for s in t[0]]
    if len(numeros) < 8 or numeros != list(range(1, len(numeros) + 1)):
        return [], f"encabezados {numeros}"
    techo = max(t[2] for t in titulos)
    with pdfplumber.open(documento) as pdf:
        pagina = pdf.pages[n - 1]
        cajas = [r for r in pagina.rects if r["height"] > 15 and r["width"] > 30 and r["top"] > techo - 2 and r["bottom"] < pagina.height * 0.83]
        fondo = max(r["bottom"] for r in cajas)
        dibujo = pagina.to_image(resolution=72).original.convert("RGB")
    contenido: dict[tuple, list[dict]] = {}
    for p in palabras:
        x, y = (p["x0"] + p["x1"]) / 2, (p["top"] + p["bottom"]) / 2
        if not techo < y < fondo:
            continue
        suyas = [r for r in cajas if r["x0"] <= x <= r["x1"] and r["top"] <= y <= r["bottom"]]
        if suyas:
            r = min(suyas, key=lambda r: r["width"] * r["height"])
            contenido.setdefault((r["x0"], r["top"], r["x1"], r["bottom"]), []).append(p)
        elif x < max(r["x1"] for r in cajas) and p["x1"] - p["x0"] > p["bottom"] - p["top"]:  # the vertical labels are outside the grid
            return [], f"palabra fuera de las cajas: {p['text']}"
    materias = []
    for (x0, arriba, x1, abajo), suyas in sorted(contenido.items()):
        nombre = " ".join(p["text"] for linea in _lineas(suyas) for p in linea)
        blanca = min(dibujo.getpixel((int(x1 - 4), int(abajo - 4)))) > 250  # white inside its border: only one mención takes it
        nombre = re.sub(r"\s*(\*+|\(Bimestral\))$", "", nombre)
        nombre = CORREGIDAS.get(nombre, nombre)
        semestres = tuple(s for t in titulos if x0 - 9 < t[1] < x1 - 9 for s in t[0])
        if blanca or A_ELEGIR.search(nombre):
            print(f"      afuera {semestres}: {nombre}")
        elif not semestres:
            return [], f"caja sin semestre: {nombre}"
        else:
            materias.append((semestres, nombre))
    return materias, ""


def _leer(archivo: str) -> tuple[list[tuple[tuple[int, ...], str]], str]:
    return malla(planes.descargar(DOCUMENTOS + archivo))


def escribir(destino: Path) -> None:
    filas = []

    def sumar(archivo: str, programa: str, materias: list[tuple[tuple[int, ...], str]], motivo: str) -> None:
        print(f"{programa[:60]:60} {len({s for ss, _ in materias for s in ss}):2} semestres {len(materias):3} mat {motivo}")
        for semestres, nombre in sorted(materias, key=lambda m: m[0]):
            periodo = f"semestre {semestres[0]}" if len(semestres) == 1 else f"semestres {semestres[0]} y {semestres[-1]}"
            filas.append(["CHL", CODIGO, programa, "grado", (semestres[0] + 1) // 2, periodo, nombre, DOCUMENTOS + archivo])

    with ProcessPoolExecutor(6) as procesos:
        for (archivo, programa), (materias, motivo) in zip(MALLAS.items(), procesos.map(_leer, MALLAS)):
            sumar(archivo, programa, materias, motivo)
    for archivo, (programa, semestres) in DIBUJADAS.items():
        sumar(archivo, programa, [((n,), m) for n, ms in enumerate(semestres, 1) for m in ms.split("; ")], "(transcrita)")
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
