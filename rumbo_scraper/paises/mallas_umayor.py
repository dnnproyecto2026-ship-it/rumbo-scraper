"""Plans of studies of Universidad Mayor (Chile), from the grid PDF each career's page links: a box per subject.

    python -m rumbo_scraper.paises.mallas_umayor SALIDA.tsv

writes the rows `planes cargar` reads. A career's page is umayor.cl/um/carreras/<career>-<campus>; its grid is a one-page PDF
with a "Semestre N" heading per column and a drawn box (a rectangle or a rounded figure) per subject. A grid is taken only if
it is the page's single grid, every box falls under one heading, every heading has subjects and no upright word inside the
grid lies outside a box (the area labels are rotated, the legend is below the boxes). A box two columns wide is a
subject of the whole year. Where Temuco's grid differs from
Santiago's it goes to Temuco only (`sede`); a career whose registry name also covers distance or continuity programmes
gets the grid for the on-site ones only (`modalidad`).
"""
from __future__ import annotations

import csv
import re
import subprocess
import sys
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_chile_pdf import _legible
from rumbo_scraper.paises.mallas_pdf_peru import _bajar

SITIO = "https://www.umayor.cl"
CODIGO = "10"
# The page's career -> the programme as the registry names it.
CARRERAS = {
    "administracion-publica": "ADMINISTRACION PUBLICA", "agronomia": "AGRONOMIA", "arquitectura": "ARQUITECTURA",
    "biotecnologia": "BIOTECNOLOGIA", "enfermeria": "ENFERMERIA", "fonoaudiologia": "FONOAUDIOLOGIA",
    "geologia": "GEOLOGIA", "ingenieria-civil-electronica": "INGENIERIA CIVIL ELECTRONICA",
    "ingenieria-civil-en-computacion-e-informatica": "INGENIERIA CIVIL EN COMPUTACION E INFORMATICA",
    "ingenieria-civil-industrial": "INGENIERIA CIVIL INDUSTRIAL", "ingenieria-en-construccion": "INGENIERIA EN CONSTRUCCION",
    "kinesiologia": "KINESIOLOGIA", "medicina": "MEDICINA", "medicina-veterinaria": "MEDICINA VETERINARIA",
    "nutricion-y-dietetica": "NUTRICION Y DIETETICA", "obstetricia-y-puericultura": "OBSTETRICIA Y PUERICULTURA",
    "odontologia": "ODONTOLOGIA", "terapia-ocupacional": "TERAPIA OCUPACIONAL",
}
# The registry's name also covers distance and continuity programmes (SIES 2026): the grid is the on-site plan.
SOLO_PRESENCIAL = {"INGENIERIA CIVIL INDUSTRIAL", "INGENIERIA CIVIL EN COMPUTACION E INFORMATICA"}
SEDES = {"santiago": "", "temuco": "Temuco"}
ANUAL = "\x00"  # marks, inside `malla`, a subject of the whole year
# Left out: Ingeniería Comercial (on-site evening continuity programme of 5 semesters under the same name), Ingeniería en
# Administración (one grid per mention), Tecnología Médica (one grid per mention, one programme), and the grids whose text is
# drawn as outlines (Animación, Cine, Derecho, Diseño, Psicología, Pedagogía en Educación Física) or laid out by year (music).


def _cajas(pagina) -> list[tuple[float, float, float, float]]:
    vistas: list[tuple[float, float, float, float]] = []
    for f in pagina.rects + pagina.curves:
        caja = (f["x0"], f["top"], f["x1"], f["bottom"])
        if 40 < caja[2] - caja[0] < 140 and 18 < caja[3] - caja[1] < 90 \
                and not any(all(abs(a - b) < 2 for a, b in zip(caja, v)) for v in vistas):
            vistas.append(caja)
    return [c for c in vistas if not any(o != c and c[0] - 1 <= o[0] and o[2] <= c[2] + 1 and c[1] - 1 <= o[1]
                                         and o[3] <= c[3] + 1 for o in vistas)]


def _dentro(palabra: dict, caja: tuple[float, float, float, float], margen: float = 0) -> bool:
    x, y = (palabra["x0"] + palabra["x1"]) / 2, (palabra["top"] + palabra["bottom"]) / 2
    return caja[0] - margen <= x <= caja[2] + margen and caja[1] - margen <= y <= caja[3] + margen


def _unir(texto: str) -> str:
    """A box's lines as one name. A word cut at the line's end is joined, but the hyphen of a compound adjective stays
    ("cognitivo-comunicativos", "Músculo-esquelético"; "Electromagnetismo")."""
    texto = re.sub(r"(?<=[a-záéíóúñ])-\n(?=[a-záéíóúñ]+(?:ivos?|ivas?|icos?|icas?)\b)", "-\x01", texto)
    texto = re.sub(r"(?<=[a-záéíóúñ])-\n(?=[a-záéíóúñ])", "", texto).replace("-\x01", "-")
    return re.sub(r"\s+", " ", texto).strip()


