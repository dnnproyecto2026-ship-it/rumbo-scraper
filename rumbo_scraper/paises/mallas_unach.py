"""Plans of studies of Universidad Adventista de Chile (code 38), from the grid PDF each career's page on unach.cl links.

    python -I -m rumbo_scraper.paises.mallas_unach SALIDA.tsv

Each grid has a column per semester under a "SEMESTRE n" (or "n SEMESTRE") heading, and each subject's box ends with the
code of its area (ES, GE, PR, DI, PE) at its lower left. A subject is the words of a column above its code and below the
previous one. Credit figures are left out. A grid whose columns do not end every subject with a code is not taken.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_chile_pdf import _palabras_de_poppler

CODIGO = "38"
B = "https://www.unach.cl/wp-content/uploads/"
# program as the official registry names it → the grid its page on unach.cl links
MALLAS = {
    "CONTADOR AUDITOR": B + "2025/12/Malla-Contador.pdf",
    "EDUCACION PARVULARIA": B + "2026/11/FEDUC-PARVULARIA-2026-2.pdf",
    "PEDAGOGIA EN EDUCACION DIFERENCIAL MENCION DIFICULTADES ESPECIFICAS DEL APRENDIZAJE": B + "2026/01/FEDUC-DIFERENCIAL.pdf",
    "PEDAGOGIA EN EDUCACION GENERAL BASICA": B + "2026/04/FEDUC-BASICA-LENGUAJE.pdf",
    "QUIMICA Y FARMACIA": B + "2025/12/QuimicayFarmacia-1.pdf",
    "TEOLOGIA": B + "2025/12/Flyer-Mallas-TEO.pdf",
    "OBSTETRICIA Y PUERICULTURA": B + "2025/12/Obstetricia.pdf",
    "TERAPIA OCUPACIONAL": B + "2024/11/Malla-TerapiaOcupacional-UNACH24.pdf",
    "TECNICO DE NIVEL SUPERIOR EN ENFERMERIA": B + "2024/11/Malla-TNSEnfermeria-UNACH24.pdf",
    "LICENCIATURA EN TRABAJO SOCIAL": B + "2026/05/Malla-Lic-Trabajo.pdf",
}
NIVEL = {"TECNICO DE NIVEL SUPERIOR EN ENFERMERIA": "tecnicatura"}
AREAS = {"ES", "GE", "PR", "DI", "PE", "BL"}


def _encabezados(palabras: list[dict]) -> list[tuple[int, float, float]]:
    """(semester, centre, bottom) of each "SEMESTRE n" or "n SEMESTRE" heading."""
    numeros = [q for q in palabras if re.fullmatch(r"\d{1,2}", q["text"])]
    vistos = {}
    for p in palabras:
        if p["text"] != "SEMESTRE":
            continue
        for q in numeros:
            if abs(q["top"] - p["top"]) < 6 and (0 <= p["x0"] - q["x1"] < 12 or 0 <= q["x0"] - p["x1"] < 12):
                x0, x1 = min(p["x0"], q["x0"]), max(p["x1"], q["x1"])
                vistos.setdefault(int(q["text"]), ((x0 + x1) / 2, max(p["bottom"], q["bottom"])))
    return sorted((n, c, b) for n, (c, b) in vistos.items())


def _nombre(palabras: list[dict]) -> str:
    palabras = sorted(palabras, key=lambda p: (round(p["top"] / 3), p["x0"]))
    nombre = " ".join(p["text"] for p in palabras)
    nombre = re.sub(r"( (?:A[DEGP]|SCT|HRS\.))+$", "", nombre)  # the area and credit marks of the online grids
    nombre = re.sub(r"(?<=\w)- (?=[a-záéíóúñ])", "", nombre)
    return re.sub(r"\s+", " ", nombre).strip()


def malla(documento: Path) -> dict[int, list[str]]:
    """{semester: subjects} of the grid, or {} when it does not read whole."""
    with pdfplumber.open(documento) as pdf:
        if len(pdf.pages) != 1:
            return {}
        pagina = pdf.pages[0]
        cabezas = _encabezados(pagina.extract_words(x_tolerance=1.5))
        cajas = pagina.rects + pagina.curves
    if len(cabezas) < 2 or [n for n, _, _ in cabezas] != list(range(1, len(cabezas) + 1)):
        return {}
    paso = (cabezas[-1][1] - cabezas[0][1]) / (len(cabezas) - 1)
    techo = max(b for _, _, b in cabezas)
    etiquetas = [c for c in cajas if 5 < c["width"] < 16 and 3 < c["height"] < 8 and c["top"] > techo]
    cajas = [c for c in cajas if 0.6 * paso < c["width"] < 1.2 * paso and c["height"] > 15 and c["top"] > techo]
    if not cajas:
        return {}
    alto = sorted(c["height"] for c in cajas)[len(cajas) // 2]
    palabras = [p for p in _palabras_de_poppler(documento, 1)
                if p["top"] > techo and p["text"] not in AREAS and not re.fullmatch(r"[\d.,%]+", p["text"])]
    ciclos: dict[int, list[tuple[float, str]]] = {}
    usadas = set()
    for c in sorted(cajas, key=lambda c: c["width"] * c["height"]):  # a box drawn around two others is not a subject
        dentro = [i for i, p in enumerate(palabras) if c["x0"] - 1 < (p["x0"] + p["x1"]) / 2 < c["x1"] + 1
                  and c["top"] - 1 < (p["top"] + p["bottom"]) / 2 < c["bottom"] + 1]
        if not dentro or usadas & set(dentro):
            continue  # an empty box, or one drawn over another
        usadas |= set(dentro)
        if {"ÁREAS", "ESPIRITUAL"} & {palabras[i]["text"] for i in dentro}:
            continue  # the legend
        centro = (c["x0"] + c["x1"]) / 2
        n, centro_n, _ = min(cabezas, key=lambda h: abs(h[1] - centro))
        if abs(centro_n - centro) > paso / 2:
            continue  # a box beside the grid, as the sidebar of the technical careers
        # a box as tall as two holds two subjects, each above its own area tag
        cortes = [c["top"]]
        if c["height"] > 1.5 * alto:
            cortes += [t["top"] for t in etiquetas if c["x0"] - 1 < t["x0"] < c["x1"] and c["top"] < t["top"] < c["bottom"]]
        cortes = sorted(cortes) + [c["bottom"] + 1]
        for arriba, abajo in zip(cortes, cortes[1:]):
            parte = [palabras[i] for i in dentro if arriba - 1 < (palabras[i]["top"] + palabras[i]["bottom"]) / 2 < abajo]
            nombre = _nombre(parte) if parte else ""
            if nombre and nombre != "MALLA CURRICULAR" and not nombre.startswith("ÁREAS DE FORMACIÓN"):  # the legend
                ciclos.setdefault(n, []).append((arriba, nombre))
    if not ciclos or set(ciclos) != {n for n, _, _ in cabezas}:
        return {}
    sueltas = []
    for n, centro, _ in cabezas:  # a word between a column's first and last box that is in none
        de_n = [c for c in cajas if abs((c["x0"] + c["x1"]) / 2 - centro) < paso / 2]
        arriba, abajo = min(c["top"] for c in de_n), max(c["bottom"] for c in de_n)
        sueltas += [p["text"] for i, p in enumerate(palabras) if i not in usadas and arriba < p["top"] < abajo
                    and abs((p["x0"] + p["x1"]) / 2 - centro) < paso * 0.4]
    if sueltas:
        print("  fuera de recuadro:", " ".join(sueltas)[:200], file=sys.stderr)
        return {}
    return {n: [m for _, m in sorted(ms)] for n, ms in sorted(ciclos.items())}


def main(argv: list[str]) -> None:
    salida = Path(argv[0])
    filas = []
    for programa, url in MALLAS.items():
        ciclos = malla(planes.descargar(url))
        print(programa, sum(map(len, ciclos.values())), "materias en", len(ciclos), "semestres", file=sys.stderr)
        for n, materias in ciclos.items():
            for m in materias:
                filas.append(["CHL", CODIGO, programa, NIVEL.get(programa, "grado"), (n + 1) // 2, n, m, url])
    with salida.open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["pais", "codigo_institucion", "programa", "nivel", "anio", "periodo", "nombre_materia", "fuente_url"])
        w.writerows(filas)


if __name__ == "__main__":
    main(sys.argv[1:])
