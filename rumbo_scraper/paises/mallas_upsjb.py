"""Plans of studies of Universidad Privada San Juan Bautista (UPSJB, Peru, SUNEDU 64), from its transparency page.

https://www.upsjb.edu.pe/transparencia/mallas-curriculares links, under a heading per program and modality, a one-page PDF
"FORMATO MALLA CURRICULAR" (versions approved in 2026): a drawn grid with a column per semester, headed "I", "II"... "X"
(Medicina to "XIV"), each course a cell with its name and credits beside it. pdfplumber's tables give each cell's text
whole (the words of a three-line cell come out interleaved otherwise); a cell goes to the semester whose numeral is right
above it. The credits, the semester totals and everything under them (the legend of study types and career lines) are
not courses. Electives slots, internships, practice and thesis or research work are left out, as in the rest of the base.

    python -m rumbo_scraper.paises.mallas_upsjb SALIDA.tsv

Only the presencial version of each undergraduate program is read (the base has one entry per program). Names are written
as the app writes them (acentos.con_acentos).
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos

PAIS, CODIGO = "PER", "64"
BASE = "https://www.upsjb.edu.pe/wp-content/uploads/"
MALLAS = {
    "Medicina Humana": "2026/07/15.Medicina.H-Presencial-V.02.pdf",
    "Enfermería": "2026/07/08-Enfermeria-Presencial-V.02.pdf",
    "Estomatología": "2026/07/09.Estomatologia-Presencial-V.02.pdf",
    "Psicología": "2026/07/17.Psicologia-Presencia-V.02.pdf",
    "Medicina Veterinaria y Zootecnia": "2026/07/16.MV-Zootecnia-Presencial-V.02.pdf",
    "Tecnología Médica con especialidad de Laboratorio Clínico y Anatomía Patológica": "2026/07/18.Tecnologia.Med-LabClinico-Presencial-V.02.pdf",
    "Tecnología Médica con especialidad de Terapia Física y Rehabilitación": "2026/07/19.Tecnologia.Medica-TerapiaFisc-Presencial-V.02.pdf",
    "Ingeniería Agroindustrial": "2026/07/10.Ing_.Agroindustrial-Presencial-V.02.pdf",
    "Ingeniería Civil": "2026/07/11.Ing_.Civil-Presencial-V.02.pdf",
    "Ingeniería en Enología y Viticultura": "2026/07/12.Ing_.Enologia.Viti-Presencial-V.02.pdf",
    "Ingeniería de Sistemas": "2026/07/13.Ing_.Sistemas-Presencial-V.02.pdf",
    "Derecho": "2026/07/05.Derecho-P-V.02.pdf",
    "Contabilidad": "2026/12/Anexo-N%C2%B0-02-Formato-de-Malla-Curricular-ECO-P-V.03.pdf",
    "Administración de Empresas": "2026/12/Anexo-N%C2%B0-02-Formato-de-Malla-Curricular-AE-P-V.03.pdf",
    "Turismo, Hotelería y Gastronomía": "2026/07/20.Turismo.HG-Presencial-V.02.pdf",
    "Administración y Negocios Internacionales": "2026/12/Anexo-N%C2%B0-02-Formato-de-Malla-Curricular-AN-P-V.02.pdf",
    "Administración y Marketing": "2026/12/Anexo-N%C2%B0-02-Formato-de-Malla-Curricular-AM-P-V.02.pdf",
}
# Semesters the base's duration gives (5 years, Medicina 7); a grid with another count is a different plan.
SEMESTRES = {"Medicina Humana": 14}
ROMANOS = {r: i for i, r in enumerate("I II III IV V VI VII VIII IX X XI XII XIII XIV".split(), 1)}
NO_CURSO = re.compile(r"[\d\s()]*|[IVX]+|.*\bLEYENDA\b.*|LC\d+.*|GENERALES|ESPEC[IÍ]FICOS|DE ESPECIALIDAD|ELECTIVOS|TIPO DE ESTUDIO|"
                      r"L[IÍ]NEAS? DE CARRERA|MALLA CURRICULAR|FORMATO|PROGRAMA DE ESTUDIOS.*|C[OÓ]DIGO|VERSI[OÓ]N|.*APROBACI[OÓ]N.*|"
                      r"N[º°] P[AÁ]GINA|\(\*+\).*|DEBE APROBAR.*|\d+ DE \d+|[A-Z]{2,4}-FR-\d+.*|DAE-FR.*|V\.\d.*|RESOLUCI[OÓ]N.*", re.I)
FUERA = re.compile(r"^(ELECTIVO|PR[AÁ]CTICAS? ?PRE ?-?PROFESIONAL|PRIMERA|SEGUNDA|TERCERA|CUARTA|QUINTA|SEXTA|ROTACI[OÓ]N|INTERNADO|"
                   r"TRABAJA?O DE INVESTIGACI[OÓ]N|TALLER GU[IÍ]A DE (PROYECTO DE )?TESIS|TESIS)", re.I)


def _encabezado(pagina) -> list[tuple[float, int, float]]:
    """(x centre, semester, bottom) of the topmost row of roman numerals that has at least five of them."""
    filas: dict[int, list[dict]] = {}
    for p in pagina.extract_words():
        if p["text"] in ROMANOS:
            filas.setdefault(round(p["top"] / 3), []).append(p)
    for _, ps in sorted(filas.items()):
        if len(ps) >= 5 and len({p["text"] for p in ps}) == len(ps):
            return [((p["x0"] + p["x1"]) / 2, ROMANOS[p["text"]], p["bottom"]) for p in ps]
    return []


def malla(ruta: Path) -> list[tuple[int, str]] | None:
    """(semester, course) in the order of the grid; None when the page has no header of semesters."""
    with pdfplumber.open(ruta) as pdf:
        if len(pdf.pages) != 1:
            return None
        pagina = pdf.pages[0]
        columnas = _encabezado(pagina)
        if not columnas:
            return None
        paso = min(b[0] - a[0] for a, b in zip(sorted(columnas), sorted(columnas)[1:]))
        celdas = []
        for tabla in pagina.find_tables():
            for fila in tabla.rows:
                for caja in fila.cells:
                    if not caja:
                        continue
                    texto = " ".join((pagina.crop(caja).extract_text() or "").split())
                    celdas.append((caja, texto))
        # The row of semester totals: two-digit numbers under at least five columns and no course beside them (a row of
        # courses has its credits in cells of their own). Nothing under it is a course.
        numeros: dict[int, int] = {}
        nombres: set[int] = set()
        for c, t in celdas:
            if re.fullmatch(r"\d{2}", t):
                numeros[round(c[1] / 6)] = numeros.get(round(c[1] / 6), 0) + 1
            elif t and not NO_CURSO.fullmatch(t):
                nombres.update({round(c[1] / 6) - 1, round(c[1] / 6), round(c[1] / 6) + 1})
        bajas = [k * 6 for k, n in numeros.items() if n >= 5 and k not in nombres]
        piso = min(bajas) - 3 if bajas else pagina.height
        cursos, vistos = [], set()
        for caja, texto in sorted(celdas, key=lambda c: (c[0][1], c[0][0])):
            if not texto or NO_CURSO.fullmatch(texto) or caja[1] >= piso:
                continue
            centro = (caja[0] + caja[2]) / 2
            x, semestre, fondo = min(columnas, key=lambda c: abs(c[0] - centro))
            if caja[1] < fondo - 1 or abs(x - centro) > paso / 2:
                continue
            if (semestre, texto) not in vistos:
                vistos.add((semestre, texto))
                cursos.append((semestre, texto))
    return sorted(cursos, key=lambda c: c[0])


def main(salida: Path) -> None:
    filas = []
    for programa, archivo in MALLAS.items():
        url = BASE + archivo
        cursos = malla(planes.descargar(url))
        if not cursos:
            print(f"  {programa}: sin semestres legibles", file=sys.stderr)
            continue
        rotas = [c for _, c in cursos if re.search(r"\s\d\s", c)]
        if rotas:
            # Two or more courses drawn in one cell, credits and all: the grid cannot be split back with certainty.
            print(f"  {programa}: celdas que juntan varias materias ({rotas[0][:60]}...), no se toma", file=sys.stderr)
            continue
        ultimo = max(s for s, _ in cursos)
        if ultimo != SEMESTRES.get(programa, 10) or sorted({s for s, _ in cursos}) != list(range(1, ultimo + 1)):
            print(f"  {programa}: {ultimo} semestres contra la duración de la base, no se toma", file=sys.stderr)
            continue
        vistos = set()
        for semestre, curso in cursos:
            curso = re.sub(r"\s*\(\s*\**\s*\)\s*$|\s*-?\s*Curso Integrador [IVX]+$", "", curso, flags=re.I)
            if FUERA.match(curso):
                continue
            nombre = con_acentos(curso) if curso == curso.upper() else curso
            if nombre.lower() not in vistos:
                vistos.add(nombre.lower())
                filas.append([PAIS, CODIGO, programa, "grado", (semestre + 1) // 2, f"semestre {semestre}", nombre, url])
    with open(salida, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow(planes.COLUMNAS)
        escritor.writerows(filas)
    print(f"{len(filas)} materias de {len({f[2] for f in filas})} programas -> {salida}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
