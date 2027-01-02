"""Plans of the Universidad Privada de Huancayo Franklin Roosevelt, from the grid written on each career's page (uroosevelt.edu.pe).

The page prints the grid as a carousel: the number of each cycle and under it one item per course. There may be a second copy for phones,
which must say the same.

    python -m rumbo_scraper.paises.mallas_roosevelt CODIGO SALIDA.tsv "slug=Programa del registro" ...
"""
from __future__ import annotations

import csv
import html
import re
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import materias

URL = "https://www.uroosevelt.edu.pe/portal/{}/"

# Misprints of the pages.
ERRATAS = {"Informatica": "Informática", "Emprendiemiento": "Emprendimiento", "Metodos": "Métodos", "Administación": "Administración", "Liderazco": "Liderazgo",
           "Ingles": "Inglés", "Bussines": "Business", "Estratégia": "Estrategia"}
FUERA = re.compile(r"(?i)^(actividades formativas|electivo|internado|externado|elaboración de tesis|trabajo de investigación de tesis|investigación iii: tesis|proyecto de tesis)")


def leer(pagina: str) -> list[list[tuple[int, str]]]:
    """The copies of the grid on the page, each one as (cycle, course)."""
    desde = pagina.upper().find("MALLA CURRICULAR")
    copias: list[list[tuple[int, str]]] = []
    ciclo = 0
    for numero, curso in re.findall(r"<strong>\s*(\d\d)\s*</strong>|<h4[^>]*>(.*?)</h4>", pagina[max(desde, 0):], flags=re.S):
        if numero:
            if int(numero) == 1:
                copias.append([])
            elif not copias or int(numero) != ciclo + 1:
                break
            ciclo = int(numero)
        elif copias:
            nombre = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", curso)).split()).rstrip(" .")
            if nombre:
                copias[-1].append((ciclo, nombre))
    return copias


def main(codigo: str, destino: str, programas: dict[str, str]) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for slug, programa in programas.items():
            url = URL.format(slug)
            copias = leer(planes.descargar(url).read_text(encoding="utf-8", errors="ignore"))
            if not copias or any(c != copias[0] for c in copias):
                print(f"{programa}: las copias de la malla no coinciden, no se carga", file=sys.stderr)
                continue
            quedan = materias([(c, re.sub(r"\w+", lambda m: ERRATAS.get(m[0], m[0]), n)) for c, n in copias[0] if not FUERA.match(n)])
            w.writerows(["PER", codigo, programa, "grado", (c + 1) // 2, f"ciclo {c}", n, url] for c, n in quedan)
            print(f"{programa}: {max(c for c, _ in quedan)} ciclos, {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], dict(a.split("=", 1) for a in sys.argv[3:]))
