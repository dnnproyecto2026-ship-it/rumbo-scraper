"""Plans of studies of Universidad Central de Chile, from the grid PDF each career's admission page links: a box per subject.

    python -m rumbo_scraper.paises.mallas_ucentral SALIDA.tsv

writes the rows `planes cargar` reads. A heading "SEMESTRE N" (or "SEMESTRES 11 AL 12") stands over each column and a box
two columns wide is a subject of the whole year. A grid is taken only if its semesters run 1..N, none is empty, every box
falls under a heading and no upright word inside the grid lies outside a box. The slots of electives ("Electivo Disciplinar
I", "Interdisciplinar A+S") are not subjects. Where the registry's name also covers distance programmes the grid goes to the
on-site ones only (`modalidad`).
"""
from __future__ import annotations

import csv
import html
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar

SITIO = "https://admision.ucentral.cl"
CODIGO = "4"
# The page's career -> the programme as the registry names it.
CARRERAS = {
    "administracion-publica": "ADMINISTRACION PUBLICA", "arquitectura": "ARQUITECTURA", "ciencia-politica": "CIENCIA POLITICA",
    "contador-auditor": "CONTADOR AUDITOR", "derecho": "DERECHO", "enfermeria": "ENFERMERIA", "geologia": "GEOLOGIA",
    "ingenieria-civil-en-computacion-e-informatica": "INGENIERIA CIVIL EN COMPUTACION E INFORMATICA",
    "ingenieria-civil-en-minas": "INGENIERIA CIVIL EN MINAS",
    "ingenieria-civil-en-obras-civiles": "INGENIERIA CIVIL EN OBRAS CIVILES",
    "ingenieria-civil-industrial": "INGENIERIA CIVIL INDUSTRIAL", "ingenieria-comercial": "INGENIERIA COMERCIAL",
    "ingenieria-en-administracion-de-empresas": "INGENIERIA EN ADMINISTRACION DE EMPRESAS",
    "ingenieria-en-construccion": "INGENIERIA EN CONSTRUCCION",
    "ingenieria-en-informacion-y-control-de-gestion": "INGENIERIA EN INFORMACION Y CONTROL DE GESTION",
    "kinesiologia": "KINESIOLOGIA", "licenciatura-en-astronomia": "LICENCIATURA EN ASTRONOMIA", "medicina": "MEDICINA",
    "nutricion-y-dietetica": "NUTRICION Y DIETETICA", "obstetricia-y-puericultura": "OBSTETRICIA Y PUERICULTURA",
    "pedagogia-en-educacion-diferencial": "PEDAGOGIA EN EDUCACION DIFERENCIAL",
    "pedagogia-en-educacion-fisica": "PEDAGOGIA EN EDUCACION FISICA",
    "pedagogia-en-educacion-general-basica": "PEDAGOGIA EN EDUCACION GENERAL BASICA",
    "pedagogia-en-lenguaje-y-comunicacion": "PEDAGOGIA EN LENGUAJE Y COMUNICACION",
    "pedagogia-en-matematica-y-estadistica": "PEDAGOGIA EN MATEMATICA Y ESTADISTICA", "periodismo": "PERIODISMO",
    "psicologia": "PSICOLOGIA", "publicidad": "PUBLICIDAD", "sociologia": "SOCIOLOGIA", "tecnologia-medica": "TECNOLOGIA MEDICA",
    "terapia-ocupacional": "TERAPIA OCUPACIONAL", "trabajo-social": "TRABAJO SOCIAL",
}
SOLO_PRESENCIAL = {"ADMINISTRACION PUBLICA", "CONTADOR AUDITOR", "INGENIERIA CIVIL INDUSTRIAL", "INGENIERIA COMERCIAL",
                   "INGENIERIA EN ADMINISTRACION DE EMPRESAS"}
# Left out: Derecho Vespertino (trimesters; the registry does not tell it apart) and the careers whose page links no grid (Arquitectura del
# Paisaje, Educación Parvularia, Psicología Vespertino).
ERRATAS = {"Instucional": "Institucional", "Caraterísticas": "Características"}  # misprints of the grids
CUPO = re.compile(r"(asignatura )?(electiv|optativ)|interdisciplinar|pr[aá]ctica (operacional|profesional)|proyecto de t[ií]tulo", re.I)
ESCONDIDO = {"Mención:", "Tributaria", "Informática"}  # printed under the drawing of Administración de Empresas, not visible


def _cajas(figuras: list[dict]) -> list[tuple[float, float, float, float]]:
    vistas: list[tuple[float, float, float, float]] = []
    for f in figuras:
        caja = (f["x0"], f["top"], f["x1"], f["bottom"])
        if 90 < caja[2] - caja[0] < 1300 and 60 < caja[3] - caja[1] < 800 \
                and not any(all(abs(a - b) < 4 for a, b in zip(caja, v)) for v in vistas):
            vistas.append(caja)
    return vistas


