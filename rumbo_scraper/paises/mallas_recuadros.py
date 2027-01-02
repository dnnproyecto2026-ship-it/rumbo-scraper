"""Plans of studies of three Chilean universities whose career pages link a one-page grid PDF with real text and one drawn box per subject:
Bernardo O'Higgins (50), Metropolitana de Ciencias de la Educación (82) and Academia de Humanismo Cristiano (11).

A subject is the text inside a box; its semester, the heading over the box's column ("SEMESTRE 3" in Academia, "III" in the UMCE). In the
O'Higgins the heading is a drawing: there the columns are evenly spaced and the first one is the first semester.

    python -m rumbo_scraper.paises.mallas_recuadros SALIDA.tsv CARPETA     # CARPETA: ubo/, umce/, acad/ and pdfs.txt ("ubo/derecho~0.pdf URL")
"""
from __future__ import annotations

import csv
import re
import sys
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from rumbo_scraper.paises.mallas_uta import palabras_de

ROMANOS = {r: n for n, r in enumerate("I II III IV V VI VII VIII IX X XI XII XIII XIV".split(), 1)}
CODIGOS = {"ubo": "50", "umce": "82", "acad": "11"}
NO_SON = re.compile(r"\belectiv[oa]s?\b|\boptativ[oa]s?\b|\bcomplementari[oa] de la especialidad|^l[ií]neas? de formaci|grado acad[eé]mico|^ciclo\b|^t[ií]tulo profesional|@|^[\d\s\uf000-\uf8ff]*$|^[aá]reas$|^academia\.cl|^certifica|^bachiller|^licenciad[oa]\b|^prerrequisito|^minor:|^curso de (formaci[oó]n general|[aá]rea profesional)|^formaci[oó]n (b[aá]sica|disciplinar|general|pr[aá]ctica)$", re.I)

