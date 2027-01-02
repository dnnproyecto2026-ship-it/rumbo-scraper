"""Plan of Farmacia y Bioquímica of the Universidad Nacional de Trujillo (SUNEDU 4), from the tables of its faculty's page (one per cycle).

    python -m rumbo_scraper.paises.mallas_unitru_farmacia SALIDA.tsv
"""
from __future__ import annotations

import csv
import html
import re
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_transparencia_peru import ROMANOS, materias

URL = "https://facfar.unitru.edu.pe/escuela"
FUERA = re.compile(r"(?i)\(EL\)|electiv|seminario de tesis|pr[aá]ctica preprofesional")


def leer(pagina: str) -> list[tuple[int, str]]:
    """The compulsory courses with their cycle: rows of cycle, course, type, hours, credits and requirement."""
    cursos = []
    for fila in re.findall(r"<tr[^>]*>(.*?)</tr>", pagina, re.S):
        celdas = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in re.findall(r"<td[^>]*>(.*?)</td>", fila, re.S)]
        if len(celdas) >= 7 and celdas[0] in ROMANOS and not FUERA.search(celdas[1]):
            cursos.append((ROMANOS[celdas[0]], celdas[1]))
    return cursos


def main(destino: str) -> None:
    quedan = [(c, con_acentos(n).replace("farmacotecnicas", "farmacotécnicas")) for c, n in materias(leer(planes.descargar(URL).read_text(encoding="utf-8", errors="ignore")))]
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        w.writerows(["PER", "4", "Farmacia y Bioquímica", "grado", (c + 1) // 2, f"ciclo {c}", n, URL] for c, n in quedan)
    print(f"Farmacia y Bioquímica: {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
