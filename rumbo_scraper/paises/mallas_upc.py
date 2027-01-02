"""Plans of studies of Universidad Peruana de Ciencias Aplicadas (UPC, Peru, SUNEDU 54), from its transparency page.

https://www.upc.edu.pe/transparencia-upc/mallas-curriculares links one PDF per undergraduate career and modality; the one
behind "Ver detalle de la carrera" is the plan of every modality and is the one taken. Each PDF is a table: a row per
course with its code (1AAR0419), name, hours and credits, under a "CICLO n" row; an "Electivo" row is a slot, not a
course, and is left out. The table ends with "CURSOS n": a plan is taken only if n lies between its courses and its
courses plus slots.

    python -m rumbo_scraper.paises.mallas_upc SALIDA.tsv

writes the rows `planes cargar` reads. Careers with several mentions (Música, Psicología, Traducción, Educación) have one
PDF per mention and one program in the registry: they are not taken.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path
from urllib.parse import quote

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_web import clave

INDICE = "https://www.upc.edu.pe/transparencia-upc/mallas-curriculares"
PAIS, CODIGO = "PER", "54"
# The file's name for a career the registry names otherwise.
MISMO_PROGRAMA = {
    "administracion ciencia datos para negocio": "Administración y Ciencia de Datos para Negocios",
    "economia ciencias datos": "Economía y Ciencia de Datos",
}
# Plans whose PDF itself cuts the names (at 25 letters: "Salud del Niño y el Adolesce"): not a list of subjects.
NOMBRES_CORTADOS = {"Enfermería"}
CODIGO_CURSO = re.compile(r"\d?[A-Z]{2,3}\d{2,5}")  # 1AAR0419; IG145 and MC85 in older plans


def detalles(indice: str) -> list[tuple[str, str]]:
    """(career as the file names it, url) of each "Ver detalle de la carrera" PDF of undergraduate 2026."""
    salida = []
    for m in re.finditer(r'<a[^>]+href="(https://upc-cdn\.b-cdn\.net/transparencia/mallas-curriculares/pregrado/2026/'
                         r'([^"]+))"[^>]*>(.*?)</a>', indice, re.S):
        if "detalle" not in m.group(3):
            continue
        nombre = re.sub(r"[_ ]+(PREGRADO|MW|FDM)\b.*$|\.pdf$", "", m.group(2).replace("_", " "), flags=re.I).strip()
        salida.append((nombre, m.group(1).rsplit("/", 1)[0] + "/" + quote(m.group(2))))
    return salida


def malla(ruta: Path) -> list[tuple[int, str]] | None:
    """(cycle, course) of the plan, or None if the rows do not add up to the "CURSOS n" the table declares."""
    cursos: list[tuple[int, str]] = []
    huecos, ciclo, declarados = 0, 0, None
    with pdfplumber.open(ruta) as pdf:
        filas = [f for pagina in pdf.pages for tabla in pagina.extract_tables() for f in tabla]
    for fila in filas:
        celdas = [(c or "").strip() for c in fila]
        primera = " ".join(celdas[:2])
        if m := re.search(r"CICLO (\d{1,2})\b", primera):
            ciclo = int(m.group(1))
        elif m := re.search(r"CURSOS (\d+)", primera):
            declarados = int(m.group(1))
        elif ciclo and CODIGO_CURSO.fullmatch(celdas[0]) and celdas[1]:
            cursos.append((ciclo, re.sub(r"\s+", " ", celdas[1])))
        elif ciclo and not celdas[0] and re.fullmatch(r"Electivo( de \w+)?", celdas[1] if len(celdas) > 1 else ""):
            huecos += 1
    # Some tables count a slot of 6 credits as one course and others as two: n must fall between the courses alone and
    # the courses with every slot, and the cycles must run 1, 2, 3... with no gap.
    ciclos = sorted({c for c, _ in cursos})
    if declarados is None or not len(cursos) <= declarados <= len(cursos) + huecos or ciclos != list(range(1, len(ciclos) + 1)):
        return None
    return cursos


def main(salida: Path) -> None:
    indice = planes.descargar(INDICE).read_text(errors="ignore")
    hecho = planes._psql(f"select programa from paises_programas where pais = '{PAIS}' and codigo_institucion = '{CODIGO}' "
                         "and nivel = 'grado' and not tiene_plan;")
    programas = {clave(p): p for p in hecho.splitlines() if p}
    por_programa: dict[str, list[tuple[str, str]]] = {}
    for nombre, url in detalles(indice):
        programa = MISMO_PROGRAMA.get(clave(nombre)) or programas.get(clave(re.sub(r"\(.*?\)|-.*$", "", nombre)))
        if programa:
            por_programa.setdefault(programa, []).append((nombre, url))
        else:
            print(f"  sin programa en la base: {nombre}", file=sys.stderr)
    filas = []
    for programa, fuentes in sorted(por_programa.items()):
        if programa in NOMBRES_CORTADOS:
            print(f"  {programa}: el PDF corta los nombres, no se toma", file=sys.stderr)
            continue
        if len(fuentes) > 1:
            print(f"  {programa}: {len(fuentes)} menciones con mallas distintas, no se toma", file=sys.stderr)
            continue
        nombre, url = fuentes[0]
        cursos = malla(planes.descargar(url))
        if not cursos:
            print(f"  {programa}: la malla no suma los cursos que declara, no se toma", file=sys.stderr)
            continue
        vistos = set()
        for ciclo, curso in cursos:
            if curso not in vistos:
                vistos.add(curso)
                filas.append([PAIS, CODIGO, programa, "grado", (ciclo + 1) // 2, f"ciclo {ciclo}", curso, url])
    with open(salida, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow(planes.COLUMNAS)
        escritor.writerows(filas)
    print(f"{len(filas)} materias de {len({f[2] for f in filas})} programas -> {salida}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
