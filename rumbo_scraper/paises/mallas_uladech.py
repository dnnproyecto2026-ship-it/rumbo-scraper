"""Plans of the Universidad Católica Los Ángeles de Chimbote, from the "Plan de Estudios" PDF of each career (www.uladech.edu.pe).

One table with a "CICLO n" row before the courses of each cycle; "O" marks the compulsory ones. Each cycle ends with
its credits: a career whose courses do not add up to them is not loaded (the total of the heading is wrong in two documents). Electives, internships and thesis work are left out.

    python -m rumbo_scraper.paises.mallas_uladech SALIDA.tsv
"""
from __future__ import annotations

import csv
import re
import sys

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import ROMANOS, materias

CODIGO = "53"
PLAN = "https://www.uladech.edu.pe/wp-content/uploads/2026/11/Plan_Estudio_{}.pdf"
CARRERAS = {
    "Administración": "ADMINISTRACION",
    "Contabilidad": "CONTABILIDAD",
    "Derecho": "DERECHO",
    "Educación Inicial": "Educacion_INICIAL",
    "Educación Primaria": "Educacion_PRIMARIA",
    "Enfermería": "ENFERMERIA",
    "Odontología": "ODONTOLOGIA",
    "Psicología": "PSICOLOGIA",
}

# Typing slips of the documents.
ERRATAS = {"EICA PROFESIONAL": "ÉTICA PROFESIONAL", " PAAR ": " PARA ", "APRENDIZA UNIVERSITARIO": "APRENDIZAJE UNIVERSITARIO"}


def corregir(nombre: str) -> str:
    for mal, bien in ERRATAS.items():
        nombre = nombre.replace(mal, bien)
    return nombre


def leer(filas: list[list[str]]) -> tuple[list[tuple[int, str]], list[int]]:
    """The compulsory courses with their cycle, and the cycles that add up to their declared credits."""
    ciclo, creditos, cursos, cierran = 0, 0, [], []
    for fila in filas:
        if fila[0].startswith("CICLO"):  # the last one, without a number, lists the electives
            m = re.fullmatch(r"CICLO ([IVX]+)", fila[0])
            ciclo, creditos = ROMANOS[m[1]] if m else 0, 0
        elif ciclo and len(fila) > 2 and fila[1].isdigit():
            if not fila[0]:
                cierran += [ciclo] if int(fila[1]) == creditos else []
                continue
            creditos += int(fila[1])
            if fila[2] == "O":
                cursos.append((ciclo, corregir(fila[0])))
    return cursos, cierran


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        vistos: dict[tuple, str] = {}
        for programa, archivo in CARRERAS.items():
            url = PLAN.format(archivo)
            with pdfplumber.open(planes.descargar(url)) as pdf:
                filas = [[" ".join((c or "").split()) for c in fila] for p in pdf.pages for tabla in p.extract_tables() for fila in tabla]
            cursos, cierran = leer(filas)
            if cierran != list(range(1, 11)) or {c for c, _ in cursos} != set(cierran):
                print(f"{programa}: solo cierran los ciclos {cierran}, no se carga", file=sys.stderr)
                continue
            quedan = materias(cursos)
            if (gemela := vistos.setdefault(tuple(quedan), programa)) != programa:
                raise SystemExit(f"{programa} trae el mismo plan que {gemela}")
            w.writerows(["PER", CODIGO, programa, "grado", (c + 1) // 2, f"ciclo {c}", n, url] for c, n in quedan)
            print(f"{programa}: {len(cursos)} obligatorias, {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
