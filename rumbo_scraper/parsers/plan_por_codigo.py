"""The subjects of a plan whose table numbers each subject under a code.

UNDAV's plans (Licenciatura en Diseño Industrial) put a code before each
subject ("01", "Introducción al Diseño"), and head every four-month term with
its ordinal: "PRIMER CUATRIMESTRE", or "SEGUNDO AÑO" over "TERCER
CUATRIMESTRE" in one cell. A row without a code is a term's total, the
electives' block or a heading, and is not read.

A plan is read only when its codes run without a gap or repeat from 1 to the
last one: a row the table extraction drops would be a subject missing from the
plan, and a plan with a subject missing is worse than none. The electives'
block comes after "Total de la carrera", and its codes are not read.

The year is the document's: term n is year ceil(n / 2).
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Iterable

_ORDINAL = {
    "primer": 1, "primero": 1, "segundo": 2, "tercer": 3, "tercero": 3, "cuarto": 4,
    "quinto": 5, "sexto": 6, "septimo": 7, "octavo": 8, "noveno": 9, "decimo": 10,
}
# "Primer Cuatrimestre", "PRIMER AÑO\nPRIMER CUATRIMESTRE" (year and term in one cell).
_TERMINO = re.compile(r"(?:\w+ ano )?(" + "|".join(_ORDINAL) + r") cuatrimestre")
_CODIGO = re.compile(r"^\d{1,2}$")
_NUMERO = re.compile(r"^[\d\s\-–.,]*$")
_FIN = re.compile(r"^total\b.*\bde la carrera")
_OPTATIVA = re.compile(r"optativ|itinerario", re.I)
# The table's "Régimen" column, glued to the name when the cell is extracted ("Física Cuatrimestral").
_REGIMEN = re.compile(r"\s+(cuatrimestral|anual)$", re.I)


def _plano(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sin_tildes.lower().split())


def leer_filas(filas: Iterable[list[str | None]]) -> list[tuple[str, int]]:
    """(subject, year) for each compulsory subject, from the rows of the plan's
    tables in the order of the document. Empty when the codes do not run whole."""
    materias: list[tuple[str, int]] = []
    codigos: list[int] = []
    anio: int | None = None
    for fila in filas:
        celdas = [" ".join((c or "").split()) for c in fila]
        llenas = [c for c in celdas if c]
        if not llenas:
            continue
        primera = _plano(llenas[0])
        if _FIN.match(primera):
            break
        if primera.startswith("total"):
            continue
        if len(llenas) == 1:
            termino = _TERMINO.fullmatch(primera)
            if termino:
                anio = (_ORDINAL[termino.group(1)] + 1) // 2
            continue
        if not _CODIGO.match(celdas[0]) or anio is None:
            continue
        codigos.append(int(celdas[0]))
        nombre = " ".join(c for c in celdas[1:] if c and not _NUMERO.match(c))
        nombre = _REGIMEN.sub("", nombre)
        if nombre and not _OPTATIVA.search(nombre):
            materias.append((nombre, anio))

    if not codigos or sorted(codigos) != list(range(1, len(codigos) + 1)):
        return []
    return materias


def leer_pdf(archivo: str | Path) -> list[tuple[str, int]]:
    import pdfplumber

    filas: list[list[str | None]] = []
    with pdfplumber.open(str(archivo)) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                filas.extend(tabla)
    return leer_filas(filas)
