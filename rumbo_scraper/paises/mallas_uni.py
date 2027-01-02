"""Plans of studies of Universidad Nacional de Ingeniería (UNI, Peru, SUNEDU 6), from the plan PDFs each faculty publishes.

Each faculty keeps its own site and its own layout, so each document has its columns written down here: the x where a course
code stands (left), the band of its name, and the line that closes a semester ("Sub-Total", "Total :") or opens one
("CICLO II"). A row is a code (BMA01, CF1B2) with its name beside it; a name too long for its cell is printed above and below
the code, on lines with no code, and goes to the nearest row whose own line has no name. Elective lists, extracurricular
activities and the pre-professional practice are left out.

    python -m rumbo_scraper.paises.mallas_uni SALIDA.tsv

Two plans are drawn as tables pdfplumber reads cell by cell: Ingeniería Ambiental's malla (one row per semester, its number in
the first cell and a course in each of the others) and Urbanismo's (a table per semester under "CICLO I", "CICLO II"..., the
name in the second column and the code in the third; the elective rows have no code). A row the page break splits loses its
name in the table: those two names are copied here from the same line of the document.

The accreditation site (acreditacion.uni.edu.pe/es/<carrera>/curriculum) is not used: it prints the names in English and the
plans before 2018.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos

PAIS, CODIGO = "PER", "6"
CODIGO_CURSO = re.compile(r"[A-Z]{2,3}[0-9][0-9A-Z]{1,2}|[A-Z]{2}[0-9][A-Z][0-9]")
FUERA = re.compile(r"BAE\d+|XP\d+|YA\d+|ASE\d+")  # extracurricular activities, practice, teaching assistance

# programme -> (url, pages, code x max, heading of the first column right of the name, separator, separator closes (True) or
#               opens (False) a semester, line where the plan starts, line where it ends). The name runs from the code to that
#               heading, measured on each page: a document can change its scale from one page to the next.
DOCUMENTOS = {
    "Ingeniería Económica": (
        "https://fieecs.uni.edu.pe/wp-content/uploads/2025/09/PLAN-DE-ESTUDIOS-EPIEC-2025.pdf", range(0, 2),
        90, r"Créditos", r"(?i)Sub-?\s?Total", True, r"CURSOS OBLIGATORIOS", r"CURSOS ELECTIVOS"),
    "Ingeniería Estadística": (
        "https://fieecs.uni.edu.pe/wp-content/uploads/2025/09/PLAN-DE-ESTUDIOS-EPIES-2025-.pdf", range(0, 2),
        95, r"SIST\.", r"(?i)Sub-?\s?Total", True, r"A\) CURSOS OBLIGATORIOS", r"CURSOS ELECTIVOS"),
    "Física": (
        "https://fc.uni.edu.pe/wp-content/uploads/2025/01/PLAN-DE-ESTUDIOS-2018-DE-LA-ESCUELA-DE-FISICA-COMPLETO.pdf",
        range(4, 9), 130, r"T", r"Total\s*:", True, r"PLAN DE ESTUDIOS DE LA ESCUELA PROFESIONAL DE FISICA",
        r"Créditos de Actividades no Lectivas|CURSOS ELECTIVOS"),
    "Ingeniería Industrial": (
        "https://www.fiis.uni.edu.pe/images/contenidos/esc-ingenieria-industrial/documentos/"
        "PLAN_INGENIERIA_INDUSTRIAL_2018_version1_-_VERSION_1.pdf", range(0, 2),
        100, r"PRE", r"CICLO [IVX]+", False, r"PLAN DE ESTUDIOS DE INGENIERIA INDUSTRIAL", r"TOTAL CREDITOS OBLIGATORIOS"),
}


# programme -> (url, kind of table)
TABLAS = {
    "Ingeniería Ambiental": ("https://fia.uni.edu.pe/wp-content/uploads/2024/02/MALLA-CURRICULAR-EPIA.pdf", "grilla"),
    "Urbanismo": ("https://faua.uni.edu.pe/wp-content/uploads/2025/08/MALLA-CURRICULAR-EPU.pdf", "por_ciclo"),
}
PARTIDOS = {"EU503": "MEDIO AMBIENTE Y ECOLOGÍA", "BIE01": "IDIOMA"}  # code -> name printed beside it, cell lost at the page break
ROMANOS = {r: i for i, r in enumerate("I II III IV V VI VII VIII IX X".split(), 1)}


def de_tablas(ruta: Path, forma: str) -> dict[int, list[str]]:
    salida: dict[int, list[str]] = {}
    semestre = 0
    limpio = lambda c: re.sub(r"\s+", " ", c or "").strip()  # noqa: E731
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [limpio(c) for c in fila]
                    if forma == "grilla":
                        if celdas and re.fullmatch(r"\d{1,2}", celdas[0]):
                            salida[int(celdas[0])] = [c for c in celdas[1:] if c]
                        continue
                    if celdas and celdas[0] in PARTIDOS:  # a row cut at the page break: its code alone in the first cell
                        salida.setdefault(semestre, []).append(PARTIDOS[celdas[0]])
                        continue
                    if len(celdas) < 3:
                        continue
                    m = re.fullmatch(r"CICLO ([IVX]+)", celdas[1])
                    if m:
                        semestre = ROMANOS[m.group(1)]
                        continue
                    codigo = celdas[2].replace(" ", "").replace("BICO1", "BIC01")  # the letter O for the zero
                    if semestre and CODIGO_CURSO.fullmatch(codigo) and not FUERA.fullmatch(codigo):
                        nombre = celdas[1] or PARTIDOS.get(codigo, "")
                        if not nombre:
                            raise ValueError(f"sin nombre: {codigo}")
                        salida.setdefault(semestre, []).append(nombre)
    return salida


def renglones(pagina) -> list[tuple[float, list[dict]]]:
    palabras = pagina.extract_words(x_tolerance=1.5, y_tolerance=2)
    lineas: list[tuple[float, list[dict]]] = []
    for w in sorted(palabras, key=lambda w: (w["top"], w["x0"])):
        if lineas and abs(lineas[-1][0] - w["top"]) < 3:
            lineas[-1][1].append(w)
        else:
            lineas.append((w["top"], [w]))
    return [(top, sorted(ws, key=lambda w: w["x0"])) for top, ws in lineas]


def plan(ruta: Path, paginas, x_codigo, cabecera, separador, cierra, inicio, fin) -> dict[int, list[str]]:
    salida: dict[int, list[str]] = {}
    semestre, empezado, x1 = 1, False, 1e9
    with pdfplumber.open(ruta) as pdf:
        for n in paginas:
            filas: list[dict] = []
            sueltas: list[tuple[float, str]] = []
            terminado = False
            lineas = renglones(pdf.pages[n])
            todas = [w for _, ws in lineas for w in ws]
            codigos = [w for w in todas if w["x0"] < x_codigo and CODIGO_CURSO.fullmatch(w["text"])]
            if not codigos:
                continue
            x0 = max(w["x1"] for w in codigos) + 1
            # a page that continues a table without repeating its heading keeps the last page's column
            x1 = min((w["x0"] - 2 for w in todas if re.fullmatch(cabecera, w["text"]) and w["x0"] > x0), default=x1)
            for top, ws in lineas:
                texto = " ".join(w["text"] for w in ws)
                if not empezado:
                    empezado = bool(re.search(inicio, texto))
                    continue
                if re.search(fin, texto):
                    terminado = True
                    break
                if re.match(separador, texto.strip()):
                    if cierra:
                        semestre += 1
                    elif any(f["semestre"] == semestre for f in filas) or salida.get(semestre):
                        semestre += 1
                    continue
                codigo = next((w for w in ws if w["x0"] < x_codigo and CODIGO_CURSO.fullmatch(w["text"])), None)
                nombre = " ".join(w["text"] for w in ws if x0 <= w["x0"] < x1 and w is not codigo).strip()
                if codigo:
                    filas.append({"top": top, "codigo": codigo["text"], "nombre": [nombre] if nombre else [], "propio": bool(nombre),
                                  "semestre": semestre})
                elif nombre:
                    sueltas.append((top, nombre))
            for top, texto in sueltas:
                cerca = [f for f in filas if not f["propio"] and abs(f["top"] - top) < 22]
                if cerca:
                    min(cerca, key=lambda f: abs(f["top"] - top))["nombre"].append(texto)
            for f in filas:
                if FUERA.fullmatch(f["codigo"]):
                    continue
                nombre = re.sub(r"\s+", " ", " ".join(f["nombre"])).strip().rstrip(".")  # the lines come top to bottom
                if nombre and not re.match(r"(?i)electiv", nombre):
                    salida.setdefault(f["semestre"], []).append(nombre)
            if terminado:
                break
    return salida


def nombre_app(curso: str) -> str:
    curso = re.sub(r"\s*,\s*", ", ", curso)  # "ASENTAMIENTO , COMUNIDAD", "CULTURA,RECREACIÓN"
    return con_acentos(curso) if curso == curso.upper() else curso


def main(salida: Path) -> None:
    filas, fuera = [], []
    for programa, (url, *forma) in DOCUMENTOS.items():
        try:
            semestres = plan(planes.descargar(url), *forma)
        except Exception as error:
            fuera.append(f"{programa}: {str(error)[:80]}")
            continue
        if not semestres or sorted(semestres) != list(range(1, max(semestres) + 1)):
            fuera.append(f"{programa}: sin plan entero ({sorted(semestres)})")
            continue
        for semestre, nombres in sorted(semestres.items()):
            for nombre in dict.fromkeys(nombre_app(n) for n in nombres):
                filas.append({"pais": PAIS, "codigo_institucion": CODIGO, "programa": programa, "nivel": "grado",
                              "anio": (semestre + 1) // 2, "periodo": semestre, "nombre_materia": nombre, "fuente_url": url})
    for programa, (url, forma) in TABLAS.items():
        try:
            semestres = de_tablas(planes.descargar(url), forma)
        except Exception as error:
            fuera.append(f"{programa}: {str(error)[:80]}")
            continue
        if not semestres or sorted(semestres) != list(range(1, max(semestres) + 1)):
            fuera.append(f"{programa}: sin plan entero ({sorted(semestres)})")
            continue
        for semestre, nombres in sorted(semestres.items()):
            for nombre in dict.fromkeys(nombre_app(n) for n in nombres):
                filas.append({"pais": PAIS, "codigo_institucion": CODIGO, "programa": programa, "nivel": "grado",
                              "anio": (semestre + 1) // 2, "periodo": semestre, "nombre_materia": nombre, "fuente_url": url})
    with open(salida, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0]), delimiter="\t")
        w.writeheader()
        w.writerows(filas)
    print(f"{len(filas)} filas de {len({f['programa'] for f in filas})} programas", file=sys.stderr)
    for f in fuera:
        print("  fuera:", f, file=sys.stderr)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
