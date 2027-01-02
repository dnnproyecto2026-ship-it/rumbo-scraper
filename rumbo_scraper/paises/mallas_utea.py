"""Plans of the Universidad Tecnológica de los Andes, from the "Malla Curricular vigente" PDF of each school (transparencia.utea.edu.pe).

The "plan de estudios semestralizado" has a heading per cycle and one row per course: code, name (in one, two or three lines), category
and credits. Names are gathered by the position of their words. Every cycle prints its credits: a career with one that does not add up is
not loaded. The list of electives after the last cycle, internships and thesis work are left out.

    python -m rumbo_scraper.paises.mallas_utea SALIDA.tsv
"""
from __future__ import annotations

import csv
import re
import sys
from collections import defaultdict

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import ROMANOS, materias
from rumbo_scraper.paises.mallas_uch import palabras
from rumbo_scraper.verificacion import plano

CODIGO = "40"
CARPETA = "https://transparencia.utea.edu.pe/download/EJE-ACADEMICO/DOCUMENTOS-ACADEMICOS/MALLA-CURRICULAR/"
CARRERAS = {
    "Agronomía": ("AB986-Malla-Curricular-de-la-E.-P.-Agronomia-vigente.pdf", 0),
    "Ingeniería Civil": ("AB987-Malla-Curricular-de-la-E.-P.-Ing.-Civil-vigente-2.pdf", 0),
    "Ingeniería Ambiental y Recursos Naturales": ("AB988-Malla-Curricular-de-la-E.-P.-de-Ing.-Ambiental-y-RR.NN_.-vigente.pdf", 0),
    "Ingeniería de Sistemas e Informática": ("AB989-Malla-Curricular-de-la-E.-P.-de-Ing.-de-Sistemas-e-Informatica-vigente.pdf", 0),
    "Estomatología": ("AB990-Malla-Curricular-de-la-E.-P.-de-Estomatologia-vigente.pdf", 0),
    "Enfermería": ("AB991-Malla-Curricular-de-la-E.-P.-de-Enfermeria-vigente.pdf", 0),
    "Contabilidad": ("AB992-Malla-Curricular-de-la-E.-P.-de-Contabilidad-vigente.pdf", 0),
    "Derecho": ("AB993-Malla-Curricular-de-la-E.-P.-de-Derecho-vigente.pdf", 0),
    # One document with a plan per specialty, in this order.
    "Educación Nivel Inicial": ("AB994-Malla-Curricular-de-la-E.-P.-de-Educacion-vigente.pdf", 0),
    "Educación Nivel Secundaria con la Especialidad en: Matemática e Informática":
        ("AB994-Malla-Curricular-de-la-E.-P.-de-Educacion-vigente.pdf", 1),
    "Educación Nivel Secundaria con la Especialidad en: Lengua Española y Quechua":
        ("AB994-Malla-Curricular-de-la-E.-P.-de-Educacion-vigente.pdf", 2),
    "Turismo, Hotelería y Gastronomía": ("AB995-Malla-Curricular-de-la-E.-P.-de-Turismo-Hosteleria-y-Gastronomia-vigente.pdf", 0),
}
ORDINALES = {o: i for i, o in enumerate("primer segundo tercer cuarto quinto sexto septimo octavo noveno decimo".split(), 1)} | {"setimo": 7, "curto": 4}
CATEGORIA = re.compile(r"AFG|AFP|AFE|AFF|AFC|AF|AAF|AI|APP|PPP")
# Civil's document prints words in pieces, with gaps as narrow as those between words.
ERRATAS = {
    "Resistenciade": "Resistencia de", "Construccionesde": "Construcciones de", "obraspublicas": "obras publicas",
    "evaluación de proyectos de": "evaluación de proyectos de inversión",
    "CONSERVACION Y APROVECHAMIENTO DE": "CONSERVACION Y APROVECHAMIENTO DE RECURSOS NATURALES",  # its third line is out of reach
}


def _alto(p: dict) -> float:
    return (p["top"] + p["bottom"]) / 2


def _unir(palabras_: list[dict]) -> str:
    """The name, line by line; pieces of a word printed apart ("Ma temática") are joined."""
    partes: list[str] = []
    antes = None
    for p in sorted(palabras_, key=lambda p: (round(_alto(p) / 5), p["x0"])):
        pegada = antes and abs(_alto(p) - _alto(antes)) < 3 and p["x0"] - antes["x1"] < 0.12 * (p["bottom"] - p["top"])
        partes = partes[:-1] + [partes[-1] + p["text"]] if pegada else partes + [p["text"]]
        antes = p
    nombre = re.sub(r"(?<=[a-záéíóúñ])(?=[A-ZÁÉÍÓÚÑ])", " ", " ".join(partes)).removeprefix("inversión ")
    for mal, bien in ERRATAS.items():
        nombre = re.sub(rf"{mal}$|{mal}(?= )(?!.*inversión)", bien, nombre)
    return nombre


