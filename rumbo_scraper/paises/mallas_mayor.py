"""Plans of studies of Universidad Mayor (Chile, 10), from the grid PDF that each career page of www.umayor.cl and tec.umayor.cl links.

Each subject is a drawn box with its text inside, under a "Semestre n" or "Trimestre n" heading; a subject belongs to the heading above it.
Seven grids are drawings, without text: they are copied by hand below (the verifier reads them with OCR). Diseño and Ingeniería en Administración
have one grid for each mención: only the subjects common to all of them are here. The grids are of the day careers.
Interpretación Musical is not here: one programme in the registry, four grids with little in common.
A technical career has three trimesters a year. Slots without a subject's name (Electivo n, Certificación n) stay out.

    python -m rumbo_scraper.paises.mallas_mayor SALIDA.tsv DIRECTORIO_DE_PDF LISTA_DE_ENLACES
"""
from __future__ import annotations

import csv
import html
import re
import subprocess
import sys
from pathlib import Path

from rumbo_scraper.paises.planes import COLUMNAS

RANURA = re.compile(r"(?i)^(electiv[oa]|certificaci[oó]n|optativ[oa])( de [a-záéíóú ]+)?( ?([ivx]+|\d+))?$")
SOLO_PRESENCIAL = dict.fromkeys(("INGENIERIA COMERCIAL", "INGENIERIA EN ADMINISTRACION"), "presencial")  # they also have an online version
PARTIDAS = {"Electro-magnetismo": "Electromagnetismo", "Electromagne-tismo": "Electromagnetismo", "telecomunica-ciones": "telecomunicaciones",
            "Hipersegmenta-ción": "Hipersegmentación", "profesionaI": "profesional", "microcontrola-dores": "microcontroladores", "farmaceútica": "farmacéutica"}  # a word cut at the end of a line; "lógico-matemático" does carry its hyphen
TNU = "TECNICO UNIVERSITARIO EN "
CARRERAS = {  # the page: (programme in the registry, level)
    "ingenieria-civil-en-computacion-e-informatica-santiago": ("INGENIERIA CIVIL EN COMPUTACION E INFORMATICA", "grado"),
    "ingenieria-civil-en-minas": ("INGENIERIA CIVIL EN MINAS", "grado"),
    "ingenieria-civil-industrial-santiago": ("INGENIERIA CIVIL INDUSTRIAL", "grado"),
    "ingenieria-comercial-santiago": ("INGENIERIA COMERCIAL", "grado"),
    "ingenieria-en-ciencia-de-datos": ("INGENIERIA EN CIENCIA DE DATOS", "grado"),
    "tecnico-en-administracion-de-empresas": (TNU + "ADMINISTRACION DE EMPRESAS", "tecnicatura"),
    "tecnico-en-administracion-publica": (TNU + "ADMINISTRACION PUBLICA", "tecnicatura"),
    "tecnico-en-ciberseguridad": (TNU + "CIBERSEGURIDAD", "tecnicatura"),
    "tecnico-en-contabilidad-general": (TNU + "CONTABILIDAD GENERAL", "tecnicatura"),
    "tecnico-en-informatica": (TNU + "INFORMATICA", "tecnicatura"),
    "tecnico-en-marketing-digital": (TNU + "MARKETING DIGITAL", "tecnicatura"),
    "tecnico-en-mineria-remota-inteligente": (TNU + "MINERIA REMOTA INTELIGENTE", "tecnicatura"),
    "tecnico-en-telecomunicaciones": (TNU + "TELECOMUNICACIONES, CONECTIVIDAD Y REDES", "tecnicatura"),
    "tecnico-universitario-en-enfermeria": (TNU + "ENFERMERIA", "tecnicatura"),
    "tecnico-universitario-en-gestion-comercial": (TNU + "GESTION COMERCIAL", "tecnicatura"),
    "tecnico-universitario-en-odontologia": (TNU + "ODONTOLOGIA", "tecnicatura"),
    "tecnico-universitario-en-quimica-y-farmacia": (TNU + "QUIMICA Y FARMACIA", "tecnicatura"),
    "tecnico-universitario-en-radiologia-y-radiodiagnostico": (TNU + "RADIOLOGIA Y RADIODIAGNOSTICO", "tecnicatura"),
    "tecnico-universitario-gestion-personas": (TNU + "GESTION DE PERSONAS", "tecnicatura"),
    "tecnico-universitario-logistica": (TNU + "LOGISTICA", "tecnicatura"),
    "tecnico-universitario-programacion-computacional": (TNU + "PROGRAMACION COMPUTACIONAL", "tecnicatura"),
}

