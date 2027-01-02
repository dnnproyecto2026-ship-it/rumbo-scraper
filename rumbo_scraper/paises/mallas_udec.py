"""Plans of studies of Universidad de Concepción (Chile), from the grid PDF each career's page links: a box per subject.

    python -m rumbo_scraper.paises.mallas_udec SALIDA.tsv

writes the rows `planes cargar` reads. A grid with a word outside its boxes, with a box in no semester, or with a semester
without subjects is not taken.
"""
from __future__ import annotations

import csv
import re
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_chile_pdf import _legible, _nombre
from rumbo_scraper.paises.mallas_pdf_peru import _bajar, _entera
from rumbo_scraper.paises.mallas_ucn import _palabras
from rumbo_scraper.paises.mallas_web import clave

INDICE = "https://admision.udec.cl/carreras-udec/"
CODIGO = "87"
ROMANOS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV"]
# What a box wider than a semester, or a line turned on its side, may hold without the grid being discarded: none is a subject.
NO_ES_MATERIA = re.compile(r"(?i)^(trabajo de t[ií]tul(o|aci[oó]n)|internado\b.*|t[eé]sis\b.*|examen de t[ií]tulo|pr[aá]ctica profesional)( ?\(\*+\))?$")
# Slots to be filled and what closes a career: they have a box, and are not subjects.
SIN_CARGAR = re.compile(r"(?i)^((asignatura )?(electiv|complementari|optativ)[oa]s?\b.*|pr[aá]ctica (profesional|laboral|intermedia|inicial|avanzada"
                        r"|progresiva|curricular|de titulaci[oó]n)\b.*|pr[aá]ctica [IVX]+(:.*)?|memoria\b.*|t[eé]sis\b.*|internado\b.*|seminario de t[ií]tulo.*"
                        r"|(proyecto de )?(seminario|trabajo|memoria|ex[aá]men|anteproyecto|proyecto) de t[ií]tul.*|habilitaci[oó]n profesional.*)$")
MISMO_PROGRAMA: dict[str, str] = {}  # as the site names the career → as the official registry does


def _dentro(palabra: dict, figuras: list[dict]) -> list[dict]:
    x, y = (palabra["x0"] + palabra["x1"]) / 2, (palabra["top"] + palabra["bottom"]) / 2
    return [f for f in figuras if f["x0"] - 2 < x < f["x1"] + 2 and f["top"] - 1 < y < f["bottom"] + 1]


def malla(palabras: list[dict], figuras: list[dict]) -> dict[int, list[str]]:
    titulos = sorted((p["x0"], ROMANOS.index(q["text"]) + 1, (p["x0"] + q["x1"]) / 2, p["bottom"])
                     for p, q in zip(palabras, palabras[1:])
                     if p["text"] == "SEM" and q["text"] in ROMANOS and abs(p["top"] - q["top"]) < 2)
    if len(titulos) < 4 or [n for _, n, _, _ in titulos] != list(range(1, len(titulos) + 1)):
        return {}
    arriba = max(b for *_, b in titulos)
    paso = titulos[1][2] - titulos[0][2]
    cajas = [f for f in figuras if f["top"] > arriba and paso * 0.75 < f["width"] < paso * 1.1 and 14 < f["height"] < 60
             and titulos[0][2] - paso < f["x0"] < titulos[-1][2]]
    # "Información" is also a word of some subjects: the foot of the sheet is the one outside every box.
    pie = min([p["top"] for p in palabras if p["text"] in ("Información", "admision.udec.cl") and p["top"] > arriba
               and not _dentro(p, cajas)], default=1e9)
    cajas = [f for f in cajas if f["bottom"] < pie + 2]
    if not cajas or pie == 1e9:
        return {}
    anchas = [f for f in figuras if f["top"] > arriba and f["width"] >= paso * 1.1 and 8 < f["height"] < 60 and f["bottom"] < pie + 2]
    sueltas: dict[int, list[dict]] = {}
    grupos: dict[tuple[int, int], tuple[dict, list[dict]]] = {}
    for p in palabras:
        x, y = (p["x0"] + p["x1"]) / 2, (p["top"] + p["bottom"]) / 2
        if y <= arriba + 1 or p["top"] >= pie:
            continue
        dentro = _dentro(p, cajas)
        if not dentro:
            # The degree's name, written up the side, and the weights of the admission tests.
            if not p.get("upright", True) or re.fullmatch(r"\d+%|-", p["text"]):
                continue
            ancha = min(_dentro(p, anchas), key=lambda f: f["width"] * f["height"], default=None)
            if ancha is None:
                return {}
            sueltas.setdefault(anchas.index(ancha), []).append(p)
            continue
        caja = min(dentro, key=lambda f: abs((f["x0"] + f["x1"]) / 2 - x) + abs((f["top"] + f["bottom"]) / 2 - y))
        grupos.setdefault((round((caja["x0"] + caja["x1"]) / 8), round((caja["top"] + caja["bottom"]) / 8)), (caja, []))[1].append(p)
    # A box without words has its name drawn, not written: the grid would come out with subjects missing.
    con_nombre = [(f["x0"] + f["x1"], f["top"] + f["bottom"]) for f, _ in grupos.values()]
    if any(not any(abs(f["x0"] + f["x1"] - x) < 12 and abs(f["top"] + f["bottom"] - y) < 12 for x, y in con_nombre) for f in cajas):
        return {}
    if any(not NO_ES_MATERIA.match(_nombre(propias)) for propias in sueltas.values()):
        return {}
    ciclos: dict[int, list[str]] = {n: [] for _, n, _, _ in titulos}
    for caja, propias in sorted(grupos.values(), key=lambda g: g[0]["top"]):
        medio = (caja["x0"] + caja["x1"]) / 2
        _, n, centro, _ = min(titulos, key=lambda t: abs(t[2] - medio))
        if abs(centro - medio) > paso * 0.35:
            return {}
        ciclos[n].append(_nombre(propias))
    # The last semesters may have nothing but the thesis or the internship, in a box that spans them.
    while ciclos and not ciclos[max(ciclos)] and any(
            anchas[i]["x0"] < next(c for _, n, c, _ in titulos if n == max(ciclos)) < anchas[i]["x1"] for i in sueltas):
        ciclos.pop(max(ciclos))
    return _entera(ciclos)


