"""Plans of studies of Universidad San Sebastián and Universidad Autónoma de Chile, from the grid PDF each career's page links.

    python -m rumbo_scraper.paises.mallas_chile_pdf SALIDA.tsv

writes the rows `planes cargar` reads. San Sebastián draws no box in every cell: a subject is the lines of a column with
no gap between them. Autónoma draws a box per subject. A grid with a word that falls in no semester, or with a semester
without subjects, is not taken, nor a career with several grids.
"""
from __future__ import annotations

import csv
import html
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar, _entera
from rumbo_scraper.paises.mallas_web import clave
from rumbo_scraper.paises.wiener import _lineas

USS, AUTONOMA = "39", "31"
MISMO_PROGRAMA = {  # as the site names the career → as the official registry does
    "pedagogia en historia geografia y cs sociales": "PEDAGOGIA EN HISTORIA, GEOGRAFIA Y CIENCIAS SOCIALES",
}


def _nombre(palabras: list[dict]) -> str:
    lineas = [" ".join(p["text"] for p in linea) for linea in _lineas(palabras)]
    nombre = re.sub(r"(?<=[a-záéíóúñ])- (?=[a-záéíóúñ])", "", " ".join(lineas))
    nombre = re.sub(r"^★ ?(HITO )?", "", nombre)  # the mark of a subject that closes a stage
    nombre = re.sub(r"( Ev Ciclo)?( Bimestral)?$", "", nombre)  # Autónoma's marks of how a subject is taught, not its name
    return re.sub(r"(?<=[a-záéíóúñ]{2})(?=(?:I{1,3}|IV|V)$)", " ", nombre)


def _legible(ciclos: dict[int, list[str]]) -> bool:
    """Neither letters read one by one ("U n i d a d") nor words run together."""
    nombres = [m for ms in ciclos.values() for m in ms]
    return not any(re.search(r"(?:\b\w{1,2} ){4}", m) or max(map(len, re.split(r"[\s/-]", m))) > 20 for m in nombres)


