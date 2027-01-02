"""Plans of the Universidad Privada de Tacna, from the "Plan de Estudios" PDF of each career (portal.upt.edu.pe).

A "n CICLO" heading, the courses with their credits and a total per cycle. The document also declares the compulsory credits of the
career: one whose courses do not add up to them is not loaded. Electives, internships and pre-professional practices are left out.
"Economía y Microfinanzas" is not the registry's "Economía", so it is not read,
and Medicina Humana has fourteen cycles against the six years of the registry.

    python -m rumbo_scraper.paises.mallas_upt SALIDA.tsv
"""
from __future__ import annotations

import csv
import re
import sys

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import ROMANOS, materias
from rumbo_scraper.verificacion import plano

CODIGO = "43"
SUBIDAS = "https://portal.upt.edu.pe/management/uploads/{}.pdf"
CARRERAS = {
    "Administración de Empresas": "20260423163947_69ea91a3519ea",
    "Administración de Negocios Internacionales": "20260423170011_69ea966b6e81b",
    "Educación Física y Deportes": "20260424094259_69eb81734476d",
    "Tecnología Médica con mención en Laboratorio Clínico y Anatomía Patológica": "20260423084250_69ea21da2bca6",
    "Tecnología Médica con mención en Terapia Física y Rehabilitación": "20260422161842_69e93b32a1e63",
}

# Names whose second line falls outside their row.
CORTADOS = {"DESARROLLO Y RESPONSABILIDAD": "DESARROLLO Y RESPONSABILIDAD SOCIAL",
            "ESTRATEGIAS PARA LOS NEGOCIOS": "ESTRATEGIAS PARA LOS NEGOCIOS INTERNACIONALES"}


def leer(filas: list[list[str]]) -> tuple[list[tuple[int, str]], int]:
    """The compulsory courses with their cycle, and the credits they add up to."""
    ciclo, creditos, cursos = 0, 0, []
    for fila in filas:
        textos = [c for c in fila if c]
        if not textos:
            continue
        if m := re.fullmatch(r"([IVX]+)( ?- ?[IVX]+)? ?CICLO", textos[0]):
            ciclo = ROMANOS[m[1]]
        elif plano(textos[0]) == "electivos":
            ciclo = 0
        elif ciclo and re.fullmatch(r"[A-Z]{2,3} ?- ?\d+", textos[0]) and len(textos) > 5 and all(c.isdigit() for c in textos[2:6]):
            cursos.append((ciclo, CORTADOS.get(textos[1], textos[1])))
            creditos += int(textos[5])
    return cursos, creditos


def perdidas(texto: str, filas: list[list[str]]) -> list[tuple[int, str, int]]:
    """Rows at the top of a page that its table leaves out; the hundreds of the code are the cycle ("LC-734", seventh)."""
    leidos = {c.replace(" ", "") for fila in filas for c in fila}
    renglones = re.finditer(r"(?m)^ *([A-Z]{2,3}-(\d)\d\d) +(\D+?) +\d+ +\d+ +\d+ +(\d+)\b", texto)
    return [(int(m[2]), m[3], int(m[4])) for m in renglones if m[1] not in leidos]


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for programa, archivo in CARRERAS.items():
            url = SUBIDAS.format(archivo)
            with pdfplumber.open(planes.descargar(url)) as pdf:
                filas = [[" ".join((c or "").split()) for c in fila] for p in pdf.pages for tabla in p.extract_tables() for fila in tabla]
                texto = "\n".join(p.extract_text() or "" for p in pdf.pages)
            cursos, creditos = leer(filas)
            if faltan := perdidas(texto, filas):
                cursos = sorted(cursos + [(c, n) for c, n, _ in faltan], key=lambda x: x[0])
                creditos += sum(x[2] for x in faltan)
            declarados = int(re.search(r"(?i)obligatorios\s+(\d+)", texto)[1])
            ciclos = sorted({c for c, _ in cursos})
            if creditos != declarados:
                print(f"{programa}: {creditos} créditos de {declarados}, ciclos {ciclos}, no se carga", file=sys.stderr)
                continue
            quedan = materias(cursos)
            w.writerows(["PER", CODIGO, programa, "grado", (c + 1) // 2, f"ciclo {c}", n.replace("perú", "Perú"), url] for c, n in quedan)
            print(f"{programa}: {len(cursos)} obligatorias, {len(quedan)} materias, {creditos} créditos, ciclos {ciclos}")


if __name__ == "__main__":
    main(sys.argv[1])