def _texto(pagina, caja) -> str:
    return _unir(pagina.crop(caja).extract_text() or "")


def _texto_poppler(documento: Path, pagina, caja) -> str:
    x0, top, x1, bottom = (round(v) for v in caja)
    salida = subprocess.run(["pdftotext", "-f", str(pagina.page_number), "-l", str(pagina.page_number), "-nodiag",
                             "-x", str(x0), "-y", str(top), "-W", str(x1 - x0), "-H", str(bottom - top), "-nopgbrk",
                             str(documento), "-"], capture_output=True, text=True, timeout=60).stdout
    return _unir(salida)


def malla(pagina, documento: Path) -> dict[int, list[str]]:
    palabras = pagina.extract_words()
    centros = sorted((p["x0"] + p["x1"]) / 2 for p in palabras if p["text"] == "Semestre")
    cajas = _cajas(pagina)
    if len(centros) < 4 or not cajas:
        return {}
    paso = (centros[-1] - centros[0]) / (len(centros) - 1)
    arriba = max(p["bottom"] for p in palabras if p["text"] == "Semestre")
    abajo = max(c[3] for c in cajas)
    if any(p["upright"] and arriba < p["top"] < abajo and centros[0] - paso / 2 < (p["x0"] + p["x1"]) / 2 < centros[-1] + paso / 2
           and not any(_dentro(p, c, 1) for c in cajas) for p in palabras):
        return {}
    ciclos: dict[int, list[tuple[float, str]]] = {n: [] for n in range(1, len(centros) + 1)}
    for caja in cajas:
        nombre = _texto(pagina, caja)
        if not _legible({1: [nombre]}):  # letters spaced one by one: pdftotext joins them
            nombre = _texto_poppler(documento, pagina, caja)
        if not nombre:
            continue
        nombre = re.sub(r"\*+$", "", nombre).strip()  # the footnote marks of clinical and internship subjects
        # A subject of a whole year (clinical rotations, internships) is a box two columns wide: it is of its first column.
        medio = (caja[0] + caja[2]) / 2 if caja[2] - caja[0] < paso * 1.5 else caja[0] + paso / 2
        if caja[2] - caja[0] >= paso * 1.5:
            nombre = ANUAL + nombre
        n = min(range(len(centros)), key=lambda i: abs(centros[i] - medio))
        if abs(centros[n] - medio) > paso * 0.35 or "Semestre" in nombre:
            return {}
        ciclos[n + 1].append((caja[1], nombre))
    cubiertos = {n for n, ms in ciclos.items() if ms} | {n + 1 for n, ms in ciclos.items() if any(m.startswith(ANUAL) for _, m in ms)}
    if cubiertos != set(ciclos):
        return {}
    return {n: [m for _, m in sorted(ms)] for n, ms in ciclos.items() if ms}


def _leer(url: str) -> dict[int, list[str]]:
    import pdfplumber

    documento = _bajar(url)
    if documento is None or documento.suffix != ".pdf":
        return {}
    with pdfplumber.open(documento) as pdf:
        if len(pdf.pages) != 1:
            return {}
        ciclos = malla(pdf.pages[0], documento)
    return ciclos if ciclos and _legible({n: [m.removeprefix(ANUAL) for m in ms] for n, ms in ciclos.items()}) else {}


def _grilla(carrera: str, sede: str) -> tuple[str, dict[int, list[str]]]:
    pagina = _bajar(f"{SITIO}/um/carreras/{carrera}-{sede}")
    pdfs = sorted(set(re.findall(r"/um/bundles/[^\"' <>]*mallas/[^\"' <>]+\.pdf", pagina.read_text(errors="ignore")))) if pagina else []
    if len(pdfs) != 1:
        return "", {}
    url = SITIO + pdfs[0]
    return url, _leer(url)


def escribir(destino: Path) -> None:
    filas, alcance = [], []
    for carrera, programa in CARRERAS.items():
        leidas = {sede: _grilla(carrera, sede) for sede in SEDES}
        santiago = leidas["santiago"][1]
        for sede, (url, ciclos) in leidas.items():
            if not ciclos or (sede != "santiago" and ciclos == santiago):
                continue
            modalidad = "presencial" if programa in SOLO_PRESENCIAL else ""
            print(f"{programa[:50]:50} {sede:8} {len(ciclos):2} sem {sum(map(len, ciclos.values())):3} mat")
            renglones = [["CHL", CODIGO, programa, "grado", (n + 1) // 2,
                          "anual" if m.startswith(ANUAL) else f"semestre {n}", m.removeprefix(ANUAL), url]
                         for n, ms in sorted(ciclos.items()) for m in ms]
            if modalidad or SEDES[sede]:
                alcance += [[*r, modalidad, SEDES[sede]] for r in renglones]
            else:
                filas += renglones
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow((*planes.COLUMNAS, "modalidad", "sede"))
        w.writerows([[*r, "", ""] for r in filas] + alcance)
    print(f"{len(filas)} filas generales, {len(alcance)} con modalidad o sede")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