def _renglones(pagina: list[dict]) -> list[list[dict]]:
    salida: list[list[dict]] = []
    for p in sorted(pagina, key=_alto):
        if salida and _alto(p) - _alto(salida[-1][0]) < 3.5:
            salida[-1].append(p)
        else:
            salida.append([p])
    return [sorted(r, key=lambda p: p["x0"]) for r in salida]


def _cursos(pagina: list[dict]) -> list[tuple[float, str, int]]:
    """Every row with category and credits: height, name and credits."""
    filas = []
    for c in pagina:
        numeros = sorted((p for p in pagina if p["x0"] >= c["x1"] and p["text"].isdigit() and abs(_alto(p) - _alto(c)) < 7), key=lambda p: p["x0"])
        if CATEGORIA.fullmatch(c["text"]) and len(numeros) > 2:
            codigo = [p for p in pagina if re.fullmatch(r"[A-Z]{2}\d{5,6}[A-Z]?", p["text"]) and p["x1"] < c["x0"] and abs(_alto(p) - _alto(c)) < 8]
            filas.append((_alto(c), codigo[0]["x1"] if codigo else 0.0, c["x0"], int(numeros[0]["text"])))
    izquierda = max((f[1] for f in filas), default=0)
    nombres = defaultdict(list)
    for p in pagina:
        cerca = [f for f in filas if (f[1] or izquierda) <= p["x0"] + 1 and p["x1"] <= f[2] + 1]
        if cerca and abs((f := min(cerca, key=lambda f: abs(f[0] - _alto(p))))[0] - _alto(p)) < 13:
            nombres[f].append(p)
    return [(f[0], _unir(nombres[f]), f[3]) for f in filas]


def leer(paginas: list[list[dict]]) -> list[tuple[list[tuple[int, str]], list[int]]]:
    """Each plan of the document: its courses with their cycle, and the cycles that add up to their printed credits."""
    planes_: list[tuple[list[tuple[int, str]], list[int]]] = []
    ciclo = creditos = 0
    for pagina in paginas:
        cursos = _cursos(pagina)
        hechos = [(alto, 1, nombre, c) for alto, nombre, c in cursos]
        for r in _renglones(pagina):
            texto = plano(" ".join(p["text"] for p in r))
            if (m := re.search(r"\b(\w+) ciclo\b", texto)) and (m[1] in ORDINALES or m[1].upper() in ROMANOS) or (
                    m := re.search(r"^ciclo ([ivx]+)$", texto)):
                hechos.append((_alto(r[0]), 0, texto, ORDINALES.get(m[1]) or ROMANOS[m[1].upper()]))
            elif re.match(r"(cursos |\w+ asignaturas )?electiv[oa]s\b", texto):
                hechos.append((_alto(r[0]), 0, texto, 0))
            elif re.fullmatch(r"(total )?\d+( \d+){1,3}", texto):
                hechos.append((_alto(r[0]), 2, texto, int(re.search(r"\d+", texto)[0])))
        for _, tipo, texto, n in sorted(hechos):
            if tipo == 0 and n == 1:
                planes_.append(([], []))
                ciclo, creditos = 1, 0
            elif tipo == 0:
                ciclo, creditos = (ciclo + 1 if n and ciclo else 0), 0
            elif ciclo and tipo == 1:
                planes_[-1][0].append((ciclo, re.sub(r"^asignaturas [IVX]+ CICLO |^ASIGNATURAS? ([IVX]+ |[A-ZÉ]+ )CICLO ", "", texto)))
                creditos += n
            elif ciclo and tipo == 2 and n == creditos and ciclo not in planes_[-1][1]:
                planes_[-1][1].append(ciclo)
    return [p for p in planes_ if len(p[0]) > 20]


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for programa, (archivo, cual) in CARRERAS.items():
            url = CARPETA + archivo
            leidos = leer(palabras(planes.descargar(url)))
            cursos, cierran = leidos[cual] if cual < len(leidos) else ([], [])
            if cierran != list(range(1, 13 if programa == "Derecho" else 11)):
                print(f"{programa}: solo cierran los ciclos {cierran}, no se carga", file=sys.stderr)
                continue
            quedan = materias(cursos)
            w.writerows(["PER", CODIGO, programa, "grado", (c + 1) // 2, f"ciclo {c}", n, url] for c, n in quedan)
            print(f"{programa}: {len(cursos)} filas, {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
