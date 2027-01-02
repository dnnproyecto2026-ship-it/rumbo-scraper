"""Plans of studies of Universidad Diego Portales (Chile), from the 2027 grid PDF each career's admission page links.

    python -m rumbo_scraper.paises.mallas_udp SALIDA.tsv

writes the rows `planes cargar` reads. The careers are those of admision.udp.cl/carrera-sitemap.xml; each page links one
grid PDF with its "Descargar malla" button (the page's interactive grid sits behind a form that asks for an email and a
phone number: it is not used). The grid is the page whose title starts "Malla curricular": a two-digit number and
"SEMESTRE" head each column, and each subject is a cell with a coloured bar on its left. A cell's name is the text in the
bar's band, right of the bar and left of the next column, in the cell's largest type (the smaller line under an elective
says where it may be taken). A grid is taken only if every bar falls under a heading, every heading has subjects, no
word of the grid's size lies outside a cell and the number of columns is the career's duration.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_chile_pdf import _legible
from rumbo_scraper.paises.mallas_pdf_peru import _bajar
from rumbo_scraper.paises.mallas_umayor import _unir

SITIO = "https://admision.udp.cl"
CODIGO = "3"
# The admission page -> the programme as the registry names it (every programme of that name gets the grid).
CARRERAS = {
    "administracion-publica": "ADMINISTRACION PUBLICA", "antropologia": "ANTROPOLOGIA", "arquitectura": "ARQUITECTURA",
    "artes-visuales": "ARTES VISUALES", "ciencia-politica": "CIENCIA POLITICA", "cine-de-animacion": "CINE DE ANIMACION",
    "cine-y-realizacion-audiovisual": "CINE Y REALIZACION AUDIOVISUAL", "contador-auditor": "CONTADOR AUDITOR",
    "contador-auditor-contador-publico": "CONTADOR AUDITOR-CONTADOR PUBLICO", "derecho": "DERECHO", "diseno": "DISEÑO",
    "enfermeria": "ENFERMERIA", "ingenieria-civil-industrial": "INGENIERIA CIVIL INDUSTRIAL",
    "ingenieria-civil-en-ciencia-de-datos-e-inteligencia-artificial": "INGENIERIA CIVIL EN CIENCIA DE DATOS E INTELIGENCIA ARTIFICIAL",
    "ingenieria-civil-en-informatica-y-telecomunicaciones": "INGENIERIA CIVIL EN INFORMATICA Y TELECOMUNICACIONES",
    "ingenieria-civil-en-obras-civiles": "INGENIERIA CIVIL EN OBRAS CIVILES",
    "ingenieria-en-control-de-gestion": "INGENIERIA EN CONTROL DE GESTION",
    "ingenieria-en-industria-y-logistica": "INGENIERIA EN INDUSTRIA Y LOGISTICA",
    "ingenieria-en-informatica-y-gestion": "INGENIERIA EN INFORMATICA Y GESTION", "kinesiologia": "KINESIOLOGIA",
    "licenciatura-en-historia": "LICENCIATURA EN HISTORIA", "literatura-creativa": "LITERATURA CREATIVA",
    "medicina": "MEDICINA", "obstetricia-y-neonatologia": "OBSTETRICIA Y NEONATOLOGIA", "odontologia": "ODONTOLOGIA",
    "pedagogia-en-educacion-diferencial-con-mencion-en-desarrollo-cognitivo":
        "PEDAGOGIA EN EDUCACION DIFERENCIAL CON MENCION EN DESARROLLO COGNITIVO",
    "pedagogia-en-educacion-general-basica": "PEDAGOGIA EN EDUCACION GENERAL BASICA",
    "pedagogia-en-educacion-parvularia": "PEDAGOGIA EN EDUCACION PARVULARIA", "pedagogia-en-ingles": "PEDAGOGIA EN INGLES",
    "pedagogia-media-en-historia-y-ciencias-sociales": "PEDAGOGIA EN HISTORIA Y CIENCIAS SOCIALES",
    "pedagogia-media-en-lengua-castellana-y-comunicacion": "PEDAGOGIA EN LENGUA CASTELLANA Y COMUNICACION",
    "pedagogia-media-en-matematica": "PEDAGOGIA MEDIA EN MATEMATICA", "periodismo": "PERIODISMO",
    "psicologia": "PSICOLOGIA", "publicidad": "PUBLICIDAD", "sociologia": "SOCIOLOGIA",
    "bachillerato-en-administracion-y-economia": "BACHILLERATO EN ADMINISTRACION Y ECONOMIA",
    "bachillerato-en-ciencias-sociales-y-humanidades": "BACHILLERATO EN CIENCIAS SOCIALES Y HUMANIDADES",
    "ingenieria-civil-plan-comun": "INGENIERIA CIVIL PLAN COMUN",
}
NIVEL = {"BACHILLERATO EN ADMINISTRACION Y ECONOMIA": "pregrado", "BACHILLERATO EN CIENCIAS SOCIALES Y HUMANIDADES": "pregrado",
         "INGENIERIA CIVIL PLAN COMUN": "pregrado"}
# Left out: Ingeniería Comercial, Ingeniería en Administración de Empresas and Tecnología Médica (one page per mention, one
# grid for all, and the registry has one programme or two of other lengths), and INGENIERIA CIVIL (6 years in the registry:
# no page of that name).


def _barras(pagina, arriba: float) -> list[tuple[float, float, float, float]]:
    vistas: list[tuple[float, float, float, float]] = []
    for f in pagina.rects + pagina.curves:
        caja = (f["x0"], f["top"], f["x1"], f["bottom"])
        if 3 <= caja[2] - caja[0] <= 14 and caja[3] - caja[1] > 20 and caja[1] > arriba \
                and not any(abs(caja[0] - v[0]) < 3 and abs(caja[1] - v[1]) < 3 and abs(caja[3] - v[3]) < 3 for v in vistas):
            vistas.append(caja)
    return vistas


def _letras(pagina) -> list[dict]:
    """The page's upright characters, each once (some grids draw every letter twice, fill and outline)."""
    vistas, letras = set(), []
    for c in pagina.chars:
        clave = (c["text"], round(c["x0"]), round(c["top"]))
        if c["upright"] and clave not in vistas:
            vistas.add(clave)
            letras.append(c)
    return letras


