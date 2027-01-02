"""Plans of studies of Universidad Católica del Norte (Chile), from the grid PDF each career's admission page links.

    python -m rumbo_scraper.paises.mallas_ucn SALIDA.tsv

writes the rows `planes cargar` reads. In the PDF's last page a heading "Quinto semestre" stands over a column of boxes, one
subject in each. The boxes are drawn in several ways (rectangles, curves, shadings), so they are taken from the page drawn
without its letters. That drawing also shows the lines whose letters are outlines, with no text to read: a box with
something left in it is not taken unless COMPLETADAS says what it reads (those names need the user's acceptance to load).
A grid is taken only if its semesters run 1..N, none is empty and no word inside a box is left over. Where a career splits
into specializations its semesters are drawn once for each, and only the subjects common to all are loaded, as for the
other careers with menciones.
"""
from __future__ import annotations

import csv
import html
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar
from rumbo_scraper.paises.wiener import _lineas

SUBIDAS = "https://admision.ucn.cl/content/uploads/"
CODIGO = "91"
ORDINALES = {o: n for n, o in enumerate(
    "primer segundo tercer cuarto quinto sexto séptimo octavo noveno décimo undécimo duodécimo".split(), 1)}
PUNTO = 144 / 72  # pixels per PDF point in the drawn page
# The grid PDF -> the programme as the registry names it (level "grado" but for the common plan). Each career's page links its PDF.
MALLAS = {
    "2020/12/malla-arquitectura-2027-1.pdf": "ARQUITECTURA",
    "2020/12/malla-biologia-marina-2027.pdf": "BIOLOGIA MARINA",
    "2020/12/malla-contador-auditor-contador-publico-2027.pdf": "CONTADOR AUDITOR/CONTADOR PUBLICO",
    "2020/12/malla-derecho-2027.pdf": "DERECHO",
    "2020/12/malla-enfermeria-2027.pdf": "ENFERMERIA",
    "2020/12/malla-geologia-2027-1.pdf": "GEOLOGIA",
    "2020/12/malla-iicg-2027.pdf": "INGENIERIA EN INFORMACION Y CONTROL DE GESTION",
    "2020/12/malla-ingenieria-civil-2027.pdf": "INGENIERIA CIVIL",
    "2020/12/malla-ingenieria-civil-ambiental-2027.pdf": "INGENIERIA CIVIL AMBIENTAL",
    "2020/12/malla-ingenieria-civil-de-minas-2027.pdf": "INGENIERIA CIVIL DE MINAS",
    "2020/12/malla-ingenieria-civil-en-computacion-e-informatica-2027.pdf": "INGENIERIA CIVIL EN COMPUTACION E INFORMATICA",
    "2020/12/malla-ingenieria-civil-en-construccion-2027.pdf": "INGENIERIA CIVIL EN CONSTRUCCION",
    "2020/12/malla-ingenieria-civil-industrial-2027.pdf": "INGENIERIA CIVIL INDUSTRIAL",
    "2020/12/malla-ingenieria-civil-metalurgica-2027.pdf": "INGENIERIA CIVIL METALURGICA",
    "2020/12/malla-ingenieria-civil-plan-comun-2027.pdf": "INGENIERIA CIVIL PLAN COMUN",
    "2020/12/malla-ingenieria-civil-quimica-2027.pdf": "INGENIERIA CIVIL QUIMICA",
    "2020/12/malla-ingenieria-comercial-2027-1.pdf": "INGENIERIA COMERCIAL",
    "2020/12/malla-ingenieria-en-acuicultura-2027.pdf": "INGENIERIA EN ACUICULTURA",
    "2020/12/malla-ingenieria-en-computacion-e-informatica-1.pdf": "INGENIERIA EN COMPUTACION E INFORMATICA",
    "2020/12/malla-ingenieria-en-construccion-2027.pdf": "INGENIERIA EN CONSTRUCCION",
    "2020/12/malla-ingenieria-en-metalurgia-2027.pdf": "INGENIERIA EN METALURGIA",
    "2020/12/malla-ingenieria-en-prevencion-de-riesgos-2027.pdf": "INGENIERIA EN PREVENCION DE RIESGOS Y MEDIOAMBIENTE",
    "2020/12/malla-ingenieria-en-tecnologias-de-informacion-2027.pdf": "INGENIERIA EN TECNOLOGIAS DE INFORMACION",
    "2020/12/malla-kinesiologia-2027.pdf": "KINESIOLOGIA",
    "2020/12/malla-licenciatura-en-fisica-2027-1.pdf": "LICENCIATURA EN FISICA MENCION ASTRONOMIA",
    "2020/12/malla-licenciatura-en-matematica-2027-1.pdf": "LICENCIATURA EN MATEMATICA",
    "2020/12/malla-medicina-2027-1.pdf": "MEDICINA",
    "2020/12/malla-nutricion-y-dietetica-2027.pdf": "NUTRICION Y DIETETICA",
    "2020/12/malla-pedagogia-en-educacion-basica-2027.pdf": "PEDAGOGIA EN EDUCACION BASICA CON ESPECIALIZACION",
    "2020/12/malla-pedagogia-en-matematica-2027.pdf": "PEDAGOGIA EN MATEMATICA EN EDUCACION MEDIA",
    "2020/12/malla-periodismo-2027-1.pdf": "PERIODISMO",
    "2020/12/malla-psicologia-2027.pdf": "PSICOLOGIA",
    "2020/12/malla-quimica-industrial-2027.pdf": "QUIMICA INDUSTRIAL",
    "2020/12/malla-quimica-y-farmacia-2027.pdf": "QUIMICA Y FARMACIA",
    "2021/01/malla-pedagogia-en-filosofia-y-religion-2027.pdf": "PEDAGOGIA EN FILOSOFIA Y RELIGION",
    "2021/01/malla-pedagogia-en-ingles-2027.pdf": "PEDAGOGIA EN INGLES",
    "2021/01/malla-prosecucion-de-estudios-de-pedagogia-en-religion-para-educacion-media-1.pdf":
        "PROGRAMA DE PEDAGOGIA EN RELIGION PARA EDUCACION MEDIA",
    "2021/08/malla-pedagogia-en-educacion-diferencial-2027.pdf":
        "PEDAGOGIA EN EDUCACION DIFERENCIAL CON MENCION EN DESARROLLO EMOCIONAL Y COGNITIVO",
    "2021/08/malla-pedagogia-en-educacion-parvularia-2027.pdf":
        "PEDAGOGIA EN EDUCACION PARVULARIA CON MENCION EN DESARROLLO EMOCIONAL Y COGNITIVO",
    "2023/08/malla-ingenieria-civil-electronica-2027.pdf": "INGENIERIA CIVIL ELECTRONICA",
    "2023/08/malla-ingenieria-civil-en-energia-2027.pdf": "INGENIERIA CIVIL EN ENERGIA",
    "2024/11/malla-pet-geologia.pdf": "PLAN ESPECIAL DE GEOLOGIA",
    "2024/11/malla-prosecucion-pedagogia-en-lengua-y-cultura-pueblos-originarios-1-1.pdf":
        "PROGRAMA DE PEDAGOGIA EN LENGUA Y CULTURA DE LOS PUEBLOS ORIGINARIOS ANCENTRALES PARA EDUCACION BASICA",
    "2025/09/malla-licenciatura-en-estudios-teologicos-1.pdf": "LICENCIATURA EN ESTUDIOS TEOLOGICOS EN DIALOGO CON LA CULTURA",
    "2025/11/malla-pet-ing-civil.pdf": "PLAN ESPECIAL DE TITULACION DE INGENIERIA CIVIL",
    "2025/11/pe-ingenieria-civil-metalurgica.pdf": "PROGRAMA ESPECIAL DE INGENIERIA CIVIL METALURGICA",
}