COPIADAS = {  # the page: (programme, name of the period, a list of subjects per period)
    "animacion-digital-santiago": ("ANIMACION DIGITAL", "semestre", [
        "Storyboard: fundamentos|Principios de animación I|Arte y dibujo I|Modelado 3D: superficies I|Storytelling",
        "Animatic: construcción narrativa|Principios de animación II|Arte y dibujo II|Modelado 3D: superficies II|Historia: animación y videojuegos",
        "Taller de proyecto I|Mecánica del movimiento I|Desarrollo visual I|Modelado 3D: orgánico I",
        "Taller de proyecto II|Mecánica del movimiento II|Desarrollo visual II|Modelado 3D: orgánico II",
        "Cortometraje I: preproducción|Acting I|Cinematic 3D I",
        "Cortometraje II: producción|Acting II|Cinematic 3D II",
        "Investigación para la creación artística",
        "Seminario de titulación I",
        "Práctica profesional|Seminario de titulación II"]),
    "composicion-musical-superior-santiago": ("COMPOSICION MUSICAL SUPERIOR", "anual", [
        "Composición Superior I|Solfeo Superior I|Piano Funcional Superior I|Recreación Estilística I|Análisis de las Formas Musicales I|Contrapunto I|"
        "Orquestación I|Historia de Pintura",
        "Composición Superior II|Solfeo Superior II|Piano Funcional Superior II|Recreación Estilística II|Análisis de las Formas Musicales II|"
        "Contrapunto II|Orquestación II|Estudio de Artes Comparadas",
        "Composición Superior III|Improvisación|Piano Funcional Superior III|Técnicas Digitales I|Orquestación III|"
        "Historia del Desarrollo de Humanidad I",
        "Composición Superior IV|Dirección de Ensamble|Música Aplicada a Medios Comerciales|Técnicas Digitales II|"
        "Formulación y Evaluación de Proyectos Culturales y Gestión de Empresas Culturales|Historia del Desarrollo de Humanidad II"]),
    "cine-santiago": ("CINE", "semestre", [
        "Taller de cine I: lenguaje audiovisual y trabajo en equipo|Dramaturgia y estructura dramática|Apreciación cinematográfica|Edición digital|"
        "Referentes estéticos del arte contemporáneo",
        "Taller de cine II: técnica de filmación, fotografía y sonido|Guión cinematográfico I|Dirección de actuación I|Montaje cinematográfico",
        "Taller de cine III: narración y producción cinematográfica|Guión cinematográfico II|Historia del cine I|Dirección de arte I|"
        "Investigación para la creación artística",
        "Taller de cine IV: puesta en escena - adaptación y fotografía|Historia del cine II|Dirección de arte II|Banda sonora",
        "Taller de cine V: puesta en escena - ficción|Investigación y guion para series de ficción|Filosofía y cine|Dirección de actuación II|"
        "Dirección de fotografía (atmósfera)",
        "Taller de cine VI: documental|Desarrollo de guión|Cine chileno y latinoamericano|Diseño de sonido|Postproducción de imagen|"
        "Producción y emprendimiento cinematográfico",
        "Taller de cine VII: formatos publicitarios|Taller de titulación I: guión - preproducción|Foro de cine actual|"
        "Desarrollo, marketing y distribución cinematográfica",
        "Taller de titulación II: rodaje",
        "Taller de titulación III: postproducción y distribución|Práctica profesional"]),
    "derecho-santiago": ("DERECHO", "semestre", [
        "Teoría política y constitucional|Introducción a la economía|Evolución de las instituciones jurídicas I|Introducción al derecho|Filosofía moral",
        "Estatuto constitucional del poder político|Teoría del acto jurídico|Política económica|Evolución de las instituciones jurídicas II|"
        "Razonamiento jurídico",
        "Derechos, garantías y recursos constitucionales I|Régimen jurídico de los bienes|Jurisdicción y competencia|Derecho económico|"
        "Metodología del análisis jurídico",
        "Derechos, garantías y recursos constitucionales II|Obligaciones|Normas comunes a todo procedimiento|Derecho internacional público",
        "Derecho penal general|Contratos|Procedimiento ordinario y sumario|Taller de litigación I|Derecho de daños",
        "Teoría de la pena y de la participación penal|Derecho de familia|Recursos y procedimientos especiales|Taller de litigación II|"
        "Actos de comercio y personas jurídicas comerciales",
        "Derecho penal especial|Derecho sucesorio|Derecho procesal penal|Taller de litigación III|Contratos mercantiles y derecho concursal",
        "Derecho administrativo I|Derecho internacional privado|Tribunales especiales|Clínica jurídica I|Derecho del trabajo|Derecho tributario general",
        "Derecho administrativo II|Procedimiento de ejecución|Clínica jurídica II|Derecho de los recursos naturales",
        "Cátedra de integración jurídica: instituciones fundamentales del derecho constitucional|"
        "Cátedra de integración jurídica: instituciones fundamentales del derecho civil|"
        "Cátedra de integración jurídica: instituciones fundamentales del derecho procesal|Ética, profesión jurídica e inteligencia artificial"]),
    "diseno-santiago": ("DISEÑO MENCION INDUSTRIAL/GRAFICO/AMBIENTES", "semestre", [
        "Taller I: forma y percepción|Introducción al diseño|Dibujo y pensamiento visual|Lab: diseño digital|Análisis de la forma|"
        "Desafíos creativos de diseño",
        "Taller II: forma y materiales|Diseño y contexto|Dibujo y representación visual|Del plano al volumen|Maquetas y prototipos",
        "Taller III: funcionalidad|Análisis crítico del diseño|Fotografía y composición digital|Tecnologías y materiales|Modelos de negocios",
        "Taller IV: usabilidad|Investigación para el diseño|Ergonomía y factores humanos|Presentación del proyecto|Diseño para un futuro sostenible",
        "Comunicación estratégica",
        "Laboratorio de innovación",
        "Taller de diseño integrado: servicios|Factibilidad y viabilidad|Diseño de servicios y experiencias",
        "Taller de diseño estratégico|Marketing y estrategias digitales|Gestión de diseño",
        "Taller seminario de título|Práctica profesional|Propuesta de valor",
        "Taller de título"]),
    "ingenieria-en-administracion-santiago": ("INGENIERIA EN ADMINISTRACION", "semestre", [
        "Contabilidad I|Introducción a la economía|Administración|Fundamentos de matemáticas I|Herramientas digitales de información",
        "Contabilidad II|Microeconomía I|Fundamentos de matemáticas II|Aplicaciones computacionales en ingeniería",
        "Contabilidad de costos|Macroeconomía|Gestión de personas|Procesos administrativos|Fundamentos de matemáticas III",
        "Marketing operativo|Práctica inicial|Estadística I",
        "Derecho comercial y laboral|Herramientas de gestión presupuestaria|Inglés de negocios I|Métodos cuantitativos para la gestión",
        "Inglés de negocios II|Evaluación de proyectos de inversión|Inteligencia de negocios",
        "Formulación de proyecto aplicado",
        "Proyecto aplicado de titulación|Práctica profesional|Potenciamiento y empleabilidad"]),
    "pedagogia-en-educacion-fisica-santiago": (
        "PEDAGOGIA EN EDUCACION FISICA, DEPORTES Y RECREACION PARA EDUCACION BASICA Y MEDIA", "semestre", [
            "Juego y motricidad|Bases epistemológicas de la educación física|Bases de la motricidad humana|"
            "Bases biológicas, anatómicas y bioenergéticas del mov. hum.|Educar para transformar|Entornos digitales de aprendizaje",
            "Prácticum I: observación crítica en diversos contextos profesionales|Desarrollo y aprendizaje motor|Psicología del desarrollo humano|"
            "Paradigmas de la educación|Habilidades comunicativas",
            "Prácticum II: juego motriz y expresión corpórea en la niñez|Expresión y creatividad|Psicología social en la escuela y la comunidad|"
            "Bases neuro-anatómicas y fisiológicas|Perspectiva crítica del currículum y la evaluación",
            "Prácticum III: iniciación deportiva|Manifestaciones culturales del folclor|Iniciación deportiva|"
            "Fisiología del ejercicio y biomecánica aplicada al mov. hum.|Educar desde la interseccionalidad",
            "Prácticum IV: recreación en contextos de diversidad e inclusión|Recreación, ocio y tiempo libre|"
            "Deporte escolar I: enseñanza y práctica lúdica|Metodología del entrenamiento|Diversidad e inclusión",
            "Prácticum V: contextos deportivos|Recreación en el medio natural|Deporte escolar II: formación deportiva|"
            "Bases científicas del ejercicio para una vida activa y saludable",
            "Prácticum VI: didáctica y evaluación en ef. para la ed básica|Deporte escolar III: formación deportiva|"
            "Didáctica y ev. de la ef. para e. básica|Seminario de Investigación I|Políticas públicas",
            "Prácticum VII: didáctica y evaluación en ef. para la ed media|Especialización en deportes psicomotrices|"
            "Didáctica y ev. de la ef para ed. media|Actividad física adaptada|Seminario de Investigación II",
            "Prácticum VIII: profesional para educación básica|Manifestaciones motrices emergentes y alternativas|"
            "Especialización en deportes sociomotrices|Análisis y procesamiento de información para el aprendizaje",
            "Prácticum IX: profesional para educación media|Profundización de los saberes|Ética y responsabilidad profesional docente"]),
}


