"""Readers of La Rioja's curricular designs."""
from __future__ import annotations

import re

_ANIO = {"PRIMER": 1, "SEGUNDO": 2, "TERCER": 3, "CUARTO": 4}
_TITULO_ANIO = re.compile(r"^\s*(PRIMER|SEGUNDO|TERCER|CUARTO) AÑO\s*$")
# "UNIDAD CURRICULAR: Filosofía"; Lingüística I is headed "DENOMINCACIÓN:" (sic).
_UNIDAD = re.compile(r"^\s*(?:UNIDAD CURRICULAR|DENOMINC?ACI[ÓO]N)\s*:\s*(.+?)\s*$")
_EDI = re.compile(r"(?i)^espacio de definici[óo]n institucional$")


def plan_la_rioja_unidades(texto: str) -> list[tuple[str, int]]:
    """La Rioja's designs of 2014 (Res. 1064/14, Lengua y Literatura): after the structure table, whose three fields
    run side by side, each unit is presented under its year ("PRIMER AÑO" ... "CUARTO AÑO") headed "UNIDAD CURRICULAR:",
    a name that may run on to the next line before its "FORMATO:". The index's own "PRIMER AÑO ... Pág. 34" lines are
    not year titles. The institutional spaces (E.D.I.) are left out. Taken only with the four years in order."""
    lineas = texto.splitlines()
    materias: list[tuple[str, int]] = []
    anio, vistos = 0, []
    for i, linea in enumerate(lineas):
        titulo = _TITULO_ANIO.match(linea)
        if titulo:
            anio = _ANIO[titulo[1]]
            vistos.append(anio)
            continue
        unidad = _UNIDAD.match(linea)
        if not unidad or not anio:
            continue
        nombre = unidad[1]
        siguiente = lineas[i + 1].strip() if i + 1 < len(lineas) else ""
        if siguiente and not siguiente.upper().startswith("FORMATO"):
            nombre += " " + siguiente
        nombre = " ".join(nombre.split())
        if not _EDI.match(nombre):
            materias.append((nombre, anio))
    return materias if vistos == [1, 2, 3, 4] else []
