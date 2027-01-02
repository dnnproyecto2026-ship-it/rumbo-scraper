"""Paraguay: Universidad del Sol (UNADES), Medicina, from the "malla curricular" page of its medical faculty: one table per semester.
The page prints the grid twice (wide and narrow screens) and each semester is read once. Semesters 11 and 12 are the internship's
rotations and are left out.

    python -m rumbo_scraper.paises.mallas_unades SALIDA.tsv
"""
from __future__ import annotations

import csv
import html
import re
import sys

from rumbo_scraper.paises import planes

URL = "https://unadesmed.com/malla-curricular/"
ERRATAS = {
    "Histologia I": "Histología I", "Histologia II": "Histología II", "Metodológia del estudio": "Metodología del estudio",
    "Bioetica": "Bioética", "Genética Medica": "Genética Médica", "Guarani": "Guaraní", "inmunología": "Inmunología",
    "Medicina interna Il": "Medicina interna II", "Psiquiatria": "Psiquiatría", "Gineco Obstetrica I": "Gineco Obstetricia I",
    "Otorrinolaringológia": "Otorrinolaringología", "Pediatria I": "Pediatría I", "Biológica": "Biología",
}


def leer(pagina: str) -> list[tuple[int, str]]:
    texto = re.sub(r"<(script|style)\b.*?</\1>", " ", pagina, flags=re.S)
    texto = re.sub(r"(\s*\|\s*)+", "|", html.unescape(re.sub(r"<[^>]+>", "|", texto)).replace("oral y|", "oral y "))
    salida, vistos = [], set()
    for semestre, tabla in re.findall(r"\|(\d+)º Semestre\|ASIGNATURA\|HS\|(.*?)\|TOTAL HORAS", texto, re.S):
        if int(semestre) > 10 or semestre in vistos:
            continue
        vistos.add(semestre)
        salida += [(int(semestre), ERRATAS.get(m, m)) for m in (" ".join(x.split()) for x in re.findall(r"([^|]+)\|\d+(?=\||$)", tabla))]
    return sorted(salida, key=lambda f: f[0])


def main(destino: str) -> None:
    materias = leer(planes.descargar(URL).read_text(encoding="utf-8"))
    with open(destino, "w", encoding="utf-8", newline="") as archivo:
        w = csv.writer(archivo, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        w.writerows(["PRY", "universidad-del-sol", "Medicina", "grado", (s + 1) // 2, f"semestre {s}", m, URL] for s, m in materias)
    print(len(materias), "materias")


if __name__ == "__main__":
    main(sys.argv[1])
