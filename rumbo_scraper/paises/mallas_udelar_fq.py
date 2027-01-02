"""Plans of studies of the Facultad de Química of the Universidad de la República (Uruguay), from the "damero sugerido"
(the suggested grid, by semester) its council approves for each career, a PDF the career's page links.

    python -m rumbo_scraper.paises.mallas_udelar_fq SALIDA.tsv

The grid is a table of two semesters side by side: name and credits, name and credits. A name whose cell the page break
cuts goes on in the next row, without credits. A plan enters only with its semesters whole and in order, as many as
expected, each subject with its credits and, where the grid declares a semester's total, the sum equal to it. The slots
("Optativas y/o electivas") are not subjects. "Químico" is read without orientation, the plan its page lists as such;
"Licenciatura en Tecnologías de la Química" has one grid per orientation and is left out.
"""
from __future__ import annotations

import csv
import re
import sys

from rumbo_scraper.paises import planes

PAIS, CODIGO = "URY", "universidad-de-la-republica"
BASE = "https://www.fq.edu.uy/sites/default/files/carreras/"
# (programme, level) in the base: (its grid, its semesters)
FUENTES: dict[tuple[str, str], tuple[str, int]] = {
    ("Química Farmacéutica", "grado"): ("quimico-farmaceutico-damero-plan-2026.pdf", 10),
    ("Bioquímico Clínico", "grado"): ("bioquimico-clinico-res-112-cfq-2026.pdf", 10),
    ("Químico", "grado"): ("quimico-sin-orientacion-res-112-cfq-2026.pdf", 10),
    ("Licenciatura en Química", "grado"): ("licenciatura-quimica-res-112-cfq-2026.pdf", 8),
    ("Técnico Bach. en Cs.químicas", "tecnicatura"): ("tecnico-bachiller-ciencias-quimicas-res-112-cfq-2026.pdf", 5),
}
ORDEN = ["primer", "segundo", "tercer", "cuarto", "quinto", "sexto", "séptimo", "octavo", "noveno", "décimo"]
_TITULO = re.compile(r"(?i)(" + "|".join(ORDEN) + r") semestre")
_HUECO = re.compile(r"(?i)\b(?:optativas|electivas|AVM)\b")
_MITAD = re.compile(r"(?i)\s*\((?:1er|2do)?\.?\s*hemisemestr(?:e|al)\)")


def malla(tablas: list[list[list[str | None]]]) -> dict[int, list[str]]:
    """{semester: its subjects} from the grid's tables; {} when something in it does not close."""
    semestres: dict[int, list[list]] = {}
    actual: dict[int, int | None] = {0: None, 2: None}
    for tabla in tablas:
        for fila in tabla:
            if len(fila) != 4:
                return {}
            for lado in (0, 2):
                nombre, creditos = (" ".join((c or "").split()) for c in fila[lado:lado + 2])
                if not nombre:
                    continue
                if m := _TITULO.fullmatch(nombre):
                    actual[lado] = ORDEN.index(m.group(1).lower()) + 1
                    if actual[lado] in semestres:
                        return {}
                    semestres[actual[lado]] = []
                    continue
                numero = re.fullmatch(r"(\d+)(?: créditos)?", creditos)
                if actual[lado] is None or _HUECO.search(nombre):
                    continue
                materias = semestres[actual[lado]]
                if nombre.lower() == "total obligatorias":
                    if not numero or int(numero.group(1)) != sum(c for _, c in materias):
                        return {}
                elif numero:
                    materias.append([nombre, int(numero.group(1))])
                elif materias and materias[-1][0].count("(") > materias[-1][0].count(")"):
                    materias[-1][0] += " " + nombre  # the cell the page break cut
                else:
                    return {}
    if sorted(semestres) != list(range(1, len(semestres) + 1)) or not all(semestres.values()):
        return {}
    return {s: [re.sub(r"(?<=\w)- (?=[A-ZÁÉÍÓÚ])", " - ", _MITAD.sub("", n)) for n, _ in semestres[s]] for s in sorted(semestres)}


def filas_de(programa: str, nivel: str, tablas: list, cuantos: int, url: str) -> list[list]:
    grilla = malla(tablas)
    if len(grilla) != cuantos:
        return []
    vistas: set[str] = set()
    return [[PAIS, CODIGO, programa, nivel, (s + 1) // 2, f"semestre {s}", n, url]
            for s, nombres in grilla.items() for n in nombres if not (n.lower() in vistas or vistas.add(n.lower()))]


def main(argv: list[str]) -> None:
    import pdfplumber

    todas = []
    for (programa, nivel), (archivo, cuantos) in FUENTES.items():
        with pdfplumber.open(planes.descargar(BASE + archivo)) as pdf:
            tablas = [t for pagina in pdf.pages for t in pagina.extract_tables()]
        filas = filas_de(programa, nivel, tablas, cuantos, BASE + archivo)
        print(f"{programa:32} {len(filas)} materias")
        todas += filas
    with open(argv[0], "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow(planes.COLUMNAS)
        escritor.writerows(todas)
    print(f"{len(todas)} filas")


if __name__ == "__main__":
    main(sys.argv[1:])