def texto_de(palabras: list[dict]) -> str:
    """The words of a box in reading order: lines by height, a line that ends in a hyphen joined to the next one."""
    lineas: list[list[dict]] = []
    for p in sorted(palabras, key=lambda p: p["top"]):
        if lineas and abs(p["top"] - lineas[-1][0]["top"]) < 3:
            lineas[-1].append(p)
        else:
            lineas.append([p])
    texto = " ".join(p["text"] for linea in lineas for p in sorted(linea, key=lambda p: p["x0"]))
    texto = re.sub(r"(?<=\w)- (?=\w)", "-", texto).replace("ﬁ", "fi").replace("ﬂ", "fl")
    return " ".join(PARTIDAS.get(p, p) for p in texto.split())


def cajas(palabras: list[dict], formas: list[dict]) -> list[dict]:
    """The boxes that hold a subject, without the ones drawn twice."""
    salida: list[dict] = []
    for f in formas:
        ancho, alto = f["x1"] - f["x0"], f["bottom"] - f["top"]
        if 50 < ancho < 75 and 30 < alto < 50 and not any(abs(f["x0"] - c["x0"]) < 8 and abs(f["top"] - c["top"]) < 8 for c in salida):
            salida.append(f)
    return salida


def plan_de(palabras: list[dict], formas: list[dict]) -> list[tuple[int, str, str]]:
    """(number, "semestre" or "trimestre", subject) of a page."""
    columnas = sorted((int(b["text"]), a["text"].lower(), (a["x0"] + b["x1"]) / 2) for a, b in zip(palabras, palabras[1:])
                if a["text"] in ("Semestre", "Trimestre") and b["text"].isdigit() and abs(a["top"] - b["top"]) < 3)
    if [n for n, _, _ in columnas] != list(range(1, len(columnas) + 1)) or not columnas:
        raise ValueError(f"encabezados: {[n for n, _, _ in columnas]}")
    plan, usadas = [], set()
    for caja in cajas(palabras, formas):
        dentro = [p for p in palabras if caja["x0"] - 2 < (p["x0"] + p["x1"]) / 2 < caja["x1"] + 2 and caja["top"] - 1 < (p["top"] + p["bottom"]) / 2 < caja["bottom"] + 1]
        if not dentro:
            continue
        usadas.update(id(p) for p in dentro)
        centro = (caja["x0"] + caja["x1"]) / 2
        numero, periodo, x = min(columnas, key=lambda c: abs(c[2] - centro))
        if abs(x - centro) > 20:
            raise ValueError(f"caja sin columna: {texto_de(dentro)}")
        plan.append((numero, periodo, texto_de(dentro), caja["top"]))
    piso, techo = max(p["bottom"] for p in palabras if id(p) in usadas), min(c["top"] for c in cajas(palabras, formas))
    sueltas = [p["text"] for p in palabras if id(p) not in usadas and techo < p["top"] < piso and any(abs((p["x0"] + p["x1"]) / 2 - x) < 31 for _, _, x in columnas)]
    if sueltas:
        raise ValueError(f"texto fuera de las cajas: {sueltas}")
    return [(n, periodo, m) for n, periodo, m, _ in sorted(plan, key=lambda x: (x[0], x[3])) if not RANURA.match(m)]


