"""Plans of the Universidad Nacional de Música of Peru (SUNEDU 153): one 2021 plan per instrument or speciality.

Each PDF is a ruled table; an empty row separates one cycle from the next, and the cycle's label confirms the count.
Not loaded: the electives, internships, thesis.

    python -m rumbo_scraper.paises.mallas_unm SALIDA.tsv
"""
from __future__ import annotations

import csv
import logging
import re
import sys
from concurrent.futures import ProcessPoolExecutor

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON
from rumbo_scraper.verificacion import plano

BASE = "https://www.unm.edu.pe/wp-content/uploads/2026/09/Planes-2021_{}.pdf"
ESP = "Programa de Música Especialidad de "
INT = ESP + "Interpretación Musical con mención en "
PLANES = {
    ESP + "Composición": "Composicion", ESP + "Educación Musical": "Eduacion-Musical", ESP + "Musicología": "Musicologia",
    ESP + "Interpretación Musical con Mención en Arpa": "Arpa",
    **{INT + n: a for n, a in {
        "Canto": "Canto", "Clarinete": "Clarinete", "Contrabajo": "Contrabajo", "Corno": "Corno", "Dirección Coral": "Direccion-Coral",
        "Dirección Instrumental": "Direccion-Instrumental", "Eufonio": "Eufonio", "Fagot": "Fagot", "Flauta Dulce": "Flauta-dulce",
        "Flauta Traversa": "Flauta-Traversa", "Guitarra": "Guitarra", "Oboe": "Oboe", "Percusión": "Percusion", "Piano": "Piano", "Saxofón": "Saxofon",
        "Trombón": "Trombon", "Trompeta": "Trompeta", "Tuba": "Tuba", "Viola": "Viola", "Violín": "Violin", "Violonchelo": "Violonchelo"}.items()},
}
CICLOS = "I II III IV V VI VII VIII IX X".split()
FUERA = re.compile(r"\belectiv[oa]s?\b|practicas? pre|\btesis\b")


def materias(filas: list[list]) -> list[tuple[int, str]]:
    """[(cycle, name)] up to the electives' table. Fails if a cycle's label does not match the count of empty rows."""
    salida, ciclo, con_curso = [], 1, False
    for fila in filas:
        c = [" ".join((x or "").split()) for x in fila]
        if "CURSOS ELECTIVOS" in " ".join(c):
            break
        if c[0].startswith("CICLO") or "TOTAL" in c:
            continue
        if not any(c):
            ciclo, con_curso = ciclo + con_curso, False
            continue
        if c[0] in CICLOS and CICLOS.index(c[0]) + 1 != ciclo:
            raise ValueError(f"rótulo {c[0]} en el ciclo {ciclo}")
        if len(c) > 3 and c[3]:
            con_curso = True
            if not NO_SON.search(plano(c[3])) and not FUERA.search(plano(c[3])):
                salida.append((ciclo, c[3]))
    return salida


def leer(archivo: str) -> list[tuple[int, str]]:
    import pdfplumber
    logging.disable(logging.CRITICAL)
    with pdfplumber.open(planes.descargar(BASE.format(archivo))) as pdf:
        return materias([f for p in pdf.pages for t in p.find_tables() for f in t.extract()])


def main(destino: str) -> None:
    with ProcessPoolExecutor(3) as grupo, open(destino, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        for (programa, archivo), lista in zip(PLANES.items(), grupo.map(leer, PLANES.values())):
            for ciclo, nombre in lista:
                w.writerow(["PER", "153", programa, "grado", (ciclo + 1) // 2, f"ciclo {ciclo}", nombre, BASE.format(archivo)] + [""] * (len(planes.COLUMNAS) - 8))


if __name__ == "__main__":
    main(sys.argv[1])
