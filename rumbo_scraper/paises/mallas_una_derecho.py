"""Study plan of Derecho (Universidad Nacional de Asunción), from the tables of the faculty's page, one per semester.

    python -m rumbo_scraper.paises.mallas_una_derecho PAGINA.html SALIDA.tsv

The subjects marked "(*)" are the electives, of which a student takes some; they are left out."""

from __future__ import annotations

import csv
import html
import re
import sys

URL = "https://der.una.py/transparencia/informacion-de-la-carrera/"
ORDINALES = ("primer", "segundo", "tercer", "cuarto", "quinto", "sexto", "septimo", "octavo", "noveno", "decimo", "undecimo", "duodecimo")


def limpio(trozo: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", trozo)).split())


def leer(pagina: str) -> list[tuple[int, str]]:
    """(year, subject); a table counts only under a heading that names its semester."""
    salida, semestre = [], None
    for m in re.finditer(r"<h\d[^>]*>(.*?)</h\d>|<summary[^>]*>(.*?)</summary>|<tr[^>]*>(.*?)</tr>", pagina, re.S):
        if m[3] is None:
            hallado = re.fullmatch(r"(\w+) semestre", limpio(m[1] or m[2] or "").lower().translate(str.maketrans("áéíóú", "aeiou")))
            semestre = ORDINALES.index(hallado[1]) + 1 if hallado and hallado[1] in ORDINALES else None
            continue
        celdas = [limpio(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", m[3], re.S)]
        if semestre and len(celdas) > 4 and celdas[1] and celdas[1] != "Asignatura" and not celdas[1].startswith("(*)"):
            salida.append(((semestre + 1) // 2, celdas[1]))
    return salida


def main(argv: list[str]) -> int:
    plan = leer(open(argv[0], encoding="utf-8", errors="ignore").read())
    print(len(plan), [sum(a == n for a, _ in plan) for n in range(1, 7)])
    with open(argv[1], "w", encoding="utf-8", newline="") as fh:
        hoja = csv.writer(fh, delimiter="\t", lineterminator="\n")
        hoja.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        hoja.writerows(["PRY", "universidad-nacional-de-asuncion", "Derecho", "grado", a, "", m, URL] for a, m in plan)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
