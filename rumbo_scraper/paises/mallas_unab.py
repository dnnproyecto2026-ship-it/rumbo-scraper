"""Plans of studies of the careers of the Universidad Andrés Bello (Chile, 20) whose grid page has another name than the registry's:
one page per mención (the plan is what the pages share, semester by semester), or a page with the career's name that `mallas_web` leaves
out for its slots.

    python -m rumbo_scraper.paises.mallas_unab CARPETA SALIDA.tsv      (CARPETA: the pages, NAME.html, downloaded one every 12 seconds)

Not here: electives, "Curso de Especialización", "Formación General", practices and titulación.
"""
from __future__ import annotations

import csv
import html
import re
import sys
from pathlib import Path

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://admision.unab.cl/malla/"
PROGRAMAS = {
    "INGENIERIA COMERCIAL": ["ingenieria-comercial"],
    "INGENIERIA EN ADMINISTRACION DE EMPRESAS": ["ingenieria-en-administracion-de-empresas"],
    "INGENIERIA EN CONSTRUCCION": ["ingenieria-en-construccion"],
    "INGENIERO EN MARINA MERCANTE": ["ingenieria-en-marina-mercante-mencion-cubierta", "ingenieria-en-marina-mercante-mencion-maquinas"],
    "NUTRICION Y DIETETICA": ["nutricion-y-dietetica-mencion-en-gestion-y-calidad"],
    "TECNOLOGIA MEDICA": ["tecnologia-medica-mencion-bioanalisis-clinico-inmunohematologia-y-medicina-transfusional",
                          "tecnologia-medica-mencion-imagenologia-y-fisica-medica",
                          "tecnologia-medica-mencion-morfofisiopatologia-y-citodiagnostico",
                          "tecnologia-medica-mencion-oftanmologia-y-optometria", "tecnologia-medica-mencion-otorrinolaringologia"],
}
NO_ES_MATERIA = re.compile(r"(?i)electiv|^curso de especializaci|^formaci[oó]n general|pr[aá]ctica|internado|t[ií]tulo|titulaci[oó]n|"
                           r"^permanencia en obra|^seminario de licenciatura|^ex[aá]men|^tesis|portafolio de proyecto")


def malla(pagina: str) -> dict[int, list[str]]:
    """{semester: its subjects} of a page that numbers its subjects one after the other; ValueError if the count does not close."""
    semestres: dict[int, list[str]] = {}
    numeros = []
    for clase, trozo in re.findall(r'class="malla-(semestre-titulo|asignatura-numero|asignatura-nombre)">(.*?)</', pagina, re.S):
        texto = " ".join(html.unescape(trozo).split())
        if clase == "semestre-titulo":
            if texto != f"Semestre {len(semestres) + 1}":
                raise ValueError(f"{texto} fuera de orden")
            semestres[len(semestres) + 1] = []
        elif clase == "asignatura-numero":
            numeros.append(texto)
        else:
            semestres[len(semestres)].append(texto)
    cuantas = sum(map(len, semestres.values()))
    if not cuantas or numeros != [str(n) for n in range(1, cuantas + 1)] or not all(all(ms) for ms in semestres.values()):
        raise ValueError("las materias no son las que la malla numera")
    return semestres


def comunes(mallas: list[dict[int, list[str]]]) -> list[tuple[int, str]]:
    return [(n, m) for n, materias in mallas[0].items() for m in materias
            if not NO_ES_MATERIA.search(m) and all(m in otra.get(n, []) for otra in mallas[1:])]


def main() -> None:
    carpeta = Path(sys.argv[1])
    with open(sys.argv[2], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(COLUMNAS)
        for programa, paginas in PROGRAMAS.items():
            try:
                plan = comunes([malla((carpeta / f"{p}.html").read_text(errors="ignore")) for p in paginas])
            except (OSError, ValueError) as error:
                print(f"{programa}: NO, {error}")
                continue
            print(f"{programa}: {len(plan)} materias de {len(paginas)} páginas")
            w.writerows(["CHL", "20", programa, "grado", (n + 1) // 2, f"semestre {n}", m, f"{BASE}{paginas[0]}/"] for n, m in plan)


if __name__ == "__main__":
    main()