def _renglones(letras: list[dict]) -> list[str]:
    lineas: list[list[dict]] = []
    for c in sorted(letras, key=lambda c: (c["top"], c["x0"])):
        if lineas and abs(lineas[-1][0]["top"] - c["top"]) < 1.5:
            lineas[-1].append(c)
        else:
            lineas.append([c])
    salida = []
    for linea in lineas:
        texto, fin = "", None
        for c in sorted(linea, key=lambda c: c["x0"]):
            if fin is not None and c["x0"] - fin > 0.25 * c["size"] and not texto.endswith(" "):
                texto += " "
            texto += c["text"]
            fin = c["x1"]
        salida.append(texto.strip())
    return [t for t in salida if t]


class SinMalla(ValueError):
    pass


def _palabras(letras: list[dict]) -> list[dict]:
    """Words of the characters, each with its box and type size: split where the gap is a quarter of the type."""
    palabras: list[dict] = []
    for c in sorted(letras, key=lambda c: (round(c["top"]), c["x0"])):
        ultima = palabras[-1] if palabras else None
        if c["text"].isspace():
            if ultima:
                ultima["cerrada"] = True
            continue
        if ultima and not ultima.get("cerrada") and abs(ultima["top"] - c["top"]) < 1.5 \
                and -1 < c["x0"] - ultima["x1"] <= 0.25 * c["size"]:
            ultima.update(text=ultima["text"] + c["text"], x1=c["x1"], size=max(ultima["size"], c["size"]))
        else:
            palabras.append({k: c[k] for k in ("text", "x0", "x1", "top", "bottom", "size")})
    return palabras