def _leer(url: str) -> dict[int, list[str]]:
    import pdfplumber

    documento = _bajar(url)
    if documento is None or documento.suffix != ".pdf":
        return {}
    halladas = []
    with pdfplumber.open(documento) as pdf:
        for pagina in pdf.pages:
            ciclos = malla(pagina.extract_words(x_tolerance=1.5), pagina.rects + pagina.curves)
            if ciclos and not _legible(ciclos):
                # Inside a box a narrow word is part of the name ("II:"); outside, a tall one is the label up the side.
                palabras = [{**p, "upright": len(p["text"]) < 3 or p["size"] < 2 * (p["x1"] - p["x0"])}
                            for p in _palabras(documento, pagina.page_number)]
                ciclos = malla(palabras, pagina.rects + pagina.curves)
                if not ciclos:
                    return {}
            if ciclos:
                halladas.append(ciclos)
    return halladas[0] if len(halladas) == 1 and _legible(halladas[0]) else {}


def _limpia(materia: str) -> str:
    materia = re.sub(r"\b[lIVX]*l[lIVX]*\b", lambda r: r[0].replace("l", "I"), materia)  # some grids write "lI" for "II"
    return re.sub(r"(?<=[a-záéíóúñ])- (?=[A-ZÁÉÍÓÚÑ])", "-", materia).replace(" :", ":")


def escribir(destino: Path) -> None:
    indice = _bajar(INDICE)
    urls = sorted(set(re.findall(r"https://admision\.udec\.cl/[a-z0-9-]+/", indice.read_text(errors="ignore") if indice else ""))
                  - {"https://admision.udec.cl/comments/"})
    with ThreadPoolExecutor(4) as hilos:
        paginas = [p.read_text(errors="ignore") if p else "" for p in hilos.map(_bajar, urls)]
    tareas = []
    for url, pagina in zip(urls, paginas):
        pdfs = sorted(set(re.findall(r"https://admision\.udec\.cl/wp-content/uploads/[^\"' <>]+\.pdf", pagina)))
        if len(pdfs) == 1:
            # The same career in two campuses has the campus in its address.
            tareas.append((re.sub(r" (concepcion|chillan|los angeles)$", "", url.rstrip("/").rsplit("/", 1)[-1].replace("-", " ")), pdfs[0]))
    base: dict[str, list[tuple[str, str, float]]] = {}
    for renglon in planes._psql("select programa, nivel, coalesce(max(duracion_anios), 0) from paises_programas where pais='CHL' "
                                f"and codigo_institucion='{CODIGO}' and nivel in ('grado','tecnicatura','pregrado') "
                                "and not tiene_plan group by 1, 2;").splitlines():
        if renglon:
            programa, nivel, anios = renglon.split("\t")
            base.setdefault(clave(programa), []).append((programa, nivel, float(anios)))
    filas = []
    with ProcessPoolExecutor(4) as procesos:
        leidas = list(procesos.map(_leer, [u for _, u in tareas]))
    por_nombre: dict[str, list[dict[int, list[str]]]] = {}
    for (nombre, _), ciclos in zip(tareas, leidas):
        por_nombre.setdefault(nombre, []).append(ciclos)
    for (nombre, url), ciclos in zip(tareas, leidas):
        # The registry has one programme for every campus: two campuses with different plans cannot be told apart.
        if any(c != ciclos for c in por_nombre[nombre]):
            print(f"{nombre}: distinta en cada sede")
            continue
        largo = max(ciclos, default=0) / 2
        destinos = base.pop(clave(MISMO_PROGRAMA.get(nombre, nombre)), []) if ciclos else []
        for programa, _, anios in destinos:
            if anios and abs(anios - largo) > 1:
                print(f"{programa}: la malla es de {largo:.1f} años y el registro dice {anios:.1f}")
        destinos = [d for d in destinos if not d[2] or abs(d[2] - largo) <= 1]
        print(f"{nombre[:56]:56} {len(ciclos):2} sem {sum(map(len, ciclos.values())):3} mat -> {len(destinos)} prog")
        filas += [["CHL", CODIGO, programa, nivel, (n + 1) // 2, f"semestre {n}", _limpia(m), url]
                  for programa, nivel, _ in destinos for n, ms in sorted(ciclos.items()) for m in ms if not SIN_CARGAR.match(_limpia(m))]
    print("sin plan: " + "; ".join(sorted(p for ps in base.values() for p, _, _ in ps)))
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
