"""Plans of studies of UPSA (Bolivia), from the brochure PDF each career's page links: a column per semester, a box per subject.

    python -m rumbo_scraper.paises.mallas_upsa SALIDA.tsv

writes the rows `planes cargar` reads. A grid with a word outside its boxes, or a semester without boxes, is not taken.
"""
from __future__ import annotations

import csv
import re
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar, _entera
from rumbo_scraper.paises.mallas_web import clave
from rumbo_scraper.paises.wiener import _lineas

INDICE = "https://www.upsa.edu.bo/carreras/"
CODIGO = "universidad-privada-de-santa-cruz-de-la-sierra"
MISMO_PROGRAMA = {"ingenieria informatica y administrativa": "Ingeniería Informática Administrativa"}


def malla(palabras: list[dict], figuras: list[dict]) -> dict[int, list[str]]:
    # The note by the QR code can fall beside the last row of boxes.
    palabras = [p for p in palabras if p["text"] not in ("ESCANEÁ", "PARA", "MÁS", "INFORMACIÓN")]
    titulos = [p for p in palabras if p["text"].upper() == "SEMESTRE"]
    if len(titulos) < 4:
        return {}
    arriba = max(p["bottom"] for p in titulos)
    numeros = sorted((p["x0"], int(p["text"])) for p in palabras
                     if re.fullmatch(r"\d{1,2}", p["text"]) and arriba - 6 < p["top"] < arriba + 16)
    if [n for _, n in numeros] != list(range(1, len(titulos) + 1)):
        return {}
    cajas = {(round(f["x0"]), round(f["top"])): f for f in figuras
             if 35 < f["width"] < 90 and 25 < f["height"] < 70 and f["top"] > arriba + 8}
    if not cajas:
        return {}
    ciclos: dict[int, list[str]] = {n: [] for _, n in numeros}
    usadas = 0
    for caja in sorted(cajas.values(), key=lambda f: f["top"]):
        n = next((n for x, n in numeros if caja["x0"] < x < caja["x1"]), None)
        propias = [p for p in palabras if caja["x0"] - 2 < (p["x0"] + p["x1"]) / 2 < caja["x1"] + 2
                   and caja["top"] < (p["top"] + p["bottom"]) / 2 < caja["bottom"]]
        if n is None or not propias:
            return {}
        usadas += len(propias)
        ciclos[n].append(" ".join(p["text"] for linea in _lineas(propias) for p in linea))
    abajo, izquierda, derecha = (max(f["bottom"] for f in cajas.values()), min(f["x0"] for f in cajas.values()),
                                 max(f["x1"] for f in cajas.values()))
    todas = [p for p in palabras if min(f["top"] for f in cajas.values()) < (p["top"] + p["bottom"]) / 2 < abajo
             and izquierda < (p["x0"] + p["x1"]) / 2 < derecha]
    return _entera(ciclos) if usadas == len(todas) else {}


def _leer(url: str) -> dict[int, list[str]]:
    import pdfplumber

    documento = _bajar(url)
    if documento is None or documento.suffix != ".pdf":
        return {}
    with pdfplumber.open(documento) as pdf:
        for pagina in pdf.pages:
            ciclos = malla(pagina.extract_words(x_tolerance=1.5), pagina.rects + pagina.curves)
            if ciclos:
                return ciclos
    return {}


def escribir(destino: Path) -> None:
    indice = _bajar(INDICE)
    urls = sorted(set(re.findall(r"https://www\.upsa\.edu\.bo/(?:carreras|facultades/[a-z0-9-]+)/[a-z0-9-]+/(?=[\"'])",
                                 indice.read_text(errors="ignore") if indice else "")) - {INDICE + "feed/"})
    with ThreadPoolExecutor(3) as hilos:
        paginas = list(hilos.map(_bajar, urls))
    tareas = []
    for url, pagina in zip(urls, paginas):
        nombre = url.rstrip("/").rsplit("/", 1)[-1].replace("-", " ")
        pdfs = [x for x in dict.fromkeys(re.findall(r"https://www\.upsa\.edu\.bo/wp-content/uploads/[^\"'<> ]+\.pdf",
                                                    pagina.read_text(errors="ignore") if pagina else ""))
                if re.search(r"/[A-Z]{2,5}[_-][^/]*20\d\d[^/]*\.pdf$", x)]
        if len(pdfs) == 1:
            tareas.append((nombre, pdfs[0]))
        else:
            print(f"{nombre}: {len(pdfs)} PDF {pdfs[:3]}")
    base: dict[str, list[tuple[str, str]]] = {}
    for renglon in planes._psql(f"select distinct programa, nivel from paises_programas where pais='BOL' and codigo_institucion='{CODIGO}'"
                                " and nivel='grado' and not tiene_plan;").splitlines():
        if renglon:
            programa, nivel = renglon.split("\t")
            base.setdefault(clave(programa), []).append((programa, nivel))
    iguales = {clave(k): v for k, v in MISMO_PROGRAMA.items()}
    filas = []
    with ProcessPoolExecutor(4) as procesos:
        for (nombre, url), ciclos in zip(tareas, procesos.map(_leer, [u for _, u in tareas])):
            destinos = base.pop(clave(iguales.get(clave(nombre), nombre)), []) if ciclos else []
            print(f"{nombre[:50]:50} {len(ciclos):2} sem {sum(map(len, ciclos.values())):3} mat -> {len(destinos)} prog  {url[45:]}")
            filas += [["BOL", CODIGO, programa, nivel, (n + 1) // 2, f"semestre {n}", m, url]
                      for programa, nivel in destinos for n, ms in sorted(ciclos.items()) for m in ms]
    print("sin plan: " + "; ".join(sorted(p for ps in base.values() for p, _ in ps)))
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
