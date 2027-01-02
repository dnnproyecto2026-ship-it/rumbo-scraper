"""Plans of studies of the Facultad de Medicina of the Universidad de la República (Uruguay): the careers of its school
of medical technology, from each one's "plan de estudio" page.

    python -m rumbo_scraper.paises.mallas_udelar_fmed SALIDA.tsv

The page is one table: a row with the year, a heading row, a row per subject (name, four columns of hours, when it is
taken) and a row "Total" that closes the year; the rows of one cell between them name a cycle. A plan enters only when
its years are whole and in order, as many as expected, and in each one the hours of its subjects add up to its "Total".
"""
from __future__ import annotations

import csv
import html
import re
import sys

from rumbo_scraper.paises import planes

PAIS, CODIGO = "URY", "universidad-de-la-republica"
BASE = "https://www.fmed.edu.uy/ensenanza/carreras-de-grado/{}/plan-de-estudio"
# (programme, level) in the base: (its page, its years)
FUENTES: dict[tuple[str, str], tuple[str, int]] = {
    ("Licenciatura en Fisioterapia", "grado"): ("licenciatura-en-fisioterapia", 4),
    ("Licenciatura en Fonoaudiología", "grado"): ("licenciatura-en-fonoaudiologia", 4),
    ("Licenciatura en Imagenología", "grado"): ("licenciatura-en-imagenologia", 4),
    ("Licenciatura en Instrumentación Quirúrgica", "grado"): ("licenciatura-en-instrumentacion-quirurgica", 4),
    ("Licenciatura en Laboratorio Clínico", "grado"): ("licenciatura-en-laboratorio-clinico", 4),
    ("Licenciatura en Neumocardiología", "grado"): ("licenciatura-en-neumocardiologia", 4),
    ("Licenciatura en Neurofisiología Clínica", "grado"): ("licenciatura-en-neurofisiologia-clinica", 4),
    ("Licenciatura en Oftalmología", "grado"): ("licenciatura-en-oftalmologia", 4),
    ("Licenciatura en Psicomotricidad", "grado"): ("licenciatura-en-psicomotricidad", 4),
    ("Licenciatura en Registros Médicos", "grado"): ("licenciatura-en-registros-medicos", 4),
    ("Licenciatura en Terapia Ocupacional", "grado"): ("licenciatura-en-terapia-ocupacional", 4),
    ("Obstetra Partera", "grado"): ("obstetra-parterao", 4),
    ("Tecnicatura en Anatomía Patológica", "tecnicatura"): ("tecnicatura-en-anatomia-patologica", 3),
    ("Tecnólogo en Cosmetología Médica", "tecnicatura"): ("tecnicatura-en-cosmetologia-medica", 3),
    ("Tecnicatura en Hemoterapia", "tecnicatura"): ("tecnicatura-en-hemoterapia", 3),
    ("Tecnicatura en Podología", "tecnicatura"): ("tecnicatura-en-podologia", 3),
    ("Tecnicatura en Radioisótopos", "tecnicatura"): ("tecnicatura-en-radioisotopos", 3),
    ("Tecnicatura en Radioterapia", "tecnicatura"): ("tecnicatura-en-radioterapia", 3),
}
ORDEN = ["primer", "segundo", "tercer", "cuarto", "quinto", "sexto"]


def filas_de_tabla(pagina: str) -> list[list[str]]:
    pagina = re.sub(r"<!--.*?-->", " ", pagina, flags=re.S)
    return [[" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in re.findall(r"<t[dh]\b.*?</t[dh]>", f, re.S)]
            for f in re.findall(r"<tr\b.*?</tr>", pagina, re.S)]


def _horas(texto: str) -> float | None:
    texto = texto.replace(" ", "").replace(".", "").replace(",", ".")
    return float(texto) if re.fullmatch(r"\d+(?:\.\d+)?", texto) else None


def malla(pagina: str) -> tuple[dict[int, list[tuple[str, str]]], str]:
    """({year: [(subject, when)]}, "") or ({}, why not)."""
    anios: dict[int, list[tuple[str, str]]] = {}
    suma, abierto = 0.0, None
    for fila in filas_de_tabla(pagina):
        nombre = fila[0] if fila else ""
        if m := re.fullmatch(r"(?i)(\w+) año", nombre):
            if m.group(1).lower() not in ORDEN or abierto is not None:
                return {}, f"año sin cerrar antes de {nombre}"
            abierto, suma = ORDEN.index(m.group(1).lower()) + 1, 0.0
            if abierto != len(anios) + 1:
                return {}, f"{nombre} fuera de orden"
            anios[abierto] = []
        elif len(fila) < 6 or nombre == "Materia" or not nombre:
            continue
        elif abierto is None:
            return {}, f"materia fuera de un año: {nombre}"
        elif nombre == "Total":
            if _horas(fila[4]) is None or abs(_horas(fila[4]) - suma) > 0.5:
                return {}, f"año {abierto}: el total dice {fila[4]} y suma {suma}"
            abierto = None
        else:
            if _horas(fila[4]) is None:
                return {}, f"horas ilegibles: {fila}"
            suma += _horas(fila[4])
            anios[abierto].append((nombre, fila[5]))
    if abierto is not None or not all(anios.values()):
        return {}, "un año quedó abierto o vacío"
    return anios, ""


def filas_de(programa: str, nivel: str, pagina: str, cuantos: int, url: str) -> tuple[list[list], str]:
    anios, motivo = malla(pagina)
    if not motivo and len(anios) != cuantos:
        motivo = f"{len(anios)} años, se esperaban {cuantos}"
    if motivo:
        return [], motivo
    vistas: set[str] = set()
    return [[PAIS, CODIGO, programa, nivel, a, cuando.lower(), n, url] for a, ms in anios.items() for n, cuando in ms
            if not (n.lower() in vistas or vistas.add(n.lower()))], ""


def main(argv: list[str]) -> None:
    todas = []
    for (programa, nivel), (pagina, cuantos) in FUENTES.items():
        url = BASE.format(pagina)
        filas, motivo = filas_de(programa, nivel, planes.descargar(url).read_text("utf-8", "ignore"), cuantos, url)
        print(f"{programa:45} {len(filas):3} {motivo}")
        todas += filas
    with open(argv[0], "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow(planes.COLUMNAS)
        escritor.writerows(todas)
    print(f"{len(todas)} filas")


if __name__ == "__main__":
    main(sys.argv[1:])
