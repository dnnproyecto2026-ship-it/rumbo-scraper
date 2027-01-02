"""Plans of studies of Universidad del Desarrollo (Chile, SIES 45), from `https://www.udd.cl/mallas/*.pdf`.

A dark box per semester at the top and, over every subject, a thin coloured bar: the semester is the box above the bar's
start. A bar wider than two boxes is a requirement of the whole career (free credits, English), not a subject. A strip
between two semesters with the text turned ("Práctica Profesional") belongs to the semester at its left.

    python -m rumbo_scraper.paises.mallas_udd SALIDA.tsv

writes the rows `planes cargar` reads. A grid with a semester without subjects of its own is not taken.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar, _entera
from rumbo_scraper.paises.mallas_web import clave
from rumbo_scraper.paises.wiener import _lineas

INDICE = "https://www.udd.cl/admision-pregrado/carreras/"
# The registry's name for the career whose address says it otherwise.
MISMO_PROGRAMA = {
    "industrial": "INGENIERIA CIVIL INDUSTRIAL", "mineria": "INGENIERIA CIVIL EN MINERIA",
    "obras civiles": "INGENIERIA CIVIL EN OBRAS CIVILES", "ingenieria comercial udd": "INGENIERIA COMERCIAL",
    "gba": "GLOBAL BUSINESS ADMINISTRATION", "ciencia politica publica": "CIENCIA POLITICA Y POLITICAS PUBLICAS",
    "plan comun": "INGENIERIA CIVIL PLAN COMUN",
}


def cajas(rects: list[dict]) -> list[dict]:
    """The semesters' boxes, left to right: the row of eight or more equal boxes nearest the top."""
    filas: dict[int, list[dict]] = {}
    for r in rects:
        if 30 < r["width"] < 130 and 15 < r["height"] < 45:
            filas.setdefault(round(r["top"]), []).append(r)
    utiles = [f for f in filas.values() if len(f) >= 4 and max(r["width"] for r in f) - min(r["width"] for r in f) < 3]
    return sorted(min(utiles, key=lambda f: f[0]["top"]), key=lambda r: r["x0"]) if utiles else []


def _practicas(chars: list[dict], semestres: list[dict]) -> dict[int, str]:
    tiras: dict[int, list[dict]] = {}
    for c in chars:
        if not c.get("upright", True) and c["top"] > semestres[0]["bottom"]:
            tiras.setdefault(round(c["x0"] / 6), []).append(c)
    salida = {}
    for tira in tiras.values():
        texto = " ".join("".join(c["text"] for c in sorted(tira, key=lambda c: -c["top"])).split())
        n = sum(1 for s in semestres if s["x0"] < tira[0]["x0"])
        if n and re.fullmatch(r"(?i)(pr[áa]ctica|internado)[a-záéíóúñ ]*", texto):
            salida[n] = texto
    return salida


def malla(palabras: list[dict], rects: list[dict], chars: list[dict]) -> dict[int, list[str]]:
    semestres = cajas(rects)
    if not semestres:
        return {}
    ancho, abajo = semestres[0]["width"], semestres[0]["bottom"]
    barras = [r for r in rects if 1.5 < r["height"] < 5 and r["width"] > 8 and r["top"] > abajo
              and r["x0"] > semestres[0]["x0"] - 3 and r["x0"] < semestres[-1]["x1"]]
    unicas = {(round(r["x0"]), round(r["top"])): r for r in barras}
    barras = sorted(unicas.values(), key=lambda r: (r["top"], r["x0"]))
    ciclos: dict[int, list[str]] = {n: [] for n in range(1, len(semestres) + 1)}
    tamano = Counter(round(p["size"], 1) for p in palabras if p["top"] > abajo and p["x0"] > semestres[0]["x0"] - 3).most_common(1)[0][0]
    for barra in barras:
        if barra["width"] > 2.3 * ancho:
            continue
        n = sum(1 for s in semestres if s["x0"] - 3 < barra["x0"])
        limite = max(semestres[n - 1]["x1"], barra["x1"]) + 2
        fin = min([r["x0"] - 1 for r in barras if abs(r["top"] - barra["top"]) < 3 and r["x0"] > barra["x0"] + 3] + [limite])
        piso = min([r["top"] - 1 for r in barras if r["top"] > barra["top"] + 3 and r["x0"] < fin and r["x1"] > barra["x0"]] + [1e9])
        propias = [p for p in palabras if barra["x0"] - 3 < p["x0"] < fin and barra["bottom"] - 1 < p["top"] < piso
                   and abs(p["size"] - tamano) < 1.3]
        lineas, anterior = [], barra["bottom"]
        for linea in _lineas(propias):
            if linea[0]["top"] - anterior > 1.7 * tamano:
                break
            lineas.append(" ".join(p["text"] for p in linea))
            anterior = linea[0]["top"]
        nombre = re.sub(r"(?<=[a-záéíóúñ])- (?=[a-záéíóúñ])", "", " ".join(lineas))
        if nombre and not nombre.endswith(":"):  # "Especialización en:" is the heading of a list of options
            ciclos[n].append(nombre)
    ciclos = _entera(ciclos)
    if ciclos:
        for n, texto in _practicas(chars, semestres).items():
            ciclos[n].append(texto)
    return ciclos