# Left out: the special degree programmes (PET) with only two or three entries (Arquitectura, Civil Ambiental, Civil Química,
# Comercial, Ejecución en Procesos Químicos), and Pedagogía en Educación General Básica, which the registry does not have.
POR_ANIO = {"2025/09/malla-licenciatura-en-estudios-teologicos-1.pdf"}  # its columns are years: the order of the subjects is set each year
INTERNADO = {  # the last column holds the internships of several semesters: the year it is drawn under, and its term
    "2020/12/malla-enfermeria-2027.pdf": ("QUINTO", "semestres 9 y 10"),
    "2020/12/malla-nutricion-y-dietetica-2027.pdf": ("QUINTO", "semestres 9 y 10"),
    "2020/12/malla-medicina-2027-1.pdf": ("SEXTO", "semestres 11 a 14"),
}
NO_SON = {"AÑO", "SÉPTIMO AÑO", "Ciclo de Internados"}  # headings drawn in a box of their own

CON_LISTA_APARTE = {"2020/12/malla-ingenieria-civil-plan-comun-2027.pdf"}  # beside the grid, the careers it leads to
# Some lines of the PDFs are drawn as outlines, with no text to read. What the box says, read by eye: (file, what the text gives) -> name.
COMPLETADAS = {
    ("2020/12/malla-arquitectura-2027-1.pdf", "Representación 4: Composición"):
        "Representación 4: Composición y Expresión Gráfica",
    ("2020/12/malla-contador-auditor-contador-publico-2027.pdf", "Sistemas de Información"):
        "Planificación de Sistemas de Información",
    ("2020/12/malla-contador-auditor-contador-publico-2027.pdf", "Auditoría Tributaria"):
        "Planificación y Auditoría Tributaria",
    ("2020/12/malla-ingenieria-civil-2027.pdf", ""):
        "Diseño Sísmico de Edificios",
    ("2020/12/malla-ingenieria-civil-ambiental-2027.pdf", "Tratamiento de Aguas"):
        "Tratamiento de Aguas y Efluentes Líquidos",
    ("2020/12/malla-ingenieria-civil-ambiental-2027.pdf", "Cartografía Ambiental y Sistemas"):
        "Cartografía Ambiental y Sistemas de Información Geográfica",
    ("2020/12/malla-ingenieria-civil-de-minas-2027.pdf", ""):
        "Planificación Minera",
    ("2020/12/malla-ingenieria-civil-en-construccion-2027.pdf", "Proyectos I"):
        "Planificación y Control de Proyectos I",
    ("2020/12/malla-ingenieria-civil-en-construccion-2027.pdf", "de Proyectos II"):
        "Planificación y Control de Proyectos II",
    ("2020/12/malla-ingenieria-civil-metalurgica-2027.pdf", ""):
        "Refinación a Alta Temperatura",
    ("2020/12/malla-ingenieria-civil-quimica-2027.pdf", ""):
        "Fenómenos de Superficies",
    ("2020/12/malla-ingenieria-en-construccion-2027.pdf", ""):
        "Proyecto Modelamiento BIM",
    ("2020/12/malla-ingenieria-en-construccion-2027.pdf", "Proyectos I"):
        "Planificación y Control de Proyectos I",
    ("2020/12/malla-ingenieria-en-construccion-2027.pdf", "de Proyectos II"):
        "Planificación y Control de Proyectos II",
    ("2020/12/malla-pedagogia-en-educacion-basica-2027.pdf", "Ciencias Naturales I: Construcción"):
        "Ciencias Naturales I: Construcción del Conocimiento Científico",
    ("2020/12/malla-pedagogia-en-educacion-basica-2027.pdf", "Ciencias Sociales I: Conocimiento Histórico,"):
        "Ciencias Sociales I: Conocimiento Histórico, Geográfico y Social",
    ("2020/12/malla-pedagogia-en-educacion-basica-2027.pdf", "Formación en Identidad 1"):
        "Formación en Identidad UCN Nivel 1",
    ("2020/12/malla-pedagogia-en-educacion-basica-2027.pdf", "Formación en Identidad 2"):
        "Formación en Identidad UCN Nivel 2",
    ("2021/01/malla-pedagogia-en-filosofia-y-religion-2027.pdf", "Introducción al Quehacer"):
        "Introducción al Quehacer Filosófico",
    ("2021/01/malla-pedagogia-en-filosofia-y-religion-2027.pdf", "Antiguo"):
        "Pensamiento Filosófico Antiguo",
    ("2021/01/malla-pedagogia-en-filosofia-y-religion-2027.pdf", ""):
        "Antropología Filosófica",
    ("2021/01/malla-pedagogia-en-filosofia-y-religion-2027.pdf", "Pensamiento y Método"):
        "Pensamiento y Método Científico",
    ("2021/01/malla-pedagogia-en-filosofia-y-religion-2027.pdf", "Medieval"):
        "Pensamiento Filosófico Medieval",
    ("2021/08/malla-pedagogia-en-educacion-diferencial-2027.pdf", "Antropológicos de la Educación"):
        "Fundamentos Filosóficos y Socio Antropológicos de la Educación",
    ("2021/08/malla-pedagogia-en-educacion-diferencial-2027.pdf", "Educativas Complejas y Mediadas"):
        "Planificación de las Experiencias Educativas Complejas y Mediadas",
    ("2021/08/malla-pedagogia-en-educacion-diferencial-2027.pdf", "Desarrollo del Pensamiento"):
        "Desarrollo del Pensamiento Matemático y Científico",
    ("2021/08/malla-pedagogia-en-educacion-parvularia-2027.pdf", "Antropológicos de la Educación"):
        "Fundamentos Filosóficos y Socio Antropológicos de la Educación",
    ("2021/08/malla-pedagogia-en-educacion-parvularia-2027.pdf", "Educativas Complejas y Mediadas"):
        "Planificación de las Experiencias Educativas Complejas y Mediadas",
    ("2023/08/malla-ingenieria-civil-en-energia-2027.pdf", ""):
        "Eficiencia Energética",
}