# The career's address (and, where a career has a grid per mention, only what all of them share) -> the programme as the registry names it.
CARRERAS = {
    "acad": {
        "antropologia": "ANTROPOLOGIA", "arquitectura": "ARQUITECTURA", "artes-y-oficios": "ARTES Y OFICIOS",
        "ciencia-politica-y-relaciones-internacionales": "CIENCIA POLITICA Y RELACIONES INTERNACIONALES",
        "cine-y-artes-audiovisuales": "CINE Y ARTES AUDIOVISUALES", "composicion-musical": "COMPOSICION MUSICAL", "danza": "DANZA",
        "derecho-diurna": "DERECHO", "enfermeria": "ENFERMERIA", "ingenieria-civil-industrial": "INGENIERIA CIVIL INDUSTRIAL",
        "ingenieria-en-informatica-y-ciencia-de-datos-2": "INGENIERIA EN INFORMATICA Y CIENCIAS DE DATOS",
        "interpretacion-musical": "INTERPRETACION MUSICAL", "kinesiologia": "KINESIOLOGIA", "licenciatura-en-filosofia": "LICENCIATURA EN FILOSOFIA",
        "licenciatura-en-lengua-y-literatura": "LICENCIATURA EN LENGUA Y LITERATURA", "medicina-veterinaria": "MEDICINA VETERINARIA",
        "nutricion-y-dietetica": "NUTRICION Y DIETETICA", "obstetricia": "OBSTETRICIA",
        "pedagogia-en-educacion-diferencial": "PEDAGOGIA EN EDUCACION DIFERENCIAL",
        "pedagogia-en-historia-y-ciencias-sociales": "PEDAGOGIA EN HISTORIA Y CIENCIAS SOCIALES",
        "pedagogia-en-lengua-castellana-y-comunicacion": "PEDAGOGIA EN LENGUA CASTELLANA Y COMUNICACION", "pedagogia-en-musica": "PEDAGOGIA EN MUSICA",
        "periodismo": "PERIODISMO", "produccion-musical": "PRODUCCION MUSICAL", "psicologia-diurna": "PSICOLOGIA",
        "quimica-y-farmacia": "QUIMICA Y FARMACIA", "sociologia": "SOCIOLOGIA", "teatro": "TEATRO", "terapia-ocupacional": "TERAPIA OCUPACIONAL",
        "trabajo-social-diurna": "TRABAJO SOCIAL", "tecnico-de-enfermeria-de-nivel-superior": "TECNICO EN ENFERMERIA",
    },
    "umce": {
        "direccion-de-agrupaciones-musicales-instrumentales": "DIRECCION DE AGRUPACIONES MUSICALES INSTRUMENTALES",
        "pedagogia-en-aleman": "PEDAGOGIA EN ALEMAN", "pedagogia-en-artes-visuales": "PEDAGOGIA EN ARTES VISUALES",
        "pedagogia-en-castellano": "PEDAGOGIA EN CASTELLANO", "pedagogia-en-educacion-basica": "PEDAGOGIA EN EDUCACION BASICA CON MENCION",
        "pedagogia-educacion-comunicacion": "PEDAGOGIA EN EDUCACION ESPECIAL CON ESPECIALIDAD COM. Y LENGUAJE, EDUC. PERS. SORDAS O APRENDIZAJE",
        "pedagogia-especialidad-desarrollo-cognitivo": "PEDAGOGIA EN EDUCACION ESPECIAL CON ESPECIALIDAD EN DISCAPACIDAD MENTAL Y DESARROLLO COGNITIVO",
        "pedagogia-especialidad-retos": "PEDAGOGIA EN EDUCACION ESPECIAL CON ESPECIALIDAD EN PERSONAS CIEGAS Y RETOS MULTIPLES",
        "pedagogia-en-educacion-fisica-deportes-y-recreacion": "PEDAGOGIA EN EDUCACION FISICA, DEPORTES Y RECREACION (DAMAS)|"
                                                               "PEDAGOGIA EN EDUCACION FISICA, DEPORTES Y RECREACION (VARONES)",
        "pedagogia-parvularia-integracion": "PEDAGOGIA EN EDUCACION PARVULARIA CON MENCION EN INTEGRACION CURRICULAR",
        "pedagogia-filosofia": "PEDAGOGIA EN FILOSOFIA", "pedagogia-en-fisica-con-mencion": "PEDAGOGIA EN FISICA CON MENCION",
        "pedagogia-en-frances": "PEDAGOGIA EN FRANCES", "pedagogia-en-historia-y-geografia": "PEDAGOGIA EN HISTORIA Y GEOGRAFIA",
        "pedagogia-en-ingles": "PEDAGOGIA EN INGLES", "pedagogia-en-matematicas-con-mencion": "PEDAGOGIA EN MATEMATICA CON MENCION",
        "pedagogia-en-musica": "PEDAGOGIA EN MUSICA", "pedagogia-en-quimica-con-mencion": "PEDAGOGIA EN QUIMICA CON MENCION",
        "psicologia": "PSICOLOGIA", "terapia-ocupacional": "TERAPIA OCUPACIONAL",
    },
    "ubo": {
        "contador-auditor": "CONTADOR AUDITOR",
        "derecho": "DERECHO",
        "enfermeria": "ENFERMERIA",
        "entrenador-en-actividad-fisica-y-deporte-licenciatura-en-ciencias-de-la-actividad-fisica-y-el-deporte": "ENTRENADOR EN ACTIVIDAD FISICA Y DEPORTE/LICENCIATURA EN CIENCIAS DE LA ACTIVIDAD FISICA Y EL DEPORTE",
        "fonoaudiologia": "FONOAUDIOLOGIA",
        "ingenieria-civil-en-medio-ambiente-y-sustentabilidad": "INGENIERIA CIVIL EN MEDIO AMBIENTE Y SUSTENTABILIDAD",
        "ingenieria-civil-industrial": "INGENIERIA CIVIL INDUSTRIAL",
        "ingenieria-comercial": "INGENIERIA COMERCIAL",
        "ingenieria-en-informatica": "INGENIERIA EN INFORMATICA",
        "ingenieria-en-mecatronica": "INGENIERIA EN MECATRONICA",
        "ingenieria-realidad-virtual-diseno-juegos-digitales": "INGENIERIA EN REALIDAD VIRTUAL Y DISEÑO DE JUEGOS DIGITALES",
        "kinesiologia": "KINESIOLOGIA",
        "medicina": "MEDICINA",
        "medicina-veterinaria": "MEDICINA VETERINARIA",
        "nutricion-y-dietetica": "NUTRICION Y DIETETICA",
        "obstetricia-y-puericultura": "OBSTETRICIA Y PUERICULTURA",
        "pedagogia-en-educacion-diferencial": "PEDAGOGIA EN EDUCACION DIFERENCIAL CON MENCION",
        "pedagogia-en-educacion-fisica-deporte-y-recreacion": "PEDAGOGIA EN EDUCACION FISICA, DEPORTE Y RECREACION PARA ENSEÑANZA BASICA Y MEDIA",
        "pedagogia-en-educacion-parvularia": "PEDAGOGIA EN EDUCACION PARVULARIA",
        "periodismo": "PERIODISMO",
        "psicologia": "PSICOLOGIA",
        "quimica-y-farmacia": "QUIMICA Y FARMACIA",
        # tecnologia-medica: a grid per mention, with only 21 subjects in common: half a plan.
        "terapia-ocupacional": "TERAPIA OCUPACIONAL",
        "trabajo-social": "TRABAJO SOCIAL",
    },
}

