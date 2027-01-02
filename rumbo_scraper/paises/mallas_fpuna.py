"""Study plans of the Facultad Politécnica (Universidad Nacional de Asunción), from the "Programa de Estudios" list of each degree's page on pol.una.py.

    python -m rumbo_scraper.paises.mallas_fpuna PAGINAS_DIR SALIDA.tsv

The page lists one semester heading ("Primer Semestre" ...) followed by its subjects, up to the director's name.
Only degrees with a single plan are read: the pages of Ciencias Informáticas and Gestión de la Hospitalidad split
the last semesters by emphasis, and the record in the base is one program for all of them, so they are left out."""

from __future__ import annotations

import csv
import html
import re
import sys
from pathlib import Path

ORDINALES = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5, "sexto": 6, "septimo": 7, "séptimo": 7, "octavo": 8, "noveno": 9, "decimo": 10, "décimo": 10}
# page slug -> program name in the base
CARRERAS = {"lel": "Licenciatura en Electricidad"}


def lineas(pagina: str) -> list[str]:
    s = re.sub(r"<script.*?</script>|<style.*?</style>", "", pagina, flags=re.S)
    s = re.sub(r"<(br|/p|/li|/tr|/h\d|/div|/td|/th)[^>]*>", "\n", s)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return [" ".join(linea.split()) for linea in s.split("\n") if linea.strip()]


def leer(pagina: str) -> list[tuple[int, str]]:
    """(year, subject) of the list between "Programa de Estudios" and the director."""
    salida, semestre, activo = [], None, False
    for linea in lineas(pagina):
        if linea == "Programa de Estudios":
            activo = True
            continue
        if not activo:
            continue
        if linea.startswith(("Director", "Directora", "Se parte")):
            break
        hallado = re.fullmatch(r"(\w+) [Ss]emestre", linea)
        if hallado and hallado[1].lower() in ORDINALES:
            semestre = ORDINALES[hallado[1].lower()]
        elif semestre:
            salida.append(((semestre + 1) // 2, linea))
    return salida


def main(argv: list[str]) -> int:
    carpeta, filas = Path(argv[0]), []
    for slug, programa in CARRERAS.items():
        plan = leer((carpeta / f"{slug}.html").read_text(encoding="utf-8", errors="replace"))
        print(programa, len(plan), [sum(a == n for a, _ in plan) for n in range(1, 6)])
        url = f"https://www.pol.una.py/carreras/{slug}/"
        filas += [["PRY", "universidad-nacional-de-asuncion", programa, "grado", a, "", m, url] for a, m in plan]
    with open(argv[1], "w", encoding="utf-8", newline="") as fh:
        hoja = csv.writer(fh, delimiter="\t", lineterminator="\n")
        hoja.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        hoja.writerows(filas)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
