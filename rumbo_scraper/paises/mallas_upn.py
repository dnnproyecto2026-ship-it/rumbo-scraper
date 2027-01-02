"""Official plans of studies of Universidad Privada del Norte (UPN, Peru, SUNEDU 55), from its transparency page.

https://www.upn.edu.pe/transparencia/estudiantes-por-facultades-carreras-y-programas links one "PLAN DE ESTUDIOS" PDF per
undergraduate career and modality (ug-26-*: traditional, presencial or "-sp" semipresencial; wa-26-*: working adults;
cad-26-*: a distancia). Each is a table with a row per cycle: the cell of codes (UAEG1001V, one per line), the cell of
course names (a long name wraps to a second line) and the cell of credits, then a "TOTAL CICLO" row. A name line goes to the
code whose line is nearest to it, so a wrapped name stays whole; a cycle is taken only if its credits add up to its
"TOTAL CICLO". The "ELECTIVO n" slots (code "-") and the list of elective courses after the plan are left out.
The brochures of the career pages are read by mallas_pdf_peru.py.

    python -m rumbo_scraper.paises.mallas_upn SALIDA.tsv SALIDA_MODALIDAD.tsv

writes the rows `planes cargar` reads: in the first file the plan of each program (the first of presencial,
semipresencial, a distancia that the page has); in the second the plan of each other modality whose courses differ.
"""
from __future__ import annotations

import csv
import html
import re
import sys
from pathlib import Path

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_web import clave

INDICE = "https://www.upn.edu.pe/transparencia/estudiantes-por-facultades-carreras-y-programas"
PAIS, CODIGO = "PER", "55"
# The page's name for a career the registry names otherwise.
MISMO_PROGRAMA = {clave("Ingeniería en Ciencia de Datos"): "Ingeniería en Ciencias de Datos"}
CODIGO_CURSO = re.compile(r"[A-Z]{4}\d{4}[A-Z]")
MODALIDAD = {"PRESENCIAL": "presencial", "SEMIPRESENCIAL": "semipresencial", "A DISTANCIA": "distancia"}
PROPIAS = ((re.compile(r"\b(ia|ti|tic|bim)\b", re.I), lambda m: m.group(1).upper()), (re.compile(r"\biot\b", re.I), "IoT"),
           (re.compile(r"\b(Ii|Iii|Iv)\b"), lambda m: m.group(1).upper()))


def enlaces(indice: str) -> list[tuple[str, str]]:
    """(career as the page names it, url) of each 2026 undergraduate plan, in the order of the page."""
    salida = []
    for fila in re.findall(r"<tr[^>]*>(.*?)</tr>", indice, re.S):
        urls = re.findall(r'href="(https://www\.upn\.edu\.pe/hubfs/institucionales/transparencia/documentos/'
                          r'(?:ug|wa|cad)-26-[^"]+\.pdf)"', fila)
        if urls:
            nombre = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fila.split("</td>")[0]))).strip()
            salida += [(nombre, u) for u in urls]
    return salida


def _lineas(pagina, caja) -> list[tuple[float, str]]:
    """(vertical centre, text) of each line inside a cell."""
    return [((l["top"] + l["bottom"]) / 2, l["text"].strip()) for l in pagina.within_bbox(caja).extract_text_lines()
            if l["text"].strip()]


