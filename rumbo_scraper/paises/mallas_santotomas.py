"""Plans of studies of Santo Tomás (Chile): the technical centre, the institute and the university, from the brochure PDF
each career's page links. The grid is a column per semester and a box per subject.

    python -m rumbo_scraper.paises.mallas_santotomas SALIDA.tsv CON_MODALIDAD.tsv

writes the rows `planes cargar` reads. A grid is taken only if every box has a text and every text is in a box. The registry has
one programme for the classroom and the online versions of a career: where their grids differ, or only one could be read, the
rows go to the second file, which has two more columns (modalidad, sede).
"""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_chile_pdf import _legible
from rumbo_scraper.paises.mallas_pdf_peru import _bajar, _entera
from rumbo_scraper.paises.mallas_web import clave

SITIOS = {"260": "cftsantotomas", "116": "ipsantotomas", "13": "ust"}
SIN_PESO = {"en", "de", "del", "la", "las", "los", "el", "y", "e", "a", "carrera", "online", "vespertino", "flexclass"}
OTRO_PLAN = re.compile(r"continuidad|advance|ejecutivo|segunda|prosecucion|admision")
# A milestone some university grids write upright between two semesters; it is not a subject.
HITO = re.compile(r"(?i)(?:EvaluacióndelDesarrollodeCompetenciasI*(?:\(\*+\))?)+")
ROTULO = re.compile(r"CERTIFICACIÓN|ASIGNATURAS$|FORMACIÓN$|TÉCNICO$")


def llave(nombre: str) -> tuple[str, ...]:
    return tuple(p for p in clave(nombre).split() if p not in SIN_PESO)


def columnas(semestres: list[dict], cajas: list[dict]) -> list[tuple[float, float]]:
    """The (left, right) of each semester's column, from the boxes under its label; empty if a label has none."""
    salida = []
    for s in semestres:
        propias = [c for c in cajas if min(c["x1"], s["x1"]) - max(c["x0"], s["x0"]) > (s["x1"] - s["x0"]) * 0.6]
        if not propias:
            return []
        salida.append((min(c["x0"] for c in propias), max(c["x1"] for c in propias)))
    return salida


def textos(palabras: list[dict]) -> list[dict]:
    """The words of one column joined into texts: a gap taller than a line and a half starts another one."""
    lineas: list[list[dict]] = []
    for p in sorted(palabras, key=lambda p: (p["top"], p["x0"])):
        if lineas and p["top"] - lineas[-1][0]["top"] < p["size"] * 0.5:
            lineas[-1].append(p)
        else:
            lineas.append([p])
    grupos: list[list[list[dict]]] = []
    for linea in lineas:
        if (grupos and linea[0]["top"] - grupos[-1][-1][0]["top"] < linea[0]["size"] * 1.5
                and abs(linea[0]["size"] - grupos[-1][-1][0]["size"]) < 0.6):  # a label is of another size
            grupos[-1].append(linea)
        else:
            grupos.append([linea])
    salida = []
    for g in grupos:
        nombre = " ".join(p["text"] for linea in g for p in sorted(linea, key=lambda p: p["x0"]))
        nombre = re.sub(r"\s*\(?\*+\)?", "", nombre).strip()
        nombre = re.sub(r"(?<=[a-záéíóúñ])- (?=[a-záéíóúñ])", "", nombre)
        salida.append({"nombre": nombre, "x": sum(p["x0"] + p["x1"] for l in g for p in l) / 2 / sum(map(len, g)),
                       "y": (g[0][0]["top"] + g[-1][0]["bottom"]) / 2})
    return salida