ERRATAS = {  # a missing or misplaced accent, a stray letter, a word split at the end of a line
    "Gestión del Cuidado del Recien Nacido al Adolescente": "Gestión del Cuidado del Recién Nacido al Adolescente",
    "Consultoría y Auditoria Comunicacional": "Consultoría y Auditoría Comunicacional",
    "Jardin Infantil, Ciudadanía y Protagonismo Infantil": "Jardín Infantil, Ciudadanía y Protagonismo Infantil",
    "Taller Obras Hidraúlicas": "Taller Obras Hidráulicas",
    "Fenomeno Religioso": "Fenómeno Religioso",
    "iniciación Bíblica": "Iniciación Bíblica",
    "tEspecialización I": "Especialización I",
    "Anatomía Neuromusculoes- quelética Aplicada": "Anatomía Neuromusculoesquelética Aplicada",
    "Temodinámica Aplicada a Geología": "Termodinámica Aplicada a Geología",
}


def _dibujo(documento: Path):
    """The last page drawn without its letters: only the boxes and the background are left."""
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(documento)
    pagina = pdf[len(pdf) - 1]
    for objeto in list(pagina.get_objects(max_depth=1)):
        if objeto.type == pdfium.raw.FPDF_PAGEOBJ_TEXT:
            pagina.remove_obj(objeto)
    pagina.gen_content()
    return pagina.render(scale=PUNTO).to_pil().convert("RGB")