def malla(ruta: Path) -> tuple[str, list[tuple[int, str]]] | None:
    """(modality, [(cycle, course)]) of a plan, or None if a cycle does not add up or the cycles skip one."""
    cursos: list[tuple[int, str]] = []
    modalidad = ""
    with pdfplumber.open(ruta) as pdf:
        if m := re.search(r"MODALIDAD:\s*(SEMIPRESENCIAL|PRESENCIAL|A DISTANCIA)", pdf.pages[0].extract_text() or ""):
            modalidad = MODALIDAD[m.group(1)]
        columnas: dict[str, int] = {}
        ciclo, suma, fin = 0, 0, False
        for pagina in pdf.pages:
            for tabla in pagina.find_tables():
                for fila in tabla.rows:
                    textos = [re.sub(r"\s+", " ", pagina.within_bbox(c).extract_text() or "").strip() if c else "" for c in fila.cells]
                    if "CURSOS ELECTIVOS" in textos or "ELECTIVOS" in textos:
                        fin = True
                    if fin:
                        continue
                    if "CÓDIGO OFICIAL" in textos:
                        columnas = {"ciclo": textos.index("CICLO"), "codigo": textos.index("CÓDIGO OFICIAL"),
                                    "curso": textos.index("CURSO"), "creditos": textos.index("CURSO") + 1}
                        continue
                    if not columnas:
                        continue
                    if textos[columnas["curso"]] == "TOTAL CICLO":
                        if not ciclo or int(textos[columnas["creditos"]] or -1) != suma:
                            return None
                        continue
                    if not re.fullmatch(r"\d{1,2}", textos[columnas["ciclo"]]):
                        continue
                    ciclo, suma = int(textos[columnas["ciclo"]]), 0
                    if ciclo != len({c for c, _ in cursos}) + 1:
                        return None
                    codigos = _lineas(pagina, fila.cells[columnas["codigo"]])
                    creditos = [t for _, t in _lineas(pagina, fila.cells[columnas["creditos"]])]
                    nombres = _lineas(pagina, fila.cells[columnas["curso"]])
                    if len(creditos) != len(codigos) or not all(c.isdigit() for c in creditos):
                        return None
                    suma = sum(map(int, creditos))
                    partes: list[list[str]] = [[] for _ in codigos]
                    for y, texto in nombres:
                        partes[min(range(len(codigos)), key=lambda i: abs(codigos[i][0] - y))].append(texto)
                    for (_, codigo), parte in zip(codigos, partes):
                        if not parte:
                            return None
                        if codigo == "-":
                            continue  # an "ELECTIVO n" slot
                        if not CODIGO_CURSO.fullmatch(codigo):
                            return None
                        cursos.append((ciclo, " ".join(parte)))
    return (modalidad, cursos) if cursos else None


def nombre_de(curso: str) -> str:
    mayusculas = curso.replace("IoT", "IOT")
    nombre = con_acentos(mayusculas) if mayusculas == mayusculas.upper() else curso
    for patron, forma in PROPIAS:
        nombre = patron.sub(forma, nombre)
    return nombre


def main(salida: Path, salida_modalidad: Path) -> None:
    indice = planes.descargar(INDICE).read_text(errors="ignore")
    hecho = planes._psql(f"select programa from paises_programas where pais = '{PAIS}' and codigo_institucion = '{CODIGO}' "
                         "and nivel = 'grado' and not tiene_plan;")
    programas = {clave(p): p for p in hecho.splitlines() if p}
    programas.update({k: v for k, v in MISMO_PROGRAMA.items() if v in programas.values()})
    planes_de: dict[str, dict[str, tuple[str, list[tuple[int, str]]]]] = {}
    for nombre, url in enlaces(indice):
        programa = programas.get(clave(nombre))
        if not programa:
            continue
        leida = malla(planes.descargar(url))
        if not leida:
            print(f"  {programa}: {url.rsplit('/', 1)[1]} no suma por ciclos, no se toma", file=sys.stderr)
            continue
        modalidad, cursos = leida
        planes_de.setdefault(programa, {}).setdefault(modalidad, (url, cursos))  # ug before wa before cad
    filas, aparte = [], []
    for programa, por_modalidad in sorted(planes_de.items()):
        orden = [m for m in ("presencial", "semipresencial", "distancia") if m in por_modalidad]
        general = orden[0]
        base = [m for _, m in por_modalidad[general][1]]
        for modalidad in orden:
            url, cursos = por_modalidad[modalidad]
            if modalidad != general and [m for _, m in cursos] == base:
                continue
            vistos: set[str] = set()
            for ciclo, curso in cursos:
                nombre = nombre_de(curso)
                if nombre in vistos:
                    continue
                vistos.add(nombre)
                fila = [PAIS, CODIGO, programa, "grado", (ciclo + 1) // 2, f"ciclo {ciclo}", nombre, url]
                (filas.append(fila) if modalidad == general else aparte.append([*fila, modalidad, ""]))
        print(f"  {programa}: {', '.join(orden)} (general: {general})")
    for ruta, columnas, contenido in ((salida, planes.COLUMNAS, filas),
                                      (salida_modalidad, (*planes.COLUMNAS, "modalidad", "sede"), aparte)):
        with open(ruta, "w", encoding="utf-8", newline="") as fh:
            escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
            escritor.writerow(columnas)
            escritor.writerows(contenido)
    print(f"{len(filas)} materias de {len({f[2] for f in filas})} programas -> {salida}; "
          f"{len(aparte)} de otras modalidades -> {salida_modalidad}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