def carteles(palabras: list[dict]) -> list[tuple[float, float, float, float]]:
    """The boxes (x0, top, x1, bottom) of what is no subject: the labels in capitals of a certificate ("CERTIFICACIÓN
    ACADÉMICA: …") and the mark "A + S" (service learning)."""
    zonas = []
    for inicio in palabras:
        if inicio["text"] == "+":
            zonas += [(p["x0"], p["top"], p["x1"], p["bottom"]) for p in palabras if p["text"] in ("A", "+", "S")
                      and abs(p["top"] - inicio["top"]) < 2 and abs(p["x0"] - inicio["x0"]) < inicio["size"] * 2]
        if re.fullmatch(r"\d\d\.\d{3}", inicio["text"]):  # the number of a law, a mark over the subjects that deal with it
            zonas.append((inicio["x0"], inicio["top"], inicio["x1"], inicio["bottom"]))
        if not ROTULO.match(inicio["text"]):
            continue
        propias = [inicio]
        while True:
            nueva = next((p for p in palabras if p not in propias and p["text"] == p["text"].upper()
                          and abs(p["size"] - inicio["size"]) < 0.3 and any(
                              (abs(p["top"] - q["top"]) < 2 and -1 < max(p["x0"] - q["x1"], q["x0"] - p["x1"]) < p["size"])
                              or (2 <= p["top"] - q["top"] < p["size"] * 1.3 and p["x0"] < q["x1"] and q["x0"] < p["x1"])
                              for q in propias)), None)
            if nueva is None:
                break
            propias.append(nueva)
        zonas += [(p["x0"], p["top"], p["x1"], p["bottom"]) for p in propias]
    return zonas


def cruza(palabras: list[dict], columna) -> bool:
    """Whether a line of text goes from one column into the next (a subject of two periods): it would be cut in two names."""
    for p in palabras:
        if columna(p) is None:
            continue
        if columna({"x0": p["x0"], "x1": p["x0"]}) != columna({"x0": p["x1"], "x1": p["x1"]}):
            return True
        if any(abs(q["top"] - p["top"]) < 1 and 0 <= q["x0"] - p["x1"] < p["size"] * 0.5 and columna(q) not in (None, columna(p))
               for q in palabras):
            return True
    return False


def armar(limites: list[tuple[float, float]], cajas: list[dict], por_columna: list[list[dict]]) -> dict[int, list[str]]:
    """`cajas`: every filled box of the grid. `por_columna`: the texts of each semester."""
    ciclos: dict[int, list[str]] = {}
    for n, ((x0, x1), propios) in enumerate(zip(limites, por_columna), 1):
        for t in propios:
            # The practice at the end has often no box: it is told from a note by being centred in its column.
            if abs((x0 + x1) / 2 - t["x"]) > 3 and not any(c["x0"] - 2 < t["x"] < c["x1"] + 2 and c["top"] - 2 < t["y"] < c["bottom"] + 2 for c in cajas):
                return {}
            if not re.search(r"[a-záéíóúñ]", t["nombre"]) and len(t["nombre"]) > 5:
                return {}
        ciclos[n] = [t["nombre"] for t in propios]
    todos = [t for propios in por_columna for t in propios]
    for c in cajas:
        blanca = c.get("non_stroking_color") in ((1, 1, 1), (1.0, 1.0, 1.0))  # some grids keep a white box with nothing in it
        if not blanca and not any(c["x0"] - 2 < t["x"] < c["x1"] + 2 and c["top"] - 2 < t["y"] < c["bottom"] + 2 for t in todos):
            return {}
    return _entera(ciclos)


def malla(pagina) -> dict[int, list[str]]:
    """The online grids of four years come in two rows of ten bimesters, one under the other."""
    palabras = pagina.extract_words(x_tolerance=1.5, y_tolerance=2, extra_attrs=["size", "fontname"])
    filas: list[list[dict]] = []
    for p in sorted((p for p in palabras if p["text"] in ("SEMESTRE", "BIMESTRE")), key=lambda p: p["top"]):
        if filas and p["top"] - filas[-1][0]["top"] < 3:
            filas[-1].append(p)
        else:
            filas.append([p])
    ciclos: dict[int, list[str]] = {}
    for i, fila in enumerate(filas):
        tope = filas[i + 1][0]["top"] - 20 if i + 1 < len(filas) else None
        propios = _fila(pagina, palabras, sorted(fila, key=lambda p: p["x0"]), len(ciclos), tope)
        if not propios:
            return {}
        previos = len(ciclos)
        ciclos.update({previos + n: ms for n, ms in propios.items()})
    return _entera(ciclos)