# The site's own slips, and the marks of the grid that are not part of the name.
ERRATAS = {
    "Idelogía": "Ideología", "Probalístico": "Probabilístico", "Desarroolo": "Desarrollo", "Probabilidadades": "Probabilidades", "Quirúrgigas": "Quirúrgicas",
    "Lectroescritura": "Lectoescritura", "Eduacional": "Educacional", "dePotenciación": "de Potenciación", "SocioFamiliar": "Socio Familiar", " lV": " IV",
    " (Docencia Colegiada)": "", " (Colegiada)": "", " (Colegiado)": "", "9° o 10° Semestre Práctica Final (Contrario a Trabajo Final de Título)": "Práctica Final",
    "9° o 10° Trabajo Final de Título (Contrario a la Práctica Final)": "Trabajo Final de Título", " III PRÁCTICA": " III Práctica",
    "agrupaciones musicales planificación": "agrupaciones musicales III: planificación", "y Jovenes": "y Jóvenes", "Tierray su": "Tierra y su", "OPTIATIVO": "OPTATIVO",
}


def texto_de(palabras: list[dict]) -> str:
    """The words of a box in reading order; a word cut at the end of a line is put together."""
    lineas: list[list[dict]] = []
    for p in sorted(palabras, key=lambda p: (p["top"], p["x0"])):
        if lineas and p["top"] - lineas[-1][0]["top"] < .5 * (p["bottom"] - p["top"]):
            lineas[-1].append(p)
        else:
            lineas.append([p])
    texto = ""
    for linea in lineas:
        nueva = " ".join(p["text"] for p in sorted(linea, key=lambda p: p["x0"]))
        if texto.endswith("-") and nueva[:1].islower():
            texto = texto[:-1] + nueva
        else:
            texto += ("" if not texto or texto.endswith("-") else " ") + nueva
    texto = re.sub(r"\s*\b\d+(?:[.,]\d+)?\s*(?:sct|cr[eé]ditos)\b\.?", "", texto, flags=re.I)
    texto = " ".join(re.sub(r"\s*\(?\*+\)?|\s*\(\s*\)", "", texto).split())
    for mal, bien in ERRATAS.items():
        texto = texto.replace(mal, bien)
    # Roman numerals typed with the letter l: "Inglés ll", "Inglés Il".
    texto = re.sub(r"(?<= )[Il]{1,3}$", lambda m: "I" * len(m[0]), texto)
    return texto


