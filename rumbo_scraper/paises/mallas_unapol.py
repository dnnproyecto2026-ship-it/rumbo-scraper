"""Study plans of the Facultad Politécnica (Universidad Nacional de Asunción), from its career pages.

    python -m rumbo_scraper.paises.mallas_unapol CARPETA SALIDA.tsv      # CARPETA: the pages, CODE.html

A page prints each semester's heading over its subjects. The careers with a new plan print it first, in tabs (one per semester; in
Electrónica the first four are common and each orientation has its own tab): that plan, the one new students take, is the one read."""

from __future__ import annotations

import csv
import html
import re
import sys
from pathlib import Path

INSTITUCION = "universidad-nacional-de-asuncion"
SITIO = "https://www.pol.una.py/carreras/{}/"
SANLO = "San Lorenzo"
CARRERAS = {
    "iae": ("Ingeniería Aeronáutica", ""), "icm": ("Ingeniería en Ciencias de los Materiales", ""), "iel": ("Ingeniería en Electricidad", ""),
    "ien": ("Ingeniería en Energía", ""), "isp": ("Ingeniería en Sistemas de Producción", ""),
    "lca": ("Licenciatura en Ciencias Atmosféricas", ""), "lci": ("Licenciatura en Ciencias de la Información", ""),
    "lel": ("Licenciatura en Electricidad", SANLO),
}
ORIENTACIONES = {
    "Control Industrial": "Ingeniería en Electrónica Énfasis: Control Industrial",
    "Electrónica Médica": "Ingeniería en Electrónica Énfasis: Electrónica Medica",
    "Mecatrónica": "Ingeniería en Electrónica Énfasis: Mecatrónica",
    "Teleprocesamiento": "Ingeniería en Electrónica Énfasis: Teleprocesamiento de Información",
}
ORDINALES = ("primer", "segundo", "tercer", "cuarto", "quinto", "sexto", "septimo", "octavo", "noveno", "decimo")
FUERA = re.compile(r"(?i)^(optativas?|electivas?)\b|^trabajo (final )?de grado")
ERRATAS = {"Algebra Lineal": "Álgebra Lineal", "Álgebra Líneal": "Álgebra Lineal", "Calculo II": "Cálculo II", "Geometria Análitica": "Geometría Analítica",
           "Métodos Númericos": "Métodos Numéricos", "Análisis de Circuitos Eléctricos ll": "Análisis de Circuitos Eléctricos II",
           "Teoria de Circuitos": "Teoría de Circuitos", "Física del Solido": "Física del Sólido", "Fisica vII": "Física VII"}


def semestre(texto: str) -> int | None:
    """9 for "NOVENO Semestre"; None for anything else."""
    plano = texto.lower().translate(str.maketrans("áéíóú", "aeiou"))
    hallado = re.match(r"(\w+) semestre\b", plano)
    return ORDINALES.index(hallado[1]) + 1 if hallado and hallado[1] in ORDINALES else None


def lineas(trozo: str) -> list[str]:
    trozo = re.sub(r"<(script|style)\b.*?</\1>", " ", trozo, flags=re.S)
    return [" ".join(t.split()) for t in html.unescape(re.sub(r"<[^>]+>", "\n", trozo)).splitlines() if t.strip(" \u200b\xa0")]


def materias(textos: list[str], numero: int | None = None) -> list[tuple[int, str]]:
    """(year, subject) of the lines: each one under the last semester heading, or under `numero` in a tab of one semester."""
    salida = []
    for texto in textos:
        if re.match(r"(?i)(optativas|electivas|director de la|programas? de)$", texto):
            break
        if semestre(texto):
            numero = semestre(texto)
        elif numero and not FUERA.match(texto) and len(re.sub(r"\W", "", texto)) > 3:
            nombre = texto.strip(" .")
            salida.append(((numero + 1) // 2, ERRATAS.get(nombre, nombre)))
    return salida


def pestanias(pagina: str) -> list[tuple[str, str]]:
    """(title, content) of the tabs of the plan in force; [] for a page that does not use them."""
    titulos = {m[1]: " ".join(lineas(m[2])) for m in re.finditer(r'<button id="e-n-tab-title-(\d+)"[^>]*>(.*?)</button>', pagina, re.S)}
    cortes = [(m.start(), m[1]) for m in re.finditer(r'<div[^>]*id="e-n-tab-content-(\d+)"', pagina)]
    finales = [inicio for inicio, _ in cortes[1:]] + [len(pagina)]
    return [(titulos.get(clave, ""), pagina[inicio:fin].partition(">")[2]) for (inicio, clave), fin in zip(cortes, finales)]


def leer(pagina: str) -> dict[str, list[tuple[int, str]]]:
    """The plan, by orientation ("" when the career has none)."""
    comunes, ramas = [], {}
    for titulo, contenido in pestanias(pagina):
        if semestre(titulo):
            comunes += materias(lineas(contenido), semestre(titulo))
        elif titulo.startswith("Orientación en"):
            ramas[titulo[len("Orientación en "):]] = materias(lineas(contenido))
    if ramas:
        return {rama: comunes + propias for rama, propias in ramas.items()}
    if comunes:
        return {"": comunes}
    textos = lineas(pagina)
    return {"": materias(textos[next(i for i, t in enumerate(textos) if semestre(t) == 1):])}


def main(argv: list[str]) -> int:
    carpeta, salida = Path(argv[0]), []
    for codigo in [*CARRERAS, "iek"]:
        for rama, plan in leer((carpeta / f"{codigo}.html").read_text(errors="ignore")).items():
            programa, sede = CARRERAS[codigo] if not rama else (next(p for clave, p in ORIENTACIONES.items() if rama.startswith(clave)), "")
            plan = list(dict.fromkeys(plan))
            print(f"{codigo} {programa}: {len(plan)}", [sum(a == n for a, _ in plan) for n in range(1, 6)])
            salida += [["PRY", INSTITUCION, programa, "grado", str(a), "", m, SITIO.format(codigo), "", sede] for a, m in plan]
    with open(argv[1], "w", encoding="utf-8", newline="") as fh:
        hoja = csv.writer(fh, delimiter="\t", lineterminator="\n")
        hoja.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url modalidad sede".split())
        hoja.writerows(salida)
    print(len(salida), "filas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
