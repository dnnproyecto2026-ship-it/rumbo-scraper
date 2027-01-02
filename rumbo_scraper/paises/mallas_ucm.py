"""Plans of studies of Universidad Católica del Maule, from the grid PDF each career's page links.

    python -m rumbo_scraper.paises.mallas_ucm SALIDA.tsv CARPETA_DE_PDF LISTA

LISTA has a line per career: "name-of-the-pdf url". The grid is a coloured box per subject under a row of Roman numerals,
one per semester. A grid with a word outside the boxes, or with a semester without subjects, is not taken.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from rumbo_scraper.paises import planes

CODIGO = "92"
ROMANOS = {r: n for n, r in enumerate("I II III IV V VI VII VIII IX X XI XII XIII XIV".split(), 1)}
NO_SON = re.compile(r"(?i)^(optativ[oa]s?|electiv[oa]s?|certificaci[oó]a?n)\b")  # slots: the student picks what goes there
# Slips of the grids themselves. The corrected name is not in the document, so it waits for the user to accept it.
ERRATAS = {
    "Anatomia": "Anatomía", "Biestadística": "Bioestadística", "Civl": "Civil", "Resposabilidad": "Responsabilidad",
    "Tutoreado": "Tutoriado", "Disernimiento": "Discernimiento", "Etico": "Ético", "Fundamentros": "Fundamentos",
    "Farmaceúticas": "Farmacéuticas", "Farmecéutica": "Farmacéutica", "Habiliades": "Habilidades", "Hidraúlica": "Hidráulica",
    "IngIés": "Inglés", "Tejdos": "Tejidos", "Geomensaura": "Geomensura", "Aplicadada": "Aplicada", "Matematicas": "Matemáticas",
    "Mátemática": "Matemática", "Patoológica": "Patológica", "Nutricion": "Nutrición", "Orietación": "Orientación",
    "Psicólogicos": "Psicológicos", "Rehabiltación": "Rehabilitación", "Resistecia": "Resistencia", "Semianrio": "Seminario",
    "Medico-Quirúrgicos": "Médico-Quirúrgicos", "Fé": "Fe", "America": "América", "Contrucción": "Construcción",
    "Metología": "Metodología",
}
ENTEROS = {  # another name is hidden under the one the box shows
    "Metodología Estrategias de Financieras Proyectos": "Metodología de Proyectos",
    "Seminario Farmacia de Título Clínica II III": "Farmacia Clínica III",
    "Seminario Atención Farmacéutica de Título II": "Atención Farmacéutica",
    "MODULO Administración Matemáticas Biomédicas Gestión en Alimentación": "Matemáticas Biomédicas",
    "Computación Computación II I": "Computación II",
    "Práctica Estrategias II Financieras": "Práctica II",
    "Proyecto Seminario de Titulación de Título II II": "Proyecto de Titulación II",
    "Política y Gestión Escolar": "Gestión Escolar",
    "Alfabetización Política y Académica II": "Alfabetización Académica II",
    "Gestión Metodologías de la Investigación": "Metodologías de la Investigación",
    "introducción a la Ingeniería Civil": "Introducción a la Ingeniería Civil",
}


def renglones(palabras: list[dict]) -> list[str]:
    lineas: list[list[dict]] = []
    for p in sorted(palabras, key=lambda p: (p["top"] + p["bottom"]) / 2):
        medio = (p["top"] + p["bottom"]) / 2
        if lineas and abs(medio - sum((q["top"] + q["bottom"]) / 2 for q in lineas[-1]) / len(lineas[-1])) < 3:
            lineas[-1].append(p)
        else:
            lineas.append([p])
    return [" ".join(p["text"] for p in sorted(linea, key=lambda p: p["x0"])) for linea in lineas]


def nombre(palabras: list[dict]) -> str:
    texto = " ".join(renglones(palabras))
    texto = re.sub(r"(?<=[a-záéíóúñ])- (?=[a-záéíóúñ])", "", texto)
    texto = re.sub(r"\s+([,:;)])", r"\1", texto).strip()
    texto = re.sub(r"[\w-]+", lambda m: ERRATAS.get(m.group(), m.group()), texto)
    return ENTEROS.get(texto, texto)


def semestres(palabras: list[dict]) -> list[tuple[float, tuple[int, int], float]]:
    """(centre, first and last semester, foot) of each column: the row of numerals that starts at I and skips none."""
    numeros = []
    for p in palabras:
        partes = [ROMANOS.get(r) for r in p["text"].split("-")]
        if None not in partes and len(partes) < 3:
            numeros.append((p, (partes[0], partes[-1])))
    # "I II" written over the first column alone reads as a III before the real one.
    tres = sorted((p for p, n in numeros if n == (3, 3)), key=lambda p: (round(p["top"]), p["x0"]))
    if len(tres) > 1 and abs(tres[0]["top"] - tres[1]["top"]) < 4:
        fila = sorted(((p, n) for p, n in numeros if abs(p["top"] - tres[0]["top"]) < 4), key=lambda c: c[0]["x0"])
        if [n[0] for _, n in fila] == [3, *range(3, len(fila) + 2)]:
            x = fila[0][0]
            return [(x["x0"], (1, 1), x["bottom"]), (x["x1"], (2, 2), x["bottom"]),
                    *(((p["x0"] + p["x1"]) / 2, n, p["bottom"]) for p, n in fila[1:])]
    for primero in sorted((p for p, n in numeros if n == (1, 1)), key=lambda p: p["top"]):
        fila = sorted(((p, n) for p, n in numeros if abs(p["top"] - primero["top"]) < 4), key=lambda c: c[0]["x0"])
        if len(fila) > 3 and fila[0][1][0] == 1 and all(b[1][0] == a[1][1] + 1 for a, b in zip(fila, fila[1:])):
            return [((p["x0"] + p["x1"]) / 2, n, p["bottom"]) for p, n in fila]
    return []


def malla(palabras: list[dict], figuras: list[dict]) -> tuple[dict[tuple[int, int], list[str]], str]:
    """The subjects of each column of semesters, and why there are none."""
    numeros = semestres(palabras)
    if not numeros:
        return {}, "sin fila de semestres"
    arriba = max(b for _, _, b in numeros)
    figuras = [f for f in figuras if f["top"] > arriba - 3 and 12 < f["bottom"] - f["top"] < 400 and 30 < f["x1"] - f["x0"] < 200]
    if not figuras:
        return {}, "sin recuadros"
    ancho = sorted(f["x1"] - f["x0"] for f in figuras)[len(figuras) // 2]
    cajas = [f for f in figuras if f["x1"] - f["x0"] > ancho * .7]
    columnas: list[list[float]] = []
    for x in sorted((f["x0"] + f["x1"]) / 2 for f in cajas):
        if columnas and x - columnas[-1][-1] < ancho * .4:
            columnas[-1].append(x)
        else:
            columnas.append([x])
    if len(columnas) != len(numeros):
        return {}, f"{len(columnas)} columnas y {len(numeros)} semestres"
    abajo = max(f["bottom"] for f in cajas)
    grupos: dict[tuple[int, int], tuple[dict, list[dict]]] = {}
    fuera = []
    for p in palabras:
        x, y = (p["x0"] + p["x1"]) / 2, (p["top"] + p["bottom"]) / 2
        if not arriba < y < abajo:
            continue
        dentro = [f for f in cajas if f["x0"] - 2 < x < f["x1"] + 2 and f["top"] - 1 < y < f["bottom"] + 1]
        if not dentro:
            fuera.append(p["text"])
            continue
        caja = min(dentro, key=lambda f: (f["x1"] - f["x0"]) * (f["bottom"] - f["top"]))
        grupos.setdefault((round(caja["x0"] / 4), round(caja["top"] / 4)), (caja, []))[1].append(p)
    if fuera:
        return {}, "fuera de los recuadros: " + " ".join(fuera)[:150]
    ciclos: dict[tuple[int, int], list[str]] = {n: [] for _, n, _ in numeros}
    for caja, propias in sorted(grupos.values(), key=lambda g: g[0]["top"]):
        medio = (caja["x0"] + caja["x1"]) / 2
        cual = min(range(len(columnas)), key=lambda i: abs(sum(columnas[i]) / len(columnas[i]) - medio))
        ciclos[numeros[cual][1]].append(nombre(propias))
    vacios = [n for n, ms in ciclos.items() if not ms]
    return ({}, f"semestres vacíos {vacios}") if vacios else (ciclos, "")


def comunes(paginas: list[dict[tuple[int, int], list[str]]]) -> dict[tuple[int, int], list[str]]:
    """A page per mention: only the subjects that all of them have in the same semester."""
    from rumbo_scraper.paises.mallas_web import clave

    return {n: [m for m in ms if all(clave(m) in map(clave, otra.get(n, [])) for otra in paginas[1:])]
            for n, ms in paginas[0].items()}


def leer(documento: Path) -> tuple[dict[tuple[int, int], list[str]], str]:
    import pdfplumber

    with pdfplumber.open(documento) as pdf:
        # The letters of a line are not all at the same height: their order in the file is the one that holds.
        paginas = [malla(p.filter(lambda o: o.get("upright", True)).extract_words(use_text_flow=True), p.rects + p.curves)
                   for p in pdf.pages]
    errores = [e for _, e in paginas if e]
    return ({}, errores[0]) if errores else (comunes([c for c, _ in paginas]), "")


def main(salida: str, carpeta: str, lista: str) -> None:
    from rumbo_scraper.paises.mallas_web import clave

    base: dict[str, list[tuple[str, str]]] = {}
    for l in planes._psql("select distinct programa, nivel from paises_programas where pais='CHL' and codigo_institucion='" + CODIGO +
                          "' and nivel in ('grado','tecnicatura') and not tiene_plan and coalesce(observaciones,'') !~* 'sin estudiantes nuevos|continuidad';").splitlines():
        if l:
            programa, nivel = l.split("\t")
            base.setdefault(clave(re.sub(r" MENCION .*| CON MENCION.*| \(VESPERTINA\)", "", programa)).replace(" de ejecucion", " ejecucion")
                            .replace(" en ejecucion", " ejecucion"), []).append((programa, nivel))
    filas = []
    for l in Path(lista).read_text().splitlines():
        k, url = l.split()
        ciclos, error = leer(Path(carpeta) / f"{k}.pdf")
        destinos = base.get(clave(k.replace("-", " ")).replace(" de ejecucion", " ejecucion").replace(" en ejecucion", " ejecucion"), [])
        print(f"{k[:48]:48} {len(ciclos):2} sem {sum(map(len, ciclos.values())):3} mat -> {len(destinos)} {error}")
        for programa, nivel in destinos:
            filas += [["CHL", CODIGO, programa, nivel, (n[0] + 1) // 2, f"semestre {n[0]}" if n[0] == n[1] else "anual", m, url]
                      for n, ms in sorted(ciclos.items()) for m in ms if not NO_SON.match(m)]
    with open(salida, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(len(filas), "filas")


if __name__ == "__main__":
    main(*sys.argv[1:4])