def _tramos(dibujo, x0: float, x1: float, y0: float, y1: float) -> list[tuple[float, float, bool]]:
    """The boxes of a column between two heights: (top, bottom, whether something is still drawn inside once the letters are gone).
    A box is a painted strip or, in the grids of white boxes, the space between two borders."""
    izq, der, arriba, abajo = int(x0 * PUNTO), int(x1 * PUNTO), int(y0 * PUNTO), min(int(y1 * PUNTO), dibujo.height - 1)
    pintadas = [sum(min(dibujo.getpixel((x, y))) < 215 for x in range(izq, der)) > 0.55 * (der - izq) for y in range(arriba, abajo)]
    tramos, inicio = [], None
    for i, pintada in enumerate(pintadas + [False]):
        if pintada and inicio is None:
            inicio = i
        elif not pintada and inicio is not None:
            tramos.append((arriba + inicio, arriba + i))
            inicio = None
    bordes = bool(tramos) and max(b - a for a, b in tramos) < 6 * PUNTO
    if bordes:
        tramos = [(a[1], b[0]) for a, b in zip(tramos, tramos[1:]) if b[0] - a[1] > 6 * PUNTO]
    salida = []
    for a, b in tramos:
        if b - a <= 6 * PUNTO:
            continue
        distintos = 0
        for y in range(a + 3, b - 3):
            base = dibujo.getpixel((izq, y))  # a box may be shaded from top to bottom
            distintos += sum(max(abs(p - q) for p, q in zip(dibujo.getpixel((x, y)), base)) > 70 for x in range(izq, der))
        salida.append((a / PUNTO, b / PUNTO, distintos > 8 and not bordes))
    return salida


