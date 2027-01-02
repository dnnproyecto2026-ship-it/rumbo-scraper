"""Plans of the Universidad Nacional Hermilio Valdizán (SUNEDU 23) whose current curriculum is published with its text (the others are long scans).

The code gives the cycle: 1101 is year 1, semester 1, course 1. Derecho prints a grid with one column per cycle.
Not loaded: electives, thesis, internships.

    python -m rumbo_scraper.paises.mallas_unheval SALIDA.tsv
"""
from __future__ import annotations

import csv
import logging
import re
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON
from rumbo_scraper.verificacion import plano

SITIO = "https://webs.unheval.edu.pe/public/"
TABLAS = {  # programme: (document, first page, last page)
    "Economía": (SITIO + "uploads/archivos/generico/6/0_6_1758579586_0.pdf", 75, 79),
    "Ciencias Histórico Sociales y Geográficas": (SITIO + "uploads/archivos/generico/141/0_141_1763586647_0.pdf", 34, 38),
    "Turismo y Hotelería": (SITIO + "uploads/archivos/generico/133/0_133_1759765143_0.pdf", 42, 51),
}
DERECHO = ("Derecho y Ciencias Políticas", SITIO + "filesfac/files/FAC-DERECHO/malla%20curricular%202025.pdf")
ERRATAS = {"METERIALISMO": "MATERIALISMO", "RESPONDABILIDAD": "RESPONSABILIDAD", "NEGÓCIO": "NEGOCIO", "HISTÓRIA": "HISTORIA"}  # printed so in the document


def limpio(celda) -> str:
    texto = " ".join((celda or "").split())
    for mal, bien in ERRATAS.items():
        texto = texto.replace(mal, bien)
    return texto


def de_tabla(renglones: list[list]) -> list[tuple[int, str]]:
    """(cycle, name) of the compulsory rows. A row without kind belongs to the merged cell above it."""
    salida, tipo = [], ""
    for r in renglones:
        c = [limpio(x) for x in r]
        if not c or not re.fullmatch(r"[1-7][12]\d\d", c[0]):
            continue
        propio = next((x for x in c[1:] if re.match(r"(?i)obligatori|electiv", x)), "")
        tipo = propio or tipo
        nombre = next((x for x in c[c.index(propio) + 1 if propio else 1:] if re.search(r"[a-záéíóúñ]{3}", x) and not re.match(r"(?i)(general|espec[ií]fico|especialidad)$", x)), "")
        if nombre and re.match(r"(?i)obligatori", tipo):
            salida.append(((int(c[0][0]) - 1) * 2 + int(c[0][1]), nombre))
    return salida


def de_grilla(renglones: list[list]) -> list[tuple[int, str]]:
    """Each cycle's heading ("I CICLO …") opens its columns; the rows of hours and credits are skipped."""
    cabeza = next(r for r in renglones if any(re.search(r"\b[IVX]+ CICLO", limpio(x)) for x in r))
    inicios = [n for n, x in enumerate(cabeza) if re.search(r"\b[IVX]+ CICLO", limpio(x))]
    if len(inicios) == 11:  # the grid's last heading ("XII CICLO") falls outside its cell
        inicios.append(inicios[-1] + 5)
    return [(sum(i <= n for i in inicios), limpio(x)) for r in renglones for n, x in enumerate(r)
            if re.search(r"[A-ZÁÉÍÓÚÑ]{5}", limpio(x)) and not re.search(r"CICLO|LEYENDA|^CURSOS ", limpio(x))]


def materias(filas: list[tuple[int, str]]) -> list[tuple[int, str]]:
    salida, vistas = [], set()
    for ciclo, nombre in sorted(filas, key=lambda f: f[0]):
        if NO_SON.search(plano(nombre)) or re.search(r"\b(tesis|internado|electiv[oa]s?)\b|practicas? (pre|inicial|continua|intensiva)", plano(nombre)):
            continue
        nombre = con_acentos(nombre) if nombre.isupper() else nombre
        if plano(nombre) not in vistas:
            vistas.add(plano(nombre))
            salida.append((ciclo, nombre))
    return salida


def leer() -> dict[str, tuple[str, list[tuple[int, str]]]]:
    import pdfplumber
    logging.disable(logging.CRITICAL)
    salida = {}
    for programa, (url, a, b) in TABLAS.items():
        with pdfplumber.open(planes.descargar(url), pages=list(range(a, b + 1))) as pdf:
            salida[programa] = (url, materias(de_tabla([r for p in pdf.pages for t in p.find_tables() for r in t.extract()])))
    with pdfplumber.open(planes.descargar(DERECHO[1])) as pdf:
        salida[DERECHO[0]] = (DERECHO[1], materias(de_grilla(pdf.pages[0].extract_tables()[0])))
    return salida


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        for programa, (url, lista) in leer().items():
            for ciclo, nombre in lista:
                w.writerow(["PER", "23", programa, "grado", (ciclo + 1) // 2, f"ciclo {ciclo}", nombre, url] + [""] * (len(planes.COLUMNAS) - 8))


if __name__ == "__main__":
    main(sys.argv[1])
