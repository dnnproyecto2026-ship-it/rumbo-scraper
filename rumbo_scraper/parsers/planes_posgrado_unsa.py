"""UNSa's postgraduate plans, as its faculties' own pages print them (2026-12-26).

Exactas (exactas.unsa.edu.ar) writes the subjects in a table headed "Asignatura" (the first one is the common trunk; the
tables after it are the orientations, one of which a student takes, left out), or as a list under "Asignaturas
Estructurales" and "Actividades de Investigación" (the optional workshops in between are left out). Salud
(fsalud.unsa.edu.ar) numbers each module or seminar ("3. Demografía") under "¿Cómo se compone el Plan de Estudios?", or,
for its doctorate, lists the common courses under "150 horas de Formación Básica". A page whose plan starts with the
modules of another career (the Maestría en Salud Pública starts with the Especialización's) gives nothing: what it prints
is not the whole plan.
"""
from __future__ import annotations

import re

from bs4 import BeautifulSoup

from rumbo_scraper.normalizers.text import comparison_key
from rumbo_scraper.parsers.planes_posgrado_sitios import _lineas_de_bloques

_HORAS = re.compile(r"\s*\(\s*\d+\s*(horas|hs\.?|h\.?)\s*\)$", re.I)
_NO_ES = re.compile(r"(?i)^(tesis|trabajo final|carga horaria|total)\b")


def _nombres(nombres: list[str]) -> list[str]:
    """Each name once, as printed; four at least, or the page is not a plan."""
    out, vistos = [], set()
    for n in nombres:
        n = " ".join(n.replace("\xa0", " ").split()).strip(" ;,")
        if not (3 < len(n) <= 160) or not n[0].isupper() or comparison_key(n) in vistos:
            continue
        vistos.add(comparison_key(n))
        out.append(n)
    return out if len(out) >= 4 else []


def _tabla_comun(soup) -> list[str]:
    """The first column of the first table headed "Asignatura", up to its total."""
    for tabla in soup.find_all("table"):
        filas = tabla.find_all("tr")
        if not filas:
            continue
        cabecera = filas[0].find(["th", "td"])
        if not cabecera or cabecera.get_text(" ", strip=True).lower() != "asignatura":
            continue
        out = []
        for fila in filas[1:]:
            celda = fila.find(["td", "th"])
            texto = celda.get_text(" ", strip=True) if celda else ""
            if re.match(r"(?i)carga horaria total|total\b", texto):
                break
            out.append(texto)
        return out
    return []


def _entre(lineas: list[str], desde: str, hasta: str) -> list[str]:
    out, dentro = [], False
    for l in lineas:
        if re.search(desde, l):
            dentro = True
            continue
        if dentro and re.search(hasta, l):
            dentro = False
            continue
        if dentro:
            out.append(l)
    return out


def plan_exactas_unsa(html: str) -> list[str]:
    soup = BeautifulSoup(html or "", "html.parser")
    materias = _tabla_comun(soup)
    if not materias:
        lineas = _lineas_de_bloques(html)
        materias = _entre(lineas, r"(?i)^asignaturas estructurales \(obligatorias\)$", r"(?i)^actividades de actualizaci[óo]n$")
        materias += _entre(lineas, r"(?i)^actividades de investigaci[óo]n$", r"(?i)^carga horaria$")
        materias = [m for m in materias if not re.match(r"(?i)^(cinco|dos|tres|\d+) asignaturas", m)]
    materias = [_HORAS.sub("", m).strip() for m in materias]
    return _nombres([m for m in materias if not _NO_ES.match(m)])


def plan_salud_unsa(html: str) -> list[str]:
    lineas = _lineas_de_bloques(html)
    inicio = next((i for i, l in enumerate(lineas) if re.search(r"(?i)(se compone|estructura) (el|del) plan de estudios", l)), None)
    if inicio is None:
        return []
    seccion = []
    for l in lineas[inicio + 1:]:
        if re.match(r"(?i)^(requisitos|documentaci[óo]n|¿ten[ée]s dudas|¿tienes dudas)", l):
            break
        seccion.append(l)
    if any(re.search(r"(?i)^m[óo]dulos? i y ii\b", l) for l in seccion):
        return []
    numeradas = [m.group(1) for l in seccion if (m := re.match(r"^\d{1,2}\.\s+(.+)$", l))]
    if not numeradas:
        numeradas = _entre(seccion, r"(?i)^\d+ horas de formaci[óo]n b[áa]sica", r"(?i)^\d+ horas de formaci[óo]n espec[íi]fica")
    # A row's hours follow its name: "40 h." or a bare "30" (two or three digits: "Diabetes Mellitus tipo 1" keeps its 1).
    numeradas = [re.sub(r"\s+\d{2,3}$", "", h) if (h := re.sub(r"\s+\d+\s*hs?\.?$", "", m)) == m else h for m in numeradas]
    numeradas = [re.sub(r"\.+$", "", m).strip() for m in numeradas]
    return _nombres([m for m in numeradas if not _NO_ES.match(m)])


def plan_unsa(html: str) -> list[str]:
    """The reader for whichever UNSa faculty printed the page (its <base> or links name the host)."""
    if "fsalud.unsa.edu.ar" in (html or "")[:3000]:
        return plan_salud_unsa(html)
    return plan_exactas_unsa(html) or plan_salud_unsa(html)
