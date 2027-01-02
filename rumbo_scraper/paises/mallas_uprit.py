"""Planes de la Universidad Privada de Trujillo (Perú), que su web escribe en texto, ciclo por ciclo.

Cada carrera tiene más de una página (una por edición); `CARRERAS` lleva a la que
está completa. Quedan afuera las cuatro que no tienen página (Economía, Minas,
Software y Sanitaria) y «Marketing Digital y Negocios Internacionales», que en el
registro se llama distinto.

    python -m rumbo_scraper.paises.mallas_uprit SALIDA.tsv
"""
from __future__ import annotations

import csv
import html
import re
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import ROMANOS, materias

CODIGO = "90"
PAGINA = "https://uprit.edu.pe/detalle-carrera/{}"
CARRERAS = {
    "Administración de Empresas": 41, "Administración Portuaria y de Transporte Intermodal": 20, "Arquitectura y Urbanismo": 25,
    "Contabilidad y Finanzas": 24, "Derecho": 12, "Educación con mención en Ciencias Naturales y Tecnología": 11,
    "Educación con mención en Comunicación, Literatura y Lingüística": 2,
    "Educación con Mención en ldiomas Extranjeros": 15,  # the registry writes it with an "l"
    "Educación con mención en Matemática e Informática": 13, "Educación Física y Ciencias del Deporte": 19, "Educación Inicial": 14,
    "Educación Primaria": 16, "Educación Secundaria con Mención en Ciencias Sociales": 17, "Ingeniería Civil": 10,
    "Ingeniería de Sistemas e Inteligencia Artificial": 27, "Ingeniería Industrial": 26, "Psicología": 39,
}


def leer(pagina: str) -> list[tuple[int, str]]:
    trozos = re.split(r"Ciclo\s+([IVX]+)\s*<", pagina)
    filas, vistos = [], set()
    for romano, trozo in zip(trozos[1::2], trozos[2::2]):
        cursos = re.findall(r'<li>\s*<div class="text">(.*?)</div>\s*</li>', trozo, re.S)
        if cursos and ROMANOS[romano] not in vistos:
            vistos.add(ROMANOS[romano])
            filas += [(ROMANOS[romano], " ".join(html.unescape(re.sub("<[^>]+>", " ", c)).split())) for c in cursos]
    return filas


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for programa, numero in CARRERAS.items():
            url = PAGINA.format(numero)
            filas = leer(planes.descargar(url).read_text("utf-8", errors="ignore"))
            ciclos = {c for c, _ in filas}
            if ciclos != set(range(1, 11)):
                print(f"{programa}: ciclos {sorted(ciclos)}, no se carga", file=sys.stderr)
                continue
            quedan = materias(filas)
            w.writerows(["PER", CODIGO, programa, "grado", (c + 1) // 2, f"ciclo {c}", n, url] for c, n in quedan)
            print(f"{programa}: {len(filas)} cursos, {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