def cajas_con_texto(palabras: list[dict], figuras: list[dict]) -> list[tuple[float, float, float, float, str]]:
    """(left, right, top, bottom, text) of each box that holds words and no other such box."""
    unicas: dict[tuple, dict] = {}
    for f in figuras:
        ancho, alto = f["x1"] - f["x0"], f["bottom"] - f["top"]
        if 38 < ancho < 420 and 11 < alto < 130:
            unicas.setdefault((round(f["x0"] / 3), round(f["top"] / 3), round(f["x1"] / 3), round(f["bottom"] / 3)), f)
    con = []
    for f in unicas.values():
        dentro = [p for p in palabras if f["x0"] - 1 <= (p["x0"] + p["x1"]) / 2 <= f["x1"] + 1 and f["top"] - 1 <= (p["top"] + p["bottom"]) / 2 <= f["bottom"] + 1]
        if dentro:
            con.append((f, dentro))
    # The arrows between subjects are figures too, and cut the names they run across: the widths that repeat go first, then the smallest.
    anchos = Counter(round(f["x1"] - f["x0"]) for f, _ in con)
    rara = {id(f): sum(anchos[round(f["x1"] - f["x0"]) + d] for d in (-1, 0, 1)) < 5 for f, _ in con}
    salida, usadas = [], set()
    for f, dentro in sorted(con, key=lambda c: (rara[id(c[0])], (c[0]["x1"] - c[0]["x0"]) * (c[0]["bottom"] - c[0]["top"]))):
        if any(id(p) in usadas for p in dentro):
            continue
        usadas |= {id(p) for p in dentro}
        salida.append((f["x0"], f["x1"], f["top"], f["bottom"], texto_de(dentro)))
    return salida


def encabezados(palabras: list[dict], cajas: list[tuple[float, float, float, float, str]]) -> dict[int, float]:
    """Semester -> centre of its column."""
    centros: dict[int, float] = {}
    for a, b in zip(palabras, palabras[1:]):
        if a["text"].upper() == "SEMESTRE" and b["text"].isdigit() and 0 <= b["x0"] - a["x1"] < 12:
            centros.setdefault(int(b["text"]), (a["x0"] + b["x1"]) / 2)
    if len(centros) > 3 and sorted(centros) == list(range(1, len(centros) + 1)):
        return centros
    filas: dict[int, dict[int, float]] = {}
    for p in palabras:
        # "Matemática I", "Matemática II"… side by side in their boxes are no heading.
        if p["text"] in ROMANOS and not any(a <= p["x0"] <= b and c <= (p["top"] + p["bottom"]) / 2 <= d for a, b, c, d, _ in cajas):
            filas.setdefault(round(p["top"] / 6), {}).setdefault(ROMANOS[p["text"]], (p["x0"] + p["x1"]) / 2)
    mejor = max(filas.values(), key=len, default={})
    if len(mejor) > 3 and list(range(1, len(mejor) + 1)) == sorted(mejor) and sorted(mejor.values()) == [mejor[n] for n in sorted(mejor)]:
        return mejor
    # Drawn headings: the boxes of one width, evenly spaced.
    tipico = Counter(round(b - a) for a, b, *_ in cajas).most_common(1)[0][0]
    izquierdas = sorted({round(a) for a, b, *_ in cajas if abs(b - a - tipico) < 3})
    columnas = [x for i, x in enumerate(izquierdas) if not i or x - izquierdas[i - 1] > 6]
    paso = Counter(b - a for a, b in zip(columnas, columnas[1:])).most_common(1)[0][0]
    primera = next(x for x, y in zip(columnas, columnas[1:]) if abs(y - x - paso) < 3)
    return {round((x - primera) / paso) + 1: x + tipico / 2 for x in columnas if x >= primera}