def _leer(url: str) -> dict[int, list[str]]:
    import pdfplumber

    documento = _bajar(url)
    if documento is None or documento.suffix != ".pdf":
        return {}
    with pdfplumber.open(documento) as pdf:
        pagina = pdf.pages[0]
        return malla(pagina.extract_words(x_tolerance=1.2, extra_attrs=["size"]), pagina.rects, pagina.chars)


def _pdf_de(url: str) -> list[str]:
    """The grid PDFs a career links, from its page and its "malla" page."""
    pagina = _bajar(url)
    texto = pagina.read_text(errors="ignore") if pagina else ""
    for otra in sorted(set(re.findall(re.escape(url.split("//", 1)[1]) + r"malla[a-z-]*/", texto))):
        hoja = _bajar("https://" + otra)
        texto += hoja.read_text(errors="ignore") if hoja else ""
    return list(dict.fromkeys(re.findall(r"https?://www\.udd\.cl/mallas/[^\"'<> ]+\.pdf", texto)))


def escribir(destino: Path) -> None:
    indice = _bajar(INDICE)
    urls = sorted(set(re.findall(r"https?://[a-z]+\.udd\.cl/carrera/[a-z0-9-]+/", indice.read_text(errors="ignore") if indice else "")))
    urls = [u for u in urls if "doble-" not in u]
    with ThreadPoolExecutor(4) as hilos:
        pdfs = list(hilos.map(_pdf_de, urls))
    tareas = []
    for url, suyos in zip(urls, pdfs):
        nombre = re.sub(r"-(concepcion|santiago)$", "", url.rstrip("/").rsplit("/", 1)[-1]).replace("-", " ")
        if len(suyos) == 1:
            tareas.append((MISMO_PROGRAMA.get(nombre, nombre), suyos[0]))
        else:
            print(f"{nombre}: {len(suyos)} PDF {suyos[:4]}")
    base: dict[str, list[tuple[str, str]]] = {}
    for renglon in planes._psql("select distinct programa, nivel from paises_programas where pais='CHL' and "
                                "codigo_institucion='45' and nivel in ('grado','pregrado') and not tiene_plan;").splitlines():
        if renglon:
            programa, nivel = renglon.split("\t")
            base.setdefault(clave(programa), []).append((programa, nivel))
    filas = []
    with ProcessPoolExecutor(4) as procesos:
        for (nombre, url), ciclos in zip(tareas, procesos.map(_leer, [u for _, u in tareas])):
            destinos = base.pop(clave(nombre), []) if ciclos else []
            print(f"{nombre[:58]:58} {len(ciclos):2} sem {sum(map(len, ciclos.values())):3} mat -> {len(destinos)} prog  {url[27:]}")
            filas += [["CHL", "45", programa, nivel, (n + 1) // 2, f"semestre {n}", m, url]
                      for programa, nivel in destinos for n, ms in sorted(ciclos.items()) for m in ms]
    print("sin plan: " + "; ".join(sorted(p for ps in base.values() for p, _ in ps)))
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