def _palabras(documento: Path, pagina: int) -> list[dict]:
    """Every word of the page: here the narrow ones ("II:") are part of the names, and the vertical label is outside the grid."""
    salida = subprocess.run(["pdftotext", "-bbox", "-f", str(pagina), "-l", str(pagina), str(documento), "-"],
                            capture_output=True, text=True, timeout=60).stdout
    return [{"text": html.unescape(texto), "x0": float(x0), "x1": float(x1), "top": float(top), "bottom": float(bottom), "size": float(bottom) - float(top)}
            for x0, top, x1, bottom, texto in
            re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', salida)]


def _paginas(documento: Path) -> int:
    datos = subprocess.run(["pdfinfo", str(documento)], capture_output=True, text=True, timeout=60).stdout
    return int(re.search(r"Pages:\s+(\d+)", datos)[1])


def _encabezados(palabras: list[dict], archivo: str) -> list[dict]:
    """The headings over the columns: (year, term) by the ordinal before "semestre"; the internships' by the year they are drawn under."""
    salida = []
    for p in palabras:
        antes = [q for q in palabras if abs(q["top"] - p["top"]) < 3 and 0 < p["x0"] - q["x1"] < 12 and q["text"].lower() in ORDINALES]
        if not antes:
            continue
        n = ORDINALES[antes[0]["text"].lower()]
        if n == 1 and any(q["text"] == "Décimo" and abs(q["top"] - p["top"]) < 3 and 0 < antes[0]["x0"] - q["x1"] < 12 for q in palabras):
            n = 11  # "Décimo primer semestre"
        if p["text"].lower() == "semestre":
            clave = ((n + 1) // 2, f"semestre {n}")
        elif (archivo in POR_ANIO and p["text"] == "AÑO") or (archivo in INTERNADO and p["text"] in ("AÑO", "Y") and antes[0]["text"] == INTERNADO[archivo][0]):
            clave = (n, INTERNADO[archivo][1] if archivo in INTERNADO else "")
        else:
            continue
        fin = max([q["x1"] for q in palabras if p["text"] == "Y" and abs(q["top"] - p["top"]) < 3 and 0 < q["x0"] - p["x1"] < 12] + [p["x1"]])
        salida.append({"clave": clave, "x": (antes[0]["x0"] + fin) / 2, "top": p["top"], "bottom": p["bottom"], "ids": {id(p), id(antes[0])}})
    return salida


def _corridos(claves: set[tuple[int, str]]) -> bool:
    numeros = sorted(int(c.split()[1]) for _, c in claves if re.fullmatch(r"semestre \d+", c)) or sorted(a for a, _ in claves)
    return numeros == list(range(1, len(numeros) + 1)) and len(numeros) > 1


def malla(documento: Path, archivo: str) -> tuple[list[tuple[tuple[int, str], list[str]]], str]:
    """(the subjects of each heading, why the grid was not taken)."""
    palabras = _palabras(documento, _paginas(documento))
    titulos = _encabezados(palabras, archivo)
    if not titulos or not _corridos({t["clave"] for t in titulos}):
        return [], f"encabezados {sorted(t['clave'] for t in titulos)}"
    dibujo = _dibujo(documento)
    centros = sorted(t["x"] for t in titulos)
    paso = min(b - a for a, b in zip(centros, centros[1:]) if b - a > 20)
    usadas = set().union(*(t["ids"] for t in titulos))
    salida, dudas = [], []
    for titulo in titulos:
        debajo = [t["top"] for t in titulos if t["top"] > titulo["bottom"] and abs(t["x"] - titulo["x"]) < 20]
        materias = []
        for y0, y1, trazos in _tramos(dibujo, titulo["x"] - paso * 0.32, titulo["x"] + paso * 0.32, titulo["bottom"], min(debajo, default=9999)):
            suyas = [p for p in palabras if y0 - 1 < (p["top"] + p["bottom"]) / 2 < y1 + 1 and id(p) not in usadas
                     and abs((p["x0"] + p["x1"]) / 2 - titulo["x"]) < paso * 0.55]
            usadas |= {id(p) for p in suyas}
            nombre = " ".join(p["text"] for linea in _lineas(suyas) for p in linea)
            nombre = COMPLETADAS.get((archivo, nombre), nombre) if trazos or not nombre else nombre
            if not nombre and not trazos:  # the gap between two bordered boxes
                continue
            if trazos and nombre not in COMPLETADAS.values():
                dudas.append(f"{titulo['clave'][1]}: {nombre!r}")
            if nombre not in NO_SON:
                materias.append(ERRATAS.get(nombre, nombre))
        salida.append((titulo["clave"], materias))
    if dudas:
        return [], f"cajas con letras dibujadas: {'; '.join(dudas)}"
    if any(not ms for _, ms in salida):
        return [], f"semestre vacío: {[n for n, ms in salida if not ms]}"
    sueltas = [p["text"] for p in palabras if id(p) not in usadas and p["top"] > min(t["bottom"] for t in titulos) and _en_caja(dibujo, p)]
    if sueltas and archivo not in CON_LISTA_APARTE:
        return [], f"palabras de una caja sin leer: {' '.join(sueltas)[:100]}"
    return salida, ""


def _en_caja(dibujo, palabra: dict) -> bool:
    x, y = int((palabra["x0"] + palabra["x1"]) / 2 * PUNTO), int((palabra["top"] + palabra["bottom"]) / 2 * PUNTO)
    return palabra["x1"] < 555 and min(dibujo.getpixel((x, y))) < 215  # beyond it, the coloured margin


def _comunes(columnas: list[tuple[tuple[int, str], list[str]]]) -> dict[tuple[int, str], list[str]]:
    ciclos: dict[tuple[int, str], list[str]] = {}
    for n, materias in columnas:
        ciclos[n] = [m for m in ciclos[n] if m in materias] if n in ciclos else materias
    return ciclos


def _leer(archivo: str) -> tuple[str, dict[tuple[int, str], list[str]], str]:
    documento = _bajar(SUBIDAS + archivo)
    if documento is None or documento.suffix != ".pdf":
        return archivo, {}, "sin PDF"
    columnas, motivo = malla(documento, archivo)
    return archivo, _comunes(columnas), motivo


def escribir(destino: Path) -> None:
    filas = []
    with ProcessPoolExecutor(6) as procesos:
        for archivo, ciclos, motivo in procesos.map(_leer, MALLAS):
            programa = MALLAS[archivo]
            print(f"{programa[:60]:60} {len(ciclos):2} columnas {sum(map(len, ciclos.values())):3} mat {motivo}")
            nivel = "pregrado" if programa.endswith("PLAN COMUN") else "grado"
            filas += [["CHL", CODIGO, programa, nivel, anio, periodo, m, SUBIDAS + archivo]
                      for (anio, periodo), ms in sorted(ciclos.items(), key=lambda c: (c[0][0], len(c[0][1]), c[0][1])) for m in ms]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