def malla(pagina) -> dict[int, list[str]]:
    """The page's grid, or SinMalla with the reason it is not taken."""
    letras = _letras(pagina)
    palabras = _palabras(letras)
    numeros = sorted((p for p in palabras if re.fullmatch(r"\d\d", p["text"]) and p["size"] > 11), key=lambda p: p["x0"])
    numeros = [p for p in numeros if numeros and abs(p["top"] - numeros[0]["top"]) < 3]
    if len(numeros) < 2 or [int(p["text"]) for p in numeros] != list(range(1, len(numeros) + 1)):
        raise SinMalla("sin numeros de semestre")
    arriba = numeros[0]["bottom"] + 8  # the "SEMESTRE" under each number
    barras = _barras(pagina, arriba)
    if not barras:
        raise SinMalla("sin barras")
    # A cell's bar is at its column's left edge, left of the number's centre: the column is the first centre right of it.
    # Columns may differ in width, so each runs from its leftmost bar to the next column's.
    centros = [(p["x0"] + p["x1"]) / 2 for p in numeros]
    columna: dict[int, list[tuple[float, float, float, float]]] = {n: [] for n in range(len(centros))}
    for barra in barras:
        n = next((i for i, c in enumerate(centros) if barra[0] < c), None)
        if n is None or centros[n] - barra[0] > (centros[n] - centros[n - 1] if n else centros[1] - centros[0]):
            raise SinMalla("barra fuera de las columnas")
        columna[n].append(barra)
    if any(not bs for bs in columna.values()):
        raise SinMalla("semestre sin materias")
    izquierda = [min(b[0] for b in columna[n]) for n in range(len(centros))]
    derecha = izquierda[1:] + [float(pagina.width)]
    ciclos: dict[int, list[tuple[float, str]]] = {n + 1: [] for n in range(len(centros))}
    usadas: set[int] = set()
    tamanios: list[float] = []
    for n, bs in columna.items():
        for barra in bs:
            dentro = [(i, c) for i, c in enumerate(letras) if barra[2] - 0.5 <= c["x0"] < derecha[n] - 1
                      and barra[1] - 1 <= (c["top"] + c["bottom"]) / 2 <= barra[3] + 1]
            if not dentro:
                raise SinMalla("celda vacia")
            usadas |= {i for i, _ in dentro}
            mayor = max(c["size"] for _, c in dentro)
            tamanios.append(mayor)
            renglones = _renglones([c for _, c in dentro if c["size"] > mayor - 0.6])
            if renglones and renglones[0] == "ACI":  # the tag of an "actividad curricular integradora", in the cell's corner
                renglones = renglones[1:]
            nombre = _unir("\n".join(renglones))
            nombre = re.sub(r"\s*(?:\(\*\)|\*+)$", "", nombre).strip()  # the footnote mark of a term course
            if not nombre:
                raise SinMalla("nombre vacio")
            if nombre != "Semestre de Intercambio":  # an option to study the term abroad, not a subject
                ciclos[n + 1].append((barra[1], nombre))
    # Nothing of a subject's size may be left in a column outside its cells, from the headings to its last cell.
    tamanio = min(tamanios)
    for i, c in enumerate(letras):
        n = next((k for k in range(len(centros)) if izquierda[k] - 3 <= c["x0"] < derecha[k] - 1), None)
        if n is not None and i not in usadas and c["text"].strip() and c["size"] >= tamanio - 0.1 \
                and arriba < c["top"] and c["bottom"] < max(b[3] for b in columna[n]):
            raise SinMalla("texto fuera de las celdas")
    return {n: [m for _, m in sorted(ms)] for n, ms in ciclos.items()}


def leer(url: str) -> tuple[dict[int, list[str]], str]:
    """The document's one grid and "", or {} and why not."""
    import pdfplumber

    documento = _bajar(url)
    if documento is None or documento.suffix != ".pdf":
        return {}, "sin PDF"
    halladas, motivos = [], []
    with pdfplumber.open(documento) as pdf:
        for pagina in pdf.pages:
            try:
                halladas.append(malla(pagina))
            except SinMalla as motivo:
                motivos.append(str(motivo))
    if len(halladas) != 1:
        return {}, f"{len(halladas)} grillas" if halladas else "; ".join(motivos)
    if not _legible(halladas[0]):
        return {}, "letras sueltas o palabras pegadas"
    return halladas[0], ""


def _pdf(carrera: str) -> str:
    pagina = _bajar(f"{SITIO}/carrera/{carrera}/")
    enlaces = set(re.findall(r'class="btn-like-a" href="([^"]+\.pdf)"', pagina.read_text(errors="ignore"))) if pagina else set()
    return enlaces.pop() if len(enlaces) == 1 else ""


def _duraciones() -> dict[str, set[float]]:
    salida = planes._psql("select programa, duracion_anios from paises_programas "
                          f"where pais = 'CHL' and codigo_institucion = '{CODIGO}' and duracion_anios is not null")
    duraciones: dict[str, set[float]] = {}
    for linea in salida.splitlines():
        programa, _, anios = linea.partition("\t")
        if anios:
            duraciones.setdefault(programa, set()).add(float(anios))
    return duraciones


def escribir(destino: Path) -> None:
    try:
        duraciones = _duraciones()
    except Exception as error:  # the check is skipped, and said so
        print(f"sin duraciones de la base: {str(error)[:80]}", file=sys.stderr)
        duraciones = {}
    filas = []
    for carrera, programa in CARRERAS.items():
        url = _pdf(carrera)
        ciclos, motivo = leer(url) if url else ({}, "la pagina no enlaza un PDF")
        anios = duraciones.get(programa, set())
        # Every programme of the name gets the grid: so all must last what it does (a registry name with two lengths is
        # an old plan beside the new one, as Contador Auditor-Contador Público's 4.5 years with no new students in 2026).
        aviso = motivo or ("" if not anios or anios == {len(ciclos) / 2} else f"base: {sorted(anios)} años")
        print(f"{programa[:55]:55} {len(ciclos):2} sem {sum(map(len, ciclos.values())):3} mat  {aviso}")
        if not ciclos or aviso:
            continue
        filas += [["CHL", CODIGO, programa, NIVEL.get(programa, "grado"), (n + 1) // 2, f"semestre {n}", m, url]
                  for n, ms in sorted(ciclos.items()) for m in ms]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