def malla(palabras: list[dict], figuras: list[dict]) -> list[tuple[int, int, str]]:
    """(first semester, last semester, name) in the order of the grid."""
    cajas = cajas_con_texto(palabras, figuras)
    centros = encabezados(palabras, cajas)
    paso = min(abs(a - b) for a, b in zip([centros[n] for n in sorted(centros)], [centros[n] for n in sorted(centros)][1:]))
    salida = []
    for x0, x1, top, _, texto in cajas:
        cubre = [n for n, c in centros.items() if x0 - 2 <= c <= x1 + 2]
        if not cubre:
            cerca = min(centros, key=lambda n: abs(centros[n] - (x0 + x1) / 2))
            if abs(centros[cerca] - (x0 + x1) / 2) > .3 * paso:
                continue
            cubre = [cerca]
        salida.append((min(cubre), max(cubre), top, texto))
    return [(a, b, t) for a, b, _, t in sorted(salida) if not NO_SON.search(t)]


def fuera(palabras: list[dict], figuras: list[dict]) -> list[str]:
    """The words within the grid that ended in no box: a name cut short shows here."""
    cajas = cajas_con_texto(palabras, figuras)
    izq, der, arr, aba = min(c[0] for c in cajas), max(c[1] for c in cajas), min(c[2] for c in cajas), max(c[3] for c in cajas)
    dentro = lambda x, y, c: c[0] - 1 <= x <= c[1] + 1 and c[2] - 1 <= y <= c[3] + 1
    sueltas = []
    for p in palabras:
        x, y = (p["x0"] + p["x1"]) / 2, (p["top"] + p["bottom"]) / 2
        if len(p["text"]) > 2 and dentro(x, y, (izq, der, arr, aba)) and not any(dentro(x, y, c) for c in cajas):
            sueltas.append(p["text"])
    return sueltas


def leer(documento: Path) -> list[tuple[int, int, str]]:
    import pdfplumber

    with pdfplumber.open(documento) as pdf:
        pagina = pdf.pages[-1] if len(pdf.pages) == 2 else pdf.pages[0]
        # Letter-spaced names ("D e g l u c i ó n") come whole from pdftotext, not from pdfplumber.
        palabras = [p for p in palabras_de(documento)[pagina.page_number - 1] if p["upright"]]
        return malla(palabras, pagina.rects + pagina.curves)


def _intento(ruta: Path) -> list[tuple[int, int, str]] | str:
    try:
        return leer(ruta)
    except Exception as e:  # the career is left out and said
        return f"{type(e).__name__} {e}"


def main(destino: str, carpeta: Path) -> None:
    urls = dict(linea.split(" ", 1) for linea in (carpeta / "pdfs.txt").read_text().splitlines() if linea)
    rutas = [carpeta / r for r in urls if r.split("~")[0].split("/")[1] in CARRERAS[r.split("/")[0]]]
    with ProcessPoolExecutor(4) as ex:
        leidas = dict(zip(rutas, ex.map(_intento, rutas)))
    por_carrera: dict[tuple[str, str], list[Path]] = {}
    for ruta in rutas:
        por_carrera.setdefault((ruta.parent.name, ruta.stem.split("~")[0]), []).append(ruta)
    filas = []
    for (casa, carrera), suyas in por_carrera.items():
        mal = [leidas[r] for r in suyas if isinstance(leidas[r], str)]
        if mal:
            print(f"{casa}/{carrera}: {mal[0]}")
            continue
        comunes = set.intersection(*({m for _, _, m in leidas[r]} for r in suyas))
        url = urls[str(suyas[0].relative_to(carpeta))].strip()
        for programa in CARRERAS[casa][carrera].split("|"):
            vistas = set()
            for a, b, materia in leidas[suyas[0]]:
                rotulo = materia.isupper() and unicodedata.normalize("NFD", materia).encode("ascii", "ignore").decode() == programa
                if a == b and materia in comunes and materia not in vistas and not rotulo:
                    vistas.add(materia)
                    nivel = "tecnicatura" if programa.startswith("TECNICO") else "grado"
                    filas.append(["CHL", CODIGOS[casa], programa, nivel, (a + 1) // 2, f"semestre {a}", materia, url])
            print(f"{casa} {programa[:70]:70} {len(suyas)} {len(vistas)} de {len(leidas[suyas[0]])}")
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        escritor.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