def _palabras_de_poppler(documento: Path, pagina: int) -> list[dict]:
    """The page's words as pdftotext joins them: it does it well where the letters are spaced. Vertical labels are left out."""
    salida = subprocess.run(["pdftotext", "-bbox", "-f", str(pagina), "-l", str(pagina), str(documento), "-"],
                            capture_output=True, text=True, timeout=60).stdout
    palabras = []
    for x0, top, x1, bottom, texto in re.findall(
            r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', salida):
        p = {"text": html.unescape(texto), "x0": float(x0), "x1": float(x1), "top": float(top), "bottom": float(bottom)}
        p["size"] = p["bottom"] - p["top"]
        if p["text"] != "HITO" and (re.fullmatch(r"..?|[IVXl]+", p["text"]) or p["size"] < 2 * (p["x1"] - p["x0"])):
            palabras.append(p)
    return palabras


def malla_uss(palabras: list[dict]) -> dict[int, list[str]]:
    titulos = [p for p in palabras if p["text"] == "Semestre"]
    if len(titulos) < 4:
        return {}
    arriba = max(p["bottom"] for p in titulos)
    numeros = sorted(((p["x0"] + p["x1"]) / 2, int(p["text"])) for p in palabras
                     if re.fullmatch(r"\d{1,2}", p["text"]) and arriba - 25 < p["top"] < arriba)
    if [n for _, n in numeros] != list(range(1, len(titulos) + 1)):
        return {}
    pies = [p["top"] for p, q in zip(palabras, palabras[1:]) if p["top"] > arriba
            and f'{p["text"]} {q["text"].strip(":")}' in {"GRADO ACADÉMICO", "TÍTULO PROFESIONAL", "BACHILLER EN"}]
    if not pies:
        return {}
    cuerpo = [p for p in palabras if arriba < p["top"] < min(pies) - 2]
    comun = Counter(round(p["size"], 1) for p in cuerpo if len(p["text"]) > 2).most_common(1)[0][0]
    centros = [x for x, _ in numeros]
    borde = centros[0] - (centros[1] - centros[0]) / 2 - 4
    columnas: dict[int, list[dict]] = {n: [] for _, n in numeros}
    for p in cuerpo:
        medio = (p["x0"] + p["x1"]) / 2
        if medio < borde or len(p["text"]) <= 2 and p["size"] < comun - 0.8:  # the row's name, or a letter of a vertical label
            continue
        if abs(p["size"] - comun) > 0.8:
            return {}
        columnas[min(numeros, key=lambda c: abs(c[0] - medio))[1]].append(p)
    ciclos: dict[int, list[str]] = {}
    for n, propias in columnas.items():
        grupos: list[list[dict]] = []
        for linea in _lineas(propias):
            if grupos and min(p["top"] for p in linea) - max(p["top"] for p in grupos[-1]) < comun * 1.75:
                grupos[-1] += linea
            else:
                grupos.append(list(linea))
        ciclos[n] = [_nombre(g) for g in grupos]
    return _entera(ciclos)


def malla_autonoma(palabras: list[dict], figuras: list[dict]) -> dict[int, list[str]]:
    # "TE", "PC"…: the marks of the generic competences a subject works on.
    palabras = [p for p in palabras if not (re.fullmatch(r"[A-Z]{2}", p["text"]) and p["size"] < 5)]
    mayor = max((p["size"] for p in palabras if re.fullmatch(r"\d{1,2}", p["text"]) and p["top"] < 200), default=0)
    numeros = sorted(((p["x0"] + p["x1"]) / 2, int(p["text"]), p["bottom"]) for p in palabras
                     if re.fullmatch(r"\d{1,2}", p["text"]) and p["top"] < 200 and p["size"] > mayor - 0.5)
    if len(numeros) < 4 or [n for _, n, _ in numeros] != list(range(1, len(numeros) + 1)):
        return {}
    arriba = max(b for _, _, b in numeros)
    paso = numeros[1][0] - numeros[0][0]
    izquierda = numeros[0][0] - paso / 2 - 4
    cajas = [f for f in figuras if f["top"] > arriba - 2 and 18 < f["height"] < 80 and paso * 0.6 < f["width"] < paso * 2.2
             and f["x0"] > izquierda]
    if not cajas:
        return {}
    izquierda = min(f["x0"] for f in cajas) - 1
    # The legend at the foot can be at the height of the last row of boxes.
    abajo = min([max(f["bottom"] for f in cajas)] + [
        p["top"] - 2 for p, q in zip(palabras, palabras[1:]) if p["top"] > arriba
        and (p["text"], q["text"]) in {("línea", "formativa"), ("Línea", "Sello"), ("*", "La")} or p["text"] == "GENÉRICAS"])
    grupos: dict[tuple[int, int], tuple[dict, list[dict]]] = {}
    for p in palabras:
        x, y = (p["x0"] + p["x1"]) / 2, (p["top"] + p["bottom"]) / 2
        if not arriba < y < abajo or x < izquierda:
            continue
        dentro = [f for f in cajas if f["x0"] - 1 < x < f["x1"] + 1 and f["top"] - 1 < y < f["bottom"] + 1]
        if not dentro:
            return {}
        caja = min(dentro, key=lambda f: f["width"] * f["height"])
        clave_caja = (round((caja["x0"] + caja["x1"]) / 6), round((caja["top"] + caja["bottom"]) / 6))
        grupos.setdefault(clave_caja, (caja, []))[1].append(p)
    ciclos: dict[int, list[str]] = {n: [] for _, n, _ in numeros}
    cubiertos: set[int] = set()  # the second semester of a subject of a whole year
    for caja, propias in sorted(grupos.values(), key=lambda g: g[0]["top"]):
        medio = (caja["x0"] + caja["x1"]) / 2
        if caja["width"] < paso * 1.2:
            n = min(numeros, key=lambda c: abs(c[0] - medio))[1]
        else:
            n = min(numeros, key=lambda c: abs(c[0] - (medio - paso / 2)))[1]
            cubiertos.add(n + 1)
        ciclos[n].append(_nombre(propias))
    if any(not ms and n not in cubiertos for n, ms in ciclos.items()):
        return {}
    return {n: ms for n, ms in ciclos.items() if ms}


def _leer(tarea: tuple[str, str]) -> dict[int, list[str]]:
    import pdfplumber

    codigo, url = tarea
    documento = _bajar(url)
    if documento is None or documento.suffix != ".pdf":
        return {}
    halladas: list[dict[int, list[str]]] = []
    con_malla = 0
    with pdfplumber.open(documento) as pdf:
        for pagina in pdf.pages:
            palabras = pagina.extract_words(x_tolerance=1.5, extra_attrs=["size"])
            con_malla += sum(p["text"] == "Semestre" for p in palabras) > 3
            ciclos = malla_uss(palabras) if codigo == USS else malla_autonoma(palabras, pagina.rects + pagina.curves)
            if ciclos and not _legible(ciclos) and codigo == USS:
                ciclos = malla_uss(_palabras_de_poppler(documento, pagina.page_number))
            if ciclos and not _legible(ciclos):
                return {}
            if ciclos and ciclos not in halladas:
                halladas.append(ciclos)
    return halladas[0] if len(halladas) == 1 and con_malla < 2 else {}  # several: one per mención


def _paginas() -> list[tuple[str, str]]:
    def texto(url: str) -> str:
        p = _bajar(url)
        return p.read_text(errors="ignore") if p else ""

    uss = set(re.findall(r'"(https://admision\.uss\.cl/carreras/[a-z0-9-]+)"', texto("https://admision.uss.cl/carreras-uss")))
    # The evening careers have a shorter plan of their own, and the registry does not tell them apart.
    autonoma = {u for u in re.findall(r"https://admision\.uautonoma\.cl/carreras/[a-z0-9-]+/",
                                      texto("https://admision.uautonoma.cl/carreras/diurnas/")) if not re.search("diurnas|vespertin", u)}
    tareas = [(USS, u) for u in sorted(uss)] + [(AUTONOMA, u) for u in sorted(autonoma)]
    with ThreadPoolExecutor(4) as hilos:
        return [(c, u, p) for (c, u), p in zip(tareas, hilos.map(lambda t: texto(t[1]), tareas))]


def escribir(destino: Path) -> None:
    tareas = []
    for codigo, url, pagina in _paginas():
        nombre = url.rstrip("/").rsplit("/", 1)[-1].replace("-", " ")
        pdfs = sorted({p for p in re.findall(r"https://(?:cdn\.uss\.cl/mallas|admision\.uautonoma\.cl/+content/uploads)/[^\"' <>]+\.pdf", pagina)
                       if re.search("(?i)malla", p)})
        if len(pdfs) == 1:
            tareas.append((codigo, nombre, pdfs[0]))
        else:
            print(f"{codigo} {nombre}: {len(pdfs)} mallas")
    base: dict[tuple[str, str], list[tuple[str, str, float]]] = {}
    for renglon in planes._psql("select codigo_institucion, programa, nivel, coalesce(max(duracion_anios), 0) from paises_programas "
                                f"where pais='CHL' and codigo_institucion in ('{USS}','{AUTONOMA}') and nivel in ('grado','tecnicatura','pregrado') "
                                "and not tiene_plan group by 1, 2, 3;").splitlines():
        if renglon:
            codigo, programa, nivel, anios = renglon.split("\t")
            base.setdefault((codigo, clave(programa)), []).append((programa, nivel, float(anios)))
    filas = []
    with ProcessPoolExecutor(4) as procesos:
        for (codigo, nombre, url), ciclos in zip(tareas, procesos.map(_leer, [(c, u) for c, _, u in tareas])):
            largo = max(ciclos, default=0) / 2
            destinos = base.pop((codigo, clave(MISMO_PROGRAMA.get(nombre, nombre))), []) if ciclos else []
            for programa, _, anios in destinos:
                if anios and abs(anios - largo) > 1:
                    print(f"{programa}: la malla es de {largo:.1f} años y el registro dice {anios:.1f}")
            destinos = [(p, n) for p, n, anios in destinos if not anios or abs(anios - largo) <= 1]
            print(f"{codigo} {nombre[:52]:52} {len(ciclos):2} sem {sum(map(len, ciclos.values())):3} mat -> {len(destinos)} prog")
            filas += [["CHL", codigo, programa, nivel, (n + 1) // 2, f"semestre {n}", m, url]
                      for programa, nivel in destinos for n, ms in sorted(ciclos.items()) for m in ms]
    print("sin plan: " + "; ".join(sorted(f"{c} {p}" for (c, _), ps in base.items() for p, _, _ in ps)))
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
