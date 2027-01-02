"""Plans in force (2024-I) of six careers of the Universidad Ricardo Palma (SUNEDU 30), from the documents its career pages link.

Each school publishes its own format in file.urp.edu.pe: a table per semester (Industrial, Informática, Mecatrónica), a grid
with a column per cycle (Electrónica), the summaries of the subjects under each semester (Civil) or a list in the page (Medicina).
Biología's document has only four
semesters and is not read. Not loaded: electives, internships and thesis courses.

    python -m rumbo_scraper.paises.mallas_urp SALIDA.tsv
"""
from __future__ import annotations

import csv
import logging
import re
import subprocess
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON, bajar, limpio
from rumbo_scraper.verificacion import plano

ARCHIVO = "https://file.urp.edu.pe/file-urp-{}.pdf"
MEDICINA = "https://www.urp.edu.pe/pregrado/facultad-de-medicina-humana/"
FUENTES = {
    "Ingeniería Industrial": ("tablas", ARCHIVO.format("20250621-113023-221-9896856de1f98207"), 10),
    "Ingeniería Informática": ("tablas", ARCHIVO.format("20250621-104419-221-75068577c132354a"), 10),
    "Ingeniería Mecatrónica": ("tablas", ARCHIVO.format("20251022-041639-221-74668f949b7d9f3e"), 10),
    "Ingeniería Electrónica": ("grilla", ARCHIVO.format("20250625-070348-229-613685c8e64eb63d"), 10),
    "Ingeniería Civil": ("sumillas", ARCHIVO.format("20250819-113049-226-31868a4a6b95de10"), 10),
    "Medicina Humana": ("pagina", MEDICINA, 12),
}
ORDINALES = ["primer", "segundo", "tercer", "cuarto", "quinto", "sexto", "septimo", "octavo", "noveno", "decimo"]
ROMANOS = {r: i for i, r in enumerate("I II III IV V VI VII VIII IX X XI XII".split(), 1)}


MAYUSCULAS = {"perú": "Perú", "bim": "BIM", "iot": "IoT", "erp": "ERP", "devops": "DevOps", "métodologia": "metodología"}
PROPIOS = re.compile(r"\b(" + "|".join(MAYUSCULAS) + r")\b")
RESTOS = {"Trol", "Telecomunica", "Ciones"}  # pieces of the colour key drawn over Electrónica's grid


def semestre(texto: str) -> int | None:
    m = re.fullmatch(r"(\w+?)o? semestre", plano(texto))
    if m and (m[1] in ORDINALES or m[1] + "o" in ORDINALES):
        return ORDINALES.index(m[1] if m[1] in ORDINALES else m[1] + "o") + 1
    m = re.fullmatch(r"([IVX]+) CICLO", texto.strip())
    return ROMANOS.get(m[1]) if m else None


def de_tablas(tablas: list[list[list[str | None]]]) -> list[tuple[int, str]]:
    """Rows of a number and a subject. The semester is written in a cell or, without it, each row 1 starts the next one."""
    filas, ciclo, escrito = [], 0, False
    for tabla in tablas:
        for cruda in tabla:
            fila = [" ".join((c or "").split()) for c in cruda]
            if any(re.search("(?i)electiv[ao]s", c) for c in fila):
                return filas
            if n := next((s for c in fila if (s := semestre(c))), None):
                ciclo, escrito = n, True
            llenas = [c for c in fila if c] + [""]
            m = next(((c, llenas[i + 1]) for i, c in enumerate(llenas[:2]) if re.fullmatch(r"\d{1,2}", c)), None)
            if m and re.search(r"[^\W\d]{3}", m[1]):
                if m[0] == "1" and not escrito:
                    ciclo += 1
                    if ciclo > 10:  # Industrial's list of electives, after the tenth
                        return filas
                filas.append((ciclo, m[1]))
    return filas


