"""Bolivia: Universidad Real de la Cámara Nacional de Comercio (La Paz), from the "malla curricular" of its career pages: one card
per semester. Only the careers the registry has under the same name.

Electives, professional practice, the technological update seminar and the graduation workshops are left out. Derecho's page writes
"Dcho." and "DD.HH.", written out here.

    python -m rumbo_scraper.paises.mallas_ureal SALIDA.tsv
"""
from __future__ import annotations

import csv
import html
import re
import sys

from rumbo_scraper.paises import planes

CODIGO = "universidad-real-de-la-camara-nacional-de-comercio"
CARRERAS = {"Comunicación Audiovisual": "comunicacion", "Derecho": "derecho"}
FUERA = re.compile(r"(?i)^(electiva|pr[aá]ctica (empresarial|pre-?profesional)|taller de grado|seminario de actualizaci[oó]n)")


def leer(pagina: str) -> list[tuple[int, str]]:
    salida = []
    for tarjeta in re.split(r'class="semestre-card"', pagina)[1:]:
        semestre = re.search(r"</i>\s*(\d+)° SEMESTRE\s*</h4>", tarjeta)
        for publicada in re.findall(r"</i>\s*([^<]+?)\s*</li>", tarjeta):
            materia = " ".join(html.unescape(publicada).split()).replace("Dcho.", "Derecho").replace("DD.HH.", "Derechos Humanos")
            if semestre and not FUERA.search(materia):
                salida.append((int(semestre[1]), materia))
    return salida


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as archivo:
        w = csv.writer(archivo, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for programa, pagina in CARRERAS.items():
            url = f"https://www.ureal.edu.bo/{pagina}.php"
            materias = leer(planes.descargar(url).read_text(encoding="utf-8", errors="ignore"))
            print(f"{programa}: {len(materias)} materias en {max((s for s, _ in materias), default=0)} semestres")
            w.writerows(["BOL", CODIGO, programa, "grado", (s + 1) // 2, f"semestre {s}", m, url] for s, m in materias)


if __name__ == "__main__":
    main(sys.argv[1])
