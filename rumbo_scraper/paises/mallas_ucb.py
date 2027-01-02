"""Grids of the Universidad Católica Boliviana, La Paz (lpz.ucb.edu.bo): a one-page PDF per career and year.

    python -m rumbo_scraper.paises.mallas_ucb SALIDA.tsv

Each campus has a grid of its own and the registry one programme for all, so the rows carry `sede` = La Paz. Every subject is a
filled box ("DER-112/ UVE 5", the name, "Req: ..."); the blue cells on the left are the semesters. A grid is taken only if every
name is in a box, every box has a name and a semester, and the boxes are as many as the grid itself says a student must pass.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar

SITIO = "https://lpz.ucb.edu.bo"
CODIGO = "universidad-catolica-boliviana-san-pablo"
SEDE = "La Paz"
# The page's address -> the career as the registry names it, where that campus has it.
CARRERAS = {
    "administracion-de-empresas": "Administración de Empresas", "arquitectura": "Arquitectura",
    "ciencias-politicas": "Ciencias Políticas", "comunicacion-social": "Comunicación Social",
    "contaduria-publica": "Contaduría Pública", "derecho": "Derecho",
    "diseno-grafico": "Diseño Gráfico y Comunicación Visual", "economia": "Economía",
    "ingenieria-ambiental": "Ingeniería Ambiental", "ingenieria-biomedica": "Ingeniería Biomédica",
    "ingenieria-civil": "Ingeniería Civil", "ingenieria-comercial": "Ingeniería Comercial",
    "ingenieria-de-sistemas": "Ingeniería de Sistemas", "ingenieria-industrial": "Ingeniería Industrial",
    "ingenieria-mecatronica": "Ingeniería Mecatrónica", "ingenieria-quimica": "Ingeniería Química",
    "ingenieria-telecomunicaciones": "Ingeniería de Telecomunicaciones", "psicologia": "Psicología",
    "psicopedagogia": "Psicopedagogía",
}


def declaradas(texto: str) -> set[int]:
    """How many subjects the grid says a student must pass: "47 asignaturas obligatorias • 2 asignaturas libres • 3 asignaturas de
    Formación Humano Cristiana • Aprobar ...". Some grids count all of them as obligatorias, so that number alone is good too."""
    lista = re.search(r"graduarse,? el estudiante debe acreditar(.*?)Aprobar", " ".join(texto.split()), re.I)
    partes = [int(n) for n in re.findall(r"(\d+) (?:asignaturas?|talleres de grado)\b", lista.group(1), re.I)] if lista else []
    return {sum(partes), partes[0]} if partes else set()


def armar(palabras: list[dict], cajas: list[tuple], celdas: list[tuple]) -> dict[int, list[str]]:
    """{semester: names} from the words, the subject boxes and the semester cells, both (x0, top, x1, bottom); {} if unsure."""
    def dentro(p: dict, c: tuple) -> bool:
        return c[0] < (p["x0"] + p["x1"]) / 2 < c[2] and c[1] < (p["top"] + p["bottom"]) / 2 < c[3]

    semestres = {}
    for c in celdas:
        n = [p["text"] for p in palabras if dentro(p, c) and re.fullmatch(r"\d{1,2}", p["text"])]
        if len(n) == 1:
            semestres[int(n[0])] = c
    if len(semestres) < 6 or sorted(semestres) != list(range(1, len(semestres) + 1)):
        return {}
    derecha = max(c[2] for c in semestres.values())
    techo, piso = semestres[1][1], semestres[len(semestres)][3]
    letras = [p for p in palabras if "Semibold" in p["fontname"] and p["x0"] > derecha and techo - 2 < p["top"] < piso]
    if any(sum(dentro(p, c) for c in cajas) != 1 for p in letras):
        return {}
    ciclos: dict[int, list[str]] = {n: [] for n in semestres}
    for c in sorted(cajas, key=lambda c: (c[1], c[0])):
        if not any(dentro(p, c) for p in palabras):
            continue  # an empty box of the drawing
        nombre = " ".join(p["text"] for p in sorted((p for p in letras if dentro(p, c)), key=lambda p: (round(p["top"]), p["x0"])))
        nombre = re.sub(r"\s*▪?\s*Req:.*$", "", nombre)  # a requisite typed in bold too
        if re.search(r"[A-Z]{3}-\s?\d{3}|▪|UVE", nombre):
            return {}
        medio = (c[1] + c[3]) / 2
        propio = [n for n, s in semestres.items() if s[1] - 1 < medio < s[3] + 1]
        if not re.search(r"[A-Za-zÁ-ú]{3}", nombre) or len(propio) != 1:
            return {}
        ciclos[propio[0]].append(nombre)
    return ciclos if all(ciclos.values()) else {}


def malla(ruta: Path) -> tuple[dict[int, list[str]], set[int]]:
    """(the grid, the numbers of subjects it may be declaring)."""
    pagina = pdfplumber.open(ruta).pages[0]
    palabras = pagina.extract_words(x_tolerance=1.5, y_tolerance=2, extra_attrs=["size", "fontname"])
    cajas, celdas = set(), set()
    for r in pagina.rects + pagina.curves:
        color = r["non_stroking_color"]
        if not r["fill"] or not isinstance(color, (tuple, list)) or len(color) != 4:
            continue
        zona = tuple(round(r[k]) for k in ("x0", "top", "x1", "bottom"))
        c, m, y, k = color
        if c > 0.4 and m == 0 and 0 < y < 0.15 and k == 0 and r["width"] < 25:
            celdas.add(zona)
        elif c < 0.2 and m == 0 and y < 0.4 and 0 < k < 0.1 and r["width"] > 45 and r["height"] > 20:
            cajas.add(zona)
    # In the order in which the page was written: the box with the total has a second column beside it.
    return armar(palabras, sorted(cajas), sorted(celdas)), declaradas("".join(c["text"] for c in pagina.chars))


def ultima(pagina: str) -> str | None:
    """The newest "Malla Curricular 20XX" that a career's page links."""
    enlaces = re.findall(r'<a\b[^>]*href="([^"]+\.pdf)"[^>]*>(.*?)</a>', pagina, flags=re.S | re.I)
    mallas = [(m.group(1), url) for url, texto in enlaces
              if (m := re.search(r"malla curricular\s+(20\d\d)", re.sub(r"<[^>]+>", " ", texto), re.I))]
    return max(mallas)[1] if mallas else None


def escribir(destino: Path) -> None:
    filas = []
    for pagina, programa in CARRERAS.items():
        url = ultima(_bajar(f"{SITIO}/pregrado/{pagina}/").read_text(encoding="utf-8", errors="ignore"))
        if not url or not url.startswith(f"{SITIO}/"):
            print(f"{programa:40} sin malla en su página")
            continue
        ciclos, total = malla(_bajar(url))
        n = sum(map(len, ciclos.values()))
        bien = n in total
        print(f"{programa:40} {len(ciclos):2} semestres {n:3} materias, declara {sorted(total)} {'' if bien else '-> afuera'} {url.rsplit('/', 1)[-1]}")
        if bien:
            filas += [["BOL", CODIGO, programa, "grado", (s + 1) // 2, f"semestre {s}", m, url, "", SEDE]
                      for s, ms in sorted(ciclos.items()) for m in ms]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow((*planes.COLUMNAS, "modalidad", "sede"))
        w.writerows(filas)
    print(f"{len(filas)} filas en {destino.name}")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