def _fila(pagina, palabras: list[dict], semestres: list[dict], previos: int, tope: float | None) -> dict[int, list[str]]:
    if len(semestres) < 3:
        return {}
    arriba = semestres[0]["bottom"] + 2
    numeros = [next((p["text"] for p in palabras if 0 <= p["x0"] - s["x1"] < 8 and abs(p["bottom"] - s["bottom"]) < 6), "")
               for s in semestres]
    if numeros != [str(previos + n) for n in range(1, len(semestres) + 1)]:
        return {}
    cierres = [p["top"] for p in palabras if re.match(r"T[IÍ]TULO", p["text"]) and p["top"] > arriba + 60 and p["x0"] > semestres[0]["x0"] - 20
               and (tope is None or p["top"] < tope)] or ([tope] if tope else [])
    if not cierres:
        return {}
    abajo = min(cierres) - 3
    figuras = [f for f in pagina.rects + pagina.curves
               if f["fill"] and f["top"] > arriba - 4 and f["bottom"] < abajo + 3 and f["width"] > 40 and f["height"] > 17]
    if not figuras:
        return {}
    ancho = Counter(round(f["width"]) for f in figuras).most_common(1)[0][0]
    unidades = [f for f in figuras if abs(f["width"] - ancho) < 5]
    limites = columnas(semestres, unidades)
    if not limites:
        return {}
    zonas = carteles([p for p in palabras if arriba < p["top"] < abajo])

    def cartel(c: dict) -> bool:
        x, y = (c["x0"] + c["x1"]) / 2, (c["top"] + c["bottom"]) / 2
        return "Cond" in c["fontname"] or any(a <= x <= b and t <= y <= z for a, t, b, z in zonas)

    # The labels of the certifications are not subjects; the condensed type is theirs alone.
    rotulos = [p for p in palabras if arriba < p["top"] < abajo and cartel(p)]
    if any(re.search(r"[a-záéíóúñ]{3}", p["text"]) and limites[0][0] < p["x0"] < limites[-1][1] for p in rotulos):
        return {}
    cajas = [f for f in figuras if f["width"] > ancho - 5 and f["height"] < 200
             and not any(f["x0"] - 2 < p["x0"] and p["x1"] < f["x1"] + 2 and f["top"] - 1 < p["top"] and p["bottom"] < f["bottom"] + 2
                         and f["height"] < 32 for p in rotulos)]
    verticales = "".join(c["text"] for c in pagina.chars if not c["upright"] and limites[0][0] < c["x0"] < limites[-1][1]
                         and arriba < c["top"] < abajo and c["text"].strip())
    if verticales and not HITO.fullmatch(verticales):
        return {}
    # A long name may stick out of its box: up to half of the space between two columns is its own.
    margen = max(3, min([b[0] - a[1] for a, b in zip(limites, limites[1:])], default=6) / 2)

    def columna(c: dict) -> int | None:
        return next((n for n, (x0, x1) in enumerate(limites) if x0 - margen < (c["x0"] + c["x1"]) / 2 < x1 + margen), None)

    # A text between two columns would be lost without a trace.
    if any(c["upright"] and c["text"].strip() and not cartel(c) and arriba < c["top"] and c["bottom"] < abajo
           and limites[0][0] - 8 < c["x1"] and c["x0"] < limites[-1][1] + 8 and columna(c) is None for c in pagina.chars):
        return {}
    if cruza([p for p in palabras if arriba < p["top"] < abajo and not cartel(p)], columna):
        return {}
    por_columna = []
    for n in range(len(limites)):
        propia = pagina.filter(lambda o: o["object_type"] != "char" or (
            o["upright"] and arriba < o["top"] and o["bottom"] < abajo and not cartel(o) and columna(o) == n))
        por_columna.append(textos(propia.extract_words(x_tolerance=1.5, y_tolerance=2, extra_attrs=["size"])))
    return armar(limites, cajas, por_columna)


def _leer(url: str) -> tuple[int, dict[int, list[str]]]:
    """(periods in a year, the subjects of each period): the online grids go by bimester, five a year."""
    import pdfplumber

    documento = _bajar(url)
    if documento is None or documento.suffix != ".pdf":
        return 2, {}
    with pdfplumber.open(documento) as pdf:
        halladas = [(5 if "BIMESTRE" in pagina.extract_text() else 2, c) for pagina in pdf.pages if (c := malla(pagina))]
    return halladas[0] if len(halladas) == 1 and _legible(halladas[0][1]) else (2, {})


