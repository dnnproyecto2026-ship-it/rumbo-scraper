"""Plans of studies of the Universidad de San Martín de Porres (SUNEDU 19), Facultad de Ingeniería y Arquitectura.

Each career has a page fia.usmp.edu.pe/plan-de-estudios-<carrera>/ whose cycles are iframes
(wp-content/planes-de-estudio/<carrera>/<SIGLA>-ciclo<N>.html), each a table Código | Asignaturas | Créditos | HT | HP |
Prerrequisito | Modalidad. A subject's source is the iframe of its cycle; the electives iframe is left out.

    python -m rumbo_scraper.paises.mallas_usmp SALIDA.tsv

writes the rows `planes cargar` reads. A career whose cycles are not 1..N (at least 6: new careers publish only their first), or any cycle empty, is not taken.
"""
from __future__ import annotations

import csv
import html
import re
import sys
import time
from pathlib import Path

from rumbo_scraper.paises import planes

INDICE = "https://fia.usmp.edu.pe/plan-de-estudios/"
PAGINA = "https://fia.usmp.edu.pe/plan-de-estudios-{}/"

# Address piece -> the program as the base names it (nivel grado).
PROGRAMAS = {
    "arquitectura": "Arquitectura",
    "ciberseguridad": "Ingeniería en Ciberseguridad y Análisis Forense Digital",
    "ciencia-de-datos": "Ingeniería en Ciencias de Datos",
    "civil": "Ingeniería Civil",
    "epca": "Ciencias Aeronáuticas",
    "industrial": "Ingeniería Industrial",
    "inteligencia-artificial": "Ingeniería en Inteligencia Artificial y Robótica",
    "sistemas": "Ingeniería de Computación y Sistemas",
}


def _bajar(url: str) -> str:
    try:
        return planes.descargar(url).read_text(errors="ignore")
    except Exception as error:  # one page that fails does not stop the others
        print(f"no se pudo leer {url}: {str(error)[:80]}", file=sys.stderr)
        return ""


def materias(tabla: str) -> list[str]:
    """The second cell of each body row: the subject's name."""
    cuerpo = tabla.split("<tbody", 1)[-1]
    nombres = []
    for fila in re.findall(r"<tr\b.*?</tr>", cuerpo, flags=re.S | re.I):
        celdas = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split())
                  for c in re.findall(r"<td\b[^>]*>(.*?)</td>", fila, flags=re.S | re.I)]
        if len(celdas) >= 2 and re.fullmatch(r"\d{6,}", celdas[0]) and celdas[1]:
            nombres.append(celdas[1])
    return nombres


def escribir(destino: Path) -> None:
    indice = _bajar(INDICE)
    tramos = sorted(set(re.findall(r'href="https://fia\.usmp\.edu\.pe/plan-de-estudios-([a-z0-9-]+)/"', indice)))
    filas = []
    for tramo in tramos:
        programa = PROGRAMAS.get(tramo)
        if not programa:
            print(f"sin programa en la base para {tramo}")
            continue
        pagina = _bajar(PAGINA.format(tramo))
        marcos = re.findall(r'<iframe src="(https://fia\.usmp\.edu\.pe/wp-content/planes-de-estudio/[^"]+?ciclo(\d+)\.html)"', pagina)
        ciclos: dict[int, tuple[str, list[str]]] = {}
        for url, n in marcos:
            time.sleep(1)
            ciclos[int(n)] = (url, materias(_bajar(url)))
        numeros = sorted(ciclos)
        if len(numeros) < 6 or numeros != list(range(1, len(numeros) + 1)) or not all(ms for _, ms in ciclos.values()):
            print(f"{tramo}: ciclos incompletos {numeros}, no se toma")
            continue
        print(f"{tramo:25} {len(numeros):2} ciclos {sum(len(ms) for _, ms in ciclos.values()):3} materias -> {programa}")
        for n in numeros:
            url, ms = ciclos[n]
            filas += [["PER", "19", programa, "grado", (n + 1) // 2, f"ciclo {n}", m, url] for m in dict.fromkeys(ms)]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
