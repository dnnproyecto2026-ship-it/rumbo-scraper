"""Plans of the Universidad Católica Santo Toribio de Mogrovejo (SUNEDU 69), from the PDF tables its transparency page links.

usat.edu.pe/transparencia-planes-de-estudio-y-mallas-curriculares keeps the files in commondatastorage.googleapis.com/usat/: the user
authorised the ones in force, one per undergraduate career. Each table has a "Ciclo N" row, a row of headings and one row per
subject with its code. Not loaded: electives, internships and thesis courses.

    python -m rumbo_scraper.paises.mallas_usat SALIDA.tsv
"""
from __future__ import annotations

import csv
import logging
import re
import sys
from concurrent.futures import ProcessPoolExecutor

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON, ciclo_de
from rumbo_scraper.verificacion import plano

SITIO = "https://commondatastorage.googleapis.com/usat/webusat/trasparencia/planes/pregrado/"
VIGENTES = {
    "Administración de Empresas": "administraciondeempresas2025", "Administración Hotelera y de Servicios Turísticos": "hotelera2025",
    "Arquitectura": "arquitectura2025", "Comunicación": "comunicacion2025", "Contabilidad": "contabilidad2025", "Derecho": "derecho2025",
    "Economía": "economia2025", "Educación Inicial": "inicial2025", "Educación Primaria": "primaria2025",
    "Educación Secundaria: Filosofía y Teología": "filosofia2025", "Educación Secundaria: Historia, Geografía y Turismo": "historia",
    "Educación Secundaria: Matemática e Informática": "matematica", "Enfermería": "enfermeria2025", "Ingeniería Civil": "civil2025",
    "Ingeniería de Sistemas y Computación": "sistemas2025", "Ingeniería Energética": "energetica", "Ingeniería Industrial": "industrial2025",
    "Ingeniería Mecánica Eléctrica": "mecanica2025", "Ingeniería Naval": "naval", "Medicina Humana": "medicina2024",
    "Odontología": "odontologia2025", "Psicología": "psicologia2025",
}
ANIOS = {"Derecho": 6, "Ingeniería Naval": 6, "Medicina Humana": 7}
CORTADAS = {"Diseño de proyectos de": "Diseño de proyectos de investigación educativa"}  # the page ends in the middle of the name
CODIGO = re.compile(r"(?=.*\d)[A-Z0-9][A-Z0-9-]{5,}")


def malla(tablas: list[list[list[str | None]]]) -> list[tuple[int, str]]:
    """(cycle, subject as printed) of the compulsory rows; a table without its cycle goes on with the one before."""
    filas, ciclo, columna = [], None, None
    for tabla in tablas:
        for i, cruda in enumerate(tabla):
            fila = [" ".join((c or "").split()) for c in cruda]
            if ciclo == 2 and i == 0 and [c for c in fila if c] == ["HORAS"]:  # Energética's cycle III: its title is out of the table
                ciclo += 1
            if fila and (n := ciclo_de(next((c for c in fila if c), ""))):
                ciclo = n
                continue
            if (cabeza := next((i for i, c in enumerate(fila) if c.lower() in ("asignatura", "curso")), None)) is not None and "código" in " ".join(
                    fila).lower().replace("cod.", "código"):
                columna = cabeza
                continue
            if ciclo is None or columna is None or columna >= len(fila) or not fila[columna]:
                continue
            if any(CODIGO.fullmatch(c.replace(" ", "")) for c in fila[:columna]) and not any(re.match("(?i)electiv", c) for c in fila[:columna]):
                filas.append((ciclo, fila[columna]))
    return filas


def leer(programa: str) -> tuple[str, list[tuple[int, str]]]:
    import pdfplumber

    logging.disable(logging.ERROR)
    with pdfplumber.open(planes.descargar(SITIO + VIGENTES[programa] + ".pdf")) as pdf:
        return programa, malla([t for pagina in pdf.pages for t in pagina.extract_tables()])


def filas() -> list[list]:
    salida = []
    with ProcessPoolExecutor(3) as procesos:
        for programa, leidas in procesos.map(leer, VIGENTES):
            ciclos = sorted({n for n, _ in leidas})
            entera = ciclos == list(range(1, ANIOS.get(programa, 5) * 2 + 1))
            suyas, vistas = [], set()
            for n, cruda in leidas:
                m = con_acentos(cruda).replace("la iglesia", "la Iglesia").replace("toráx", "tórax")
                m = CORTADAS.get(m, m)
                if not NO_SON.search(m) and not re.match("Seminario de tesis|Externado", m) and plano(m) not in vistas:
                    vistas.add(plano(m))
                    suyas.append(["PER", "69", programa, "grado", (n + 1) // 2, f"ciclo {n}", m, SITIO + VIGENTES[programa] + ".pdf"])
            print(f"{programa[:50]:50} leídas {len(leidas):3} quedan {len(suyas):3} {'' if entera else f'AFUERA, ciclos {ciclos}'}")
            salida += suyas if entera else []
    return salida


if __name__ == "__main__":
    todas = filas()
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(todas)
    print(len(todas), "materias,", len({f[2] for f in todas}), "carreras")
