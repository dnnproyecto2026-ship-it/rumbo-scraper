"""Plans of the Universidad María Auxiliadora, from the "Malla Curricular" each career page writes cycle by cycle (uma.edu.pe).

A tab per cycle with a list of courses; Obstetricia writes the list before the name of its cycle. Internships and thesis work are left out.

    python -m rumbo_scraper.paises.mallas_uma SALIDA.tsv
"""
from __future__ import annotations

import csv
import html
import re
import sys
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import materias

CODIGO = "136"
PAGINA = "https://uma.edu.pe/{}/"
CARRERAS = {
    "Administración de Empresas": "administracion-de-empresas",
    "Administración y Marketing": "administracion-y-marketing",
    "Administración y Negocios Internacionales": "administracion-y-negocios-internacionales",
    "Contabilidad y Finanzas": "contabilidad-y-finanzas",
    "Derecho": "derecho",
    "Enfermería": "enfermeria",
    "Farmacia y Bioquímica": "farmacia-y-bioquimica",
    "Ingeniería de Inteligencia Artificial": "ingenieria-de-inteligencia-artificial",
    "Ingeniería de Sistemas e Informática": "ingenieria-de-sistemas-e-informatica",
    "Ingeniería Industrial": "ingenieria-industrial",
    "Medicina Humana": "medicina-humana",
    "Nutrición y Dietética": "nutricion-y-dietetica",
    "Obstetricia": "obstetricia",
    "Psicología": "psicologia",
    "Tecnología Médica en Laboratorio Clínico y Anatomía Patológica": "laboratorio-clinico-y-anatomia-patologica",
    "Tecnología Médica en Optometría": "optometria",
    "Tecnología Médica en Terapia Física y Rehabilitación": "terapia-fisica-y-rehabilitacion",
}
PESTANA = re.compile(r'tab-main-title">\s*Ciclo (\d+)\s*</h3>\s*<div class="bdt-ep-static-grid-tab-excerpt">(.*?)</div>', re.S)
TARJETA = re.compile(r'testimonial__text">((?:(?!testimonial__text">).)*?)</div>(?:(?!testimonial__text">).)*?testimonial__name">\s*CICLO (\d+)\s*<', re.S)


def leer(pagina: str) -> list[tuple[int, str]]:
    ciclos = [(int(c), lista) for c, lista in PESTANA.findall(pagina)] or [(int(c), lista) for lista, c in TARJETA.findall(pagina)]
    salida = []
    for ciclo, lista in ciclos:
        for curso in re.split(r"<li[^>]*>", lista)[1:]:
            nombre = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", curso)).split()).rstrip(". ")
            nombre = re.sub(r"\. (?=I+$|Aplicada$)", " ", nombre)  # "Métodos. I", "Artificial. Aplicada"
            if nombre:
                salida.append((ciclo, nombre))
    return salida


def main(destino: str) -> None:
    vistos: dict[tuple, str] = {}
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for programa, archivo in CARRERAS.items():
            url = PAGINA.format(archivo)
            cursos = leer(Path(planes.descargar(url)).read_text(encoding="utf-8", errors="ignore"))
            if sorted({c for c, _ in cursos}) != list(range(1, 15 if programa == "Medicina Humana" else 11)):
                print(f"{programa}: ciclos {sorted({c for c, _ in cursos})}, no se carga", file=sys.stderr)
                continue
            quedan = materias(cursos)
            if (gemela := vistos.setdefault(tuple(quedan), programa)) != programa:
                raise SystemExit(f"{programa} trae el mismo plan que {gemela}")
            w.writerows(["PER", CODIGO, programa, "grado", (c + 1) // 2, f"ciclo {c}", n, url] for c, n in quedan)
            print(f"{programa}: {len(cursos)} cursos, {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
