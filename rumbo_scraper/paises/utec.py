"""Uruguay, Universidad Tecnológica (UTEC): the plan of each career, from the PDF its own career page links.

A UTEC career page (``.../carreras/<carrera>/``) links ``.../plan-de-estudios/``, which is the plan's PDF. Its semester tables
(``PRIMER SEMESTRE ...``, then ``Código | Unidad Curricular | Horas | Créditos | Previas``) give each unit whole, even when
its name wraps over two lines. The year of a unit is its semester's (1-2 → 1, 3-4 → 2, ...).

Other careers publish only a one-page grid (``SEMESTRE 1 ... SEMESTRE 10`` across the top, each unit a few lines in its
semester's column, a blank line between units): `materias_de_grilla` reads those, by the columns the headers set and the
gaps between lines, and leaves out row labels (in capitals), placeholders (optativas, Programas Especiales) and broken names.

    python -m rumbo_scraper.paises.utec ARCHIVO.tsv     writes the rows for `planes cargar` (nothing is loaded here)
"""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from pathlib import Path

from rumbo_scraper.paises import planes

PAIS, CODIGO = "URY", "universidad-tecnologica-del-uruguay"
_SEMESTRE = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5, "sexto": 6, "septimo": 7, "séptimo": 7,
             "octavo": 8, "noveno": 9, "decimo": 10, "décimo": 10}
_ROTULO = re.compile(r"(?i)^(" + "|".join(_SEMESTRE) + r")\s+semestre\b")
_NUMERO = re.compile(r"^(\d+([.,]\d+)?|-)$")
_CODIGO = re.compile(r"^([A-Za-z0-9][\w\- ]{0,24})?$")
_NO_ES_UNIDAD = re.compile(r"(?i)^(unidades?( curriculares?)?|subtotal|total.*|obs.*)$")


