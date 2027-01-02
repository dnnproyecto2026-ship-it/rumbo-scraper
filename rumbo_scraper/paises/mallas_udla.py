"""Plans of studies of Universidad de Las Américas (Chile, SIES 19), from the PDF each career's page links.

The grid has one column per "SEMESTRE n" and, at the left of every subject, a thin coloured bar as high as its text.

    python -m rumbo_scraper.paises.mallas_udla SALIDA.tsv

writes the rows `planes cargar` reads. Pages for people who already hold a degree ("continuidad", "prosecución") are other
plans and are left out. A grid is not taken if a semester is missing or a word of it belongs to no bar.

Some files keep subjects of an earlier version under the ones that are seen: of two bars in the same place the last one
drawn counts, and a grid with a bar that does not show on the drawn page is not taken.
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

INDICE = "https://admision.udla.cl/carreras/"
# In this order: the daytime plan is the one that stands for the career.
REGIMENES = ("diurno", "vespertino", "executive", "executive-online", "executive_online")
# The registry's name for the same career.
MISMO_PROGRAMA = {"educacion diferencial": "PEDAGOGIA EN EDUCACION DIFERENCIAL"}


def malla(palabras: list[dict], rects: list[dict]) -> dict[int, list[str]]:
    semestres = sorted((p["x0"], int(q["text"]), p["top"]) for p, q in zip(palabras, palabras[1:])
                       if p["text"].upper() == "SEMESTRE" and re.fullmatch(r"\d{1,2}", q["text"]))
    if len(semestres) < 4 or [n for _, n, _ in semestres] != list(range(1, len(semestres) + 1)):
        return {}
    arriba = semestres[0][2]
    derecha = semestres[-1][0] + 105
    barras: list[dict] = []
    tapadas: list[dict] = []
    for r in rects:
        if 2 < r["width"] < 5.5 and 18 < r["height"] < 60 and r["top"] > arriba:
            igual = next((b for b in barras if abs(b["x0"] - r["x0"]) < 6 and abs(b["top"] - r["top"]) < 12), None)
            if igual:
                barras.remove(igual)
                tapadas.append(r)
            barras.append(r)
    if not barras:
        return {}
    abajo = max(r["bottom"] for r in barras)
    zona = [p for p in palabras if arriba + 14 < p["top"] < abajo and p["x0"] < derecha]
    tamano = Counter(round(p["size"], 1) for p in zona).most_common(1)[0][0]
    # P, OL and SP, in smaller type, say if the subject is taught in person, online or both.
    zona = [p for p in zona if abs(p["size"] - tamano) < 1.1
            and not (p["text"] in ("P", "OL", "SP") and p["size"] < tamano - 0.5)]
    ciclos: dict[int, list[str]] = {n: [] for _, n, _ in semestres}
    usadas: set[int] = set()
    for barra in sorted(barras, key=lambda r: r["top"]):
        columna = max(((x, n) for x, n, _ in semestres if x < barra["x0"] + 25), default=None)
        if columna is None:
            return {}
        fin = next((x - 9 for x, _, _ in semestres if x > columna[0]), derecha)
        propias = [(i, p) for i, p in enumerate(zona) if barra["x1"] - 1 < p["x0"] < fin
                   and barra["top"] - 4 < (p["top"] + p["bottom"]) / 2 < barra["bottom"] + 4]
        if not propias:
            return {}
        usadas.update(i for i, _ in propias)
        texto = [p for _, p in propias]
        if any(barra is t for t in tapadas):
            texto = _ultimo(texto)
        ciclos[columna[1]].append(" ".join(p["text"] for linea in _lineas(texto) for p in linea))
    return _entera(ciclos) if len(usadas) == len(zona) else {}


def _ultimo(palabras: list[dict]) -> list[dict]:
    """The last text drawn, from words in the order of the file: a new text starts where the reading goes back."""
    inicio = 0
    for i, (antes, p) in enumerate(zip(palabras, palabras[1:]), 1):
        if p["top"] < antes["top"] - 2 or (abs(p["top"] - antes["top"]) <= 2 and p["x0"] <= antes["x0"]):
            inicio = i
    return palabras[inicio:]


def _se_ven(pagina, rects: list[dict]) -> bool:
    """Whether every bar of the grid shows on the drawn page."""
    imagen = pagina.to_image(resolution=72).original.convert("RGB")
    for r in rects:
        if 2 < r["width"] < 5.5 and 18 < r["height"] < 60:
            x, y = int((r["x0"] + r["x1"]) / 2), int((r["top"] + r["bottom"]) / 2)
            if min(imagen.getpixel((x, y))) > 235:
                return False
    return True


def pdf_de(nombre: str, enlaces: list[str]) -> str | None:
    """The career's own brochure: a page also links those of similar careers and of its "continuidad de estudios"."""
    for x in enlaces:
        archivo = x.rsplit("/", 1)[-1]
        if re.search(r"UDLA-20\d\d", archivo) and "Continuidad" not in archivo \
                and set(clave(nombre).split()) <= set(clave(archivo.replace("-", " ")).split()):
            return x
    return None


