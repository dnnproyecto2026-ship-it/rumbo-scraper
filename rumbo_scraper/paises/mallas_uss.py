"""Plans of studies of Universidad Señor de Sipán (USS, Peru, SUNEDU 72), from its transparency page.

https://www.uss.edu.pe/transparencia/mallas-curriculares links one PDF per program and modality ("P05 Contabilidad"), kept
in uss-storage-public.sfo3.digitaloceanspaces.com, the store the university's own page links. Each PDF is one drawn page:
a box per course, under a column "I CICLO", "II CICLO"... (undergraduate) or beside a row "I", "II"... under "Semestres"
(master's). A course's words are the words inside its box; a word that two boxes overlap goes to the nearest one. The
legend (General, De especialidad, Específico) and the elective slots ("ELECTIVO I") are not courses and are left out.

    python -m rumbo_scraper.paises.mallas_uss SALIDA.tsv

writes the rows `planes cargar` reads. A program the page lists more than once (presencial, semipresencial, a distancia)
takes the first PDF the page lists for it. Names are written as the app writes them (acentos.con_acentos).
"""
from __future__ import annotations

import csv
import html
import re
import sys
from pathlib import Path

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_web import clave

INDICE = "https://www.uss.edu.pe/transparencia/mallas-curriculares"
PAIS, CODIGO = "PER", "72"
# Words con_acentos cannot know: a proper name, an acronym, and a word the PDF breaks over two lines without a hyphen.
PROPIAS = ((re.compile(r"\bsipán\b"), "Sipán"), (re.compile(r"\bia\b"), "IA"), (re.compile(r"\bOtorrinolaringo logía\b"), "Otorrinolaringología"))
ROMANOS = {r: i for i, r in enumerate("I II III IV V VI VII VIII IX X XI XII XIII XIV".split(), 1)}
NO_CURSO = re.compile(r"(GENERAL(ES)?|(DE )?ESPECIALIDAD|ESPEC[IÍ]FICOS?|ELECTIVOS?( [IVX]+| \d+)?|CURSOS|SEMESTRES|[IVX]+|"
                      r"MALLA CURRICULAR( VERSI[OÓ]N [\d.]+)?|VERSI[OÓ]N [\d.]+)$")


def enlaces(indice: str) -> list[tuple[str, str, str]]:
    """(nivel, program as the page names it, url) of each PDF, in the order of the page."""
    salida = []
    for m in re.finditer(r'<a[^>]+href="(https://uss-storage-public\.sfo3\.digitaloceanspaces\.com/[^"]+/'
                         r'(pregrado|posgrado)/[^"]+\.pdf)"[^>]*>(.*?)</a>', indice, re.S):
        texto = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(3))).split())
        texto = re.sub(r"^P\d+\s*-?\s*|\s*PDF\s*·.*$", "", texto)
        salida.append(("grado" if m.group(2) == "pregrado" else "maestria", texto, m.group(1)))
    return salida


def _cajas(pagina) -> list[tuple[dict, str]]:
    """(bounds, words in reading order) of each block of text: words on one line a few points apart, or on the next line
    and overlapping it, are one block. The drawn boxes are not used: some overlap and cut a name in two."""
    palabras = pagina.extract_words()
    padre = list(range(len(palabras)))

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i

    for i, p in enumerate(palabras):
        for j in range(i + 1, len(palabras)):
            q = palabras[j]
            alto = min(p["bottom"] - p["top"], q["bottom"] - q["top"])
            misma_linea = abs(p["top"] - q["top"]) < alto / 2 and min(abs(q["x0"] - p["x1"]), abs(p["x0"] - q["x1"])) < alto
            seguida = (-alto / 2 < max(q["top"] - p["bottom"], p["top"] - q["bottom"]) < alto * 0.6
                       and min(p["x1"], q["x1"]) > max(p["x0"], q["x0"]))
            if misma_linea or seguida:
                padre[raiz(j)] = raiz(i)
    grupos: dict[int, list[dict]] = {}
    for i, p in enumerate(palabras):
        grupos.setdefault(raiz(i), []).append(p)
    salida = []
    for ps in grupos.values():
        ps.sort(key=lambda p: (round(p["top"] / 4), p["x0"]))
        caja = {"x0": min(p["x0"] for p in ps), "x1": max(p["x1"] for p in ps),
                "top": min(p["top"] for p in ps), "bottom": max(p["bottom"] for p in ps)}
        caja["width"], caja["height"] = caja["x1"] - caja["x0"], caja["bottom"] - caja["top"]
        salida.append((caja, " ".join(p["text"] for p in ps)))
    return salida


