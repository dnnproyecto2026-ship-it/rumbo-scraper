"""Plans of the Universidad Le Cordon Bleu (Lima) in force since 2026, from the resolution that approves them (ulcb.edu.pe).

Each of its seven annexes ends with a table "MALLA 2026 | EQUIVALENCIAS": the first column has every course of the new plan under its cycle.
The electives come after the tenth cycle and are not taken; neither are the "Electivo" slots, internships and thesis work.

    python -m rumbo_scraper.paises.mallas_ulcb SALIDA.tsv
"""
from __future__ import annotations

import csv
import re
import sys

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import materias
from rumbo_scraper.verificacion import plano

CODIGO = "104"
RESOLUCION = "https://ulcb.edu.pe/wp-content/uploads/2026/03/RESOLUCION-075-CU-ULCB-2025-MALLAS-CURRICULARES-EQUIVALENCIAS-2026.pdf"
# Title of the table -> programme of the registry.
CARRERAS = {
    "gastronomia y gestion empresarial": "Gastronomía y Gestión Empresarial",
    "administracion de negocios hoteleros y turisticos": "Administración de Negocios Hoteleros y Turísticos",
    "marketing y gestion comercial": "Marketing y Gestión Comercial",
    "gestion de negocios internacionales": "Negocios Internacionales",
    "administracion de empresas y servicios": "Administración de Empresas y Servicios",
    "ingenieria en industrias alimentarias": "Ingeniería en Industrias Alimentarias",
    "nutricion y dietetica": "Nutrición y Dietética",
}
ORDINALES = {o: i for i, o in enumerate("primer segundo tercer cuarto quinto sexto septimo octavo noveno decimo".split(), 1)}


def leer(filas: list[list[str]]) -> list[tuple[int, str]]:
    ciclo, cursos = 0, []
    for fila in filas:
        curso = " ".join((fila[0] or "").split()).replace("QuÍmica", "Química")
        if m := re.fullmatch(r"(\w+) ciclo", plano(curso)):
            ciclo = ORDINALES[m[1]]
        elif re.match(r"(otros )?electivos$|diploma ", plano(curso)):
            ciclo = 0
        elif ciclo and curso:
            cursos.append((ciclo, curso))
    return cursos


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida, pdfplumber.open(planes.descargar(RESOLUCION)) as pdf:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        vistos: dict[tuple, str] = {}
        for pagina in pdf.pages:
            lineas = (pagina.extract_text() or "").split("\n")
            if len(lineas) < 2 or lineas[1].strip() != "EQUIVALENCIAS":
                continue
            programa = CARRERAS[plano(lineas[0])]
            cursos = leer([fila for tabla in pagina.extract_tables() for fila in tabla])
            if {c for c, _ in cursos} != set(range(1, 11)):
                print(f"{programa}: ciclos {sorted({c for c, _ in cursos})}, no se carga", file=sys.stderr)
                continue
            quedan = materias(cursos)
            if (gemela := vistos.setdefault(tuple(quedan), programa)) != programa:
                raise SystemExit(f"{programa} trae el mismo plan que {gemela}")
            w.writerows(["PER", CODIGO, programa, "grado", (c + 1) // 2, f"ciclo {c}", n, RESOLUCION] for c, n in quedan)
            print(f"{programa}: {len(cursos)} filas, {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
