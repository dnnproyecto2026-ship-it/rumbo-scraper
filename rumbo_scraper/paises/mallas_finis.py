"""Plans of studies of Universidad Finis Terrae (Chile), from the grid PDF each career's admission page links.

    python -m rumbo_scraper.paises.mallas_finis SALIDA.tsv

writes the rows `planes cargar` reads. A career's page is admision.finis.cl/carreras/<career>/ and its "malla curricular"
button links a one-page PDF with a "SEMESTRE N" heading per column and a rounded box per subject. A grid is taken only if
its headings run 1..N, every column has subjects and no upright word inside the grid lies outside a box, except the
footnote that the grid is subject to changes. A box two columns wide is a subject of the whole year. A box's text is
read by pdftotext where pdfplumber splits its words ("Taller d e Introducción").
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_chile_pdf import _legible
from rumbo_scraper.paises.mallas_pdf_peru import _bajar
from rumbo_scraper.paises.mallas_umayor import _dentro, _texto_poppler, _unir

SITIO = "https://admision.finis.cl"
CODIGO = "2"
# The page's career -> the programme and level as the registry names them.
CARRERAS = {
    "bachillerato-en-ciencias-sociales": ("BACHILLERATO EN CIENCIAS SOCIALES", "pregrado"),
    "contador-auditor": ("CONTADOR AUDITOR", "grado"),
    "derecho": ("DERECHO", "grado"),
    "direccion-y-gestion-de-artes-culinarias": ("DIRECCION Y GESTION DE ARTES CULINARIAS", "grado"),
    "diseno": ("DISEÑO", "grado"),
    "diseno-de-moda-management": ("DISEÑO DE MODA Y MANAGEMENT", "grado"),
    "enfermeria": ("ENFERMERIA", "grado"),
    "ingenieria-civil-industrial": ("INGENIERIA CIVIL INDUSTRIAL", "grado"),
    "ingenieria-en-informacion-y-control-de-gestion": ("INGENIERIA EN INFORMACION Y CONTROL DE GESTION", "grado"),
    "licenciatura-en-historia": ("LICENCIATURA EN HISTORIA", "grado"),
    "licenciatura-en-literatura": ("LICENCIATURA EN LITERATURA", "grado"),
    "publicidad": ("PUBLICIDAD", "grado"),
    "bachillerato-en-medicina-y-ciencias-biomedicas": ("BACHILLERATO EN MEDICINA Y CIENCIAS BIOMEDICAS", "pregrado"),
}
# Left out: Artes Visuales (two names printed over each other), Formación Pedagógica (one grid for three menciones),
# Bachillerato en Humanidades and en Artes, Arquitectura y Diseño (the boxes are placeholders "Electivo Carrera de Destino"),
# and the grids with text outside the boxes (Ciencia Política, Sociología, Kinesiología, Nutrición, Psicología, Parvularia,
# Ing. Civil Biomédica, Actuación) or without readable headings (Medicina, Odontología, Comercial, Informática, Periodismo,
# Dirección Editorial, Gestión Cultural).
PIE = {"La", "malla", "está", "sujeta", "a", "modificaciones."}  # the footnote "La malla está sujeta a modificaciones."
NO_MATERIA = {"Profundizado"}  # Contador Auditor, semester 7: a box with only this word (the rest of its name is not there)
ANUAL = "\x00"


def _cajas(pagina) -> list[tuple[float, float, float, float]]:
    vistas: list[tuple[float, float, float, float]] = []
    for f in pagina.rects + pagina.curves:
        caja = (f["x0"], f["top"], f["x1"], f["bottom"])
        if 40 < caja[2] - caja[0] < 200 and 14 < caja[3] - caja[1] < 90 \
                and not any(all(abs(a - b) < 2 for a, b in zip(caja, v)) for v in vistas):
            vistas.append(caja)
    return [c for c in vistas if not any(o != c and c[0] - 1 <= o[0] and o[2] <= c[2] + 1 and c[1] - 1 <= o[1]
                                         and o[3] <= c[3] + 1 for o in vistas)]


def _nombre(pagina, documento: Path, caja) -> str:
    propio = _unir(pagina.crop(caja).extract_text() or "")
    poppler = _texto_poppler(documento, pagina, caja)
    # pdfplumber splits a word where the letters are spaced ("Pensamien to"): pdftotext reads the same letters joined.
    if poppler and poppler.replace(" ", "") == propio.replace(" ", "") and len(poppler) < len(propio):
        propio = poppler
    propio = re.sub(r"[*:]+$|^\*+", "", propio).strip()
    return re.sub(r"(?<= )l{1,3}$", lambda m: "I" * len(m[0]), propio)  # "Ingles ll": a roman numeral typed with an L


def malla(pagina, documento: Path) -> dict[int, list[str]]:
    palabras = pagina.extract_words()
    encabezados = sorted(((p["x0"] + q["x1"]) / 2, int(q["text"]), p["bottom"]) for p, q in zip(palabras, palabras[1:])
                         if p["text"] == "SEMESTRE" and q["text"].isdigit())
    if len(encabezados) < 2 or [n for _, n, _ in encabezados] != list(range(1, len(encabezados) + 1)):
        return {}
    centros = [x for x, _, _ in encabezados]
    paso = (centros[-1] - centros[0]) / (len(centros) - 1)
    arriba = max(b for _, _, b in encabezados)
    cajas = [c for c in _cajas(pagina) if c[1] > arriba and centros[0] - paso / 2 < (c[0] + c[2]) / 2 < centros[-1] + paso / 2]
    if not cajas:
        return {}
    abajo = max(c[3] for c in cajas)
    if any(p["upright"] and arriba < p["top"] < abajo and centros[0] - paso / 2 < (p["x0"] + p["x1"]) / 2 < centros[-1] + paso / 2
           and p["text"] not in PIE and not any(_dentro(p, c, 1) for c in cajas) for p in palabras):
        return {}
    ciclos: dict[int, list[tuple[float, str]]] = {n: [] for n in range(1, len(centros) + 1)}
    for caja in cajas:
        nombre = _nombre(pagina, documento, caja)
        if not nombre or nombre in NO_MATERIA:
            continue
        anual = caja[2] - caja[0] >= paso * 1.5
        medio = caja[0] + paso / 2 if anual else (caja[0] + caja[2]) / 2
        n = min(range(len(centros)), key=lambda i: abs(centros[i] - medio))
        if abs(centros[n] - medio) > paso * 0.35 or "SEMESTRE" in nombre:
            return {}
        ciclos[n + 1].append((caja[1], ANUAL + nombre if anual else nombre))
    cubiertos = {n for n, ms in ciclos.items() if ms} | {n + 1 for n, ms in ciclos.items() if any(m.startswith(ANUAL) for _, m in ms)}
    if not set(ciclos) <= cubiertos:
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


def _grilla(carrera: str) -> tuple[str, dict[int, list[str]]]:
    pagina = _bajar(f"{SITIO}/carreras/{carrera}/")
    texto = pagina.read_text(errors="ignore") if pagina else ""
    pdfs = sorted({u for u in re.findall(r'href="([^"]+\.pdf)"', texto) if "malla" in u.lower()})
    if len(pdfs) != 1:
        return "", {}
    return pdfs[0], _leer(pdfs[0])


def escribir(destino: Path) -> None:
    filas = []
    for carrera, (programa, nivel) in CARRERAS.items():
        url, ciclos = _grilla(carrera)
        if not ciclos:
            print(f"{programa[:50]:50} sin grilla")
            continue
        print(f"{programa[:50]:50} {len(ciclos):2} sem {sum(map(len, ciclos.values())):3} mat")
        filas += [["CHL", CODIGO, programa, nivel, (n + 1) // 2, "anual" if m.startswith(ANUAL) else f"semestre {n}",
                   m.removeprefix(ANUAL), url] for n, ms in sorted(ciclos.items()) for m in ms]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
