"""Plans of the Universidad Nacional Santiago Antúnez de Mayolo (SUNEDU 33, Huaraz), as its academic system (sga.unasam.edu.pe) prints
each school's curriculum: ``/escuela/<school>/plancurricular/<plan>`` is a PDF with one row per course (code, name, O/E, hours, credits,
prerequisites) under "I CICLO", "II CICLO"... The plan taken is the newest number the system serves for the school (``PLANES``).

Not loaded: electives (type E), internships, pre-professional practice and thesis work.

    python -m rumbo_scraper.paises.mallas_unasam SALIDA.tsv
"""
from __future__ import annotations

import csv
import re
import subprocess
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON
from rumbo_scraper.verificacion import plano

SGA = "https://sga.unasam.edu.pe/escuela/{}/plancurricular/{}"
# programme as the base names it: (school, newest plan with rows). Education has an older school per career (18, 20-23, 26, 27) whose
# last plans are 2-5; the schools whose name ends in "." carry plan 09. Not here: Ingeniería Industrial (35), whose plan 06 has only
# cycle I and 05 one row, so there is no complete current plan.
PLANES: dict[str, tuple[int, str]] = {
    "Ingeniería Agronómica": (1, "08"),
    "Ingeniería de Industrias Alimentarias": (2, "09"),
    "Ingeniería Agrícola": (3, "09"),
    "Estadística e Informática": (4, "08"),
    "Matemática": (5, "09"),
    "Ingeniería Ambiental": (6, "09"),
    "Ingeniería Sanitaria": (7, "09"),
    "Ingeniería de Minas": (8, "06"),
    "Ingeniería Civil": (9, "09"),
    "Obstetricia": (10, "09"),
    "Enfermería": (11, "09"),
    "Economía": (12, "08"),
    "Administración": (13, "09"),
    "Contabilidad": (14, "08"),
    "Turismo": (15, "08"),
    "Derecho y Ciencias Políticas": (16, "09"),
    "Educación: Primaria y Educación Bilingüe Intercultural": (19, "09"),
    "Educación: Matemática e Informática": (21, "09"),
    "Ciencias de la Comunicación": (24, "08"),
    "Ingeniería de Sistemas e Informática": (25, "06"),
    "Educación: Comunicación, Lingüística y Literatura": (28, "09"),
    "Educación: Lengua Extranjera: Inglés": (29, "07"),
    "Arqueología": (34, "05"),
    "Arquitectura y Urbanismo": (36, "05"),
    "Carrera Profesional de Medicina Humana": (37, "01"),
}
ROMANOS = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11, "XII": 12, "XIII": 13, "XIV": 14}
CICLO = re.compile(r"^\s*([IVX]+)\s+CICLO\s*$")
CURSO = re.compile(r"^\s*(\S+)\s{2,}(\S.*?)\s{2,}([OE])\s+\d+\s+\d+\s+\d+\s+\d+(?:\s|$)")
NO = re.compile(r"(?i)pr[aá]cticas?\s+pre|internado|\btesis\b|^trabajo de (investigaci|grado|suficiencia)")


def texto(url: str) -> str:
    archivo = planes.descargar(url)
    return subprocess.run(["pdftotext", "-layout", str(archivo), "-"], capture_output=True, stdin=subprocess.DEVNULL).stdout.decode()


def cursos(texto_plan: str) -> list[tuple[int, str, str]]:
    """(cycle, name, O/E) of every row; a name too long for its column goes on in the next line, under its beginning."""
    ciclo, salida, columna = 0, [], None
    for linea in texto_plan.splitlines():
        if m := CICLO.match(linea):
            ciclo, columna = ROMANOS.get(m[1], 0), None
        elif ciclo and (m := CURSO.match(linea)):
            salida.append((ciclo, m[2], m[3]))
            columna = m.start(2)
        elif columna is not None and salida and (m := re.fullmatch(r"(\s*)(\S.*?)\s*", linea)) and abs(len(m[1]) - columna) <= 1 \
                and not re.search(r"\s{2,}", m[2]):
            ciclo_, nombre, tipo = salida[-1]
            salida[-1] = (ciclo_, f"{nombre} {m[2]}", tipo)
        elif linea.strip():
            columna = None
    return salida


def materias(texto_plan: str) -> list[tuple[int, str]]:
    filas, vistas = [], set()
    for ciclo, nombre, tipo in cursos(texto_plan):
        nombre = " ".join(nombre.split()).lstrip(":;.- ").rstrip(".")  # Derecho prints ": TEORÍA DEL DELITO (...)"
        if tipo != "O" or NO.search(nombre) or NO_SON.search(nombre) or plano(nombre) in vistas:
            continue
        vistas.add(plano(nombre))
        filas.append((ciclo, con_acentos(nombre) if nombre.isupper() else nombre))
    return filas


def filas() -> list[list]:
    salida = []
    for programa, (escuela, plan) in PLANES.items():
        url = SGA.format(escuela, plan)
        try:
            suyas = materias(texto(url))
        except ValueError as error:
            print(f"{programa:45} {error}")
            continue
        print(f"{programa:45} materias {len(suyas):3} ciclos {sorted({n for n, _ in suyas})}")
        salida += [["PER", "33", programa, "grado", (n + 1) // 2, f"ciclo {n}", m, url] for n, m in suyas]
    return salida


if __name__ == "__main__":
    todas = filas()
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(todas)
    print(len(todas), "materias,", len({f[2] for f in todas}), "carreras")