def de_grilla(tabla: list[list[str | None]]) -> list[tuple[int, str]]:
    """A grid with the cycles in a heading row: a cell belongs to the last cycle that starts at or before its column, or just after."""
    cabeza = next(i for i, f in enumerate(tabla) if sum(semestre(c or "") is not None for c in f) >= 8)
    ciclos = [(j, semestre(c)) for j, c in enumerate(tabla[cabeza]) if c and semestre(c)]
    filas = []
    for fila in tabla[cabeza + 1:]:
        for j, c in enumerate(fila):
            if c and re.search(r"[^\W\d]{3}", c):
                filas.append((max((x for x in ciclos if x[0] <= j), default=ciclos[0])[1], " ".join(c.split())))
    return filas


def de_sumillas(texto: str) -> list[tuple[int, str]]:
    """Civil's summaries: the titles in capitals between one semester and the next."""
    filas, ciclo, antes = [], None, ""
    for linea in texto.splitlines():
        l = " ".join(linea.split())
        if "PLAN CURRICULAR 2024" in l or l == "DE INGENIERÍA CIVIL":
            continue
        if re.match("(?i)(asignaturas|cursos) electiv", l):
            break
        if n := semestre(l):
            ciclo = n
        elif ciclo and re.fullmatch(r"[A-ZÁÉÍÓÚÜÑ0-9 ,.:()/-]{5,}", l) and re.search(r"[A-ZÁÉÍÓÚÑ]{4}", l):
            if antes:
                filas[-1] = (ciclo, filas[-1][1] + " " + l)
            else:
                filas.append((ciclo, l))
            antes = l
            continue
        antes = "" if l else antes
    return filas


def de_pagina(pagina: str) -> list[tuple[int, str]]:
    trozo = re.sub(r"<(script|style|svg|noscript).*?</\1>", "", pagina[pagina.index("PLAN DE ESTUDIOS 2024-I"):], flags=re.S)
    filas, ciclo = [], None
    for parte in re.split(r"<[^>]+>", trozo):
        t = limpio(parte)
        if n := semestre(t):
            ciclo = n
        elif re.match("XIII|ELECTIVO|REGLAMENTO", t):
            break
        elif ciclo and (m := re.fullmatch(r"(.{4,}?) ?\( ?(?:PEB|C|EE?) ?\)", t)):
            filas.append((ciclo, m[1]))
    return filas


def leer(formato: str, url: str) -> list[tuple[int, str]]:
    if formato == "pagina":
        return de_pagina(bajar(url))
    ruta = planes.descargar(url)
    if formato == "sumillas":
        return de_sumillas(subprocess.run(["pdftotext", "-layout", str(ruta), "-"], capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout)
    import pdfplumber

    logging.disable(logging.ERROR)
    with pdfplumber.open(ruta) as pdf:
        tablas = [t for pagina in pdf.pages for t in pagina.extract_tables()]
    return de_grilla(max(tablas, key=len)) if formato == "grilla" else de_tablas(tablas)


def filas() -> list[list]:
    salida = []
    for programa, (formato, url, ciclos) in FUENTES.items():
        leidas, suyas, vistas = leer(formato, url), [], set()
        entera = sorted({n for n, _ in leidas}) == list(range(1, ciclos + 1))
        for n, cruda in leidas:
            m = PROPIOS.sub(lambda x: MAYUSCULAS[x[0]], con_acentos(cruda))
            if m not in RESTOS and not NO_SON.search(m) and not re.match("(?i)internado|externado|(taller|seminario) de tesis|tesis", m) and plano(m) not in vistas:
                vistas.add(plano(m))
                suyas.append(["PER", "30", programa, "grado", (n + 1) // 2, f"ciclo {n}", m, url])
        print(f"{programa:25} leídas {len(leidas):3} quedan {len(suyas):3} {'' if entera else 'AFUERA ' + str(sorted({n for n, _ in leidas}))}")
        salida += suyas if entera else []
    return salida


if __name__ == "__main__":
    todas = filas()
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(todas)
    print(len(todas), "materias,", len({f[2] for f in todas}), "carreras")