def _leer(url: str) -> dict[int, list[str]]:
    import pdfplumber

    documento = _bajar(url)
    if documento is None or documento.suffix != ".pdf":
        return {}
    with pdfplumber.open(documento) as pdf:
        for pagina in pdf.pages:
            ciclos = malla(pagina.extract_words(x_tolerance=1.5, extra_attrs=["size"], use_text_flow=True),
                           pagina.rects)
            if ciclos:
                if not _se_ven(pagina, pagina.rects):
                    print(f"{url[45:]}: barras que no se ven")
                    return {}
                return ciclos
    return {}


def escribir(destino: Path) -> None:
    indice = _bajar(INDICE)
    paginas = sorted((REGIMENES.index(r), n, f"https://admision.udla.cl/carreras/{r}/{n}/") for r, n in set(re.findall(
        r"https://admision\.udla\.cl/carreras/([a-z_-]+)/([a-z0-9-]+)/", indice.read_text(errors="ignore") if indice else ""))
        if r in REGIMENES and not re.search("continuidad|prosecucion", n))
    with ThreadPoolExecutor(4) as hilos:
        htmls = list(hilos.map(lambda p: _bajar(p[2]), paginas))
    tareas = []
    for (_, nombre, url), pagina in zip(paginas, htmls):
        nombre = re.sub(r"-online$", "", nombre).replace("-", " ")
        suyo = pdf_de(nombre, re.findall(r"https://admision\.udla\.cl/wp-content/uploads/[^\"'<> ]+\.pdf",
                                         pagina.read_text(errors="ignore") if pagina else ""))
        if suyo:
            tareas.append((MISMO_PROGRAMA.get(nombre, nombre), suyo))
        else:
            print(f"{url[34:]}: sin PDF propio")
    base: dict[str, list[tuple[str, str]]] = {}
    for renglon in planes._psql("select distinct programa, nivel from paises_programas where pais='CHL' and "
                                "codigo_institucion='19' and nivel in ('grado','pregrado','tecnicatura') and not tiene_plan;").splitlines():
        if renglon:
            programa, nivel = renglon.split("\t")
            base.setdefault(clave(programa), []).append((programa, nivel))
    filas = []
    with ProcessPoolExecutor(4) as procesos:
        for (nombre, url), ciclos in zip(tareas, procesos.map(_leer, [u for _, u in tareas])):
            destinos = base.pop(clave(nombre), []) if ciclos else []
            print(f"{nombre[:60]:60} {len(ciclos):2} sem {sum(map(len, ciclos.values())):3} mat -> {len(destinos)} prog"
                  + ("" if ciclos else f"  {url[45:]}"))
            filas += [["CHL", "19", programa, nivel, (n + 1) // 2, f"semestre {n}", m, url]
                      for programa, nivel in destinos for n, ms in sorted(ciclos.items()) for m in ms]
    print("sin plan: " + "; ".join(sorted(p for ps in base.values() for p, _ in ps)))
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
