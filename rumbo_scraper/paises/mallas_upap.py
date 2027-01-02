"""Plans of the Universidad Politécnica y Artística del Paraguay (UPAP), from its career pages.

Each page of upap.edu.py/carreras/ has a tab "Malla Curricular" with the subjects under the heading of their course
("PRIMER CURSO"), one per line. Electives, internships, supervised practices and the tutoring of
the final work are left out.

    python -m rumbo_scraper.paises.mallas_upap FOLDER REGISTRY.txt OUT.tsv

FOLDER holds the pages as <address of the career>.html, REGISTRY the names of the programmes of the registry, one per line.
"""

from __future__ import annotations

import csv
import html
import re
import sys
import unicodedata
from pathlib import Path

INSTITUCION = "universidad-politecnica-y-artistica-del-paraguay"
CURSOS = {"primer": 1, "primero": 1, "segundo": 2, "tercer": 3, "tercero": 3, "cuarto": 4, "quinto": 5, "sexto": 6}
CURSO = re.compile(r"(?i)^(primero?|segundo|tercero?|cuarto|quinto|sexto) (?:curso|año)\W*$")
FUERA = re.compile(r"(?i)^(optativ[ao]|electiv[ao]|pasant[ií]a|trabajo (final|de (grado|conclusi[oó]n))|tesis|tesina|internado|total|tutor[ií]a|pr[aá]cticas? externas? supervisadas?)\b")
NEXO = re.compile(r"(?<=\w )(De|Del|La|Las|Los|El|En|Y|E|Para|Por|Con|Al)(?= )")


def clave(texto: str) -> str:
    plano = unicodedata.normalize("NFD", texto.lower())
    return " ".join(re.sub(r"[^a-z0-9]+", " ", "".join(c for c in plano if unicodedata.category(c) != "Mn")).split())


def malla(pagina: str) -> list[tuple[int, str]]:
    """Year and name of each subject of the tab "Malla Curricular"; empty if a heading is not understood."""
    numero = re.search(r'data-tab-id="(\d+)"[^>]*><i[^>]*></i>\s*Malla', pagina)
    if not numero:
        return []
    for bloque in pagina.split("gdlr-core-tab-featurev-content-wrap gdlr-core-js")[1:]:
        if re.match(rf'[^>]*data-tab-id="{numero[1]}"', bloque):
            break
    else:
        return []
    texto = html.unescape(re.sub(r"<(?:br|/?p|/?div|/?li|/?h\d|/?tr|/?td)\b[^>]*>", "\n", bloque.split(">", 1)[1]))
    salida: list[tuple[int, str]] = []
    anio = 0
    for renglon in re.sub(r"<[^>]+>|<[^>]*$", "", texto).split("\n"):
        renglon = " ".join(renglon.split()).strip(" .")
        if not renglon:
            continue
        if m := CURSO.match(renglon):
            anio = CURSOS[m[1].lower()]
        elif anio and not FUERA.match(renglon):
            salida.append((anio, NEXO.sub(lambda c: c[0].lower(), renglon)))
    return list(dict.fromkeys(salida))


def main(argv: list[str]) -> int:
    carpeta, registro, destino = argv
    programas: dict[str, list[str]] = {}
    for nombre in Path(registro).read_text(encoding="utf-8").splitlines():
        programas.setdefault(clave(nombre), []).append(nombre)
    filas = []
    for archivo in sorted(Path(carpeta).glob("*.html")):
        nombres = programas.get(clave(archivo.stem), [])
        plan = malla(archivo.read_text(encoding="utf-8", errors="ignore"))
        print(archivo.stem, len(plan), [sum(a == n for a, _ in plan) for n in range(1, 7)], "" if nombres else "NO ESTÁ EN EL REGISTRO")
        for nombre in nombres:
            filas += [["PRY", INSTITUCION, nombre, "grado", a, "", m, f"https://upap.edu.py/carreras/{archivo.stem}/"] for a, m in plan]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        hoja = csv.writer(fh, delimiter="\t", lineterminator="\n")
        hoja.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        hoja.writerows(filas)
    print(len(filas), "filas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