def palabras_de(ruta: Path) -> list[dict]:
    """The words of the page with their place, as pdftotext reads them: it joins the letters of the boxes with wide spacing."""
    xml = subprocess.run(["pdftotext", "-bbox", str(ruta), "-"], capture_output=True, text=True, timeout=60, check=True).stdout
    return [{"x0": float(x0), "top": float(y0), "x1": float(x1), "bottom": float(y1), "text": html.unescape(t)}
            for x0, y0, x1, y1, t in re.findall(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*?)</word>', xml)]


def leer(ruta: Path) -> list[tuple[int, str, str]]:
    import pdfplumber
    with pdfplumber.open(ruta) as pdf:
        if len(pdf.pages) != 1:
            raise ValueError(f"{len(pdf.pages)} páginas")
        return plan_de(palabras_de(ruta), pdf.pages[0].curves + pdf.pages[0].rects)


def filas(directorio: Path, enlaces: dict[str, str]) -> list[list]:
    salida = []
    for pagina, (programa, nivel) in CARRERAS.items():
        for n, periodo, materia in leer(directorio / f"{pagina}.pdf"):
            salida.append(["CHL", "10", programa, nivel, (n + 1) // 2 if periodo == "semestre" else (n + 2) // 3, f"{periodo} {n}", materia,
                           enlaces[pagina], SOLO_PRESENCIAL.get(programa, "")])
    for pagina, (programa, periodo, tramos) in COPIADAS.items():
        for n, materias in enumerate(tramos, 1):
            for materia in materias.split("|"):
                anio, tramo = (n, "anual") if periodo == "anual" else ((n + 1) // 2, f"semestre {n}")
                salida.append(["CHL", "10", programa, "grado", anio, tramo, materia, enlaces[pagina], SOLO_PRESENCIAL.get(programa, "")])
    return salida


def main() -> None:
    enlaces = {Path(a).stem: u for a, u in (linea.split() for linea in open(sys.argv[3])) if "/may/" in a}
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([[*COLUMNAS, "modalidad"], *filas(Path(sys.argv[2]), enlaces)])


if __name__ == "__main__":
    main()