def _columnas(palabras: list[dict]) -> list[tuple[tuple[int, ...], float, float]]:
    """The headings: the semesters each one names, its centre and its bottom."""
    columnas = []
    for i, p in enumerate(palabras):
        resto = [q["text"].upper() for q in palabras[i + 1:i + 4]]
        if p["text"].upper() == "SEMESTRE" and resto and resto[0].isdigit():
            columnas.append(((int(resto[0]),), (p["x0"] + palabras[i + 1]["x1"]) / 2, p["bottom"]))
        elif p["text"].upper() == "SEMESTRES" and len(resto) == 3 and resto[0].isdigit() and resto[1] == "AL" and resto[2].isdigit():
            columnas.append((tuple(range(int(resto[0]), int(resto[2]) + 1)), (p["x0"] + palabras[i + 3]["x1"]) / 2, p["bottom"]))
    return columnas


def _dentro(p: dict, caja: tuple[float, float, float, float]) -> bool:
    x, y = (p["x0"] + p["x1"]) / 2, (p["top"] + p["bottom"]) / 2
    return caja[0] - 1 <= x <= caja[2] + 1 and caja[1] - 1 <= y <= caja[3] + 1


def malla(palabras: list[dict], figuras: list[dict], texto) -> list[tuple[tuple[int, ...], str]]:
    """The grid's subjects with the semesters each covers, in order; `texto` gives what a box says. Raises if anything is off."""
    columnas = _columnas(palabras)
    semestres = [n for c, _, _ in columnas for n in c]
    if len(columnas) < 4 or sorted(semestres) != list(range(1, len(semestres) + 1)):
        raise ValueError(f"encabezados {semestres}")
    arriba = max(b for _, _, b in columnas)
    cajas = [c for c in _cajas(figuras) if c[1] > arriba - 15]
    abajo = max((c[3] for c in cajas), default=0)
    fuera = [p["text"] for p in palabras if p["upright"] and arriba + 3 < p["top"] < abajo and not any(_dentro(p, c) for c in cajas)]
    if set(fuera) - ESCONDIDO:
        raise ValueError(f"palabras fuera de las cajas: {fuera[:6]}")
    filas = []
    for caja in cajas:
        nombre = re.sub(r"\s*\(\*+\)$", "", " ".join(texto(caja).split()))
        nombre = re.sub(r" HITO (I+|FINAL)$", "", nombre)  # a mark of the career's milestones, not of the name
        nombre = re.sub(r"(?<=en Mención) Psicol\. .*", "", nombre)  # the list of menciones the box goes on with
        for mal, bien in ERRATAS.items():
            nombre = nombre.replace(mal, bien)
        if not nombre:
            continue
        suyos = tuple(sorted(n for c, x, _ in columnas for n in c if caja[0] - 2 <= x <= caja[2] + 2))
        if not suyos:
            raise ValueError(f"sin semestre: {nombre}")
        filas.append((suyos, caja[1], nombre))
    if {n for s, _, _ in filas for n in s} != set(semestres):
        raise ValueError("un semestre sin materias")
    return [(s, n) for s, _, n in sorted(filas) if not CUPO.match(n)]


def _leer(carrera: str) -> tuple[str, list[tuple[tuple[int, ...], str]], str]:
    import pdfplumber

    pagina = _bajar(f"{SITIO}/carrera/{carrera}/")
    enlaces = sorted(set(re.findall(r'href="([^"]*jet_download=[0-9a-f]+)"[^>]*>(?:(?!</a>).)*Malla', pagina.read_text(errors="ignore"), re.S)))
    leidas = []
    for url in map(html.unescape, enlaces):
        documento = _bajar(url)
        if documento is None or documento.suffix != ".pdf":
            return url, [], "no es un PDF"
        with pdfplumber.open(documento) as pdf:
            p = pdf.pages[0]
            try:
                leidas.append(malla(p.extract_words(), p.rects + p.curves, lambda c: p.crop(c).extract_text() or ""))
            except ValueError as e:
                return url, [], str(e)
    if not leidas:
        return "", [], "sin malla enlazada"
    # A page with a grid per mención (Tecnología Médica): what all of them share.
    return html.unescape(enlaces[0]), [m for m in leidas[0] if all(m in otra for otra in leidas[1:])], ""


def escribir(destino: Path) -> None:
    filas = []
    with ProcessPoolExecutor(4) as ex:
        for (carrera, programa), (url, materias, error) in zip(CARRERAS.items(), ex.map(_leer, CARRERAS)):
            print(f"{programa[:50]:50} {max((n for s, _ in materias for n in s), default=0):2} sem {len(materias):3} mat {error}")
            for semestres, nombre in materias:
                periodo = f"semestre {semestres[0]}" if len(semestres) == 1 else "anual"
                filas.append(["CHL", CODIGO, programa, "grado", (semestres[0] + 1) // 2, periodo, nombre, url,
                              "presencial" if programa in SOLO_PRESENCIAL else "", ""])
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow((*planes.COLUMNAS, "modalidad", "sede"))
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
