"""Plans of the Universidad Privada del Este (UPE, Paraguay), copied by hand from the grid PDFs its career pages link.

The grids are drawn in many ways (semester columns, year rows, subject codes), so they are kept as text in
data/paises/paraguay/upe_transcriptas.txt; this turns that file into the loader's TSV.

    python -m rumbo_scraper.paises.mallas_upe SALIDA.tsv
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path
from urllib.parse import quote

INSTITUCION = "universidad-privada-del-este"
BASE = "https://www.upe.edu.py/docs/carreras/"
TRANSCRIPTAS = Path(__file__).parents[2] / "data/paises/paraguay/upe_transcriptas.txt"


def nivel_de(programa: str) -> str:
    for prefijo, nivel in (("Maestr", "maestria"), ("Especializ", "especializacion")):
        if programa.startswith(prefijo):
            return nivel
    return "grado"


def filas(texto: str) -> list[list]:
    salida: list[list] = []
    programas: list[str] = []
    url = ""
    for renglon in texto.splitlines():
        if not renglon.strip() or renglon.startswith("#"):
            continue
        if renglon.startswith("== "):
            nombres, ruta = renglon[3:].split(" | ")
            programas, url = [p.strip() for p in nombres.split(";")], BASE + quote(ruta.strip())
            continue
        m = re.fullmatch(r"([sae])(\d+): (.+)|-: (.+)", renglon)
        if not m:
            raise ValueError(f"renglón que no se entiende: {renglon}")
        clase, numero, materias = m[1], int(m[2] or 0), m[3] or m[4]
        anio = (numero + 1) // 2 if clase == "s" else numero if clase == "a" else ""
        periodo = f"semestre {numero}" if clase == "s" else f"etapa {numero}" if clase == "e" else ""
        for programa in programas:
            salida += [["PRY", INSTITUCION, programa, nivel_de(programa), anio, periodo, materia.strip(), url]
                       for materia in materias.split(";") if materia.strip()]
    return salida


def main(argv: list[str]) -> int:
    todas = filas(TRANSCRIPTAS.read_text(encoding="utf-8"))
    with open(argv[0], "w", encoding="utf-8", newline="") as fh:
        hoja = csv.writer(fh, delimiter="\t", lineterminator="\n")
        hoja.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        hoja.writerows(todas)
    print(len(todas), "filas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