def _carreras(sitio: str) -> list[tuple[str, str]]:
    indice = _bajar(f"https://www.{sitio}.cl/carreras-sitemap.xml")
    return [(u, u.rstrip("/").rsplit("/", 1)[-1]) for u in sorted(set(re.findall(
        rf"https://www\.{sitio}\.cl/carreras/[a-z0-9-]+/", indice.read_text(errors="ignore") if indice else "")))]


def _folleto(url: str) -> str:
    pagina = _bajar(url)
    pdfs = {u for u in re.findall(r'href="(https://www\.(?:cftsantotomas|ipsantotomas|ust)\.cl/[^"]+\.pdf)"',
                                  pagina.read_text(errors="ignore") if pagina else "") if not re.search(r"(?i)perfil|egreso", u)}
    return pdfs.pop() if len(pdfs) == 1 else ""


def escribir(destino: Path, con_modalidad: Path) -> None:
    filas, aparte = [], []
    for codigo, sitio in SITIOS.items():
        carreras = [(u, s) for u, s in _carreras(sitio) if not OTRO_PLAN.search(s)]
        with ThreadPoolExecutor(4) as hilos:
            pdfs = list(hilos.map(_folleto, [u for u, _ in carreras]))
        with ProcessPoolExecutor(4) as procesos:
            leidas = dict(zip([u for u in pdfs if u], procesos.map(_leer, [u for u in pdfs if u])))
        por_llave: dict[tuple[str, ...], list[tuple[str, str]]] = {}
        for (_, nombre), pdf in zip(carreras, pdfs):
            por_llave.setdefault(llave(nombre.replace("-", " ")), []).append((nombre, pdf))
        base: dict[tuple[str, ...], list[tuple[str, str, float]]] = {}
        for renglon in planes._psql("select programa, nivel, coalesce(max(duracion_anios), 0) from paises_programas where pais='CHL' "
                                    f"and codigo_institucion='{codigo}' and nivel in ('grado','tecnicatura','pregrado') "
                                    "and not tiene_plan group by 1, 2;").splitlines():
            if renglon:
                programa, nivel, anios = renglon.split("\t")
                base.setdefault(llave(programa), []).append((programa, nivel, float(anios)))
        for k, versiones in por_llave.items():
            mallas = [(n, u, leidas.get(u, (2, {}))) for n, u in versiones]
            iguales = all(c == mallas[0][2] for *_, c in mallas)
            destinos = base.pop(k, [])
            for nombre, url, (por_anio, ciclos) in mallas[:1] if iguales else mallas:
                modalidad = "distancia" if "online" in nombre else "" if iguales else "presencial"
                nota = modalidad
                if "flexclass" in nombre:
                    nota, ciclos = "semipresencial", {}
                largo = max(ciclos, default=0) / por_anio
                propios = [d for d in destinos if ciclos and (not d[2] or abs(d[2] - largo) <= 1)]
                if ciclos and len(propios) < len(destinos):
                    nota += f" la malla es de {largo:.1f} años y el registro dice {[d[2] for d in destinos]}"
                print(f"{sitio[:3]} {nombre[:52]:52} {len(ciclos):2} per {sum(map(len, ciclos.values())):3} mat -> {len(propios)} {nota}")
                nuevas = [["CHL", codigo, programa, nivel, (n - 1) // por_anio + 1, f"semestre {n}" if por_anio == 2 else "", m, url]
                          for programa, nivel, _ in propios for n, ms in sorted(ciclos.items()) for m in ms]
                if modalidad:
                    aparte += [[*f, modalidad, ""] for f in nuevas]
                else:
                    filas += nuevas
        print("sin plan: " + "; ".join(sorted(p for ps in base.values() for p, _, _ in ps)))
    for ruta, columnas_, contenido in ((destino, planes.COLUMNAS, filas), (con_modalidad, (*planes.COLUMNAS, "modalidad", "sede"), aparte)):
        with open(ruta, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter="\t", lineterminator="\n")
            w.writerow(columnas_)
            w.writerows(contenido)
        print(f"{len(contenido)} filas en {ruta.name}")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]), Path(sys.argv[2]))