def _paso(posiciones: list[float]) -> float:
    """The smallest distance between two cycles' columns (or rows)."""
    orden = sorted(posiciones)
    return min((b - a for a, b in zip(orden, orden[1:])), default=200)


def malla(ruta: Path) -> list[tuple[int, str]] | None:
    """(cycle or semester, course) of the plan; None when the page has no cycles 1, 2, 3... each with courses."""
    with pdfplumber.open(ruta) as pdf:
        if len(pdf.pages) != 1:
            return None
        pagina = pdf.pages[0]
        palabras = pagina.extract_words()
        columnas = [((p["x0"] + q["x1"]) / 2, ROMANOS[p["text"]], q["bottom"]) for p, q in zip(palabras, palabras[1:])
                    if p["text"] in ROMANOS and q["text"] == "CICLO"]
        filas = []
        if not columnas:
            # Master's: the semesters are the roman numerals of the left margin.
            filas = [((p["top"] + p["bottom"]) / 2, ROMANOS[p["text"]]) for p in palabras
                     if p["text"] in ROMANOS and p["x1"] < pagina.width * 0.2]
        cursos, vistos = [], set()
        for caja, texto in sorted(_cajas(pagina), key=lambda c: (c[0]["top"], c[0]["x0"])):
            if NO_CURSO.fullmatch(texto.upper()):
                continue
            if columnas:
                x, ciclo, fondo = min(columnas, key=lambda c: abs(c[0] - (caja["x0"] + caja["x1"]) / 2))
                if caja["top"] < fondo or abs(x - (caja["x0"] + caja["x1"]) / 2) > _paso([c[0] for c in columnas]) / 2:
                    continue
            elif filas:
                y, ciclo = min(filas, key=lambda f: abs(f[0] - (caja["top"] + caja["bottom"]) / 2))
                if abs(y - (caja["top"] + caja["bottom"]) / 2) > _paso([f[0] for f in filas]) / 2:
                    continue
            else:
                return None
            if (ciclo, texto) not in vistos:
                vistos.add((ciclo, texto))
                cursos.append((ciclo, texto))
    ciclos = sorted({c for c, _ in cursos})
    if not ciclos or ciclos != list(range(1, len(ciclos) + 1)):
        return None
    return sorted(cursos, key=lambda c: c[0])


def main(salida: Path) -> None:
    indice = planes.descargar(INDICE).read_text(errors="ignore")
    hecho = planes._psql(f"select nivel || '|' || programa from paises_programas where pais = '{PAIS}' "
                         f"and codigo_institucion = '{CODIGO}' and not tiene_plan;")
    programas = {}
    for linea in filter(None, hecho.splitlines()):
        nivel, programa = linea.split("|", 1)
        programas[(nivel, clave(re.sub(r"^Maestría en ", "", programa)))] = programa
    tomados: dict[str, str] = {}
    for nivel, nombre, url in enlaces(indice):
        if nivel != "grado":
            continue  # each master's PDF draws its grid its own way: not read yet
        programa = programas.get((nivel, clave(re.sub(r"^Maestría en |^M\. ", "", nombre))))
        if not programa:
            print(f"  sin programa en la base: {nivel} {nombre}", file=sys.stderr)
        elif programa not in tomados:
            tomados[programa] = (nivel, url)
    filas = []
    for programa, (nivel, url) in sorted(tomados.items()):
        cursos = malla(planes.descargar(url))
        if not cursos:
            print(f"  {programa}: la malla no se lee por ciclos, no se toma", file=sys.stderr)
            continue
        periodo = "ciclo" if nivel == "grado" else "semestre"
        vistos = set()
        for ciclo, curso in cursos:
            nombre = con_acentos(curso) if curso == curso.upper() else curso
            for patron, forma in PROPIAS:
                nombre = patron.sub(forma, nombre)
            if nombre not in vistos:
                vistos.add(nombre)
                filas.append([PAIS, CODIGO, programa, nivel, (ciclo + 1) // 2, f"{periodo} {ciclo}", nombre, url])
    with open(salida, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow(planes.COLUMNAS)
        escritor.writerows(filas)
    print(f"{len(filas)} materias de {len({f[2] for f in filas})} programas -> {salida}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