def materias_del_plan(pdf: Path) -> list[tuple[int, str, str]]:
    """(year, semester as the plan names it, unit name), in the order of the plan, each name once."""
    import pdfplumber

    vistas: dict[str, tuple[int, str, str]] = {}
    semestre = 0
    with pdfplumber.open(pdf) as documento:
        for pagina in documento.pages[:90]:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [re.sub(r"\s+", " ", c or "").strip() for c in fila]
                    if not celdas:
                        continue
                    rotulo = _ROTULO.match(celdas[0])
                    if rotulo:
                        semestre = _SEMESTRE[rotulo[1].lower()]
                        continue
                    if (semestre and len(celdas) >= 5 and _CODIGO.match(celdas[0]) and celdas[1]
                            and not _NO_ES_UNIDAD.match(celdas[1]) and re.search(r"[A-Za-zÁÉÍÓÚáéíóúñ]{3}", celdas[1])
                            and all(_NUMERO.match(c) for c in celdas[2:5])):
                        nombre = re.sub(r"\s+", " ", celdas[1].replace("\n", " ")).strip()
                        nombre = re.sub(r"[\s⛞❖*†]+$", "", nombre)
                        vistas.setdefault(nombre, ((semestre + 1) // 2, f"semestre {semestre}", nombre))
    return list(vistas.values())


_RELLENO = re.compile(r"(?i)^(programas especiales|semestral optativa|nivelación|optativas?\b.*|opcional\b.*|eje \d\b.*"
                     r"|actividades del departamento\b.*)$")


def materias_de_grilla(pdf: Path) -> list[tuple[int, str, str]]:
    """(year, semester, unit name) from a plan drawn as a grid of semester columns, each name once."""
    import pdfplumber

    vistas: dict[str, tuple[int, str, str]] = {}
    with pdfplumber.open(pdf) as documento:
        if len(documento.pages) > 10:
            return []
        paginas = [(pagina.extract_text() or "")[:80] for pagina in documento.pages]
        grillas = [(i, _bloques_de_grilla(pagina)) for i, pagina in enumerate(documento.pages)]
        grillas = [(i, b) for i, b in grillas if b]
        # Two grids of the same semesters are two versions of the plan (Tecnólogo Químico: «PLAN DE ESTUDIOS (2004)» and
        # the current one): the one without a year is taken; with no way to tell them apart, none.
        semestres = [{s for s, _ in b} for _, b in grillas]
        if any(a & b for k, a in enumerate(semestres) for b in semestres[k + 1:]):
            vigentes = [(i, b) for i, b in grillas if not re.search(r"\((19|20)\d\d\)", paginas[i])]
            if len(vigentes) != 1:
                return []
            grillas = vigentes
        bloques = [b for _, bs in grillas for b in bs]
        # A grid whose text the PDF keeps out of order (rotated labels, footnotes inside the columns) gives pieces that
        # start lowercase or with a numeral: such a document is left for another reader, not loaded in pieces.
        raros = [n for _, n in bloques if not re.match(r"[A-ZÁÉÍÓÚÑ]", n) or ":" in n
                 or re.match(r"(I|II|III|IV|V|VI|VII|VIII|IX|X)\b", n)]
        if len(raros) > 0.05 * len(bloques):
            return []
    for semestre, nombre in bloques:
        nombre = re.sub(r"\s*\(optativa \d\)\.?$", "", nombre, flags=re.I)
        nombre = re.sub(r"\s*\(\*+\)", "", nombre)  # a footnote's mark
        nombre = re.sub(r"\s*\(con módulo [^)]*\)", "", nombre)
        nombre = re.sub(r"[\s*.]+$", "", nombre)
        if (not re.search(r"[a-záéíóúñ]{3}", nombre) or _RELLENO.match(nombre) or nombre.endswith("-")
                or nombre.count("(") != nombre.count(")") or re.search(r"[a-záéíóúñ]- ", nombre)):
            continue
        vistas.setdefault(nombre, ((semestre + 1) // 2, f"semestre {semestre}", nombre))
    return list(vistas.values())


def _bloques_de_grilla(pagina) -> list[tuple[int, str]]:
    palabras = pagina.extract_words(extra_attrs=["size", "fontname"])
    cabezas = sorted((w["x0"], int(n["text"]), w["bottom"]) for w, n in zip(palabras, palabras[1:])
                     if w["text"].upper() == "SEMESTRE" and re.fullmatch(r"\d{1,2}", n["text"]) and abs(n["top"] - w["top"]) < 2)
    if len(cabezas) < 2:
        return []
    arriba = max(c[2] for c in cabezas)
    bordes = [c[0] - 6 for c in cabezas] + [cabezas[-1][0] + (cabezas[-1][0] - cabezas[-2][0]) - 6]
    cuerpo = [w for w in palabras if w["top"] > arriba + 2 and bordes[0] <= w["x0"] < bordes[-1]]
    if not cuerpo:
        return []
    letra = lambda w: (w["fontname"].split("+")[-1], round(w["size"], 1))  # noqa: E731  (subset prefixes differ)
    comun = Counter(letra(w) for w in cuerpo).most_common(1)[0][0]
    cuerpo = [w for w in cuerpo if letra(w) == comun]
    bloques = []
    for k, (_, semestre, _) in enumerate(cabezas):
        lineas: list[list] = []
        for w in sorted((w for w in cuerpo if bordes[k] <= w["x0"] < bordes[k + 1]), key=lambda w: (round(w["top"]), w["x0"])):
            if lineas and abs(lineas[-1][0] - w["top"]) < 2:
                lineas[-1][1].append(w["text"])
            else:
                lineas.append([w["top"], [w["text"]]])
        paso = min([b[0] - a[0] for a, b in zip(lineas, lineas[1:])] or [0])
        actual, previa = [], None
        for arriba_linea, texto in lineas:
            if previa is not None and arriba_linea - previa > paso * 8:  # past the grid: its legend («Anual», «Pasantía»)
                break
            if previa is not None and arriba_linea - previa > paso * 1.5:
                bloques.append((semestre, actual))
                actual = []
            actual.append(" ".join(texto))
            previa = arriba_linea
        if actual:
            bloques.append((semestre, actual))
    salida = []
    for semestre, renglones in bloques:
        nombre = ""
        for renglon in renglones:  # "Abasteci-" / "miento": the word the grid broke
            nombre = nombre[:-1] + renglon if re.search(r"[a-záéíóúñ]-$", nombre) and renglon[:1].islower() else f"{nombre} {renglon}"
        nombre = re.sub(r"\s+", " ", nombre).strip()
        if nombre != nombre.upper():
            salida.append((semestre, nombre))
    return salida


def _parecidos(a: list, b: set[str]) -> bool:
    nombres = {m[2] for m in a}
    return bool(nombres) and len(nombres & b) >= 0.8 * min(len(nombres), len(b))


def escribir(destino: Path) -> None:
    programas = planes._psql(
        "select programa, nivel, fuente_url, coalesce(duracion_anios, 0) from paises_programas "
        f"where pais = '{PAIS}' and codigo_institucion = '{CODIGO}' and not tiene_plan order by programa;").strip().splitlines()
    filas, sin_plan, por_documento, repartidos = [], [], {}, {}
    for linea in programas:
        programa, nivel, url, duracion = linea.split("\t")
        por_documento.setdefault(url.rstrip("/"), []).append((float(duracion), programa))
    dueno = {url: max(lista)[1] for url, lista in por_documento.items()}
    cargados: dict[str, set[str]] = {}
    for linea in planes._psql(
            "select p.programa, m.nombre_materia from paises_materias m join paises_programas p on p.id = m.programa_id "
            f"where p.pais = '{PAIS}' and p.codigo_institucion = '{CODIGO}';").strip().splitlines():
        programa, nombre = linea.split("\t")
        cargados.setdefault(programa, set()).add(nombre)
    for linea in programas:
        programa, nivel, url, _ = linea.split("\t")
        if dueno[url.rstrip("/")] != programa:
            sin_plan.append((programa, f"comparte el documento con «{dueno[url.rstrip('/')]}», que es el más largo"))
            continue
        plan_url = url.rstrip("/") + "/plan-de-estudios/"
        try:
            documento = planes.descargar(plan_url)
        except Exception as error:
            sin_plan.append((programa, f"no se pudo bajar ({str(error)[:60]})"))
            continue
        if documento.suffix != ".pdf":
            sin_plan.append((programa, "su página de plan no es un PDF"))
            continue
        materias = materias_del_plan(documento)
        if len(materias) < 8:
            materias = materias_de_grilla(documento)
        if len(materias) < 8:
            sin_plan.append((programa, f"el PDF da {len(materias)} unidades"))
            continue
        ya = [p for p, nombres in cargados.items() if _parecidos(materias, nombres)]
        if ya:
            sin_plan.append((programa, f"su plan es el de «{ya[0]}», ya cargado (carrera con título intermedio)"))
            continue
        if any(_parecidos(materias, {n for _, _, n in m}) for m, _ in repartidos.values()):
            duena = next(p for p, (m, _) in repartidos.items() if _parecidos(materias, {n for _, _, n in m}))
            sin_plan.append((programa, f"el mismo plan que «{duena}» (carrera con título intermedio): no se repite"))
            continue
        repartidos[programa] = (materias, nivel)
        filas += [[PAIS, CODIGO, programa, nivel, anio, periodo, nombre, plan_url] for anio, periodo, nombre in materias]
        print(f"{programa[:70]:70} {len(materias):3} unidades")
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow(planes.COLUMNAS)
        escritor.writerows(filas)
    for programa, motivo in sin_plan:
        print(f"SIN PLAN  {programa[:60]:60} {motivo}")
    print(f"{len(filas)} filas de {len(programas) - len(sin_plan)} programas en {destino}")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
