"""The plan of studies as some universities lay it out on the career's page.

Each reader returns ``[(subject, year)]`` in the order the page gives them,
or an empty list when the page does not have the plan the way it expects;
`database.planes_documentos` checks that what comes out is the whole plan.

- UPC: an accordion per year ("Primer año"), the subjects as bullets.
- UNS: ``servicios.uns.edu.ar/grado/plan.asp``: a one-row table per subject
  ("9001 INTRODUCCION AL DERECHO | 64hs. | ..."), a one-cell table per year
  ("PRIMER AÑO"), and the electives after "MATERIAS OPTATIVAS".
- UNICEN: the "Plan de estudios" section, a heading per year ("Primer Año:")
  and the subjects as bullets or paragraphs.
- UNPSJB: a table whose year cell spans the year's rows ("PRIMERO"), or a
  table per year after its heading ("1° Año"), or year rows inside the table.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter, defaultdict
from html import unescape

from bs4 import BeautifulSoup, Tag

from rumbo_scraper.normalizers.text import clean_text, comparison_key

_ORDINALES = {"primer": 1, "primero": 1, "segundo": 2, "tercer": 3, "tercero": 3, "cuarto": 4,
              "quinto": 5, "sexto": 6}
_ANIO = re.compile(r"(?i)^\s*(primer|primero|segundo|tercer|tercero|cuarto|quinto|sexto)\s*(?:a[ñn]o)?\s*:?\s*$")
# "1° Año", "1er AÑO", "2do. Año", "1.er AÑO"
_ANIO_NUMERO = re.compile(r"(?i)^\s*(\d)\s*\.?\s*(?:er|ro|do|to|vo|mo|[°ºo])?\s*\.?\s*a[ñn]o\s*:?\s*$")
# Not subjects: an elective's slot, a heading that ends in a colon.
_NO_ES_MATERIA = re.compile(
    r"(?i)^(?:asignaturas?\s+|materias?\s+)?(?:optativas?|electivas?|seminario optativo)(?:\s+(?:[ivx]+|\d+|optativas?|electivas?))*$"
    r"|:$|^resoluci[óo]n(?!\s+de\s+(?:conflictos|problemas))|deber[áa]|^entre\s+\d|a determinar|^horas flexibles$"
    # A row's kind alone (Barceló's "Práctica", "Seminario", "Taller" column).
    r"|^(?:pr[áa]ctica|seminario|taller)$"
    # The plan's own data, not a subject: "TÍTULO DE PREGRADO: ...", "CARGA HORARIA TOTAL: ...".
    r"|^t[íi]tulo (?:de |intermedio|final)|^carga horaria|^duraci[óo]n\s*:"
    # A plan table's column heading (Morón: "Cod", "Asignatura", "Opción",
    # "Durac", "Correl" were published as subjects of 77 careers).
    r"|^(?:correl\w*|opci[oó]n|durac\w*|cod|c[oó]digo|asignatura|duraci[óo]ndelacarreraen)\.?$"
    # A term's or a duration's heading, hours, a total ("3º Cuatrimestre", "2 años
    # y medio", "120 horas", "Subtotal"); the staff of a diplomatura (UNTREF:
    # "Equipo", "Director", ": Mg. ..."); the office's hours (UNAHUR).
    r"|^\d+\s*[°º]?\s*cuatrimestre\.?$|^\d+\s+a[ñn]os(?:\s+y\s+medio)?\.?$|^(?:sub)?total$|^\d+\s+horas\.?$"
    r"|^(?:equipo|coordinador(?:a)?(?:\s+acad[ée]mico)?|docentes|director(?:a)?|comit[ée]\s+acad[ée]mico)$|^:\s"
    r"|^atenci[oó]n de lunes"
    # What the graduate will do, not a subject (UNICEN: "Realizar la programación, prueba...").
    r"|^[a-záéíóúñ]{4,}(?:ar|er|ir)\s+(?:el|la|los|las|un|una)\s\w+.*\s\w+\s\w+"
    # The page's asides (UCC's "Estamos en contacto" in 34 careers).
    r"|^estamos en contacto|^informaci[oó]n sobre la inscripci|^pre-?inscripci[oó]n|^\[?descargar|estar[áa]s en contacto|^examen de suficiencia"
    # An elective marked as such in UM's tables: "Sastrería(a)".
    r"|\(a\)$|derechos reservados")


def _texto(elemento: Tag | None) -> str:
    return clean_text(elemento.get_text(" ")).replace("\xa0", " ").strip() if elemento else ""


def desde_el_primero(materias: list[tuple[str, int]]) -> list[tuple[str, int]]:
    """A plan whose first year, or any year between, is missing is not the
    whole plan."""
    anios = {a for _, a in materias}
    return materias if anios and anios == set(range(1, max(anios) + 1)) else []


def anio_de(texto: str) -> int | None:
    """"Primer año", "PRIMERO", "1° Año", "Segundo Año:" -> the year."""
    texto = clean_text(texto).replace("\xa0", " ")
    ordinal = _ANIO.match(texto)
    if ordinal:
        return _ORDINALES[ordinal.group(1).lower()]
    numero = _ANIO_NUMERO.match(texto)
    return int(numero.group(1)) if numero else None


_LIGADURAS = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st"})


def _agregar(materias: list[tuple[str, int]], nombre: str, anio: int | None) -> None:
    # (A soft hyphen, "Seguridad" written "\u00adSeguridad", is not seen.)
    nombre = clean_text(nombre.replace("\u00ad", "")).replace("\xa0", " ").strip(" .;-–*")
    # A PDF's ligatures ("Planiﬁcación"): the letters they stand for.
    nombre = nombre.translate(_LIGADURAS)
    # A list's marks and codes: "› Nutrición" (UNAU), "COD: 101 - Guión" (UNMdP FAUD).
    nombre = re.sub(r"^(?:[›•·⏺◻▪■□◦\u2022\ufe0f\ufe0e]\s*)+", "", nombre)
    nombre = re.sub(r"(?i)^cod\.?:?\s*\d*\s*[-–]\s*", "", nombre)
    # Numbered in Roman figures: "VI.- Derecho del Trabajo I", "XI. Inglés I" (UEAN).
    nombre = re.sub(r"^[IVXL]{1,8}\s*\.-?\s*(?=[A-ZÁÉÍÓÚÑ])", "", nombre)
    # "Algebra I (anual)", "Rítmica (Cuatr.)", "Proyecto I Anual", "Matemática 1°C",
    # "(1° Cuatrimestre)", "(2do cuatrimestre)", "(Anual) Créditos 10.00": how long it runs, not its name.
    nombre = re.sub(r"(?i)\s*cr[ée]ditos\s*[\d.,]+\s*$", "", nombre)
    # "Optativa 1 (***)": the mark of a footnote.
    nombre = re.sub(r"\s*\(\*+\)\s*$", "", nombre)
    # "Redes y Comunicaciones (Sexto Semestre)": when it is taken.
    nombre = re.sub(r"(?i)\s*\((?:primer|segundo|tercer|cuarto|quinto|sexto|s[ée]ptimo|octavo|noveno|d[ée]cimo)\s+semestre\)\s*$", "", nombre)
    nombre = re.sub(r"(?i)\s*\(\s*(?:anual|cuatrimestral|semestral|cuatr\.?|\d\s*(?:[°º]|er|do|ro|to)?\s*(?:cuatr\.?|cuatrimestre|semestre|c))\s*\)\s*$", "", nombre)
    # A code before or after the name: "0401 Cálculo I" (UNRC Ingeniería), "Física I (00131)" (UNNOBA).
    nombre = re.sub(r"^\d{3,5}\s+(?=[A-ZÁÉÍÓÚÑ])", "", nombre)
    # Numbered in the list: "1 Introducción a la Arqueología" (UNT Naturales), "12. Estadística".
    nombre = re.sub(r"^\d{1,2}[.)-]?\s+(?=[A-ZÁÉÍÓÚÑ])", "", nombre)
    # "Biología General (D54)" (UNMdP Exactas): its code.
    nombre = re.sub(r"\s*\((?:[A-Z]{2})?\d{3,5}\)$|\s*\([A-Z]\d{2}\)$", "", nombre)
    # Its term as UM writes it: "Procesamiento de Imágenes (s2)", "(un semestre)".
    nombre = re.sub(r"(?i)\s*\((?:s\d|un semestre|anual)\)$", "", nombre)
    nombre = re.sub(r"(?i)\s+(?:anual|cuatrimestral|\d\s*[°º]\s*c)$", "", nombre)
    # (An acronym stays one: "TFG", "PPS", "A.L.G.A" as UNSa writes its algebra.)
    if nombre.isupper() and len(nombre) > 5 and not re.fullmatch(r"(?:[A-ZÁÉÍÓÚÑ]\.){2,}[A-ZÁÉÍÓÚÑ]?", nombre):
        from rumbo_scraper.parsers.guias_nacionales import con_tildes

        nombre = con_tildes(nombre)
    # "Anatomía Ii": the numeral of a subject's part is written in capitals.
    nombre = re.sub(r"(?i)\b(i{1,3}|iv|vi{0,3}|ix|x)\b(?=\s*$|\s*[:(-])", lambda m: m.group(1).upper(), nombre)
    # Two subjects in one, "MATEMÁTICA III/PROBABILIDADES Y ESTADÍSTICA" (UNLP
    # Humanidades): "Matemática III/Probabilidades y Estadística".
    nombre = re.sub(r"(?i)\b(i{1,3}|iv|vi{0,3}|ix|x)/([a-záéíóúñ])", lambda m: f"{m.group(1).upper()}/{m.group(2).upper()}", nombre)
    # And of a part of that part: "ANALISIS MATEMATICO II A" (UdeMM) is
    # "Análisis Matemático II A", not "... Ii a".
    nombre = re.sub(r"(?i)\b(i{1,3}|iv|vi{0,3}|ix|x)\s+([a-d])$", lambda m: f"{m.group(1).upper()} {m.group(2).upper()}", nombre)
    nombre = re.sub(r"\s+", " ", nombre.replace("\u200b", "")).strip()
    if len(re.findall(r"[^\W\d_]", nombre)) < 3:
        return
    # A sentence ("El alumno debe aprobar 2 asignaturas electivas...") is a
    # rule of the plan, not a subject.
    # (A name runs to fifteen or sixteen words without a point or a comma:
    # ISALUD's "Teoría y técnica de Terapia Ocupacional en niños y
    # adolescentes con disfunciones motoras y sensoriales".)
    palabras = len(nombre.split())
    if palabras > 16 or (palabras > 14 and re.search(r"[.,;:]", nombre)) \
            or re.search(r"(?i)\bdebe\b|\bpromovido\b", nombre):
        return
    if anio and nombre and len(nombre) <= 150 and not _NO_ES_MATERIA.search(nombre) \
            and (nombre, anio) not in materias:
        materias.append((nombre, anio))


def _plan_upc(html: str) -> list[tuple[str, int]]:
    materias: list[tuple[str, int]] = []
    for item in BeautifulSoup(html or "", "html.parser").select(".jet-accordion__item"):
        anio = anio_de(_texto(item.select_one(".jet-toggle__label-text")).lower().replace("año", "").strip() + " año")
        for li in item.select(".jet-toggle__content li"):
            _agregar(materias, _texto(li), anio)
    return materias


_MATERIA_UNS = re.compile(r"^(\d{3,6})\s+(.+)$")
_ANIO_UNS = re.compile(r"(?i)^(primer|segundo|tercer|cuarto|quinto|sexto) a[ñn]o$|a[ñn]os?\s+(\d)\s*[ºo°]")


def _plan_uns(html: str) -> list[tuple[str, int]]:
    materias: list[tuple[str, int]] = []
    anio = None
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        if tabla.find("table"):
            continue
        for fila in tabla.find_all("tr"):
            columnas = fila.find_all(["td", "th"])
            celdas = [_texto(td) for td in columnas]
            celdas = [c for c in celdas if c] or [""]
            # A subject's row: its code and name, then its hours or, when the
            # hours cell is empty, its prerequisites ("3338 PRACTICAS Y
            # COMUNICACION EN FISICA | | 3022"). The cell also holds the
            # subject's notes ("... Para aprobar 1- Debe rendir la Prueba de
            # Suficiencia..."), and the name ends in the department's mark
            # ("MATEMATICA I C", "INTRODUCCION AL DERECHO C.A.").
            nombre_y_notas = re.split(r"\s+Para (?:aprobar|cursar|rendir)\b", celdas[0])[0]
            materia = _MATERIA_UNS.match(nombre_y_notas)
            if materia and len(columnas) > 1:
                # (A Roman numeral is the name's: "MATEMATICA I C" keeps the I.)
                nombre = re.sub(r"(?:\s+-)?\s+(?!(?:I{1,3}|IV|VI{0,3}|IX|X)$)[A-Z]{1,2}\.?(?:[A-Z]\.)?$", "",
                                materia.group(2).strip())
                # A requirement taken as an exam, not a subject ("PRUEBA DE SUFICIENCIA EN INGLES").
                if not re.match(r"(?i)prueba de suficiencia", nombre):
                    _agregar(materias, nombre, anio)
                continue
            if len(celdas) == 1:
                # The electives listed after a year are a pool, not that
                # year's subjects: skipped until the next year's heading.
                # ("G2347 Optativa de Abogacía" is an elective's slot in its
                # year: a row to skip, not the pool.)
                if re.search(r"(?i)optativa", celdas[0]):
                    if not re.match(r"^[A-Z]{0,2}\d{3,6}\s", celdas[0]):
                        anio = None
                    continue
                encabezado = _ANIO_UNS.search(celdas[0])
                if encabezado:
                    anio = _ORDINALES.get((encabezado.group(1) or "").lower()) or int(encabezado.group(2))
                    # Years starting over: each orientation's own years
                    # (Oceanografía's four), not one plan.
                    if materias and anio < max(a for _, a in materias if a):
                        return []
    return materias


def _plan_unicen(html: str) -> list[tuple[str, int]]:
    soup = BeautifulSoup(html or "", "html.parser")
    seccion = next((s for s in soup.select("div.seccion-carrera")
                    if "plan de estudio" in _texto(s.select_one("h3.titulo")).lower()), None)
    cuerpo = seccion.select_one("div.cuerpo") if seccion else None
    if not cuerpo:
        return []
    materias: list[tuple[str, int]] = []
    anio = None
    for elemento in cuerpo.find_all(["h3", "h4", "p", "strong", "li"]):
        texto = _texto(elemento)
        nuevo = anio_de(texto)
        if nuevo:
            anio = nuevo
            continue
        # A module's sub-items (a list under the module's paragraph, or
        # inside its bullet) are part of it, not subjects of their own.
        if elemento.name == "li":
            lista = elemento.find_parent(["ul", "ol"])
            previo = lista.find_previous_sibling() if lista else None
            if elemento.find_parent("li") or (previo is not None and previo.name == "p"
                                               and not anio_de(_texto(previo))):
                continue
        if elemento.name in ("p", "li") and not elemento.find(["ul", "ol"]) \
                and not re.match(r"(?i)^(ciclo|otros requisitos|requisitos)", texto):
            _agregar(materias, re.sub(r"\s*\((?:CB|CP|CO)\)$", "", texto), anio)
    return materias


def _plan_unpsjb(html: str) -> list[tuple[str, int]]:
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    # FCN: Año | # | Código | Materia | ..., the year cell spanning its rows.
    tabla = soup.select_one("table.is-style-stripes")
    if tabla:
        encabezado = [_texto(c).lower() for c in tabla.find("tr").find_all(["th", "td"])]
        if "materia" in encabezado:
            columna = encabezado.index("materia")
            anio = None
            for fila in tabla.find_all("tr")[1:]:
                celdas = fila.find_all(["td", "th"])
                if len(celdas) == len(encabezado):
                    anio = anio_de(_texto(celdas[0])) or anio
                    nombre = _texto(celdas[columna])
                else:
                    nombre = _texto(celdas[columna - 1]) if len(celdas) >= columna else ""
                _agregar(materias, nombre, anio)
            return materias
    # FHCS: COD | ASIGNATURAS | ..., the years as rows of their own.
    for tabla in soup.select("table.advgb-table-frontend"):
        anio = None
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            llenas = [c for c in celdas if c]
            if len(llenas) == 1 and anio_de(llenas[0].replace("AÑO", "año")):
                anio = anio_de(llenas[0])
                continue
            if len(celdas) >= 2 and re.match(r"^\d", celdas[0]) and celdas[1]:
                _agregar(materias, celdas[1], anio)
        if materias:
            return materias
    # Ingeniería: a table per year, after its heading.
    for tabla in soup.find_all("table"):
        titulo = tabla.find_previous(["h2", "h3", "h4", "p", "strong"])
        anio = anio_de(_texto(titulo)) if titulo else None
        if not anio:
            continue
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            if len(celdas) >= 2 and re.match(r"^[A-Z]{0,3}\d{2,}", celdas[0]):
                _agregar(materias, celdas[1], anio)
    return materias


def plan_upc(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_upc(html))


def plan_uns(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_uns(html))


def plan_unicen(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_unicen(html))


def plan_unpsjb(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_unpsjb(html))


def _plan_unne(html: str) -> list[tuple[str, int]]:
    """Each UNNE faculty its own way: Exactas a heading per year
    (``div.encabezado``) over a table of terms; Económicas a fold per year
    ("1º AÑO") with the subjects numbered in bold; Medicina a heading per
    year and each subject's name after the heading "Materia:"."""
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    encabezados = soup.select("div.encabezado")
    if encabezados:
        for encabezado in encabezados:
            anio = anio_de(_texto(encabezado))
            tabla = encabezado.find_next("table")
            for celda in (tabla.find_all("td") if tabla and anio else []):
                texto = _texto(celda)
                if celda.find("table") or not texto or re.search(r"(?i)cuatrimestre|anual", texto):
                    continue
                _agregar(materias, texto, anio)
        return materias
    pliegues = soup.select(".eael-accordion-list")
    if pliegues:
        for pliegue in pliegues:
            anio = anio_de(_texto(pliegue.select_one(".eael-accordion-tab-title")))
            for negrita in pliegue.select(".eael-accordion-content p strong"):
                numerada = re.match(r"^\d+\s*\.\s*(.+)$", _texto(negrita))
                if numerada and anio:
                    _agregar(materias, numerada.group(1), anio)
        return materias
    anio, sigue_materia, dentro = None, False, False
    for titulo in soup.select(".elementor-heading-title"):
        texto = _texto(titulo)
        if re.match(r"(?i)^materias a cursar$", texto):
            dentro = True
            continue
        if not dentro:
            continue
        nuevo = anio_de(texto)
        if nuevo:
            anio = nuevo
            continue
        if re.match(r"(?i)^materia:?$", texto):
            sigue_materia = True
            continue
        if sigue_materia:
            _agregar(materias, re.sub(r"(?i)\s*\((?:optativa|a partir de[^)]*)\)", "", texto)
                     if not re.search(r"(?i)\(optativa\)", texto) else "", anio)
            sigue_materia = False
    return materias


def plan_unne(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_unne(html))


def _plan_tabla_con_anios(html: str) -> list[tuple[str, int]]:
    """Tables where a row of one cell says the year ("1° AÑO") and a header
    row names the column of the subjects ("Asignatura", "Materia"): the
    UNSE's plans. A yearly subject listed under both terms counts once."""
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    anio, columna = None, None
    for tabla in soup.find_all("table"):
        if tabla.find("table"):
            continue
        # Or the year is the text just before the table ("PRIMER AÑO", the
        # UNT's Artes).
        antes = tabla.find_previous(string=lambda t: t and t.strip())
        anio = anio_de(antes) if antes and anio_de(antes) else anio
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            llenas = [c for c in celdas if c]
            if len(llenas) == 1:
                anio = anio_de(llenas[0]) or anio
                continue
            nombres = [c.lower() for c in celdas]
            titulo = next((i for i, c in enumerate(nombres) if c in ("asignatura", "asignaturas", "materia", "materias")), None)
            if titulo is not None:
                columna = titulo
                continue
            if anio and columna is not None and len(celdas) > columna and celdas[0]:
                _agregar(materias, celdas[columna], anio)
    return materias


def plan_tabla_con_anios(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_tabla_con_anios(html))


def _plan_fcyt_uader(html: str) -> list[tuple[str, int]]:
    """UADER's Ciencia y Tecnología: a fold per year, a table of subjects in it."""
    materias: list[tuple[str, int]] = []
    for panel in BeautifulSoup(html or "", "html.parser").select("div.vc_tta-panel"):
        anio = anio_de(_texto(panel.select_one(".vc_tta-title-text")))
        for fila in panel.select("table tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            if anio and celdas and celdas[0].lower() not in ("asignatura", "asignaturas"):
                _agregar(materias, celdas[0], anio)
    return materias


def plan_fcyt_uader(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_fcyt_uader(html))


def plan_uncoma(html: str) -> list[tuple[str, int | None]]:
    """The Comahue lists a career's subjects under the heading "Materias",
    numbered ("1- TEORÍA GENERAL DEL DERECHO"), most without the year; some
    under "PRIMER AÑO – PRIMER CUATRIMESTRE". The electives after
    "Optativas" and the notes after "Observación" are not the plan."""
    soup = BeautifulSoup(html or "", "html.parser")
    titulo = next((h for h in soup.find_all(["h2", "h3"]) if _texto(h).lower() == "materias"), None)
    widget = titulo.find_parent(class_="elementor-widget") if titulo else None
    lista = widget.find_next_sibling() if widget else None
    if not lista:
        return []
    renglones: list[tuple[str, int | None]] = []
    anio = None
    for linea in lista.get_text("\n").split("\n"):
        linea = clean_text(linea).replace("\xa0", " ")
        if not linea:
            continue
        if re.match(r"(?i)^(observaci[óo]n|optativas?|materias optativas|electivas)", linea):
            break
        nuevo = anio_de(re.split(r"\s+[–-]\s+", linea)[0])
        if nuevo:
            anio = nuevo
            continue
        if re.match(r"(?i)^ciclo\b", linea):
            continue
        nombre = re.sub(r"^\d+\s*[-–.)]?\s*", "", linea)
        nombre = nombre.replace("DELDERECHO", "DEL DERECHO")
        vacias: list[tuple[str, int]] = []
        _agregar(vacias, nombre, 1)
        if vacias and all(vacias[0][0] != n for n, _ in renglones):
            renglones.append((vacias[0][0], anio))
    if any(a for _, a in renglones):
        return renglones if all(renglones) and {a for _, a in renglones} == set(range(1, max(a for _, a in renglones) + 1)) else []
    return renglones


_COLUMNA_UCSE = 50


def plan_ucse(texto_con_columnas: str) -> list[tuple[str, int]]:
    """The UCSE's brochure, as ``pdftotext -layout`` lays it out: the plan
    in the left column after "PLAN DE ESTUDIOS", a year per heading
    ("Primer año") and a subject per bullet ("£ Derecho Romano"); a name
    that wraps goes on indented; the electives are in the right column."""
    materias: list[tuple[str, int]] = []
    renglones: list[list] = []
    anio, dentro = None, False
    # Where the right column starts varies by brochure (50 in Derecho's, 37
    # in Analista de Sistemas'): the column its bullets most often start at.
    from collections import Counter as _Counter
    comienzos = _Counter(m.start() for linea in (texto_con_columnas or "").splitlines()
                         for m in re.finditer(r"£", linea) if m.start() > 20)
    columna = min(_COLUMNA_UCSE, comienzos.most_common(1)[0][0]) if comienzos else _COLUMNA_UCSE
    for linea in (texto_con_columnas or "").splitlines():
        if "PLAN DE ESTUDIOS" in linea:
            dentro = True
            continue
        if not dentro:
            continue
        # The right column's text may start a character before its bullets:
        # what follows a wide gap after the left column's text is not its.
        izquierda = re.sub(r"(?<=\S)\s{4,}\S.*$", "", linea[:columna]).rstrip()
        texto = clean_text(izquierda)
        if not texto:
            continue
        if re.match(r"(?i)^(alcances|optativa|perfil|t[íi]tulo|duraci[óo]n)", texto):
            if anio:
                break
            continue
        nuevo = anio_de(texto)
        if nuevo:
            anio = nuevo
            continue
        if texto.startswith("£") and anio:
            renglones.append([texto.lstrip("£ ").strip(), anio])
        elif renglones and renglones[-1][1] == anio and (
                izquierda.startswith("  ") or texto[0].islower() or renglones[-1][0].endswith(",")):
            # (A wrapped name may also go on at the bullets' own margin:
            # "Pensamiento político, económico" / "y social contemporáneo".)
            renglones[-1][0] += " " + texto
    for nombre, anio_ in renglones:
        # The brochure's "fi" ligature comes out split: "Áf rica", "suf iciente".
        nombre = re.sub(r"(?<=\w)f (?=[a-záéíóúñ]{2,})", "f", nombre)
        _agregar(materias, nombre[:1].upper() + nombre[1:], anio_)
    return desde_el_primero(materias)


# UNR Veterinaria's table of prerequisites: a row per subject whose first
# cell is its code, the year first ("3.24.2": third year, subject 24, second
# term), the name next.
def plan_por_codigo(html: str) -> list[tuple[str, int]]:
    materias: list[tuple[str, int]] = []
    for fila in BeautifulSoup(html or "", "html.parser").find_all("tr"):
        celdas = [_texto(celda) for celda in fila.find_all(["td", "th"])]
        codigo = re.fullmatch(r"(\d)\.\d+\.\d", celdas[0]) if len(celdas) > 1 else None
        if codigo:
            _agregar(materias, celdas[1], int(codigo.group(1)))
    return desde_el_primero(materias)


# A resolution's annex as ``pdftotext -layout`` lays it out (UNR
# Odontología): a row per subject whose code starts with the year ("1.3.1",
# "2.7", "1.6.2."), the name next, then its term ("Anual", "Cuatrimestral");
# a name that wraps goes on under itself in the next line.
_FILA_CON_ANIO_EN_EL_CODIGO = re.compile(r"^(\s*)(\d)\.\d{1,2}(?:\.\d)?\.?\s+(\S.*?)\s{2,}(?:Anual|Cuatrimestral|Semestral|Bimestral)\b")


def plan_por_codigo_en_texto(texto_con_columnas: str) -> list[tuple[str, int]]:
    renglones: list[list] = []
    columna = None
    for linea in (texto_con_columnas or "").splitlines():
        fila = _FILA_CON_ANIO_EN_EL_CODIGO.match(linea)
        if fila:
            columna = fila.start(3)
            renglones.append([fila.group(3), int(fila.group(2))])
            continue
        sigue = linea[columna:].split("  ")[0].strip() if columna and len(linea) > columna else ""
        # (Only a name's piece sits in its column, with nothing before it.)
        if renglones and sigue and not linea[:columna].strip() and not re.match(r"(?i)subtotal", sigue):
            renglones[-1][0] += " " + sigue
        elif linea.strip():
            columna = None
    materias: list[tuple[str, int]] = []
    for nombre, anio in renglones:
        _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


# A plan's year headings as ``pdftotext -layout`` gives them ("Primer Año"),
# and its rows numbered by year ("01.01   Introducción a la Arquitectura
# ANUAL.", "4.19 Proyecto Arquitectónico I", "06.30 Idioma Moderno").
_ANIO_DEL_PLAN = re.compile(r"(?i)^\s*(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o\s*$")
_NUMERO_DE_ANIO = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5, "sexto": 6}
_FILA_CON_CODIGO_DE_ANIO = re.compile(r"^\s*(\d{1,2})\.(\d{2})\s+(\S.*?)(?:\s{2,}(?:ANUAL|CUAT)\.?(?:\s|$)|\s*$)")
_FIN_DE_LAS_ASIGNATURAS = re.compile(r"(?i)^\s*(?:[IVX]+(?:\.\d+)+\.?\s*)?Áreas de Conocimientos\b")


def plan_codigo_y_anio(texto_con_columnas: str) -> list[tuple[str, int]]:
    """A plan that numbers each subject by its year under a heading per year
    (UNR Arquitectura, Res. 713/08), as ``pdftotext -layout`` gives it: the
    code's first figure is the year and must be the heading's, else the
    plan is not read. The subjects end where the plan's areas begin."""
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in (texto_con_columnas or "").splitlines():
        if _FIN_DE_LAS_ASIGNATURAS.match(linea):
            break
        encabezado = _ANIO_DEL_PLAN.match(linea)
        if encabezado:
            anio = _NUMERO_DE_ANIO[encabezado.group(1).lower()]
            continue
        fila = _FILA_CON_CODIGO_DE_ANIO.match(linea)
        if fila and anio is not None:
            if int(fila.group(1)) != anio:
                return []
            _agregar(materias, fila.group(3), anio)
    return materias


plan_codigo_y_anio.respaldo = True  # its other layouts go to the general reader


# UNNOBA's plans site (planesdeestudio.unnoba.edu.ar): a heading per year
# ("1º Año"), a button per subject (class "subject") with its code after it
# ("Física I (00131)"); an elective's possible subjects are in a <dialog>
# behind its button, and are not the plan's.
def plan_unnoba(html: str) -> list[tuple[str, int]]:
    materias: list[tuple[str, int]] = []
    anio = None
    for elemento in BeautifulSoup(html or "", "html.parser").find_all(True):
        if elemento.name in ("h1", "h2", "h3", "h4") and anio_de(_texto(elemento)):
            anio = anio_de(_texto(elemento))
        elif "subject" in (elemento.get("class") or []) and not elemento.find_parent("dialog") and anio:
            nombre = elemento.find("p")
            _agregar(materias, _texto(nombre or elemento), anio)
    return desde_el_primero(materias)


# A plan table whose header names its columns ("Código | Unidad curricular |
# Formato | Modalidad | ..."), a row per year across the whole table
# ("Primer año"), a row per subject (UNLa). The name is the column the header
# calls the subject's; a mark after it ("Sociología Política*") is a note.
_COLUMNA_DEL_NOMBRE = re.compile(r"(?i)^(unidad(es)? curricular(es)?|asignaturas?|materias?|espacios? curriculares?)$")


_FIN_DE_LA_TABLA = re.compile(r"(?i)^(otros requisitos|materias obligatorias|t[ií]tulos? (obtenido|final)|carga horaria|observaciones|requisitos)")


def plan_tabla_por_columna(html: str) -> list[tuple[str, int]]:
    materias: list[tuple[str, int]] = []
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        columna, anio = None, None
        for fila in tabla.find_all("tr"):
            celdas = [_texto(celda) for celda in fila.find_all(["td", "th"])]
            if columna is None:
                columna = next((i for i, c in enumerate(celdas) if _COLUMNA_DEL_NOMBRE.match(c)), None)
                continue
            if len(celdas) == 1 or (celdas and all(not c for c in celdas[1:])):
                # A term heading ("Primer cuatrimestre") stays inside its year,
                # and so does a stray one-cell row ("Portugués I" under an
                # exam); a closing heading ("Otros requisitos") ends the
                # year's rows.
                if _FIN_DE_LA_TABLA.match(celdas[0]):
                    anio = None
                elif anio_de(celdas[0]):
                    anio = anio_de(celdas[0])
                continue
            if anio and columna < len(celdas):
                _agregar(materias, celdas[columna].rstrip("*").strip(), anio)
    return desde_el_primero(materias)


# The UCASAL links two kinds of plan it can be read from, as ``pdftotext
# -layout`` lays them out:
# - its brochure: an "AÑO" heading per year whose number is a drawing (the
#   years are counted), the subjects one per line, the first of each term
#   after "ANUAL", "1° SEM." or "2° SEM.";
# - its students' office's "PLAN DE ESTUDIO POR CARRERA": "1 PRIMER AÑO",
#   then "05 0000   FILOSOFÍA   3   1 Sem" per subject.
# Its "PLAN DE ESTUDIO Y CORRELATIVIDADES DETALLADAS" cuts every name at
# twenty letters ("TÉC.Y ESTRAT.DE ESTU"): not read.
_UCASAL_PERIODO = re.compile(r"^(?:ANUAL|\d\s*°\s*(?:SEM|CUAT)\.?|CUATRIM\.?)\s+")
# A brochure that lists electives in a column of their own ("PAISAJE I
# ... ELECTIVA") is a menu, and its lines run two names together.
_UCASAL_COLUMNA_ELECTIVA = re.compile(r"\S\s{3,}(?:ELECTIVA|OPTATIVA)\s*$")
# "PATOLOGÌA QUIRÙRGICA": accents Spanish does not write.
_UCASAL_ACENTO_GRAVE = re.compile(r"[ÀÈÌÒÙàèìòù]")
_UCASAL_FILA = re.compile(r"^\d{2}\s+\d{4}\s+(.+?)\s{2,}\d+\s+(?:\d\s*)?(?:Sem|Anual|ANUAL)")
_UCASAL_ABREVIADA = re.compile(r"[º°]|\w\.(?=\s*\w)|\w\.$")
_UCASAL_NO_ES = re.compile(r"(?i)^(prueba de suficiencia|plan de estudio|carrera|modalidad|plan\s+\d)|@|ucasal\.edu")


_UCASAL_UNIDAD = re.compile(r"^\d{2} \d{4} (.+?)(?:\s{2,}|\s+)(\d+)\s+\d\s+(?:Anual|Sem\.)")
# The heading each page of the detailed plan repeats ("PLAN DE ESTUDIO Y
# CORRELATIVIDADES DETALLADAS", "CARRERA: 31 - …", "MODALIDAD: PRESENCIAL … PLAN: 2010",
# "Página 2 de 2"): it ends the subject before it, and is no part of any name.
_UCASAL_ENCABEZADO_DE_PAGINA = re.compile(r"^(?:PLAN DE ESTUDIO Y CORRELATIVIDADES|CARRERA:|MODALIDAD:|P[áa]gina\s+\d+\s+de\s+\d+)")


def plan_ucasal_correlatividades(texto_con_columnas: str) -> list[tuple[str, int]]:
    """UCASAL's "Plan de estudio y correlatividades detalladas" (``pdftotext
    -layout``): under each "1° Año", a row per unit with its code ("08 0100"),
    its name, its credits, its term ("0 Anual", "1 Sem.") and, from the second
    year on, its prerequisites in the columns to the right. The name wraps
    over the lines below in its column, in capitals; the prerequisites'
    "Aprob." / "Reg." are not part of it."""
    materias: list[tuple[str, int]] = []
    anio = 0
    abierta: list[str] | None = None

    def cerrar() -> None:
        nonlocal abierta
        # (A name wrapped on a hyphen, "DESARROLLO PSICO-" / "MOTRIZ", is one word.)
        nombre = ""
        for trozo in abierta or []:
            nombre = nombre + trozo if nombre.endswith("-") else f"{nombre} {trozo}".strip()
        # (A name cut short, "PSICOLOGÍA EDUCAC.", is the prerequisites' column, not the unit's.)
        if abierta is not None and anio and not re.search(r"\b[A-Za-zÁÉÍÓÚÑáéíóúñ]{3,}\.(?:\s|$)", nombre):
            _agregar(materias, nombre, anio)
        abierta = None

    for linea in (texto_con_columnas or "").replace("\f", "\n").splitlines():
        crudo = linea.replace("\xa0", " ").rstrip()
        # (A later page repeats the heading, and some years are "3   Año" with no degree sign.)
        if _UCASAL_ENCABEZADO_DE_PAGINA.match(crudo.strip()):
            cerrar()
            continue
        ano = re.match(r"^\s*(\d)\s*[°º]?\s*A[ñn]o\s*$", crudo)
        if ano:
            cerrar()
            anio = int(ano.group(1))
            continue
        fila = _UCASAL_UNIDAD.match(crudo.strip()) if crudo[:1].isdigit() else None
        if fila:
            cerrar()
            abierta = [fila.group(1).strip()]
            continue
        if abierta is not None:
            # The name's next line: indented, in capitals, before the prerequisites' columns.
            trozo = re.split(r"\s{2,}", crudo.strip())[0] if crudo.startswith("        ") else ""
            # (A name cut after a connecting word goes on whatever the line starts with:
            # "… JARDÍN MATERNAL, 2 Y" / "3 AÑO", where the 3 is the name's.)
            sigue_el_nombre = bool(abierta) and bool(re.search(r"\s(?:Y|E|O|DE|DEL|LA|EL|LOS|LAS|EN|CON)$", " ".join(abierta)))
            if trozo and not re.match(r"^(?:Aprob|Reg|\.)", trozo) and trozo == trozo.upper() \
                    and re.search(r"[A-ZÁÉÍÓÚÑ]", trozo) and (sigue_el_nombre or not re.search(r"\d", trozo[:3])):
                abierta.append(trozo)
            elif not crudo.strip() or re.match(r"^\s*P[áa]gina\b", crudo):
                continue
            elif not crudo.startswith("        "):
                cerrar()
    cerrar()
    return desde_el_primero(materias)


def plan_ucasal(texto_con_columnas: str) -> list[tuple[str, int]]:
    texto = texto_con_columnas or ""
    if "CORRELATIVIDADES DETALLADAS" in texto:
        return plan_ucasal_correlatividades(texto)
    if re.search(r"\bCód\.", texto) and "Régimen" in texto:
        return _ucasal_tabla_con_codigo(texto)
    if re.search(r"(?m)^\s*COD\s+ASIGNATURA\s+REGIMEN", texto):
        return _ucasal_anexo_con_codigo(texto)
    if "Nómina de Asignaturas por régimen" in texto:
        return _ucasal_nomina(texto)
    materias: list[tuple[str, int]] = []
    anio = 0
    if "PLAN DE ESTUDIO POR CARRERA" in texto:
        for linea in texto.splitlines():
            # (The columns are told apart by their runs of spaces.)
            linea = linea.replace("\xa0", " ").strip()
            encabezado = re.match(r"^(\d)\s+(?:PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+AÑO$", linea)
            if encabezado:
                anio = int(encabezado.group(1))
                continue
            fila = _UCASAL_FILA.match(linea)
            if fila and anio:
                _agregar(materias, fila.group(1), anio)
        # One subject per instrument ("Instrumento Principal I / Canto I
        # (Oboe)", "(Guitarra)", ...) is a choice, not the plan's sequence.
        variantes = Counter(re.sub(r"\s*\(.*", "", nombre) for nombre, _ in materias)
        if variantes and max(variantes.values()) > 2:
            return []
        return desde_el_primero(materias)
    # Each page repeats the heading ("CARRERA (46) LICENCIATURA" over "EN
    # CRIMINALÍSTICA") up to its first year.
    renglones: list[tuple[str, int]] = []
    encabezado = False
    for linea in texto.splitlines():
        if _UCASAL_COLUMNA_ELECTIVA.search(linea):
            return []
        linea = clean_text(linea)
        # (Some brochures print the number: "4 AÑO".)
        rotulo = re.fullmatch(r"(?:(\d)\s*)?AÑO", linea)
        if rotulo:
            anio, encabezado = int(rotulo.group(1) or anio + 1), False
            continue
        if linea.startswith("PLAN DE ESTUDIO"):
            encabezado = True
        nombre = _UCASAL_PERIODO.sub("", linea)
        if encabezado or not anio or not nombre or _UCASAL_NO_ES.search(nombre):
            continue
        # Some brochures copy the students' office's short names ("Dº PROC
        # CIVIL I", "PSIC.DESARR.NIÑO Y A"): such a plan is not read at all.
        if _UCASAL_ABREVIADA.search(nombre) or _UCASAL_ACENTO_GRAVE.search(nombre):
            return []
        if nombre.isupper():
            # (A footnote's number: "PRÁCTICA PROFESIONAL (1)".)
            renglones.append((re.sub(r"\s*\(\d\)$", "", nombre), anio))
    # Names cut at twenty letters leave none longer: a plan whose longest
    # name is twenty is taken for cut ("ESTADÍSTICA APLICADA" is whole in a
    # brochure that also prints longer ones).
    if renglones and max(len(nombre) for nombre, _ in renglones) == 20:
        return []
    from rumbo_scraper.parsers.guias_nacionales import con_tildes

    for nombre, anio in _ucasal_unir_partidos(renglones):
        # (Its short names in capitals too: "ÉTICA".)
        _agregar(materias, con_tildes(nombre), anio)
    return desde_el_primero(materias)


_UCASAL_REGIMEN = r"(?:Semestral|Anual|Cuatrimestral)\b"
_UCASAL_ORDINAL = {"PRIMER": 1, "SEGUNDO": 2, "TERCER": 3, "CUARTO": 4, "QUINTO": 5, "SEXTO": 6}


def _ucasal_tabla_con_codigo(texto: str) -> list[tuple[str, int]]:
    """The Jurídicas' plan sheets: a table per term ("Cód.", "MATERIA",
    "Régimen") under each year's heading ("PRIMER AÑO"). A name too long for
    its cell is wrapped around the row's code ("Negociación comercial,
    transcultural y" / "6   Semestral" / "relaciones humanas"). A code
    with no name in the text (one drawn as curves) leaves the plan unread."""
    materias: list[tuple[str, int]] = []
    anio = 0
    cabeza = ""        # a name's first line, before its code
    codigo = False     # a code read on a line of its own, its name not yet whole
    for linea in texto.splitlines():
        linea = linea.replace("\xa0", " ").strip()
        if not linea:
            continue
        if re.match(r"(?i)^seminarios\s+electivos", linea):
            break
        ordinal = re.fullmatch(r"(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+AÑO", linea)
        fila = re.match(rf"^(\d{{1,2}})\s+(\S.*?)\s+{_UCASAL_REGIMEN}", linea)
        solo_codigo = re.fullmatch(rf"\d{{1,2}}(?:\s+{_UCASAL_REGIMEN}.*)?", linea)
        if codigo and (ordinal or fila or solo_codigo or not cabeza):
            # (The name ended on its first line: "Teología I" over "14".)
            if not cabeza:
                return []
            _agregar(materias, cabeza, anio)
            cabeza, codigo = "", False
        if ordinal:
            anio, cabeza = _UCASAL_ORDINAL[ordinal.group(1)], ""
        elif fila and anio:
            _agregar(materias, fila.group(2), anio)
            cabeza = ""
        elif solo_codigo and anio:
            codigo = True
        elif re.match(rf"^-?\s*{_UCASAL_REGIMEN}", linea):
            continue
        else:
            nombre = re.split(rf"\s+-?\s*{_UCASAL_REGIMEN}|\s{{3,}}", linea)[0]
            # A heading, a total or the sheet's own title ("LICENCIATURA EN ...").
            if (not anio or nombre.isupper() or re.match(r"(?i)^(cód|materia|horas|total|carga|\d\S*\s+semestre|plan de|facultad)", nombre)
                    or not re.search(r"[a-záéíóúñ]", nombre)):
                cabeza, codigo = "", False
                continue
            if codigo:
                _agregar(materias, f"{cabeza} {nombre}", anio)
                cabeza, codigo = "", False
            else:
                cabeza = nombre
    if codigo:
        if not cabeza:
            return []
        _agregar(materias, cabeza, anio)
    return desde_el_primero(materias)


def _ucasal_anexo_con_codigo(texto: str) -> list[tuple[str, int]]:
    """The Ministry's annex of a plan ("COD", "ASIGNATURA", "REGIMEN"): a
    row per subject, its code and regime on the line in the middle of its
    name ("PSICOLOGÍA DEL" / "3  DESARROLLO Y DE LA  Anual" / "SUBJETIVIDAD").
    A name is centred on its code's line, as many of its lines above as
    below, which tells the tail of one name from the head of the next; a
    count that does not close leaves the plan unread."""
    from rumbo_scraper.parsers.guias_nacionales import con_tildes

    # The lines of the name column, each a row's code (or None) and its text.
    renglones: list[tuple[int | None, str]] = []
    anios: list[tuple[int, int]] = []   # (index of the first line after the heading, year)
    columna = 0
    for linea in texto.splitlines():
        linea = linea.replace("\xa0", " ")
        encabezado = re.match(r"^\s*COD\s+ASIGNATURA\s+", linea)
        if encabezado:
            columna = encabezado.end()
            continue
        if re.match(r"^\s*TÍTULO:", linea) and renglones:
            break
        ordinal = re.fullmatch(r"\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+AÑO\s*", linea)
        if ordinal:
            anios.append((len(renglones), _UCASAL_ORDINAL[ordinal.group(1)]))
            continue
        if not columna or not anios:
            continue
        fila = re.match(rf"^\s*(\d{{1,2}})\s+(.*?)\s*{_UCASAL_REGIMEN}", linea)
        if fila:
            renglones.append((int(fila.group(1)), fila.group(2)))
            continue
        nombre = linea[:columna].strip()
        # (The table's heading over two lines, a total, the page's foot.)
        if nombre and re.search(r"[A-ZÁÉÍÓÚÑ]", nombre) and not re.search(r"\d|CARGA|SEMANAL|DNGU|Página", nombre) \
                and not linea[columna:].strip().startswith(("HORARIA", "TOTAL", "DICTADO")):
            renglones.append((None, nombre))
    codigos = [i for i, (codigo, _) in enumerate(renglones) if codigo is not None]
    if not codigos or [renglones[i][0] for i in codigos] != list(range(1, len(codigos) + 1)):
        return []
    materias: list[tuple[str, int]] = []
    inicio = 0          # where the current name starts
    for n, i in enumerate(codigos):
        cabeza = i - inicio
        fin = i + 1 + cabeza
        siguiente = codigos[n + 1] if n + 1 < len(codigos) else len(renglones)
        if fin > siguiente or any(renglones[j][0] is not None for j in range(inicio, fin) if j != i):
            return []
        # (A year's heading falls between two names, never inside one.)
        if any(inicio < a < fin for a, _ in anios):
            return []
        anio = max((a for a in anios if a[0] <= i), default=(0, 0))[1]
        _agregar(materias, con_tildes(" ".join(t for _, t in renglones[inicio:fin] if t)), anio)
        inicio = fin
    if inicio != len(renglones):
        return []
    return desde_el_primero(materias)


_UCASAL_SEMESTRE = r"[12]\s*[º°]\s*Sem\b"


def _ucasal_nomina(texto: str) -> list[tuple[str, int]]:
    """A faculty's whole plan (Producción Animal), whose last pages are the
    "Nómina de Asignaturas por régimen de cursado": under each year's
    heading a row per subject, "Fundamentos de Química   1º Sem.   5   80",
    its code ("1.3") on the row or on a line of its own beside it. A row
    with no name ("2.11   2º Sem.  2  32") has it on the next line. The
    names of each year must be as many as its codes, 1 to n."""
    materias: list[tuple[str, int]] = []
    codigos: dict[int, set[int]] = defaultdict(set)
    por_anio: Counter = Counter()
    anio = 0
    sin_nombre = False      # a row whose name is on the next line
    for linea in texto.split("Nómina de Asignaturas por régimen", 1)[1].splitlines():
        linea = linea.replace("\xa0", " ").replace("​", "")
        if not linea.strip():
            continue
        ordinal = re.fullmatch(r"\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+AÑO\s*", linea)
        if ordinal:
            if sin_nombre:
                return []
            anio = _UCASAL_ORDINAL[ordinal.group(1)]
            continue
        if not anio:
            continue
        # (A code is near the margin; the correlatives, far to the right.)
        codigo = re.match(r"^\s{0,9}(\d)\.(\d{1,2})\b", linea)
        if codigo:
            if int(codigo.group(1)) != anio:
                return []
            codigos[anio].add(int(codigo.group(2)))
        resto = linea[codigo.end():] if codigo else linea
        fila = re.match(rf"^\s*(\S.*?)\s{{2,}}{_UCASAL_SEMESTRE}", resto)
        if sin_nombre:
            nombre = re.split(r"\s{3,}", resto.strip())[0]
            if fila or re.search(r"\d", nombre) or not re.search(r"[a-záéíóúñ]", nombre):
                return []
            _agregar(materias, nombre, anio)
            por_anio[anio] += 1
            sin_nombre = False
        elif fila:
            _agregar(materias, fila.group(1), anio)
            por_anio[anio] += 1
        elif re.match(rf"^\s*{_UCASAL_SEMESTRE}", resto):
            sin_nombre = True
    if sin_nombre or not por_anio or sorted(por_anio) != list(range(1, max(por_anio) + 1)):
        return []
    if any(codigos[a] != set(range(1, n + 1)) for a, n in por_anio.items()):
        return []
    return desde_el_primero(materias)


_UCASAL_NUMERAL = re.compile(r"\s+(?:I{1,3}|IV|VI{0,3}|IX|X)$")


def _ucasal_unir_partidos(renglones: list[tuple[str, int]]) -> list[tuple[str, int]]:
    """A name the brochure wraps onto a second line, joined: where the first
    ends in a comma or a word that does not end a name ("... ENERGÉTICA PARA"
    over "DISTINTOS TIPOS DE ..."), or where the two make the next of a
    series the plan has ("ADMINISTRACIÓN" over "FINANCIERA II", with
    "ADMINISTRACIÓN FINANCIERA I")."""
    series = Counter(_UCASAL_NUMERAL.sub("", nombre) for nombre, _ in renglones
                     if _UCASAL_NUMERAL.search(nombre))
    unidos: list[tuple[str, int]] = []
    i = 0
    while i < len(renglones):
        nombre, anio = renglones[i]
        if i + 1 < len(renglones):
            cola, anio_cola = renglones[i + 1]
            junto = f"{nombre} {cola}"
            sigue = bool(re.search(r",$|\s(?:DE|DEL|LA|LAS|LOS|EL|Y|E|EN|A|AL|CON|PARA|POR)$", nombre))
            if anio_cola == anio and (sigue or (len(cola.split()) <= 3 and _UCASAL_NUMERAL.search(cola)
                                                and series[_UCASAL_NUMERAL.sub("", junto)])):
                unidos.append((junto, anio))
                i += 2
                continue
        unidos.append((nombre, anio))
        i += 1
    return unidos


def _plan_en_lista(html: str) -> list[tuple[str, int]]:
    """A page whose content is the plan as plain lines: a year ("1º Año")
    and its subjects one per line, until the electives (the FACET's
    "Programas de materias")."""
    soup = BeautifulSoup(html or "", "html.parser")
    for parte in soup.find_all(["script", "style", "nav", "header", "footer", "aside"]):
        parte.decompose()
    contenido = soup.find("article") or soup.find("main") or soup
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in contenido.get_text("\n").split("\n"):
        linea = clean_text(linea)
        if not linea:
            continue
        if re.match(r"(?i)^(materias|espacios)?\s*(optativ|electiv)", linea):
            break
        nuevo = anio_de(linea)
        if nuevo:
            anio = nuevo
            continue
        if anio:
            _agregar(materias, linea, anio)
    return materias


def plan_en_lista(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_en_lista(html))


def plan_nutricion_fcm(html: str) -> list[tuple[str, int]]:
    """The UNC Nutrición's "Plan de Estudio 2024" page: a heading per year
    ("1° año") with its subjects under terms ("1° cuatrimestre", not subjects).
    The Ingreso's Ciclo is the first year's own list, and the "Optativa I:"
    label is not a subject: its three choices are, under the year they sit in.
    The page's correlatividades end the plan."""
    soup = BeautifulSoup(html or "", "html.parser")
    for parte in soup.find_all(["script", "style", "nav", "header", "footer", "aside"]):
        parte.decompose()
    contenido = soup.find("article") or soup.find("main") or soup
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in contenido.get_text("\n").split("\n"):
        linea = clean_text(linea)
        if linea.startswith("Plan de Correlatividades"):
            break
        if not linea:
            continue
        if m := re.fullmatch(r"([1-5])° año", linea):
            anio = int(m.group(1))
        elif (anio is None or re.fullmatch(r"[12]° cuatrimestre", linea) or linea in ("ASIGNATURAS", "Ingreso")
              or linea.startswith("Ciclo de Iniciación") or linea.endswith(":")):
            continue
        else:
            materias.append((linea, anio))
    return desde_el_primero(materias)


def plan_malla_por_anio(html: str) -> list[tuple[str, int]]:
    """The UNC Fonoaudiología's "Malla Académica" page: a heading per year
    ("1° Año") and, in the column after it, a paragraph per subject. A slot
    with no name ("Optativa") is not a subject, and a plan that has one is not
    the whole plan: the electives the Facultad offers are not on the page
    (the same as Corretaje's, bitácora 462). So the page gives nothing then."""
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    for titulo in soup.find_all(["h2", "h3", "h4"]):
        anio = anio_de(_texto(titulo))
        if not anio:
            continue
        columna = titulo.find_parent("div")
        bloque = columna.find_next_sibling("div") if columna else None
        if bloque is None:
            return []
        for parrafo in bloque.find_all("p"):
            texto = _texto(parrafo)
            if re.fullmatch(r"(?i)(?:asignaturas?\s+)?(?:optativas?|electivas?)", texto):
                return []
            _agregar(materias, texto, anio)
    return desde_el_primero(materias)


_CUATRIMESTRE_O_ANUALES = re.compile(r"(?i)^(?:primer|segundo)\s+cuatrimestre$|^materias anuales$")


def _lineas_del_parrafo(parrafo: Tag) -> list[str]:
    """The paragraph's lines, one per line break. A subject that goes on to a
    second line ("Seminario de Sistematización y" / "Redacción de tesina") is
    one: a line that ends in "y" goes on."""
    lineas: list[str] = [""]
    for nodo in parrafo.children:
        if getattr(nodo, "name", None) == "br":
            lineas.append("")
        else:
            lineas[-1] += nodo.get_text(" ") if isinstance(nodo, Tag) else str(nodo)
    unidas: list[str] = []
    for linea in (clean_text(l).replace("\xa0", " ").strip() for l in lineas):
        if not linea:
            continue
        if unidas and unidas[-1].endswith(" y"):
            unidas[-1] += " " + linea
        else:
            unidas.append(linea)
    return unidas


def plan_parrafo_por_anio(html: str) -> list[tuple[str, int]]:
    """The UNC Trabajo Social's "plan de estudio" page: a paragraph per year
    ("Primer año", then its terms and "Materias anuales" in italics, and the
    subjects one per line). The paragraph after the last year ("Materias que
    pueden cursarse durante toda la carrera") lists slots, not subjects: the
    plan is not whole, so the page gives nothing. Only that career's page is
    read (its title is "trabajo social")."""
    soup = BeautifulSoup(html or "", "html.parser")
    if "trabajo social" not in _texto(soup.select_one("h2.titulo-carrera")).lower():
        return []
    cuerpo = soup.select_one(".field-name-body .field-item")
    if cuerpo is None:
        return []
    materias: list[tuple[str, int]] = []
    anio = None
    for parrafo in cuerpo.find_all("p"):
        lineas = _lineas_del_parrafo(parrafo)
        if not lineas:
            continue
        if re.fullmatch(r"(?i)(?:primer|segundo|tercer|cuarto|quinto)\s+año", lineas[0]):
            anio = anio_de(lineas.pop(0))
        elif anio is None:
            continue
        elif not _CUATRIMESTRE_O_ANUALES.match(lineas[0]):
            # (A year's second paragraph starts with its term.) What can be taken any time ("Computación, Idioma,
            # Cursos Libres", "Seminarios Optativos") is slots, not subjects: the plan is not whole (as Fonoaudiología's).
            if re.match(r"(?i)materias que pueden cursarse", lineas[0]):
                return []
            break
        for linea in lineas:
            if _CUATRIMESTRE_O_ANUALES.match(linea) or linea.startswith("("):
                continue
            _agregar(materias, linea, anio)
    return desde_el_primero(materias)


def _plan_tablas_por_anio(html: str) -> list[tuple[str, int]]:
    """A heading per year ("Primer Año") and, under it, a table of one
    subject per row (the UNR's Ciencia Política): a table under any other
    heading (electives, seminars) is not the plan."""
    materias: list[tuple[str, int]] = []
    for titulo in BeautifulSoup(html or "", "html.parser").find_all(["h2", "h3", "h4", "h5"]):
        anio = anio_de(_texto(titulo))
        tabla = titulo.find_next("table")
        siguiente = titulo.find_next(["h2", "h3", "h4", "h5"])
        if not anio or not tabla or (siguiente and siguiente.sourceline and tabla.sourceline
                                     and siguiente.sourceline < tabla.sourceline):
            continue
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"]) if _texto(c)]
            if celdas:
                _agregar(materias, celdas[0], anio)
    return materias


def plan_fcpolit_por_anio(html: str) -> list[tuple[str, int]]:
    """UNR's Ciencia Política faculty pages (fcpolit.unr.edu.ar). Named apart
    from ``plan_tablas_por_anio``: a later definition of that name hid this one
    and the faculty's plans read 0."""
    return desde_el_primero(_plan_tablas_por_anio(html))


_INICIALES = re.compile(r"\s+(?!(?:I{1,3}|IV|VI{0,3}|IX|X)\b)(?:[A-Z]\.?){1,4}\.?$")


def _plan_upso(html: str) -> list[tuple[str, int]]:
    """UPSO: "PLAN DE ESTUDIOS", then each year ("PRIMER AÑO"), its terms and
    the subjects one per line, until the page's other sections. A subject
    shared by careers carries their initials ("Estadística DLR")."""
    soup = BeautifulSoup(html or "", "html.parser")
    contenido = soup.select_one(".entry-content") or soup.body or soup
    lineas = [clean_text(l) for l in contenido.get_text("\n").split("\n") if clean_text(l)]
    inicio = next((i for i, l in enumerate(lineas) if re.match(r"(?i)^plan de estudios?:?$", l)), None)
    if inicio is None:
        return []
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in lineas[inicio + 1:]:
        nuevo = anio_de(linea)
        if nuevo:
            anio = nuevo
            continue
        if re.match(r"(?i)^([12]\s*[º°]|primer|segundo)\s*cuatrimestre", linea) or _LEYENDA.match(linea):
            continue
        if anio and (len(linea) > 90 or re.match(
                r"(?i)^(requisitos|inscrip|documentaci|informaci|condiciones|t[íi]tulo|alcances|perfil|"
                r"materias optativas|optativas|asignaturas optativas|preinscrip|¿|para finalizar la carrera|"
                r"espacios de talleres|descarg|quiero recibir|aclaraciones$|ingreso \d{4}$|autoridades$|¡?quiero inscribirme)", linea)):
            break
        if anio and not re.match(r"(?i)^prueba de suficiencia", linea):
            _agregar(materias, _INICIALES.sub("", linea), anio)
    return materias


def plan_upso(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_upso(html))


_ANIO_EN = re.compile(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto)\s*a[ñn]o")
_PARTICULAS = {"a", "al", "de", "del", "la", "las", "los", "el", "y", "e", "en", "con", "para", "por", "o", "u"}


def _sin_mayuscula_en_cada_palabra(nombre: str) -> str:
    """"Introducción A Las Problemáticas Sociales Y Territoriales" -> "...a las ... y ..."."""
    palabras = nombre.split()
    if len(palabras) > 2 and all(p[:1].isupper() for p in palabras if p[:1].isalpha()):
        return " ".join(p.lower() if i and p.lower() in _PARTICULAS else p for i, p in enumerate(palabras))
    return nombre


def _plan_unvm(html: str) -> list[tuple[str, int]]:
    """UNVM, two layouts: Básicas' tabs, a year each ("PRIMER AÑO") over a
    table whose column "Espacios curriculares" names the subjects (the first
    grid is the plan in force); Sociales' and Humanas' boxes, a year heading
    and the subjects one per line. The "C.T.F.C. ... E.C.E." lines are elective
    credits, not subjects."""
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    secciones = soup.select("section.av_tab_section")
    if secciones:
        pares = [par for seccion in secciones for par in zip(seccion.select(".tab"), seccion.select(".tab_content"))]
        vistos: set[int] = set()
        for pestania, contenido in pares:
            encontrado = _ANIO_EN.search(_texto(pestania))
            tabla = contenido.find("table")
            if not encontrado or not tabla:
                continue
            anio = _ORDINALES[encontrado.group(1).lower()]
            # A year again is the older plan's grid (Veterinaria's 2017 under its 2022).
            if anio in vistos:
                break
            vistos.add(anio)
            columna = None
            for fila in tabla.find_all("tr"):
                celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
                if columna is None:
                    columna = next((i for i, c in enumerate(celdas) if re.match(r"(?i)espacios? curricular|asignatura|materia", c)), None)
                    continue
                if len(celdas) > columna and celdas[columna] and not re.match(r"(?i)^c\.?\s*t\.?\s*f\.?\s*c", celdas[columna]):
                    _agregar(materias, _sin_mayuscula_en_cada_palabra(celdas[columna]), anio)
        return materias
    for caja in soup.select(".et_pb_text_inner"):
        encabezado = caja.find(["h4", "h5"])
        encontrado = _ANIO_EN.search(_texto(encabezado)) if encabezado else None
        if not encontrado:
            continue
        anio = _ORDINALES[encontrado.group(1).lower()]
        encabezado.extract()
        # A subject per line of the box, the lines broken by <br> or
        # paragraphs; a name's inline markup is not a break.
        for salto in caja.find_all("br"):
            salto.replace_with("\n")
        for parrafo in caja.find_all(["p", "li", "div"]):
            parrafo.insert_after("\n")
        for linea in caja.get_text("").split("\n"):
            linea = clean_text(linea).lstrip("–- ")
            if linea and not re.search(r"(?i)c\.?\s*t\.?\s*f\.?\s*c|e\.?\s*c\.?\s*e\.|cuatrimestre", linea) \
                    and not _ANIO_EN.search(linea):
                _agregar(materias, _sin_mayuscula_en_cada_palabra(linea), anio)
    return materias


def plan_unvm(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_unvm(html))


def _plan_siglo21(html: str) -> list[tuple[str, int]]:
    """Siglo 21, two layouts: a tab per year ("1° año", then "Extras") with a
    panel per tab, or a heading per year ("Primer año") under "Conocé nuestro
    plan de estudio". Either way the terms' subjects are bullets, and the
    extras ("Práctica Solidaria", "Materias electivas") are not subjects.
    A page that lists a subject twice (Psicología's orientations) is not one
    plan: nothing."""
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    listadas: list[str] = []

    def leer(li: Tag, anio: int) -> None:
        listadas.append(comparison_key(_texto(li)))
        # (Where a plan lists it, in a term or at the end, it is the extras' practice.)
        if not re.match(r"(?i)pr[áa]ctica solidaria\.?$", _texto(li)):
            _agregar(materias, _texto(li), anio)

    pestanias = [_texto(boton) for boton in soup.select(".study-plan__tab")]
    if pestanias:
        for pestania, panel in zip(pestanias, soup.select(".study-plan__panel")):
            anio = anio_de(pestania)
            for li in (panel.select(".study-plan__content li") if anio else []):
                leer(li, anio)
    else:
        titulo = next((h for h in soup.find_all("h2") if "plan de estudio" in _texto(h).lower()), None)
        anio = None
        for elemento in (titulo.find_all_next(["h2", "h3", "h4", "h5", "h6", "li"]) if titulo else []):
            if elemento.name == "li":
                if anio:
                    leer(elemento, anio)
            elif elemento.name == "h6" and anio_de(_texto(elemento)):
                anio = anio_de(_texto(elemento))
            else:
                break
    return materias if len(listadas) == len(set(listadas)) else []


def plan_siglo21(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_siglo21(html))


def _plan_ucalp(html: str) -> list[tuple[str, int]]:
    """UCALP, two layouts: its plan pages (/plan-de-estudio/<slug>/), a fold
    per year ("1er. Año") with each subject in a bullet's span; or a career
    page's "Plan de Estudios" section, a heading per year ("1er AÑO") and
    the subjects as bullets. "(A)", "(C)" say annual or by term."""
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    paneles = soup.select("#plan-de-estudio .panel")
    if paneles:
        for panel in paneles:
            anio = anio_de(_texto(panel.select_one(".panel-heading")))
            for li in panel.select("li"):
                _agregar(materias, _texto(li.find("span") or li), anio)
        return materias
    # Every heading that names the plan, the first with subjects under it: a
    # page's tagline ("Plan de estudio innovador") can come before the plan's
    # own "Plan de Estudios" (the Auxiliar Odontológico's).
    for titulo in [h for h in soup.find_all("h2") if "plan de estudio" in _texto(h).lower()]:
        anio = None
        for elemento in titulo.find_all_next(["h2", "h3", "h4", "h5", "h6", "strong", "li"]):
            texto = _texto(elemento)
            # The electives' pool ("Asignaturas optativas") and, past the plan,
            # each campus's address and mail under an h3 ("La Plata").
            if elemento.name in ("h2", "h3") or (elemento.name in ("strong", "h6") and re.match(
                    r"(?i)asignaturas optativas|optativas$|electivas$", texto)):
                break
            nuevo = anio_de(texto)
            if nuevo:
                anio = nuevo
            elif elemento.name == "li":
                # ("Física Aplicada Semestral": its term, as the "(A)" and "(C)" of other pages.)
                _agregar(materias, re.sub(r"\s*\((?:A|C|\d)\)\s*$|\s+Semestral$", "", texto), anio)
        if materias:
            break
    return materias


def plan_ucalp(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_ucalp(html))


def _plan_unlpam(html: str) -> list[tuple[str, int]]:
    """UNLPam, two faculties' layouts: Humanas' tab "Asignaturas", a bold row
    per year ("Primer Año") and a cell per subject beside its programme's
    link; Exactas' plan pages, a heading per year ("PRIMER AÑO"), a label
    per term and the subjects one per line, a resolution sometimes after
    one ("– (Res N° 110/2025 Dc.)")."""
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    pestania = soup.select_one("#v-pills-asignaturas")
    if pestania:
        anio = None
        for celda in pestania.select("div.col-12, div.col-6"):
            texto = _texto(celda)
            if "col-12" in (celda.get("class") or []):
                anio = anio_de(texto)
            elif anio and not celda.find("a") and not re.match(r"(?i)^descargar", texto) \
                    and not re.match(r"(?i)^esp\. curricular|^espacio curricular", texto):
                _agregar(materias, texto, anio)
        return materias
    contenido = soup.select_one(".entry-content")
    anio = None
    for elemento in (contenido.find_all(["h4", "p"]) if contenido else []):
        texto = _texto(elemento)
        if elemento.name == "h4":
            anio = anio_de(texto.lstrip("*"))
            continue
        if not anio or not elemento.find("i", class_=re.compile("fa-file")):
            continue
        for salto in elemento.find_all("br"):
            salto.replace_with("\n")
        for linea in elemento.get_text("").split("\n"):
            linea = re.sub(r"\s*[–-]\s*\(?\s*res\.?\b.*$", "", clean_text(linea), flags=re.I)
            _agregar(materias, linea, anio)
    return materias


def plan_unlpam(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_unlpam(html))


def plan_ing_unlpam(html: str) -> list[tuple[str, int]]:
    """UNLPam, Ingeniería ("planestudio?pk=11"): a table with a header row per
    year ("Primer Año") and per term, a linked subject per row; the rows after
    the last year's ("Actividades": English, internships) belong to no year."""
    materias: list[tuple[str, int]] = []
    anio = None
    for fila in BeautifulSoup(html or "", "html.parser").find_all("tr"):
        encabezado = fila.find("th")
        if encabezado:
            clases = encabezado.get("class") or []
            if "table-danger" in clases:
                anio = anio_de(_texto(encabezado))
            elif "table-info" not in clases:
                anio = None
            continue
        celda = fila.find("td")
        if anio and celda and celda.find("a"):
            _agregar(materias, _texto(celda), anio)
    return desde_el_primero(materias)


_TERMINO_VET_UNLPAM = re.compile(r"(?i)^(?:primer|segundo) cuatrimestre$|^anuales?$")


def plan_vet_unlpam(html: str) -> list[tuple[str, int]]:
    """UNLPam, Veterinaria ("academico?id=6"): per year ("Primer Año") a
    list of blocks of three lines (term, subject, teacher). The sixth year's
    orientations ("Orientación en ...") are not the common segment: the
    year stops at the first one."""
    lineas = [clean_text(x).replace("\xa0", " ").strip()
              for x in BeautifulSoup(html or "", "html.parser").get_text("\n").split("\n")]
    materias: list[tuple[str, int]] = []
    anio = None
    cortado = False
    for i, linea in enumerate(lineas):
        if not linea:
            continue
        if re.match(r"(?i)^(?:primer|segundo|tercer|cuarto|quinto|sexto) a[ñn]o$", linea):
            anio, cortado = anio_de(linea), False
        elif re.match(r"(?i)^orientaci[óo]n\b", linea):
            cortado = True
        elif anio and not cortado and _TERMINO_VET_UNLPAM.match(linea):
            siguiente = next((x for x in lineas[i + 1:] if x), "")
            if siguiente and not _TERMINO_VET_UNLPAM.match(siguiente):
                _agregar(materias, siguiente, anio)
    return desde_el_primero(materias)


def _plan_list_group(html: str) -> list[tuple[str, int]]:
    """UNJu, Humanidades: a list per year, its first item the year ("Primer
    Año") and the subjects after it; the lists of electives or languages
    are not years."""
    materias: list[tuple[str, int]] = []
    for grupo in BeautifulSoup(html or "", "html.parser").select("div.list-group, ul.list-group"):
        items = grupo.select(".list-group-item")
        anio = anio_de(_texto(items[0])) if items else None
        for item in items[1:] if anio else []:
            _agregar(materias, _texto(item), anio)
    return materias


def plan_list_group(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_list_group(html))


def _plan_exa_unsa(html: str) -> list[tuple[str, int]]:
    """UNSa, Exactas: the plan's table, a row per year ("Primer año") and a
    row per subject under it."""
    materias: list[tuple[str, int]] = []
    tabla = BeautifulSoup(html or "", "html.parser").select_one("table.exa-plan-table")
    anio = None
    for fila in tabla.select("tr") if tabla else []:
        if "exa-plan-yrow" in (fila.get("class") or []):
            anio = anio_de(_texto(fila))
            continue
        nombre = fila.select_one("td.exa-plan-tname")
        if anio and nombre:
            _agregar(materias, _texto(nombre), anio)
    return materias


def plan_exa_unsa(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_exa_unsa(html))


def plan_isalud(html: str) -> list[tuple[str, int]]:
    """ISALUD's plan pages (/pregrado-y-grado/plan-de-estudios/<career>):
    under "PLAN DE ESTUDIOS", a heading per year ("Primer año") and a
    paragraph per subject. A year split into options ("OPCIÓN A: ÁREA DE
    NUTRICIÓN CLÍNICA") is a choice, and a plan without it would read one
    year short: none. The complementary subjects, of no year, end it."""
    soup = BeautifulSoup(html or "", "html.parser")
    # (Since 2026 the heading is a bold paragraph, "PLAN DE ESTUDIO".)
    titulo = soup.find(lambda e: (e.name in ("h2", "h3") or (e.name == "p" and e.find(["strong", "b"])))
                       and re.match(r"(?i)plan de estudios?$", _texto(e)))
    materias: list[tuple[str, int]] = []
    anio = None
    for elemento in titulo.find_all_next(["h2", "h3", "h4", "p"]) if titulo else []:
        texto = _texto(elemento)
        if not texto:
            continue
        if re.match(r"(?i)opci[óo]n\b", texto):
            return []
        # The next heading (the degree, "Título: ...") or the page's form end it.
        if (elemento.name in ("h2", "h3") and materias) or re.match(
                r"(?i)asignaturas complementarias|dejanos tu consulta|los alumnos que|requisitos? de egreso", texto):
            break
        # A year: a heading ("Primer año") or a paragraph of it in bold.
        negrita = elemento.find(["strong", "b"])
        if elemento.name == "h4" or (negrita and _texto(negrita) == texto):
            anio = anio_de(texto) or (anio if elemento.name != "h4" else None)
            continue
        if anio:
            _agregar(materias, texto, anio)
    return desde_el_primero(materias)


_MATERIA_IUPFA = re.compile(r"^\s*(\d{1,2})\s+(\S.*?)\s{2,}((?:ANUAL|CUATRIMESTRAL|SEMESTRAL|BIMESTRAL|A DISTANCIA|"
                            r"PRESENCIAL|\d{1,3})\b.*)$")
_TOTAL_ANIO_IUPFA = re.compile(r"(?i)(?:total\s+(?:de\s+)?horas|carga\s+horaria)\s+(?:del\s+)?"
                               r"(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o\s*:?\s*([\d.]+)")


def plan_iupfa(texto_con_columnas: str) -> list[tuple[str, int]]:
    """The Federal Police university's plans (``pdftotext -layout``): a
    heading per year ("PRIMER AÑO"), a row per subject with its code, name
    and term or hours ("01  BALÍSTICA I  ANUAL  128", "7  INFORMÁTICA II
    64  PRESENCIAL  1"). The codes run from 1 without a gap, and where the
    plan states a year's hours ("Total horas primer año: 560 horas") the
    year's rows (each its largest figure) add up to them."""
    materias: list[tuple[str, int]] = []
    anio = None
    codigos: list[int] = []
    horas: dict[int, float] = {}
    for linea in texto_con_columnas.splitlines():
        encabezado = _ANIO_IUCBC.match(linea)
        if encabezado:
            anio = _ORDINALES_UHIBA[encabezado.group(1).lower()]
            continue
        materia = _MATERIA_IUPFA.match(linea)
        if anio and materia:
            codigos.append(int(materia.group(1)))
            cifras = [int(c) for c in re.findall(r"\b\d{1,3}\b", materia.group(3))]
            horas[anio] = horas.get(anio, 0) + (max(cifras) if cifras else 0)
            _agregar(materias, materia.group(2), anio)
    # (A row the columns moved may come out of order: "6 7 8 4 5".)
    if sorted(codigos) != list(range(1, len(codigos) + 1)):
        return []
    for ordinal, declarado in _TOTAL_ANIO_IUPFA.findall(texto_con_columnas):
        if horas.get(_ORDINALES_UHIBA[ordinal.lower()], 0) != int(declarado.replace(".", "")):
            return []
    # Rows the reader missed show in a second part without its first
    # ("Enfermería Materno Infantil II", no "... I"): not the whole plan.
    # (The first part may be written a little differently: "Estudio de las Vías de
    # Circulación I" and "Estudios ... II".)
    from difflib import SequenceMatcher

    primeras = [comparison_key(n[:-2]) for n, _ in materias if re.search(r"\sI$", n)]
    for nombre, _ in materias:
        if re.search(r"\sII$", nombre) and not any(
                SequenceMatcher(None, comparison_key(nombre[:-3]), p).ratio() >= 0.8 for p in primeras):
            return []
    return desde_el_primero(materias)


_SEMESTRE_ING_UNLP = re.compile(r"^\s*(\d{1,2})\s*[º°]\s*Semestre\s*$")
_MATERIA_ING_UNLP = re.compile(r"^\s{0,4}([A-Z]\d{4})\s+(\S.*?)\s{2,}(?:[A-Z]{2}(?:/[A-Z]{2})?)\s")


def plan_ing_unlp(texto_con_columnas: str) -> list[tuple[str, int]]:
    """UNLP Ingeniería's plans (``plan.php?carrera=...``, a PDF its system
    prints): a heading per term ("3º Semestre"), a row per subject with its
    code, name and kind ("F1304  Matemática C  CB  9  144"), a long name
    going on below in the name's column ("... y Analisis" / "Numérico").
    The year is the term's pair. The levelling course before the first term
    and the complementary activities ("AFC 1") are not subjects."""
    materias: list[list] = []
    semestre, ultima = None, None
    for linea in texto_con_columnas.splitlines():
        # (The plan's terms end where its language requirement, practice
        # hours and optional subjects begin; "Ver al dorso" is a page's foot.)
        if re.match(r"^\s*(Idioma|OPTATIVAS|Formaci[óo]n Pr[áa]ctica)\b", linea):
            break
        if re.match(r"(?i)\s*ver al dorso", linea):
            ultima = None
            continue
        encabezado = _SEMESTRE_ING_UNLP.match(linea)
        if encabezado:
            semestre, ultima = int(encabezado.group(1)), None
            continue
        if re.match(r"^\s*Nivelaci[óo]n\s*$", linea):
            semestre, ultima = None, None
            continue
        materia = _MATERIA_ING_UNLP.match(linea)
        if materia and semestre:
            ultima = [materia.group(2), (semestre + 1) // 2]
            materias.append(ultima)
            continue
        # A wrapped name: text alone, in the name's column.
        seguida = re.match(r"^\s{8,24}(\S.*?)(?:\s{3,}.*)?$", linea)
        if ultima and seguida and not re.search(r"\d{4}", seguida.group(1)):
            ultima[0] += " " + seguida.group(1)
        elif linea.strip():
            ultima = None
    plan: list[tuple[str, int]] = []
    for nombre, anio in materias:
        _agregar(plan, re.sub(r"\s*\(1/2 semestre\)", "", nombre), anio)
    return desde_el_primero(plan)


def plan_filo_unt(cajas: str) -> list[tuple[str, int]]:
    """UNT Filosofía y Letras' brochures: the plan a table with a column per
    year ("1° año" ... "5° año"), each cell a block of text in ``pdftotext
    -bbox-layout`` (a name wrapped over lines is one block). A cell goes to
    the column its left edge is under; the table ends at its foot ("Carga
    horaria total"). "Área de Formación General" is a slot, not a subject."""
    bloques = []
    for x, y, contenido in re.findall(r'<block xMin="([\d.]+)" yMin="([\d.]+)"[^>]*>(.*?)</block>', cajas or "", re.S):
        texto = clean_text(" ".join(re.findall(r">([^<]+)</word>", contenido)))
        bloques.append((float(x), float(y), texto))
    columnas = {}
    for x, y, texto in bloques:
        anio = re.fullmatch(r"(\d)\s*[°º]\s*año", texto, re.I)
        if anio:
            columnas[int(anio.group(1))] = (x, y)
    if not columnas or len({round(y) for x, y in columnas.values()}) != 1:
        return []
    arriba = next(iter(columnas.values()))[1]
    materias: list[tuple[str, int]] = []
    for x, y, texto in sorted(bloques, key=lambda b: (b[1], b[0])):
        if y <= arriba:
            continue
        if re.search(r"(?i)carga horaria total|alcances del t[íi]tulo", texto):
            break
        anio = next((a for a, (cx, _) in columnas.items() if abs(cx - x) < 6), None)
        if anio and not re.fullmatch(r"(?i)área de formación general", texto):
            _agregar(materias, texto, anio)
    return desde_el_primero(sorted(materias, key=lambda m: m[1]))


plan_filo_unt.cajas = True


def plan_uflo(html: str) -> list[tuple[str, int]]:
    """UFLO's career pages: "Plan de estudios" in tabs (a Gutena tabs
    block), a tab per year ("Primer Año") holding its subjects as lists.
    Tabs that are not a year ("Espacios Optativos", "Otros Requisitos")
    are left out, and so are the lists under an orientation
    ("·Orientación en Tecnología Educativa"): a student takes one."""
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    for bloque in soup.select(".gutena-tabs-block"):
        anios = {t.get("data-tab"): anio_de(_texto(t)) for t in bloque.select(".gutena-tab-title")}
        for panel in bloque.select(".gutena-tab-block"):
            anio = anios.get(panel.get("data-tab"))
            if not anio:
                continue
            alternativa = False
            for parte in panel.find_all(["p", "ul"], recursive=False):
                if parte.name == "p":
                    alternativa = bool(re.match(r"(?i)^[·•\s]*orientaci[oó]n", _texto(parte))) or (
                        alternativa and not _texto(parte))
                    continue
                if not alternativa:
                    for item in parte.find_all("li"):
                        _agregar(materias, _texto(item).rstrip("*"), anio)
    return desde_el_primero(materias)


def plan_um(html: str) -> list[tuple[str, int]]:
    """Morón's career pages since its new site: "PLAN DE ESTUDIO", a
    ``<details>`` per year ("Primer Año") holding a table, a subject a row
    (``td[rel=desc]``, in capitals). The sections that are not a year (the
    electives' pool, "ASIG.OPTATIV.") are left out, and so are the rows a
    year marks as one option among several ("Opt.A")."""
    materias: list[tuple[str, int]] = []
    for seccion in BeautifulSoup(html or "", "html.parser").find_all("details"):
        resumen = seccion.find("summary")
        anio = anio_de(_texto(resumen)) if resumen and len(_texto(resumen)) < 20 else None
        if not anio:
            continue
        for fila in seccion.find_all("tr"):
            nombre, opcion = fila.find("td", rel="desc"), fila.find("td", rel="opcion")
            if nombre and _texto(nombre) and not (opcion and _texto(opcion)):
                _agregar(materias, _texto(nombre), anio)
    return desde_el_primero(materias)


def plan_ubp(html: str) -> list[tuple[str, int]]:
    """Blas Pascal's career pages: the plan in ``section#plan``, an accordion
    with a card per year ("PRIMER AÑO"), its subjects one per line under
    each term ("1º Cuatrimestre"), most marked ">" (Relaciones Públicas'
    sixth term is not)."""
    seccion = BeautifulSoup(html or "", "html.parser").find("section", id="plan")
    if not seccion:
        return []
    materias: list[tuple[str, int]] = []
    for tarjeta in seccion.select(".card"):
        anio = anio_de(_texto(tarjeta.select_one(".card-header")))
        cuerpo = tarjeta.select_one(".card-body")
        if not anio or not cuerpo:
            continue
        en_un_termino = False
        for linea in cuerpo.get_text("\n").splitlines():
            linea = clean_text(linea).replace("\xa0", " ").strip()
            if re.match(r"(?i)^\d+\s*[º°]?\s*(cuatrimestre|semestre)$", linea):
                en_un_termino = True
            elif linea.startswith(">") or (en_un_termino and re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3}", linea)):
                # (Psicología marks how each is taken: "Psicoanálisis (D)", "Psicopatología | (D)".)
                _agregar(materias, re.sub(r"\s*\|?\s*\([DP]\)\s*$", "", linea.lstrip("> ")), anio)
    return desde_el_primero(materias)


def _renglones(cajas: str) -> list[tuple[int, float, float, str]]:
    """The lines of ``pdftotext -bbox-layout``: (page, left edge, top, text)."""
    renglones = []
    for pagina, contenido in enumerate(re.findall(r"<page\b.*?</page>", cajas or "", re.S)):
        for x, y, linea in re.findall(r'<line xMin="([\d.]+)" yMin="([\d.]+)"[^>]*>(.*?)</line>', contenido, re.S):
            texto = clean_text(" ".join(re.findall(r">([^<]+)</word>", linea)))
            if texto:
                renglones.append((pagina, float(x), float(y), texto))
    return renglones


def plan_iuce(cajas: str) -> list[tuple[str, int]]:
    """The IUCE's career brochures (Mendoza): the plan a column per year
    ("1° Año" ... "4° Año"), each subject marked "॰" and wrapped over lines
    ("॰Marco legal" / "de las organizaciones"). A line goes to the column its
    left edge is under the mark of; "Talleres de aplicación ágil:" heads the
    workshops that follow, which are subjects too. "Tecnicatura Universitaria",
    between the columns, marks the intermediate degree."""
    renglones = _renglones(cajas)
    columnas = {}
    for pagina, x, y, texto in renglones:
        anio = re.fullmatch(r"(\d)\s*[°º]\s*Año", texto)
        if anio:
            columnas[int(anio.group(1))] = (pagina, x, y)
    if not columnas or len({(p, round(y)) for p, _, y in columnas.values()}) != 1:
        return []
    pagina, _, arriba = next(iter(columnas.values()))
    materias: list[list] = []
    for anio, (_, cx, _) in sorted(columnas.items()):
        bajo = sorted((y, x, t) for p, x, y, t in renglones if p == pagina and y > arriba)
        marca = next((x for y, x, t in bajo if t.startswith("॰") and 0 < x - cx < 40), None)
        if marca is None:
            return []
        ultima, abajo = None, arriba
        for y, x, texto in bajo:
            if abs(x - marca) > 3:
                continue
            # The column ends where its list does (the brochure's icons and addresses below).
            if y - abajo > 45:
                break
            abajo = y
            # Logística's brochure marks one subject twice: "॰Transporte" / "॰Terrestre y en FFRR".
            if texto.startswith("॰") and not (ultima and ultima[0] == "Transporte" and texto.startswith("॰Terrestre")):
                ultima = [texto.lstrip("॰ "), anio]
                materias.append(ultima)
            elif texto.startswith("॰"):
                ultima[0] += " " + texto.lstrip("॰ ")
            elif re.fullmatch(r"(?i)talleres de aplicaci[oó]n [aá]gil:?", texto):
                ultima = None
            elif ultima:
                ultima[0] += " " + texto
            else:
                return []
    plan: list[tuple[str, int]] = []
    for nombre, anio in materias:
        _agregar(plan, nombre, anio)
    return desde_el_primero(plan)


plan_iuce.cajas = True


def plan_iuas(cajas: str) -> list[tuple[str, int]]:
    """The IUAS's career brochures (Mendoza): "Primer año" or "1er Año"...
    each followed by its subjects, one per line and marked "*" or "•". Some pages
    print every word twice, the copy a little to the right: a word with its
    twin to its left on the same line is the copy."""
    palabras = []
    for pagina, contenido in enumerate(re.findall(r"<page\b.*?</page>", cajas or "", re.S)):
        for x, y, texto in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)"[^>]*>([^<]+)</word>', contenido):
            palabras.append((pagina, round(float(y), 1), float(x), texto))
    copias = {(p, y, round(x), t) for p, y, x, t in palabras}
    lineas: dict[tuple[int, float], list[tuple[float, str]]] = {}
    for p, y, x, t in palabras:
        if not any((p, y, round(x) - d, t) in copias for d in (17, 18, 19)):
            lineas.setdefault((p, y), []).append((x, t))
    materias: list[list] = []
    anio, ultima = None, None
    for clave in sorted(lineas):
        texto = clean_text(" ".join(t for _, t in sorted(lineas[clave])))
        if len(texto) < 15 and re.search(r"(?i)\baño$", texto) and anio_de(texto):
            anio, ultima = anio_de(texto), None
        # Marked "*", "•" (or, once, "¨").
        elif anio and texto[:1] in "*•¨":
            ultima = [texto.lstrip("*•¨ "), anio]
            materias.append(ultima)
        # A name wrapped after a word that cannot end it ("... Sistemas de Agua y el" / "Saneamiento").
        elif ultima and re.search(r"(?i)\s(?:de|del|la|las|el|los|y|e|en|a|para)$", ultima[0]):
            ultima[0] += " " + texto
        else:
            anio, ultima = None, None
    plan: list[tuple[str, int]] = []
    for nombre, anio in materias:
        _agregar(plan, nombre, anio)
    return desde_el_primero(plan)


plan_iuas.cajas = True


def plan_iuymca(cajas: str) -> list[tuple[str, int]]:
    """The YMCA university's career sheets (PDFs on Drive): "Plan de
    estudio", a column per year, its subjects numbered through the whole
    plan ("1. Anatomía", "14. Natación y su didáctica", "01 - Teoría e
    Historia...") and wrapped over lines. The numbered lines' left edges
    make the columns, left to right the years; a line without a number
    continues the one above it in its column. The table ends at the
    electives ("Espacios curriculares a cursar...") or the entry
    requirements. The numbers must run on with no gap from the first year
    to the last, or it is not read."""
    renglones = _renglones(cajas)
    inicio = next(((p, y) for p, x, y, t in renglones if re.fullmatch(r"(?i)plan de estudios?", t)), None)
    if not inicio:
        return []
    pagina, arriba = inicio
    fin = min((y for p, x, y, t in renglones if p == pagina and y > arriba
               and re.match(r"(?i)(espacios curriculares|requisitos de ingreso|talleres)", t)), default=1e9)
    tabla = sorted((y, x, t) for p, x, y, t in renglones if p == pagina and arriba < y < fin)
    numerados = [(y, x, t) for y, x, t in tabla if re.match(r"\d{1,2}\s*(?:\.|-)\s+\S", t)]
    columnas: list[list[float]] = []
    for x in sorted(x for _, x, _ in numerados):
        if columnas and x - columnas[-1][-1] < 50:
            columnas[-1].append(x)
        else:
            columnas.append([x])
    if not 2 <= len(columnas) <= 6:
        return []
    bordes = [(min(c) - 15, max(c) + 15) for c in columnas]
    por_columna: list[list[list]] = [[] for _ in columnas]
    for y, x, texto in tabla:
        anio = next((i for i, (a, b) in enumerate(bordes) if a <= x <= b), None)
        if anio is None:
            continue
        numero = re.match(r"(\d{1,2})\s*(?:\.|-)\s+(\S.*)", texto)
        if numero:
            por_columna[anio].append([int(numero.group(1)), numero.group(2)])
        elif por_columna[anio]:
            por_columna[anio][-1][1] += " " + texto
    numeros = [n for columna in por_columna for n, _ in columna]
    if not numeros or numeros != list(range(numeros[0], numeros[0] + len(numeros))):
        return []
    plan: list[tuple[str, int]] = []
    for anio, columna in enumerate(por_columna, 1):
        for _, nombre in columna:
            _agregar(plan, nombre, anio)
    return desde_el_primero(plan)


plan_iuymca.cajas = True
# Its sheets are on Drive, with other sites' documents: what it does not read goes to the general reader.
plan_iuymca.respaldo = True


def plan_fcnym(html: str) -> list[tuple[str, int]]:
    """UNLP Naturales' plan pages: a table per year headed "Nº | Materia |
    Duración | ...", the year in bold just before it ("Primer Año"). A row
    is a subject when it has its number; the language test's table has
    none, and an orientation's ("27-A0") is not every student's."""
    soup = BeautifulSoup(html or "", "html.parser")
    # A former plan ("... ingreso anterior a 2019") is not the career's.
    if re.search(r"(?i)anterior a \d{4}|plan anterior", _texto(soup.title) + " " + _texto(soup.find("h1"))):
        return []
    materias: list[tuple[str, int]] = []
    for tabla in soup.find_all("table"):
        filas = tabla.find_all("tr")
        encabezado = [_texto(c).lower() for c in filas[0].find_all(["th", "td"])] if filas else []
        if "materia" not in encabezado:
            continue
        columna = encabezado.index("materia")
        titulo = tabla.find_previous(lambda e: e.name in ("strong", "b", "h2", "h3", "h4", "h5") and anio_de(_texto(e)))
        anio = anio_de(_texto(titulo)) if titulo else None
        # (The heading must be this table's, not an earlier one's.)
        if not anio or (titulo.find_next("table") is not tabla):
            continue
        for fila in filas[1:]:
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            # ("27-A0": an orientation's subject, not every student's.)
            if len(celdas) > columna and re.fullmatch(r"\d{1,2}", celdas[0]) and celdas[columna]:
                _agregar(materias, celdas[columna], anio)
    return desde_el_primero(materias)


_ANIO_DNGU = re.compile(r"^\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+AÑO\b")
# (UADER's Economics plans head each year "1º Año".)
_ANIO_NUMERO_DNGU = re.compile(r"^\s*([1-6])\s*[º°]\s*Año\s*$")
# ("---" where a row has no term: UNRN's "38 Trabajo Final Integrador --- 0 128".)
_REGIMEN_DNGU = r"(?:Cuatrimestral|Anual|ANUAL|Semestral|Bimestral|Trimestral|C[12](?=\s)|-{3}(?=\s))"
# (UNSAdA numbers its subjects with four digits: "0279"; UADER's Economics with six: "205101".)
_FILA_DNGU = re.compile(r"^\s{0,3}(\d{1,4}(?:\.\d{1,2}){0,3}\.?|\d{6})\s+(.*?)\s*" + _REGIMEN_DNGU + r"(?:\b|\s)")
_NO_ES_NOMBRE_DNGU = re.compile(r"(?i)^(C[OÓ]D|CARGA|SEMANAL|HORARIA|TOTAL$|MODALIDAD|DICTADO|T[ÍI]TULO|IF-\d|P[áa]gina|"
                                r"Digitally|Date:|Anexo|N[úu]mero:|Referencia)")


def plan_dngu(texto_con_columnas: str) -> list[tuple[str, int]]:
    """The plan in a Ministry resolution's annex (DNGU's table: "COD
    ASIGNATURA REGIMEN CARGA HORARIA ..."), ``pdftotext -layout``: a
    heading per term ("PRIMER AÑO-PRIMER CUATRIMESTRE") and a numbered row
    per subject. The cell centres its name, so a name over two lines has
    one above its number's row and one below ("Introducción a la" / "1
    Cuatrimestral 6 90" / "Computación"). A row with its name empty takes
    the loose line above and the one below; loose lines that cannot be
    told to one row or the next leave no plan."""
    lineas = texto_con_columnas.splitlines()
    if "ASIGNATURA" not in texto_con_columnas.upper() or not any(
            _ANIO_DNGU.match(l) or _ANIO_NUMERO_DNGU.match(l) for l in lineas):
        return []
    filas: list[dict] = []
    sueltas: list[str] = []
    anio = None
    for linea in texto_con_columnas.splitlines():
        if not linea.strip():
            continue
        encabezado = _ANIO_DNGU.match(linea)
        if encabezado:
            anio, sueltas = _ORDINALES_UHIBA[encabezado.group(1).lower()], []
            continue
        encabezado = _ANIO_NUMERO_DNGU.match(linea)
        if encabezado:
            anio, sueltas = int(encabezado.group(1)), []
            continue
        if re.match(r"^\s*T[ÍI]TULO:", linea) and filas:
            break
        fila = _FILA_DNGU.match(linea)
        if fila and anio:
            filas.append({"anio": anio, "nombre": clean_text(fila.group(2)), "antes": list(sueltas), "despues": []})
            sueltas = []
            continue
        # A loose line far to the right is another column's (UNRN's
        # correlatives, "Curso nivelatorio-" / "1"), not a name's; and a
        # name's piece keeps only what comes before the next column
        # (UADER's "Estructura y Política      213-318-").
        if len(linea) - len(linea.lstrip()) > 45:
            continue
        texto = clean_text(re.split(r"\s{3,}", linea.strip())[0])
        if anio and texto and not _NO_ES_NOMBRE_DNGU.match(texto) and not re.search(r"\d{2,}", texto):
            # In lower case, or a part's numeral alone ("I"), it goes on from
            # the row above ("Infraestructura para Ciencia" / "de Datos").
            ultimo = " ".join([filas[-1]["nombre"]] + filas[-1]["despues"]).strip() if filas else ""
            if filas and not sueltas and (texto[:1].islower() or re.fullmatch(r"[IVX]{1,4}", texto) or re.search(
                    r"(?i)\b(de|del|la|las|los|el|y|e|en|para|a|al|con|por)$", ultimo)):
                filas[-1]["despues"].append(texto)
                continue
            sueltas.append(texto)
            # A loose line right under a row without its name is that row's.
            if filas and not filas[-1]["nombre"] and not filas[-1]["despues"] and len(sueltas) == 1:
                previa = filas[-1]
                if previa["antes"]:
                    previa["despues"].append(sueltas.pop())
    materias: list[tuple[str, int]] = []
    for fila in filas:
        partes = fila["antes"] + ([fila["nombre"]] if fila["nombre"] else []) + fila["despues"]
        # A named row with loose lines above (unless they end on a word that
        # goes on: "Producción de Textos para la"), or a row with no name at
        # all: unclear.
        conectan = all(re.search(r"(?i)\b(de|del|la|las|los|el|y|e|en|para|a|al|con|por)$", a) for a in fila["antes"])
        # (Or a line above and one below: a name centred over three lines,
        # "Prácticas en Nutrición" / "Clínica y Administración de" / "Servicios Alimentarios".)
        centrada = len(fila["antes"]) == 1 and len(fila["despues"]) == 1
        if (fila["nombre"] and fila["antes"] and not (conectan or centrada)) or not partes or len(fila["antes"]) > 2:
            return []
        _agregar(materias, " ".join(partes), fila["anio"])
    return desde_el_primero(materias)


_TITULO_ANIO_DNGU = re.compile(r"(?i)^(?:(?:primer|segundo)\s+ciclo\.?\s*)?(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o$")
_REGIMEN_DNGU = re.compile(r"(?i)^(?:cuatrimestral|anual|bimestral|trimestral|semestral|mensual)$")


def plan_dngu_codigo(paginas: list[list[dict]]) -> list[tuple[str, int]]:
    """The Ministry annex whose rows start with a five-digit code split over
    two lines ("31310" above, the last digit "1" below), UADER's
    Educación Física: ``paginas`` are the pages' words (``text``, ``x0``,
    ``x1``, ``top``). Every cell is centred on its row, so the row's centre
    is the middle of its code's two lines and its name has as many lines
    above that centre as below it (a line on it, if odd): the lines are
    dealt out row by row on that count, the above ones being what the
    previous row left. A row whose digit is on the next page takes that
    page's first line beside the digit. The code's fourth digit is the year
    and must agree with the heading ("PRIMER AÑO"); a plan where it does not,
    or where the lines do not come out even, is not read."""
    filas: list[dict] = []
    anio = None
    for palabras in paginas:
        encabezado = next((w for w in palabras if w["text"].upper() == "REGIMEN"), None)
        if not encabezado:
            continue
        fondo = max((w["top"] for w in palabras if w["text"] in ("SEMANAL", "TOTAL") and w["top"] < encabezado["top"] + 30),
                     default=encabezado["top"])
        palabras = [w for w in palabras if w["top"] > fondo + 3]
        fin = next((w["top"] for w in palabras if w["text"].upper() == "OTROS"), None)
        if fin is not None:
            # "OTROS REQUISITOS" run to the footer ("CARGA HORARIA TOTAL: 2430
            # HORAS") when a second cycle goes on below it.
            total = next((w["top"] for w in palabras if w["text"] == "TOTAL:" and w["top"] > fin), None)
            palabras = [w for w in palabras if w["top"] < fin - 2 or (total is not None and w["top"] > total + 3)]
        regimenes = [w["x0"] for w in palabras if _REGIMEN_DNGU.match(w["text"]) and w["x0"] > encabezado["x0"] - 20]
        if not regimenes:
            continue
        # (The most common left edge: a regimen glued to its name starts earlier.)
        columna = Counter(round(x) for x in regimenes).most_common(1)[0][0] + 1
        codigos = sorted((w for w in palabras if re.fullmatch(r"\d{5}", w["text"]) and w["x0"] < 135), key=lambda w: w["top"])
        digitos = sorted((w for w in palabras if re.fullmatch(r"\d", w["text"]) and w["x1"] < 135), key=lambda w: w["top"])
        agrupadas: dict[float, list[dict]] = {}
        # A year's heading may run past the regimen column ("PRIMER CICLO. PRIMER AÑO"):
        # its line is read whole.
        titulos_enteros: dict[float, str] = {}
        for w in sorted(palabras, key=lambda w: (w["top"], w["x0"])):
            if w["x0"] < 135 and w["text"].upper() in ("PRIMER", "SEGUNDO"):
                linea = " ".join(v["text"] for v in sorted(palabras, key=lambda v: v["x0"]) if abs(v["top"] - w["top"]) <= 3)
                if re.match(_TITULO_ANIO_DNGU, linea):
                    titulos_enteros[w["top"]] = linea
        for w in sorted(palabras, key=lambda w: (w["top"], w["x0"])):
            if any(abs(y - w["top"]) <= 3 for y in titulos_enteros):
                if not any(abs(y - w["top"]) <= 3 and w["x0"] < 135 and w["text"].upper() in ("PRIMER", "SEGUNDO") for y in titulos_enteros):
                    continue
                agrupadas.setdefault(w["top"], []).append({**w, "text": titulos_enteros[w["top"]]})
                continue
            if w["x1"] > columna or (re.fullmatch(r"\d{5}|\d", w["text"]) and w["x0"] < 135):
                continue
            clave = next((k for k in agrupadas if abs(k - w["top"]) <= 3), w["top"])
            agrupadas.setdefault(clave, []).append(w)
        lineas: list[tuple[float, str]] = []
        for y, ws in sorted(agrupadas.items()):
            texto = " ".join(w["text"] for w in sorted(ws, key=lambda w: w["x0"]))
            titulo = re.match(_TITULO_ANIO_DNGU, texto)
            lineas.append((y, f"@{_ORDINALES_UHIBA[titulo.group(1).lower()]}" if titulo else texto))
        # The footer between two cycles ("TÍTULO: …" and "CARGA HORARIA TOTAL: …") is not a name.
        pie = next((n for n, (_, t) in enumerate(lineas) if re.match(r"(?i)^t[ií]tulo:", t)), None)
        if pie is not None:
            hasta = next((n for n in range(pie, len(lineas)) if "TOTAL:" in lineas[n][1].upper()), None)
            if hasta is not None:
                lineas = lineas[:pie] + lineas[hasta + 1:]
        # A row with no code and no regimen ("---": "Prácticas Educativas
        # Territoriales", "Introducción al Campo Profesional", the hours the
        # plan's notes explain) is not a subject: its lines are left out.
        for guion in [w["top"] for w in palabras if w["text"] == "---" and abs(w["x0"] - regimenes[0]) < 60]:
            if not any(abs(c["top"] - guion) <= 14 for c in codigos + digitos):
                lineas = [l for l in lineas if abs(l[0] - guion) > 14 or l[1].startswith("@")]
        # The digit that opens the page ends the row the previous page left open.
        primero = codigos[0]["top"] if codigos else float("inf")
        for digito in [d for d in digitos if d["top"] < primero]:
            resto = [l for l in lineas if abs(l[0] - digito["top"]) <= 3 and not l[1].startswith("@")]
            if filas and filas[-1]["abierta"]:
                filas[-1]["lineas"] += [t for _, t in resto]
                filas[-1]["abierta"] = False
            lineas = [l for l in lineas if l not in resto]
        digitos = [d for d in digitos if d["top"] >= primero]
        pagina: list[dict] = []
        for numero, codigo in enumerate(codigos):
            siguiente = codigos[numero + 1]["top"] if numero + 1 < len(codigos) else float("inf")
            digito = next((d for d in digitos if codigo["top"] < d["top"] < siguiente), None)
            pagina.append({"codigo": codigo["text"], "y": (codigo["top"] + digito["top"]) / 2 if digito else None,
                           "abierta": digito is None, "lineas": []})
        if any(f["abierta"] for f in pagina[:-1]):
            return []
        # What hangs under the last row after a gap (a note with no code, the
        # "TÍTULO:" and total hours footer) is not its name: a name's lines are
        # no more than a line apart.
        if pagina and not pagina[-1]["abierta"]:
            borde = float(pagina[-1]["y"]) + 6
            for y, texto in sorted(lineas):
                if y > borde - 6 and not texto.startswith("@"):
                    if y - borde > 16:
                        lineas = [l for l in lineas if l[0] < y - 1]
                        break
                    borde = y
        # Year headings and name lines, in the order they sit.
        restantes = [l for l in lineas if not l[1].startswith("@")]
        titulos = [(y, int(t[1:])) for y, t in lineas if t.startswith("@")]
        anio_inicial = anio
        for desde_la_linea in (True, False):
            anio = anio_inicial
            posicion = 0
            y_de = [f["y"] for f in pagina]
            bien = True
            for fila in pagina:
                if fila["abierta"]:
                    tomadas = restantes[posicion:]
                    posicion = len(restantes)
                else:
                    # The page's first row may sit at the top of its cell, its
                    # name on the code's own line; or be centred like the rest
                    # (the page where that leaves a row without name is read
                    # the other way).
                    if desde_la_linea and not posicion and restantes and abs(restantes[0][0] - float(codigos[0]["top"])) <= 3:
                        fila["y"] = restantes[0][0]
                    antes = [l for l in restantes[posicion:] if l[0] < fila["y"] - 3]
                    en = [l for l in restantes[posicion + len(antes):] if abs(l[0] - fila["y"]) <= 3]
                    despues = restantes[posicion + len(antes) + len(en):][:len(antes)]
                    if len(en) > 1 or len(despues) < len(antes) or any(l[0] <= fila["y"] + 3 for l in despues):
                        bien = False
                        break
                    tomadas = antes + en + despues
                    # The last row of a page, its name pushed down by the page's end (read the second way).
                    if not desde_la_linea and not tomadas and fila is pagina[-1] and len(restantes[posicion:]) == 1 \
                            and 3 < restantes[posicion][0] - fila["y"] <= 8:
                        tomadas = restantes[posicion:]
                    posicion += len(tomadas)
                    if not tomadas:
                        bien = False
                        break
                fila["lineas"] = [t for _, t in tomadas]
                marca = [a for y, a in titulos if y < (fila["y"] if fila["y"] is not None else float("inf"))]
                if fila["y"] is None:
                    marca = [a for _, a in titulos]
                anio = marca[-1] if marca else anio
                fila["anio"] = anio
            if bien and posicion == len(restantes):
                break
            for fila, y in zip(pagina, y_de):
                fila["y"] = y
        else:
            return []
        filas.extend(pagina)
    materias: list[tuple[str, int]] = []
    for fila in filas:
        nombre = clean_text(" ".join(fila["lineas"]))
        if not nombre or not fila["anio"] or int(fila["codigo"][3]) != fila["anio"]:
            return []
        _agregar(materias, nombre, fila["anio"])
    return desde_el_primero(materias)


def plan_dngu_codigo_pdf(ruta: str) -> list[tuple[str, int]]:
    import pdfplumber

    try:
        with pdfplumber.open(ruta) as pdf:
            paginas = [[{"text": w["text"], "x0": w["x0"], "x1": w["x1"], "top": w["top"]}
                        for w in pagina.extract_words()] for pagina in pdf.pages]
    except Exception:
        return []
    # Words the extraction glued: "31321PRÁCTICAS" (the code to the name's
    # first word), "DIDÁCTICACuatrimestral" (the name to the regimen).
    for palabras in paginas:
        for w in list(palabras):
            partir = re.match(r"^(\d{5})(\D.*)$", w["text"]) or re.match(
                r"^(.+?)(Cuatrimestral|Anual|Bimestral|Trimestral|Semestral)$", w["text"])
            if partir and w["text"] not in {"Cuatrimestral", "Anual"}:
                ancho = (w["x1"] - w["x0"]) / len(w["text"])
                corte = w["x0"] + ancho * len(partir.group(1))
                palabras.append({"text": partir.group(2), "x0": corte, "x1": w["x1"], "top": w["top"]})
                w["text"], w["x1"] = partir.group(1), corte
    return plan_dngu_codigo(paginas)


def plan_fcf_unam(html: str) -> list[tuple[str, int]]:
    """UNaM Forestales: a table whose rows go in pairs, the years' titles
    ("PRIMER AÑO", "SEGUNDO AÑO") over a cell per year, its subjects a list
    ("Física I (A)", "(C) Dibujo Técnico (C)"): the term's mark, "(A)"
    yearly or "(C)" by term, is not the name."""
    tabla = BeautifulSoup(html or "", "html.parser").find("table")
    materias: list[tuple[str, int]] = []
    anios: list[int | None] = []
    for fila in tabla.find_all("tr") if tabla else []:
        celdas = fila.find_all(["td", "th"])
        titulos = [anio_de(_texto(c)) for c in celdas]
        if any(titulos) and not fila.find("li"):
            anios = titulos
            continue
        for anio, celda in zip(anios, celdas):
            for item in celda.find_all("li") if anio else []:
                nombre = re.sub(r"^\((?:A|C)\)\s*|\s*\((?:A|C)\)$", "", _texto(item)).strip(" .")
                # (The introductory module is the entrance course, not a subject.)
                if nombre and not re.match(r"(?i)m[óo]dulo introductorio", nombre):
                    _agregar(materias, nombre, anio)
        anios = []
    return desde_el_primero(sorted(materias, key=lambda m: m[1]))


_CODIGO_FAZ = re.compile(r"^\((\d{3})\)\s*(.+)$")


def plan_faz_unt(html: str) -> list[tuple[str, int]]:
    """UNT Agronomía y Zootecnia (Zootecnista, Veterinaria): a heading per year
    ("Primer Año", "1) Ciclo Básico - Segundo Año") over its subjects, each
    "(812) Fisiología Animal I" by its code; under a subject, a line
    "Correlativas Regulares:" and the line of codes it requires, which are not
    subjects.  The entrance module, the electives and the orientations (one to
    choose) are not the plan's.  A page with several plans (Agronomía: 2003, 2024) is not read."""
    texto = unescape(re.sub(r"<[^>]*>", "\n", html or ""))
    lineas = [clean_text(l).replace("\xa0", " ") for l in texto.split("\n")]
    if len({m.group(1) for l in lineas if (m := re.match(r"(?i)^plan (?:de estudio )?(\d{4})$", l))}) > 1:
        return []
    materias: list[tuple[str, int]] = []
    vistos: set[str] = set()
    anio: int | None = None
    lista_de_correlativas = False
    for linea in lineas:
        if not linea:
            continue
        encabezado = re.match(r"(?i)^(?:\d\)\s*ciclo\s+\w+\s*-\s*)?(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o$", linea)
        if encabezado:
            anio = anio_de(encabezado.group(1) + " año")
            lista_de_correlativas = False
            continue
        if re.match(r"(?i)^\d\)\s*(?:ciclo\b|orientaci)", linea):
            anio = None
            continue
        if re.match(r"(?i)^correlativas?\b.*:$", linea):
            lista_de_correlativas = True
            continue
        if lista_de_correlativas:
            lista_de_correlativas = False
            continue
        m = _CODIGO_FAZ.match(linea)
        if anio and m and m.group(1) not in vistos:
            # A subject and its requirements on one line: the name is up to the next code.
            nombre = re.split(r"\s+\(\d{3}\)|\s+correlativas?\b", m.group(2), flags=re.I)[0]
            vistos.add(m.group(1))
            if not re.match(r"(?i)(optativa|electiva)", nombre):
                _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


def plan_facet_unt(html: str) -> list[tuple[str, int]]:
    """UNT Exactas y Tecnología, the plan page of Ingeniería en Informática: a
    table per term, its first cell "Primer año / Primer Cuatrimestre" over the
    column headings, a row per subject (name, weekly hours, total hours,
    regime...) and a "Total Cuatrimestre" row closing it.  Tables without a
    year in their heading (the extra requirements, the areas) are not read."""
    materias: list[tuple[str, int]] = []
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        filas = tabla.find_all("tr")
        encabezado = _texto(filas[0].find(["td", "th"])) if filas and filas[0].find(["td", "th"]) else ""
        m = re.match(r"(?i)^(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o\b", encabezado)
        if not m:
            continue
        anio = _ORDINALES[m.group(1).lower()]
        for fila in filas[1:]:
            celdas = fila.find_all(["td", "th"])
            nombre = _texto(celdas[0]) if celdas else ""
            if nombre and not re.match(r"(?i)total\b", nombre) and len(celdas) > 1:
                _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


_ANIO_FACET = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6}


def plan_facet_modulos_unt(html: str) -> list[tuple[str, int]]:
    """UNT Exactas y Tecnología, the plan page of Ingeniería Electrónica and
    Computación: one table (year, module, subject, hours, block) where the
    year and the module are cells that span their rows, so a row has the year
    only on the year's first row.  The year is "1°" or a Roman figure; the
    cells before the subject's name are the year and the module, or the module
    alone."""
    materias: list[tuple[str, int]] = []
    anio = None
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            # The name is the first cell that is not a year or a module mark.
            for i, texto in enumerate(celdas):
                if not re.fullmatch(r"(?i)(?:[ivx]{1,4}|\d\s*[°ºo]?)", texto):
                    break
            else:
                continue
            if i >= 2 and re.fullmatch(r"(?i)[ivx]{1,4}|\d\s*[°ºo]?", celdas[0]):
                marca = celdas[0].lower().rstrip("°ºo ")
                anio = _ANIO_FACET.get(marca) or (int(marca) if marca.isdigit() else anio)
            elif i == 0 and anio is None:
                continue
            if anio and texto and not re.fullmatch(r"(?i)(asignatura|m[oó]dulo|a[ñn]o|asignaturas obligatorias)", texto) \
                    and len(celdas) > i + 1:
                _agregar(materias, texto, anio)
    return desde_el_primero(materias)


_ANIO_DISENO = re.compile(r"(?i)^(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o\b(?!\s+de\b)")
_REGIMEN_DISENO = re.compile(r"(?i)^(anual|cuat(?:rim)?\.?|cuatrimestral|1er\.? cuat\.?|2do\.? cuat\.?)$")
_NO_ES_UNIDAD = re.compile(r"(?i)^(unidad curricular|campo de la|total\b|r[ée]gi|formato|carga|m[óo]d\.|ch\b|\d|dise[ñn]o curricular$)")


def plan_diseno_pba(cajas: str) -> list[tuple[str, int]]:
    """A curricular design of the Province of Buenos Aires (``pdftotext
    -bbox-layout``): its "Estructura curricular" a table per year ("Primer
    año"), a row per unit with its name, its term ("Anual", "Cuat."), its
    format and hours. Each cell is a block of text, a name over two lines
    one block ("Educación y transformaciones sociales contemporáneas"). A
    unit is a block of the name's column with a term's block at its height;
    the year, the table's heading above it on the page. The page's prose
    has no term beside it."""
    materias: list[tuple[str, int]] = []
    anio, crudo = None, ""
    for pagina in re.findall(r"<page\b.*?</page>", cajas or "", re.S):
        bloques = []
        for x0, y0, x1, y1, contenido in re.findall(
                r'<block xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</block>', pagina, re.S):
            texto = clean_text(" ".join(re.findall(r">([^<]+)</word>", contenido)))
            texto = re.sub(r"(\w)- (\w)", r"\1\2", texto)
            bloques.append((float(x0), float(y0), float(x1), float(y1), texto))
        titulos = sorted((y0, _ANIO_DISENO.match(t)) for x0, y0, x1, y1, t in bloques if _ANIO_DISENO.match(t))
        regimenes = [(x0, y0, y1) for x0, y0, x1, y1, t in bloques if _REGIMEN_DISENO.match(t)]
        if not titulos and anio is None:
            continue
        for x0, y0, x1, y1, texto in sorted(bloques, key=lambda b: b[1]):
            previos = [m for y, m in titulos if y < y0]
            if previos:
                anio = _ORDINALES_UHIBA[previos[-1].group(1).lower()]
            if not anio or _NO_ES_UNIDAD.match(texto) or _ANIO_DISENO.match(texto) or _REGIMEN_DISENO.match(texto):
                continue
            # A term's block to its right, at its height: a row of the table.
            if any(rx > x1 and ry0 <= y1 + 4 and ry1 >= y0 - 4 and rx - x1 < 200 for rx, ry0, ry1 in regimenes):
                # A name's end in a block of its own ("Física experi-" / "mental 1",
                # "(UCO)") goes on from the one above it.
                if (texto[:1].islower() or texto.startswith("(")) and materias and materias[-1][1] == anio:
                    # (A word cut at the page's foot, "experi-" / "mental 1", is one word.)
                    junta = "" if crudo.endswith("-") else " "
                    materias[-1] = (f"{materias[-1][0]}{junta}{texto}", anio)
                else:
                    antes = len(materias)
                    _agregar(materias, texto, anio)
                    # A table's cell may name a unit at length ("Historia Latinoamericana I:
                    # de la crisis del orden colonial a la conformación de los Estados
                    # nacionales"): the row it sits in says it is one.
                    if len(materias) == antes and 14 < len(texto.split()) <= 25:
                        materias.append((texto, anio))
                crudo = texto
    # The institution's elective space, written in full or by its initials, is one.
    if any(m.startswith("Espacio de Opción Institucional") for m, _ in materias):
        materias = [m for m in materias if m[0] != "EOI"]
    return desde_el_primero(sorted(materias, key=lambda m: m[1]))


plan_diseno_pba.cajas = True


def plan_ude(texto_con_columnas: str) -> list[tuple[str, int]]:
    """Universidad del Este's plans (``pdftotext -layout``, one page): two
    columns, "1· CUATRIMESTRE" and "2· CUATRIMESTRE", and the year a number
    at the left margin ("1"), alone or on its first row. A row is cut where
    the second column starts; a name that goes on below, in lower case
    ("Comunicación en Lengua Inglesa" / "para Turismo I"), is one; "-" is an
    empty cell. The plan ends at the entry requirement ("REQUISITO") or at
    the degrees ("Título de Grado")."""
    columna = None
    filas: list[list] = []
    ultima: dict[int, list] = {}
    anio = None
    for linea in texto_con_columnas.splitlines():
        if columna is None:
            encabezado = re.search(r"2\s*[·°º.]\s*CUATRIMESTRE", linea)
            if encabezado and re.search(r"1\s*[·°º.]\s*CUATRIMESTRE", linea):
                columna = encabezado.start()
            continue
        # (The entry requirement box ("REQUISITO") comes before the title.)
        if re.match(r"(?i)\s*(t[íi]tulo|requisito\b)", linea):
            break
        numero = re.match(r"^\s*(\d)(?=\s{2,}|\s*$)", linea)
        if numero:
            anio, ultima = int(numero.group(1)), {}
            linea = " " * numero.end() + linea[numero.end():]
        if not anio or not linea.strip():
            continue
        for lado, parte in enumerate((linea[:columna], linea[columna:])):
            parte = clean_text(parte)
            if not parte or parte in "-–":
                continue
            if parte[:1].islower() and lado in ultima:
                ultima[lado][0] += " " + parte
            else:
                ultima[lado] = [parte, anio]
                filas.append(ultima[lado])
    materias: list[tuple[str, int]] = []
    for nombre, anio_de_la_fila in filas:
        _agregar(materias, nombre, anio_de_la_fila)
    # An adjective alone ("Turísticos", "Educativas") is the end of a name
    # wrapped in capitals ("Formulación y Evaluación de Proyectos" /
    # "Turísticos"): the rows cannot be told apart, so no plan.
    if any(re.fullmatch(r"(?i)\w+(?:ístic|ativ|iv|ic)[oa]s", n) and n.lower() != "estadísticas"
           for n, _ in materias):
        return []
    return desde_el_primero(materias)


_ANIO_UNPILAR = re.compile(r"(?i)^\s*(\d)\s*(?:er|do|ro|to|°|º)\s*año\b")
_MATERIA_UNPILAR = re.compile(r"^\s*\d{1,2}\s+(\S.*?)\s{2,}\d+\b")


def plan_unpilar(texto_con_columnas: str) -> list[tuple[str, int]]:
    """UNPilar's plans (``pdftotext -layout``): a heading per term ("1er Año
    | Primer cuatrimestre"), a numbered row per subject with its hours and
    credits ("1  Introducción al laboratorio.  48  7"). A long name starts
    on the line above, in the name's column ("Taller de formulación y
    desarrollo de" over "23  proyectos sociocomunitarios.")."""
    materias: list[tuple[str, int]] = []
    anio, anterior = None, ""
    for linea in texto_con_columnas.splitlines():
        encabezado = _ANIO_UNPILAR.match(linea)
        if encabezado:
            anio, anterior = int(encabezado.group(1)), ""
            continue
        materia = _MATERIA_UNPILAR.match(linea)
        if anio and materia:
            nombre = materia.group(1)
            if nombre[:1].islower() and re.match(r"^\s{0,12}[A-ZÁÉÍÓÚÑa-záéíóúñ]", anterior) \
                    and not re.search(r"\d", anterior):
                nombre = f"{anterior.strip()} {nombre}"
            _agregar(materias, nombre, anio)
        if linea.strip():
            anterior = linea
    return desde_el_primero(materias)


_ANIO_IUCBC = re.compile(r"^\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+AÑO\s*$")
_MATERIA_IUCBC = re.compile(r"^(\S.*?)\s{2,}[A-Z/]{2,8}\s+\d+\s*hs\b")
# Enfermería's: area, number, name ("AP   1   Enfermería Comunitaria I").
_MATERIA_IUCBC_NUMERADA = re.compile(r"^\s*[A-Z]{2,4}\s+\d{1,2}\s+(\S.*?)\s*$")


_FILA_UNAHUR = re.compile(r"^\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+A[ÑN]O\s+(.*?)\s+(Cuatrimestral|Anual|Bimestral|Semestral)\b")
_NUMEROS_AL_FINAL = re.compile(r"(\s+[\d.,]+)+\s*$")


def plan_unahur(texto_con_columnas: str) -> list[tuple[str, int]]:
    """UNAHUR's plan PDFs (``pdftotext -layout``): a table whose rows read
    "PRIMER AÑO  Química  Cuatrimestral  4 64 86 150 6". A name too long for
    its cell wraps around the row: the row has the year and the régimen but
    no name, and the name is the line above joined to the line below (less
    the hours that line carries)."""
    lineas = texto_con_columnas.splitlines()
    materias: list[tuple[str, int]] = []
    for i, linea in enumerate(lineas):
        fila = _FILA_UNAHUR.match(linea)
        if not fila:
            continue
        anio = _ORDINALES[fila.group(1).lower()]
        nombre = fila.group(2).strip()
        if not nombre:
            arriba = lineas[i - 1].strip() if i else ""
            abajo = _NUMEROS_AL_FINAL.sub("", lineas[i + 1]).strip() if i + 1 < len(lineas) else ""
            nombre = f"{arriba} {abajo}".strip()
        _agregar(materias, nombre, anio)
    return desde_el_primero(materias) or _plan_unahur_por_area(lineas)


_ANIO_SOLO_UNAHUR = re.compile(r"^\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+A[ÑN]O\s*$")
_AREA_UNAHUR = re.compile(r"\s(C[A-Z]{1,3})\s+[ACB]\s+\d")


def _plan_unahur_por_area(lineas: list[str]) -> list[tuple[str, int]]:
    """UNAHUR's other layout (its licenciaturas): "PRIMER AÑO" alone over
    rows "3   Biología   CFE   C   4   64 ...": the number, the name, the
    subject's field (CFB, CFE, CIC...) and its régimen. A wrapped name runs
    from the line above to the one below, which carries the row's number."""
    materias: list[tuple[str, int]] = []
    anio = None
    for i, linea in enumerate(lineas):
        encabezado = _ANIO_SOLO_UNAHUR.match(linea)
        if encabezado:
            nuevo = _ORDINALES[encabezado.group(1).lower()]
            # The first year again: another plan's table (the intermediate
            # degree's), not this one's.
            if materias and nuevo <= max(a for _, a in materias):
                break
            anio = nuevo
            continue
        area = _AREA_UNAHUR.search(linea)
        if not anio or not area:
            continue
        nombre = re.sub(r"^\s*\d{1,3}\s+", "", linea[:area.start()]).strip()
        if not nombre:
            arriba = lineas[i - 1].strip() if i else ""
            abajo = re.sub(r"^\s*\d{1,3}\s+", "", lineas[i + 1]).strip() if i + 1 < len(lineas) else ""
            nombre = f"{arriba} {abajo}".strip()
        _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


def plan_iucbc(texto_con_columnas: str) -> list[tuple[str, int]]:
    """IUCBC's plans (``pdftotext -layout``): a heading per year ("PRIMER
    AÑO"), then a row per subject with its area and hours ("Química General
    I   AFB   80 hs"), or its area and number ("AP  1  Enfermería
    Comunitaria I")."""
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in texto_con_columnas.splitlines():
        encabezado = _ANIO_IUCBC.match(linea)
        if encabezado:
            anio = _ORDINALES_UHIBA[encabezado.group(1).lower()]
            continue
        materia = _MATERIA_IUCBC.match(linea) or _MATERIA_IUCBC_NUMERADA.match(linea)
        if anio and materia:
            _agregar(materias, materia.group(1), anio)
    return desde_el_primero(materias)


_ANIO_IUPA = re.compile(r"^\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+A[ÑN]O\s*$")
# "01   Educación Musical I   2   64   X", " 7   Trabajo corporal complementario I 2   64":
# the code, the name up to the hours.
_FILA_IUPA = re.compile(r"^\s*(\d{1,2})\s+(.*)$")
_HORAS_IUPA = re.compile(r"\d+(?:,\d)?\s+\d+\b")
# An orientation's own subject ("01-1", "02-2") and the "o" between two of them.
_ORIENTACION_IUPA = re.compile(r"^\s*(\d{2}-\d|[oO])\s")
# A piece of name that is not done: it ends on a joining word or an open mark.
_SIN_TERMINAR_IUPA = re.compile(r"(?i)(\b(de|del|y|e|en|la|las|los|el|por|con|para|a|al|o)|[:(-])$")
# (Past the name, the columns: hours, terms, prerequisites, "o 08-2" among them.)
_RESTO_IUPA = re.compile(r"^\s{4,}([A-Za-zÁÉÍÓÚÑáéíóúñ(][^\d●]*?)\s*(?:\s{2,}(?:[●Xx\d]|o\s+\d).*)?$")


def plan_iupa(texto_con_columnas: str) -> list[tuple[str, int]]:
    """IUPA's plans (``pdftotext -layout``): "PRIMER AÑO" alone over rows
    "01   Educación Musical I   2   64   X   06": the code, the name, its
    hours, its term and its prerequisites. An orientation's own subjects
    ("01-1 Canto I (sólo orientación en Canto)") are not the plan every
    student takes, and the free hours are not a subject."""
    def anio_de(linea: str) -> int | None:
        encabezado = _ANIO_IUPA.match(linea)
        return _ORDINALES[encabezado.group(1).lower()] if encabezado else None

    # The name runs up to the hours (a justified name has wide gaps:
    # "Taller     Educación    mediada       por").
    return _filas_con_codigo(texto_con_columnas, anio_de, re.compile(r"\s+(?=\d+(?:,\d)?\s+\d+\b)|\s{2,}(?=[●Xx\d])"),
                             _HORAS_IUPA, _RESTO_IUPA)


_ANIO_CON_NUMERO = re.compile(r"^\s*(\d)\s*[º°]\s*[Aa][ñn]o\s*$")
_REGIMEN_DE_FILA = r"(?:Anual|Cuatrimestral|Semestral)\b"
_PIEZA_CON_REGIMEN_DE_FILA = re.compile(r"^\s{4,}([A-Za-zÁÉÍÓÚÑáéíóúñ(][^\d●]*?)\s*(?:\s{2,}(?:" + _REGIMEN_DE_FILA + r"|\d).*)?$")


def plan_estructura_con_regimen(texto_con_columnas: str) -> list[tuple[str, int]]:
    """A design's structure as rows "9   Práctica Docente I ...   Anual
    Taller   5 horas" under "1º Año" (Corrientes' Primaria): the unit's
    number, its name up to its régimen, its format and hours. The
    institution's own slot ("Propuesta variable o complementaria 1") is not
    a unit of the plan."""
    def anio_de(linea: str) -> int | None:
        encabezado = _ANIO_CON_NUMERO.match(linea)
        return int(encabezado.group(1)) if encabezado else None

    materias = _filas_con_codigo(texto_con_columnas, anio_de, re.compile(r"\s{2,}(?=" + _REGIMEN_DE_FILA + ")"),
                                 re.compile(_REGIMEN_DE_FILA), _PIEZA_CON_REGIMEN_DE_FILA, sangria=30)
    return desde_el_primero([(n, a) for n, a in materias if not re.match(r"(?i)propuesta variable", n)])


def _filas_con_codigo(texto_con_columnas: str, anio_de: Any, corte: re.Pattern, datos: re.Pattern,
                      pieza_re: re.Pattern, sangria: int = 1000) -> list[tuple[str, int]]:
    """Rows of a plan numbered under each year's heading, the name before
    the row's other columns (``corte`` ends it; ``datos`` is what a row
    without a name starts with). A name too long for its cell wraps: it
    goes on in the line below when it is not done (it ends on "de", "y", an
    open bracket, or the row's other columns went to a line of their own),
    or it starts in the line above when the row's own part is none or
    starts in lower case ("Taller integrado de procedimientos y" over
    "05   técnicas del lenguaje visual I"). A loose piece further right than
    ``sangria`` is another column's, not a name's."""
    filas: list[dict] = []
    anio = None
    ultima = -2  # the line the last row's name was last seen on
    pendiente: tuple[int, str] | None = None  # a loose piece of name, and its line
    for i, linea in enumerate(texto_con_columnas.splitlines()):
        nuevo = anio_de(linea)
        if nuevo:
            anio, pendiente = nuevo, None
            continue
        if not anio:
            continue
        fila = _FILA_IUPA.match(linea)
        if re.fullmatch(r"\s*\d+(?:,\d)?\s+\d+[\s\d,●Xx]*", linea) and filas and ultima == i - 1:
            ultima = i  # the row's hours on a line of their own: its name may go on below
            continue
        if fila and not _ORIENTACION_IUPA.match(linea):
            resto = fila.group(2).strip()
            propio = " ".join(corte.split(resto)[0].split())
            if not re.match(r"[A-Za-zÁÉÍÓÚÑáéíóúñ(]", propio) or datos.match(propio):
                if not datos.match(resto):
                    continue  # a page's number
                propio = ""
            partes = [propio]
            arriba = bool(pendiente and pendiente[0] == i - 1 and (
                not propio or propio[0].islower() or _SIN_TERMINAR_IUPA.search(pendiente[1])))
            if arriba:
                partes.insert(0, pendiente[1])
            # A name begun above the row is likely to end below it, too.
            filas.append({"partes": partes, "anio": anio, "abierta": not propio or arriba or not datos.search(resto)})
            ultima, pendiente = i, None
            continue
        if re.fullmatch(r"[\s\d,●Xx]*", linea):
            # The row's hours on a line of their own: its name may go on below.
            if filas and ultima == i - 1 and linea.strip():
                ultima = i
            continue
        pieza = pieza_re.match(linea)
        if (not pieza or pieza.start(1) > sangria or _ORIENTACION_IUPA.match(linea)
                or re.match(r"(?i)\s*total\b", linea)):
            pendiente = None
            continue
        texto = " ".join(pieza.group(1).split())
        if filas and ultima == i - 1:
            previo = " ".join(p for p in filas[-1]["partes"] if p)
            if (filas[-1]["abierta"] or texto[0].islower() or texto[0] == "("
                    or previo.count("(") > previo.count(")")
                    or _SIN_TERMINAR_IUPA.search(previo)):
                if re.fullmatch(r"[a-zá-ú]{1,2}", texto):
                    # A word's last letter on the next line ("Tecnología" / "s").
                    filas[-1]["partes"][-1] += texto
                else:
                    filas[-1]["partes"].append(texto)
                filas[-1]["abierta"] = False
                ultima = i
                continue
        pendiente = (i, texto)
    materias: list[tuple[str, int]] = []
    for fila in filas:
        nombre = " ".join(p for p in fila["partes"] if p)
        # "Tecnología s": a word's last letter set apart in the source.
        nombre = re.sub(r"(\w{4,}) ([a-zá-ú])$", r"\1\2", nombre)
        # A footnote's mark: "Instrumento Aplicado B II   (a)", "Folklore *".
        nombre = re.sub(r"\s*(?:\([a-z]\)|\*+)$", "", nombre)
        if nombre and not re.match(r"(?i)horas de asignaci[óo]n libre", nombre):
            _agregar(materias, nombre, fila["anio"])
    return desde_el_primero(materias)


_ANIO_DE_TABLA_PDF = re.compile(r"(?i)^\s*(primer|segundo|tercer|cuarto|quinto|sexto)\s+año\b")
_COLUMNA_DE_UNIDADES = re.compile(r"(?i)^(unidad(es)?|espacios?)\s+curricular(es)?$|^asignaturas?$")


def plan_tablas_pdf_por_anio(ruta: str) -> list[tuple[str, int]]:
    """A design laid out as a table per year (``pdfplumber``), the year in
    its first row ("PRIMER AÑO (1056 horas cátedras – 704 horas reloj)") and
    a column of its units ("UNIDADES CURRICULARES"; Santiago del Estero's
    Primaria, Catamarca's "Unidad Curricular"). The institution's own slots
    ("1 espacio cuatrimestral") are not a unit of the plan. A first year whose
    heading is outside its table (Catamarca's Inicial) is the table of units
    just before the second year's, and only when no table says the first."""
    import pdfplumber

    tablas: list[tuple[int | None, tuple[int, int], list[list[str]]]] = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                filas = [[" ".join((c or "").split()) for c in fila] for fila in tabla]
                anio = next((_ORDINALES[m.group(1).lower()] for fila in filas[:1] for c in fila
                             if (m := _ANIO_DE_TABLA_PDF.match(c))), None)
                columna = next(((i, j) for i, fila in enumerate(filas[:4]) for j, c in enumerate(fila)
                                if _COLUMNA_DE_UNIDADES.match(c)), None)
                if columna:
                    tablas.append((anio, columna, filas))
    if not any(anio == 1 for anio, _, _ in tablas):
        for n in range(1, len(tablas)):
            anterior = tablas[n - 1]
            if tablas[n][0] == 2 and anterior[0] is None:
                tablas[n - 1] = (1, anterior[1], anterior[2])
                break
    materias: list[tuple[str, int]] = []
    for anio, columna, filas in tablas:
        if not anio:
            continue
        for fila in filas[columna[0] + 1:]:
            nombre = fila[columna[1]] if columna[1] < len(fila) else ""
            if nombre and not re.match(r"(?i)^\d+\s+espacios?\b", nombre):
                _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


plan_tablas_pdf_por_anio.ruta = True  # type: ignore[attr-defined]


_ANIO_UHIBA = re.compile(r"(?i)^\s+(primer|segundo|tercer|cuarto|quinto|sexto)\s+año\s*$")


def plan_uhiba(texto_con_columnas: str) -> list[tuple[str, int]]:
    """The Hospital Italiano's plans (``pdftotext -layout``): a heading per
    year ("Primer año"), then a record per subject: a yearly one on one
    line ("Biofísica  Anual  128 ..."), a term's from the line that names
    the term ("Primer", "Segundo") to the one that ends it ("cuatrimestre"),
    its hours on any of them. The name is the text at the left margin of
    the record's lines ("Módulo Integrador" / "Fisicomatemático"). A year's
    totals are not a subject."""

    def margen(linea: str) -> str:
        # (A wrapped name's first line may start a space in: " Módulo Integrador".)
        texto = re.split(r"\s{2,}", linea.strip())[0] if re.match(r"\s{0,3}\S", linea) else ""
        return "" if re.fullmatch(r"(?i)anual|primer|segundo|cuatrimestral|cuatrimestre|[\d-]+", texto) else texto

    materias: list[tuple[str, int]] = []
    anio, registro = None, []

    def cerrar() -> None:
        nombre = clean_text(" ".join(filter(None, (margen(l) for l in registro))))
        if anio and nombre and not re.search(r"\d", nombre):
            _agregar(materias, nombre, anio)
        registro.clear()

    for linea in texto_con_columnas.splitlines():
        if not linea.strip():
            continue
        encabezado = _ANIO_UHIBA.match(linea)
        if encabezado or re.match(r"(?i)\s*totales\b", linea):
            registro.clear()
            anio = _ORDINALES_UHIBA[encabezado.group(1).lower()] if encabezado else anio
            continue
        if not anio:
            continue
        # A yearly subject ends on its line, its name maybe begun on the one before.
        if re.search(r"(?i)\S\s{2,}(anual|cuatrimestral)\s{2,}\d", linea):
            registro.append(linea)
            cerrar()
            continue
        registro.append(linea)
        if re.search(r"(?i)\bcuatrimestre\b", linea):
            cerrar()
    return desde_el_primero(materias)


_ORDINALES_UHIBA = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5, "sexto": 6}


_SIU_MATERIA = re.compile(r"^\s*(\d{1,2}) - [A-Za-zÁÉÍÓÚáéíóú ]+?\s{2,}\d{3,6} (.+?)(?:\s{2,}\d+)?\s{2,}[SN]\s")
_SIU_ORIENTACION = re.compile(r"^\s*Orientaci[óo]n \d+\s+(.+?)\s*$")


def plan_siu_guarani(texto_con_columnas: str) -> list[tuple[str, int]]:
    """The plan report SIU Guaraní prints ("Plan de Estudios", ``pdftotext
    -layout``): a row per subject, "1 - Primer Cuatrimestre  15802
    Arqueología General  6  S  0  Normal", its name wrapped onto the next
    line when long; the rows under it ("Para Cursarla debe tener ...") are
    its prerequisites. A plan with orientations lists each one after the
    common trunk ("Orientación 001  Teoría y Metodología ..."), repeating
    the subjects all share: the plan is the trunk and what every
    orientation has; an orientation's own subjects are a choice."""
    # The plan of one orientation of the career ("Carrera: 073 Tecnicatura
    # Superior en Interpretación Musical Orientación: Arpa") is not the
    # career's.
    if re.search(r"(?im)^\s*Carrera:.*\bOrientaci[óo]n:", texto_con_columnas):
        return []
    tronco: list[tuple[str, int]] = []
    orientaciones: dict[str, list[tuple[str, int]]] = {}
    actual: list[tuple[str, int]] = tronco
    ultima = None
    for linea in texto_con_columnas.splitlines():
        orientacion = _SIU_ORIENTACION.match(linea)
        if orientacion:
            actual = orientaciones.setdefault(orientacion.group(1), [])
            ultima = None
            continue
        materia = _SIU_MATERIA.match(linea)
        if materia:
            actual.append((clean_text(materia.group(2)), int(materia.group(1))))
            ultima = len(actual) - 1
            continue
        # A name wrapped onto the next line: text alone, under the name.
        if (ultima is not None and re.match(r"^\s{30,}[A-Za-zÁÉÍÓÚáéíóú]", linea)
                and not re.search(r"\d{3,6}|Para (Cursarla|Aprobarla)|Plan de Estudios", linea)):
            nombre, anio = actual[ultima]
            actual[ultima] = (f"{nombre} {clean_text(linea)}", anio)
        if linea.strip():
            ultima = None if not re.match(r"^\s{30,}", linea) else ultima
    comunes = None
    for materias in orientaciones.values():
        nombres = {m for m, _ in materias}
        comunes = nombres if comunes is None else comunes & nombres
    plan: list[tuple[str, int]] = []
    for nombre, anio in tronco + [m for materias in orientaciones.values() for m in materias
                                   if m[0] in (comunes or set())]:
        # A requirement is not a subject ("Requisito: Idioma Moderno",
        # "Prueba de Suficiencia de Inglés").
        if not re.match(r"(?i)requisito\b|prueba de suficiencia\b", nombre):
            _agregar(plan, nombre, anio)
    return desde_el_primero(sorted(plan, key=lambda m: m[1]))


_CUATRIMESTRE_ROMANO = {r: i for i, r in enumerate(
    ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"), start=1)}


def _plan_unlu(html: str) -> list[tuple[str, int]]:
    """UNLu: tables headed "Cuat" ("Cuat.", "Cuat. (1)"), a row per subject:
    its term in roman numerals on the first row of the term ("III", spanning
    the rows under it), its five-digit code, and its name in the cell after
    the code. The year is the term's pair (terms I and II, the first). A row
    with no term ("-": the introductory workshop, the language and computing
    requirements) is not in a year, and footnote marks ("(2)", "(a)") and a
    yearly subject's second term ("(Anual)", "(Continuación)") are not
    names."""
    materias: list[tuple[str, int]] = []
    # A second table that counts its terms from I again is the cycle after
    # the intermediate degree (Administración: 8 terms, then "I", "II"): its
    # terms follow the first table's.
    hasta, desde = 0, 0
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        filas = tabla.find_all("tr")
        encabezado = [_texto(c) for c in filas[0].find_all(["td", "th"])] if filas else []
        if not encabezado or not encabezado[0].startswith("Cuat"):
            continue
        cuatrimestre, primero = None, True
        for fila in filas[1:]:
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            codigo = next((i for i, c in enumerate(celdas) if re.match(r"\d{5}\b", c)), None)
            if codigo is None or codigo + 1 >= len(celdas):
                continue
            if codigo == 1:
                cuatrimestre = _CUATRIMESTRE_ROMANO.get(celdas[0])
                if cuatrimestre and primero:
                    desde, primero = (hasta if cuatrimestre <= hasta else 0), False
                if cuatrimestre:
                    cuatrimestre += desde
                    hasta = max(hasta, cuatrimestre)
            nombre = re.sub(r"(?i)\s*\(anual\)", "", celdas[codigo + 1])
            nombre = re.sub(r"(?i)(\s*-\s*continuaci[óo]n|\s*\((\d{1,2}|[a-z]|continuaci[óo]n)\))+$", "", nombre)
            if cuatrimestre and nombre and nombre.lower() not in {m.lower() for m, _ in materias}:
                _agregar(materias, nombre, (cuatrimestre + 1) // 2)
    return materias


def _anios_declarados_unlu(html: str) -> float | None:
    """The years the page's first table states ("5 años", "5 1/2 años"),
    when it states them in years."""
    tabla = BeautifulSoup(html or "", "html.parser").find("table")
    filas = tabla.find_all("tr") if tabla else []
    if len(filas) < 2:
        return None
    encabezado = [_texto(c) for c in filas[0].find_all(["td", "th"])]
    celdas = [_texto(c) for c in filas[1].find_all(["td", "th"])]
    if "Duración" not in encabezado or len(celdas) != len(encabezado):
        return None
    anios = re.fullmatch(r"(?i)(\d+)(\s+1/2)?\s+años", celdas[encabezado.index("Duración")])
    return int(anios.group(1)) + (0.5 if anios.group(2) else 0) if anios else None


def plan_ucongreso(html: str) -> list[tuple[str, int]]:
    """Universidad de Congreso, in its first set of tabs (the second is its
    campuses) a ``p.materia`` per subject, each followed by the campuses
    that teach it (links in a hidden span, not subjects). Two layouts: a tab
    per year ("1º AÑO"), or tabs of plans ("Plan", "Plan 2018"), the first
    the one in force, where "Primer Año" heads each year's lines."""
    tabs = BeautifulSoup(html or "", "html.parser").select_one(".careers-tabs")
    if not tabs:
        return []
    # A year by orientation ("4º AÑO - Instituciones", Ciencias de la
    # Educación): several plans, none read.
    if any(re.match(r"(?i)\s*\d\s*[º°]\s*año\s*-", _texto(e)) for e in tabs.select(".tab-labels .tab-label")):
        return []
    etiquetas = {e.get("data-tabs-number"): anio_de(_texto(e)) for e in tabs.select(".tab-labels .tab-label")}
    materias: list[tuple[str, int]] = []
    for contenido in tabs.select(".tab-contents > .tab-content"):
        anio = etiquetas.get(contenido.get("data-tabs-number"))
        por_anio = bool(anio)
        for linea in contenido.select(".materias > p.materia"):
            # "Administración I (*)": promoted; "(*) Régimen promocional: 12
            # espacios curriculares" and "1º SEMESTRE" are notes and headings.
            texto = re.sub(r"\s*\(\*\)$", "", _texto(linea).lstrip("+- ").strip())
            if not por_anio and anio_de(texto):
                anio = anio_de(texto)
            elif anio and not re.match(r"(?i)\(\*\)|\d\s*[°º]?\s*semestre$", texto):
                _agregar(materias, texto, anio)
        # Of tabs of plans, only the first: the one in force.
        if not por_anio:
            break
    return desde_el_primero(materias)


def plan_fbqf_unt(html: str) -> list[tuple[str, int]]:
    """UNT Bioquímica, Química y Farmacia (fbqfuntedu.ar): under "#plan", a
    tab per year titled "1er año" (``data-title-tab-id``), its pane (the same
    ``data-tab-id``, not the year: Química's run 1, 2, 3, 4, 6) holding a
    table per term: "Asignatura", "Regimen", "Correlativas"."""
    plan = BeautifulSoup(html or "", "html.parser").find(id="plan")
    if not plan:
        return []
    anio_de_la_pestana = {t["data-title-tab-id"]: anio_de(t.get_text("", strip=True))
                          for t in plan.find_all(attrs={"data-title-tab-id": True})}
    materias: list[tuple[str, int]] = []
    for tabla in plan.find_all("table"):
        panel = tabla.find_parent(attrs={"data-tab-id": True})
        anio = anio_de_la_pestana.get(panel["data-tab-id"]) if panel else None
        if not anio:
            continue
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            # "Demostrar conocimiento de Inglés Técnico": a requirement.
            if celdas and celdas[0] and not re.match(r"(?i)asignatura$|demostrar\b", celdas[0]):
                _agregar(materias, celdas[0], anio)
    return desde_el_primero(materias)


def plan_unlu(html: str) -> list[tuple[str, int]]:
    # A plan whose years are not the ones the page states is part of one
    # (Biológicas: 5 1/2 years stated, four read).
    materias = desde_el_primero(_plan_unlu(html))
    declarados = _anios_declarados_unlu(html)
    ultimo = max((anio for _, anio in materias), default=0)
    if declarados and not (int(declarados) <= ultimo <= math.ceil(declarados)):
        return []
    return materias


def _plan_unnoba(html: str) -> list[tuple[str, int]]:
    """UNNOBA's plans (planesdeestudio.unnoba.edu.ar): a heading per year
    ("1º Año") and a button per subject, its code in brackets ("Elementos de
    Matemática (01374)"). An elective's options, listed in a dialog under
    "Posibles:", are not the plan: the elective's own slot is."""
    materias: list[tuple[str, int]] = []
    anio = None
    for elemento in BeautifulSoup(html or "", "html.parser").find_all(["h2", "button"]):
        if elemento.find_parent("dialog") or elemento.find_parent("ul"):
            continue
        if elemento.name == "h2":
            numero = re.fullmatch(r"(\d)\s*º\s*Año", _texto(elemento))
            anio = int(numero.group(1)) if numero else None
            continue
        nombre = elemento.find("p")
        if anio and nombre and "subject" in (elemento.get("class") or []):
            _agregar(materias, re.sub(r"\s*\([A-Z]{0,2}\d{3,5}\)$", "", _texto(nombre)), anio)
    return materias


def plan_unnoba(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_unnoba(html))


def _plan_untdf(html: str) -> list[tuple[str, int]]:
    """UNTDF: the plan's table, a section row per year ("Año 1") and a row
    per subject under it. A section that is not a year (electives) is not
    the plan."""
    materias: list[tuple[str, int]] = []
    tabla = BeautifulSoup(html or "", "html.parser").select_one("table.untdf-study-plan__table")
    anio = None
    for fila in tabla.select("tr") if tabla else []:
        if "untdf-study-plan__section-row" in (fila.get("class") or []):
            numero = re.fullmatch(r"(?i)año\s+(\d)", _texto(fila))
            anio = int(numero.group(1)) if numero else None
            continue
        nombre = fila.select_one(".untdf-study-plan__subject")
        if anio and nombre:
            _agregar(materias, _texto(nombre), anio)
    return materias


def plan_untdf(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_untdf(html))


_REGIMEN = re.compile(r"(?i)^(i{1,2}|a|anual|\d\s*°?\s*c(uat)?\.?)$")


def _plan_natura_unsa(html: str) -> list[tuple[str, int]]:
    """UNSa, Ciencias Naturales: a table per plan, a row per year ("Primer
    Año", alone or before the year's first subject) and a row per subject:
    number, name, its chair's contact (✉) and the term (I, II, A). A table
    with no year (the electives') is not the plan."""
    materias: list[tuple[str, int]] = []
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        anio = None
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            dicho = next((anio_de(c) for c in celdas if re.fullmatch(r"(?i)\w+\s+año", c) and anio_de(c)), None)
            if dicho:
                anio = dicho
                celdas = celdas[[i for i, c in enumerate(celdas) if anio_de(c) == dicho][0] + 1:]
            if len(celdas) == 1 and re.match(r"(?i)optativ|electiv", celdas[0]):
                anio = None
            celdas = [c for c in celdas if not c.startswith("✉")]
            if anio and len(celdas) >= 2 and _REGIMEN.match(celdas[-1]):
                _agregar(materias, celdas[-2], anio)
    return materias


def plan_natura_unsa(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_natura_unsa(html))


def _plan_eco_unsa(html: str) -> list[tuple[str, int]]:
    """UNSa, Económicas: the plan's table, a row per year ("Primer Año") and
    per term, and a row per subject: its number, its kind (T, TP, P) and its
    name with the campuses giving it ("Contabilidad I - Sede Central - Sede
    Norte"). A parallel chair (no number) is not another subject."""
    materias: list[tuple[str, int]] = []
    tabla = BeautifulSoup(html or "", "html.parser").find("table")
    anio = None
    for fila in tabla.find_all("tr") if tabla else []:
        celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
        if len(celdas) < 3:
            continue
        if not celdas[0] and re.fullmatch(r"(?i)\w+\s+año", celdas[2]):
            anio = anio_de(celdas[2])
        elif anio and re.fullmatch(r"\d{1,4}", celdas[0]) and not re.search(r"(?i)optativ|electiv", celdas[2]):
            _agregar(materias, re.sub(r"(?i)\s*-\s*sede\b.*$", "", celdas[2]), anio)
    return materias


def plan_eco_unsa(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_eco_unsa(html))


def _plan_ing_unsa(html: str) -> list[tuple[str, int]]:
    """UNSa, Ingeniería: a row per year ("PRIMER AÑO") and a row per
    subject (code, term, name, area...). Another heading ("REQUISITOS
    CURRICULARES", "ELECTIVAS") ends the plan, and an elective's slot
    ("Electiva") is not a subject."""
    materias: list[tuple[str, int]] = []
    anio = None
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            if len(celdas) == 1:
                anio = anio_de(celdas[0]) if re.fullmatch(r"(?i)\w+\s+año", celdas[0]) else None
            elif anio and len(celdas) >= 3 and re.fullmatch(r"\d{1,3}", celdas[0]) \
                    and not re.match(r"(?i)electiva|optativa", celdas[2]):
                _agregar(materias, celdas[2], anio)
    return materias


def plan_ing_unsa(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_ing_unsa(html))


def _plan_filas_numeradas(html: str) -> list[tuple[str, int]]:
    """UNCA, Humanidades: a table with a row per year ("Primer año") and a
    row per subject, numbered in its first cell ("1. Introducción a la
    Filosofía") beside its programme. Another heading ends the year."""
    materias: list[tuple[str, int]] = []
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        anio = None
        for fila in tabla.find_all("tr"):
            celdas = [c for c in (_texto(c) for c in fila.find_all(["td", "th"])) if c]
            if len(celdas) == 1 and not re.match(r"\d+\s*[.)-]", celdas[0]):
                anio = anio_de(celdas[0]) if re.fullmatch(r"(?i)\w+\s+año", celdas[0]) else None
                continue
            numerada = re.match(r"\d{1,3}\s*[.)-]\s*(\S.*)", celdas[0]) if celdas else None
            if anio and numerada:
                _agregar(materias, numerada.group(1), anio)
    return materias


def plan_filas_numeradas(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_filas_numeradas(html))


def _plan_cr_year(html: str) -> list[tuple[str, int]]:
    """UNLZ, Derecho: a fold per year ("Primer año"), a line per subject in
    it: its number, its name and its hours ("<b>1.</b> Introducción al
    Derecho <span>· 48 hs</span>")."""
    materias: list[tuple[str, int]] = []
    for pliegue in BeautifulSoup(html or "", "html.parser").select("details.cr-year"):
        anio = anio_de(_texto(pliegue.find("summary")))
        for linea in pliegue.select(".cr-materia") if anio else []:
            for aparte in linea.find_all(["b", "span"]):
                aparte.decompose()
            _agregar(materias, _texto(linea), anio)
    return materias


def plan_cr_year(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_cr_year(html))


def _plan_anio_y_lista(html: str) -> list[tuple[str, int]]:
    """UNaM, Humanidades: a table whose rows alternate a year ("PRIMER
    AÑO") and a list of its subjects. An elective's slot ("Asignatura
    Optativa") is not a subject."""
    materias: list[tuple[str, int]] = []
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        anio = None
        for fila in tabla.find_all("tr"):
            items = fila.find_all("li")
            if not items:
                texto = _texto(fila)
                anio = anio_de(texto) if re.fullmatch(r"(?i)\w+\s+año", texto) else None
                continue
            for item in items if anio else []:
                if not re.search(r"(?i)optativ|electiv", _texto(item)):
                    _agregar(materias, _texto(item), anio)
    return materias


def plan_anio_y_lista(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_anio_y_lista(html))


def _plan_fce_unam(html: str) -> list[tuple[str, int]]:
    """UNaM, Económicas: a fold per plan ("Plan de estudios 2020"), the
    newest the career's, or the plan alone; in it, a heading per year ("Segundo Año") and a
    row per subject: its name, its code (CR201) and its term. An elective's
    credit ("Crédito para Optativas") is not a subject."""
    soup = BeautifulSoup(html or "", "html.parser")
    pliegues = [(int(re.search(r"20\d\d", _texto(t)).group()), t) for t in soup.select(".elementor-tab-title")
                if re.fullmatch(r"(?i)plan de estudios? (20\d\d)", _texto(t))]
    if pliegues:
        contenido = max(pliegues, key=lambda p: p[0])[1].find_next_sibling("div")
    else:
        # A career with one plan shows it without a fold.
        for parte in soup.find_all(["script", "style", "nav", "header", "footer", "aside"]):
            parte.decompose()
        contenido = soup.find("article") or soup.find("main") or soup.body
    materias: list[tuple[str, int]] = []
    anio, anterior = None, ""
    for linea in (clean_text(l) for l in (contenido.get_text("\n") if contenido else "").split("\n")):
        if not linea:
            continue
        # The language tests after the plan ("Requisitos extracurriculares").
        if re.match(r"(?i)requisitos", linea):
            break
        if re.fullmatch(r"(?i)\w+\s+año", linea) and anio_de(linea):
            anio = anio_de(linea)
        elif anio and re.fullmatch(r"[A-Z]{1,3}\d{3}", linea) and not re.search(r"(?i)optativ|electiv", anterior):
            _agregar(materias, anterior, anio)
        anterior = linea
    return materias


def plan_fce_unam(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_fce_unam(html))


# The term may be on the line above ("1ºC" over "IC411   SISTEMAS DIGITALES");
# the code is in the first column (a code far right is a correlative).
_CODIGO_FIO = r"[A-Z]{2,3}-?\d{3}"
_FILA_CON_CODIGO = re.compile(
    r"^\s{0,12}" + _CODIGO_FIO + r"\s+(?:(?:ANUAL|\d\s*[º°o]\s*C[.,]?|\d\s*[º°o]\s*CUAT\S*)\s+)?([A-ZÁÉÍÓÚÑ]\S*.*?)(?:\s{2,}|$)")
_CODIGO_SOLO = re.compile(r"^\s{0,12}" + _CODIGO_FIO + r"\b")
# The row of a subject whose code is alone on a line and whose term and
# name are on the next ("CI212" over "   2º C.   MATEMÁTICA APLICADA").
_FILA_SIN_CODIGO = re.compile(
    r"^\s{8,}(?:ANUAL|\d\s*[º°o]\s*C[.,]?)\s+([A-ZÁÉÍÓÚÑ]\S*.*?)(?:\s{2,}|$)")


def _plan_fio_unam(texto: str) -> list[tuple[str, int]]:
    """UNaM, Ingeniería: the plan's PDF as ``pdftotext -layout`` gives it, a
    heading per year ("SEGUNDO AÑO") and a row per subject: its code, its
    term and its name ("CI211   1º C.   CÁLCULO 2"). The code does not give
    the year (Probabilidad, CI213, is in the third)."""
    materias: list[tuple[str, int]] = []
    anio = None
    sin_nombre = False
    for linea in texto.split("\n"):
        limpia = clean_text(linea)
        if not limpia:
            continue
        if re.fullmatch(r"(?i)\w+\s+año", limpia):
            anio = anio_de(limpia)
            sin_nombre = False
            continue
        if re.match(r"(?i)(asignaturas\s+)?(optativ|electiv)", limpia):
            anio = None
        if sin_nombre:
            # The name is the row right after the lone code, without a code;
            # anything else there and the plan is not read.
            sin_nombre = False
            fila = _FILA_SIN_CODIGO.match(linea)
            if not fila:
                return []
            _agregar(materias, fila.group(1), anio)
            continue
        fila = _FILA_CON_CODIGO.match(linea)
        if anio and _CODIGO_SOLO.match(linea):
            # A row whose name went to another line leaves its correlatives
            # ("EM111-EM112") where the name was, or nothing.
            if not fila or re.match(_CODIGO_FIO + r"\b", fila.group(1)):
                sin_nombre = True
                continue
        if anio and fila:
            _agregar(materias, fila.group(1), anio)
    return materias


def plan_fio_unam(texto: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_fio_unam(texto))


def _plan_unq(html: str) -> list[tuple[str, None]]:
    """UNQ: a plan of credits, without years: a table with a row per
    núcleo that says how many subjects it has ("Núcleo Básico Obligatorio:
    12 asignaturas") and a row per subject after it. The obligatory núcleos
    are the plan; the elective and oriented ones are pools to choose from.
    A núcleo whose rows are not the number it says is not read, nor the
    plan."""
    materias: list[tuple[str, None]] = []
    tabla = BeautifulSoup(html or "", "html.parser").find("table")
    nucleos: list[tuple[int | None, list[str]]] = []
    obligatorio = False
    for fila in tabla.find_all("tr") if tabla else []:
        celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
        if not celdas or not celdas[0]:
            continue
        if not any(celdas[1:]) and re.match(r"(?i)(n[úu]cleo|ciclo|trayecto|[áa]rea)\b", celdas[0]):
            obligatorio = bool(re.search(r"(?i)obligatori", celdas[0]))
            cuantas = re.search(r"(\d+)\s+asignaturas", celdas[0], re.I)
            if obligatorio:
                nucleos.append((int(cuantas.group(1)) if cuantas else None, []))
            continue
        if obligatorio and any(celdas[1:]):
            nucleos[-1][1].append(celdas[0])
    leidas: list[tuple[str, int]] = []
    for cuantas, nombres in nucleos:
        if cuantas is None or cuantas != len(nombres):
            return []
        for nombre in nombres:
            # (_agregar keeps a subject with its year; these have none.)
            _agregar(leidas, nombre, -1)
    materias += [(nombre, None) for nombre, _ in leidas]
    return materias


def plan_unq(html: str) -> list[tuple[str, None]]:
    return _plan_unq(html)


def _plan_titulo_y_lista(html: str) -> list[tuple[str, int]]:
    """UNC, Lenguas: a line in bold per year ("Primer año") and a list of
    its subjects after it; a subject taught by two chairs is one ("Lengua
    Inglesa I: Cátedra A - Cátedra B"), an optional one is not in the plan
    ("Lengua y Cultura Latina I (Optativa)"). Another bold line ("Ciclo de
    nivelación", "Seminarios") is not a year."""
    materias: list[tuple[str, int]] = []
    anio = None
    for elemento in BeautifulSoup(html or "", "html.parser").find_all(["p", "h2", "h3", "h4", "h5", "li"]):
        if elemento.name == "li":
            texto = re.sub(r"(?i)\s*:?\s*c[áa]tedra\s+[a-z]\b.*$", "", _texto(elemento))
            # (Nor one outside it: "PAFU ... opcional", "Informática (extracurricular)".)
            if anio and not re.search(r"(?i)optativ|electiv|opcional|extracurricular", texto):
                _agregar(materias, texto, anio)
            continue
        negrita = elemento if elemento.name != "p" else elemento.find(["b", "strong"])
        texto = _texto(negrita) if negrita else ""
        # A term's heading ("Primer Cuatrimestre") is inside the year.
        if texto and texto == _texto(elemento) and not re.search(r"(?i)cuatrimestre|semestre", texto):
            anio = anio_de(texto) if re.fullmatch(r"(?i)\w+\s+año", texto) else None
    return materias


def plan_titulo_y_lista(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_titulo_y_lista(html))


# A table's legend, not a subject: "Anual", "1.º Cuatrimestre", "Materias
# anuales", "Materia cuatrimestral", "** ...", "Materias Electivas (no
# obligatorias)".
_LEYENDA = re.compile(r"(?i)^(\*|anual(es)?$|cuatrimestral(es)?$|semestral(es)?$|\d\.?\s*[º°]?\s*cuatrimestre$|ciclo de especializaci|(primer|segundo)\s+(semestre|cuatrimestre)$|"
                      r"materias? (anual|cuatrimestral|semestral|electiva)|materias electivas)")


_FIN_DEL_PLAN = re.compile(r"(?i)^(disposici[óo]n|resoluci[óo]n|res\.|requisitos|t[íi]tulo|modalidad|duraci[óo]n|"
                           r"inscrib|materias optativas|optativas|electivas|perfil|alcances|autorizad|plan de estudios? tentativo|"
                           r"ver correlatividades|plan de estudios?$|¿|para finalizar la carrera|en \w+ vas a encontrar|"
                           r"descarg|quiero recibir|aclaraciones$|ingreso \d{4}$|contacta a nuestr|todos los derechos|autoridades$|¡?quiero inscribirme)")


def _plan_texto_por_anio(html: str) -> list[tuple[str, int]]:
    """ESEADE: after "Plan de estudios", a line per year ("1º año") and a
    line per subject; a term's line ("Primer cuatrimestre") is not one. The
    plan ends at the first line that is not a subject: the ministry's
    disposition, the requirements, the degree."""
    soup = BeautifulSoup(html or "", "html.parser")
    for parte in soup.find_all(["script", "style", "nav", "header", "footer"]):
        parte.decompose()
    lineas = [clean_text(l) for l in soup.get_text("\n").split("\n") if clean_text(l)]
    inicio = next((i for i, l in enumerate(lineas) if l.lower().startswith("plan de estudio")), None)
    materias: list[tuple[str, int]] = []
    anio, guiones = None, False
    for linea in lineas[inicio + 1:] if inicio is not None else []:
        if re.fullmatch(r"(?i)\d+\s*[º°o]?\s*año|\w+\s+año", linea) and anio_de(linea):
            anio = anio_de(linea)
        elif re.search(r"(?i)cuatrimestre|semestre", linea) and len(linea.split()) <= 3 or _LEYENDA.match(linea):
            continue
        elif anio and _FIN_DEL_PLAN.match(linea):
            break
        elif anio:
            # UNSTA marks each subject annual or by term: "– A Formación
            # Humanística I"; on such a page a line without the dash ends the plan.
            con_guion = re.match(r"^[–-]\s*", linea)
            if guiones and not con_guion:
                break
            guiones = guiones or (bool(con_guion) and not materias)
            _agregar(materias, re.sub(r"^[–-]\s*(?:[AC]\s+)?", "", linea), anio)
    return materias


def plan_texto_por_anio(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_texto_por_anio(html))


_ENCABEZADO_CUATRIMESTRE = re.compile(r"(?i)^(?:(\d+)\s*[º°o]?|([a-zéí]+))\s+cuatrimestre\b")
_NUMERO_DE_CUATRIMESTRE = {"primer": 1, "primero": 1, "primera": 1, "segundo": 2, "segunda": 2,
                           "tercer": 3, "tercero": 3, "tercera": 3, "cuarto": 4, "cuarta": 4,
                           "quinto": 5, "quinta": 5, "sexto": 6, "sexta": 6, "séptimo": 7,
                           "septimo": 7, "séptima": 7, "septima": 7, "octavo": 8, "octava": 8,
                           "noveno": 9, "novena": 9, "décimo": 10, "decimo": 10, "décima": 10,
                           "decima": 10}
_ELECTIVA_SIN_NOMBRE = re.compile(r"(?i)^(?:unidad curricular )?electiva\s*(?:[IVX]+|\d+)?$")
_FIN_DEL_PLAN_CUATRIMESTRES = re.compile(r"(?i)^(?:art[ií]culo (?:anterior|siguiente)|anterior|siguiente|info@|pol[ií]tica de privacidad)")


def plan_unraf_por_cuatrimestre(html: str) -> list[tuple[str, int]]:
    """UNRaf's career pages: after "Plan de estudio(s)", a heading per term
    ("PRIMER CUATRIMESTRE", "1º Cuatrimestre") and its subjects as lines. A
    term is half a year: terms 1 and 2 are the first year. The page gives no
    year, so none is read from it.

    Empty when the plan does not read whole: an elective with no name
    ("Electiva 1", "Unidad curricular electiva I"), a line too long to be a
    subject, or terms out of order. A plan with a blank elective is not
    loaded: its name is not on the page to check against."""
    soup = BeautifulSoup(html or "", "html.parser")
    for parte in soup.find_all(["script", "style", "nav", "header", "footer"]):
        parte.decompose()
    lineas = [clean_text(l) for l in soup.get_text("\n").split("\n") if clean_text(l)]
    inicio = next((i for i, l in enumerate(lineas) if re.match(r"(?i)^plan de estudios?\b", l)), None)
    if inicio is None:
        return []
    materias: list[tuple[str, int]] = []
    cuatrimestre = 0
    for linea in lineas[inicio + 1:]:
        if _FIN_DEL_PLAN_CUATRIMESTRES.match(linea):
            break
        encabezado = _ENCABEZADO_CUATRIMESTRE.match(linea)
        if encabezado and (encabezado.group(1) or encabezado.group(2).lower() in _NUMERO_DE_CUATRIMESTRE):
            numero = int(encabezado.group(1)) if encabezado.group(1) else _NUMERO_DE_CUATRIMESTRE[encabezado.group(2).lower()]
            if numero != cuatrimestre + 1:
                return []
            cuatrimestre = numero
            continue
        if not cuatrimestre:
            continue
        if _ELECTIVA_SIN_NOMBRE.match(linea) or len(linea) > 120:
            return []
        materias.append((linea, (cuatrimestre + 1) // 2))
    return materias if cuatrimestre else []


def _plan_kt_tabs(html: str) -> list[tuple[str, int]]:
    """UNaF, Recursos Naturales: a tab per year ("AÑO 1") and its content in
    the same order, the subjects listed under each term's heading."""
    soup = BeautifulSoup(html or "", "html.parser")
    titulos = [anio_de(_texto(t)) or (int(m.group(1)) if (m := re.search(r"(?i)año\s*(\d)", _texto(t))) else None)
               for t in soup.select("a.kt-tab-title")]
    contenidos = soup.select("div.kt-tab-inner-content")
    materias: list[tuple[str, int]] = []
    if len(titulos) != len(contenidos):
        return []
    for anio, contenido in zip(titulos, contenidos):
        for item in contenido.select("li") if anio else []:
            if not re.search(r"(?i)optativ|electiv", _texto(item)):
                _agregar(materias, _texto(item), anio)
    return materias


def plan_kt_tabs(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_kt_tabs(html))


def _plan_obligatorias(html: str) -> list[tuple[str, int]]:
    """UNRC, Humanas: a table with a row per year ("Primer año") and a row
    per subject: its name, its term and its kind; only an OBLIGATORIA is
    the plan's (an optional language is one to choose)."""
    materias: list[tuple[str, int]] = []
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        anio = None
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            if len(celdas) == 1:
                anio = anio_de(celdas[0]) if re.fullmatch(r"(?i)\w+\s+año", celdas[0]) else None
            elif anio and len(celdas) >= 3 and celdas[-1].upper() == "OBLIGATORIA":
                _agregar(materias, celdas[0], anio)
        # A page with the new plan and the old one shows the new first.
        if materias:
            break
    return materias


def plan_obligatorias(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_obligatorias(html))


def _plan_fadu(html: str) -> list[tuple[str, int]]:
    """UBA, FADU: a table per level under its heading, the CBC ("CICLO
    BÁSICO COMÚN", the career's first year) and "Nivel 1" to "Nivel 5"
    (its second year on); a subject's name after its code ("A1. Arquitectura
    I"). A row without a way to pass ("Matemática II On-line") is another
    way to take the one above."""
    materias: list[tuple[str, int]] = []
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        titulo = _texto(tabla.find_previous(["h2", "h3", "h4", "h5", "strong", "p"]))
        nivel = re.fullmatch(r"(?i)nivel\s+(\d)", titulo)
        anio = 1 if re.fullmatch(r"(?i)ciclo b[áa]sico com[úu]n", titulo) else (int(nivel.group(1)) + 1 if nivel else None)
        # The design careers head each table with its year: "SEGUNDO AÑO –
        # CICLO DE FORMACIÓN INICIAL", "PRIMER AÑO – CBC".
        ordinal = re.match(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o\b", titulo)
        if ordinal and anio is None:
            anio = ("primer", "segundo", "tercer", "cuarto", "quinto", "sexto").index(ordinal.group(1).lower()) + 1
        # ...or "2º año", "Ciclo Básico Común – 1º año".
        cifra = re.search(r"(?i)\b(\d)\s*[º°]\s*a[ñn]o\b", titulo)
        if cifra and anio is None:
            anio = int(cifra.group(1))
        for fila in tabla.find_all("tr") if anio else []:
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            if len(celdas) < 3 or celdas[0].lower() == "materia" or not celdas[1]:
                continue
            # The CBC's "Intr. al ..." is a shortened word, not a code.
            nombre = re.sub(r"^Intr\.\s+", "Introducción ", celdas[0])
            nombre = re.sub(r"^[A-Z][A-Za-z0-9]{0,4}\.\s+", "", nombre)
            # Without a footnote's mark, "(*)" or "(1)"; a subject a note
            # lets be taken in either of two years (Diseño Gráfico's
            # "Morfología II (1)") is kept in the first.
            nombre = re.sub(r"\s*\((?:\*+|\d)\)$", "", nombre.replace("\xa0", " ")).strip()
            if re.search(r"(?i)optativ|electiv", nombre) or comparison_key(nombre) in {
                    comparison_key(n) for n, _ in materias}:
                continue
            _agregar(materias, nombre, anio)
    return materias


def plan_fadu(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_fadu(html))


def _plan_fba_unlp(html: str) -> list[tuple[str, int]]:
    """UNLP's Bellas Artes and Humanidades: the plan on the career's page,
    each year a heading (". Primer año", "1º AÑO") and its subjects one per
    line, until "+ Ver plan de estudios completo", "Archivos" or the page's
    other parts."""
    soup = BeautifulSoup(html or "", "html.parser")
    for parte in soup.find_all(["nav", "header", "footer", "script", "style"]):
        parte.decompose()
    lineas = [clean_text(l) for l in (soup.body or soup).get_text("\n").split("\n") if clean_text(l)]
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in lineas:
        nuevo = anio_de(re.sub(r"^[.·•]\s*", "", linea))
        if nuevo:
            anio = nuevo
            continue
        if anio is None:
            continue
        if re.match(r"(?i)^\+?\s*ver\s+plan|^(?:requisitos|inscrip|t[íi]tulo|alcances|perfil|contacto|"
                    r"archivos|esquema\s+de\s+correlativas)\b", linea) or len(linea) > 90:
            break
        # A choice among several ("Una MATERIA OPTATIVA A a elegir entre
        # ...", Humanidades) is not a subject of its own.
        if re.match(r"(?i)^(?:una|dos|tres)\s+(?:materias?\s+)?(?:optativas?|capacitaci)", linea) \
                or re.search(r"(?i)\ba\s+elegir\b", linea):
            continue
        # A slot for an elective ("Asignatura optable", "Asignatura a elección")
        # names no subject.
        if re.match(r"(?i)^asignatura\s+(?:optable|optativa|a\s+elecci[óo]n)\b", linea):
            continue
        # ("pasantía" is written in lower case on the page: a name, not a cut line.)
        _agregar(materias, linea[:1].upper() + linea[1:], anio)
    return materias


def plan_fba_unlp(html: str) -> list[tuple[str, int]]:
    return desde_el_primero(_plan_fba_unlp(html))


def _plan_fahce_anios(html: str) -> list[tuple[str, int]]:
    """A Humanidades career page listing its subjects under year headings
    ("1º AÑO"), one per line. The lists "to choose from" after the plan (an
    optativa, the languages' "CAPACITACIONES") end it: they are choices, not
    the plan's subjects."""
    soup = BeautifulSoup(html or "", "html.parser")
    raiz = soup.find("main") or soup.find("article") or soup
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in raiz.get_text("\n", strip=True).split("\n"):
        linea = clean_text(linea)
        m = re.fullmatch(r"(?i)([1-6])\s*[º°]\s*a[nñ]o", linea)
        if m:
            anio = int(m.group(1))
            continue
        if anio is None:
            continue
        if re.search(r"(?i)a elegir entre|capacitaci[oó]n(?:es)? en idiomas|^archivos$", linea):
            break
        # "ANÁLISIS DE DATOS (ex Tratamiento de datos y diseño experimental)": its former name.
        _agregar(materias, re.sub(r"(?i)\s*\(ex\b[^)]*\)\s*$", "", linea), anio)
    # Pieces of a cell's note ("TALLER I (un", "anual- o dos"), a term's heading or a cut "Una" read as subjects
    # (Sociología's, Bibliotecología's pages): the lines are not one subject each there.
    if any(nombre[:1].islower() or nombre.count("(") != nombre.count(")") or re.match(r"(?i)(\d\w*\s+cuatrimestre|una)\b", nombre)
           for nombre, _ in materias):
        return []
    return desde_el_primero(materias)


def plan_fahce_unlp(html: str) -> list[tuple[str, int]]:
    """UNLP's Humanidades: as Bellas Artes, but a row "Una MATERIA OPTATIVA A
    a elegir entre" lists its options inside the cell; one of them is taken,
    not all, so the options go with it."""
    # A page that gives its years ("1º AÑO" ... "5º AÑO": the Ciencias Exactas
    # y Naturales department's profesorados) is read by them.
    anios = _plan_fahce_anios(html)
    if anios:
        return anios
    # The list of its chairs, where the page has one, reads cleaner than its
    # tables (Sociología's: "TALLER I (un", "anual- o dos"), though it has no
    # years.
    catedras = _plan_fahce_catedras(html)
    if len(catedras) >= 20:
        return catedras
    soup = BeautifulSoup(html or "", "html.parser")
    for opciones in soup.select("td ul"):
        opciones.decompose()
    materias = plan_fba_unlp(str(soup))
    # A year of more than twelve is the pool of electives the page lists
    # under the last year without saying so (the profesorados' fifth).
    if materias and max(Counter(anio for _, anio in materias).values()) > 12:
        return []
    # A term's heading or a cut "Una" read as a subject (Bibliotecología):
    # the table is not read right.
    if any(re.match(r"(?i)(\d\w*\s+cuatrimestre|una)$", nombre) for nombre, _ in materias):
        return []
    return materias


# A slot of the plan listed among its chairs: "Materia optativa I", "Seminario II".
_HUECO_FAHCE = re.compile(r"(?i)^(materia optativa|optativa|seminario de licenciatura|seminario)\b")
_IDIOMA_SUELTO = re.compile(r"(?i)^(franc[ée]s|italiano|portugu[ée]s|alem[áa]n|ingl[ée]s|lat[íi]n|griego)$")


def _plan_fahce_catedras(html: str) -> list[tuple[str, int | None]]:
    """Humanidades' other layout: the plan as a list of links to its chairs
    (".../catedras/catedra-…"), no years. The subjects everyone takes are in
    capitals; a heading "Cinco OPTATIVAS LIBRES a elegir entre" is followed
    by its options, of which only the slots ("Materia optativa I") are the
    plan's. A language alone is an option of the language requirement."""
    materias: list[str] = []
    for enlace in BeautifulSoup(html or "", "html.parser").find_all("a", href=re.compile(r"/catedras/catedra-\d+")):
        texto = " ".join(enlace.get_text(" ", strip=True).split()).strip(" *")
        letras = [c for c in texto if c.isalpha()]
        if not letras or re.search(r"(?i)elegir|^(una|dos|tres|cuatro|cinco)\s", texto):
            continue
        en_mayusculas = sum(c.isupper() for c in letras) / len(letras) > 0.8
        if not (en_mayusculas or _HUECO_FAHCE.match(texto)):
            continue
        if en_mayusculas:
            from rumbo_scraper.parsers.guias_nacionales import con_tildes

            texto = con_tildes(texto)
        texto = re.sub(r"(?i)\b(i{1,4}|iv|vi{0,3}|ix|x)\b(?=\s|/|$)", lambda m: m.group(1).upper(), texto)
        texto = re.sub(r"/(\w)", lambda m: "/" + m.group(1).upper(), texto)
        texto = re.sub(r"\s([a-e])$", lambda m: " " + m.group(1).upper(), texto)
        # A link broken in two: "FILOSOFÍA" + "DE LAS CIENCIAS".
        if materias and re.match(r"(?i)de\s", texto) and len(materias[-1].split()) == 1:
            materias[-1] = f"{materias[-1]} {texto[0].lower()}{texto[1:]}"
            continue
        if not _IDIOMA_SUELTO.match(texto) and texto not in materias:
            materias.append(texto)
    return [(nombre, None) for nombre in materias]


# What the general reader, reading a page's lines year by year, takes in
# besides the subjects: the terms, the page's foot and its admission papers.
_NO_ES_MATERIA_DEL_ANIO = re.compile(
    r"(?i)^\(?\s*(?:\d\s*[º°erdo.]*\s*)?(?:1er|2do|primer|segundo)?\s*cuatrimestr|^cuatrimestral|^\(?anual\)?$|"
    r"^c[áa]tedra\s+[a-z]\b|^ver\s+plan|^obtiene\s+t[íi]tulo|^comienzan|^dni\b|"
    # The admission papers ("Documentación requerida"), not "Documentación y
    # Registros Médicos I" (Barceló).
    r"^documentaci[óo]n(?:\s+(?:de\s+ingreso|requerida|a\s+presentar|necesaria|para)\b|\s*:|$)|"
    r"^inscrip|^requisitos|^realizado\s+por|copyright|©|^todos\s+los\s+derechos|"
    # A subject's state, a block's heading, the page's asides.
    r"^aprobad[ao]\b|^ciclo\s+(?:medio|superior|final|b[áa]sico|inicial|de\s+licenciatura|profesional|de\s+especializaci[óo]n)$|^optativas\b|"
    r"^poseer\b|^\d+\s+materias$|^programa$|^reconocid|^modificaci|^campus|^coordinador|^ir\s+al|"
    r"^espacios\s+curriculares|^nota\b|^per[íi]odo\s+de|^semanal$|^\d\s*[º°]\s*cuat|cuatrimestre$|"
    r"^incumbenc|^alcances|^perfil|^ordenanza\b|^mat\.\s|"
    # The degree ("Ingeniero/a Químico/a"), a graduate's competence
    # ("Interpretar y reformular…", "Diseñar, desarrollar y evaluar…").
    r"\w/a\b|^[a-záéíóúñ]{4,}(?:ar|er|ir)(?:,|\s+y\s+[a-záéíóúñ]+(?:ar|er|ir)\b)")
_FIN_DE_LA_PAGINA = re.compile(r"(?i)copyright|©|^realizado\s+por|^documentaci[óo]n\s+de\s+ingreso|^¿|"
                               r"^normativa\s+de\s+la\s+carrera|^unidad\s+acad[ée]mica$|"
                               # Barceló: the free activities that follow the plan.
                               r"^espacios\s+acad[ée]micos\s+libres$|"
                               # UNER's faculty pages: the call to enrol, the page's foot.
                               r"^ingreso\s+20\d\d$|^m[áa]s\s+info|^scroll\s+al\s+inicio|^destinatarios$|"
                               r"^\W*descargar\s+plan|^caracter[íi]sticas del plan")


def plan_por_anios(html: str) -> list[tuple[str, int]]:
    """The general reader's plan, year by year, for the sites whose pages it
    reads well (checked by hand, one career each): without the terms, the
    page's foot or its admission papers, beginning in the first year, with ten
    subjects at least and never more than fifteen in a year."""
    from rumbo_scraper.parsers import generico

    materias: list[tuple[str, int]] = []
    for fila in generico.leer_plan(html or ""):
        nombre, anio = fila.get("nombre") or "", fila.get("anio")
        if _FIN_DE_LA_PAGINA.search(nombre):
            break
        if not anio or _NO_ES_MATERIA_DEL_ANIO.search(nombre):
            continue
        # "Lingüística I - CL 2026": the year the chair's programme is of;
        # "1 Introducción a la Arqueología" or "19Fundamentos de Geofísica":
        # its number in the plan; "(C)", "(2do cuatrimestre)"; a leading dash.
        nombre = re.sub(r"\s+-\s+CL\s+\d{4}$|\s*\(C\)$|\s*\((?:\d\s*\w*|1er|2do|primer|segundo)\s+cuatrimestre\)",
                        "", nombre)
        nombre = re.sub(r"^[\u00ad\s\-–·•]+", "", nombre)
        _agregar(materias, re.sub(r"^\d{1,2}(?:\s+|(?=[A-ZÁÉÍÓÚÑ][a-záéíóúñ]))(?=[A-ZÁÉÍÓÚÑ])", "", nombre), anio)
    # "1.01 Introducción a la Contabilidad" (UNER Económicas): where nearly
    # every subject carries its code, one without is an elective offered.
    codigo = re.compile(r"^\d{1,2}\.\d{2}\s+")
    if materias and sum(bool(codigo.match(n)) for n, _ in materias) >= 0.8 * len(materias):
        materias = [(codigo.sub("", n), a) for n, a in materias if codigo.match(n)]
    materias = desde_el_primero(materias)
    if len(materias) < 10 or max(Counter(a for _, a in materias).values()) > 15:
        return []
    return materias


_ANIO_INDICE = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5}
_ENTRADA_INDICE = re.compile(r"^(.+?)\s*\.{2,}\s*\d+$")


def plan_indice_pba(carrera: str, texto: str) -> list[tuple[str, int]]:
    """A Province of Buenos Aires design that gives its units in its index
    (the Profesorados de Educación Inicial y Primaria, both in one
    document): under "Contenidos del profesorado de <carrera>", a year
    ("Primer año ....49") and its units, one per line with its page, up to
    "Correlatividades". A unit the index names "X I y II" in two years is
    X I in the first of them and X II in the second."""
    materias: list[tuple[str, int]] = []
    anio = 0
    dentro = False
    for linea in texto.splitlines():
        linea = clean_text(linea.replace("\f", ""))
        if not dentro:
            dentro = bool(re.match(r"(?i)contenidos del profesorado de " + re.escape(carrera) + r"\b.*\.{2,}\s*\d+$", linea))
            continue
        if not linea:
            continue
        entrada = _ENTRADA_INDICE.match(linea)
        if not entrada:
            break
        nombre = entrada.group(1).strip()
        ano = re.match(r"(?i)(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o$", nombre)
        if ano:
            anio = _ANIO_INDICE[ano.group(1).lower()]
        elif re.match(r"(?i)correlatividades", nombre):
            break
        elif anio:
            materias.append((nombre, anio))
    dobles = [n for n, _ in materias if n.endswith(" I y II")]
    for nombre in set(dobles):
        anios = sorted({a for n, a in materias if n == nombre})
        if len(anios) == 2:
            base = nombre[:-len(" I y II")]
            materias = [(base + (" I" if a == anios[0] else " II"), a) if n == nombre else (n, a) for n, a in materias]
    vistas: set[str] = set()
    unicas = []
    for nombre, anio in materias:
        if comparison_key(nombre) not in vistas:
            vistas.add(comparison_key(nombre))
            unicas.append((nombre, anio))
    return unicas


_PIE_DISENO = re.compile(r"(?i)^(\d+|\||corresponde al exp.*|(y\s+)?su agregado.*|total\b.*|if-\d{4}-[\w-]+|p[áa]gina \d+ de \d+)$")
def plan_up_dyc(html: str) -> list[tuple[str, int]]:
    """Palermo's Diseño y Comunicación plans: a block per year ("1 / er año",
    "2 / do año") of cuatrimestres, each subject a name followed by its code
    line ("020221 | 026451") and a slogan. The plan is read up to the line
    that gives the final degree ("Título Final: ..."): the tables after it
    are the completion cycles'. The page repeats the subjects of a year for
    its small screens: each name counts once a year. Its elective slots
    ("Electiva I") count as subjects."""
    soup = BeautifulSoup(html or "", "html.parser")
    for etiqueta in soup(["script", "style"]):
        etiqueta.decompose()
    lineas = [t for t in (clean_text(x) for x in soup.get_text("\n").split("\n")) if t]
    materias: list[tuple[str, int]] = []
    anio = 0
    for i, linea in enumerate(lineas):
        if re.match(r"(?i)t[ií]tulo final", linea) and materias:
            break
        if re.fullmatch(r"\d", linea) and i + 1 < len(lineas) \
                and re.match(r"(?i)(?:er|do|ro|to|mo|vo|no)\s*a[ñn]o", lineas[i + 1]):
            anio = int(linea)
        elif anio and re.match(r"(?i)trabajo final de grado", linea):
            _agregar(materias, "Trabajo Final de Grado (Proyecto de Graduación)", anio)
        elif anio and (re.fullmatch(r"(?i)electiva [ivx]+", linea)
                       # (A slot the student fills: "Cultura I" over "LIBERTAD DE ELEGIR".)
                       or (i + 1 < len(lineas) and lineas[i + 1].lower() == "libertad de elegir"
                           and len(linea) < 40)
                       or (i + 1 < len(lineas) and re.fullmatch(r"\d{5,6}(?: \| \d{5,6})*", lineas[i + 1])
                           and not re.fullmatch(r"\d{5,6}(?: \| \d{5,6})*", linea))):
            _agregar(materias, linea, anio)
    return materias


_CONECTOR_FINAL = re.compile(r"(?i)\b(y|e|de|del|la|las|los|el|en|para|con|a|al|por)$")


def _titulo_de_unidad(lineas: list[str], i: int) -> str:
    """The unit heading above line i (its "Marco orientador"): the lines
    right above it, past the page's footer; a heading wrapped over two or
    three lines is one when each line runs on into the next."""
    j = i - 1
    while j >= 0 and (not lineas[j] or _PIE_DISENO.match(lineas[j])):
        j -= 1
    bloque = []
    while j >= 0 and lineas[j] and not _PIE_DISENO.match(lineas[j]) and len(bloque) < 3:
        bloque.insert(0, lineas[j])
        j -= 1
    # Neuquén sets the unit's "Eje articulador: ..." between its heading and
    # its "Formato": the heading is what comes before it.
    eje = next((k for k, l in enumerate(bloque) if re.match(r"(?i)^eje articulador\s*:", l)), None)
    if eje:
        bloque = bloque[:eje]
    rotulo = next((k for k, l in enumerate(bloque) if re.match(r"(?i)^(?:denominaci[óo]n|unidad curricular)\s*:", l)), None)
    if rotulo is not None:  # a labelled name runs to its "Formato:"
        bloque = bloque[rotulo:]
        # ... or to the unit's next label (Mendoza: "Denominación:" over its
        # "Ubicación en el mapa curricular:" and "Régimen de cursado:").
        otro = next((k for k, l in enumerate(bloque) if k and re.match(
            r"(?i)^(?:ubicaci[óo]n|r[ée]gimen|carga horaria|formato)\b", l)), None)
        if otro:
            bloque = bloque[:otro]
    # The label of the section the unit opens ("ESPACIO DE LA FORMACIÓN ESPECÍFICA") is not its heading,
    # nor is the previous unit's "Perfil Docente" above it.
    rotulo_de_seccion = max((k for k, l in enumerate(bloque[:-1]) if re.match(
        r"(?i)^(?:espacio|campo) de la (?:formaci[óo]n|pr[áa]ctica)\b", l)), default=None)
    if rotulo_de_seccion is not None:
        bloque = bloque[rotulo_de_seccion + 1:]
    # A heading set in capitals over two lines ("TALLER DE JUEGOS Y MATERIALES"
    # / "LÚDICOS") is one.
    mayusculas = len(bloque) > 1 and all(l.isupper() for l in bloque[-2:])
    while rotulo is None and not mayusculas and len(bloque) > 1 and not (all(not l.endswith(".") for l in bloque[:-1])
                                   and all(_CONECTOR_FINAL.search(a) or b[:1].islower()
                                           for a, b in zip(bloque, bloque[1:]))):
        bloque.pop(0)
    titulo = re.sub(r"\.\s+(I{1,3})$", r" \1", " ".join(bloque).strip().rstrip(".").strip())
    if titulo.isupper():
        titulo = _ROMANO_FINAL.sub(lambda m: m.group(1).upper(), titulo[:1] + titulo[1:].lower())
    return titulo


def plan_marco_orientador(secciones: tuple[str, ...], texto: str) -> list[tuple[str, int]]:
    """A Province of Buenos Aires design of 2008–2009 (Educación Física,
    Educación Especial) that gives each unit as a heading followed by its
    "Marco orientador", under its year ("PRIMER AÑO"). The units are read
    in the sections that open with the given headings ("3/ CONTENIDOS DEL
    PROFESORADO DE EDUCACIÓN FÍSICA"; Especial's common first years and one
    orientation's), each up to the next "CONTENIDOS …" or numbered part."""
    lineas = [clean_text(l.replace("\f", "")) for l in texto.splitlines()]
    materias: list[tuple[str, int]] = []
    for seccion in secciones:
        inicio = next((i for i, l in enumerate(lineas) if re.match(seccion, l)), None)
        if inicio is None:
            return []
        anio = 0
        for i in range(inicio + 1, len(lineas)):
            linea = lineas[i]
            if re.match(r"^(CONTENIDOS\b|\d/ )", linea):
                break
            ano = re.match(r"(?i)^(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o$", linea)
            if ano:
                anio = _ANIO_INDICE[ano.group(1).lower()]
            elif anio and re.match(r"(?i)^marco orientador\s*[.:]?$", linea):
                titulo = _titulo_de_unidad(lineas, i)
                if titulo and not re.match(r"(?i)^(campos? de|herramientas? de la pr[áa]ctica)", titulo) \
                        and not titulo.endswith(":") and len(titulo.split()) <= 16:
                    materias.append((titulo, anio))
    vistas: set[str] = set()
    unicas = []
    for nombre, anio in materias:
        if comparison_key(nombre) not in vistas:
            vistas.add(comparison_key(nombre))
            unicas.append((nombre, anio))
    return unicas


def plan_formato_de_unidad(texto: str) -> list[tuple[str, int]]:
    """Entre Ríos's design of a profesorado (Res. 4170/14): each unit is a page that
    opens with its year ("Primer Año"), its name (wrapped over lines when long)
    and "Formato: Asignatura". The Práctica docente units add a second line, the
    unit's theme ("Sujetos y Contextos: ..."): the unit is the "Práctica Docente I"."""
    lineas = [clean_text(l.replace("\f", "")) for l in texto.splitlines()]
    anio = 0
    materias: list[tuple[str, int]] = []
    for i, linea in enumerate(lineas):
        ano = re.match(r"(?i)^(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o$", linea)
        if ano:
            anio = _ANIO_INDICE[ano.group(1).lower()]
        elif anio and re.match(r"(?i)^formato\s*:", linea):
            bloque: list[str] = []
            j = i - 1
            # (A name can sit a blank line above its "Formato:".)
            if j > 0 and not lineas[j] and not re.match(r"^\d+$", lineas[j - 1]):
                j -= 1
            while j >= 0 and lineas[j] and not re.match(r"^\d+$", lineas[j]) \
                    and not re.match(r"(?i)^(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o$", lineas[j]):
                bloque.insert(0, lineas[j])
                j -= 1
            practica = next((b for b in bloque if re.match(r"(?i)^pr[áa]ctica docente\s+[IV]+\b", b)), None)
            titulo = practica or " ".join(bloque)
            if titulo and len(titulo.split()) <= 16:
                materias.append((titulo, anio))
    return materias


def plan_carga_horaria(texto: str, solo_numeradas: bool = False) -> list[tuple[str, int]]:
    """A Province of Buenos Aires design of a tecnicatura superior (Enfermería,
    Tiempo Libre y Recreación): each unit a heading in capitals over its
    "Carga horaria: 32 horas" (or "TIEMPO LIBRE Y RECREACIÓN - Carga horaria: 2
    horas"), under its year ("PRIMER AÑO"). The overview of the structure that
    comes first has no such line, and the prose's "carga horaria total" no colon.
    With `solo_numeradas`, only the numbered units count: Radiología also heads each
    "trayecto" ("RADIOLÓGICAS ESPECIALES - Carga Horaria: 128 horas") and says which
    units make it up ("Integrado por la unidad curricular ..."), and neither is a unit."""
    # (Biotecnología's "13. BIOÉTICA - Carla horaria: 2" misspells it.)
    lineas = [re.sub(r"(?i)(\d\.\s.*?[-–]\s*)carla(\s+horaria)", r"\1carga\2", clean_text(l.replace("\f", "")))
              for l in texto.splitlines()]
    # A numbered heading wrapped over two lines ("17. Práctica Profesionalizante 2: ... - Carga" /
    # "horaria: 3 (tres) módulos") is one.
    for i in range(len(lineas) - 1):
        if re.match(r"^\d{1,2}\.\s", lineas[i]) and not re.search(r"(?i)carga horaria\s*:", lineas[i]) \
                and re.search(r"(?i)^horaria\s*:|^[^.]{0,60}[-–]\s*carga horaria\s*:", lineas[i + 1]):
            lineas[i], lineas[i + 1] = f"{lineas[i]} {lineas[i + 1]}", ""
    # ... or an upper-case one that breaks before "- Carga" ("PRÁCTICAS PROFESIONALIZANTES II: Planificación
    # de Proyectos Recreativos - Carga" / "horaria: 4 horas") or inside its title ("... Implementación de
    # Proyectos" / "Recreativos - Carga horaria: 4").
    for i in range(len(lineas) - 1):
        if re.match(r"^[A-ZÁÉÍÓÚÑ]{4,}\b[^:]{0,40}:", lineas[i]) and not re.search(r"(?i)carga", lineas[i]) \
                and re.match(r"(?i)^\S+(?:\s\S+){0,3}\s*-\s*carga horaria\s*:", lineas[i + 1]):
            lineas[i], lineas[i + 1] = f"{lineas[i]} {lineas[i + 1]}", ""
        elif re.match(r"^[A-ZÁÉÍÓÚÑ]{4,}\b.*\s-\s*carga$", lineas[i], re.I) and re.match(r"(?i)^horaria\s*:", lineas[i + 1]):
            lineas[i], lineas[i + 1] = f"{lineas[i]} {lineas[i + 1]}", ""
    materias: list[tuple[str, int]] = []
    anio = 0
    for i, linea in enumerate(lineas):
        ano = re.match(r"(?i)^(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o$", linea)
        if ano:
            anio = _ANIO_INDICE[ano.group(1).lower()]
            continue
        # (Turismo heads its years "1ER AÑO", "2DO AÑO".)
        ano = re.match(r"(?i)^([1-5])\s*(?:er|do|ro|to)\s+a[ñn]o$", linea)
        if ano:
            anio = int(ano.group(1))
            continue
        mismo = re.match(r"^(.+?)\s*[-–.]\s*carga horaria\s*:", linea, re.I)
        if not mismo:
            # (A numbered unit may drop the colon: "13. Derecho Comercial – Carga horaria 2 (dos) módulos".)
            mismo = re.match(r"^(\d{1,2}\.\s+.+?)\s*[-–]\s*carga horaria\s+\d", linea, re.I)
        # (Psicopedagogía writes "Carga Horaria: 64 HS" and "96HS" in its fourth year.)
        if not anio or not (mismo or re.match(r"(?i)^carga horaria\s*:\s*\d+\s*(?:horas?|hs)\b", linea)):
            continue
        # (A heading wrapped over two lines leaves its tail, "Recreativos - Carga horaria: 4", alone.)
        # (Numbered units, "1. Fundamentos de Matemática para Seguridad - Carga horaria: ...", are whole.)
        numerada = mismo and re.match(r"^\d{1,2}\.\s+\S", mismo.group(1))
        if mismo and not numerada and not mismo.group(1).split()[0].isupper():
            continue
        if solo_numeradas and not numerada:
            continue
        titulo = mismo.group(1) if mismo else _titulo_de_unidad(lineas, i)
        titulo = re.sub(r"^\d{1,2}\.\s+", "", titulo)
        if titulo.isupper() or mismo:
            titulo = _ROMANO_FINAL.sub(lambda m: m.group(1).upper(), titulo[:1] + titulo[1:].lower())
        if titulo and not titulo.endswith(":") and len(titulo.split()) <= 16 \
                and not re.match(r"(?i)^(campos? de|total|edi$)", titulo):
            _agregar(materias, titulo, anio)
    vistas: set[str] = set()
    unicas = []
    for nombre, a in materias:
        if comparison_key(nombre) not in vistas:
            vistas.add(comparison_key(nombre))
            unicas.append((nombre, a))
    return desde_el_primero(unicas)


def _con_tilde(palabra: str, acentuadas: dict[str, str]) -> str:
    """The word with the accent the document gives it, keeping its first letter's case
    (and its Roman figure and punctuation)."""
    partes = re.fullmatch(r"(\W*)(\w+)(\W*)", palabra)
    if not partes or re.fullmatch(r"[IVX]+", partes.group(2)) or partes.group(2).lower() != comparison_key(partes.group(2)):
        return palabra
    nucleo = partes.group(2)
    acentuada = acentuadas.get(comparison_key(nucleo), nucleo.lower()).lower()
    if nucleo[:1].isupper():
        acentuada = acentuada.capitalize()
    return partes.group(1) + acentuada + partes.group(3)


def plan_carga_horaria_con_tildes(texto: str) -> list[tuple[str, int]]:
    """A Province of Buenos Aires design of a tecnicatura superior whose unit
    headings are set in capitals without accents ("PSICOLOGIA DEL DESARROLLO I"),
    read as `plan_carga_horaria` does, with the accents the document itself gives
    the same words elsewhere (its structure tables: "Psicología del desarrollo I"),
    and the practice units under their plain names: "PRACTICA PROFESIONAL II- EJE
    INTRODUCCION AL DIAGNOSTICO PSICOPEDAGOGICO" is the structure's "Práctica
    Profesional II"."""
    acentuadas: dict[str, str] = {}
    for palabra in re.findall(r"[A-Za-zÁÉÍÓÚÑáéíóúñÜü]+", texto or ""):
        if re.search("[áéíóúü]", palabra):
            acentuadas.setdefault(comparison_key(palabra), palabra)
    materias = []
    for nombre, anio in plan_carga_horaria(texto):
        practica = re.match(r"(?i)^pr[aá]ctica profesional\s+(\d|[ivx]+)\b", nombre)
        if practica:
            numero = {"1": "I", "2": "II", "3": "III", "4": "IV"}.get(practica.group(1), practica.group(1).upper())
            nombre = f"Pr\u00e1ctica Profesional {numero}"
        else:
            nombre = " ".join(_con_tilde(palabra, acentuadas) for palabra in nombre.split())
        materias.append((nombre[:1].upper() + nombre[1:], anio))
    return materias


def plan_estructura_numerada(texto: str) -> list[tuple[str, int]]:
    """A Catamarca design of a tecnicatura superior (``pdftotext -layout``): its
    "Estructura Curricular" a table per year headed "N° ID 1° Año", a row per
    unit: its number, its name, then its hours by term. A name wrapped over two
    lines has its first part alone above the numbered row ("Práctica Hospitalaria
    en  Fundamentos de" / "13  Enfermería y Comunitaria  6  6  192"). The table
    ends at "Régimen de correlatividades", whose tables repeat the units."""
    materias: list[tuple[str, int]] = []
    anio, previa = 0, ""
    fin = re.search(r"(?i)^\s*r[ée]gimen\s+de\s+correlatividades", texto or "", re.M)
    for linea in (texto or "")[:fin.start() if fin else None].splitlines():
        linea = linea.replace("\f", "").rstrip()
        cabecera = re.match(r"^\s*N[°º]\s+ID\s+([1-5])[°º]\s*A[ñn]o\b", linea)
        if cabecera:
            anio, previa = int(cabecera.group(1)), ""
            continue
        if not anio:
            continue
        fila = re.match(r"^\s*(\d{1,2})\s+(\S.*?)(?:\s{2,}\d+)*\s*$", linea)
        if fila:
            nombre = f"{previa} {fila.group(2)}".strip() if previa else fila.group(2)
            _agregar(materias, nombre, anio)
            previa = ""
        elif linea.strip() and not re.match(r"(?i)^\s*(horas semanales|tecnicatura superior)", linea):
            previa = clean_text(linea)
    return desde_el_primero(materias)


def plan_mapa_curricular_numerado(texto: str) -> list[tuple[str, int]]:
    """A Mendoza design of 2023 (``pdftotext -layout``): its "Resumen de
    cantidad de Unidades Curriculares" gives the units of each year (the six
    counts of the row, not its "Total", which the design mistypes) and its
    "Mapa curricular" lists them, in order, as "NN- Name" with the format,
    term and hours to the right and a wrapped name on the next lines. The year
    of a unit is where it falls in that count; if the units listed are not
    those counted, nothing is read."""
    texto = texto or ""
    cuentas = [sum(int(n) for n in fila.group(2).split())
               for fila in re.finditer(r"(?m)^\s*([1-5])[°º]\s+((?:\d+\s+){6})\S+\s*$", texto)]
    inicio = re.search(r"(?im)^\s*3\.3\.?\s*Mapa curricular", texto)
    if not cuentas or not inicio:
        return []
    formatos = {"módulo", "módulo-", "taller", "seminario", "seminari", "o", "taller-", "módulo-taller",
                "taller-módulo", "seminario-taller", "módulo - taller"}
    unidades: list[str] = []
    abierta = False
    for linea in texto[inicio.end():].splitlines():
        linea = linea.replace("\f", "").rstrip()
        if re.search(r"Unidad Curricular|^\s*Cant\.|^\s*\d+\.\s+[A-ZÁÉÍÓÚ]{3}", linea):
            break
        linea = re.sub(r"^\s*(?:(?:FG|FE|PP|[1-5][°º])\s+)*(?:FG|FE|PP|[1-5][°º])?(?=\s|$)", "", linea)
        fila = re.match(r"^\s*(\d{1,2})\s*[-–]\s*(\S.*)$", linea)
        resto = fila.group(2) if fila else linea
        trozo = re.split(r"\s{2,}", resto.strip())[0]
        if fila:
            unidades.append(trozo)
            abierta = True
        elif abierta and trozo and trozo.lower() not in formatos and not re.fullmatch(r"[\d\W]+|[ACac]", trozo):
            unidades[-1] = f"{unidades[-1]} {trozo}"
        elif abierta and trozo.lower() in formatos | {""}:
            continue
    if sum(cuentas) != len(unidades):
        return []
    materias: list[tuple[str, int]] = []
    desde = 0
    for anio, cantidad in enumerate(cuentas, 1):
        for nombre in unidades[desde:desde + cantidad]:
            _agregar(materias, clean_text(nombre), anio)
        desde += cantidad
    return desde_el_primero(materias)


def plan_indice_por_anio(texto: str) -> list[tuple[str, int]]:
    """A Chaco design (``pdftotext -layout``) whose index lists the units by
    year: a heading ("1° AÑO", "Segundo año"), then a line per unit, its name
    and its page ("Pedagogía ........ 20"; the page may be missing). The index ends at the first line
    that is none of those (the next section's title); a stray number in the
    page column ("Geografía Económica   3   63") is not part of the name."""
    materias: list[tuple[str, int]] = []
    anio = 0
    for linea in (texto or "").splitlines():
        linea = linea.replace("\f", "").rstrip()
        if not re.search(r"\w", linea):
            continue
        cabecera = re.match(r"(?i)^\s*(?:\d[°º]|primer|segundo|tercer|cuarto|quinto)\s*a[ñn]o\s*$", linea)
        if cabecera:
            if materias and anio_de(linea) != anio + 1 and anio_de(linea) != anio:
                break
            anio = anio_de(linea) or 0
            continue
        if not anio:
            continue
        # A name over dotted leaders (its page may fall on a line of its own),
        # or a name and its page.
        fila = (re.match(r"^\s*(\S.*?)\s*[.…]{3,}", linea)
                or re.match(r"^\s*(\S.*?)(?:\s+\d{1,2})?\s{2,}\d{1,3}\s*$", linea))
        if fila and re.search(r"[^\W\d_]{3}", fila.group(1)):
            _agregar(materias, clean_text(fila.group(1)), anio)
        elif re.match(r"^\s*\d{1,3}\s*$", linea) or (anio == 1 and not materias):
            continue
        else:
            break
    return desde_el_primero(materias)


def plan_denominacion_ubicacion(texto: str) -> list[tuple[str, int]]:
    """Mendoza's 2025 designs: each unit opens "Denominación: 7. Name" (the name
    may run on to the next line) and, a few lines on, gives "Ubicación en el
    mapa curricular" (or "… en el diseño curricular", "Localización …"): the
    year. Unlike `plan_formato_ubicacion` it does not rely on the "Formato"
    line, which a page break can push far from the heading."""
    lineas = [clean_text(l.replace("\f", "")) for l in texto.splitlines()]
    materias: list[tuple[str, int]] = []
    for i, linea in enumerate(lineas):
        cabeza = re.match(r"(?i)^denominaci[óo]n\s*:\s*(\d{1,2})\s*[-–.]\s*(\D.*)$", linea)
        if not cabeza:
            continue
        nombre = cabeza.group(2).strip()
        siguientes = [l for l in lineas[i + 1:i + 14] if l and not re.fullmatch(r"\d{1,3}", l)]
        # The name continues until the first labelled line.
        if siguientes and not re.match(r"(?i)^[\w ]+:\s", siguientes[0]):
            nombre += " " + siguientes[0]
        ano = next((re.search(r"(?i)\b(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o\b", l) for l in siguientes
                    if re.match(r"(?i)^(?:ubicaci[óo]n|localizaci[óo]n) en el (?:mapa|dise[ñn]o) curricular\s*:", l)), None)
        letras = [c for c in nombre if c.isalpha()]
        if not ano or len(letras) < 4:
            continue
        if sum(c.isupper() for c in letras) >= 0.8 * len(letras):
            nombre = nombre[:1] + nombre[1:].lower()
            # A lowered numeral ("Geografía física ii") is still a numeral.
            nombre = re.sub(r"(?<=\s)(?:i{1,3}|iv|v)$", lambda m: m.group().upper(), nombre)
        materias.append((nombre, _ANIO_INDICE[ano.group(1).lower()]))
    vistas: set[str] = set()
    unicas = []
    for nombre, anio in materias:
        if comparison_key(nombre) not in vistas:
            vistas.add(comparison_key(nombre))
            unicas.append((nombre, anio))
    return unicas


def plan_campos_y_descriptores(texto: str) -> list[tuple[str, int]]:
    """Mendoza's Técnico Profesional designs of 2026 (Tecnicatura en
    Administración de Empresas): the names come from the table "Organización
    curricular por campos de formación" (one unit per line, then its format and
    hours), the year from the descriptors, where each unit opens a line
    "7. Name:" under "PRIMER AÑO" / "SEGUNDO AÑO" / "TERCER AÑO"."""
    lineas = [clean_text(l.replace("\f", "")) for l in texto.splitlines()]
    nombres: dict[str, str] = {}
    for linea in lineas:
        fila = re.match(r"^(?:[A-ZÁÉÍÓÚ]{4,}\s+)?(\D{6,}?)\s+(?:M[óo]dulo|Taller|Seminario|Asignatura|Pr[áa]ctica)\s+\d+\s+\d+$", linea)
        if fila:
            nombres.setdefault(comparison_key(fila.group(1)), fila.group(1).strip())
    anio, materias, vistas = 0, [], set()
    for linea in lineas:
        cabeza = re.fullmatch(r"(?i)(primer|segundo|tercer|cuarto)\s+a[ñn]o", linea)
        if cabeza:
            anio = _ANIO_INDICE[cabeza.group(1).lower()]
            continue
        titulo = re.match(r"^\d{1,2}\s*\.\s*(\D+?)\s*:?$", linea)
        clave = comparison_key(titulo.group(1)) if titulo else ""
        if anio and clave in nombres and clave not in vistas:
            vistas.add(clave)
            materias.append((nombres[clave], anio))
    return materias if len(materias) == len(nombres) else []


def plan_descriptores_en_mayusculas(texto: str) -> list[tuple[str, int]]:
    """Mendoza's Técnico Profesional designs of 2025 (Tecnicatura en Enología e
    Industrias Frutihortícolas): the table of units wraps its names over
    several lines, so the names come from the descriptors, whose headings
    are "7. QUÍMICA ORGÁNICA" under "PRIMER AÑO" / "SEGUNDO AÑO" /
    "TERCER AÑO"; they are written in sentence case. The units are numbered
    from 1 without gaps, and the reading stops at the correlativities."""
    anio, materias, esperado = 0, [], 1
    for linea in (clean_text(l.replace("\f", "")) for l in texto.splitlines()):
        if re.match(r"(?i)^(?:\d+\.\s*)?R[ÉE]GIMEN DE CORRELATIVIDADES", linea):
            break
        cabeza = re.fullmatch(r"(primer|segundo|tercer|cuarto)\s+AÑO", linea, re.I)
        if cabeza and linea.isupper():
            anio = _ANIO_INDICE[cabeza.group(1).lower()]
            continue
        titulo = re.fullmatch(r"(\d{1,2})\s*\.\s*([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ ,]{3,})", linea)
        if anio and titulo and int(titulo.group(1)) == esperado:
            palabras = titulo.group(2).lower().split()
            nombre = " ".join(w.upper() if re.fullmatch(r"i{1,3}|iv", w) else w for w in palabras)
            materias.append((nombre[0].upper() + nombre[1:], anio))
            esperado += 1
    return materias


def plan_formato_ubicacion(texto: str) -> list[tuple[str, int]]:
    """A Province of Buenos Aires design of 2017 on (Profesorado de Inglés;
    the Técnico Profesional ones of 2023): each unit a heading ("Pedagogía",
    or "Denominación: Pedagogía") over its "Formato:", whose "Ubicación en
    el Diseño Curricular: Campo … – Primer año" (or "1° año") a few lines
    below gives its year."""
    lineas = [clean_text(l.replace("\f", "")) for l in texto.splitlines()]
    materias: list[tuple[str, int]] = []
    for i, linea in enumerate(lineas):
        # "Formato:" (Buenos Aires), "Tipo de Unidad Curricular:" (Tucumán).
        if not re.match(r"(?i)^(?:formato(?: curricular)?|tipo de unidad curricular)\s*:", linea):
            continue
        siguientes = [l for l in lineas[i + 1:i + 30] if l and not _PIE_DISENO.match(l)][:5]
        # Mendoza: "Ubicación en el mapa curricular: 1° Año" above its "Formato"
        # (and then the one below is the next unit's).
        ubicacion = next((l for l in lineas[max(0, i - 4):i]
                          if re.match(r"(?i)^ubicaci[óo]n en el (?:mapa|dise[ñn]o) curricular\s*:", l)), "")
        ubicacion = ubicacion or next((l for l in siguientes if re.match(
            r"(?i)^ubicaci[óo]n (?:sugerida )?en (?:el )?(?:dise[ñn]o|plan de estudios?)", l)), "")
        # Neuquén: "Año: Primero".
        ordinal = next((re.match(r"(?i)^a[ñn]o\s*:\s*(primer|segund|tercer|cuart)o?\b", l) for l in siguientes
                        if re.match(r"(?i)^a[ñn]o\s*:\s*(primer|segund|tercer|cuart)o?\b", l)), None)
        if not ubicacion and ordinal:
            ubicacion = {"primer": "1", "segund": "2", "tercer": "3", "cuart": "4"}[ordinal.group(1).lower()] + " año"
        ano = re.search(r"(?i)\b(primer|segundo|tercer|cuarto|quinto|[1-5])(?:er|do|ro|to)?\.?\s*[°º]?\s*a[ñn]o\b",
                        ubicacion)
        titulo = _titulo_de_unidad(lineas, i)
        if re.match(r"(?i)^(?:r[ée]gimen|ubicaci[óo]n)\b", titulo):
            # A blank line between the unit's "Denominación:" and its other
            # labels (Mendoza): the name is the labelled line further up.
            k = next((k for k in range(i - 1, max(-1, i - 9), -1)
                      if re.match(r"(?i)^denominaci[óo]n\s*:", lineas[k])), None)
            partes = []
            # Its name may run on to the next line, up to a blank or a label.
            while k is not None and k < i and lineas[k] and (not partes or not re.match(r"(?i)^[\w ]+:\s", lineas[k])):
                partes.append(lineas[k])
                k += 1
            titulo = " ".join(partes)
        titulo = re.sub(r"(?i)^(?:denominaci[óo]n|unidad curricular)\s*:\s*", "", titulo)
        # Tucumán numbers a unit by its field and place ("F G 1. 1 - PEDAGOGÍA",
        # "FE 3.1ALFABETIZACIÓN", "FPP 4.1. PRÁCTICA ..."); its institutional
        # spaces ("EDI (ver recomendaciones temáticas)") are not units.
        titulo = re.sub(r"(?i)^f\s?(?:g|e|pp)\.?\s*\d+\s*\.\s*\d+(?:\s*,\s*\d+)*(?:\s*y\s*\d+)?\s*[.\-–]?\s*",
                        "", titulo)
        titulo = titulo[:1].upper() + titulo[1:]
        if re.match(r"(?i)^edi\b", titulo):
            continue
        # A heading numbered as the document's section ("6.2.1.3 Pedagogía")
        # or by its year ("1° AÑO PEDAGOGÍA"): the year must be the one its
        # "Ubicación" gives, or the unit is not taken.
        titulo = re.sub(r"^\d+(?:\.\d+)+\s+", "", titulo.strip())
        # Numbered in the map's order: "01 - Pensamiento Filosófico" (Mendoza).
        titulo = re.sub(r"^\d{1,2}\s*[-–.]\s*(?=\D)", "", titulo)
        prefijo = re.match(r"(?i)^([1-5])\s*[°º]\s*a[ñn]o\s+", titulo)
        if prefijo:
            titulo = titulo[prefijo.end():]
            titulo = _ROMANO_FINAL.sub(lambda m: m.group(1).upper(), titulo[:1].upper() + titulo[1:])
            if ano and (ano.group(1) if ano.group(1).isdigit() else str(_ANIO_INDICE[ano.group(1).lower()])) != prefijo.group(1):
                continue
        letras = [c for c in titulo if c.isalpha()]
        if len(letras) < 4:
            continue
        if sum(c.isupper() for c in letras) >= 0.8 * len(letras):
            titulo = _ROMANO_FINAL.sub(lambda m: m.group(1).upper(), titulo[:1] + titulo[1:].lower())
        if ano and titulo and len(titulo.split()) <= 25 and not titulo.endswith(":") \
                and not re.match(r"(?i)^(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o\b", titulo):
            clave = ano.group(1).lower()
            materias.append((titulo, int(clave) if clave.isdigit() else _ANIO_INDICE[clave]))
    vistas: set[str] = set()
    unicas = []
    for nombre, anio in materias:
        if comparison_key(nombre) not in vistas:
            vistas.add(comparison_key(nombre))
            unicas.append((nombre, anio))
    return unicas



def plan_listas_sfe(texto: str) -> list[tuple[str, int]]:
    """A Province of Santa Fe design (Profesorados de Educación Inicial and
    Primaria, Res. 528/09 and 529/09): each field lists its units by year,
    "Primer Año:" (or "… que se desarrollarán en el Primer Año de la
    carrera son:") over lines "− Pedagogía.". A unit the structure table
    marks "*" is an experimental space the Ministry says not to offer
    ("Movimiento y Cuerpo I*"), and is left out."""
    lineas = [clean_text(l.replace("\f", "")) for l in texto.splitlines()]
    no_ofrecer = {comparison_key(m.group(1)) for m in re.finditer(r"([A-ZÁÉÍÓÚ][\wáéíóúñ ]{3,60}?)\*", texto)}
    materias: list[tuple[str, int]] = []
    anio = 0
    for i, linea in enumerate(lineas):
        ano = re.match(r"(?i)^(primer|segundo|tercer|cuarto)\s+a[ñn]o\s*:?$", linea)
        cabeza = re.search(r"(?i)\b(primer|segundo|tercer|cuarto)\s+a[ñn]o\b.*\bson\s*:$",
                           (lineas[i - 1] + " " + linea) if i else linea)
        if ano or (cabeza and linea.endswith(":")):
            anio = _ANIO_INDICE[(ano or cabeza).group(1).lower()]
            continue
        item = re.match(r"^[−–-]\s+(.+?)\.?$", linea)
        if anio and item:
            nombre = item.group(1).strip()
            if not re.fullmatch(r"[\d\s-]+", nombre) and comparison_key(nombre) not in no_ofrecer \
                    and not nombre.endswith(",") and len(nombre.split()) <= 12:
                materias.append((nombre, anio))
        elif linea and not item:
            anio = 0
    vistas: set[str] = set()
    unicas = []
    for nombre, anio_ in materias:
        if comparison_key(nombre) not in vistas:
            vistas.add(comparison_key(nombre))
            unicas.append((nombre, anio_))
    return unicas


_ROMANO_FINAL = re.compile(r"\b(i{1,3}|iv|v)\b(?=[:\s.]|$)")


def plan_codigos_salta(texto: str) -> list[tuple[str, int]]:
    """A Province of Salta design (Profesorados de Educación Inicial and
    Primaria, Res. 537 and 538 of 2009): its index lists each unit under
    "9. CAMPOS DE LA FORMACIÓN" with a code whose first figure is its year
    ("2.13 PEDAGOGÍA ..... 88"); a name the index wraps runs on to the line
    that ends in its page. The plan's table ("2.13 Materia Pedagogía 5")
    gives the same names in their own case, and the units the index leaves
    out. The elective slot ("Propuesta variable o complementaria") is not a
    unit."""
    lineas = [clean_text(l.replace("\f", "")) for l in texto.splitlines()]
    inicio = next((i for i, l in enumerate(lineas) if re.match(r"^9\.\s*CAMPOS DE LA FORMACI[ÓO]N\b.*\.{3,}", l)), None)
    if inicio is None:
        return []
    fin = next((i for i in range(inicio + 1, len(lineas)) if re.match(r"^1\d\.\s", lineas[i])), len(lineas))
    indice: dict[str, str] = {}
    i = inicio + 1
    while i < fin:
        codigo = re.match(r"^([1-5]\.\d{2})\s+(.+)$", lineas[i])
        if codigo:
            nombre = codigo.group(2)
            if not re.search(r"\.{3,}\s*\d*$", nombre) and i + 1 < fin and lineas[i + 1] \
                    and not re.match(r"^[1-5]\.\d{2}\s|^\d\.\d\s", lineas[i + 1]) and lineas[i + 1].isupper():
                nombre += " " + lineas[i + 1]
                i += 1
            nombre = re.sub(r"[\s.…]*\d*$", "", nombre).strip().rstrip("*").strip()
            letras = [c for c in nombre if c.isalpha()]
            if letras and sum(c.isupper() for c in letras) >= 0.8 * len(letras):
                nombre = _ROMANO_FINAL.sub(lambda m: m.group(1).upper(), nombre[:1] + nombre[1:].lower())
            indice.setdefault(codigo.group(1), nombre)
        i += 1
    tabla: dict[str, str] = {}
    for linea in lineas[fin:]:
        fila = re.match(r"^([1-5]\.\d{2})\s+(?:Materia|Taller|Seminario(?:\s*-?\s*Taller)?|Semin\.?-?|Trabajo)\s+"
                        r"(.+?)\**\s+\d+\**(?:\s+\d+)*$", linea)
        if fila and not _CONECTOR_FINAL.search(fila.group(2)) and not fila.group(2).endswith(":"):
            tabla.setdefault(fila.group(1), fila.group(2).strip().rstrip("*").strip())
    materias = []
    for codigo in sorted(set(indice) | set(tabla), key=lambda c: (int(c[0]), c)):
        nombre = indice.get(codigo)
        propia = tabla.get(codigo)
        if propia and (nombre is None or comparison_key(propia) == comparison_key(nombre)):
            nombre = propia
        if nombre and not re.match(r"(?i)^propuesta variable", nombre):
            materias.append((nombre, int(codigo[0])))
    vistas: set[str] = set()
    unicas = []
    for nombre, anio in materias:
        if comparison_key(nombre) not in vistas:
            vistas.add(comparison_key(nombre))
            unicas.append((nombre, anio))
    return unicas


def plan_estructura_jujuy(texto: str) -> list[tuple[str, int]]:
    """Jujuy's designs (Profesorado de Educación Primaria): an "ESTRUCTURA
    CURRICULAR" table of numbered units ("7  Esp  <name>  Taller  4"), each
    year closed by its "TOTAL HORAS 1º AÑO". A unit whose name the table set
    over two lines leaves its own row without one: the name is the line
    above it and the line below it ("Problemática Contemporánea de la" /
    "Educación Primaria"). The institution's optional spaces ("Opción
    Institucional I") are not units of the plan."""
    lineas = texto.replace("\f", "\n").splitlines()
    inicio = next((i for i, l in enumerate(lineas) if re.search(r"ESTRUCTURA CURRICULAR", l)), None)
    cabecera = next((i for i in range(inicio or 0, len(lineas)) if "UNIDAD CURRICULAR" in lineas[i] and "Formato" in lineas[i]), None)
    if inicio is None or cabecera is None:
        return []
    x_nombre = lineas[cabecera].index("UNIDAD CURRICULAR") - 18
    x_formato = lineas[cabecera].index("Formato") - 2
    fila = re.compile(r"^\s*(\d{1,2})\s+(?:Gral|Esp|P\s*Prof)?\b")

    def nombre_en(linea: str) -> str:
        parte = linea[x_nombre:x_formato] if len(linea) > x_nombre else ""
        parte = re.sub(r"^\s*(?:\d{1,2}\s+)?(?:Gral|Esp|P\s*Prof|Prof)\b", "", parte)
        parte = re.sub(r"\s{2,}\d+\s*$", "", parte)
        return clean_text(parte)

    unidades: list[list[Any]] = []
    pendientes: list[list[Any]] = []
    usadas: set[int] = set()
    materias: list[tuple[str, int]] = []
    for i in range(cabecera + 1, len(lineas)):
        linea = lineas[i]
        total = re.search(r"TOTAL HORAS\s+(\d)\s*[º°]?\s*A[ÑN]O", linea)
        if total:
            for u in pendientes:
                if u[1] and not re.match(r"(?i)opci[óo]n institucional", u[1]):
                    materias.append((u[1], int(total.group(1))))
            pendientes = []
            if total.group(1) == "4" or not any(fila.match(l) for l in lineas[i + 1:i + 30]):
                break
            continue
        if fila.match(linea):
            propio = nombre_en(linea)
            if not propio:
                # Each piece of a wrapped name belongs to one row only.
                arriba = next((j for j in range(i - 1, max(i - 3, cabecera), -1)
                               if fila.match(lineas[j]) or (j not in usadas and nombre_en(lineas[j]))), None)
                abajo = next((j for j in range(i + 1, min(i + 4, len(lineas)))
                              if fila.match(lineas[j]) or "TOTAL" in lineas[j]
                              or (j not in usadas and nombre_en(lineas[j]))), None)
                partes = []
                for j in (arriba, abajo):
                    if j is not None and not fila.match(lineas[j]) and "TOTAL" not in lineas[j]:
                        partes.append(nombre_en(lineas[j]))
                        usadas.add(j)
                propio = clean_text(" ".join(partes))
            unidad = [int(fila.match(linea).group(1)), propio]
            unidades.append(unidad)
            pendientes.append(unidad)
    return materias


def plan_ungs(html: str) -> list[tuple[str, int]]:
    """UNGS: the plan's table has every subject and no year; the career's
    itinerary (on the same page, under "Itinerario") lays the subjects out by
    semester, a number in a heading beside a list (semesters 1 to 3 the first
    year, see below). The itinerary for a student starting in the first semester is
    the one read; the one starting in the second shifts every subject by a
    term. Where a page has two itineraries (an old plan and the current one),
    the first is the current."""
    soup = BeautifulSoup(html or "", "html.parser")
    tablas = soup.find_all("table")
    # Some careers publish only the itinerary for a student starting in the
    # second semester (Sistemas de Información Geográfica): its semester 1 is
    # the second half of the first year.
    for patron in (r"(?i)iniciando la carrera en el primer", r"(?i)iniciando la carrera en el segundo"):
        materias: list[tuple[str, int]] = []
        for tabla in tablas:
            if not re.search(patron, _texto(tabla)):
                continue
            for fila in tabla.find_all("tr"):
                celdas = fila.find_all("td")
                for i, celda in enumerate(celdas):
                    numero = re.fullmatch(r"\d{1,2}", _texto(celda.find(["h1", "h2", "h3", "h4"])))
                    if not numero or i + 1 >= len(celdas):
                        continue
                    # The first semester is the initial workshops: a five-year
                    # degree runs to an eleventh, a three-year tecnicatura to a
                    # seventh. Semesters 1 to 3 are the first year, then two a
                    # year, whichever half of the year the student starts in.
                    anio = max(1, int(numero.group(0)) // 2)
                    for item in celdas[i + 1].find_all("li"):
                        # Several subjects in one item, one per line:
                        # "Taller de Radio I<br/>Planificación y evaluación…"
                        # (Comunicación).
                        # A name wrapped at a line break ("…Sistemas de<br/>Información
                        # Geográfica", Ecología) goes on after a word that
                        # cannot end it, or into a line in lower case.
                        nombres: list[str] = []
                        for linea in item.get_text("\n").split("\n"):
                            linea = clean_text(linea).strip()
                            if not linea:
                                continue
                            if nombres and (re.search(r"(?i)\b(de|del|la|las|los|el|y|e|en|a|con|para|por)$", nombres[-1])
                                            or linea[:1].islower()):
                                nombres[-1] += " " + linea
                            else:
                                nombres.append(linea)
                        for nombre in nombres:
                            _agregar(materias, nombre, anio)
            break
        if materias:
            return desde_el_primero(materias)
    # A page without an itinerary (Sociología): its plan's table, the first
    # headed "Asignaturas" (not the pool of electives, which says each one's
    # "Modalidad"), every subject without its year.
    for tabla in tablas:
        filas = tabla.find_all("tr")
        encabezado = [_texto(c) for c in filas[0].find_all(["td", "th"])] if filas else []
        if not encabezado or encabezado[0] != "Asignaturas" or "Modalidad" in encabezado:
            continue
        leidas: list[tuple[str, int]] = []
        for fila in filas[1:]:
            celdas = fila.find_all(["td", "th"])
            if celdas and _texto(celdas[0]):
                # (_agregar keeps only a subject with its year: one for all, then none.)
                _agregar(leidas, _texto(celdas[0]), 1)
        return [(nombre, None) for nombre, _ in leidas]  # type: ignore[misc]
    return []


def plan_forestales_unam(html: str) -> list[tuple[str, int]]:
    """UNaM Forestales: one table, each year a row of its own ("PRIMER AÑO:")
    over the rows of its subjects, each its number, its name and its term
    ("5 | Introducción a las Ciencias Forestales | 1º Cuatr."). A row without
    a number is not in the sequence ("MI | Módulo Introductorio", the
    entrance course)."""
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    for tabla in soup.find_all("table"):
        anio = None
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            llenas = [c for c in celdas if c]
            if len(llenas) == 1 and anio_de(llenas[0]):
                anio = anio_de(llenas[0])
            elif anio and len(celdas) >= 2 and re.fullmatch(r"\d{1,2}", celdas[0]) and celdas[1]:
                _agregar(materias, celdas[1], anio)
        if materias:
            break
    return desde_el_primero(materias)


_FILA_UNPAZ = re.compile(r"^(\s*)(\d{2}|\d{4})\s{2,}(\S.*?)(?:\s{2,}(?:Anual|Cuatrimestral|Bimestral|Semestral|Trimestral)\b.*)?$")


def plan_unpaz(texto: str) -> list[tuple[str, int]]:
    """UNPAZ's career brochures (``pdftotext -layout``): one table per year,
    each under its header ("Código  Asignatura  Régimen  Horas  Correlatividad")
    with the year's name beside it ("Primer año", wherever the table's
    middle falls, or just over the header), each subject its code (two digits, or four: "6001"),
    its name and its term; a name too long for its cell goes on in the line
    right below, at the name's column ("Introducción a los Procedimientos" /
    "de Quirófano"). The options of an elective slot ("35 Optativa 1" over
    "OP1. 1 – ...") are not the sequence: the slot is. The degree's lines
    ("Título intermedio", "Título") close a table. A table whose year is not
    named, or named twice, makes the plan unreadable."""
    lineas = [l for l in texto.splitlines() if l.strip() and l.strip().lower() not in {"horas", "semanales"}]
    bloques: list[dict] = []
    actual: dict | None = None
    pendiente: int | None = None
    seguida = False
    for numero, linea in enumerate(lineas):
        limpia = linea.strip()
        if re.search(r"C[óo]digo\s+Asignatura", linea):
            # The year may head the header's own line ("Tercer año   Código   Asignatura").
            delante = re.match(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o\s+C[óo]digo", limpia)
            if delante:
                pendiente = _ORDINALES[delante.group(1).lower()]
            actual = {"anios": set() if pendiente is None else {pendiente}, "filas": []}
            bloques.append(actual)
            pendiente, seguida = None, False
            continue
        nombre_del_anio = re.match(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o\b", limpia)
        if nombre_del_anio:
            anio = _ORDINALES[nombre_del_anio.group(1).lower()]
            # Just over the next table's header: that table's year.
            if numero + 1 < len(lineas) and re.search(r"C[óo]digo\s+Asignatura", lineas[numero + 1]):
                pendiente = anio
                continue
            if actual is not None:
                actual["anios"].add(anio)
            resto = limpia[nombre_del_anio.end():]
            if not resto.strip():
                continue
            linea = " " * (len(linea) - len(resto)) + resto
            limpia = linea.strip()
        if actual is None:
            continue
        if re.match(r"(?i)t[íi]tulo\b", limpia):
            actual, seguida = None, False
            continue
        fila = _FILA_UNPAZ.match(linea)
        if fila:
            nombre = re.split(r"\s{2,}", fila.group(3).strip())[0]
            actual["filas"].append([len(fila.group(1)) + len(fila.group(2)), nombre])
            seguida = True
            continue
        # The rest of a name, right below it at its column; a stray
        # prerequisite far right ("producción audiovisual I      -") is not
        # part of it.
        sangria = len(linea) - len(linea.lstrip())
        limpia = re.sub(r"\s{2,}[\d\s-]+$", "", limpia)
        if (seguida and re.match(r"[A-Za-zÁÉÍÓÚÑáéíóúñ(]", limpia)
                and actual["filas"][-1][0] < sangria <= actual["filas"][-1][0] + 12
                and not re.search(r"\s{2,}", limpia)):
            actual["filas"][-1][1] += " " + limpia
            continue
        seguida = False
    materias: list[tuple[str, int]] = []
    anterior: int | None = None
    for bloque in bloques:
        if not bloque["filas"]:
            continue
        if len(bloque["anios"]) == 0 and anterior is not None:
            # A year's second table (the page broke it; its header repeats,
            # its name does not): the year before it, as long as a year of
            # its own does not come first.
            bloque["anios"] = {anterior}
        if len(bloque["anios"]) != 1:
            return []
        anio = next(iter(bloque["anios"]))
        anterior = anio
        for _, nombre in bloque["filas"]:
            _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


_ANIO_UNSO = re.compile(r"(?i)^(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o\b")
# The table's head, repeated on each page: its columns' words.
_CABEZA_UNSO = {"asignatura", "asignaturas", "horas", "hora", "hs", "de", "del", "totales", "teóricas", "teoricas",
                "prácticas", "practicas", "régimen", "regimen", "carga", "horaria", "total", "interacción",
                "pedagógica", "trabajo", "autónomo", "estudiante", "créditos", "pre", "profesionales", "modalidad"}
_TRAMO_UNSO = re.compile(r"(?i)^(?:(?:primer|segundo)\s+cuatrimestre|anual|subtotal\b.*)$")
# What closes a year: its total, the degree it gives ("TITULO INTERMEDIO  1184 ..."),
# or a term's heading with figures, the total mislabelled (Psicopedagogía:
# "SEGUNDO CUATRIMESTRE  720  418  302").
_CIERRE_UNSO = re.compile(r"(?i)^(?:total|subtotal anual)\b|^(?:t[íi]tulo\b.*|(?:primer|segundo) cuatrimestre)\s\d+(?:\s\d+)*$")
_FIN_UNSO = re.compile(r"(?i)^(?:carga horaria total|total (?:de horas|carrera)|anexo|correlatividades$)")
_HORAS_UNSO = re.compile(r"^(\s*)(?:(\S.*?)(?:\s{2,}(?:Cuatrimestral|Anual|Bimestral))?\s{2,})?(\d+(?:\s+\d+)*)\s*$")


def plan_unso(texto: str) -> list[tuple[str, int]]:
    """UNSO's plans (``pdftotext -layout``): a table per year ("PRIMER AÑO",
    then "PRIMER CUATRIMESTRE"), a subject per row with its hours to the
    right ("Física   64   32   32", or its term before them: "Costos
    Cuatrimestral 64"), the rows mostly apart by a blank line. A name too
    long for its cell takes two lines, the hours on the first, the second or
    a line of their own between them ("Taller de búsqueda Jurídica y
    análisis" / "64 16 48" / "Jurisprudencial"); where the rows are not
    apart, a line without hours goes with the row below it, unless it goes
    on in small letters ("en Cs. Sociales") or ends the group. A number at
    the names' column is the name's ("Postproducción Audiovisual" / "1   64
    32 32"); one at the hours' column below a row with hours fell from it
    ("Legales y comerciales  36  12" / "48"). A total closes the year
    ("TOTAL ANUAL", "TOTAL", the degree's line); what follows it without a
    year of its own (the supervised practice, the final project) is not in
    a year and is left out, unless a subtotal comes after it (a total out
    of place: the Criminalística plan). The annex (prerequisites) is not the
    plan."""
    lineas = texto.replace("\f", "\n").splitlines()

    def fila_de(linea: str) -> tuple[str | None, int] | None:
        # A row's name and where its hours begin; a name of figures alone
        # is a number of the hours ("64   186   250"), or of the name.
        fila = _HORAS_UNSO.match(linea)
        if not fila:
            return None
        if fila.group(2) and not fila.group(2).isdigit():
            return fila.group(2), fila.start(3)
        return (fila.group(2), fila.start(2)) if fila.group(2) else (None, fila.start(3))

    # Where the hours begin: the leftmost hours of a row with its name.
    columna = min((f[1] for f in map(fila_de, lineas) if f and f[0] and not f[0].isdigit()), default=0)
    materias: list[tuple[str, int]] = []
    anio: int | None = None
    cerrado: int | None = None
    sueltas: list[str] = []
    bloque: list[str] = []

    def resolver() -> bool:
        partes: list[list] = []  # [name, has hours]
        for linea in bloque:
            fila = fila_de(linea)
            if fila and fila[0] and fila[0].isdigit():
                if fila[1] < columna - 8:
                    partes.append([fila[0], True])  # a number at the names' column: "1   64  32  32"
                    continue
                fila = (None, fila[1])
            if fila and fila[0] is None and partes and partes[-1][1]:
                continue  # a number of the row above, fallen below it
            nombre = (fila[0] or "") if fila else re.sub(r"\s{2,}(?:Cuatrimestral|Anual)\s*$", "", linea)
            partes.append([re.sub(r"\s+", " ", nombre.strip()), bool(fila)])
        bloque.clear()
        # Figures alone: a subtotal's, its word on the line below ("288  152  136" / "SUBTOTAL").
        if not any(nombre for nombre, _ in partes) or (anio is None and (cerrado is None or not any(h for _, h in partes))):
            return True
        nombres: list[str] = []
        pendiente: list[str] = []
        for numero, (nombre, horas) in enumerate(partes):
            if not horas:
                # The rest of the row just above: in small letters, or the group's last line.
                if (nombres and not pendiente and partes[numero - 1][1]
                        and (numero == len(partes) - 1 or re.match(r"[a-záéíóúñ(\d]", nombre))):
                    nombres[-1] += " " + nombre
                else:
                    pendiente.append(nombre)
                continue
            nombres.append(" ".join(pendiente + ([nombre] if nombre else [])))
            pendiente = []
        if pendiente or not all(nombres):
            return False
        for nombre in nombres:
            # A word the cell broke: "Georreferencia-" / "ción".
            nombre = re.sub(r"([^\W\d_])- (?=[a-záéíóúñ])", r"\1", nombre)
            if anio is not None:
                _agregar(materias, nombre, anio)
            else:
                sueltas.append(nombre)
        return True

    for linea in lineas:
        limpia = re.sub(r"\s+", " ", linea.strip())
        if not limpia or re.fullmatch(r"\d+/\d+", limpia):
            if not resolver():
                return []
            continue
        if _FIN_UNSO.search(limpia):
            break
        del_anio = _ANIO_UNSO.match(limpia)
        cabeza = not re.search(r"\d", limpia) and set(re.findall(r"[^\W\d_]+", limpia.lower())) <= _CABEZA_UNSO
        if del_anio or cabeza or _TRAMO_UNSO.match(limpia) or _CIERRE_UNSO.match(limpia):
            if not resolver():
                return []
            if del_anio:
                anio, cerrado = _ORDINALES[del_anio.group(1).lower()], None
                sueltas.clear()
            elif _CIERRE_UNSO.match(limpia):
                if anio is not None:
                    anio, cerrado = None, anio
            elif re.match(r"(?i)^subtotal\b", limpia) and cerrado is not None and sueltas:
                # A subtotal after the total: the rows between were the year's.
                for nombre in sueltas:
                    _agregar(materias, nombre, cerrado)
                sueltas.clear()
                anio, cerrado = cerrado, None
            continue
        bloque.append(linea)
    if not resolver():
        return []
    return desde_el_primero(materias)


def plan_fmed_uba(texto: str) -> list[tuple[str, int]]:
    """UBA, Medicina: the plan PDF as ``pdftotext -layout`` gives it, the
    years headed "* 2° AÑO *", each subject numbered at the left margin
    ("7. Fisiología   Cuatrimestral ...") and its name wrapped on the lines
    below it until a blank line or the next number. The other columns (how
    long it runs, its prerequisites) are cut at the first wide gap; "(Se
    realiza en el CBC)" says where, not what."""
    materias: list[tuple[str, int]] = []
    anio: int | None = None
    actual: list[str] = []

    def cerrar() -> None:
        if actual and anio:
            nombre = re.sub(r"\s*\(se realiza en el cbc\)", "", " ".join(actual), flags=re.I)
            _agregar(materias, nombre, anio)
        actual.clear()

    for linea in (texto or "").splitlines():
        encabezado = re.search(r"\*\s*(\d)\s*[°º]?\s*AÑO\s*\*", linea, re.I)
        if encabezado:
            cerrar()
            anio = int(encabezado.group(1))
            continue
        izquierda = re.split(r"\s{3,}", linea.strip())[0] if linea.strip() else ""
        numero = re.match(r"^(\d{1,2})\.\s+(\S.*)$", linea) if not linea.startswith(" ") else None
        if numero:
            cerrar()
            actual.append(re.split(r"\s{3,}", numero.group(2))[0])
        elif not linea.strip():
            cerrar()
        elif actual and not linea.startswith(" ") and not re.search(r"(?i)cuatrimestre|aprobad|regular", izquierda):
            actual.append(izquierda)
    cerrar()
    return desde_el_primero(materias)


plan_fmed_uba.respaldo = True  # its other layouts go to the general reader


def plan_uno(ruta: str) -> list[tuple[str, int]]:
    """UNO's plan PDFs, read as pdfplumber's tables: each subject a row with
    its term of study ("Cuatrimestral", "Anual"), and three cells on the
    term it is taken in, counted from the start ("5", "5-6": the fifth and
    sixth, the third year). Its name is the cell before the term of study
    (a wrapped name comes whole). A subject row without its term counted
    makes the plan unreadable."""
    import pdfplumber

    materias: list[tuple[str, int]] = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [" ".join((c or "").split()) for c in fila]
                    regimen = next((i for i, c in enumerate(celdas)
                                    if re.fullmatch(r"(?i)cuatrimestral|anual|semestral|bimestral", c)), None)
                    if regimen is None or regimen == 0 or not celdas[regimen - 1]:
                        continue
                    termino = celdas[regimen + 3] if regimen + 3 < len(celdas) else ""
                    contado = re.fullmatch(r"(\d{1,2})(?:\s*-\s*\d{1,2})?", termino)
                    if not contado:
                        return []
                    _agregar(materias, celdas[regimen - 1], (int(contado.group(1)) + 1) // 2)
    return desde_el_primero(materias)


plan_uno.ruta = True


# "1º AÑO", "Primer Año -Ciclo Inicial-", "CICLO I - 1º AÑO": a year's heading, a line of its own.
_ANIO_UNO = re.compile(r"(?i)^(?:ciclo [\wíé ]+?\s*[-–]\s*)?(?:(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o"
                       r"|(\d)\s*[º°]\s*a[ñn]o)(?:\s*-\s*ciclo [\wíé]+\s*-)?$")
# A row's code: "02069", "02-001", "02 001", "-----------" (an elective's).
_CODIGO_UNO = re.compile(r"\d{4,5}|\d{2}-\d{2,3}|-{3,}")
# Lines in the name's column that are not a subject's: the year's hours, the
# intermediate title ("Título obtenido: ANALISTA ..."), a layer laid over
# the table ("CICLO INICIAL  Hs  2432").
# An elective's slot, a row without a code.
_ELECTIVA_UNO = re.compile(r"(?i)(?:electiva|optativa)(?: [IVX\d]+)?")
_NO_ES_FILA_UNO = re.compile(r"(?i)^(?:sub)?total\b|^horas totales$|^certificaci[óo]n\b|^plan de estudios$|^t[íi]tulo\b"
                             r"|carga horaria total|^ciclo inicial$|^obtenido:|^[\d\s*°º/–-]+$|^c$")


def plan_uno_codigos(cajas: str) -> list[tuple[str, int]]:
    """UNO's plan PDFs whose table has a code per row (``-bbox-layout``):
    "CÓDIGO  ASIGNATURA" (or "MATERIA") under "1º AÑO" / "Primer Año"
    headings. A name too long for its cell wraps above, beside and below its
    code's line ("Teoría de Grupo e Intervención" / "03084 Comunitaria";
    "Acceso a la Justicia y a los Derechos" / "02080" / "en Contexto de
    Vulnerabilidad"), so each line of the name's column is the nearest
    code's; a line about as near two codes, or far from all of them inside
    the table, gives nothing. The column right of the names has one value per
    row (its "c", "1°" or hours): a row without its code (Redes' "Electiva")
    would join the row above, so a count that differs gives nothing. Notes
    above or below the table are not read."""
    materias: list[tuple[str, int]] = []
    anio = None
    for contenido in re.findall(r"<page\b.*?</page>", cajas or "", re.S):
        palabras = [(float(x0), float(y0), float(x1), float(y1), clean_text(unescape(t)))
                    for x0, y0, x1, y1, t in _PALABRA_CON_CAJA.findall(contenido)]
        renglones: dict[int, list[tuple[float, str]]] = {}
        for x0, y0, x1, y1, t in palabras:
            renglones.setdefault(round((y0 + y1) / 2), []).append((x0, t))
        titulos = []
        for y, renglon in sorted(renglones.items()):
            titulo = _ANIO_UNO.match(" ".join(t for _, t in sorted(renglon)))
            if titulo:
                titulos.append((y, _ORDINALES[titulo.group(1).lower()] if titulo.group(1) else int(titulo.group(2))))
        cabeza = next(((x0, x1, (y0 + y1) / 2) for x0, y0, x1, y1, t in palabras if t in ("ASIGNATURA", "MATERIA")), None)
        if cabeza is None:
            # (A year's heading on a page with no table: a layout this does not read.)
            if titulos:
                return []
            continue
        hx0, hx1, hy = cabeza
        siguiente = min(((x0, x1) for x0, y0, x1, y1, t in palabras
                         if abs((y0 + y1) / 2 - hy) < 8 and x0 > hx1 and t.isupper()), default=None)
        if siguiente is None:
            return []
        # The codes, left of the names ("02 001" is two words).
        izquierda_de: dict[int, list[tuple[float, float, str]]] = {}
        for x0, y0, x1, y1, t in palabras:
            if x1 < hx0 and y0 > hy - 15:
                izquierda_de.setdefault(round((y0 + y1) / 2), []).append((x0, x1, t))
        filas = []
        for y, renglon in sorted(izquierda_de.items()):
            renglon.sort()
            if re.search(r"(?<!\d)\d{2} \d{3}(?!\d)", " ".join(t for _, _, t in renglon)):
                filas.append((y, max(x1 for _, x1, _ in renglon)))
                continue
            codigos = [x1 for _, x1, t in renglon if _CODIGO_UNO.fullmatch(t)]
            if codigos:
                filas.append((y, codigos[-1]))
        if not filas:
            continue
        izquierda = max(x for _, x in filas) + 1
        # An elective's slot has no code ("Electiva", "Optativa I" in Redes):
        # a row of its own when its line has its value beside it, near the
        # coded rows. It is not a subject (``_agregar`` leaves it out).
        for y, renglon in renglones.items():
            nombre = [(x0, t) for x0, t in renglon if izquierda < x0 < siguiente[0] - 1]
            if (_ELECTIVA_UNO.fullmatch(" ".join(t for _, t in sorted(nombre)))
                    and any(siguiente[0] - 8 <= x0 <= siguiente[1] + 8 for x0, _ in renglon)
                    and 4 < min(abs(y - fy) for fy, _ in filas) < 30 and y > hy):
                filas.append((y, izquierda - 1))
        filas.sort()
        arriba, abajo = filas[0][0] - 16, filas[-1][0] + 16
        valores = sorted((y0 + y1) / 2 for x0, y0, x1, y1, t in palabras
                         if siguiente[0] - 8 <= (x0 + x1) / 2 <= siguiente[1] + 8 and arriba <= (y0 + y1) / 2 <= abajo
                         and re.fullmatch(r"\d+[°º*]?|[cx]|Anual|Semestral|Cuatrimestr(?:e|al)", t))
        # (One row's "1º Cuatrimestre" is one value; a year's "2º AÑO" over the column is none.)
        valores = [v for v in valores if all(abs(v - ty) > 3 for ty, _ in titulos)]
        valores = [v for i, v in enumerate(valores) if i == 0 or v - valores[i - 1] > 4]
        if (len(valores) != len(filas)
                or len({min(range(len(filas)), key=lambda i: abs(filas[i][0] - v)) for v in valores}) != len(filas)):
            return []
        lineas: dict[int, list[tuple[float, str]]] = {}
        for x0, y0, x1, y1, t in palabras:
            # (A term's "1º" that reaches into the name's column is not the name's.)
            if x0 > izquierda and x1 < siguiente[0] - 1 and (y0 + y1) / 2 > hy + 5 and not re.fullmatch(r"\d+[°º]", t):
                lineas.setdefault(round((y0 + y1) / 2), []).append((x0, t))
        juntas: list[tuple[int, list[tuple[float, str]]]] = []
        for y in sorted(lineas):
            if juntas and y - juntas[-1][0] < 2.5:
                juntas[-1][1].extend(lineas[y])
            else:
                juntas.append((y, list(lineas[y])))
        partes: list[list[tuple[int, str]]] = [[] for _ in filas]
        for y, linea in juntas:
            texto = " ".join(t for _, t in sorted(linea))
            if not arriba <= y <= abajo or _ANIO_UNO.match(texto) or _NO_ES_FILA_UNO.search(texto):
                continue
            cerca = sorted((abs(y - fy), i) for i, (fy, _) in enumerate(filas))
            if cerca[0][0] > 16:
                # (A note between a year's last row and the next year's table.)
                previa = max((fy for fy, _ in filas if fy < y), default=-1)
                if any(previa < ty < y for ty, _ in titulos):
                    continue
                return []
            if len(cerca) > 1 and cerca[0][0] > 0.6 * cerca[1][0]:
                return []
            partes[cerca[0][1]].append((y, texto))
        for (fy, _), parte in zip(filas, partes):
            anio_de_la_fila = next((a for ty, a in reversed(titulos) if ty < fy), anio)
            if anio_de_la_fila is None or not parte:
                return []
            _agregar(materias, " ".join(t for _, t in sorted(parte)), anio_de_la_fila)
        if titulos:
            anio = titulos[-1][1]
    return desde_el_primero(materias)


plan_uno_codigos.cajas = True  # type: ignore[attr-defined]


def plan_uno_todos(ruta: str) -> list[tuple[str, int]]:
    """UNO: the tables pdfplumber reads whole (Matemática), then the coded
    rows by position."""
    import subprocess

    return plan_uno(ruta) or plan_uno_codigos(
        subprocess.run(["pdftotext", "-bbox-layout", ruta, "-"], capture_output=True, text=True, timeout=60).stdout)


plan_uno_todos.ruta = True


def plan_eco_unrc(ruta: str) -> list[tuple[str, int]]:
    """UNRC Económicas: its current plans are PDFs of minimum contents (its
    pages still list the old plan, "No vigente"), read as pdfplumber's
    tables: a row per subject, the year and term in the first cell of the
    term's first row ("1° año- 2° cuatrimestre"), the name in capitals
    ("SISTEMAS DE INFORMACIÓN CONTABLE I"), its contents in mixed case. A
    row of contents alone goes on from the subject above."""
    import pdfplumber

    materias: list[tuple[str, int]] = []
    anio = None
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [" ".join((c or "").split()) for c in fila]
                    for celda in celdas:
                        nuevo = re.match(r"(\d)\s*[°º]\s*a[ñn]o\b", celda, re.I)
                        if nuevo:
                            anio = int(nuevo.group(1))
                    nombre = next((c for c in celdas if c and c.isupper() and re.search(r"[A-ZÁÉÍÓÚÑ]{3}", c)
                                   and not re.match(r"(?i)\d\s*[°º]\s*a[ñn]o|materia$|contenidos", c)), None)
                    if nombre and anio:
                        _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


plan_eco_unrc.ruta = True


def plan_fcf_unse(html: str) -> list[tuple[str, int]]:
    """UNSE Forestales: the career's curriculum tab, a heading per year
    ("Primer Año") over its subjects, each its code and name ("57 Botánica
    Forestal"); a subject given in two halves ("Taller I: ... (1º Parte)",
    "(2º Parte)") is one. The elective slots have no code ("Asignatura
    Optativa I (IF)") and the pool after "Optativas" is not the plan."""
    soup = BeautifulSoup(html or "", "html.parser")
    for parte in soup(["script", "style"]):
        parte.decompose()
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in soup.get_text("\n").split("\n"):
        linea = clean_text(linea).replace("\xa0", " ").strip()
        if not linea:
            continue
        nuevo = anio_de(linea)
        if nuevo:
            if materias and nuevo <= max(a for _, a in materias):
                break  # the same plan again, further down the page
            anio = nuevo
            continue
        if anio and re.match(r"(?i)^optativas?$|^×$", linea):
            break
        fila = re.match(r"^\d{1,3}\s+(\S.*)$", linea)
        if anio and fila:
            nombre = re.sub(r"(?i)\s*\(\s*\d\s*[°º]?\s*parte\s*\)\s*$", "", fila.group(1)).rstrip(" .")
            if all(nombre.lower() != m.lower() for m, _ in materias):
                _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


_FILA_UNAHUR_2025 = re.compile(r"^\s*(\d{1,2})(?:\s+(\S.*?))?\s{2,}(?:C|A|Anual|Cuatrimestral|Bimestral)\s+(?:C[A-Z]{1,3}\s+)?\d")
_DATOS_UNAHUR_2025 = re.compile(r"^\s*(\D\S.*?)\s{2,}(?:C|A|Anual|Cuatrimestral|Bimestral)\s+(?:C[A-Z]{1,3}\s+)?\d")
_RUIDO_UNAHUR = re.compile(r"ANIVERSARIO|^\d{1,6}$")
_SIGUE = re.compile(r"(?i)\b(de|del|la|las|los|el|y|e|en|para|a|al|con|por)$")


def plan_unahur_2025(texto: str) -> list[tuple[str, int]]:
    """UNAHUR's plan resolutions from 2025 on (``pdftotext -layout``): a
    table per title ("UNIDAD CURRICULAR  D  CP  IPS ..."), the intermediate
    title's first when there is one (a part of the plan: its numbers skip
    the subjects it leaves out) and the degree's last; a heading per year
    ("PRIMER AÑO", "1° Año"), each subject its number, name and length
    ("C"). A name too long for its cell is centred on its row: it starts in
    the line above ("Laboratorio de Análisis de Alimentos," / "15
    Medicamentos y Cosméticos") and may go on in the line below ("1  C 4
    64" between "Introducción a la Salud" and "Comunitaria"); the row's
    data can also sit beside the first part, the number beside the rest
    ("Cultura y alfabetización digital en la  C CFC 2" / "5 universidad").
    The table read is the last one numbered from 1 without a gap."""
    tablas: list[list[dict]] = []
    filas: list[dict] | None = None
    anio = None
    suelta = ""
    for linea in texto.splitlines():
        limpia = clean_text(linea)
        if not limpia or _RUIDO_UNAHUR.search(limpia):
            continue
        if re.search(r"(?i)unidad curricular", limpia) and len(limpia) < 140:
            filas, anio, suelta = [], None, ""
            tablas.append(filas)
            continue
        if filas is None:
            continue
        if re.match(r"(?i)total carrera|titulaci[óo]n final|t[íi]tulo intermedio|actividades curriculares", limpia):
            filas = None if re.match(r"(?i)total carrera|titulaci[óo]n final|t[íi]tulo intermedio", limpia) else filas
            suelta = ""
            continue
        nuevo = anio_de(limpia)
        if nuevo:
            anio, suelta = nuevo, ""
            continue
        if re.search(r"(?i)cuatrimestre|^total", limpia):
            suelta = ""
            continue
        fila = _FILA_UNAHUR_2025.match(linea)
        if fila:
            filas.append({"n": int(fila.group(1)), "partes": [p for p in (suelta, clean_text(fila.group(2) or "")) if p],
                          "propio": bool(fila.group(2)), "abajo": False, "anio": anio})
            suelta = ""
            continue
        datos = _DATOS_UNAHUR_2025.match(linea)
        if datos:
            suelta = "\x00" + clean_text(datos.group(1))
            continue
        resto = re.match(r"^\s*(\d{1,2})\s+(\S.*)$", linea)
        if resto and suelta.startswith("\x00") and not re.search(r"\d", resto.group(2)):
            filas.append({"n": int(resto.group(1)), "partes": [suelta[1:], clean_text(resto.group(2))],
                          "propio": True, "abajo": True, "anio": anio})
            suelta = ""
            continue
        if re.search(r"\d", limpia):
            suelta = ""
            continue
        previa = filas[-1] if filas else None
        # The line below a row: that row's when its own cell was empty, or
        # its name goes on ("... de la" / "obstetricia"), or it starts in
        # lower case.
        if (previa and not previa["abajo"] and not suelta
                and (not previa["propio"] or _SIGUE.search(previa["partes"][-1]) or limpia[:1].islower())):
            previa["partes"].append(limpia)
            previa["abajo"] = True
            continue
        suelta = limpia
    for tabla in reversed(tablas):
        numeros = [f["n"] for f in tabla]
        if (tabla and numeros == list(range(1, len(numeros) + 1)) and all(f["anio"] for f in tabla)
                and all(f["partes"] for f in tabla)):
            materias: list[tuple[str, int]] = []
            for f in tabla:
                _agregar(materias, " ".join(f["partes"]), f["anio"])
            return desde_el_primero(materias)
    return []

def plan_unahur_todos(texto_con_columnas: str) -> list[tuple[str, int]]:
    """UNAHUR: its 2025 resolutions' layout first (the stricter reading),
    then the older brochures', then the 2025-2026 plan documents' table."""
    return (plan_unahur_2025(texto_con_columnas) or plan_unahur(texto_con_columnas)
            or plan_unahur_tabla(texto_con_columnas) or plan_unahur_campos(texto_con_columnas)
            or plan_unahur_numerado(texto_con_columnas))


# "1er año", "2° Año", "3° AÑO": a year's row of a table, alone in it.
_ANIO_UNAHUR_CELDA = re.compile(r"(?i)^(\d)\s*(?:er|do|ro|to|[°º])?\s*año$")


def plan_unahur_celdas(filas: list[list[str]]) -> list[tuple[str, int]]:
    """UNAHUR's plans whose table is drawn cell by cell (Desarrollo
    Agrario's, EXP. 898/23), read as rows of cells (``plan_unahur_tablas``):
    the plan starts at the row headed "Código" and "Asignatura"; a row with
    a year alone in it ("1er año", "2° Año") opens that year, one with a
    term alone ("1er cuatrimestre") is passed over, and each subject's row
    has its number in the code's column, 1, 2, 3 on to the end, and its name
    whole in its cell (a wrapped name is one cell). The plan ends at the
    first row that is none of these (the next table, its credits). A number
    out of order, a year out of order or a row without its name gives
    nothing."""
    columnas = None
    anios: list[int] = []
    numeros: list[int] = []
    materias: list[tuple[str, int]] = []
    for fila in filas:
        celdas = [" ".join((c or "").split()) for c in fila]
        if columnas is None:
            claves = [c.lower() for c in celdas]
            if "código" in claves and "asignatura" in claves:
                columnas = claves.index("código"), claves.index("asignatura")
            continue
        llenas = [c for c in celdas if c]
        if len(llenas) == 1 and (anual := _ANIO_UNAHUR_CELDA.match(llenas[0])):
            anios.append(int(anual.group(1)))
            continue
        if len(llenas) == 1 and _CUATRIMESTRE_UNAHUR.match(llenas[0]):
            continue
        codigo = celdas[columnas[0]] if columnas[0] < len(celdas) else ""
        if not re.fullmatch(r"\d{1,2}", codigo):
            break
        nombre = celdas[columnas[1]] if columnas[1] < len(celdas) else ""
        if not anios or not nombre:
            return []
        numeros.append(int(codigo))
        _agregar(materias, nombre, anios[-1])
    if not numeros or numeros != list(range(1, len(numeros) + 1)) or anios != list(range(1, len(anios) + 1)):
        return []
    return desde_el_primero(materias)


def plan_unahur_tablas(ruta: str) -> list[tuple[str, int]]:
    """The rows of a PDF's drawn tables (``pdfplumber``), page after page,
    for ``plan_unahur_celdas``: each cell's text read from its own box, the
    words parted where pdfplumber's table text runs them together."""
    import pdfplumber

    filas: list[list[str]] = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.find_tables():
                for fila in tabla.rows:
                    filas.append([pagina.crop(celda).extract_text(x_tolerance=1) if celda else ""
                                  for celda in fila.cells])
    return plan_unahur_celdas(filas)


def plan_unahur_documento(ruta: str) -> list[tuple[str, int]]:
    """UNAHUR's documents: the readers of its layouts' text
    (``plan_unahur_todos``), else of a table drawn cell by cell."""
    import subprocess

    texto = subprocess.run(["pdftotext", "-layout", ruta, "-"], capture_output=True, text=True, timeout=60).stdout
    return plan_unahur_todos(texto) or plan_unahur_tablas(ruta)


plan_unahur_documento.ruta = True  # type: ignore[attr-defined]


_CUATRIMESTRE_UNAHUR = re.compile(r"(?i)^\s*(\d{1,2})\s*(?:er|do|ro|to|vo|mo|no|°|º)?\.?\s*cuatrimestre\s*$")
_ANIO_UNAHUR_NUMERADO = re.compile(r"(?i)^\s*(\d)\s*[°º]\s*año\s*$")
# "7   Análisis matemático I   cuatrimestral   6   96 ...", "3  Anatomo-Fisiología I  C  4  64",
# or the number alone when the name wraps around the row ("3   cuatrimestral  2  32",
# "29   20 (6)   100 ..."); or the field first ("1   Introducción al   CFE   4   64").
_FILA_UNAHUR_NUMERADA = re.compile(r"(?i)^\s*(\d{1,2})\s+(?:(\S.*?)\s{2,})?(?:cuatrimestral\b|anual\b|C\s|(?-i:C[A-Z]{2})\s|\d)")
# (Also the credits the plan counts apart: "40 créditos externos (160 horas)".)
_FIN_UNAHUR_NUMERADO = re.compile(r"(?i)^\s*(?:cr[ée]ditos|carga horaria total|total\b|\d+ cr[ée]ditos\b)")
# Between the rows: a cycle's heading, or the intermediate title and its
# hours ("Enfermero/a Universitario/a   1977   1356 ...").
_ENTRE_FILAS_UNAHUR = re.compile(r"(?i)^\s*(?:(?:primer|segundo|tercer)\s+ciclo\s*$|\S+/a\b)")


def plan_unahur_numerado(texto_con_columnas: str) -> list[tuple[str, int]]:
    """UNAHUR's tables numbered row by row (the tecnicaturas' brochures,
    Energía Eléctrica and Metalurgia; Enfermería's RCS 385/2024): under term
    headings ("1er. cuatrimestre", two to a year) or year headings ("1°
    Año"). A name too long for its cell is centred on its row, as many lines
    above as below it ("Nuevos Entornos y Lenguajes: la" / "3
    cuatrimestral 2 32" / "producción del conocimiento ..."; "Deontología y
    aspectos legales" / "27 del ejercicio profesional de la C 2 32" /
    "Enfermería"); of a wrapped line, the first column is the name's
    ("Práctica pre- Profesional   Mensual"). A line no row takes, one
    starting in lower case above a row, or a number out of order gives
    nothing; the plan ends at its "Créditos", "Carga horaria total" or
    "TOTAL" (or "40 créditos externos"). Credit slots ("Créditos ACA") are
    not subjects. A Roman figure typed as lower-case Ls ("Metalurgia ll")
    is the figure. A name may instead start on its row and go on below it,
    in lower case and with no blank line between (Viverismo: "1
    Introducción al  CFE  4  64" / "viverismo"). The page's motto
    ("“75 avo aniversario de la gratuidad ...”") is not part of the table."""
    filas: list[dict[str, Any]] = []
    anio = None
    arriba: list[str] = []
    abierta = None
    for linea in (texto_con_columnas or "").splitlines():
        # (A blank line ends a row's cell; a page's number or motto does not.)
        if not linea.strip():
            abierta = None
            continue
        if re.fullmatch(r"\s*\d{1,3}\s*", linea) or re.fullmatch(r"\s*“[^”]*”\s*", linea):
            continue
        termino, anual = _CUATRIMESTRE_UNAHUR.match(linea), _ANIO_UNAHUR_NUMERADO.match(linea)
        if termino or anual:
            if arriba:
                return []
            anio = (int(termino.group(1)) + 1) // 2 if termino else int(anual.group(1))
            abierta = None
            continue
        if anio is None:
            continue
        if _FIN_UNAHUR_NUMERADO.match(linea):
            break
        if _ENTRE_FILAS_UNAHUR.match(linea) and not _FILA_UNAHUR_NUMERADA.match(linea):
            if arriba:
                return []
            abierta = None
            continue
        fila = _FILA_UNAHUR_NUMERADA.match(linea)
        if fila:
            if arriba and arriba[0][:1].islower():
                return []
            nombre = clean_text(fila.group(2) or "")
            # (Of a row whose cell is empty, what was read is its length or hours.)
            if re.fullmatch(r"(?i)c|anual|mensual|cuatrimestral|\d.*", nombre):
                nombre = ""
            filas.append({"n": int(fila.group(1)), "anio": anio, "debajo": len(arriba),
                          "partes": arriba + ([nombre] if nombre else []), "sigue": not arriba and bool(nombre)})
            abierta = filas[-1] if arriba or nombre else None
            arriba = []
            continue
        parte = clean_text(re.split(r"\s{2,}", linea.strip())[0])
        if abierta is not None and abierta["debajo"]:
            abierta["partes"].append(parte)
            abierta["debajo"] -= 1
        elif abierta is not None and abierta["sigue"] and parte[:1].islower():
            abierta["partes"].append(parte)
        else:
            arriba.append(parte)
    numeros = [f["n"] for f in filas]
    if arriba or not filas or numeros != list(range(1, len(numeros) + 1)) or not all(f["partes"] for f in filas):
        return []
    materias: list[tuple[str, int]] = []
    for f in filas:
        nombre = re.sub(r"\s(l{1,3})$", lambda m: " " + "I" * len(m.group(1)), " ".join(f["partes"]))
        if not re.match(r"(?i)cr[ée]ditos\b", nombre):
            _agregar(materias, nombre, f["anio"])
    return desde_el_primero(materias)


_ANIO_UNAHUR_CAMPOS = re.compile(r"^\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+A[ÑN]O\b(?:\s*\(.*\))?\s*$")
# "Zoología   C   CFE   6   96 ..." (the profesorados of 2024) or
# "Física   CFB   Cuatr.   64 ..." (Mantenimiento Hospitalario): the name,
# its length and its field, either way round, then the hours.
# (The length may read "C." or "C1": Geografía's and Chino's.)
_FILA_UNAHUR_CAMPOS = re.compile(r"^\s*(?:(\S.*?)\s{2,})?(?:[CA][.\d]?\s+C[A-Z]{1,3}|C[A-Z]{1,3}\s+(?:Cuatr\.|Anual|[CA]))\s+\d")


def plan_unahur_campos(texto_con_columnas: str) -> list[tuple[str, int]]:
    """UNAHUR's plans whose table has no subject numbers ("UNIDAD
    CURRICULAR  D  CP  HIS ...", the profesorados' resolutions of 2024):
    "PRIMER AÑO" alone over rows "Zoología  C  CFE  6  96 ...". A name too
    long for its cell is centred on its row, as many lines above as below
    ("Aprendizajes y prácticas" / "C CFB 4 64 ..." / "educativas"; with three,
    the middle one beside the data). A year's total, the intermediate
    title's line and a page's number are not subjects; the plan ends at
    "TOTAL CARRERA" or where the first year starts again."""
    materias: list[tuple[str, int]] = []
    anio = None
    arriba: list[str] = []
    abajo: list[str] = []
    debe_abajo = 0
    vistos: set[int] = set()
    for linea in texto_con_columnas.splitlines():
        texto = clean_text(linea).replace("\xa0", " ").strip()
        cabeza = _ANIO_UNAHUR_CAMPOS.match(linea)
        if cabeza:
            nuevo = _ORDINALES[cabeza.group(1).lower()]
            if nuevo in vistos:
                break
            vistos.add(nuevo)
            anio, arriba, debe_abajo = nuevo, [], 0
            continue
        if anio is None or not texto:
            continue
        if re.match(r"(?i)total (?:de la )?carrera|titulaci[óo]n final", texto.translate(_LIGADURAS)):
            break
        fila = _FILA_UNAHUR_CAMPOS.match(linea)
        if fila:
            nombre = [*arriba, *([clean_text(fila.group(1))] if fila.group(1) else [])]
            if not nombre:
                return []
            abajo = nombre
            materias.append((" ".join(nombre), anio))
            # (A name on its row that stops on a connector goes on below,
            # past a page break: "Historia de la Nación Argentina y sus" /
            # "13" / "proyectos educativos".)
            debe_abajo, arriba = len(arriba) or int(bool(_SIGUE.search(nombre[-1]) or nombre[-1].endswith(" sus"))), []
            continue
        # A row split over lines ("C" here, its field and hours on the next):
        # a row this does not read, so not the whole plan.
        if re.search(r"(?:^|\s{2,})(?:[CA][.\d]?|C[A-Z]{1,3})(?:\s{2,}|$)", linea.strip()):
            return []
        # A page's number: the name may go on after it.
        if re.fullmatch(r"\d{1,3}", texto):
            continue
        # A name beside hours that are not a row's ("Activos   64   61"):
        # the rest of a row split over lines.
        if (re.match(r"[^\W\d_][^\d]*?\s{2,}\d", linea.strip())
                and not re.match(r"(?i)total|actividades|cr[ée]ditos|t[íi]tulaci|t[ée]cnic", texto)):
            return []
        # A total, the intermediate title's hours.
        if re.search(r"\d", texto) or re.match(r"(?i)total|actividades curriculares", texto):
            arriba, debe_abajo = [], 0
            continue
        if debe_abajo:
            abajo.append(texto)
            materias[-1] = (" ".join(abajo), anio)
            debe_abajo -= 1
        else:
            arriba.append(texto)
    resultado: list[tuple[str, int]] = []
    for nombre, anio in materias:
        _agregar(resultado, nombre, anio)
    return desde_el_primero(resultado)


def plan_ffyb_uba(texto: str) -> list[tuple[str, int]]:
    """UBA, Farmacia y Bioquímica: the plan's resolution as ``pdftotext
    -layout`` gives it, its subjects under "3° Cuatrimestre" headings (two
    terms a year), each numbered and with its CBC code ("01. Matemática
    (51)"), the name wrapped on the lines below (across a page break too)
    until the next number or the term's note. The other columns (character,
    duration, hours, prerequisites) start where "Obligatoria" or a wide gap
    does. The elective slots ("38. Asignatura Optativa 1") name no subject;
    the plan ends at the resolution's next numbered section ("13) Carga
    horaria...")."""
    materias: list[tuple[str, int]] = []
    anio: int | None = None
    actual: list[str] = []
    columna = re.compile(r"\s{2,}|\s+(?:Obligatoria|Optativa|Electiva|optativa|obligatoria)\b")

    def cerrar() -> None:
        if actual and anio:
            nombre = re.sub(r"\s*\(\d{1,3}\)\s*$", "", " ".join(actual))
            if not re.match(r"(?i)^asignatura\b", nombre):
                _agregar(materias, nombre, anio)
        actual.clear()

    for linea in (texto or "").splitlines():
        cuatrimestre = re.match(r"^\s*(\d{1,2})\s*[°º]\s*Cuatrimestre\b", linea)
        if cuatrimestre:
            cerrar()
            anio = (int(cuatrimestre.group(1)) + 1) // 2
            continue
        if anio and re.match(r"^\s*\d{1,2}\)\s", linea):
            break
        numero = re.match(r"^\s{0,3}\d{2}\.\s*(\S.*)$", linea)
        if numero and anio:
            cerrar()
            actual.append(columna.split(numero.group(1).strip())[0])
        elif re.match(r"(?i)^\s*(\(duraci[óo]n|estas asignaturas|asignaturas con|\(\d+\s*hs?\))", linea):
            cerrar()
        elif actual and re.match(r"^\s{0,6}\S", linea):
            izquierda = columna.split(linea.strip())[0]
            if not re.match(r"(?i)^(cbc|tp|final|aprobad|p[áa]gina)", izquierda):
                actual.append(izquierda)
    cerrar()
    return desde_el_primero(materias)


plan_ffyb_uba.respaldo = True


_SEMESTRES = {"primer": 1, "primero": 1, "segundo": 2, "tercer": 3, "tercero": 3, "cuarto": 4,
              "quinto": 5, "sexto": 6, "séptimo": 7, "septimo": 7, "octavo": 8, "noveno": 9,
              "décimo": 10, "decimo": 10, "undécimo": 11, "undecimo": 11, "duodécimo": 12, "duodecimo": 12}


def plan_por_semestres(html: str) -> list[tuple[str, int]]:
    """UNC Ciencias Económicas: the plan on the career's page, a heading per
    term ("Primer semestre", "Décimo semestre", "3° semestre") and its
    subjects in bullets below it; two terms a year. The levelling cycle
    before the first term is not the plan."""
    soup = BeautifulSoup(html or "", "html.parser")
    for sobra in soup(["script", "style", "nav", "header", "footer"]):
        sobra.decompose()
    materias: list[tuple[str, int]] = []
    anio: int | None = None
    for linea in soup.get_text("\n").split("\n"):
        linea = clean_text(linea).replace("\xa0", " ").strip()
        if not linea:
            continue
        semestre = re.fullmatch(r"(?i)(\w+|\d{1,2}\s*[°º])\s+(?:semestre|cuatrimestre)", linea)
        if semestre:
            clave = semestre.group(1).lower().rstrip("°º ").strip()
            numero = int(clave) if clave.isdigit() else _SEMESTRES.get(clave)
            anio = (numero + 1) // 2 if numero else None
            continue
        if re.match(r"(?i)^(?:::|ciclo\b|>|consultar)", linea):
            continue
        viñeta = re.match(r"^[•·▪]\s*(.+)$", linea)
        if anio and viñeta:
            _agregar(materias, viñeta.group(1).rstrip("."), anio)
        elif materias and re.match(r"(?i)^(diálogo|dialogo|requisitos|título|titulo)", linea):
            break
    return desde_el_primero(materias) or _plan_por_semestres_en_lineas(soup)


def _plan_por_semestres_en_lineas(soup: BeautifulSoup) -> list[tuple[str, int]]:
    """UNC Profesorado en Cs. Económicas: a heading per year and per term
    ("PRIMER SEMESTRE"), and each subject as a line repeated once, then its
    "Descargar programa" and its staff. A line that is not followed by its
    own repetition is not a subject."""
    lineas = [clean_text(linea).replace("\xa0", " ").strip() for linea in soup.get_text("\n").split("\n")]
    lineas = [linea for linea in lineas if linea]
    materias: list[tuple[str, int]] = []
    anio: int | None = None
    for i, linea in enumerate(lineas[:-1]):
        semestre = re.fullmatch(r"(?i)(\w+)\s+semestre", linea)
        if semestre:
            numero = _SEMESTRES.get(semestre.group(1).lower())
            anio = (numero + 1) // 2 if numero else None
            continue
        if not anio or _ANIO.match(linea) or lineas[i + 1] != linea:
            continue
        _agregar(materias, linea, anio)
    return desde_el_primero(materias)


def plan_famaf(html: str) -> list[tuple[str, int]]:
    """UNC, FAMAF: the career's plan as cards, a ``div.year`` per year (its
    label "1º año") and a ``div.subject`` per subject, its name the card's
    first link. The levelling course is not in a year."""
    materias: list[tuple[str, int]] = []
    for bloque in BeautifulSoup(html or "", "html.parser").select("div.year"):
        anio = anio_de(_texto(bloque.select_one(".label")))
        for materia in bloque.select("div.subject"):
            enlace = materia.find("a")
            if anio and enlace:
                # "Análisis Matemático I (LC - LMA - LHM)": the careers that share it.
                _agregar(materias, re.sub(r"\s*\([A-Z]{2,4}(?:\s*-\s*[A-Z]{2,4})*\)\s*$", "", _texto(enlace)), anio)
    return desde_el_primero(materias)


def plan_tabla_por_encabezados(html: str) -> list[tuple[str, int]]:
    """A plan's table whose header names its columns: the subject's
    ("Nombre", "Asignatura", "Cursos", "Materia") and the year's ("Año"), or
    the year in a row of its own above ("PRIMER AÑO"). UNLP Informática (a
    code, the name, how long, prerequisites) and Económicas (the cycle in a
    cell spanning its rows, then course, term, year, hours): rows are aligned
    from the right, where a spanning cell does not shift them. A course of
    weeks before the first term (Informática's "6 Semanas") is the levelling
    course, not the plan; a row announcing the electives ends it."""
    materias: list[tuple[str, int]] = []
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        cabecera: list[str] | None = None
        anio_de_la_fila: int | None = None
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            if len(celdas) == 1 or (celdas and all(not c for c in celdas[1:])):
                # "ELEGIR DOS OPTATIVAS SEGÚN LA ORIENTACIÓN": the pool of
                # electives that follows is not the plan.
                if re.search(r"(?i)optativ|orientaci[óo]n|electiv", celdas[0]):
                    break
                anio_de_la_fila = anio_de(celdas[0]) or anio_de_la_fila
                continue
            claves = [comparison_key(c) for c in celdas]
            if any(c in ("nombre", "asignatura", "asignaturas", "cursos", "materia", "materias") for c in claves):
                cabecera = claves
                continue
            if not cabecera:
                continue
            nombre_i = next(i for i, c in enumerate(cabecera)
                            if c in ("nombre", "asignatura", "asignaturas", "cursos", "materia", "materias"))
            desde_la_derecha = len(cabecera) - nombre_i
            if len(celdas) < desde_la_derecha:
                continue
            nombre = celdas[-desde_la_derecha]
            anio = anio_de_la_fila
            if "ano" in cabecera:
                atras = len(cabecera) - cabecera.index("ano")
                numero = re.match(r"\s*(\d)", celdas[-atras]) if len(celdas) >= atras else None
                anio = int(numero.group(1)) if numero else None
            if any(re.search(r"(?i)\d+\s*semanas", c) for c in celdas) or not re.search(r"[A-Za-zÁÉÍÓÚáéíóú]{3}", nombre):
                continue
            _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


def plan_bloques_numerados(texto: str) -> list[tuple[str, int]]:
    """UNNE Derecho: the plan PDF as ``pdftotext -layout`` gives it, each
    year a block of numbered subjects ("8. Derecho de las obligaciones")
    with the year written beside the middle of the block ("Segundo año
    Obligatorias") and two blank lines between blocks. An orientation's
    elective ("36-A. Defensa del Estado en juicio") is not the plan."""
    materias: list[tuple[str, int]] = []
    texto = (texto or "").replace("\ufb01", "fi").replace("\ufb02", "fl")
    # Blocks part at two blank lines, and at the table's header repeated on a new page.
    for bloque in re.split(r"\n\s*\n\s*\n|\n\s*A[ñn]o\s+Car[áa]cter[^\n]*", texto):
        rotulo = re.search(r"(?im)^\s*(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o\b", bloque)
        if not rotulo:
            continue
        anio = _ORDINALES[rotulo.group(1).lower()]
        for numerada in re.finditer(r"(?m)(?:^|\s{2,})\d{1,2}\.\s+(\S.*?)(?=\s{2,}|$)", bloque):
            _agregar(materias, numerada.group(1), anio)
    return desde_el_primero(materias)


plan_bloques_numerados.respaldo = True


def plan_odn_unne(html: str) -> list[tuple[str, int]]:
    """UNNE Odontología: the plan on its page year by year, each "unidad
    curricular" marked "UC." (or a "Seminario") and followed by a row of how
    it runs ("Cuatrimestral Presencial 6 hs 96 hs"); a name that does not
    fit wraps to a row of its own ("UC. Odontología Integral–Práctica" /
    "Profesional Supervisada")."""
    materias: list[tuple[str, int]] = []
    for nombre, anio in plan_texto_por_anio(html):
        if re.match(r"(?i)^(cuatrimestral|semestral|anual|bimestral)\b", nombre):
            continue
        if re.match(r"(?i)^(uc\.|seminario)\s*", nombre) or not materias:
            materias.append((re.sub(r"(?i)^uc\.\s*", "", nombre), anio))
        else:
            materias[-1] = (materias[-1][0] + " " + nombre, materias[-1][1])
    return desde_el_primero(materias)


def plan_unicen_sin_anios(html: str) -> list[tuple[str, int | None]]:
    """UNICEN's central career pages that list the plan without years (its
    Licenciatura en Historia): the list under "Plan de estudios", only when
    nothing in it says a year or a term. Read without years, so the plan
    counts only with twenty subjects or more (``MINIMO_SIN_ANIO``)."""
    soup = BeautifulSoup(html or "", "html.parser")
    seccion = next((s for s in soup.select("div.seccion-carrera")
                    if "plan de estudio" in _texto(s.select_one("h3.titulo")).lower()), None)
    cuerpo = seccion.select_one("div.cuerpo") if seccion else None
    if not cuerpo or re.search(r"(?i)\b(a[ñn]o|cuatrimestre|semestre)\b", _texto(cuerpo)):
        return []
    materias: list[tuple[str, int]] = []
    for item in cuerpo.find_all("li"):
        _agregar(materias, _texto(item), 1)
    return [(nombre, None) for nombre, _ in materias]


def plan_uch(texto: str) -> list[tuple[str, int]]:
    """The Universidad del Chubut's plan sheets (``-layout`` text): a row per
    subject, its number first ("1    Derecho Privado Parte General   -
    Cuatrimestral   Promocional"), under the term it is in ("Primer
    Semestre" / "Segundo Cuatrimestre"). The year's label ("1° AÑO") sits in
    the margin halfway down its rows, so the year is counted by the terms
    instead: each "Primer" term opens the next. A name the cell wrapped goes
    on in the next line ("Derecho Internacional Público y de la" /
    "Integración"); an elective ("Optativa I:") is a choice, and it and the
    options listed under it are left out, as are the "Otros requisitos".

    A sheet whose numbers start over (Corredor y Martillero's third year, one
    per title) is two plans, and a sheet whose font the text does not
    decode ("so\ufffdtware", Sistemas' "SŰŁĨŰō...") cannot be read: neither is taken."""
    materias: list[list] = []
    anio, ultima, numeros, columna = 0, None, set(), 0
    # The row after a wrapped name whose second line carried the columns
    # ("Investigación Social II   -   Semestral") has them on that line.
    suelta = False
    for linea in texto.splitlines():
        cuerpo = re.sub(r"^\s*\d\s*[°º]\s*AÑO\b", "", linea).strip()
        sangria = len(linea) - len(linea.lstrip())
        if re.fullmatch(r"(?i)primer\s+(?:semestre|cuatrimestre)", cuerpo):
            anio, ultima = anio + 1, None
            continue
        if re.fullmatch(r"(?i)segundo\s+(?:semestre|cuatrimestre)|otros requisitos", cuerpo):
            ultima = None
            continue
        # An elective of a choice is a lettered row of its number ("46 a   Electiva a. Diseño de Packaging").
        if re.match(r"\d{1,2}\s+[a-z]\s+(?:electiva|optativa)\b", cuerpo, re.I):
            ultima = None
            continue
        fila = re.match(r"(\d{1,2})\s+(.+?)(?:\s{2,}|$)", cuerpo)
        if fila and anio and (re.search(r"(?i)cuatrimestral|anual|semestral|oblig\. acad", cuerpo) or suelta):
            suelta = False
            # (The "ﬁ" ligature of Diseño's sheets is two letters.)
            nombre = clean_text(unicodedata.normalize("NFKC", fila.group(2)))
            if fila.group(1) in numeros:
                return []
            numeros.add(fila.group(1))
            if re.match(r"(?i)optativa|electiva", nombre):
                ultima = None
                continue
            ultima = [nombre, anio]
            materias.append(ultima)
            columna = linea.index(fila.group(2), linea.index(fila.group(1)) + len(fila.group(1)))
        # (A name's next piece starts under it, not under the correlatives: "Todos los espacios" / "curriculares".)
        elif ultima and cuerpo and abs(sangria - columna) <= 3 and (re.search(
                r"(?i)\b(?:de|del|la|las|los|y|e|en|a|con|para)$", ultima[0]) or cuerpo[0].islower()):
            pieza, *columnas = re.split(r"\s{3,}", cuerpo, maxsplit=1)
            if columnas and not re.search(r"(?i)^(?:[\d, a-z-]{1,12}\s+)?(?:cuatrimestral|anual|semestral)\b", columnas[0]):
                continue
            suelta = bool(columnas)
            ultima[0] = clean_text(f"{ultima[0]} {pieza}")
            ultima = None
    if any(re.search(r"[^\w\s.,;:()/'\"-]|[^\x00-\xff]", nombre) for nombre, _ in materias):
        return []
    return [(nombre, anio) for nombre, anio in materias]


def plan_utn(texto: str) -> list[tuple[str, int]]:
    """UTN's Tecnicatura Superior plan sheets (``-layout`` text): a header per
    year ("Primer Año"), then a row per subject: its code ("1", "T1", "01"),
    its name, its weekly and total hours and its term. A row whose name the
    cell wrapped (the code on a line of its own, or hours but no name) puts
    the rest of the name on a line the reader cannot place without guessing:
    a sheet with one is not taken."""
    anios = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5}
    materias: list[tuple[str, int]] = []
    anio = 0
    for linea in texto.splitlines():
        cuerpo = linea.strip()
        if not cuerpo:
            continue
        titulo = re.fullmatch(r"(?i)(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o", cuerpo)
        if titulo:
            anio = anios[titulo.group(1).lower()]
            continue
        if not anio:
            continue
        if re.fullmatch(r"(?i)(?:anual|[12]\s*[°º]\s*cuatrimestre)", cuerpo):
            continue
        fila = re.match(r"(?:[A-Z]\d{1,2}|\d{1,2})\s{2,}(\S.*?)\s{2,}\d{1,2}\s+\d{2,3}\s{2,}\S", linea.strip())
        if fila:
            materias.append((clean_text(fila.group(1)), anio))
            continue
        if re.match(r"(?i)(?:total|carga horaria|nota\b|pr[áa]ctica profesional)", cuerpo):
            break
        return []
    return materias


def plan_utn_cuatrimestres(texto: str) -> list[tuple[str, int]]:
    """UTN's Tecnicatura Universitaria plan sheets with a header per term
    ("Primer cuatrimestre") and a row per subject: its order number, its
    name and its hours. The year is the term's pair (terms 1-2 are the first
    year), which the sheet prints beside the middle row of each pair. The
    order numbers must run 1, 2, 3... without a gap and a line that is not a
    row (a name the cell wrapped) rejects the sheet."""
    terminos = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5, "sexto": 6}
    materias: list[tuple[str, int]] = []
    anio = 0
    for linea in texto.splitlines():
        cuerpo = linea.strip()
        if not cuerpo:
            continue
        titulo = re.fullmatch(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto)\s+cuatrimestre", cuerpo)
        if titulo:
            anio = (terminos[titulo.group(1).lower()] + 1) // 2
            continue
        if not anio:
            continue
        fila = re.match(r"(\d{1,2})\s{2,}([^\W\d_].*?)\s{2,}(?:\S.*)?\d\s*$", cuerpo)
        if fila:
            if int(fila.group(1)) != len(materias) + 1:
                return []
            materias.append((clean_text(fila.group(2)), anio))
            continue
        if re.match(r"(?i)total\b", cuerpo):
            break
        if re.fullmatch(r"[1-3]\s*[°º]", cuerpo):
            continue
        return []
    return materias


def plan_utn_documento(texto: str) -> list[tuple[str, int]]:
    """UTN's plan sheets: the Tecnicatura Superior's (a header per year) or the
    Tecnicatura Universitaria's (a header per term)."""
    return plan_utn(texto) or plan_utn_cuatrimestres(texto)


def plan_uncoma_listado(texto: str) -> list[tuple[str, int]]:
    """UNComa's "Listado de Asignaturas" sheets (``-layout`` text): a header
    per year ("Primer año"), then a row per subject: its term ("1 cuatrimestre"),
    its order number, its name and its kind ("cuatrimestral" / "anual"). The
    order numbers must run 1, 2, 3... without a gap: a sheet that skips one
    lost a row, and is not taken."""
    anios = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5, "sexto": 6}
    materias: list[tuple[str, int]] = []
    anio = 0
    for linea in texto.splitlines():
        cuerpo = linea.strip()
        titulo = re.fullmatch(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto)\s+año", cuerpo)
        if titulo:
            anio = anios[titulo.group(1).lower()]
            continue
        fila = re.match(r"(?i)[12]\s+cuatrimestre\s+(\d{1,2})\s+(.+?)\s{2,}(?:cuatrimestral|anual|semestral)\s*$", cuerpo)
        if fila and anio:
            if int(fila.group(1)) != len(materias) + 1:
                return []
            materias.append((clean_text(fila.group(2)), anio))
    return materias


def plan_uncoma_ordenanza(texto: str) -> list[tuple[str, int]]:
    """UNComa's ordenanza annexes (``-layout`` text) that close their
    "Organización curricular" with "Distribución de materias por año y
    cuatrimestre": a header per year ("PRIMER AÑO"), a "Primer Cuatrimestre /
    Segundo Cuatrimestre" line that sets where the second column starts, then
    numbered rows ("7.  Física General") in two columns, a name wrapped under
    its own column. The scan leaves "II" as "11" and "10." as "1 O.". The
    numbers must run 1, 2, 3... without a gap: a plan that skips one lost a
    row (a name cut by a page break loses its tail, but still counts)."""
    inicio = re.search(r"(?im)^\s*(?:\d+\.\d+\s+)?distribuci[óo]n de materias por a[ñn]o", texto)
    if not inicio:
        return []
    anios = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5}
    filas: list[list] = []
    anio = corte = 0
    ultima: dict[int, list] = {}
    for linea in texto[inicio.end():].splitlines()[1:]:
        cuerpo = linea.strip()
        if not cuerpo:
            continue
        titulo = re.fullmatch(r"(?i)(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o", cuerpo)
        if titulo:
            anio = anios[titulo.group(1).lower()]
            ultima = {}
            continue
        if not anio:
            return []
        cuatri = re.search(r"(?i)segundo cuatrimestre", linea)
        if re.match(r"(?i)\s*primer cuatrimestre", linea) and cuatri:
            corte = cuatri.start()
            ultima = {}
            continue
        if re.match(r"(?i)(?:\d+\.\d+\s+)?carga horaria|prueba de suficiencia|ordenanza", cuerpo):
            break
        if not corte:
            return []
        for lado, trozo in enumerate((linea[:corte - 2], linea[corte - 2:])):
            trozo = re.sub(r"^(\s*)1 O\.", r"\g<1>10.", trozo).strip()
            if not trozo:
                continue
            numero = re.match(r"(\d{1,2})\.\s+(\S.*)$", trozo)
            if numero:
                ultima[lado] = [int(numero.group(1)), clean_text(numero.group(2)), anio]
                filas.append(ultima[lado])
            elif lado in ultima and re.match(r"[\wÁÉÍÓÚáéíóú(]", trozo):
                ultima[lado][1] = clean_text(f"{ultima[lado][1]} {trozo}")
    if not filas or sorted(f[0] for f in filas) != list(range(1, len(filas) + 1)):
        return []
    return [(re.sub(r"\b(1{2,3})$", lambda m: "I" * len(m.group(1)), nombre), a)
            for _, nombre, a in sorted(filas)]


def plan_unab(cajas: str) -> list[tuple[str, int]]:
    """UNAB's plan sheets (``-bbox-layout``): two years to a column, a row
    per subject (its code, its name, its correlatives and hours), each term
    closed by "TOTAL CUATRIMESTRE" and each year by "TOTAL ANUAL". The
    year's label ("PRIMER AÑO") sits in the margin halfway down its rows and
    the codes do not always share the name's line, so a name is any line
    that starts at the column's names (around the left edge of "TOTAL
    ANUAL") and its year is the count of "TOTAL ANUAL" above it, column
    after column, page after page. A name the cell wrapped is two lines
    closer together than two rows are ("Herramientas computacionales y
    programación" / "04. para la ingeniería y la ciencia", its number on
    the second); the number ("04.") and the term an annual subject is
    listed under ("(1° cuatr. asignatura anual)") are not part of it, and a
    subject listed under both terms is one."""
    renglones = _renglones(cajas)
    cierres = [(p, x, y) for p, x, y, t in renglones if t == "TOTAL ANUAL"]
    if not cierres:
        return []
    columnas = sorted({(p, round(x)) for p, x, _ in cierres})
    materias: list[tuple[str, int]] = []
    anio = 0
    for pagina, borde in columnas:
        propios = sorted(y for p, x, y in cierres if p == pagina and abs(x - borde) <= 4)
        lineas = sorted((y, t) for p, x, y, t in renglones if p == pagina and -4 <= x - borde <= 20
                        and not re.match(r"TOTAL|CARGA HORARIA", t) and re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]", t))
        grupos: list[list] = []
        for y, texto in lineas:
            if grupos and y - grupos[-1][-1][0] < 10:
                grupos[-1].append((y, texto))
            else:
                grupos.append([(y, texto)])
        for grupo in grupos:
            nombre = clean_text(" ".join(re.sub(r"^\d{1,2}\.\s*", "", t) for _, t in grupo))
            # ("micro-" / "procesadores")
            nombre = re.sub(r"(\w)- (?=[a-záéíóú])", r"\1", nombre)
            nombre = clean_text(re.sub(r"\s*\([^)]*\b(?:anual|cuatr)[^)]*\)", "", nombre, flags=re.I))
            nuevo = (nombre, anio + 1 + sum(1 for cierre in propios if cierre < grupo[0][0]))
            if nombre and nuevo not in materias:
                materias.append(nuevo)
        # A column that ends in a year's middle (a fifth year's single term) goes on in the next.
        anio += len(propios)
    return materias
plan_unab.cajas = True  # type: ignore[attr-defined]


def plan_undelta(texto: str) -> list[tuple[str, None]]:
    """UNDelta's plan documents (``-layout`` text): no subject's year, only
    each field of the training and its subjects ("El CFD comprende las
    siguientes asignaturas:" and a name per line). A field's list ends at
    the next field ("Campo de Formación ..."), at the "Estructura
    curricular" or at prose (a long line, or one closing a sentence). The
    electives ("Electiva I") are a choice, not a subject; the lists' bullets,
    their page's section numbers ("2.1") and the cycle's heading ("1° Ciclo")
    are not part of a name.

    The lists split a long name over two of their lines just as they
    separate two names ("Tendencias Globales en el Uso del Agua, Innovación
    y Nuevos" / "Negocios del Agua"), so each name is checked against the
    rest of the document, where the minimum contents head each subject:
    two of the list's lines whose join is found there are one name, and a
    document with a name not found there (a word the text broke, "Polític
    a") is not read."""
    lineas = texto.splitlines()
    listas: list[list[str]] = []
    en_lista: set[int] = set()
    lista = None
    for numero, linea in enumerate(lineas):
        cuerpo = clean_text(linea)
        if re.search(r"(?i)comprende las siguientes asignaturas:?$", cuerpo):
            lista = []
            listas.append(lista)
            continue
        if lista is None or not cuerpo:
            continue
        if (re.match(r"(?i)campo de formaci|estructura curricular|contenidos m[ií]nimos|>>", cuerpo)
                or len(cuerpo) > 75 or cuerpo.endswith((".", ":")) or re.match(r"[a-z]", cuerpo)):
            lista = None
            continue
        en_lista.add(numero)
        cuerpo = clean_text(re.sub(r"^(?:[•·]|\d\.\d)\s*", "", cuerpo))
        if not cuerpo or re.fullmatch(r"[\d.\s]+|\d\s*[°º]\s*ciclo|[^a-záéíóúñ]+", cuerpo, re.I) or cuerpo.isupper():
            continue
        # ("Inglés Il", "Práctica Profesional Il": the numeral typed with an "l".)
        lista.append(re.sub(r"\b(?:Il|ll)$", "II", cuerpo))
    resto = " " + re.sub(r"\s+", " ", " ".join(l for n, l in enumerate(lineas) if n not in en_lista)).lower() + " "

    def esta(nombre: str) -> bool:
        return re.search(r"(?<!\w)" + re.escape(nombre.lower()) + r"(?!\w)", resto) is not None

    materias: list[tuple[str, None]] = []
    for nombres in listas:
        indice = 0
        while indice < len(nombres):
            nombre = nombres[indice]
            if indice + 1 < len(nombres) and esta(f"{nombre} {nombres[indice + 1]}"):
                nombre = f"{nombre} {nombres[indice + 1]}"
                indice += 1
            indice += 1
            if re.match(r"(?i)electiva|optativa", nombre):
                continue
            # A short name the contents call otherwise ("Cultura General de la
            # Universidad", "... en la Universidad" there) is the list's; a long
            # one may be the first line of a name, and then the document is not read.
            if not esta(nombre) and len(nombre) > 50:
                return []
            # A word the text broke ("Polític a", "Derech o"): the document is not read.
            if re.search(r"\w\s[a-záéíóú]$", nombre):
                return []
            if (nombre, None) not in materias:
                materias.append((nombre, None))
    return materias


def plan_unl(html: str) -> list[tuple[str, int]]:
    """The UNL's distance careers: under "plan de estudios" each year's
    heading ("PRIMER AÑO") and its subjects, each marked "•" and wrapped
    over lines of its own ("•Introducción a la Bibliotecología y Ciencia" /
    "de la Información"). The plan ends where its lines stop being a year
    or a subject ("+ Información en UNLVirtual")."""
    soup = BeautifulSoup(html or "", "html.parser")
    titulo = next((p for p in soup.select("p.meta-carreras") if clean_text(p.get_text()).lower() == "plan de estudios"), None)
    if titulo is None:
        return []
    lineas = []
    for hermano in titulo.find_next_siblings():
        lineas += [clean_text(t) for t in hermano.get_text("\n").split("\n")]
    materias: list[list] = []
    anio, ultima = None, None
    # After a heading or a lone "•" a line without its mark is a subject
    # (Nutrición's "Segundo cuatrimestre" / "Epidemiología general y nutricional").
    nombre_suelto = False
    for linea in lineas:
        if not linea:
            continue
        encontrado = anio_de(linea)
        if encontrado and re.fullmatch(r"(?i)\S+\s+a[ñn]o:?|\d\s*[°º]?\s*a[ñn]o:?", linea):
            anio, ultima, nombre_suelto = encontrado, None, True
        # A term's or a cycle's heading inside a year ("Primer cuatrimestre", "CICLO SUPERIOR").
        elif anio and re.fullmatch(r"(?i)(?:primer|segundo)\s+cuatrimestre|ciclo\s+\w+|(?:primer|segundo|tercer)\s+ciclo", linea):
            ultima, nombre_suelto = None, True
        elif linea in ("•", "·") and anio:
            ultima, nombre_suelto = None, True
        elif (linea.startswith(("•", "·")) or (nombre_suelto and len(linea) < 80 and not linea.endswith(".")
                                               and not re.match(r"(?i)[+©*]|pod[ée]s|m[áa]s informaci|descarga", linea))) and anio:
            ultima = [clean_text(linea.lstrip("•· ")), anio]
            materias.append(ultima)
            nombre_suelto = False
        # A line of its own that is neither is the last name's next piece
        # ("Servicios de Información y Referencia" / "Especializada"), also
        # when it ends the name with a point ("... y Corredor" / "de Comercio.").
        # A note on the career ("*Carrera compartida entre FCA, FCV y FCE.") ends the plan.
        elif (ultima and len(linea) < 60
              and (not linea.endswith(".") or linea[:1].islower() or _CONECTOR_FINAL.search(ultima[0]))
              and not re.match(r"(?i)[+©*→]|pod[ée]s|m[áa]s informaci|descarga de archivos|al finalizar|consult", linea)
              and not re.search(r"(?i)\bdeber[áa]n?\b|\bse obtiene\b", linea)):
            ultima[0] = clean_text(f"{ultima[0]} {linea}").rstrip(".")
        elif materias:
            break
    for materia in materias:
        # "Piano I (Anual)", "Ética (segundo cuatrimestre)": when it is taken.
        materia[0] = re.sub(r"(?i)\s*\((?:anual|cuatrimestral|(?:primer|segundo)\s+cuatrimestre)\)$", "", materia[0])
    vistas: list[tuple[str, int]] = []
    for nombre, anio in materias:
        # An elective ("Optativa I", "Asignatura Optativa I (4 créditos)", "Seminario
        # optativo de la Orientación ...") is a choice, not a subject; so is a
        # language among several ("Idioma extranjero “A” (Alemán, ...").
        if (nombre, anio) not in vistas and not re.search(r"(?i)\b(?:optativ|electiv)[oa]s?\b", nombre) \
                and nombre.count("(") == nombre.count(")"):
            vistas.append((nombre, anio))
    return vistas


def plan_unl_anio_por_materia(html: str) -> list[tuple[str, int]]:
    """The UNL's face-to-face careers that mark the year on each subject, not
    in a heading: under "plan de estudios" each subject is a "•" line, wrapped
    over several, ending in its year ("(2° Año)", "(3o año)"). An elective
    ("Seminario Optativo I", "Asignatura Electiva I") has no year and is a
    choice, not a subject; any other bullet without a year rejects the plan.
    A line starting with "*" (a note on the career) ends it."""
    soup = BeautifulSoup(html or "", "html.parser")
    titulo = next((p for p in soup.select("p.meta-carreras") if clean_text(p.get_text()).lower() == "plan de estudios"), None)
    if titulo is None:
        return []
    lineas = []
    for hermano in titulo.find_next_siblings():
        lineas += [clean_text(t) for t in hermano.get_text("\n").split("\n")]
    materias: list[tuple[str, int]] = []
    abierta = ""
    for linea in lineas:
        if not linea:
            continue
        if linea.startswith("*"):
            break
        if linea.startswith(("•", "·")):
            if abierta and not re.match(r"(?i)(seminario |asignatura )?(optativ|electiv)", abierta):
                return []
            abierta = clean_text(linea.lstrip("•· "))
        elif abierta:
            abierta = clean_text(f"{abierta} {linea}")
        else:
            continue
        cierre = re.match(r"(?i)(.+?)\s*\((\d)\s*[°ºo]\s*a[ñn]o\)$", abierta)
        if cierre:
            if (cierre.group(1), int(cierre.group(2))) not in materias:
                materias.append((cierre.group(1), int(cierre.group(2))))
            abierta = ""
    if abierta and not re.match(r"(?i)(seminario |asignatura )?(optativ|electiv)", abierta):
        return []
    return materias


_REGIMEN_UNSJ = re.compile(r"\s+(?:Anual|Semestral(?:\s*\(\s*\d\s*[°ºo]\s*\))?)(?=\s|$)")


def plan_unsj_regimen(html: str) -> list[tuple[str, int]]:
    """The UNSJ's Filosofía, Humanidades y Artes career pages: under "PLAN DE
    ESTUDIO" a heading per year ("PRIMER AÑO") over its subjects, each ending in
    its term ("Anual", "Semestral (1º)"); the page sometimes runs two subjects
    on one line, and the term tells where the first ends. A line that does not
    break cleanly into subjects ends the list (the news that follow it); the
    years must run 1, 2, 3... without a gap."""
    soup = BeautifulSoup(html or "", "html.parser")
    lineas = [clean_text(t) for t in soup.get_text("\n").split("\n")]
    inicio = next((i for i, t in enumerate(lineas) if re.fullmatch(r"(?i)plan de estudios?:?", t)), None)
    if inicio is None:
        return []
    materias: list[tuple[str, int]] = []
    anio = 0
    for linea in lineas[inicio + 1:]:
        if not linea:
            continue
        if re.fullmatch(r"(?i)(?:primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o", linea):
            siguiente = anio_de(linea)
            if siguiente != anio + 1:
                return []
            anio = siguiente
            continue
        if not anio:
            return []
        cortes = list(_REGIMEN_UNSJ.finditer(linea))
        if not cortes or linea[cortes[-1].end():].strip():
            break
        desde = 0
        for corte in cortes:
            nombre = clean_text(linea[desde:corte.start()])
            desde = corte.end()
            if not nombre or (nombre, anio) in materias:
                return []
            materias.append((nombre, anio))
    return materias


def plan_unl_pagina(html: str) -> list[tuple[str, int]]:
    """The UNL's careers pages: the year as a heading, or on each subject."""
    return plan_unl(html) or plan_unl_anio_por_materia(html)


def plan_ub(cajas: str) -> list[tuple[str, int]]:
    """The UB's career brochures (``-bbox-layout``): a column per two years,
    each year's heading ("PRIMER AÑO") over its terms and their subjects,
    each marked "•"; a name the column wrapped goes on indented under its
    text ("• Derechos de la Propiedad Industrial e" / "Intelectuales"). A
    subject is a mark under a year's heading in its column: the brochure's
    other lists (agreements abroad, the electives offered) have none. The
    elective slots ("Materia Optativa de Formación General (MOFG) 1",
    "MOFE 2") are a choice, not a subject."""
    renglones = sorted(_renglones(cajas), key=lambda r: (r[0], r[2]))
    # A year by orientation ("CUARTO AÑO ORIENTACIÓN PERIODISMO"): two plans, neither read.
    if any(re.match(r"(?:PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+AÑO\s+ORIENTACI", t) for _, _, _, t in renglones):
        return []
    titulos = [(p, x, y, anio_de(t)) for p, x, y, t in renglones
               if re.fullmatch(r"(?:PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+AÑO", t)]
    materias: list[list] = []
    ultima: dict[float, list] = {}
    for pagina, x, y, texto in renglones:
        arriba = [(ty, anio) for p, tx, ty, anio in titulos if p == pagina and ty < y and -12 <= x - tx <= 12]
        if not arriba:
            continue
        anio = max(arriba)[1]
        columna = round(x / 40)
        if texto.startswith("•"):
            ultima[columna] = [clean_text(texto.lstrip("• ")), anio, x, y]
            materias.append(ultima[columna])
        elif (columna in ultima and 2 <= x - ultima[columna][2] <= 10 and y - ultima[columna][3] < 12
              and not re.search(r"(?i)semestre|cuatrimestre", texto)):
            ultima[columna][0] = clean_text(f"{ultima[columna][0]} {texto}")
            ultima[columna][3] = y
        else:
            ultima.pop(columna, None)
    return sorted(((nombre, anio) for nombre, anio, _, _ in materias
                   if not re.search(r"(?i)optativa|\bMOF[EG]\b", nombre)), key=lambda m: m[1])


plan_ub.cajas = True  # type: ignore[attr-defined]


def plan_ub_distancia(cajas: str) -> list[tuple[str, int]]:
    """The UB's distance careers (``-bbox-layout``): under "Síntesis de los
    Contenidos" a table of year, term and subject, the subjects numbered
    ("1. Principios de Administración") and each label ("1º") somewhere
    along its cell's rows. A cell's rows are closer together than two
    cells are; a cell's term is the label in the term's column that sits
    beside it, and the year is counted by the cells, a first term opening
    the next. The list ends at the "Obligaciones Académicas"."""
    renglones = sorted(_renglones(cajas), key=lambda r: (r[0], r[2]))
    inicio = next(((p, y) for p, x, y, t in renglones if re.fullmatch(r"(?i)s[íi]ntesis de los contenidos", t)), None)
    cabeza = {t.upper(): x for p, x, y, t in renglones if t.upper() in ("AÑO", "CUATRIMESTRE")}
    if inicio is None or len(cabeza) < 2:
        return []
    fin = next(((p, y) for p, x, y, t in renglones if (p, y) > inicio
                and re.fullmatch(r"(?i)obligaciones acad[ée]micas", t)), None)
    medio = (cabeza["AÑO"] + cabeza["CUATRIMESTRE"]) / 2
    filas, etiquetas = [], []
    for p, x, y, t in renglones:
        if (p, y) <= inicio or (fin and (p, y) >= fin):
            continue
        fila = re.fullmatch(r"(\d{1,2})\.\s+(\S.*)", t)
        if fila:
            filas.append((p, y, int(fila.group(1)), clean_text(fila.group(2))))
        elif re.fullmatch(r"[12]\s*[º°]", t) and x > medio and x < cabeza["CUATRIMESTRE"] + 80:
            etiquetas.append((p, y, int(t[0])))
    if not filas or [n for _, _, n, _ in filas] != list(range(1, len(filas) + 1)):
        return []
    pasos = sorted(b[1] - a[1] for a, b in zip(filas, filas[1:]) if a[0] == b[0] and b[1] > a[1])
    paso = pasos[len(pasos) // 4] if pasos else 12
    bloques: list[list] = []
    for fila in filas:
        if bloques and fila[0] == bloques[-1][-1][0] and fila[1] - bloques[-1][-1][1] < 1.6 * paso:
            bloques[-1].append(fila)
        else:
            bloques.append([fila])
    materias, anio = [], 0
    for bloque in bloques:
        pagina, arriba, abajo = bloque[0][0], bloque[0][1], bloque[-1][1]
        suyas = [e for p, y, e in etiquetas if p == pagina and arriba - paso <= y <= abajo + paso]
        if len(suyas) != 1:
            return []
        if suyas[0] == 1 or not anio:
            anio += 1
        materias += [(nombre, anio) for _, _, _, nombre in bloque]
    return materias


plan_ub_distancia.cajas = True  # type: ignore[attr-defined]


def plan_ub_todos(cajas: str) -> list[tuple[str, int]]:
    """The UB's documents: a career brochure, or a distance career's table."""
    return plan_ub(cajas) or plan_ub_distancia(cajas)


plan_ub_todos.cajas = True  # type: ignore[attr-defined]


def plan_ub_documento(ruta: str) -> list[tuple[str, int | None]]:
    """The UB's documents, whichever their layout: a brochure or a distance
    career's table (``plan_ub_todos``, on the text's boxes), else a distance
    career's sheet with its subjects numbered (``plan_numerado_ub``)."""
    import subprocess

    def texto(modo: str) -> str:
        return subprocess.run(["pdftotext", modo, ruta, "-"], capture_output=True, text=True, timeout=60).stdout

    return plan_ub_todos(texto("-bbox-layout")) or plan_numerado_ub(texto("-layout"))


plan_ub_documento.ruta = True  # type: ignore[attr-defined]


def plan_uader_gestion(texto: str, carrera: str = "") -> list[tuple[str, int]]:
    """UADER's Ciencias de la Gestión documents (``-layout`` text): each
    year's table ("1º Año", "2do Año") with a row per subject, its six-digit
    code first (its fourth digit the year, 202101, where the table has no
    heading) and its dedication ("ANUAL", "A", "C1"). A name the cell
    wrapped sits above and below its code's line ("Principios de" /
    "202101  ANUAL ..." / "Administración"), or beside it. One document
    often holds the tecnicatura and the licenciatura it leads to ("Plan de
    Estudio Licenciatura en Marketing", or a "Tecnicatura y Licenciatura"
    document's fourth year on): a tecnicatura's career takes its part only.
    The electives ("Asignatura Optativa", "Idioma optativo", "Electiva") and
    the internship are a choice or a requirement, not a subject."""
    lineas = texto.splitlines()
    materias: list[tuple[str, int]] = []
    tecnicatura = comparison_key(carrera).startswith("tecnic")
    ambas = bool(re.match(r"(?i)\s*tecnicatura y licenciatura", next((l for l in lineas if l.strip()), "")))
    titulo = None
    for numero, linea in enumerate(lineas):
        if tecnicatura and re.match(r"(?i)\s*plan de estudios? licenciatura", linea):
            break
        encabezado = re.match(r"(?i)^\s*(\d)\s*(?:º|°|do|er|ro|to)\s*año\s*$", linea)
        if encabezado:
            titulo = int(encabezado.group(1))
            if tecnicatura and ambas and titulo > 3:
                break
            continue
        fila = re.match(r"^\s*(20\d)(\d)(\d{2})\s+(.*?)\s*(ANUAL|C1 ó C2|C[12]|A)(?=\s|$)", linea)
        if not fila:
            continue
        nombre = clean_text(fila.group(4))
        if not nombre:
            arriba = lineas[numero - 1] if numero else ""
            abajo = lineas[numero + 1] if numero + 1 < len(lineas) else ""
            piezas = [clean_text(re.split(r"\s{3,}", l.strip())[0]) for l in (arriba, abajo)
                      if l.strip() and not re.match(r"^\s*\d{6}\b", l) and not re.search(r"(?i)\baño\s*$", l)]
            nombre = clean_text(" ".join(piezas))
        if not nombre or re.search(r"(?i)optativ|electiva|pasant[ií]a", nombre):
            continue
        materias.append((nombre, titulo or int(fila.group(2))))
    return materias


plan_uader_gestion.carrera = True  # type: ignore[attr-defined]


_FIN_DEL_PLAN_USI = re.compile(r"(?i)^(?:otros requisitos|contenidos m[ií]nimos|materias (?:electivas|adicionales)|"
                               r"director|directora|texto del bot|habilidades|publicado|respaldo|t[íi]tulo|requisitos|"
                               r"perfil|alcances|inscrip|consult|modalidad|duraci[óo]n|cuerpo docente|proceso de admisi|"
                               r"ordenanza|resoluci[óo]n|extras$|instagram|facebook|twitter|linkedin|youtube|folleto|"
                               r"horario|©|copyright|comunidad$|si quer[ée]s|quiero recibir|correo|tel[ée]fono|"
                               r"facultad de|una formaci|direcci[óo]n de alumnos)")


def plan_anios_y_renglones(html: str) -> list[tuple[str, int]]:
    """A career's page that lays its plan out under each year's heading
    ("Primer Año"), maybe its terms ("PRIMER CUATRIMESTRE"), a subject per
    line (USI, UDEMM, UNLC). The plan ends at the page's next section ("Otros
    Requisitos", "Contenidos Mínimos", "Director de la Carrera", "Proceso
    de admisión"), at a line that is not a subject's (a sentence), or at a
    year that does not follow. The electives ("Electiva I", "Optativa II")
    are a choice; a subject's term after its name ("(2º cuatrimestre)") and
    the list's marks ("·") are not part of it."""
    soup = BeautifulSoup(html or "", "html.parser")
    for quitar in soup(["script", "style", "nav", "header", "footer", "noscript"]):
        quitar.decompose()
    lineas = [clean_text(t) for t in soup.get_text("\n").split("\n") if clean_text(t)]
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in lineas:
        encontrado = anio_de(linea)
        if encontrado:
            if anio and encontrado <= anio:
                break
            anio = encontrado
            continue
        if anio is None:
            continue
        linea = clean_text(re.sub(r"^[·•.\-–]\s*", "", linea))
        if re.fullmatch(r"(?i)(primer|segundo)\s+(cuatrimestre|semestre)|anual(es)?|\d+|asignatura anual|modular|materias", linea):
            continue
        # (UMaza closes each degree's years with it: "Licenciado en Recursos Humanos (4 años)".)
        if (_FIN_DEL_PLAN_USI.match(linea) or len(linea) > 90 or linea.endswith((".", ":")) or "@" in linea
                or re.search(r"(?i)\(\d+(?:[.,]5)?\s*a[ñn]os\)$", linea)):
            break
        if re.match(r"(?i)(?:\d+\s*[.-]\s*)?(?:electiva|optativa)", linea):
            continue
        linea = re.sub(r"(?i)\s*\((?:\d\s*[º°]\s*cuatrimestre|anual|semestral)\)$", "", linea)
        _agregar(materias, linea, anio)
    # A page whose rows run into each other ("... Anual Portugués II
    # Semestral (1º)", UNSJ's Turismo) is not read.
    if any(re.search(r"\b(?:Semestral|Anual)\b(?:\s*\(\d\s*[º°]\))?(?:\s+\S|$)", n) for n, _ in materias):
        return []
    return materias



def plan_umendoza(texto: str) -> list[tuple[str, int]]:
    """Universidad de Mendoza's engineering plan sheets (``-layout`` text):
    each year's heading ("PRIMER AÑO") over a row per subject, maybe its
    term first ("1", "2", "Anual"), then its code ("0005", "1020") and its
    name. The leveling course ("CPREC  PRECALCULO") is the admission's, not
    the plan's. Names in capitals are written as names."""
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in texto.splitlines():
        encabezado = re.match(r"^\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+AÑO\b", linea)
        if encabezado:
            anio = _ORDINALES[encabezado.group(1).lower()]
            continue
        fila = re.match(r"^\s*(?:[1-2]|Anual)?\s+(\d{3,4})\s+(\S.*?)(?:\s{2,}|$)", linea)
        if fila and anio:
            _agregar(materias, fila.group(2), anio)
    return materias
plan_umendoza.respaldo = True  # type: ignore[attr-defined]  # its other layouts go to the general reader


def plan_fce_unse(html: str) -> list[tuple[str, int]]:
    """UNSE Ciencias Exactas' plan pages ("ic-planinnov2026"): a block per
    year (``.fceyt-pe-year``, its label "Primer año") holding its modules'
    tables, a row per subject (its number, its name, its correlatives).
    The electives, outside the years' blocks, are left out, as are the rows
    that do not start with a number."""
    materias: list[tuple[str, int]] = []
    for bloque in BeautifulSoup(html or "", "html.parser").select(".fceyt-pe-year"):
        rotulo = bloque.select_one(".fceyt-pe-year-toggle")
        anio = anio_de(_texto(rotulo)) if rotulo else None
        if not anio:
            continue
        for fila in bloque.select("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            if len(celdas) >= 2 and re.fullmatch(r"\d{1,2}", celdas[0]) and celdas[1]:
                _agregar(materias, celdas[1], anio)
    return desde_el_primero(materias)


_CUATRIMESTRES = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5, "sexto": 6, "septimo": 7,
                  "séptimo": 7, "octavo": 8, "noveno": 9, "decimo": 10, "décimo": 10}


def plan_fca_unju(texto: str) -> list[tuple[str, int]]:
    """UNJu Ciencias Agrarias' tecnicaturas (``-layout`` text): each term's
    heading ("PRIMER CUATRIMESTRE", ...) over a row per subject, its
    two-digit code first; a name the cell wrapped sits above and below its
    code's line ("ELEMENTOS DE MATEMÁTICA Y" / "01   4   60" / "ESTADÍSTICA"),
    or beside it. A term's year is half its number, rounded up; the
    "TOTAL DE HORAS" lines are not subjects."""
    lineas = texto.splitlines()
    materias: list[tuple[str, int]] = []
    cuatrimestre = None
    for numero, linea in enumerate(lineas):
        # ("A PARTIR DEL QUINTO CUATRIMESTRE": the practices of a tecnicatura's last term.)
        titulo = re.match(r"^\s*(?:A PARTIR DEL\s+)?(\w+)\s+CUATRIMESTRE\s*$", linea)
        if titulo and titulo.group(1).lower() in _CUATRIMESTRES:
            cuatrimestre = _CUATRIMESTRES[titulo.group(1).lower()]
            continue
        fila = re.match(r"^\s*(\d{2})(\s+)(.*?)(?:\s{2,}\d|\s*$)", linea)
        if not fila or not cuatrimestre:
            continue
        nombre = clean_text(fila.group(3))
        if not nombre or re.fullmatch(r"[\d\s,.-]+", nombre):
            piezas = []
            for vecina in (lineas[numero - 1] if numero else "", lineas[numero + 1] if numero + 1 < len(lineas) else ""):
                pieza = clean_text(re.split(r"\s{3,}", vecina.strip())[0]) if vecina.strip() else ""
                if pieza and not re.match(r"^\d", pieza) and not re.search(r"(?i)total de horas|cuatrimestre", pieza):
                    piezas.append(pieza)
            nombre = clean_text(" ".join(piezas))
        if nombre and not re.search(r"(?i)total de horas|^aprobad[oa]s?$", nombre):
            _agregar(materias, nombre, (cuatrimestre + 1) // 2)
    # A name cut short ("COMERCIALIZACIÓN: de la carne y el"): the table is not read.
    if any(re.search(r"(?i)\b(?:de|del|el|la|los|las|y|e|en|a|con|para)$", n) for n, _ in materias):
        return []
    return materias
plan_fca_unju.respaldo = True  # type: ignore[attr-defined]  # its licenciaturas go to the general reader


def plan_upe(ruta: str) -> list[tuple[str, int]]:
    """UPE's plan sheets: a row per subject, its number left of the names
    under "Asignatura" and its hours under "Horaria"; a name the cell wrapped
    sits above, beside and below its number ("Fundamentos de" / "7 la Cadena
    de" / "Suministros"), so each line of the names goes to the row whose
    number is nearest. The terms ("3° Cuatrimestre", level or turned on its
    side) sit in the margin, in a cell its rows' height that the table's
    rules close (``-bbox-layout`` gives the words, pdfplumber the rules): a
    row's term is the one whose label falls between the same two rules. A
    term's year is half its number, rounded up; "Gestión Logística l" is
    its roman "I"."""
    import subprocess

    import pdfplumber

    cajas = subprocess.run(["pdftotext", "-bbox-layout", ruta, "-"], capture_output=True,
                           text=True, timeout=60).stdout
    with pdfplumber.open(ruta) as pdf:
        reglas = {n: [(e["top"], e["x0"], e["x1"]) for e in pagina.horizontal_edges]
                  for n, pagina in enumerate(pdf.pages)}
    return plan_upe_de(cajas, reglas)
plan_upe.ruta = True  # type: ignore[attr-defined]


def plan_upe_de(cajas: str, reglas: dict[int, list[tuple[float, float, float]]]) -> list[tuple[str, int]]:
    """``plan_upe`` on the text's boxes and each page's horizontal rules (top, left, right)."""
    palabras = []
    for pagina, contenido in enumerate(re.findall(r"<page\b.*?</page>", cajas or "", re.S)):
        for x, y, x2, alto, texto in re.findall(
                r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', contenido):
            palabras.append((pagina, float(x), float(y), float(x2), float(alto), unicodedata.normalize("NFKC", texto)))
    asignatura = next((x for _, x, _, _, _, t in palabras if t == "Asignatura"), None)
    horaria = next((x for _, x, _, _, _, t in palabras if t == "Horaria"), None)
    if not asignatura or not horaria:
        return []
    # The rows' numbers, left of "Asignatura"; the names start right of the first.
    filas = sorted((p, y, int(t)) for p, x, y, _, _, t in palabras
                   if re.fullmatch(r"\d{1,2}", t) and asignatura - 45 <= x < asignatura - 10)
    if not filas or [n for _, _, n in filas] != list(range(1, len(filas) + 1)):
        return []
    izquierda = min(x for p, x, y, _, _, t in palabras if (p, y, t) == (filas[0][0], filas[0][1], "1")) + 10
    # The names' lines: words under "Asignatura", by their line.
    renglones: dict[tuple[int, int], list[tuple[float, str]]] = {}
    for p, x, y, _, _, t in palabras:
        if izquierda <= x < horaria - 3 and not re.fullmatch(r"\d+", t):
            renglones.setdefault((p, round(y)), []).append((x, t))
    nombres: dict[int, list[tuple[float, str]]] = {}
    for (p, y), piezas in renglones.items():
        cerca = min(((abs(fy - y), n) for fp, fy, n in filas if fp == p), default=None)
        if not cerca or cerca[0] > 22:
            continue
        nombres.setdefault(cerca[1], []).append((y, " ".join(t for _, t in sorted(piezas))))
    # The terms' labels ("Cuatrimestre" beside or above its "1°"): their left edge, halfway down.
    terminos = []
    for i, (p, x, y, x2, alto, t) in enumerate(palabras):
        numero = re.fullmatch(r"(\d)\s*[°º]", t)
        vecinas = [v for v in palabras[max(i - 1, 0):i + 2] if v[5].lower() == "cuatrimestre" and v[0] == p
                   and (abs(v[2] - y) < 3 and 0 < v[1] - x < 30 or abs(v[1] - x) < 3 and abs(v[2] - y) < 80)]
        if numero and vecinas and x < izquierda - 25:
            # Of two labels' words beside it, its own touches it.
            v = min(vecinas, key=lambda v: max(v[2] - alto, y - v[4], v[1] - x2, x - v[3], 0))
            terminos.append((p, min(x, v[1]) + 3, (min(y, v[2]) + max(alto, v[4])) / 2,
                             int(numero.group(1))))
    if sorted(c for *_, c in terminos) != list(range(1, len(terminos) + 1)) or not terminos:
        return []
    # Each label's cell: between the nearest rules above and below it that cross its column.
    tramos = []
    for p, x, y, c in terminos:
        cortes = [top for top, x0, x1 in reglas.get(p, []) if x0 <= x <= x1]
        arriba = max((top for top in cortes if top < y), default=None)
        abajo = min((top for top in cortes if top > y), default=None)
        if arriba is None or abajo is None:
            return []
        tramos.append((p, arriba, abajo, c))
    materias: list[tuple[str, int]] = []
    for p, y, numero in filas:
        suyo = [c for tp, arriba, abajo, c in tramos if tp == p and arriba < y < abajo]
        nombre = clean_text(" ".join(t for _, t in sorted(nombres.get(numero, []))))
        nombre = re.sub(r"\s(l{1,3}|lV|Vl{0,3})$", lambda m: " " + m.group(1).replace("l", "I"), nombre)
        if len(suyo) != 1 or not nombre:
            return []
        _agregar(materias, nombre, (suyo[0] + 1) // 2)
    return desde_el_primero(materias)


def plan_ugd(html: str) -> list[tuple[str, int]]:
    """The UGD's career landing pages ("landing-carreras/<carrera>"): a column
    per year (".anio-header", "1º Año"), a block per term in it with the
    subjects as list items, an annual one repeated in both terms and marked
    "(Anual)". The placeholders "Optativa I" and the block "Materias
    Optativas" (the options on offer) are not subjects of the plan."""
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    for columna in soup.select(".anio-col"):
        encabezado = columna.select_one(".anio-header")
        anio = anio_de(encabezado.get_text(" ")) if encabezado else None
        if anio is None:
            return []
        for bloque in columna.select(".cuatri-bloque"):
            etiqueta = bloque.select_one(".cuatri-label")
            if not etiqueta or not re.search(r"(?i)cuatrimestre", etiqueta.get_text(" ")):
                continue
            for item in bloque.find_all("li"):
                for marca in item.find_all("em"):
                    marca.decompose()
                nombre = clean_text(item.get_text(" "))
                if nombre and not re.match(r"(?i)optativas?\b", nombre):
                    _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


def plan_umendoza_pagina(html: str) -> list[tuple[str, int]]:
    """The UMendoza's career pages: the "Plan de estudio" tab, a heading per
    year ("1er Año", "2do Año") over a paragraph of its subjects, one a line,
    each marked how it is taught ("(s)", "(a)", "(p)"). A heading that is not
    a year ("CONDICIÓN FINAL DE EGRESO", "ÁREAS DE ORIENTACIÓN") ends the plan."""
    soup = BeautifulSoup(html or "", "html.parser")
    for panel in soup.select(".fl-tabs-panel-content"):
        por_semestre = plan_umendoza_semestres(panel.get_text("\n"))
        if por_semestre:
            return por_semestre
        materias: list[tuple[str, int]] = []
        anio = None
        for elemento in panel.find_all(["h2", "h3", "h4", "p"]):
            texto = clean_text(elemento.get_text(" "))
            # (The Contador's years are a bold paragraph, "<p><strong>Primer Año</strong></p>".)
            de_negrita = elemento.name == "p" and elemento.find(["strong", "b"]) and not elemento.find("br")
            if elemento.name != "p" or (de_negrita and anio_de(texto) is not None):
                if re.match(r"(?i)plan de estudios?\b", texto) and anio is None:
                    continue
                anio = anio_de(texto)
                if anio is None:
                    break
                continue
            if anio is None:
                continue
            for linea in elemento.get_text("\n").split("\n"):
                linea = re.sub(r"(?:\s*\([sapSAP]\))+\s*$", "", clean_text(linea))
                # (Diseño's years head their subjects with their cycle: "Ciclo de Información".)
                if linea and not re.fullmatch(r"(?i)ciclo de \w+", linea):
                    _agregar(materias, linea, anio)
        if materias:
            return desde_el_primero(materias)
    return []


def plan_umendoza_semestres(texto: str) -> list[tuple[str, int]]:
    """A UMendoza plan whose every subject carries its semester ("Currículum
    I (S1)", the Profesorado para Profesionales'): its headings say "PRIMER
    AÑO", "SEGUNDO AÑO", "TERCER AÑO" but are the three semesters the page
    says the cycle lasts, so the year is the semester's (S1 and S2 the first,
    S3 the second). The "Optativa" slot and the list of optativas after it are
    choices, not subjects. A plan with a subject without its semester is not
    read this way."""
    materias: list[tuple[str, int]] = []
    sin_semestre = False
    dentro = False
    for linea in texto.split("\n"):
        linea = clean_text(linea)
        if re.fullmatch(r"(?i)(?:primer|segundo|tercer|cuarto|quinto|sexto) a[nñ]o", linea):
            dentro = True
            continue
        if not dentro or not linea:
            continue
        m = re.fullmatch(r"(.+?)\s*\(S(\d)\)", linea)
        if not m:
            if re.fullmatch(r"(?i)optativas?|requisitos? de ingreso\b.*", linea):
                break
            sin_semestre = True
            continue
        if re.fullmatch(r"(?i)optativas?", m.group(1)):
            continue
        _agregar(materias, m.group(1), (int(m.group(2)) + 1) // 2)
    return [] if sin_semestre else materias


def plan_fts_uner(html: str) -> list[tuple[str, int]]:
    """UNER Trabajo Social's career pages: an accordion item per year
    ("Primer año"), each subject an item of its list written with its
    credits ("Teoría Social (6 créditos) VER PROGRAMA", its correlatives
    under it). Only items with their credits are subjects: the "CRÉDITOS
    LIBRES" note and the language accreditation's levels are not."""
    materias: list[tuple[str, int]] = []
    for item in BeautifulSoup(html or "", "html.parser").select(".eael-accordion-list"):
        titulo = item.select_one(".eael-accordion-tab-title")
        anio = anio_de(_texto(titulo)) if titulo else None
        if not anio:
            continue
        for li in item.select(".eael-accordion-content li"):
            m = re.match(r"(.+?)\s*\(\s*\d+\s*cr[ée]ditos?\s*\)", _texto(li))
            if m:
                _agregar(materias, m.group(1), anio)
    return desde_el_primero(materias)


def plan_fcal_uner(html: str) -> list[tuple[str, int]]:
    """UNER Ciencias de la Alimentación's plan pages: a table per year,
    headed by a row of its own ("Primer Año"), its rows two terms side by
    side ("Cod. | MODULO 1 | HORAS/SEM | HORAS TOTALES" twice). A subject is
    a code followed by its name; the totals and the "Normativa
    complementaria" table are not subjects."""
    materias: list[tuple[str, int]] = []
    anio = None
    codigos: list[int] = []
    for fila in BeautifulSoup(html or "", "html.parser").select("table tr"):
        celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
        if len(celdas) == 1:
            anio = anio_de(celdas[0])
            codigos = []
            continue
        # (The header row says where each term's codes are.)
        if any(re.fullmatch(r"(?i)c[oó]d\.?", c) for c in celdas):
            codigos = [i for i, c in enumerate(celdas) if re.fullmatch(r"(?i)c[oó]d\.?", c)]
            continue
        if not anio:
            continue
        for i in codigos:
            if i + 1 < len(celdas) and re.fullmatch(r"\d{1,4}", celdas[i]) \
                    and re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]{3}", celdas[i + 1]):
                _agregar(materias, celdas[i + 1], anio)
    return desde_el_primero(materias)


def plan_arqueologia_unca(html: str) -> list[tuple[str, int]]:
    """UNCA's school of Arqueología's career pages: a block per year
    (``.ciclo-bloque`` with its ``data-anio``, "CICLO BÁSICO COMÚN — Primer
    Año"), a row per curricular space (``.materia-item``: its number, its
    name, its format, its hours, its correlatives)."""
    materias: list[tuple[str, int]] = []
    for bloque in BeautifulSoup(html or "", "html.parser").select(".ciclo-bloque[data-anio]"):
        if not re.fullmatch(r"\d", bloque["data-anio"].strip()):
            continue
        for item in bloque.select(".materia-item"):
            nombre = item.select_one(".mat-nombre")
            if nombre and _texto(nombre):
                _agregar(materias, _texto(nombre), int(bloque["data-anio"]))
    return desde_el_primero(materias)


def plan_tabla_anio_orden(html: str) -> list[tuple[str, int]]:
    """A table "Año | Orden | Materia | ..." whose year cell spans its rows
    ("1°" on the first row of the year only): a subject is a row with its
    order number ("01") then its name; the totals row has none."""
    materias: list[tuple[str, int]] = []
    anio = None
    for fila in BeautifulSoup(html or "", "html.parser").select("table tr"):
        celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
        if celdas and re.fullmatch(r"\d\s*[°º]", celdas[0]):
            anio = int(celdas[0][0])
            celdas = celdas[1:]
        if anio and len(celdas) >= 2 and re.fullmatch(r"\d{1,2}", celdas[0]) \
                and re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]{3}", celdas[1]):
            _agregar(materias, celdas[1], anio)
    return desde_el_primero(materias)


def plan_eco_unca(js: str, carrera: str) -> list[tuple[str, int]]:
    """UNCA Económicas' site is built by script: its bundle maps each career
    to the view that shows it (``{id:"Contador Público",component:Oi}``), the
    view groups an array of rows by their year (``Ti.reduce(...)``), and each
    row is ``{Año:"PRIMER AÑO",Código:"151",Asignatura:"Teoría Contable",...}``.
    Only rows under a year count: the optativas, the notes, the final
    integration space and the knowledge accreditation are not a year's
    subjects. A subject given by its chairs ("Derecho Civil (Cátedra A)",
    "(Cátedra B)") is one subject."""
    vista = re.search(r'\{id:"' + re.escape(carrera) + r'",component:([\w$]+)\}', js or "")
    if not vista:
        return []
    funcion = re.search(r"function " + re.escape(vista.group(1)) + r"\([^)]*\)\{.{0,300}?([\w$]+)\.reduce\(", js, re.S)
    if not funcion:
        return []
    arreglo = re.search(r"[^\w$]" + re.escape(funcion.group(1)) + r"=\[(\{A\u00f1o:.*?)\}\]", js, re.S)
    if not arreglo:
        return []
    materias: list[tuple[str, int]] = []
    for fila in re.finditer(r'A\u00f1o:"([^"]*)",C\u00f3digo:"[^"]*",Asignatura:"([^"]*)"', arreglo.group(1)):
        rotulo = fila.group(1)
        ordinal = re.search(r"(?i)\b(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[nñ]o\b", rotulo)
        if not ordinal or re.search(r"(?i)acreditaci", rotulo):
            continue
        nombre = re.sub(r"(?i)\s*\(c[aá]tedra\s+\w\)\s*$", "", fila.group(2))
        _agregar(materias, nombre, _ORDINALES[ordinal.group(1).lower()])
    return desde_el_primero(materias)


def plan_exactas_unsj(texto: str) -> list[tuple[str, int]]:
    """UNSJ Exactas' career brochures (``-layout`` text): under "plan de
    estudios", two columns of years ("1º AÑO" ... "4º AÑO" beside them), each
    a row per subject: its number, its name, its term ("1er Cuatrimestre",
    "Anual"). A name the column wrapped goes on in the line below, at the
    name's place. The plan ends at its "requisitos"."""
    lineas = texto.splitlines()
    inicio = next((i for i, l in enumerate(lineas) if re.fullmatch(r"\s*plan de estudios?\s*", l, re.I)), None)
    if inicio is None:
        return []
    cabecera = re.compile(r"([1-6])\s*[º°o]\s*A[ÑN]O\b")
    termino = r"(?:\s*\*+\s*|\s{2,}|\s+(?=\d\s*(?:er|do)\b))(?:\d\s*(?:er|do|ro|to)?\s*cuatrimestre|anual|semestral|cuatrim\w*|\d\s*(?:er|do)?\s*semestre)\b.*"
    fila = re.compile(r"\s*(\d{1,2})\s+(\S.*?)\**(?:" + termino + r")?$", re.I)
    # The right column starts where its first year heading does.
    corte = None
    for linea in lineas[inicio + 1:]:
        cab = list(cabecera.finditer(linea))
        if len(cab) >= 2:
            corte = cab[1].start()
            break
        if cab and cab[0].start() > 20:
            corte = cab[0].start()
            break
    anio = {0: None, 1: None}
    ultima: dict[int, list] = {0: None, 1: None}
    filas: list[list] = []
    for linea in lineas[inicio + 1:]:
        if re.match(r"\s*requisitos\b", linea, re.I):
            break
        partes = [linea[:corte], linea[corte:]] if corte else [linea, ""]
        for lado, parte in enumerate(partes):
            if not parte.strip():
                continue
            cab = cabecera.search(parte)
            if cab:
                anio[lado] = int(cab.group(1))
                ultima[lado] = None
                continue
            m = fila.fullmatch(parte)
            if m and anio[lado]:
                ultima[lado] = [int(m.group(1)), m.group(2).strip(), anio[lado]]
                filas.append(ultima[lado])
            elif ultima[lado] and not re.match(r"\s*\d", parte) and len(
                    resto := re.sub(termino + "$", "", parte, flags=re.I).strip(" *")) < 40 and resto and (
                    re.fullmatch(r"\s{2,}[a-záéíóúñ].*", parte) or _CONECTOR_FINAL.search(ultima[lado][1]) or ultima[lado][1].endswith(",")):
                ultima[lado][1] += " " + resto
                ultima[lado] = None
            elif re.search(r"(?i)universidad|facultad", parte):
                ultima[lado] = None
    numeros = [f[0] for f in filas]
    # The rows are numbered one after another: as many rows as the last number (a brochure may
    # print a number twice, Física's "13 Probabilidad" and "13 Análisis Numérico", in place of the next).
    if not filas or len(filas) != max(numeros) or len(set(numeros)) < len(filas) - 1:
        return []
    materias: list[tuple[str, int]] = []
    for numero, nombre, a in sorted(filas, key=lambda f: (f[2], f[0])):
        _agregar(materias, nombre, a)
    return desde_el_primero(materias)


def plan_codigos_con_anio(texto: str) -> list[tuple[str, int]]:
    """UNCA Tecnología's plans (``-layout`` text): a row per subject whose
    code carries its year ("EL-1001", "MN-3004": the first figure), then the
    name, then its term ("1° CUATR", "C-1", "A"). A name the cell wrapped
    has pieces in lines of their own: a piece above a code goes with that
    code, and a row left empty or ending on a connector ("GESTIÓN AMBIENTAL
    E HIGIENE Y") goes on with the piece below. Totals, optativas, the
    language accreditation and the final work have no code and are not
    read. Only a code's first row counts: the hours table repeats them."""
    # ("EL-1001": UNCA Tecnología; "1.01", "01.03", "2.09": UNER Administración.)
    # ("IN111 ANUAL ÁLGEBRA ...": UNaM Ingeniería, the term before the name; "1-1": UNaM Enfermería.)
    codigo = re.compile(r"^\s*(?:\d\s*[°º])?\s*(?:(?!IF-)([A-Z]{2,3})-?(\d)(\d{2,3})(?![\d-])|()0?([1-6])(\.\d{2}|-\d{1,2})(?![\d.,]))"
                        r"\s*(?:(?:ANUAL|CUAT\w*|\d\s*[°º]?\s*C\.?)\s{2,})?(.*)$")
    fuera = re.compile(r"(?i)total|optativa|electiva|idioma|trabajo final|pr[aá]ctica profesional|a[nñ]o\s+c[oó]digo|ordenanza|"
                       r"p[aá]gina|^IF-|cuatrimestr|semestr|unidad curricular|cr[eé]ditos|horas|carga|asignatura|cód")
    vistos: set[str] = set()
    filas: list[list] = []
    pendientes: list[str] = []
    sigue: list | None = None
    columna: int | None = None
    for linea in texto.splitlines():
        m = codigo.match(linea)
        if m:
            anio_del_codigo = int(m.group(2) or m.group(5))
            clave = f"{m.group(1) or ''}-{anio_del_codigo}{m.group(3) or m.group(6)[1:]}"
            resto_de_fila = m.group(7)
            if clave in vistos:
                pendientes, sigue = [], None
                continue
            vistos.add(clave)
            propio = re.split(r"\s{2,}", resto_de_fila.strip())[0] if resto_de_fila.strip() else ""
            propio = re.sub(r"(?i)\s+\d\s*[°º]\s*cuatr\.?$", "", propio)
            # (The term alone is not a name: "1° CUATR", "C-1", "A", "(#)".)
            if re.fullmatch(r"(?i)\d\s*[°º]\s*cuatr\.?|c-\d|a|\(#\)|anual", propio):
                propio = ""
            # (Only the correlatives on the row, "IN111-IN112-": its name is in the lines around it.)
            if re.match(r"[A-Z]{2,3}-?\d{3}", propio):
                propio = ""
            if propio:
                columna = linea.find(propio, m.start(7))
            fila = [" ".join(pendientes + [propio]).strip(), anio_del_codigo]
            filas.append(fila)
            pendientes = []
            sigue = fila if (not propio or _CONECTOR_FINAL.search(fila[0])) else None
            continue
        # (A year in the margin, or the row's term before its name, is blanked, keeping the columns.)
        pieza = re.sub(r"^(\s*)((?:\d\s*[°º]\s*C\.?|ANUAL)(?=\s{2})|\d\s*[°º](?!\s*C))",
                       lambda m: m.group(1) + " " * len(m.group(2)), linea)
        cuerpo = re.split(r"\s{2,}", pieza.strip())[0] if pieza.strip() else ""
        # (The header's own pieces: "HS. SEMANA", "CORRELATI-VAS".)
        sangria = len(pieza) - len(pieza.lstrip())
        # (A piece is at the names' column: the correlatives, further right, are not one.)
        if not cuerpo or fuera.search(cuerpo) or sangria < 6 or len(cuerpo) < 4 or anio_de(cuerpo) \
                or (columna is not None and abs(sangria - columna) > 10) \
                or re.fullmatch(r"(?i)hs\.?.*|semana\w*|correlati\w*|r[eé]gimen|asignatura|dict\.?|r[eé]g\.?", cuerpo) \
                or not re.fullmatch(r"[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜa-záéíóúñü0-9 ,.()/-]*", cuerpo):
            pendientes, sigue = [], None if not cuerpo else sigue
            if cuerpo:
                sigue = None
            continue
        if sigue is not None:
            sigue[0] = f"{sigue[0]} {cuerpo}".strip()
            if not _CONECTOR_FINAL.search(sigue[0]):
                sigue = None
        else:
            pendientes.append(cuerpo)
    if not filas or any(not f[0] or _CONECTOR_FINAL.search(f[0]) for f in filas):
        return []
    materias: list[tuple[str, int]] = []
    for nombre, anio in filas:
        _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


def plan_numerados_bajo_anios(texto: str) -> list[tuple[str, int]]:
    """A plan of studies' table (``-layout`` text) under year headings ("1º
    AÑO", "PRIMER AÑO:"), a row per subject numbered one after another
    through the whole plan ("1", "01", "13"), then its name, its term and
    hours. A name the cell wrapped goes on in the line below ("ESTRATIGRAFÍA
    Y GEOLOGÍA" / "HISTÓRICA"); a row whose name cell is empty has it
    centred, the lines just above and below it (UNCA Geología's
    "GEOLOGÍA ECONÓMICA DE" / "29" / "PROYECTOS"). Optativas, totals and
    footnotes are not subjects; the plan ends at the electives' table
    ("CUADRO I"). A plan whose numbers skip or repeat is not read."""
    encabezado = re.compile(r"^\s*(?:([1-6])\s*[º°]\s*A[ÑN]O|(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+A[ÑN]O)\s*:?\s*$", re.I)
    fila = re.compile(r"^\s*(\d{1,2})(?:\s+(.*))?$")
    termino = re.compile(r"(?i)\s+(?:\d\s*[º°]\s*c(?:uatr\.?)?|anual|cuatrimestral|semestral|#)(?:\s.*)?$")
    items: list[list] = []
    anio = None
    for linea in texto.splitlines():
        if re.match(r"\s*cuadro\b", linea, re.I):
            break
        e = encabezado.match(linea)
        if e:
            anio = int(e.group(1)) if e.group(1) else _ORDINALES[e.group(2).lower()]
            items.append(["corte"])
            continue
        if anio is None:
            continue
        m = fila.match(linea)
        resto = termino.sub("", " " + (m.group(2) or "")).strip() if m else ""
        if m and (not resto or re.match(r"[A-Za-zÁÉÍÓÚÑ(]", resto)):
            # (Another table numbered from 1 again after the plan, its optativas: the plan ends there.)
            if int(m.group(1)) == 1 and any(it[0] == "fila" for it in items):
                break
            nombre = termino.sub("", " " + re.split(r"\s{2,}", resto)[0]).strip() if resto else ""
            items.append(["fila", int(m.group(1)), nombre, anio])
            continue
        cuerpo = re.split(r"\s{2,}", linea.strip())[0] if linea.strip() else ""
        if cuerpo and re.fullmatch(r"[A-Za-zÁÉÍÓÚÑÜáéíóúñü][A-Za-zÁÉÍÓÚÑÜáéíóúñü ,.:()/-]*|\(\*+\)", cuerpo) \
                and len(linea) - len(linea.lstrip()) >= 4 and not re.search(
                    r"(?i)total|optativa|c[oó]digo|asignatura|t[ií]tulo|carga|p[aá]gina|modalidad|r[eé]gimen|"
                    r"semanal|horaria|correlativ|obs\.|dictado", cuerpo):
            items.append(["pieza", cuerpo])
        elif cuerpo:
            items.append(["corte"])
    usadas: set[int] = set()
    for i, item in enumerate(items):
        if item[0] != "fila" or item[2]:
            continue
        # A row with no name: its name is centred on it.
        if i > 0 and items[i - 1][0] == "pieza":
            item[2] = items[i - 1][1]
            usadas.add(i - 1)
        if i + 1 < len(items) and items[i + 1][0] == "pieza":
            item[2] = f"{item[2]} {items[i + 1][1]}".strip()
            usadas.add(i + 1)
    # A piece ending on a connector just above a row opens that row's name ("Conocimiento Científico y" /
    # "6  Metodología de la" / "Investigación": UNAJ).
    for i, item in enumerate(items):
        if item[0] == "pieza" and i not in usadas and (_CONECTOR_FINAL.search(item[1]) or item[1].endswith(":")) \
                and i + 1 < len(items) and items[i + 1][0] == "fila" and items[i + 1][2]:
            items[i + 1][2] = f"{item[1]} {items[i + 1][2]}"
            usadas.add(i)
    ultima = None
    for i, item in enumerate(items):
        if item[0] == "fila":
            ultima = item
        elif item[0] == "pieza" and i not in usadas and ultima is not None and items[i - 1][0] in ("fila", "pieza"):
            if not re.fullmatch(r"\(\*+\)", item[1]):
                ultima[2] = f"{ultima[2]} {item[1]}"
        elif item[0] == "corte":
            ultima = None
    filas = [it for it in items if it[0] == "fila"]
    if not filas or [f[1] for f in filas] != list(range(filas[0][1], filas[0][1] + len(filas))):
        return []
    materias: list[tuple[str, int]] = []
    for _, numero, nombre, a in filas:
        nombre = re.sub(r"\s*\(\*+\)\s*$", "", nombre)
        # (UNRN Geología: the next term's heading on the row, "... (CM1) SEGUNDO CUATRIMESTRE", and the
        # subject's code in brackets.)
        nombre = re.sub(r"(?i)\s+(?:(?:primer|segundo)\s+cuatrimestre|anual)\s*$", "", nombre)
        nombre = re.sub(r"\s*\([A-Z]{2,4}\d{1,3}\)\s*$", "", nombre)
        if not nombre or _CONECTOR_FINAL.search(nombre):
            return []
        _agregar(materias, nombre, a)
    return desde_el_primero(materias)


def plan_fcedu_uner(texto: str) -> list[tuple[str, int]]:
    """UNER Educación's plan sheets (``-layout`` text): a heading per term
    ("PRIMER AÑO | 1° cuatrimestre"), a line per subject with its credits and
    weekly hours. The lists of "Asignaturas optativas" offer a choice and
    are not read, nor the free credits or the intermediate degree's line."""
    encabezado = re.compile(r"^\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+A[ÑN]O\s*\|", re.I)
    materias: list[tuple[str, int]] = []
    anio = None
    optativas = False
    for linea in texto.splitlines():
        e = encabezado.match(linea)
        if e:
            anio, optativas = _ORDINALES[e.group(1).lower()], False
            continue
        if re.search(r"(?i)asignaturas optativas", linea):
            optativas = True
            continue
        m = re.match(r"^\s{6,}([A-ZÁÉÍÓÚÑ].*?)\s{2,}\d+(?:[.,]\d+)?\s+\d+(?:[.,]\d+)?\s*$", linea)
        if anio and m and not optativas and not re.search(r"(?i)cr[eé]ditos libres|t[ií]tulo", m.group(1)):
            _agregar(materias, m.group(1), anio)
    return desde_el_primero(materias)


def plan_fce_unju(texto: str) -> list[tuple[str, int]]:
    """UNJu Económicas' plans (``-layout`` text): under each term's heading
    ("PRIMER AÑO – PRIMER CUATRIMESTRE") a row per subject, its code ("L1",
    "A12") then its name, which the narrow cell breaks word by word into
    the lines below ("CONTABILIDAD    Y" / "ADMINISTRACIÓN" / "PARA" /
    "ECONOMISTAS"), then its term ("Cuatrimestral", "Anual"). The pieces
    below a row, at the name's column and before the term's, finish its
    name."""
    encabezado = re.compile(r"^\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+A[ÑN]O\b", re.I)
    fila = re.compile(r"^(\s*)([A-Z]{1,2}\d{1,2})\s+(.*?)\s*(Cuatrimestral|Anual|Semestral)\b")
    filas: list[list] = []
    anio = None
    actual = None
    for linea in texto.splitlines():
        e = encabezado.match(linea)
        if e:
            anio, actual = _ORDINALES[e.group(1).lower()], None
            continue
        m = fila.match(linea)
        if m and anio:
            actual = [m.group(3), anio, linea.index(m.group(4))]
            filas.append(actual)
            continue
        if actual is None:
            continue
        cuerpo = linea[:actual[2]].strip() if len(linea) > 0 else ""
        if not cuerpo:
            if not linea.strip():
                continue
            actual = None
            continue
        if re.fullmatch(r"[A-Za-zÁÉÍÓÚÑÜáéíóúñü][A-Za-zÁÉÍÓÚÑÜáéíóúñü ,.()-]*", cuerpo) and not fila.match(linea) \
                and len(linea) - len(linea.lstrip()) >= 3:
            actual[0] = f"{actual[0]} {cuerpo}"
        else:
            actual = None
    materias: list[tuple[str, int]] = []
    for nombre, a, _ in filas:
        _agregar(materias, re.sub(r"\s+", " ", nombre), a)
    return desde_el_primero(materias)


def plan_fce_unju_columnas(texto: str, columna: int) -> list[tuple[str, int]]:
    """UNJu Económicas' Plan 2000 (``-layout`` text), two careers side by side
    under "ESTRUCTURA CURRICULAR": Contador Público on the left (codes
    "C1"...), Licenciado en Administración on the right ("A1"...). Each term
    is headed "1ER AÑO 1ER CUATRIMESTRE" in both columns; a row is its code,
    its name (justified, so its words may be far apart) and its weekly
    hours; a name the cell wrapped goes on in the line below. ``columna`` is
    0 for the left career, 1 for the right one."""
    lineas = texto.splitlines()
    inicio = next((i for i, l in enumerate(lineas) if "ESTRUCTURA CURRICULAR" in l), None)
    if inicio is None:
        return []
    corte = None
    for linea in lineas[inicio:inicio + 6]:
        m = re.search(r"\S.*?\s{3,}(\S)", linea)
        if m and re.search(r"(?i)a[nñ]o|contador|licenciad", linea):
            corte = m.start(1)
            break
    if corte is None:
        return []
    encabezado = re.compile(r"^\s*(\d)\s*(?:ER|DO|RO|TO|°|º)\s+A[ÑN]O\b", re.I)
    fila = re.compile(r"^\s*([A-Z]\d{1,2})\s+(.+?)\s+\d+\s*$")
    filas: list[list] = []
    anio = None
    actual = None
    vistos: set[str] = set()
    for linea in lineas[inicio:]:
        # (The right column does not start at the same place on every page: a row is cut where the
        # other career's code is.)
        otro = re.search(r"\s{2,}([A-Z]\d{1,2})\s", linea[12:])
        donde = 12 + otro.start() if otro and re.match(r"\s*[A-Z]\d{1,2}\s", linea) else corte
        parte = linea[:donde] if columna == 0 else linea[donde:]
        codigo = re.match(r"\s*([A-Z]\d{1,2})\s", parte)
        if codigo:
            # (The plan's other tables list the codes again, from the first; the plan itself may print
            # one twice, the Administración's "A8".)
            if codigo.group(1)[1:] == "1" and codigo.group(1) in vistos:
                break
            vistos.add(codigo.group(1))
        # (A term's heading is in both columns: the first one is the left career's, the second the right one's.)
        cabeceras = list(re.finditer(r"(\d)\s*(?:ER|DO|RO|TO|°|º)\s+A[ÑN]O\b", linea, re.I))
        if len(cabeceras) > columna:
            anio, actual = int(cabeceras[columna].group(1)), None
            continue
        if cabeceras:
            continue
        m = fila.match(parte)
        if m and anio:
            actual = [m.group(2), anio]
            filas.append(actual)
            continue
        cuerpo = parte.strip()
        if actual and cuerpo and re.fullmatch(r"[A-Za-zÁÉÍÓÚÑÜáéíóúñü][A-Za-zÁÉÍÓÚÑÜáéíóúñü ,.()-]*", cuerpo) \
                and not re.search(r"(?i)total|horas|materias|contador|licenciad", cuerpo):
            actual[0] = f"{actual[0]} {cuerpo}"
        else:
            actual = None
    materias: list[tuple[str, int]] = []
    for nombre, a in filas:
        _agregar(materias, re.sub(r"\s+", " ", nombre), a)
    return desde_el_primero(materias)


def plan_programa_fceqyn(html: str) -> list[tuple[str, int]]:
    """UNaM Exactas' "Programa" page of each career: a table per year,
    headed "1º Año" just above it, its rows "Materia | Profesor Responsable
    | Equipo de Cátedra | Resolución". The subject is the first cell; the
    header row is not one."""
    materias: list[tuple[str, int]] = []
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        titulo = tabla.find_previous(["h1", "h2", "h3", "h4", "h5", "h6", "strong"])
        anio = anio_de(_texto(titulo)) if titulo else None
        if not anio:
            continue
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            if celdas and celdas[0] and not re.fullmatch(r"(?i)materias?|asignaturas?", celdas[0]):
                _agregar(materias, celdas[0], anio)
    return desde_el_primero(materias)


def plan_fcf_unam(html: str) -> list[tuple[str, int]]:
    """UNaM Forestales' career pages: under "PLAN DE ESTUDIO" a heading per
    year ("PRIMER AÑO"), its terms' headings ("Primer Cuatrimestre", not
    subjects) and a line per subject. The plan ends at the page's
    "Contacto" or its link to the whole plan; a numbered line ("1. Botánica")
    is written without its number."""
    lineas = BeautifulSoup(html or "", "html.parser").get_text("\n", strip=True).split("\n")
    inicio = next((i for i, l in enumerate(lineas) if re.fullmatch(r"(?i)plan de estudios?", l.strip())), None)
    if inicio is None:
        return []
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in lineas[inicio + 1:]:
        linea = clean_text(linea)
        if re.match(r"(?i)contacto$|plan de estudios? completo|m[aá]s carreras", linea):
            break
        if anio_de(linea) and len(linea) < 20:
            anio = anio_de(linea)
            continue
        if re.fullmatch(r"(?i)(?:primer|segundo)\s+cuatrimestre|anual", linea) or not anio:
            continue
        _agregar(materias, re.sub(r"^\d{1,2}\s*[.)-]\s*", "", linea), anio)
    return desde_el_primero(materias)


def plan_fio_unam(html: str) -> list[tuple[str, int]]:
    """UNaM Ingeniería (Oberá)'s plan articles: a table per year, in order,
    its rows "Cód. | Rég. Dict. | Asignatura | horas", the subjects numbered
    one after another through the plan. The correlatives' tables after them
    number the subjects again from 1: there the plan ends."""
    materias: list[tuple[str, int]] = []
    anio = 0
    ultimo = 0
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        filas = [[_texto(c) for c in tr.find_all(["td", "th"])] for tr in tabla.find_all("tr")]
        numeradas = [f for f in filas if len(f) >= 3 and re.fullmatch(r"\d{1,2}", f[0]) and f[2]]
        if not numeradas:
            continue
        if int(numeradas[0][0]) != ultimo + 1:
            break
        anio += 1
        for f in numeradas:
            ultimo = int(f[0])
            _agregar(materias, f[2], anio)
    return desde_el_primero(materias)


def plan_hum_unne(html: str) -> list[tuple[str, int]]:
    """UNNE Humanidades' career pages: an accordion item per year, titled
    "Primer nivel — 6 asignaturas" (or "Primer año — 9 asignaturas · 726 hs
    reloj", "Primer nivel · Ciclo inicial — 4 asignaturas"), its list one
    subject an item. A level is a year. The title's count is the page's own
    and is not checked: the list is what the plan names."""
    materias: list[tuple[str, int]] = []
    for item in BeautifulSoup(html or "", "html.parser").select(".elementor-accordion-item"):
        titulo = item.select_one(".elementor-accordion-title, .elementor-tab-title")
        ordinal = re.match(r"(?i)\s*(primer|segundo|tercer|cuarto|quinto|sexto)\w*\s+(?:nivel|a[nñ]o)\b", _texto(titulo)) \
            if titulo else None
        if not ordinal:
            continue
        anio = _ORDINALES[ordinal.group(1).lower()]
        for li in item.select(".elementor-tab-content li"):
            # (Educación Inicial's items go on with the term, the hours and the correlatives:
            # "Teoría de la Educación 1.º cuatrimestre · 96 hs Sin correlativas.")
            nombre = re.split(r"\s+(?:\d\.?\s*[º°]?\s*cuatrimestre|anual|introducci[oó]n)\s*·", _texto(li), flags=re.I)[0]
            _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


def plan_fce_unp(html: str) -> list[tuple[str, int]]:
    """UNPSJB Económicas' career pages: a table per term, headed "Año 1 · 1°
    Cuatrimestre" just above it, its rows "Código | Asignatura | Hs sem. | Hs
    totales | Correlativas". A subject is a row with its code; the mark
    after some names ("Contabilidad I +") is not part of them. A page whose
    terms are headed by cycle (Administración's "Ciclo Inicial") is not
    read: its cycles are not years."""
    materias: list[tuple[str, int]] = []
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        titulo = tabla.find_previous(string=re.compile(r"(?i)a[nñ]o\s*\d\s*·"))
        anio = re.search(r"(?i)a[nñ]o\s*(\d)", titulo) if titulo else None
        if not anio:
            continue
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            if len(celdas) >= 2 and re.fullmatch(r"\d{2,4}", celdas[0]) and celdas[1]:
                # ("Política Económica · A distancia": how it is taught, Economía's.)
                nombre = re.sub(r"\s*·\s*(?:a distancia|presencial|virtual|h[ií]brid\w*)\s*$", "", celdas[1], flags=re.I)
                _agregar(materias, re.sub(r"\s*\+\s*$", "", nombre), int(anio.group(1)))
    return desde_el_primero(materias)


def plan_lsi_unne(html: str, intermedio: bool = False) -> list[tuple[str, int]]:
    """UNNE Exactas' Sistemas de Información page: one table, a row per year
    ("PRIMER AÑO") over the numbered subjects ("1 | Álgebra | Cuatrimestral
    | 128 | Presencial"). A row "Obtención del título de pregrado Analista
    Programador Universitario" closes the intermediate degree's part: with
    ``intermedio`` the plan ends there."""
    materias: list[tuple[str, int]] = []
    anio = None
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        for fila in tabla.find_all("tr"):
            celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
            if not celdas:
                continue
            if re.search(r"(?i)obtenci[oó]n del t[ií]tulo", celdas[0]):
                if intermedio:
                    return desde_el_primero(materias)
                continue
            if len(celdas) == 1 and anio_de(celdas[0]):
                anio = anio_de(celdas[0])
                continue
            if anio and len(celdas) >= 2 and re.fullmatch(r"\d{1,2}", celdas[0]) and celdas[1]:
                _agregar(materias, celdas[1], anio)
    return [] if intermedio else desde_el_primero(materias)


_ANIO_UNNE = re.compile(r"(?i)^(primer|segundo|ter?c?er?o?|cuarto|quinto|sexto)\s+a[nñ]o$")


def _anio_unne(linea: str) -> int | None:
    """"PRIMER AÑO" ... "SEXTO AÑO", also UNNE Química's "TECERO AÑO"."""
    m = _ANIO_UNNE.match(linea.strip())
    if not m:
        return None
    clave = m.group(1).lower()
    return 3 if clave.startswith("te") else _ORDINALES[clave]


def plan_vet_unne(html: str) -> list[tuple[str, int]]:
    """UNNE Veterinarias' plan page: under each year ("Primer Año") each
    subject's name, then "Docentes:" and its teachers. A subject is the line
    just before a "Docentes:"."""
    lineas = [clean_text(l) for l in BeautifulSoup(html or "", "html.parser").get_text("\n", strip=True).split("\n")]
    materias: list[tuple[str, int]] = []
    anio = None
    for i, linea in enumerate(lineas):
        if _anio_unne(linea):
            anio = _anio_unne(linea)
            continue
        if anio and i + 1 < len(lineas) and re.fullmatch(r"(?i)docentes?:?", lineas[i + 1]):
            _agregar(materias, linea, anio)
    return desde_el_primero(materias)


def plan_lineas_unne(html: str) -> list[tuple[str, int]]:
    """UNNE Exactas' and Agrarias' plan pages: under each year ("PRIMER AÑO")
    its terms' headings ("PRIMER CUATRIMESTRE", "1er. CUATRIMESTRE",
    "ANUALES": not subjects, the year goes on) and a line per subject, maybe
    bulleted. "(Bimestral)", alone or after a name, is how it is taught. The
    plan ends at its "Otros requisitos" or "Equipo"."""
    lineas = [clean_text(l) for l in BeautifulSoup(html or "", "html.parser").get_text("\n", strip=True).split("\n")]
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in lineas:
        if _anio_unne(linea):
            anio = _anio_unne(linea)
            continue
        if not anio:
            continue
        if re.match(r"(?i)otros requisitos|equipo\b|secretar[ií]a", linea):
            break
        linea = re.sub(r"(?i)\s*\(bimestral\)\s*$", "", linea.lstrip("•· ").strip())
        if not linea or re.fullmatch(r"(?i)(?:primer|segundo|\d\s*(?:er|do)\.?)\s+cuatrimestre|anuales", linea):
            continue
        _agregar(materias, linea, anio)
    return desde_el_primero(materias)


def plan_seccion_fhu_unse(html: str, seccion: str) -> list[tuple[str, int]]:
    """UNSE Humanidades' "Asignaturas" pages that hold more than one career
    (Educación para la Salud: the Profesorado's and the Tecnicatura's): the
    career's section starts at its heading in capitals ("PROFESORADO EN
    EDUCACIÓN PARA LA SALUD"), with "1° AÑO" headings, their terms' headings
    (not subjects) and a line per subject. The section ends at the next
    career's heading or the page's "Sitios"."""
    lineas = [clean_text(l) for l in BeautifulSoup(html or "", "html.parser").get_text("\n", strip=True).split("\n")]
    clave = comparison_key(seccion)
    inicio = next((i for i, l in enumerate(lineas) if l.isupper() and comparison_key(l) == clave), None)
    if inicio is None:
        return []
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in lineas[inicio + 1:]:
        if re.fullmatch(r"(?i)sitios|enlaces", linea) or (linea.isupper() and re.match(r"(?i)(?:profesorado|tecnicatura|licenciatura)\b", linea)):
            break
        m = re.fullmatch(r"(?i)([1-6])\s*[°º]\s*a[nñ]o", linea)
        if m:
            anio = int(m.group(1))
            continue
        if anio and not re.fullmatch(r"(?i)\d\s*(?:[°º]|er|do)\s*cuatrimestre", linea):
            _agregar(materias, linea.rstrip(". "), anio)
    return desde_el_primero(materias)


def plan_fcf_unse(html: str) -> list[tuple[str, int]]:
    """UNSE Forestales' course pages: under each year ("Primer Año") a line
    per subject with its code ("511 Matemática"). Only coded lines are
    subjects; the page's menu and footer after them are not."""
    lineas = [clean_text(l) for l in BeautifulSoup(html or "", "html.parser").get_text("\n", strip=True).split("\n")]
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in lineas:
        if anio_de(linea) and len(linea) < 15:
            anio = anio_de(linea)
            continue
        m = re.fullmatch(r"(\d{3})\s+(\S.*)", linea)
        if anio and m:
            _agregar(materias, m.group(2), anio)
    return desde_el_primero(materias)


def plan_ing_unrc(html: str) -> list[tuple[str, int]]:
    """UNRC Ingeniería's plan pages ("grado-*_plan.php"): under each year
    ("PRIMER AÑO") its terms and a line per subject, with its code ("0401
    Calculo I") on some pages and without it on others; the reading that
    gives more subjects is the page's. The footnote mark "(*)" before the
    optativas, the footnote itself ("(*) Las correlativas dependerán ...")
    and the electives of each orientation ("Redes de Acceso E1": a choice,
    not the plan's) are left out."""
    lineas = [clean_text(l) for l in BeautifulSoup(html or "", "html.parser").get_text("\n", strip=True).split("\n")]
    sin_codigo = [(n, a) for n, a in plan_por_anios(html)
                  if not re.match(r"(?i)\(\*\)\s*las correlativas", n)
                  and not re.fullmatch(r"(?i)(?:\(\*\)\s*)?optativa\s+[IVX]+", n)]
    con_codigo: list[tuple[str, int]] = []
    anio = None
    for linea in lineas:
        if anio_de(linea) and len(linea) < 15:
            anio = anio_de(linea)
            continue
        m = re.fullmatch(r"(\d{4})\s+(\S.*)", linea)
        if anio and m:
            _agregar(con_codigo, m.group(2), anio)
    materias = con_codigo if len(desde_el_primero(con_codigo)) > len(sin_codigo) else sin_codigo
    return desde_el_primero([(n, a) for n, a in materias if not re.search(r"\sE\d$", n)])


def plan_fhaycs_uader(html: str) -> list[tuple[str, int]]:
    """UADER Humanidades' career pages: after "PLAN DE ESTUDIOS" a line per
    year ("1º", "2º") and one per subject with its term after it
    ("Pedagogía. (1º Cuatrimestre)", "(Anual)"). The plan ends at the
    languages to choose ("Dos niveles de idiomas a elegir") or the page's
    footer. A page that marks only its first year (the rest in unlabelled
    blocks) is not read: its subjects would all fall in the first."""
    lineas = [clean_text(l) for l in BeautifulSoup(html or "", "html.parser").get_text("\n", strip=True).split("\n")]
    inicio = next((i for i, l in enumerate(lineas) if re.fullmatch(r"(?i)plan de estudios?", l)), None)
    if inicio is None:
        return []
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in lineas[inicio + 1:]:
        # (The choices after the plan: "Espacios curriculares optativos", "Seminarios temáticos optativos",
        # "Otro Requisito", "Niveles de Idioma".)
        if re.match(r"(?i)©|dos niveles de idiomas|idiomas a elegir|niveles de idioma|otros? requisitos?$|"
                    r"(?:espacios curriculares|seminarios(?: tem[aá]ticos)?)\s+optativos", linea):
            break
        m = re.fullmatch(r"([1-6])\s*[º°]", linea)
        if m:
            anio = int(m.group(1))
            continue
        if anio:
            nombre = re.sub(r"\s*\((?:\d\s*[º°]\s*cuatrimestre|anual|cuatrimestral)\)\s*$", "", linea, flags=re.I)
            _agregar(materias, nombre.rstrip(". "), anio)
    if len({a for _, a in materias}) < 2:
        return []
    return desde_el_primero(materias)


def plan_programas_salud_unlpam(html: str) -> list[tuple[str, int]]:
    """UNLPam Salud's "Programas" pages: a heading per year ("1°año") and a
    line per subject, each a link to its programme; the leftovers of a
    correction's link ("- (", "rectificación disponible aquí", ")") are not
    subjects. The list ends at the page's "Artículo siguiente"."""
    lineas = [clean_text(l) for l in BeautifulSoup(html or "", "html.parser").get_text("\n", strip=True).split("\n")]
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in lineas:
        if re.match(r"(?i)art[ií]culo siguiente|siguiente$", linea):
            break
        m = re.fullmatch(r"(?i)([1-6])\s*[°º]\s*a[nñ]o", linea)
        if m:
            anio = int(m.group(1))
            continue
        if anio and not re.fullmatch(r"(?i)-?\s*\(?|\)|rectificaci[oó]n disponible aqu[ií]", linea):
            _agregar(materias, linea, anio)
    return desde_el_primero(materias)


def plan_fce_unlpam(texto: str) -> list[tuple[str, int]]:
    """UNLPam Económicas' correlatives sheets (``-layout`` text): columns "Año
    | Cuat. | Cód. | Obligación curricular | Carácter | ...", a row per
    subject with its code ("1.4": year and number). The name is the first
    run of text after the code (the next column is three spaces or more
    away). A name the cell wrapped is centred on its row: the lines just
    above and below, at the names' column, go with a row whose own cell is
    empty, and a line left over goes with the row above it. The columns move
    from page to page: each page's header gives them again."""
    codigo = re.compile(r"^(\s{4,}|.{0,20}?\s)([1-6])\.(\d{1,2})(?=\s)")
    items: list[list] = []
    vistos: set[str] = set()
    columna = None
    for linea in texto.splitlines():
        cab = re.search(r"(?i)obligaci[oó]n curricular", linea)
        if cab:
            columna = cab.start()
            items.append(["corte"])
            continue
        if columna is None or not linea.strip():
            continue
        m = codigo.match(linea)
        if m and m.end() <= columna + 2:
            clave = f"{m.group(2)}.{m.group(3)}"
            if clave in vistos:
                break
            vistos.add(clave)
            resto = linea[m.end():]
            nombre = re.split(r"\s{3,}", resto.strip())[0] if resto.strip() and len(resto) - len(resto.lstrip()) < 12 else ""
            if re.fullmatch(r"(?i)te[oó]rico(?:-pr[aá]ctico)?|pr[aá]ctico", nombre):
                nombre = ""
            items.append(["fila", nombre, int(m.group(2))])
            continue
        sangria = len(linea) - len(linea.lstrip())
        cuerpo = re.split(r"\s{3,}", linea.strip())[0]
        if abs(sangria - columna) <= 10 and re.fullmatch(r"[A-ZÁÉÍÓÚÑa-záéíóúñ][\w ,.()/-]*", cuerpo) \
                and not re.fullmatch(r"(?i)te[oó]rico(?:-pr[aá]ctico)?|pr[aá]ctico", cuerpo):
            items.append(["pieza", cuerpo])
        else:
            items.append(["corte"])
    usadas: set[int] = set()
    for i, it in enumerate(items):
        if it[0] == "fila" and not it[1]:
            if i > 0 and items[i - 1][0] == "pieza":
                it[1] = items[i - 1][1]
                usadas.add(i - 1)
            if i + 1 < len(items) and items[i + 1][0] == "pieza":
                it[1] = f"{it[1]} {items[i + 1][1]}".strip()
                usadas.add(i + 1)
    ultima = None
    for i, it in enumerate(items):
        if it[0] == "fila":
            ultima = it
        elif it[0] == "pieza" and i not in usadas and ultima is not None:
            ultima[1] = f"{ultima[1]} {it[1]}"
        elif it[0] == "corte":
            ultima = None
    materias: list[tuple[str, int]] = []
    for _, nombre, anio in [it for it in items if it[0] == "fila"]:
        if not nombre or _CONECTOR_FINAL.search(nombre) or nombre.endswith(","):
            return []
        _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


def plan_semestres_umaza(html: str) -> list[tuple[str, int]]:
    """UMaza's career pages laid out by semester ("PRIMER SEMESTRE" ...
    "CUARTO SEMESTRE", its completion cycles; "Primer semestre" ... in
    Educación Inicial), a line per subject. A semester's year is half its
    number, rounded up. The plan ends at the hours' total, the curricular
    design or the degree."""
    lineas = [clean_text(l) for l in BeautifulSoup(html or "", "html.parser").get_text("\n", strip=True).split("\n")]
    materias: list[tuple[str, int]] = []
    semestre = None
    for linea in lineas:
        m = re.fullmatch(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto)\s+(semestre|a[nñ]o)", linea)
        if m:
            numero = _ORDINALES[m.group(1).lower()]
            # (Podología's pages go by year: a year is its first semester.)
            semestre = numero if m.group(2).lower() == "semestre" else 2 * numero - 1
            continue
        if semestre is None:
            continue
        if re.match(r"(?i)horas totales|dise[nñ]o curricular|t[ií]tulo\b|carga horaria", linea):
            break
        # (Podología's university physical activity programme is a requirement, not a subject.)
        if re.match(r"(?i)pafu\b", linea):
            continue
        _agregar(materias, linea, (semestre + 1) // 2)
    return desde_el_primero(materias)


def plan_fi_unmdp(texto: str) -> list[tuple[str, int]]:
    """UNMdP Ingeniería's "Plan de Estudios 2024" sheets (``-layout`` text):
    a heading per year ("PRIMER AÑO"), a row per subject: its term's number
    in the margin, its name, its code ("INGM101", "ING3201"), hours, credits
    and correlatives to the right. A name the cell wrapped is centred on its
    code's row, whose own name cell is then empty: its lines just above and
    below, left of the codes' column, are the name."""
    codigo = re.compile(r"\bING[A-Z]?\d{3,4}\b")
    lineas = texto.splitlines()
    columna = None
    for linea in lineas:
        m = codigo.search(linea)
        if m:
            columna = m.start()
            break
    if columna is None:
        return []

    def izquierda(linea: str) -> str:
        """The name's cell: the first run of text, if it starts left of the codes (the term's number
        in the margin is not part of it; the correlatives, further right, are not either)."""
        linea = re.sub(r"^\s{0,2}\d{1,2}\s", "   ", linea)
        if not linea.strip() or len(linea) - len(linea.lstrip()) >= columna - 4:
            return ""
        return clean_text(re.split(r"\s{3,}", linea.strip())[0])

    items: list[list] = []
    anio = None
    for linea in lineas:
        cab = re.fullmatch(r"\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+A[ÑN]O\s*", linea)
        if cab:
            anio = _ORDINALES[cab.group(1).lower()]
            items.append(["corte"])
            continue
        if anio is None:
            continue
        m = codigo.search(linea)
        if m:
            items.append(["fila", izquierda(linea[:m.start()]), anio])
            continue
        texto_izq = izquierda(linea)
        if texto_izq and re.match(r"[A-ZÁÉÍÓÚÑa-záéíóúñ]", texto_izq):
            items.append(["pieza", texto_izq])
        elif linea.strip():
            items.append(["otro"])
    usadas: set[int] = set()
    for i, it in enumerate(items):
        if it[0] == "fila" and not it[1]:
            if i > 0 and items[i - 1][0] == "pieza" and i - 1 not in usadas:
                it[1] = items[i - 1][1]
                usadas.add(i - 1)
            if i + 1 < len(items) and items[i + 1][0] == "pieza":
                it[1] = f"{it[1]} {items[i + 1][1]}".strip()
                usadas.add(i + 1)
    materias: list[tuple[str, int]] = []
    for it in items:
        if it[0] != "fila":
            continue
        # ("Algebra I-A", "Física A": a capital letter alone is a section, not the connector "a".)
        if not it[1] or re.search(r"(?:\b(?:de|del|el|la|las|los|y|e|en|con|para|por|a)|[(-])$", it[1]):
            return []
        _agregar(materias, it[1], it[2])
    return desde_el_primero(materias)


def plan_unq_periodos(html: str) -> list[tuple[str, int]]:
    """UNQ's career pages laid out by period: a row "Primer Semestre" over
    its subjects (Terapia Ocupacional), or a table per term headed "Cursos 1º
    Cuatrimestre" (Música y Tecnología). In a subject's row the name is the
    last text cell before the numbers (an area may come first: "Terapia
    Ocupacional | Fundamentos Teóricos ... | 8 | ..."). A period's year is
    half its number, rounded up; the totals' rows are not subjects."""
    materias: list[tuple[str, int]] = []
    periodo = None
    for fila in BeautifulSoup(html or "", "html.parser").select("table tr"):
        celdas = [_texto(c) for c in fila.find_all(["td", "th"])]
        if not celdas:
            continue
        cabecera = next((re.search(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto|s[eé]ptimo|octavo|noveno|d[eé]cimo)\s+"
                                   r"(?:semestre|cuatrimestre)|(\d{1,2})\s*[º°]\s*(?:semestre|cuatrimestre)", c)
                         for c in celdas if re.search(r"(?i)semestre|cuatrimestre", c) and len(c) < 40), None)
        if cabecera:
            periodo = _CUATRIMESTRES.get(cabecera.group(1).lower()) if cabecera.group(1) else int(cabecera.group(2))
            continue
        if periodo is None or re.match(r"(?i)total", celdas[0]):
            continue
        nombre = None
        for celda in celdas:
            if re.fullmatch(r"[\d.,\s]+(?:hs\.?)?", celda) and nombre:
                break
            if re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3}", celda) and celda != "—":
                nombre = celda
        # ("Cursos ofrecidos por el Área de Comunicación": an elective to choose, not a subject.)
        if nombre and not re.match(r"(?i)cursos (?:ofrecidos|correspondientes)\b|totales?$", nombre):
            _agregar(materias, nombre.rstrip(". "), (periodo + 1) // 2)
    return desde_el_primero(materias)


def plan_exactas_unlp(texto: str) -> list[tuple[str, int]]:
    """UNLP Exactas' plan sheets (``-layout`` text): a heading per year
    ("PRIMER AÑO") and per semester, a row per subject: its SIU code
    ("A0201"), its name, its previous subjects' codes and its weekly hours.
    A name the cell wrapped goes on in the line below, alone at the names'
    column. Optativas and the electives' lists after the plan are left out."""
    encabezado = re.compile(r"^\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+A[ÑN]O\s*$")
    fila = re.compile(r"^\s*([A-Z]{1,2}\d{3,4})\s+(\S.*?)(?:\s{3,}.*)?$")
    materias: list[list] = []
    anio = None
    ultima = None
    nucleos = False
    nucleo = 0
    codigos: list[str] = []
    apariciones: dict[str, set[int]] = {}
    vistos: set[str] = set()
    for linea in texto.splitlines():
        e = encabezado.match(linea)
        if e:
            anio, ultima = _ORDINALES[e.group(1).lower()], None
            continue
        if anio is None:
            continue
        if re.match(r"(?i)\s*(?:asignaturas optativas|optativas|electivas)\b", linea):
            break
        # Química's orientations ("NÚCLEO A" to "D") after the common years: a student
        # takes one, so only what every student takes is the plan (the common years and
        # what is in all the orientations); the subjects of one orientation are not.
        if re.fullmatch(r"\s*N[ÚU]CLEO\s+[A-Z]\s*", linea):
            nucleos, ultima = True, None
            nucleo += 1
            continue
        m = fila.match(linea)
        if m:
            if m.group(1) in vistos:
                if not nucleos:
                    break
                apariciones.setdefault(m.group(1), set()).add(nucleo)
                ultima = None
                continue
            vistos.add(m.group(1))
            if nucleos:
                apariciones[m.group(1)] = {nucleo}
            codigos.append(m.group(1))
            ultima = [m.group(2).strip(), anio]
            materias.append(ultima)
            inicio_del_nombre = m.start(2)
            fin_del_nombre = m.start(2) + len(m.group(2).strip())
            continue
        cuerpo = re.split(r"\s{3,}", linea.strip())[0] if linea.strip() else ""
        sangria = len(linea) - len(linea.lstrip())
        # (A line at the hours' column, "totales" under "320 h", is not the name's;
        # one alone under the name, "Analítica" under "Álgebra, Cálculo Numérico y
        # Geometría", ends it.)
        if ultima and cuerpo and sangria < fin_del_nombre and re.fullmatch(r"[a-záéíóúñA-ZÁÉÍÓÚÑ][\w ,.()/-]*", cuerpo) \
                and not re.match(r"[A-Z]{1,2}\d{3,4}\b", cuerpo) \
                and not re.match(r"(?i)(?:primer|segundo)\s+semestre|anual", cuerpo) \
                and not re.search(r"(?i)facultad|universidad", cuerpo) \
                and (_CONECTOR_FINAL.search(ultima[0]) or cuerpo[:1].islower()
                     or (cuerpo == linea.strip() and sangria >= inicio_del_nombre)):
            ultima[0] = f"{ultima[0]} {cuerpo}"
        elif cuerpo:
            ultima = None
    resultado: list[tuple[str, int]] = []
    for (nombre, a), codigo in zip(materias, codigos):
        # ("Materia Optativa: 1 a elección", "Materias Optativas (*): 2 a elección totales": a choice.)
        if re.match(r"(?i)materias?\s+optativas?", nombre):
            continue
        if _CONECTOR_FINAL.search(nombre):
            return []
        if codigo in apariciones and len(apariciones[codigo]) < nucleo:
            continue
        _agregar(resultado, nombre, a)
    return desde_el_primero(resultado)


def plan_unlam_pdf(texto: str) -> list[tuple[str, int]]:
    """UNLaM's plan sheets (``pdftotext -layout``): a header ("Cantidad de Materias 48") and a
    row per subject: its code, its name, its year, its previous subjects and its hours
    ("01023 ANALISIS MATEMATICO I   1   ---   8.00   128.00"), the header repeated on each page.
    The plan is read only when the rows are as many as the sheet says: a sheet that lists
    fewer (Diseño Gráfico: 31 declared, 21 listed) is missing subjects."""
    declaradas = re.search(r"Cantidad de Materias\s+(\d+)", texto or "")
    fila = re.compile(r"^\s*(\d{5})\s+(\S.*?\S)\s+([1-6])\s{2,}\S.*?\s\d+\.\d{2}\s+\d+\.\d{2}\s*$")
    materias: list[tuple[str, int]] = []
    codigos: set[str] = set()
    for linea in (texto or "").splitlines():
        m = fila.match(linea)
        if not m:
            continue
        if m.group(1) in codigos:
            return []
        codigos.add(m.group(1))
        _agregar(materias, m.group(2), int(m.group(3)))
    if not declaradas or len(codigos) != int(declaradas.group(1)) or len(materias) != len(codigos):
        return []
    return materias


def plan_tablas_unaj(ruta: str) -> list[tuple[str, int]]:
    """UNAJ's "Listado de asignaturas y correlatividades" (PDF with ruled tables): a row per
    subject with its number, (a code,) its name whole in its cell, its hours and its term,
    under a row per year ("Primer Año", "PRIMER AÑO DE ESTUDIO") and per term. The numbers
    must run 1, 2, 3... with none missing: a plan that skips one is not read whole."""
    import pdfplumber

    anio_de_fila = re.compile(r"(?i)^(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o\b")
    codigo = re.compile(r"[A-Z]{1,3}\d{3,5}")
    materias: list[tuple[str, int]] = []
    numeros: list[int] = []
    anio = None
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [clean_text((c or "").replace("\n", " ")) for c in fila]
                    if not any(celdas):
                        continue
                    encabezado = anio_de_fila.match(celdas[0])
                    if encabezado:
                        anio = _NUMERO_DE_ANIO[encabezado.group(1).lower()]
                        continue
                    if not re.fullmatch(r"\d{1,3}", celdas[0]) or anio is None:
                        continue
                    nombre = next((c for c in celdas[1:] if re.search(r"[^\W\d_]{3}", c) and not codigo.fullmatch(c)), "")
                    if not nombre:
                        return []
                    numeros.append(int(celdas[0]))
                    # "Taller trabajo integrador (2)": the call of a note under the table.
                    _agregar(materias, re.sub(r"\s*\(\d\)$", "", nombre), anio)
    if not materias or numeros != list(range(1, len(numeros) + 1)) or len(materias) != len(numeros):
        return []
    return materias


def plan_ingenieria_unlam(html: str) -> list[tuple[str, int]]:
    """The UNLaM's engineering department pages (ingenieria.unlam.edu.ar, "Plan de estudio"): a
    heading per year ("Primer año"), a table per term under it whose rows are the subject's
    code (four figures), its name, its term, its weekly hours and its previous subjects. A
    plan with a year left out is not read."""
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    anio = None
    for nodo in soup.descendants:
        if isinstance(nodo, str):
            m = re.fullmatch(r"(?i)\s*(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o\s*", nodo)
            if m:
                anio = _NUMERO_DE_ANIO[m.group(1).lower()]
        elif nodo.name == "tr" and anio is not None:
            celdas = [clean_text(c.get_text(" ")) for c in nodo.find_all(["td", "th"])]
            if len(celdas) >= 2 and re.fullmatch(r"\d{4}", celdas[0]) and celdas[1]:
                _agregar(materias, celdas[1], anio)
    if sorted({a for _, a in materias}) != list(range(1, max((a for _, a in materias), default=0) + 1)):
        return []
    return materias


def plan_docx_cuatrimestres(ruta: str) -> list[tuple[str, int]]:
    """A plan sheet in Word (UNDAV's tecnicaturas a distancia): one table whose rows are the
    subjects, numbered 1, 2, 3..., under a row per term ("Primer cuatrimestre" ...), two terms
    to the year; the sheet says its length ("Duración de la Carrera: 3 años"), which the last term
    must reach. The slot of the electives ("Asignaturas Optativas, Electivas y/o Afines") is a
    choice, not a subject; the final work, a row of its own without a number, is one. The
    numbers must run without a gap."""
    import zipfile
    from xml.etree import ElementTree as ET

    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    raiz = ET.fromstring(zipfile.ZipFile(ruta).read("word/document.xml"))
    texto = " ".join("".join(t.text or "" for t in p.iter(w + "t")) for p in raiz.iter(w + "p"))
    duracion = re.search(r"Duraci[oó]n de la Carrera\s+(\d+)\s+a[ñn]os", texto)
    ordinales = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5, "sexto": 6, "séptimo": 7, "octavo": 8}
    materias: list[tuple[str, int]] = []
    numeros: list[int] = []
    cuatrimestre = 0
    for tr in raiz.iter(w + "tr"):
        celdas = [clean_text("".join(t.text or "" for t in tc.iter(w + "t"))) for tc in tr.iter(w + "tc")]
        if not celdas or not any(celdas):
            continue
        m = re.fullmatch(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto|s[ée]ptimo|octavo)\s+cuatrimestre", celdas[0])
        if m:
            cuatrimestre = ordinales[m.group(1).lower()] if m.group(1).lower() in ordinales else ordinales["séptimo"]
            continue
        if not cuatrimestre or len(celdas) < 2:
            continue
        nombre = celdas[1]
        if re.fullmatch(r"\d{1,3}", celdas[0]) and nombre:
            if re.match(r"(?i)asignaturas? optativas?", nombre):
                numeros.append(int(celdas[0]))
                continue
            numeros.append(int(celdas[0]))
            materias.append((nombre, (cuatrimestre + 1) // 2))
        elif not celdas[0] and re.fullmatch(r"(?i)trabajo final", nombre):
            materias.append((nombre, (cuatrimestre + 1) // 2))
    if not materias or numeros != list(range(1, len(numeros) + 1)):
        return []
    if not duracion or max(a for _, a in materias) != int(duracion.group(1)):
        return []
    return materias


def plan_unlar_ocr(texto: str) -> list[tuple[str, int]]:
    """A UNLaR plan annex (a scanned ordinance, read by OCR): after the plan's summary, the
    minimum contents by year: a heading per year ("Primer año") and a numbered heading per
    subject ("01. Geología general (Anual 120 hs.)", "04. Matemática I (1º cuatrimestre, 90 hs.)").
    The subjects are those whose numbers run 1, 2, 3... without a gap or a repeat, from the first
    "Primer año" that is followed by "01."; OCR reads a number wrong now and then, so a plan whose
    numbers do not run whole is not taken."""
    anio = None
    materias: list[tuple[str, int]] = []
    esperado = 1
    en_contenidos = False
    for linea in (texto or "").splitlines():
        linea = clean_text(linea)
        m = re.fullmatch(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o", linea)
        if m:
            anio = _NUMERO_DE_ANIO[m.group(1).lower()]
            continue
        fila = re.match(r"^(\d{1,2})\s*[.,]\s+(\S.*?)\s*\(([^()]*\bhs?\b\.?[^()]*)\)?\s*$", linea)
        if fila and anio is not None:
            numero = int(fila.group(1))
            if numero == 1 and not en_contenidos:
                en_contenidos = True
            if not en_contenidos:
                continue
            if numero != esperado:
                return []
            esperado += 1
            _agregar(materias, fila.group(2), anio)
    anios = [a for _, a in materias]
    if not materias or anios != sorted(anios) or sorted(set(anios)) != list(range(1, max(anios) + 1)):
        return []
    return materias


def plan_undec_columnas(ruta: str) -> list[tuple[str, int]]:
    """The UNdeC's plan sheets (PDF, one graphic per career): a column per year, headed
    "1er año", "2do año"..., in one or two bands of the page; each subject is a block of lines
    ending in its term ("... - 1º cuatrimestre", "Anual", or the term alone on the next line).
    The words are placed by position: a word belongs to the heading whose centre is nearest, in
    the band of headings above it."""
    import pdfplumber

    ordinal = {"1er": 1, "2do": 2, "3er": 3, "4to": 4, "5to": 5, "6to": 6}
    materias: list[tuple[str, int]] = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            palabras = pagina.extract_words(x_tolerance=2, y_tolerance=2)
            encabezados = []
            for i, w in enumerate(palabras):
                if w["text"].lower() in ordinal and i + 1 < len(palabras) and palabras[i + 1]["text"].lower() == "año" \
                        and abs(palabras[i + 1]["top"] - w["top"]) < 3:
                    encabezados.append((ordinal[w["text"].lower()], (w["x0"] + palabras[i + 1]["x1"]) / 2, w["top"]))
            if not encabezados:
                continue
            bandas = sorted({round(t / 5) for _, _, t in encabezados})
            por_columna: dict[tuple[int, int], list[dict]] = {}
            for w in palabras:
                if w["text"].lower() in ordinal or w["text"].lower() == "año":
                    if any(abs(w["top"] - t) < 3 for _, _, t in encabezados):
                        continue
                arriba = [(round(t / 5), a, x) for a, x, t in encabezados if t < w["top"] - 1]
                if not arriba:
                    continue
                banda = max(b for b, _, _ in arriba)
                centro = (w["x0"] + w["x1"]) / 2
                anio = min(((abs(centro - x), a) for b, a, x in arriba if b == banda), default=(0, None))[1]
                if anio is None:
                    continue
                por_columna.setdefault((banda, anio), []).append(w)
            for (_, anio), ws in sorted(por_columna.items(), key=lambda kv: (kv[0][0], kv[0][1])):
                lineas: list[str] = []
                actual = None
                for w in sorted(ws, key=lambda w: (round(w["top"] / 3), w["x0"])):
                    if actual is not None and abs(w["top"] - actual[0]) < 3:
                        actual[1].append(w["text"])
                    else:
                        actual = [w["top"], [w["text"]]]
                        lineas.append(actual)
                pendiente: list[str] = []
                for _, partes in lineas:
                    linea = " ".join(partes)
                    m = re.search(r"(?:\s*[-–]\s*)?(?:[12]\s*[º°o]\s*cuatrimestre|anual)\s*$", linea, re.I)
                    if m:
                        pendiente.append(linea[: m.start()].strip(" -–"))
                        nombre = clean_text(" ".join(p for p in pendiente if p)).strip(" -–")
                        pendiente = []
                        # ("Optativa I": a place to choose, not a subject.)
                        if nombre and not re.match(r"(?i)optativa\b", nombre):
                            materias.append((nombre, anio))
                    else:
                        pendiente.append(linea)
                if pendiente:
                    return []
    for k, (nombre, anio) in enumerate(materias):
        if nombre.isupper():
            from rumbo_scraper.parsers.guias_nacionales import con_tildes

            materias[k] = (con_tildes(nombre), anio)
    return materias


def _plan_iusm_paginas(paginas: list[list[dict]]) -> list[tuple[str, int]]:
    """The rows of an IUSM program's plan table from each page's words: under a heading per
    year ("PRIMER AÑO"), a table headed "Cód / Asignaturas / Régimen" whose names, in lines of
    their own, stand centred on their row's code. The codes run 01, 02, 03... with none missing,
    or the plan is not read."""
    ordinales = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5}
    materias: dict[int, tuple[str, int]] = {}
    anio = None
    for palabras in paginas:
        regimenes = [w for w in palabras if w["text"] == "Régimen"]
        cabezas = [w["top"] for w in palabras if w["text"] == "Asignaturas"]
        codigo_x = min((w["x0"] for w in palabras if w["text"] in ("Cód", "Cód.")), default=None)
        if codigo_x is None or not regimenes or not cabezas:
            continue
        desde, hasta = codigo_x + 18, min(w["x0"] for w in regimenes) - 4
        titulos = sorted((w["top"], ordinales[w["text"].lower()]) for i, w in enumerate(palabras[:-1])
                         if w["text"].isupper() and w["text"].lower() in ordinales and palabras[i + 1]["text"].startswith("AÑO"))
        codigos = sorted((w for w in palabras if re.fullmatch(r"\d{2}", w["text"]) and abs(w["x0"] - codigo_x) < 22),
                         key=lambda w: w["top"])
        fin = min((w["top"] for w in palabras if w["text"] == "CARGA" and w["top"] > min(cabezas)
                   and any(q["text"] == "TOTAL" and abs(q["top"] - w["top"]) < 3 for q in palabras)), default=float("inf"))
        nombres = [w for w in palabras
                   if desde <= w["x0"] < hasta and w["top"] < fin and w["text"] != "Asignaturas"
                   and not re.fullmatch(r"(?i)cuatrimestral|anual", w["text"])
                   and not any(abs(w["top"] - t) < 4 for t, _ in titulos)
                   and not any(abs(w["top"] - t) < 14 for t in cabezas)
                   and codigos and codigos[0]["top"] - 30 < w["top"] < codigos[-1]["top"] + 30]
        lineas: list[tuple[float, list[dict]]] = []
        for w in sorted(nombres, key=lambda w: (w["top"], w["x0"])):
            if lineas and w["top"] - lineas[-1][0] < 3:
                lineas[-1][1].append(w)
            else:
                lineas.append((w["top"], [w]))
        # (The tables' own captions: a cycle's total and degree, its title, the requirements'.)
        lineas = [(t, li) for t, li in lineas if not re.match(r"CARGA HORARIA|T[ÍI]TULO:|(?:PRIMER|SEGUNDO) CICLO|OTROS REQUISITOS",
                                                              " ".join(w["text"] for w in sorted(li, key=lambda w: w["x0"])))]
        # A cell's text stands centred on its code: from its first line, its last is as far
        # below the code as the first is above. Checked on every row.
        del_codigo: dict[int, str] = {}
        k = 0
        for c in codigos:
            if k >= len(lineas) or lineas[k][0] > c["top"] + 3:
                return []
            primera = lineas[k][0]
            fin_de_celda = 2 * c["top"] - primera
            propias = []
            while k < len(lineas) and lineas[k][0] <= fin_de_celda + 3:
                propias.append(lineas[k])
                k += 1
            if abs(propias[-1][0] - fin_de_celda) > 4:
                return []
            del_codigo[int(c["text"])] = clean_text(" ".join(w["text"] for _, li in propias for w in sorted(li, key=lambda w: w["x0"])))
        for c in codigos:
            previos = [n for t, n in titulos if t < c["top"]]
            if previos:
                anio = previos[-1]
            numero = int(c["text"])
            if anio is None:
                continue
            nombre = del_codigo.get(numero, "")
            if nombre.isupper():
                nombre = nombre.title()
            if len(re.findall(r"[^\W\d_]", nombre)) < 3 or numero in materias:
                return []
            materias[numero] = (nombre, anio)
    if not materias or sorted(materias) != list(range(1, len(materias) + 1)):
        return []
    return [materias[n] for n in sorted(materias)]


def plan_iusm_programa(ruta: str) -> list[tuple[str, int]]:
    """An IUSM program (PDF): the plan table in its first pages that have one."""
    import pdfplumber

    paginas: list[list[dict]] = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            palabras = pagina.extract_words(x_tolerance=1.5, y_tolerance=2)
            textos = {w["text"] for w in palabras}
            if "Contenidos" in textos and "Mínimos" in textos and paginas:
                break
            if "Asignaturas" in textos and "Régimen" in textos:
                paginas.append(palabras)
    return _plan_iusm_paginas(paginas)


def _plan_ucami_palabras(palabras: list[dict], titulos: list[tuple[int, float, float]]) -> list[tuple[str, int]]:
    """A UCAMI plan sheet: a column under each year's heading (``titulos``: year, left, top) of
    subjects marked "-", a long name going on in the next line indented under it. A column ends
    at the next heading under it or at a wide space. A place to choose (an optativa, an
    electiva) is not a subject; "(8 semanas)", how long a rotation lasts, is not its name.
    A year without subjects, or a year left out, and the plan is not read."""
    materias: list[tuple[str, int]] = []
    for anio, x, y in sorted(titulos):
        abajo = min((t for _, u, t in titulos if abs(u - x) < 30 and t > y + 10), default=float("inf"))
        lineas: list[list[dict]] = []
        for w in sorted((w for w in palabras if x - 8 <= w["x0"] < x + 112 and y + 6 < w["top"] < abajo - 4),
                        key=lambda w: (w["top"], w["x0"])):
            if lineas and w["top"] - lineas[-1][0]["top"] < 3:
                lineas[-1].append(w)
            else:
                lineas.append([w])
        nombres: list[str] = []
        previa = y
        abierta = False
        for linea in lineas:
            linea = sorted(linea, key=lambda w: w["x0"])
            if linea[0]["top"] - previa > 26:
                break
            previa = linea[0]["top"]
            texto = " ".join(w["text"] for w in linea)
            if texto.startswith("-"):
                nombres.append(texto.lstrip("- "))
                abierta = True
            elif texto.endswith(":"):
                abierta = False  # a caption inside the column ("Internado Rotatorio:")
            elif abierta and linea[0]["x0"] > x + 1:
                nombres[-1] = f"{nombres[-1]} {texto}"
            else:
                abierta = False
        de_este = []
        for nombre in nombres:
            nombre = clean_text(re.sub(r"\s*\(\s*\d+\s*semanas?\s*\)", "", nombre, flags=re.I)).strip(" -.")
            if not nombre or re.match(r"(?i)(?:optativa|electiva)\b", nombre):
                continue
            de_este.append((nombre, anio))
        if len(de_este) < 3:
            return []
        materias += de_este
    anios = sorted({a for _, a in materias})
    if not materias or anios != list(range(1, len(anios) + 1)):
        return []
    return materias


def plan_ucami_columnas(ruta: str) -> list[tuple[str, int]]:
    """A UCAMI plan sheet (PDF): the subjects from its text; the year headings, which most
    sheets draw as graphics, from where tesseract reads them on the page."""
    import csv as _csv
    import subprocess
    import tempfile
    from pathlib import Path

    import pdfplumber

    ordinales = {"PRIMER": 1, "SEGUNDO": 2, "TERCER": 3, "CUARTO": 4, "QUINTO": 5, "SEXTO": 6}
    puntos = 72 / 200
    with tempfile.TemporaryDirectory() as carpeta:
        subprocess.run(["pdftoppm", "-r", "200", "-gray", "-png", "-f", "1", "-l", "1", ruta, f"{carpeta}/p"], check=True)
        imagen = next(Path(carpeta).glob("p*.png"))
        salida = subprocess.run(["tesseract", str(imagen), "-", "-l", "spa", "--psm", "11", "tsv"],
                                capture_output=True, text=True, check=True).stdout
    leidas = [f for f in _csv.DictReader(salida.splitlines(), delimiter="\t", quoting=_csv.QUOTE_NONE) if (f.get("text") or "").strip()]
    titulos = []
    for f in leidas:
        if f["text"] in ordinales and any(g["text"] == "AÑO" and abs(int(g["top"]) - int(f["top"])) < 15
                                          and 0 < int(g["left"]) - int(f["left"]) < 250 for g in leidas):
            titulos.append((ordinales[f["text"]], int(f["left"]) * puntos, int(f["top"]) * puntos))
    with pdfplumber.open(ruta) as pdf:
        palabras = pdf.pages[0].extract_words(x_tolerance=1.5, y_tolerance=2)
    # A heading written as text (Odontología's) is where the text says it is.
    escritos = [(ordinales[w["text"]], w["x0"], w["top"]) for i, w in enumerate(palabras[:-1])
                if w["text"] in ordinales and palabras[i + 1]["text"] == "AÑO" and abs(palabras[i + 1]["top"] - w["top"]) < 3]
    titulos = escritos + [t for t in titulos if t[0] not in {a for a, _, _ in escritos}]
    if not titulos or len({a for a, _, _ in titulos}) != len(titulos):
        return []
    return _plan_ucami_palabras(palabras, titulos)


def plan_iugna(texto: str) -> list[tuple[str, int]]:
    """IUGNA's plans (the text with its ligatures read, `parsers.ligaduras`): after "Plan de
    estudio", a heading per year ("Primer año") and a row per subject: its number, its name,
    its term ("Anual", "1º C", "Cuatrimestral"), its weekly and total hours. The plan is read
    only when the rows' total hours add up to the sheet's own "Carga horaria total" (the last
    one: a licenciatura gives its technician's first): a row lost would show. A long name goes
    on in the line after its row. (The numbers do
    not tell: the technicians' orientations share subjects, whose numbers jump.)"""
    fila = re.compile(r"^\s*\d{2,3}\s+(\S.*?)\s+(?:Anual|[12]\s*[º°]\s*C(?:uatrimestre)?|Cuatrimestral)\s+\d+\s+([\d.]+)")
    filas: list[list] = []
    horas = 0
    declarado = None
    anio = None
    dentro = False
    abierta = False  # the line before was a row: a long name may go on in this one
    for linea in (texto or "").splitlines():
        total = re.search(r"(?i)carga horaria total:?\s*([\d.]+)\s*horas", linea)
        if total and dentro:
            declarado = int(total.group(1).replace(".", ""))
        if re.match(r"(?i)^\s*plan de estudios?\s*$", linea):
            dentro = True
            continue
        if not dentro:
            continue
        m = re.fullmatch(r"(?i)\s*(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o\s*", linea)
        if m:
            anio, abierta = _NUMERO_DE_ANIO[m.group(1).lower()], False
            continue
        m = fila.match(linea)
        if m and anio is not None:
            filas.append([m.group(1), anio])
            horas += int(m.group(2).replace(".", ""))
            abierta = True
            continue
        # "Comunicación Oral y Escrita en las Intervenciones" / "de Gendarmería Nacional".
        sigue = linea.strip()
        if abierta and sigue and len(sigue) < 60 and not re.search(r"\d|:", sigue) \
                and not re.match(r"(?i)t[íi]tulo\b|n[úu]mero\b|carga\b|plan\b|total\b|asignatura", sigue):
            filas[-1][0] = f"{filas[-1][0]} {sigue}"
            continue
        if sigue:
            abierta = False
    materias: list[tuple[str, int]] = []
    for nombre, a in filas:
        if "\ufffd" in nombre or _CONECTOR_FINAL.search(nombre):
            return []
        _agregar(materias, nombre, a)
    anios = sorted({a for _, a in materias})
    if not materias or declarado != horas or len(materias) != len(filas) or anios != list(range(1, len(anios) + 1)):
        return []
    return materias


_REGIMEN_UADER = re.compile(r"(?i)^(?:cuatrimestral|anual|c[12]|-{2,3})$")


def _plan_uader_paginas(paginas: list[dict], filas: int | None = None) -> list[tuple[str, int]]:
    """The rows of a UADER plan's tables, from each page's words inside them: a heading per
    year ("PRIMER AÑO", "1º Año"), rows whose term ("Cuatrimestral", "Anual", "C1") stands in
    its own column, and the name centred on it, in as many lines as it takes: from a cell's
    first line, its last is as far below the term as the first is above. A page is ``palabras``
    (its words within the tables, with ``text``, ``x0``, ``top``) and ``titulos`` (year, top).
    A single cell that does not close, and the plan is not read (a row lost leaves its lines to
    the next, which then does not close)."""
    materias: list[tuple[str, int]] = []
    anio = None
    omitidas = 0
    leidas = 0
    requisitos = False  # past "OTROS REQUISITOS": asked for the degree, of no year
    for pagina in paginas:
        palabras = pagina["palabras"]
        titulos = sorted((top, a) for a, top in pagina["titulos"])
        anclas = [w for w in palabras if _REGIMEN_UADER.match(w["text"])]
        if not anclas:
            if titulos:
                anio = titulos[-1][1]
            continue
        # The terms' column: where most of those words stand.
        columna = sorted(w["x0"] for w in anclas)[len(anclas) // 2]
        anclas = sorted((w for w in anclas if abs(w["x0"] - columna) < 40), key=lambda w: w["top"])
        # (Centred in it: "Cuatrimestral" begins further left than "Anual".)
        columna = min(w["x0"] for w in anclas)
        izquierda = [w for w in palabras if w["x0"] < columna - 4]
        codigos = [w for w in izquierda if re.fullmatch(r"\d{1,3}|\d{6}|\d{5}", w["text"])]
        codigo_x = min((w["x0"] for w in codigos), default=None)
        columna_codigo = [w for w in codigos if codigo_x is not None and w["x0"] - codigo_x < 14]
        con_codigo = len(columna_codigo) >= max(3, len(anclas) // 2)
        nombres = [w for w in izquierda if not (con_codigo and w["x0"] - codigo_x < 34 and re.fullmatch(r"\d+", w["text"]))]
        lineas: list[tuple[float, list[dict]]] = []
        for w in sorted(nombres, key=lambda w: (w["top"], w["x0"])):
            if lineas and w["top"] - lineas[-1][0] < 3:
                lineas[-1][1].append(w)
            else:
                lineas.append((w["top"], [w]))
        rotulo = re.compile(r"(?i)^(?:(?:primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o|[1-5]\s*[º°]\s*a[ñn]o|c[óo]d(?:igo)?\.?(?:\s+asignatura)?|asignaturas?|otros\s+requisitos|carrera\b|carga(?:\s+horaria)?|horaria|semanal|total|r[ée]gimen|dedicaci[óo]n|correlat.*|siu)\b")
        lineas = [(t, li) for t, li in lineas
                  if not rotulo.match(" ".join(w["text"] for w in sorted(li, key=lambda w: w["x0"])))]
        k = 0
        anterior = desde = float("-inf")
        for ancla in anclas:
            previos = [a for t, a in titulos if t < ancla["top"]]
            if previos:
                anio = previos[-1]
            # What stands above a year's heading (an introduction, a degree) is not the next row's.
            nuevos = [t for t, _ in titulos if anterior < t < ancla["top"]]
            while nuevos and k < len(lineas) and lineas[k][0] < nuevos[-1]:
                k += 1
            anterior = ancla["top"]
            if k >= len(lineas) or lineas[k][0] > ancla["top"] + 3:
                return []
            primera = lineas[k][0]
            fin = 2 * ancla["top"] - primera
            propias = []
            while k < len(lineas) and lineas[k][0] <= fin + 3:
                propias.append(lineas[k])
                k += 1
            if abs(propias[-1][0] - fin) > 4.5 or anio is None:
                return []
            nombre = clean_text(" ".join(w["text"] for _, li in propias for w in sorted(li, key=lambda w: w["x0"])))
            leidas += 1
            if any(t for t, _ in titulos if desde < t < primera):
                requisitos = False
            if any(desde < t < primera for t in pagina.get("requisitos", [])):
                requisitos = True
            desde = ancla["top"]
            if requisitos:
                continue
            antes = len(materias)
            _agregar(materias, nombre, anio)
            if len(materias) == antes:
                # (A place to choose is left out, and a subject the year already has, listed
                # again among the requirements; anything else dropped spoils the plan.)
                repetida = any(a == anio and n.casefold() == nombre.casefold() for n, a in materias)
                if not repetida and not re.search(r"(?i)optativ|electiv", nombre):
                    return []
                omitidas += 1
        # (What is left under the last row: the degree, the requirements' captions.)
        if k < len(lineas) and lineas[k][0] - anterior < 16:
            return []
        if titulos:
            anio = titulos[-1][1]
    anios = sorted({a for _, a in materias})
    # Every row the document's own text shows was read: a table missed would leave fewer.
    if filas is not None and leidas != filas:
        return []
    if not materias or anios != list(range(anios[0], anios[-1] + 1)):
        return []
    return materias


def plan_uader_tablas(ruta: str) -> list[tuple[str, int]]:
    """A UADER plan (PDF): the tables headed by "Asignatura", up to what follows them."""
    import subprocess

    import pdfplumber

    ordinales = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5}
    paginas: list[dict] = []
    empezo = False
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            tablas = [t for t in pagina.find_tables()
                      if empezo or sum(1 for fila in t.extract() for c in fila if c and _REGIMEN_UADER.match(c.strip())) >= 3
                      or any(re.search(r"(?i)asignatura", c or "") for fila in t.extract()[:6] for c in fila)]
            palabras = pagina.extract_words(x_tolerance=1.5, y_tolerance=2)
            lineas: dict[int, list[dict]] = {}
            for w in palabras:
                lineas.setdefault(round(w["top"] / 3), []).append(w)
            titulos = []
            requisitos = []
            for li in lineas.values():
                texto = " ".join(w["text"] for w in sorted(li, key=lambda w: w["x0"]))
                if re.match(r"(?i)\s*otros\s+requisitos", texto):
                    requisitos.append(min(w["top"] for w in li))
                m = re.fullmatch(r"(?i)(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o|([1-5])\s*[º°]\s*a[ñn]o", texto.strip())
                if m:
                    titulos.append((ordinales[m.group(1).lower()] if m.group(1) else int(m.group(2)), min(w["top"] for w in li)))
            if not tablas:
                if empezo:
                    paginas.append({"palabras": [], "titulos": titulos})
                continue
            empezo = True
            dentro = [w for w in palabras
                      if any(t.bbox[0] - 2 <= w["x0"] <= t.bbox[2] and t.bbox[1] - 2 <= w["top"] <= t.bbox[3] for t in tablas)]
            paginas.append({"palabras": dentro, "titulos": titulos, "requisitos": requisitos})
    texto = subprocess.run(["pdftotext", "-layout", ruta, "-"], capture_output=True, text=True).stdout
    filas = len(re.findall(r"(?i)(?:cuatrimestral|anual|\bc[12]\b|---)\s+\d", texto))
    return _plan_uader_paginas(paginas, filas)


_ANIO_UNISAL = re.compile(r"(?i)\b(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o\b")
_ORDINALES_UNISAL = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5}


def _plan_unisal_filas(tablas: list[tuple[str, list[list]]]) -> list[list[tuple[str, int]]]:
    """The programmes in UNISAL's tables, given in reading order, each with the text standing
    above it. A row is a code, the subject and its term ("Cuatrimestral", "Anual"; a requirement
    of the degree says "--" and is no subject), or, in the tecnicaturas, year, term, code and
    name. A programme starts at code 1 and its codes run whole: a gap, and none is read."""
    programas: list[tuple[list[int], list[tuple[str, int]]]] = []
    anio = None
    for encima, filas in tablas:
        titulo = _ANIO_UNISAL.findall(encima or "")
        if titulo:
            anio = _ORDINALES_UNISAL[titulo[-1].lower()]
        for fila in filas:
            celdas = [(c or "").strip() for c in fila]
            m = _ANIO_UNISAL.fullmatch(celdas[0]) if celdas else None
            if m:
                anio = _ORDINALES_UNISAL[m.group(1).lower()]
                continue
            if len(celdas) >= 4 and re.fullmatch(r"[1-5]\s*º", celdas[0]) and re.fullmatch(r"\d{1,2}", celdas[2]):
                partes = [(celdas[2], celdas[3], "Cuatrimestral", int(celdas[0][0]))]
            elif len(celdas) >= 3 and celdas[1] and celdas[2] and re.search(r"(?m)^(?:[A-ZÁÉÍÓÚÑ]+ )?\d{1,2}\b|^\d{1,2}\b", celdas[0]):
                codigos, nombres, plazos = (c.split("\n") for c in celdas[:3])
                numeros = re.findall(r"\d{1,2}", celdas[0])
                # (A narrow code column takes the first letters of the name's lines with it.)
                letras = re.findall(r"[A-ZÁÉÍÓÚÑ]+", celdas[0])
                if len(numeros) == 1 and letras:
                    if len(letras) != len(nombres):
                        return []
                    codigos, nombres = numeros, ["\n".join(a + b for a, b in zip(letras, nombres))]
                elif len(codigos) == 1:
                    nombres = [celdas[1]]
                if len(codigos) != len(nombres):
                    return []
                plazos = plazos if len(plazos) == len(codigos) else [celdas[2]] * len(codigos)
                partes = [(c, n, p, anio) for c, n, p in zip(codigos, nombres, plazos)]
            else:
                continue
            for codigo, nombre, plazo, del_anio in partes:
                numero = int(re.match(r"\d+", codigo).group())
                if numero == 1 and (not programas or programas[-1][0][-1] > 1):
                    programas.append(([], []))
                if not programas or del_anio is None:
                    return []
                codigos_vistos, materias = programas[-1]
                codigos_vistos.append(numero)
                if not re.match(r"(?i)\s*(?:cuatrimestral|anual)", plazo):
                    continue
                nombre = clean_text(re.sub(r"-\n(?=\w)", "", nombre).replace("\n", " "))
                antes = len(materias)
                _agregar(materias, nombre, del_anio)
                if len(materias) == antes:
                    if not re.search(r"(?i)optativ|electiv", nombre):
                        return []
                else:
                    # (An acronym the brochure writes in capitals.)
                    materias[-1] = (re.sub(r"\bPps\b", "PPS", materias[-1][0]), del_anio)
    salida = []
    for codigos, materias in programas:
        if sorted(set(codigos)) != list(range(1, max(codigos) + 1)):
            return []
        anios = sorted({a for _, a in materias})
        if not materias or anios != list(range(1, anios[-1] + 1)):
            return []
        salida.append(materias)
    return salida


def plan_unisal_tablas(ruta: str) -> list[list[tuple[str, int]]]:
    """UNISAL's plans (PDF brochures): the programmes in them, left to right. Pages repeated
    word for word are read once."""
    import pdfplumber

    tablas: list[tuple[str, list[list]]] = []
    vistas: set[str] = set()
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            # Column by column, as a folded brochure is read.
            halladas = sorted(pagina.find_tables(), key=lambda t: (round(t.bbox[0] / 100), t.bbox[1]))
            contenido = repr([t.extract() for t in halladas])
            if contenido in vistas:
                continue
            vistas.add(contenido)
            for k, tabla in enumerate(halladas):
                x0, arriba, x1, _ = tabla.bbox
                desde = max((t.bbox[3] for t in halladas[:k] if abs(t.bbox[0] - x0) < 50 and t.bbox[3] <= arriba), default=0)
                encima = pagina.crop((max(x0, 0), desde, min(x1, pagina.width), max(arriba, desde + 0.1))).extract_text() or ""
                tablas.append((encima, tabla.extract()))
    return _plan_unisal_filas(tablas)


def plan_letras_bajo_anios(texto: str) -> list[tuple[str, int]]:
    """A plan table like ``plan_numerados_bajo_anios``'s whose rows are lettered
    in order instead of numbered ("A  Biología", "B  Salud Pública", ...,
    "AA ..."; UNSAdA's): each row's letters are its place in the order, and
    the numbered reading does the rest, its check of an unbroken order
    included."""
    def numero(letras: str) -> int:
        n = 0
        for letra in letras:
            n = n * 26 + (ord(letra) - 64)
        return n

    # (Its letters may stand one space from the name: "AE Enfermería en Cuidados Críticos I".)
    lineas = [re.sub(r"^(\s*)([A-Z]{1,2})(?=\s{2,}|\s*$|\s[A-ZÁÉÍÓÚÑ][a-záéíóúñ])", lambda m: m.group(1) + str(numero(m.group(2))), linea)
              for linea in texto.splitlines()]
    return plan_numerados_bajo_anios("\n".join(lineas))


def plan_fhu_unse(html: str) -> list[tuple[str, int]]:
    """The UNSE Humanidades' "Asignaturas" page of each career: the subjects
    under their years ("1º AÑO", "PRIMER AÑO"), maybe numbered in order
    ("12 - Obstetricia 1") and grouped in terms ("3º MODULO", not subjects).
    A page whose names run into each other ("Finanzas PúblicasIngl", its
    Contador's) is not read."""
    materias = []
    for nombre, anio in plan_por_anios(html):
        if re.fullmatch(r"(?i)\d+\s*[º°]\s*m[oó]dulo", nombre):
            continue
        nombre = re.sub(r"^\d{1,2}\s*[-–.]\s*", "", nombre)
        if re.search(r"[a-záéíóúñ][A-ZÁÉÍÓÚÑ]", nombre):
            return []
        _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


def plan_fhu_unse_intercultural(html: str) -> list[tuple[str, int]]:
    """UNSE Humanidades' Tecnicatura Superior en Educación Intercultural
    Bilingüe: its "Primer Ciclo" (three years, one line per subject) up to its
    "Título:" line; the Licenciatura's cycle that follows is another career's.
    The general reader drops names of this page (a lecture hall's "Antropología
    de la Educación" is a subject here), so the lines are taken as they are,
    the electives (opciones, no materias) left out."""
    lineas = BeautifulSoup(html or "", "html.parser").get_text("\n", strip=True).splitlines()
    materias: list[tuple[str, int]] = []
    anio = 0
    dentro = False
    for linea in lineas:
        if re.fullmatch(r"(?i)primer ciclo:?", linea):
            dentro = True
            continue
        if not dentro:
            continue
        if re.match(r"(?i)t[ií]tulo:", linea):
            break
        de_anio = re.fullmatch(r"(?i)(primer|segundo|tercer)\s+a[ñn]o", linea)
        if de_anio:
            anio = ["primer", "segundo", "tercer"].index(de_anio.group(1).lower()) + 1
            continue
        # (The cycle's name, under its heading, is not a subject.)
        if not anio or re.match(r"(?i)tecnicatura\b", linea) or re.match(r"(?i)asignatura electiva", linea):
            continue
        _agregar(materias, linea, anio)
    return materias


_ANIO_AGRO_UBA = re.compile(r"(?i)\b(primer|segundo|tercer|cuarto|quinto|sexto)\s+año\b")


def plan_agro_uba(texto: str) -> list[tuple[str, int]]:
    """UBA Agronomía's plan sheets (``-layout``): a heading per year ("Primer
    Año (CBC)", "Ciclo Profesional – Segundo Año"), its two terms side by
    side, each subject "Name (credits)" with its prerequisites under it
    ("*Edafología"). A name the sheet wrapped (its credits alone on the next
    line, or a line that starts in lowercase) is not known whole, so the
    plan is not read; nor is a list of electives taken for a subject."""
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in texto.splitlines():
        if re.match(r"(?i)\s*requisitos exigidos", linea):
            break
        for trozo in re.finditer(r"\S(?:.*?\S)?(?=\s{3,}|\s*$)", linea):
            pieza = trozo.group(0).strip()
            de_anio = _ANIO_AGRO_UBA.search(pieza)
            if de_anio and len(pieza) < 45:
                anio = ["primer", "segundo", "tercer", "cuarto", "quinto", "sexto"].index(de_anio.group(1).lower()) + 1
                continue
            if anio is None or pieza.startswith("*") or re.match(r"(?i)(primer|segundo)\s+cuatrimestre", pieza):
                continue
            if re.fullmatch(r"\(\d+(?:[.,]\d+)?\)", pieza):
                return []
            # (A tecnicatura's CBC subjects: "Cod 5. Química (6) CBC".)
            materia = re.fullmatch(r"(.+?)\s*\(\d+(?:[.,]\d+)?\)(?:\s+CBC)?", pieza)
            if materia:
                nombre = re.sub(r"(?i)^cod\.?\s*\d+\s*[-.]?\s*", "", materia.group(1))
                if nombre[0].islower() or re.match(r"(?i)asignaturas\b", nombre):
                    return []
                _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


def plan_agrarias_unca(html: str, carrera: str) -> list[tuple[str, int]]:
    """UNCA Agrarias' one page of every career, each in a window headed by
    its name (then "×"): "Primer Año" ... over its subjects, each with its
    term ("Matemática I (1c)", "Computación (anual)"); "Instancias Finales"
    goes on in the last year. The window ends at its plans' links ("Plan de
    Estudio 2025") or at the next career's."""
    soup = BeautifulSoup(html or "", "html.parser")
    for basura in soup(["script", "style"]):
        basura.decompose()
    lineas = [clean_text(l).strip("​ ") for l in soup.get_text("\n").split("\n")]
    lineas = [l for l in lineas if l]
    clave = comparison_key(carrera)
    inicio = next((i for i in range(len(lineas) - 1)
                   if lineas[i + 1] == "×" and comparison_key(lineas[i]) == clave), None)
    if inicio is None:
        return []
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in lineas[inicio + 2:]:
        if linea == "×" or linea == "Mas Información" or linea.startswith("Plan de Estudio"):
            break
        de_anio = anio_de(linea) if len(linea) < 30 else None
        if de_anio:
            anio = de_anio
            continue
        materia = re.fullmatch(r"(.+?)\s*\((?:\d\s*c|anual)\)", linea, re.I)
        if materia and anio:
            _agregar(materias, materia.group(1), anio)
    return desde_el_primero(materias)
plan_agrarias_unca.carrera = True  # type: ignore[attr-defined]


def plan_filo_unt_pagina(html: str, carrera: str) -> list[tuple[str, int]]:
    """UNT Filosofía y Letras' career pages: the Profesorado's and the
    Licenciatura's plans, each a <details> headed by its name ("Profesorado
    en Historia (Plan 2018)", maybe "32 materias"), a column per year ("1°"
    "AÑO") of its subjects; the first years both share may come before, out
    of either ("1° y 2° año · iguales en los dos títulos"). The career's is
    the one of its kind (Profesorado, Licenciatura) whose other words are the
    career's ("Profesorado de Historia"); one that does not hold as many
    subjects as its heading says is not read."""
    def palabras(nombre: str) -> tuple[str, frozenset[str]]:
        sin_plan = re.sub(r"\s*\(plan.*", "", nombre, flags=re.I)
        todas = re.findall(r"[a-z]+", comparison_key(sin_plan))
        return (todas[0] if todas else ""), frozenset(todas[1:]) - {"de", "en", "la", "el", "y", "con", "orientacion"}

    def columnas(raiz: Tag, fuera_de_details: bool) -> list[tuple[str, int]]:
        leidas = []
        # (Boxes as <div>, or as <span> on some pages: Francés.)
        for columna in raiz.find_all(["div", "span"]):
            hijos = columna.find_all(["div", "span"], recursive=False)
            encabezado = clean_text(hijos[0].get_text(" ")) if hijos else ""
            if not re.fullmatch(r"(?i)\d\s*°\s*año", encabezado) or (fuera_de_details and columna.find_parent("details")):
                continue
            for hijo in hijos[1:]:
                # (The subject's own box, or the name inside it.)
                nombre = clean_text((hijo.find(["div", "span"]) or hijo).get_text(" "))
                if nombre:
                    leidas.append((nombre, int(encabezado[0])))
        return leidas

    buscada = palabras(carrera)
    soup = BeautifulSoup(html or "", "html.parser")
    for detalle in soup.find_all("details"):
        resumen = detalle.find("summary")
        textos = [clean_text(d.get_text(" ")) for d in resumen.find_all("div")] if resumen else []
        # (The name's own box, not the one around it and its hours.)
        titulo = min((t for t in textos if re.match(r"(?i)(profesorado|licenciatura|tecnicatura)\b", t)),
                     key=len, default=None)
        cuantas = next((int(m.group(1)) for t in textos for m in [re.match(r"(\d+)\s+materias", t)] if m), None)
        if not titulo or palabras(titulo) != buscada:
            continue
        propias = columnas(detalle, False)
        if not propias or (cuantas and len(propias) != cuantas):
            return []
        materias: list[tuple[str, int]] = []
        for nombre, anio in columnas(soup, True) + propias:
            _agregar(materias, nombre, anio)
        return desde_el_primero(materias)
    return []
plan_filo_unt_pagina.carrera = True  # type: ignore[attr-defined]


def plan_udc(html: str, carrera: str) -> list[tuple[str, int]]:
    """The UDC's career pages: a toggle per year ("3er Año") listing its
    subjects. A page of a Licenciatura and the Tecnicatura it passes through
    marks what only one of them has: a whole year ("*Las siguientes materias
    son exclusivas de la Licenciatura*", "*solo Licenciatura*"), a term's list
    ("Segundo cuatrimestre Tecnicatura Universitaria") or a subject ("Trabajo
    final (sólo para la Tecnicatura)", "Taller de Mecánica (solo
    Tecnicatura)"): each career takes its own. When a workshop is taken goes
    ("Taller de Inglés I – 1er. cuatrimestre")."""
    def de_quien(texto: str) -> str | None:
        marca = re.search(r"(?i)\b(?:s[óo]lo(?: para la)?|exclusivas de la)\s+(tecnicatura|licenciatura)", texto)
        return marca.group(1).lower() if marca else None

    soup = BeautifulSoup(html or "", "html.parser")
    propia = "tecnicatura" if re.match(r"(?i)tecnicatura", carrera) else "licenciatura"
    materias: list[tuple[str, int]] = []
    for item in soup.select(".elementor-toggle-item"):
        titulo = item.select_one(".elementor-tab-title")
        contenido = item.select_one(".elementor-tab-content")
        anio = anio_de(clean_text(titulo.get_text(" "))) if titulo else None
        if not anio or not contenido:
            continue
        del_anio = None
        seccion = None
        # (A year of one subject gives it as a paragraph: "Trabajo Final – anual.")
        sin_lista = not contenido.find("li")
        for elemento in contenido.find_all(["p", "li"]):
            texto = clean_text(elemento.get_text(" "))
            if elemento.name == "p" and not (sin_lista and not texto.startswith("*")):
                # A heading of the year ("*solo Licenciatura*") or of a term's list.
                if re.match(r"(?i)\*", texto) and de_quien(texto):
                    del_anio = de_quien(texto)
                elif re.match(r"(?i)(primer|segundo)\s+cuatrimestre|anual", texto):
                    seccion = next((k for k in ("tecnicatura", "licenciatura") if k in texto.lower()), None)
                continue
            duenia = de_quien(texto) or seccion or del_anio
            if duenia and duenia != propia:
                continue
            nombre = re.sub(r"(?i)\s*\(\s*s[óo]lo(?: para la)? \w+\s*\)", "", texto)
            nombre = re.sub(r"\s+[–-]\s+(?:\d\w*\.?\s+cuatrimestre|anual)\.?$", "", nombre, flags=re.I)
            _agregar(materias, nombre, anio)
    return desde_el_primero(materias)
plan_udc.carrera = True  # type: ignore[attr-defined]


_ANIO_CBA = re.compile(r"(?i)^\s*(.*?):?\s*(\d)\s*[º°o]\s*:?\s*AÑO\s*$")
_TOTAL_CBA = re.compile(r"(?i)^\s*total\s*:?\s*(\d+)\s+(?:unidades\s+curriculares|UC)\b:?\s*(\d+)?")
# A row's hours: weekly, yearly and the Taller Integrador's ("4 128 0 4",
# "34h 1088h 3h 37h", "2*" with a footnote); what comes before them is the
# unit's name, if any.
_HORAS_CBA = re.compile(r"(?<!\S)\d+\s?[h*]?\s{2,}\d+\s?[h*]?\s{2,}\d+\s?[h*]?(?!\S)")


def plan_cordoba(encabezado: str, texto: str) -> list[tuple[str, int]]:
    """A design of Córdoba's Dirección General de Educación Superior: a page
    per year headed "PROFESORADO DE EDUCACIÓN SECUNDARIA EN MATEMÁTICA: 1º
    AÑO", a row per unit with its hours (a name too long for its column
    wraps above and below the row: "Práctica Docente III: / El Aula: Espacio
    del Aprender y del  5 160 1 6 / Enseñar"), and "Total: 7 Unidades
    Curriculares" closing it. Only the years whose heading ``encabezado``
    matches (one document holds Inicial and Primaria), and only when every
    year has as many units as its total says: else nothing."""
    # (The document's own typo: "EDUCACIÓNSECUNDARIA EN FÍSICA: 4º AÑO" leaves the year without its heading.)
    texto = re.sub(r"EDUCACI[ÓO]N(?=SECUNDARIA)", r"EDUCACIÓN ", texto)
    materias: list[tuple[str, int]] = []
    anio = 0
    bloque: list[str] = []
    del_anio: list[str] = []
    horas_del_anio: list[int] = []

    def cerrar_bloque(lineas: list[str] | None = None) -> None:
        # Rows not parted by a blank line share a block. A name's wrapped lines
        # go with the row above them, unless the next row has no name of its
        # own (its hours sit midway down the name: "Estudios Socioculturales y
        # Literarios / 4 128 0 4 / de Pueblos de Habla Inglesa I").
        lineas = bloque if lineas is None else lineas
        horas = [_HORAS_CBA.search(l) for l in lineas]
        if not any(horas):
            return
        horas_del_anio.extend(int(re.match(r"\d+", h.group()).group()) for h in horas if h)
        corte = min(h.start() for h in horas if h)
        # A unit made of parts: its name at the left edge, each part indented
        # beside or under it, with its own format ("Ciencias   Educación para
        # la Salud / Naturales / Educación Ambiental"). Each part is a unit of
        # the year's total; the name over them is not. The rows before and
        # after the parts are read as any.
        nombres = [linea[:corte].rstrip() for linea in lineas]
        partes = [i for i, n in enumerate(nombres) if re.search(r"(?:^|\s{2})\s{6,}\S", n) and re.search(r"\S", n[:8])
                  or re.match(r"\s{8,}\S", n)]
        if partes and any(re.match(r"\S", n) for n in nombres[partes[0]:partes[-1] + 1]):
            cerrar_bloque(lineas[:partes[0]])
            for nombre in nombres[partes[0]:partes[-1] + 1]:
                del_anio.extend(m.group() for m in re.finditer(r"\S+(?: \S+)*", nombre) if m.start() >= 8)
            cerrar_bloque(lineas[partes[-1] + 1:])
            return
        filas: list[list[str]] = []
        sueltas: list[str] = []
        for linea, h in zip(lineas, horas):
            parte = linea[:corte].strip()
            if h:
                propio = linea[:h.start()].strip()
                if propio:
                    if filas and sueltas and propio[:1].islower():
                        # The line over a row whose name goes on in lower case is this row's own first line
                        # ("Problemáticas Socioantropológicas" / "en Educación  3  96"), not the row above's.
                        filas[-1] += sueltas[:-1]
                        propio = " ".join(sueltas[-1:] + [propio])
                    elif filas:
                        filas[-1] += sueltas
                    else:
                        propio = " ".join(sueltas + [propio])
                    filas.append([propio])
                else:
                    # What begins in lower case or in brackets still ends the
                    # name above ("de Pueblos de Habla Inglesa II",
                    # "(guitarra/piano)").
                    while filas and sueltas and (sueltas[0][:1].islower() or sueltas[0][:1] == "("):
                        filas[-1].append(sueltas.pop(0))
                    filas.append(sueltas[:])
                sueltas = []
            elif parte:
                sueltas.append(parte)
        if filas:
            filas[-1] += sueltas
        for partes_del_nombre in filas:
            # Without a footnote's mark ("Taller de Ciencias en la Escuela *").
            nombre = re.sub(r"\s+", " ", " ".join(partes_del_nombre)).strip(" *")
            if nombre and not re.match(r"(?i)campo de la|total\b", nombre):
                del_anio.append(nombre)

    for linea in texto.splitlines():
        linea = linea.replace("\f", "")
        cabeza = _ANIO_CBA.match(linea)
        if cabeza and "…" not in linea and "..." not in linea:
            bloque, del_anio, horas_del_anio[:] = [], [], []
            anio = int(cabeza.group(2)) if re.search(encabezado, cabeza.group(1), re.I) else 0
            continue
        if not anio:
            continue
        total = _TOTAL_CBA.match(linea)
        if total:
            cerrar_bloque()
            # A total that miscounts its units still adds up its weekly hours
            # (Física's 4th year: "Total: 6", seven units of 32 hours).
            if len(del_anio) != int(total.group(1)) and not (
                    total.group(2) and sum(horas_del_anio) == int(total.group(2))):
                return []
            materias += [(n, anio) for n in del_anio]
            anio, bloque, del_anio = 0, [], []
            horas_del_anio.clear()
            continue
        if not linea.strip():
            cerrar_bloque()
            bloque = []
        elif re.match(r"(?i)^\s*campo(s)? de la|^\s*hs\.|^\s*diseño curricular de la provincia", linea):
            cerrar_bloque()
            bloque = []
        else:
            bloque.append(linea)
    # Every year from the first, or the plan is not whole; and every name as
    # the design writes it (where it presents each unit), or a row was joined
    # to the next one ("TIC y su enseñanza en DI Comunicación y Trastornos del").
    anios = {a for _, a in materias}
    if not anios or anios != set(range(1, max(anios) + 1)):
        return []
    # A name whose table cell shares its line with the format ("Práctica
    # Docente IV y Residencia: / Recrear las Prácticas Docentes") is found by
    # its two halves.
    plano = " " + " ".join(re.findall(r"[a-z0-9]+", comparison_key(texto))) + " "
    for nombre, _ in materias:
        for mitad in nombre.split(": "):
            if " " + " ".join(re.findall(r"[a-z0-9]+", comparison_key(mitad))) + " " not in plano:
                return []
    return materias


_CODIGO_IFTS = re.compile(r"(?<![\d.])([1-4])\.([1-8])\.(\d{1,2})\.?(?=\s|$)")
_CUATRIMESTRE_IFTS = re.compile(r"\d\s*°\s*/\s*\d\s*°")
# A row's data: its field, format and term, then its hours ("FTE  MO  C  9  6
# 96", "M  C  4.5  -  112").
_DATOS_IFTS = re.compile(r"\s{2,}(?:(?:[A-Z][A-Za-z]{0,3}|Materia|Taller|Seminario|Asignatura|M[óo]dulo|Laboratorio|Proyecto)\s+){1,3}"
                         r"(?:\d+(?:[.,]\d+)?|-)(?:\s+(?:\d+(?:[.,]\d+)?|-)){1,4}\s*$")
_ENCABEZADO_IFTS = re.compile(r"(?i)^(?:primer|segundo|tercer|cuarto)\s+a[ñn]o\b|cuatrimestre$|^(?:\d\s*°?\s*)?(?:sem|cuat|cuatrim)\.?$"
                              r"|^(?:c[óo]digo|denominaci[óo]n|totales|unidad curricular|rimestre|a[ñn]o)\b")
_SIN_TERMINAR_IFTS = re.compile(r"(?i)\b(?:de|del|y|e|o|u|el|la|las|los|en|a|al|para|por|con|sobre)$")


def plan_codigos_ifts(texto_con_columnas: str) -> list[tuple[str, int]]:
    """The plan of a CABA IFTS career (the PDF the Agencia de Aprendizaje's
    record links): a row per unit with its code (year, term, number: "1.2.3"),
    its name and its data ("FTE  MO  C  9  6  96"). A name too long for its
    cell is centred on the row's data: as many lines above it as below
    ("Protocolo de Internet de las / 1.2.2  FE Mo C 6 4 64 / Cosas"), the code
    on the data's line or next to it. Nothing unless every term numbers its
    units from 1 without a gap, every year from the first is there, every
    line of name has one row to go with, and no name is left unfinished."""
    lineas = [_CUATRIMESTRE_IFTS.sub(lambda m: " " * len(m.group()), l.replace("\u200b", ""))
              for l in texto_con_columnas.splitlines()]
    datos, nombres, codigos = set(), {}, {}
    for i, linea in enumerate(lineas):
        fila = _DATOS_IFTS.search(linea)
        izquierda = linea[:fila.start()] if fila else linea
        codigo = _CODIGO_IFTS.search(izquierda)
        # (Beside the code, the year's and term's label of a merged cell:
        # "2° año 1er", "Cuatrim".)
        if codigo and re.fullmatch(r"(?i)[\s\d°º/]*(?:(?:a[ñn]o|cuatrim\w*|er|do|ro|to)\b[\s\d°º/.]*)*",
                                   izquierda[:codigo.start()]):
            codigos[i] = (int(codigo.group(1)), int(codigo.group(2)), int(codigo.group(3)))
            izquierda = " " * codigo.end() + izquierda[codigo.end():]
            # A coded row whose hours went to the next line ("MO  C   96").
            if not fila:
                fila = re.search(r"\s{2,}(?:[A-Z][A-Za-z]{0,3}\s+){1,3}", izquierda)
                izquierda = izquierda[:fila.start()] if fila else izquierda
        if fila:
            datos.add(i)
        # The name's part of a line, not the hours that went to it ("Objetos   4  -").
        texto = re.split(r"\s{3,}", izquierda.strip())[0]
        if texto and not _ENCABEZADO_IFTS.search(texto) and re.match(r"[A-ZÁÉÍÓÚÑa-záéíóúñ(]", texto):
            nombres[i] = texto
    unidades: list[dict[str, Any]] = []
    for d in sorted(datos):
        codigo = codigos.get(d) or codigos.get(d + 1) or codigos.get(d - 1)
        if not codigo:
            if unidades:
                break  # the table is over: a later table's rows
            continue
        unidades.append({"d": d, "codigo": codigo, "lineas": []})
    if not unidades or len({u["codigo"] for u in unidades}) != len(unidades):
        return []
    libres = {i for i in nombres if unidades[0]["d"] - 2 <= i <= unidades[-1]["d"] + 3}
    for unidad in unidades:
        if unidad["d"] in libres:
            unidad["lineas"].append(unidad["d"])
            libres.discard(unidad["d"])
    for distancia in (1, 2):
        for unidad in unidades:
            arriba, abajo = unidad["d"] - distancia, unidad["d"] + distancia
            if arriba in libres and abajo in libres:
                unidad["lineas"] += [arriba, abajo]
                libres -= {arriba, abajo}
    for i in sorted(libres):
        cerca = sorted(unidades, key=lambda u: abs(u["d"] - i))
        if abs(cerca[0]["d"] - i) > 2 or (len(cerca) > 1 and abs(cerca[1]["d"] - i) == abs(cerca[0]["d"] - i)):
            return []  # a line of name no row clearly owns
        cerca[0]["lineas"].append(i)
    materias: list[tuple[str, int]] = []
    numeros: dict[tuple[int, int], list[int]] = {}
    for unidad in unidades:
        nombre = " ".join(" ".join(nombres[i] for i in sorted(unidad["lineas"])).split())
        if not nombre or _SIN_TERMINAR_IFTS.search(nombre):
            return []
        anio, cuatrimestre, numero = unidad["codigo"]
        numeros.setdefault((anio, cuatrimestre), []).append(numero)
        materias.append((nombre, anio))
    if any(sorted(n) != list(range(1, len(n) + 1)) for n in numeros.values()):
        return []
    anios = {anio for anio, _ in numeros}
    return materias if anios == set(range(1, max(anios) + 1)) else []


_FILA_NUMERADA_IFTS = re.compile(r"^\s*(\d{2})\s+([1-4])\s+([1-8])\s+(\S.*)$")


def plan_numerado_ifts(texto_con_columnas: str) -> list[tuple[str, int]]:
    """An IFTS plan whose rows give a number, the year and the term before
    the name ("05   1   1   Cuidado de enfermería   M  C  10  160 ..."), the
    rest of a long name in the lines below, in its column ("en la familia y
    / comunidad"). Nothing unless the rows are numbered from 01 without a
    gap, every year from the first is there and no name is left unfinished."""
    filas: list[dict[str, Any]] = []
    columna = None
    for linea in texto_con_columnas.splitlines():
        fila = _FILA_NUMERADA_IFTS.match(linea)
        if fila:
            columna = fila.start(4)
            filas.append({"numero": int(fila.group(1)), "anio": int(fila.group(2)),
                          "partes": [re.split(r"\s{2,}", fila.group(4).strip())[0]]})
            continue
        if not linea.strip():
            if filas:
                filas[-1]["cerrada"] = True
            continue
        if filas and columna is not None and not filas[-1].get("cerrada"):
            inicio = len(linea) - len(linea.lstrip())
            if abs(inicio - columna) <= 2:
                filas[-1]["partes"].append(re.split(r"\s{2,}", linea.strip())[0])
    if not filas or [f["numero"] for f in filas] != list(range(1, len(filas) + 1)):
        return []
    materias = []
    for fila in filas:
        nombre = " ".join(" ".join(fila["partes"]).split())
        if _SIN_TERMINAR_IFTS.search(nombre):
            return []
        # A unit and its practice under one name (Enfermería's two "Gestión y
        # Administración en Enfermería") is one subject.
        if comparison_key(nombre) not in {comparison_key(n) for n, _ in materias}:
            materias.append((nombre, fila["anio"]))
    anios = {anio for _, anio in materias}
    return materias if anios == set(range(1, max(anios) + 1)) else []


_FILA_UNRN = re.compile(r"^\s*([A-Z]{1,3}\d{3,4})\s+(\d{1,2})(?:\s*\(\*t\))?(?:\s+([^\d\s–-].*?))?(?:\s{2,}[\d–-].*)?\s*$")


def plan_unrn(texto: str) -> list[tuple[str, int]]:
    """UNRN's career sheets ("FICHA DE CARRERA", ``-layout``): under "PLAN DE
    ESTUDIOS", a heading per year ("PRIMER AÑO", "1º AÑO") and a row per
    subject: its SIU Guaraní code, its order number (an intermediate degree's
    marked "(*t)"), its name and its hours. A name the cell wrapped is a line
    of text alone beside its row: it belongs to the row after it when that
    row has no name of its own ("Solución de controversias..." / "VR328 29"
    / "aplicado"), else to the row before ("T0002 2 Introducción a la
    Lectura y Escritura" / "Académica"). The order numbers run 1, 2, 3...: a
    gap is a row not read, and then the plan is not."""
    lineas = texto.splitlines()
    inicio = next((i for i, l in enumerate(lineas) if re.match(r"\s*PLAN DE ESTUDIOS?\s*$", l)), None)
    if inicio is None:
        return []
    filas: list[list] = []  # [line index, order, name pieces, year]
    sueltas: list[tuple[int, str]] = []
    anio = None
    for i in range(inicio + 1, len(lineas)):
        linea = lineas[i].strip()
        if not linea:
            continue
        fila = _FILA_UNRN.match(lineas[i])
        if fila:
            if anio is None:
                return []
            filas.append([i, int(fila.group(2)), [fila.group(3)] if fila.group(3) else [], anio, bool(fila.group(3))])
            continue
        de_anio = anio_de(linea) if len(linea) < 25 else None
        if de_anio:
            anio = de_anio
            continue
        # (The sheet's notes after the table: "TITULO: AUXILIAR UNIVERSITARIO/A...".)
        if re.match(r"(?i)t[íi]tulo\b|certificaci[óo]n|observaciones|referencias", linea):
            break
        if re.match(r"(?i)(primer|segundo)\s+cuatrimestre|anual$|subtotal|total|carga\s+horaria|n°\s*orden", linea) \
                or re.fullmatch(r"[\d\s–\-/.,]+", linea):
            continue
        if anio is not None and not re.search(r"\s{3,}", linea):
            sueltas.append((i, linea))
    if not filas or [f[1] for f in filas] != list(range(1, len(filas) + 1)):
        return []
    for i, texto_suelto in sueltas:
        siguiente = next((f for f in filas if f[0] > i), None)
        anterior = next((f for f in reversed(filas) if f[0] < i), None)
        if siguiente and not siguiente[4] and siguiente[0] - i <= 2:
            siguiente[2].append(texto_suelto)
        elif anterior and i - anterior[0] <= 3:
            anterior[2].append(texto_suelto)
    materias: list[tuple[str, int]] = []
    for _, _, piezas, anio_fila, _ in filas:
        if not piezas:
            return []
        # (A heading of the table run into a name: "Inglés - Comprensión Lectora I ANUALES".)
        _agregar(materias, re.sub(r"\s+(?:ANUALES|ANUAL|CUATRIMESTRALES)$", "", " ".join(piezas)), anio_fila)
    return desde_el_primero(materias)


_ANIO_CUATRIMESTRE_IFTS = re.compile(r"(?i)^\s*(primer|segundo|tercer|cuarto)\s+a[ñn]o\s*[-–]\s*\w+\s+cuatrimestre\s*$")
# A row's data without its field: format and term, or only its hours ("M  C  4  64", "6   96").
_DATOS_SIN_CAMPO_IFTS = re.compile(r"\s{2,}(?:(?:[A-Z]{1,2}|Cuatrimestral|Anual|Materia|Taller|Seminario|Asignatura|M[óo]dulo)\s+){0,3}"
                                   r"\d+(?:[.,]\d+)?(?:\s+\d+(?:[.,]\d+)?){1,3}\s*$")


def plan_anio_cuatrimestre_ifts(texto_con_columnas: str) -> list[tuple[str, int]]:
    """An IFTS plan by "PRIMER AÑO - PRIMER CUATRIMESTRE" headings over rows
    of a name and its data ("Ergonomía   M  C  4  64", "Transporte  6  96").
    A name too long for its cell goes around its row's data: the line above
    and the line below ("Principios de Economía y Costos para la Higiene y /
    M C 4 64 / Seguridad"). Nothing unless every year from the first is
    there, every line of name goes with a row and no name is unfinished."""
    filas: list[dict[str, Any]] = []
    anio = 0
    sueltas: list[str] = []  # the lines of name above a row that has none
    for linea in texto_con_columnas.replace("\u200b", "").splitlines():
        if not linea.strip():
            continue
        encabezado = _ANIO_CUATRIMESTRE_IFTS.match(linea)
        if encabezado:
            if sueltas:
                return []
            anio = _ORDINALES[encabezado.group(1).lower()]
            continue
        if not anio:
            continue
        datos = _DATOS_SIN_CAMPO_IFTS.search(linea)
        nombre = " ".join((linea[:datos.start()] if datos else linea).split())
        if datos:
            if nombre and sueltas:
                return []
            filas.append({"anio": anio, "partes": sueltas + ([nombre] if nombre else []),
                          "abierta": not nombre})
            sueltas = []
        elif re.match(r"[A-ZÁÉÍÓÚÑa-záéíóúñ(]", nombre):
            previa = filas[-1] if filas else None
            if previa and (previa.pop("abierta", False) or _SIN_TERMINAR_IFTS.search(" ".join(previa["partes"]))
                           or nombre[0].islower()):
                previa["partes"].append(nombre)
            else:
                sueltas.append(nombre)
        else:
            break  # the table is over
    if sueltas or not filas:
        return []
    materias: list[tuple[str, int]] = []
    for fila in filas:
        nombre = " ".join(" ".join(fila["partes"]).split())
        if not nombre or _SIN_TERMINAR_IFTS.search(nombre):
            return []
        if comparison_key(nombre) not in {comparison_key(n) for n, _ in materias}:
            materias.append((nombre, fila["anio"]))
    anios = {a for _, a in materias}
    return materias if anios == set(range(1, max(anios) + 1)) else []
plan_unrn.respaldo = True  # type: ignore[attr-defined]  # its other sheets go to the general reader


# A row's data in an IFTS table without years: its format and régimen, if
# given, and its hours ("Materia cuatrimestral   6   0   96", "C   6   96").
_DATOS_INSTANCIA_IFTS = re.compile(
    r"\s{2,}(?:(?:Materia|Taller|Seminario|Asignatura|M[óo]dulo|Laboratorio|Proyecto|Pr[áa]ctica|[A-Z]{1,2}|"
    r"[Cc]uatrimestral|[Aa]nual|[Bb]imestral)\s+){0,3}(?:\d+(?:[.,]\d+)?|-)(?:\s+(?:\d+(?:[.,]\d+)?|-)){0,4}\s*$")
_FIN_DE_TABLA_IFTS = re.compile(r"(?i)^\s*(?:total|correlativ|requisit|perfil|●|alcances|t[íi]tulo)")
_ROTULO_IFTS = re.compile(r"(?i)^(?:campo|[áa]rea)\s+de\s+(?:la\s+)?formaci|^(?:primer|segundo|tercer)\s+(?:a[ñn]o|cuatrimestre)$")


def plan_instancias_ifts(texto_con_columnas: str) -> list[tuple[str, None]]:
    """An IFTS plan that lists its units without years: a row per unit, its
    name, then its format, régimen and hours ("Ecología General   Materia
    Cuatrimestral   5"), under its area's label at the left or a "Campo de
    la Formación ..." heading. The label is not a unit; a name too long for
    its cell goes on in the line below, or around a row of only data. The
    year is not given, so none is."""
    lineas = texto_con_columnas.replace("​", "").splitlines()
    inicio = next((i for i, l in enumerate(lineas) if re.search(r"(?i)contenidos", l)), None)
    if inicio is None:
        return []
    filas: list[dict[str, Any]] = []
    columna = None
    sueltas: list[str] = []
    for linea in lineas[inicio + 1:]:
        if not linea.strip():
            continue
        if filas and _FIN_DE_TABLA_IFTS.match(linea):
            break
        datos = _DATOS_INSTANCIA_IFTS.search(linea)
        izquierda = linea[:datos.start()] if datos else linea
        partes = [(m.start(), m.group()) for m in re.finditer(r"\S+(?: \S+)*", izquierda)]
        # The name is the last cell before the data; the area's label left of it is not.
        pieza = partes[-1] if partes else None
        if pieza and (_ROTULO_IFTS.search(pieza[1]) or not re.match(r"[A-ZÁÉÍÓÚÑa-záéíóúñ(]", pieza[1])):
            pieza = None
        if datos:
            if pieza and columna is None:
                columna = pieza[0]
            if pieza and abs(pieza[0] - columna) > 4:
                pieza = None
            filas.append({"partes": sueltas + ([pieza[1]] if pieza else []), "abierta": not pieza})
            sueltas = []
        elif pieza and columna is not None and abs(pieza[0] - columna) <= 4:
            previa = filas[-1] if filas else None
            if previa and (previa.pop("abierta", False) or pieza[1][0].islower()
                           or _SIN_TERMINAR_IFTS.search(" ".join(previa["partes"]))):
                previa["partes"].append(pieza[1])
            else:
                sueltas.append(pieza[1])
    if sueltas or len(filas) < 10:
        return []
    materias: list[tuple[str, None]] = []
    for fila in filas:
        # Without a footnote's mark: "Derecho Penal Tributario (*)".
        nombre = re.sub(r"(?:\s*\(\*\))+$", "", " ".join(" ".join(fila["partes"]).split()))
        if not nombre or _SIN_TERMINAR_IFTS.search(nombre):
            return []
        if comparison_key(nombre) not in {comparison_key(n) for n, _ in materias}:
            materias.append((nombre, None))
    return materias


def nombres_en_celdas(materias: list[tuple[str, Any]], texto_sin_columnas: str) -> bool:
    """Whether each name is a whole cell of the document as ``pdftotext``
    reads it without its columns (a cell's lines one after another): a
    name made of two cells' pieces ("Iluminación, Domótica y Eficiencia
    Energética Sistemas ...") or of a label and a cell ("CAMPO DE LA
    PRÁCTICA PROFESIONALIZANTE PP 1: ...") is not, nor one that begins in
    lower case (the end of another name)."""
    celdas = _celdas(texto_sin_columnas)
    return all(nombre[:1].isupper() and not re.search(r"\b[A-ZÁÉÍÓÚÑ]{4,}\s+[A-ZÁÉÍÓÚÑ]{2,}\s+[A-ZÁÉÍÓÚÑ]{2,}", nombre)
               and _clave_de_celda(nombre) in celdas for nombre, _ in materias)


def _clave_de_celda(texto: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", comparison_key(texto)))


def _celdas(texto_sin_columnas: str) -> set[str]:
    """Every run of one to seven lines of the document read without its
    columns, where a table's cell comes out whole."""
    lineas = [_clave_de_celda(l) for l in texto_sin_columnas.replace("​", "").splitlines()]
    # Without a row's code before its name: "FE10 Base de Datos".
    lineas = [re.sub(r"^[a-z]{1,2}\d{1,2} (?=[a-z])", "", l) for l in lineas if l]
    return {" ".join(lineas[i:i + n]) for i in range(len(lineas)) for n in range(1, 8)}


# What a row of an IFTS table says besides its unit's name: its format,
# régimen, field of training and hours.
_PALABRA_DE_DATOS_IFTS = re.compile(
    r"(?i)^(?:materia|taller|seminario|asignatura|m[óo]dulo|laboratorio|proyecto|pr[áa]cticas?|profesional(?:izante)?|"
    r"cuatrimestral|anual|bimestral|acreditable|op\.?|optativ[oa]|general|fundamentos?|fundamental|espec[íi]fic[oa]|"
    r"m|l|t|s|c|a|p|pp|tp|hc|-|–|\d+(?:[.,]\d+)?)$")
_CODIGO_DE_FILA_IFTS = re.compile(r"^(?:\d{1,2}|\d[.,]\d[.,]\d{1,2}\.?|[A-Z]{1,2}\d{1,2}|\d°(?:/\d°)?|[IVX]+)$")
_CABECERA_IFTS = re.compile(
    r"(?i)curricular|cursada|r[ée]gimen|formativ|denominaci|\bhs\b|hs\.|c[áa]t\.|\bsem\b|\btotal|c[óo]d(?:igo|\.)|"
    r"\bcuat\b|formato|duraci[óo]n|carga horaria|trab\b|aut[óo]n|^n°|estructura curricular")
_SECCION_IFTS = re.compile(r"(?i)^(?:(?:primer|segundo|tercer|cuarto)\s+(?:a[ñn]o|cuatrimestre)|\d(?:er|do|ro|to)\s+cuatrimestre|"
                           r"(?:campo|[áa]rea)\s+de\s+(?:la\s+)?formaci.*)$")
_HORAS_DECLARADAS = re.compile(r"(?i)cantidad de horas:\s*([\d.]+)\s*(?:horas?|hs\.?)\s*c[áa]t")


def _celdas_de(linea: str) -> list[tuple[int, str]]:
    return [(m.start(), m.group()) for m in re.finditer(r"\S+(?: \S+)*", linea)]


_RECORTABLE = "\x01"


def _nombre_de_celda(partes: list[str], celdas: set[str]) -> str | None:
    """The name a row's lines make that is a whole cell of the document,
    leaving out at the start of a line that began left of the names (marked
    ``_RECORTABLE``) the words of an area's label the columns ran into it
    ("formación Derecho privado"): the fewest words left out; none when two
    ways leave out as few."""
    import itertools

    opciones = [[" ".join(p.lstrip(_RECORTABLE).split()[k:]) for k in range(len(p.split()) + 1)]
                if p.startswith(_RECORTABLE) else [p] for p in partes]
    if math.prod(len(o) for o in opciones) > 5000:
        return None
    halladas: dict[int, set[str]] = {}
    for eleccion in itertools.product(*[range(len(o)) for o in opciones]):
        nombre = " ".join(o[k] for o, k in zip(opciones, eleccion) if o[k])
        if nombre and _clave_de_celda(nombre) in celdas:
            halladas.setdefault(sum(eleccion), set()).add(nombre)
    if not halladas:
        return None
    mejores = halladas[min(halladas)]
    return next(iter(mejores)) if len(mejores) == 1 else None


def plan_horas_ifts(texto_con_columnas: str, texto_sin_columnas: str = "") -> list[tuple[str, int | None]]:
    """An IFTS plan whose table gives each unit's hours, read whatever its
    columns: an area's label or a row's number and code at the left, the
    name, then its format, régimen, field and hours. A name too long for its
    cell wraps under it or around its row: within a group of lines between
    blank lines with a single row, all its lines are that row's; otherwise
    each goes to the nearest row. A line as near to the row above as to the
    one below goes where both rows' names come out as whole cells of the
    document read without its columns (``_celdas``); when neither way or both
    do, the plan is left unread. The plan is taken only when the rows' hours (each row's largest
    number) add up to the "Cantidad de horas: N horas cátedra" it declares,
    so that no row is missing and none is read twice. The year is the code's
    first figure ("2.1.3") when every row has one."""
    texto = texto_con_columnas.replace("​", "")
    declaradas = _HORAS_DECLARADAS.search(texto)
    inicio = re.search(r"(?i)contenidos", texto)
    if not declaradas or not inicio:
        return []
    return _tabla_por_horas(texto[inicio.end():], int(declaradas.group(1).replace(".", "")), texto_sin_columnas)



def _tabla_por_horas(texto: str, total_declarado: int, texto_sin_columnas: str,
                     minimo: int = 10) -> list[tuple[str, int | None]]:
    """The rows of a table that gives each unit's hours (``plan_horas_ifts``),
    when their hours add up to ``total_declarado``."""
    filas: list[dict[str, Any]] = []
    dudosas: list[tuple[int, str, list[dict[str, Any]]]] = []
    enteras = _celdas(texto_sin_columnas) if texto_sin_columnas else set()
    comienzos_de_celdas = {" ".join(c.split()[:n]) for c in enteras for n in range(1, len(c.split()) + 1)}
    for pagina in texto.split("\f"):
        # A name the page break cut goes on at the top of the next page.
        de_la_pagina_anterior = filas[-1] if filas else None
        lineas = pagina.splitlines()
        analizadas = []
        for i, linea in enumerate(lineas):
            # A code joined to its name by one space: "FG01 Redacción de Informes".
            celdas = []
            for comienzo, celda in _celdas_de(linea):
                pegado = re.match(r"([A-Z]{1,2}\d{1,2}|\d[.,]\d[.,]\d{1,2}\.?) (?=\S)", celda)
                if pegado and not celdas:
                    celdas += [(comienzo, pegado.group(1)), (comienzo + pegado.end(), celda[pegado.end():])]
                else:
                    celdas.append((comienzo, celda))
            def es_dato(celda: str) -> bool:
                return all(_PALABRA_DE_DATOS_IFTS.match(p) for p in celda.split())

            # The row's number and code at the left, perhaps after an area's
            # label ("Comunicación   10   Taller ..."): only when a name
            # follows them, not hours alone.
            codigos = []
            for desde in (0, 1):
                hasta = desde
                while hasta < len(celdas) and _CODIGO_DE_FILA_IFTS.match(celdas[hasta][1]) and hasta - desde < 4:
                    hasta += 1
                # A code that is not a bare number ("E1", "1.2.3") is one even
                # when its name sits on the lines around its row.
                if hasta > desde and hasta < len(celdas) and (desde == 0 or not es_dato(celdas[0][1])) \
                        and (not es_dato(celdas[hasta][1])
                             or any(not c.isdigit() for _, c in celdas[desde:hasta])):
                    codigos = celdas[desde:hasta]
                    celdas = celdas[hasta:]
                    break
            datos_desde = len(celdas)
            while datos_desde > 0 and es_dato(celdas[datos_desde - 1][1]):
                datos_desde -= 1
            datos = " ".join(c for _, c in celdas[datos_desde:])
            numeros = [float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", datos)]
            es_fila = bool(numeros) and (len(numeros) >= 2 or re.search(r"[A-Za-z]", datos)) \
                and re.search(r"\d+(?:\s*HC)?\s*$", linea.rstrip(" -–"))
            analizadas.append({"i": i, "codigos": codigos, "nombre": celdas[:datos_desde], "fila": bool(es_fila),
                               "horas": max(numeros) if es_fila else 0, "datos_en": celdas[datos_desde][0]
                               if es_fila and datos_desde < len(celdas) else None, "vacia": not linea.strip()})
        primera = next((a["i"] for a in analizadas if a["fila"]), None)
        if primera is None:
            continue
        # The table's heading, above its first row on each page, is not a name.
        cabecera = max((a["i"] for a in analizadas if a["i"] < primera and not a["vacia"]
                        and _CABECERA_IFTS.search(lineas[a["i"]])), default=-1)
        sin_codigo = not any(a["codigos"] for a in analizadas if a["fila"])
        comienzos = Counter(a["nombre"][-1][0] for a in analizadas if a["fila"] and a["nombre"])
        columna = comienzos.most_common(1)[0][0] if comienzos else None
        fin_de_nombres = min((a["datos_en"] for a in analizadas if a["fila"] and a["datos_en"]), default=10 ** 6)
        for a in analizadas:
            if a["i"] <= cabecera or a["vacia"]:
                a["partes"] = []
                continue
            piezas = [c for c in a["nombre"] if c[0] < fin_de_nombres or a["fila"]]
            if sin_codigo and columna is not None:
                # The area's label sits left of the names; a label joined to
                # a name by one space is cut where the names begin.
                recortadas = []
                for comienzo, celda in piezas:
                    if comienzo >= columna - 2:
                        recortadas.append(celda)
                    elif comienzo + len(celda) > columna and lineas[a["i"]][columna - 1:columna] == " ":
                        # Marked: the label's words may still begin it.
                        recortadas.append(_RECORTABLE + celda)
                piezas = [(0, c) for c in recortadas if c]
            if len(piezas) > 1:
                piezas = piezas[-1:]
            texto_nombre = piezas[0][1] if piezas else ""
            # A year's or term's label alone ("2°/1°") is not a name.
            if _CODIGO_DE_FILA_IFTS.match(texto_nombre.lstrip(_RECORTABLE)) \
                    and not re.fullmatch(r"[IVX]+", texto_nombre.lstrip(_RECORTABLE)):
                texto_nombre = ""
            if texto_nombre and (_SECCION_IFTS.match(texto_nombre.lstrip(_RECORTABLE))
                                 or _CABECERA_IFTS.search(texto_nombre) and not a["fila"]):
                texto_nombre = ""
            a["partes"] = [texto_nombre] if texto_nombre else []
        filas_de_pagina = [a for a in analizadas if a["fila"]]
        for f in filas_de_pagina:
            f["nombre_partes"] = []
        bloques: list[list[dict[str, Any]]] = [[]]
        for a in analizadas:
            if a["i"] <= cabecera:
                continue
            if a["vacia"]:
                bloques.append([])
            else:
                bloques[-1].append(a)
        for bloque in bloques:
            propias = [a for a in bloque if a["fila"]]
            primera_de_la_pagina = propias and propias[0] is (filas_de_pagina[0] if filas_de_pagina else None)
            if enteras and (len(propias) > 1 or primera_de_la_pagina and de_la_pagina_anterior):
                # Between two rows, the lines split where the row above's
                # name ends a whole cell and the one below's starts one.
                sueltas: list[dict[str, Any]] = []
                for a in bloque:
                    if not a["fila"]:
                        if a["partes"]:
                            sueltas.append(a)
                        continue
                    anterior = next((f for f in reversed(propias) if f["i"] < a["i"]), None)
                    if anterior is None and primera_de_la_pagina:
                        anterior = de_la_pagina_anterior
                    propia = [(a["i"], a["partes"][0])] if a["partes"] else []
                    if anterior is None:
                        a["nombre_partes"] += [(x["i"], x["partes"][0]) for x in sueltas] + propia
                    else:
                        cortes = []
                        for k in range(len(sueltas) + 1):
                            arriba = [p for _, p in sorted(anterior["nombre_partes"] + [
                                (x["i"], x["partes"][0]) for x in sueltas[:k]])]
                            abajo = [x["partes"][0] for x in sueltas[k:]] + [p for _, p in propia]
                            if _nombre_de_celda(arriba, enteras) and (
                                    not abajo or _clave_de_celda(" ".join(abajo).replace(_RECORTABLE, ""))
                                    in comienzos_de_celdas):
                                cortes.append(k)
                        if len(cortes) > 1:
                            # Both ways give cells: the lines go to the
                            # nearer row, if that is one of them.
                            cerca = sum(1 for x in sueltas if x["i"] - anterior["i"] < a["i"] - x["i"]) \
                                if anterior in filas_de_pagina else 0
                            parejas = any(x["i"] - anterior["i"] == a["i"] - x["i"] for x in sueltas)
                            cortes = [cerca] if cerca in cortes and not parejas else []
                        if len(cortes) != 1:
                            return []
                        anterior["nombre_partes"] += [(x["i"], x["partes"][0]) for x in sueltas[:cortes[0]]]
                        a["nombre_partes"] += [(x["i"], x["partes"][0]) for x in sueltas[cortes[0]:]] + propia
                    sueltas = []
                propias[-1]["nombre_partes"] += [(x["i"], x["partes"][0]) for x in sueltas]
                continue
            for a in bloque:
                if not a["partes"]:
                    continue
                if a["fila"]:
                    a["nombre_partes"].append((a["i"], a["partes"][0]))
                    continue
                if len(propias) == 1:
                    destino = propias[0]
                else:
                    candidatas = propias or filas_de_pagina
                    distancias = sorted((abs(f["i"] - a["i"]), f["i"]) for f in candidatas)
                    if len(distancias) > 1 and distancias[0][0] == distancias[1][0]:
                        dudosas.append((a["i"], a["partes"][0], [f for f in candidatas
                                                                 if f["i"] in (distancias[0][1], distancias[1][1])]))
                        continue
                    destino = next(f for f in candidatas if f["i"] == distancias[0][1])
                destino["nombre_partes"].append((a["i"], a["partes"][0]))
        filas += filas_de_pagina
    if len(filas) < minimo or sum(f["horas"] for f in filas) != total_declarado:
        return []
    if dudosas:
        if not enteras or len(dudosas) > 12:
            return []

        def nombre_de(fila: dict[str, Any], extra: list[tuple[int, str]]) -> str:
            return _nombre_de_celda([p for _, p in sorted(fila["nombre_partes"] + extra)], enteras) or "-"

        maneras = []
        for eleccion in range(2 ** len(dudosas)):
            extra: dict[int, list[tuple[int, str]]] = {}
            for k, (i, parte, (arriba, abajo)) in enumerate(dudosas):
                extra.setdefault(id(abajo if eleccion >> k & 1 else arriba), []).append((i, parte))
            tocadas = {id(f): f for _, _, par in dudosas for f in par}
            if all(nombre_de(f, extra.get(k, [])) != "-" for k, f in tocadas.items()):
                maneras.append(extra)
        if len(maneras) != 1:
            return []
        for f in filas:
            f["nombre_partes"] += maneras[0].get(id(f), [])
    anios = []
    for f in filas:
        codigo = next((c for _, c in f["codigos"] if re.match(r"\d[.,]\d[.,]\d", c)), None)
        anios.append(int(codigo[0]) if codigo else None)
    if None in anios:
        anios = [None] * len(filas)
    materias: list[tuple[str, int | None]] = []
    for f, anio in zip(filas, anios):
        partes = [p for _, p in sorted(f["nombre_partes"])]
        nombre = (_nombre_de_celda(partes, enteras) or "") if enteras else \
            " ".join(" ".join(p.lstrip(_RECORTABLE) for p in partes).split())
        nombre = re.sub(r"(?:\s*\(\*+\))+$", "", nombre)
        if len(nombre) < 4 or not nombre[0].isupper() or _SIN_TERMINAR_IFTS.search(nombre):
            return []
        if comparison_key(nombre) not in {comparison_key(n) for n, _ in materias}:
            materias.append((nombre, anio))
    return materias


_NUMERO_UB = re.compile(r"(?<!\S)(\d{1,2})\.\s*(?=[A-ZÁÉÍÓÚÑ¿])")
_ETIQUETA_UB = re.compile(r"^(?:\d\s*(?:[º°]|er|do|ro|to)?(?:\s*a[ñn]o)?|cuatrimestre)$", re.I)
_SIGUE_UB = re.compile(r"(?i)(?:\b(?:de|del|y|e|o|u|el|la|las|los|en|a|al|para|por|con|sobre)|,)$")


def plan_numerado_ub(texto_con_columnas: str) -> list[tuple[str, int | None]]:
    """Belgrano's distance careers' plans: the subjects numbered from 1
    ("1. Organización del turismo"), in a table by year and term or in two
    columns headed "PRIMER AÑO" and "SEGUNDO AÑO" (each column its year). A
    name too long for its cell goes on in the very next line, under its
    number ("11. Régimen Económico y Financiero del Comercio" / "Internacional").
    A note in brackets ("(correlativa con 10)") is not part of a name. Taken
    only when the numbers run from 1 without a gap; a list numbered again
    after them (the subjects' contents) is not the plan."""
    lineas = texto_con_columnas.replace("\u200b", "").splitlines()
    # The plan's table starts at its heading: a list before it (the career's
    # field of work) is not the plan.
    inicio = next((i for i, l in enumerate(lineas)
                   if re.search(r"(?i)\bASIGNATURAS?\s*$|PLAN DE ESTUDIOS\s*[–-]", l)), None)
    if inicio is None:
        return []
    lineas = lineas[inicio:]
    columnas: list[tuple[int, int]] = []
    for linea in lineas:
        anios = [(m.start(), ("primer", "segundo", "tercer", "cuarto").index(m.group(1).lower()) + 1)
                 for m in re.finditer(r"(?i)\b(PRIMER|SEGUNDO|TERCER|CUARTO)\s+A[ÑN]O\b", linea)]
        if len(anios) >= 2:
            columnas = anios
            break
    items: dict[int, dict[str, Any]] = {}
    # The column of each number whose name may still go on, and the line it was last on.
    abiertos: dict[int, tuple[int, int]] = {}
    for indice, linea in enumerate(lineas):
        numeros = list(_NUMERO_UB.finditer(linea))
        if numeros and items and (int(numeros[0].group(1)) == 1 or any(int(n.group(1)) in items for n in numeros)):
            break
        for i, numero in enumerate(numeros):
            fin = numeros[i + 1].start() if i + 1 < len(numeros) else len(linea)
            columna = numero.start()
            clave = int(numero.group(1))
            anio = min(columnas, key=lambda c: abs(c[0] - columna))[1] if columnas else None
            items[clave] = {"texto": " ".join(linea[numero.end():fin].split()), "anio": anio}
            abiertos[columna] = (clave, indice)
        if numeros or not items:
            continue
        for celda in re.finditer(r"\S+(?: \S+)*", linea):
            if _ETIQUETA_UB.match(celda.group()):
                continue
            columna = next((c for c in abiertos if abs(c - celda.start()) <= 1), None)
            if columna is None or abiertos[columna][1] != indice - 1:
                continue
            clave = abiertos[columna][0]
            items[clave]["texto"] += " " + celda.group()
            abiertos[columna] = (clave, indice)
    if len(items) < 8 or sorted(items) != list(range(1, len(items) + 1)):
        return []
    materias: list[tuple[str, int | None]] = []
    for clave in sorted(items):
        nombre = " ".join(re.sub(r"\s*\([^)]*\)", "", items[clave]["texto"]).split()).strip(" -–")
        if not nombre or _SIGUE_UB.search(nombre):
            return []
        # (``_agregar`` cleans the name and keeps a subject with its year;
        # a plan by term and year in a table gives none.)
        limpia: list[tuple[str, int]] = []
        _agregar(limpia, nombre, items[clave]["anio"] or 1)
        materias += [(n, items[clave]["anio"]) for n, _ in limpia
                     if n not in {m for m, _ in materias}]
    return materias


# Its length after the name: (C) a term, (A) a year, (B) two months.
_CODIGO_UNMA = re.compile(r"\(c[óo]d\.\s*(\d{1,3})\)\s*((?:(?!\(c[óo]d\.).)+?)\s*\((?:C|A|B)\)", re.S)


def plan_unma(ruta: str) -> list[tuple[str, int]]:
    """UNMa's plan maps (doc/mapas/*_PLAN_ESTUDIOS.pdf): a column per year
    under "1° AÑO" … "5° AÑO", and in it a box per subject, "(cód. 7) Historia
    Argentina II (C)", its name wrapped over lines and "Corr.: 04" under it.
    ``-raw`` gives each box's text whole; the year is the column its code
    sits in, between the midpoints of the year headings. Nothing unless the
    codes run from 1 without a gap and their years never go back (the
    language levels, without a code, are not read)."""
    import subprocess

    import pdfplumber

    texto = subprocess.run(["pdftotext", "-raw", ruta, "-"], capture_output=True, text=True,
                           timeout=60).stdout
    nombres: dict[int, str] = {}
    for codigo, nombre in _CODIGO_UNMA.findall(texto):
        nombre = re.sub(r"\s*Corr\.?:.*$", "", re.sub(r"\s+", " ", nombre)).strip()
        nombres.setdefault(int(codigo), nombre)
    anios: dict[int, int] = {}
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            palabras = pagina.extract_words()
            cabezas = sorted(((p["x0"] + p["x1"]) / 2, int(m.group(1))) for i, p in enumerate(palabras[:-1])
                             if (m := re.fullmatch(r"(\d)°", p["text"])) and palabras[i + 1]["text"] == "AÑO")
            if not cabezas:
                continue
            cortes = [(a[0] + b[0]) / 2 for a, b in zip(cabezas, cabezas[1:])]
            for i, p in enumerate(palabras[:-1]):
                if re.fullmatch(r"\(c[óo]d\.", p["text"]) and (m := re.fullmatch(r"(\d{1,3})\)", palabras[i + 1]["text"])):
                    x = p["x0"]
                    anios.setdefault(int(m.group(1)), cabezas[sum(1 for c in cortes if x > c)][1])
    if not nombres or set(nombres) != set(range(1, max(nombres) + 1)) or set(anios) != set(nombres):
        return []
    orden = [anios[c] for c in sorted(nombres)]
    if orden != sorted(orden):
        return []
    materias: list[tuple[str, int]] = []
    for codigo in sorted(nombres):
        _agregar(materias, nombres[codigo], anios[codigo])
    return materias
plan_unma.ruta = True  # type: ignore[attr-defined]


_PANEL_FAVALORO = {"primero": 1, "segundo": 2, "tercero": 3, "cuarto": 4, "quinto": 5, "sexto": 6}


def plan_favaloro(html: str) -> list[tuple[str, int]]:
    """Favaloro's plan pages ("<career>-plan-de-estudio/"): a tab per year,
    its panel's id the ordinal ("primero" … "sexto"), and in it an accordion
    of the year's subjects, each an h2 over its hours and teacher. A panel
    left empty (the template's six years over a four-year plan) gives
    nothing."""
    materias: list[tuple[str, int]] = []
    for panel in BeautifulSoup(html or "", "html.parser").select("div.vc_tta-panel[id]"):
        anio = _PANEL_FAVALORO.get(panel["id"])
        if not anio:
            continue
        for titulo in panel.select("li > h2"):
            # (Kinesiología's first year opens with its admission course.)
            if re.fullmatch(r"(?i)curso de ingreso", titulo.get_text(" ", strip=True)):
                continue
            _agregar(materias, titulo.get_text(" ", strip=True), anio)
    return materias


_ORDINAL_DEL_ANIO = {"primer": 1, "primero": 1, "segundo": 2, "tercer": 3, "tercero": 3, "cuarto": 4,
                     "quinto": 5, "sexto": 6}


def plan_totales_por_anio(texto_con_columnas: str) -> list[tuple[str, int]]:
    """A table closed year by year by its totals (the Hospital Italiano's
    Psicología and Ingeniería Biomédica, ``-layout``): a row per subject, its
    name and then its hours ("Electrotecnia   48  48  96"), the year and
    term in columns to its left on some rows only ("1°", "Anual"), and after
    a year's rows "Totales (de) primer año  528 ...". A row belongs to the
    year whose totals come next; rows after the last totals belong to no
    year and are left out, and so is a plan with a year's totals missing."""
    materias: list[tuple[str, int]] = []
    pendientes: list[str] = []
    vistos: list[int] = []
    for linea in texto_con_columnas.splitlines():
        cierre = re.search(r"(?i)\btotales?\s+(?:de(?:l)?\s+)?(\w+)\s+a[ñn]o\b", linea)
        if cierre:
            anio = _ORDINAL_DEL_ANIO.get(comparison_key(cierre.group(1)))
            if not anio:
                return []
            vistos.append(anio)
            for nombre in pendientes:
                _agregar(materias, nombre, anio)
            pendientes.clear()
            continue
        fila = re.match(r"^\s*(?:(?:\d\s*[°º]|anual)\s+)*(.*?[^\W\d_].*?)\s{2,}(\d{1,4})(?:\s+\d{1,4}){0,3}\s*$",
                        linea, re.I)
        if fila and not re.search(r"(?i)^(?:a[ñn]o|cuatrimestre|totales?|total general|carga)\b", fila.group(1)):
            pendientes.append(fila.group(1))
    if not vistos or vistos != list(range(1, len(vistos) + 1)):
        return []
    return materias


def plan_uhiba_todos(texto_con_columnas: str) -> list[tuple[str, int]]:
    """The Hospital Italiano's plans in either layout: by year headings
    (``plan_uhiba``) or in a table closed by each year's totals (its 2027
    sheets: Psicología, Ingeniería Biomédica)."""
    return plan_uhiba(texto_con_columnas) or plan_totales_por_anio(texto_con_columnas)


def plan_cemic(ruta: str) -> list[tuple[str, int]]:
    """CEMIC's plan sheets ("Plan de estudios_<Carrera>.pdf"): under each
    "1° AÑO" heading a table "Cod. | Asignatura | Cursada | Horas", two years
    side by side on a page; a row per subject, its two-digit code at the
    left and its name between the "Asignatura" and "Cursada" columns, wrapped
    onto the lines below until the next code. Nothing unless the codes run
    from 1 without a gap and their years never go back."""
    import pdfplumber

    filas: dict[int, tuple[str, int]] = {}
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            palabras = pagina.extract_words(keep_blank_chars=False)
            cods = [p for p in palabras if p["text"] == "Cod."]
            tablas = []
            for i, p in enumerate(palabras[:-1]):
                m = re.fullmatch(r"(\d)\s*[°º]", p["text"])
                if not m or palabras[i + 1]["text"] != "AÑO":
                    continue
                cod = next((c for c in cods if 0 < c["top"] - p["top"] < 40 and abs(c["x0"] - p["x0"]) < 40), None)
                if not cod:
                    continue
                cabecera = [q for q in palabras if abs(q["top"] - cod["top"]) < 3 and q["x0"] >= cod["x0"]]
                # (Nutrición's last table: "Cod. | Actividades obligatorias | Cursada".)
                asignatura = next((q for q in cabecera if q["text"] in ("Asignatura", "Actividades")), None)
                cursada = next((q for q in cabecera if q["text"] == "Cursada"), None)
                if asignatura and cursada:
                    tablas.append((int(m.group(1)), cod, asignatura["x0"], cursada["x0"]))
            for anio, cod, izquierda, derecha in tablas:
                # The table ends at its totals, at the year's footer ("1° AÑO",
                # "Carga horaria total") or at the page's ("Duración de la carrera").
                fin = min([q["top"] for q in palabras if q["top"] > cod["top"] + 15
                           and cod["x0"] - 10 <= q["x0"] < derecha + 150
                           and re.match(r"(?i)carga|total|duraci[óo]n|\d\s*[°º]$|año$", q["text"])] + [pagina.height])
                codigos = sorted((q for q in palabras if re.fullmatch(r"\d{1,2}", q["text"])
                                  and abs(q["x1"] - cod["x1"]) < 25 and cod["top"] < q["top"] < fin),
                                 key=lambda q: q["top"])
                for k, codigo in enumerate(codigos):
                    hasta = codigos[k + 1]["top"] - 2 if k + 1 < len(codigos) else fin
                    nombre = [q for q in palabras if izquierda - 4 <= q["x0"] < derecha - 4
                              and codigo["top"] - 3 <= q["top"] < hasta]
                    nombre.sort(key=lambda q: (round(q["top"]), q["x0"]))
                    filas.setdefault(int(codigo["text"]), (" ".join(q["text"] for q in nombre), anio))
    if not filas or set(filas) != set(range(1, max(filas) + 1)):
        return []
    # A table not read at the end leaves no gap: the sheet's last code says.
    import subprocess

    texto = subprocess.run(["pdftotext", "-layout", ruta, "-"], capture_output=True, text=True, timeout=60).stdout
    if max(filas) != max([int(c) for c in re.findall(r"(?m)^\s{2,}(\d{1,2})\s{2,}[^\W\d_]", texto)] + [0]):
        return []
    orden = [filas[c][1] for c in sorted(filas)]
    if orden != sorted(orden):
        return []
    materias: list[tuple[str, int]] = []
    for codigo in sorted(filas):
        _agregar(materias, *filas[codigo])
    return materias
plan_cemic.ruta = True  # type: ignore[attr-defined]


def plan_iuse(texto_con_columnas: str) -> list[tuple[str, int]]:
    """IUSE's plan sheets (``-layout``): under "Primer año" … headings
    (beside the term), a numbered row per subject, "12  Inglés II  3  48
    Cuatrimestral  Presencial". Nothing unless the numbers run from 1
    without a gap."""
    filas: dict[int, tuple[str, int]] = {}
    anio = None
    for linea in texto_con_columnas.splitlines():
        cabeza = re.match(r"^\s*(primer|segundo|tercer|cuarto|quinto|sexto)o?\s+a[ñn]o\b", linea, re.I)
        if cabeza:
            anio = _ORDINAL_DEL_ANIO[cabeza.group(1).lower()]
            continue
        fila = re.match(r"^\s*(\d{1,2})\s{2,}(\S.*?)\s{2,}\d", linea)
        if fila and anio:
            filas.setdefault(int(fila.group(1)), (fila.group(2), anio))
    if not filas or set(filas) != set(range(1, max(filas) + 1)):
        return []
    materias: list[tuple[str, int]] = []
    for numero in sorted(filas):
        _agregar(materias, *filas[numero])
    return materias


_ANIO_EN_FOLLETO = re.compile(r"(?i)^(?:(\d)\s*[º°]?|(primer|segundo|tercer|cuarto|quinto|sexto)o?)$")
_ETIQUETA_DE_FOLLETO = re.compile(
    r"(?i)^(?:(?:primer|segundo|tercer|cuarto)o?\s+(?:quarter|cuatrimestre|semestre|trimestre)|"
    r"\d\s*[º°]?\s*(?:quarter|cuatrimestre|semestre|trimestre)|anual(?:es)?|cuatrimestral(?:es)?|"
    r"\(.*\)|[-–•·]\s.*)$")
_FIN_DE_FOLLETO = re.compile(
    r"(?i)^(?:referencias|m[óo]dulo optativo|formaci[óo]n\b|los estudiantes|carrera:|t[íi]tulo:|"
    r"universidad austral|alcance|perfil|salida laboral|campo laboral|requisitos|contacto|[áa]reas$|"
    r"otr[oa]s (?:actividades|requisitos)|diplomatura de orientaci|doble titulaci)")
_CORTADO_EN = re.compile(r"(?i)\s(?:y|e|o|u|de|del|la|las|el|los|en|con|para|a|al|no)$")
_CONTINUA = re.compile(r"^(?:[a-záéíóúñ]|(?:y|e|o|u|de|del|la|las|el|los|en|con|para|a)\s)")


def _sin_duplicar(texto: str) -> str:
    """A word whose every letter is doubled ("AAÑÑOO") is one drawn twice."""
    if len(texto) >= 4 and len(texto) % 2 == 0 and texto[0::2] == texto[1::2]:
        return texto[0::2]
    return texto


def plan_folleto_columnas(ruta: str) -> list[tuple[str, int]]:
    """A brochure's plan laid out in columns of years (Austral's): a heading
    per year ("1º AÑO", "PRIMER AÑO") over its subjects, two or three years
    side by side and the next ones below them. A year's block runs from its
    heading down to the next heading of its column; its lines are its
    subjects, a line slightly indented past the block's margin, opening in
    lower case ("del Adulto", "y Hierbas") or following one cut after a
    connector ("Fundamentos de Enfermería y") going on the one before. Term
    labels ("PRIMER QUARTER"), bullets and what they wrap, remarks in
    brackets, tracks' subjects and words far to the right (a legend) are not
    subjects; a heading in capitals, the brochure's references or optional
    module end a block. Text set on its side is left out. Nothing unless the
    years run from the first without a gap."""
    import pdfplumber

    materias: list[tuple[str, int]] = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            # (Text set on its side down a margin is not the plan's.)
            palabras = [p for p in pagina.extract_words(keep_blank_chars=False, use_text_flow=False)
                        if p.get("upright", True)]
            cabezas = []
            for i, p in enumerate(palabras[:-1]):
                siguiente = palabras[i + 1]
                # (A heading drawn twice for a fake bold comes out doubled: "11°° AAÑÑOO".)
                m = _ANIO_EN_FOLLETO.match(_sin_duplicar(p["text"]))
                if m and _sin_duplicar(siguiente["text"]).upper() == "AÑO" and abs(siguiente["top"] - p["top"]) < 3:
                    anio = int(m.group(1)) if m.group(1) else _ORDINAL_DEL_ANIO[m.group(2).lower()]
                    cabezas.append({"anio": anio, "x0": p["x0"], "top": p["top"],
                                    "bottom": max(p["bottom"], siguiente["bottom"])})
            if not cabezas:
                continue
            columnas = sorted({round(c["x0"] / 40) for c in cabezas})
            xs = sorted({min(c["x0"] for c in cabezas if round(c["x0"] / 40) == k) for k in columnas})
            ancho = min((b - a for a, b in zip(xs, xs[1:])), default=pagina.width - xs[0])
            for cabeza in cabezas:
                izquierda = cabeza["x0"] - 12
                derecha = min([x - 12 for x in xs if x > cabeza["x0"] + 40] + [cabeza["x0"] + ancho - 12])
                abajo = min([c["top"] for c in cabezas if c["top"] > cabeza["top"] + 5 and abs(c["x0"] - cabeza["x0"]) < 40]
                            + [pagina.height])
                suyas = [p for p in palabras if izquierda <= p["x0"] < derecha and cabeza["bottom"] + 1 < p["top"] < abajo - 1]
                lineas: list[list[dict]] = []
                for p in sorted(suyas, key=lambda p: (p["top"], p["x0"])):
                    if lineas and abs(lineas[-1][0]["top"] - p["top"]) < 3:
                        lineas[-1].append(p)
                    else:
                        lineas.append([p])
                # A name the cell wrapped sits closer under its first line
                # than the next subject does: Psicología's "Metodología de la
                # Investigación" / "Cuantitativa" 8 points apart, subjects 10.
                saltos = [b[0]["top"] - a[0]["top"] for a, b in zip(lineas, lineas[1:])]
                paso = sorted(saltos)[len(saltos) // 2] if len(saltos) >= 4 else None
                items: list[list] = []
                margen = None
                tras_vineta = False
                anterior = None
                for linea in lineas:
                    # A gap of well over a line below the last subject leaves the list (a legend or footer follows).
                    if paso and anterior is not None and items and linea[0]["top"] - anterior > 1.8 * paso:
                        break
                    pegada = bool(paso and anterior is not None and linea[0]["top"] - anterior < 0.85 * paso)
                    anterior = linea[0]["top"]
                    # A wide gap leaves the name: what follows is a legend beside it ("Cursada").
                    linea = sorted(linea, key=lambda p: p["x0"])
                    corte = next((k for k in range(1, len(linea)) if linea[k]["x0"] - linea[k - 1]["x1"] > 40), len(linea))
                    linea = linea[:corte]
                    texto = clean_text(" ".join(p["text"] for p in linea))
                    if not texto or _ETIQUETA_DE_FOLLETO.match(texto):
                        # (What a bullet wraps onto the next line is the bullet's.)
                        tras_vineta = bool(texto) and texto[0] in "-–•·"
                        continue
                    # "Optativa" alone is a choice's place, not a subject; a
                    # remark below it ("y adaptarse según...") is not its name.
                    if re.match(r"(?i)^(?:materias\s+)?optativas?(?:\s+(?:[IVX]+|\d+|\(\d+\s*horas\)))?$", texto):
                        tras_vineta = True
                        continue
                    letras = [c for c in texto if c.isalpha()]
                    # A heading in capitals ("DOBLE TITULACIÓN ...") or the brochure's own matter ends the year.
                    if _FIN_DE_FOLLETO.match(texto) or (len(letras) >= 8 and sum(c.isupper() for c in letras) > 0.6 * len(letras)):
                        break
                    # A track's own subject ("Track BT: Análisis Genómico") is one choice, not the plan's.
                    if re.match(r"(?i)track\b", texto):
                        continue
                    x = min(p["x0"] for p in linea)
                    # (A slight indent goes on; a word far to the right is beside the list, not in it.)
                    if margen is not None and x > margen + 40:
                        continue
                    sigue = _CONTINUA.match(texto) or (margen is not None and x > margen + 4)
                    if tras_vineta and (sigue or pegada):
                        continue
                    tras_vineta = False
                    if items and (sigue or pegada or _CORTADO_EN.search(items[-1][0])):
                        items[-1][0] += " " + texto
                        continue
                    margen = x if margen is None else min(margen, x)
                    items.append([texto, cabeza["anio"]])
                for nombre, anio in items:
                    _agregar(materias, nombre, anio)
    anios = sorted({a for _, a in materias})
    if not anios or anios != list(range(1, max(anios) + 1)):
        return []
    return materias
plan_folleto_columnas.ruta = True  # type: ignore[attr-defined]


_CUATRIMESTRE_UNTREF = re.compile(r"(?i)^(primer|segundo|tercer|cuarto|quinto|sexto|s[ée]ptimo|octavo|noveno|d[ée]cimo)o?\s+cuatrimestre$")
_NUMERO_DEL_CUATRIMESTRE = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5, "sexto": 6,
                            "septimo": 7, "séptimo": 7, "octavo": 8, "noveno": 9, "decimo": 10, "décimo": 10}


def plan_untref(html: str) -> list[tuple[str, int]]:
    """UNTREF's career pages (untref.edu.ar/carrera/...): under the block
    titled "Plan de estudios", a heading per year ("Primer Año") or per term
    ("PRIMER CUATRIMESTRE", whose year is half its number, rounded up) over
    its subjects, a list or paragraphs opened by a dash. The notes that
    follow ("(*) Asignaturas optativas") or another bold heading once the
    subjects began ("Temáticas ofrecidas para el seminario optativo") end
    it; an optional subject ("(optativa)") is a choice, and the alternative
    formative paths (TFA) are activities, not subjects. A block with no
    dash nor list (Instrumentación Quirúrgica's) has a paragraph per
    subject under each term, up to "OTROS REQUERIMIENTOS"."""
    soup = BeautifulSoup(html or "", "html.parser")
    bloque = next((g for g in soup.select("div.carreras-grid")
                   if re.match(r"(?i)plan de estudios?$", _texto(g.select_one(".carreras-tit")) or "")), None)
    contenido = bloque.select_one(".content-block") if bloque else None
    materias: list[tuple[str, int]] = []
    anio = None

    def agregar(nombre: str) -> None:
        nombre = re.sub(r"^[•\-–]\s*", "", nombre)
        if not anio or re.match(r"(?i)trayectos? formativos? alternativos?", nombre) or re.search(r"(?i)\(optativa\)", nombre):
            return
        _agregar(materias, re.sub(r"\s*\(\*+\)\s*$", "", nombre), anio)

    elementos = contenido.find_all(["p", "div", "ul"], recursive=False) if contenido else []
    sin_guiones = not any(e.name == "ul" or re.match(r"^[-–•]\s", _texto(e) or "") for e in elementos)
    for elemento in elementos:
        texto = _texto(elemento)
        if elemento.name == "ul":
            for item in elemento.find_all("li"):
                agregar(_texto(item))
            continue
        if not texto:
            continue
        if texto.startswith("("):
            break
        cuatrimestre = _CUATRIMESTRE_UNTREF.match(texto)
        if cuatrimestre:
            anio = (_NUMERO_DEL_CUATRIMESTRE[cuatrimestre.group(1).lower()] + 1) // 2
            continue
        if anio_de(texto):
            anio = anio_de(texto)
            continue
        if re.match(r"^[-–•]\s", texto):
            agregar(texto)
            continue
        if re.match(r"(?i)otros requ(?:isitos|erimientos)\b", texto):
            break
        # (A plain paragraph is a subject only in a block of plain paragraphs,
        # and not a bold heading nor a sentence.)
        if sin_guiones and anio and not elemento.find(["b", "strong"]) and len(texto) < 120 \
                and not texto.endswith("."):
            agregar(texto)
            continue
        if materias:
            break
    return materias


_PALABRA_CON_CAJA = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]+)</word>')
_FIN_DEL_ANEXO_UNTREF = re.compile(r"(?i)^(?:otros requisitos|observaciones)\b")


def plan_untref_anexo(cajas: str) -> list[tuple[str, int]]:
    """UNTREF's plans as the Ministry's annex prints them (``-bbox-layout``):
    a table "COD  ASIGNATURA  REGIMEN ..." under "PRIMER CUATRIMESTRE" ...
    headings, each row's name centred on its row and wrapped over as many
    lines as it needs, above and below the line of its code and its
    "Cuatrimestral" ("Introducción a la" / "592 Problemática del Mundo" /
    "Contemporáneo"). Nearness cannot tell whose a line is ("Introducción a
    la" sits as near the row above), so each row takes, in order, the next
    lines whose middle is the row's own; the last row of a page may end on
    its own line, its cell going on over the page, and a page's first rows
    are of the term the page before ended in. The lines under a page's last
    row, one below the other, start the name of the next page's first row
    ("Seminario de Investigación" / "167 Integrada", Geografía's
    complementation). Any other line no row takes gives nothing. "OTROS REQUISITOS" (the languages, of no term) ends it;
    choices and the formative paths (TFA) are not subjects."""
    materias: list[tuple[str, int]] = []
    # (A term goes on over the page, and so may a name.)
    anterior = None
    arrastre: list[tuple[float, str]] = []
    for contenido in re.findall(r"<page\b.*?</page>", cajas or "", re.S):
        palabras = [(float(x0), float(y0), float(x1), float(y1), clean_text(unescape(t)))
                    for x0, y0, x1, y1, t in _PALABRA_CON_CAJA.findall(contenido)]
        cabeza, techo = next(((x0, y1) for x0, _, _, y1, t in palabras if t == "ASIGNATURA"), (None, None))
        regimenes = [(x0, (y0 + y1) / 2) for x0, y0, _, y1, t in palabras if t in ("Cuatrimestral", "Anual")]
        if cabeza is None or not regimenes:
            continue
        regimen = min(x for x, _ in regimenes)
        lineas: dict[float, list[tuple[float, str]]] = {}
        enteras: dict[float, list[tuple[float, str]]] = {}
        for x0, y0, x1, y1, t in palabras:
            enteras.setdefault(round((y0 + y1) / 2, 1), []).append((x0, t))
            # The name's column: left of the term, and not the code ("217/25" / "9").
            if x1 <= regimen + 1 and not (x0 < cabeza - 10 and re.fullmatch(r"[\d/]+", t)):
                lineas.setdefault(round((y0 + y1) / 2, 1), []).append((x0, t))
        # A term's heading may run past the names' column (a table without
        # codes, Resolución de Conflictos'): it is read on its whole line.
        for y, l in enteras.items():
            if y in lineas and _CUATRIMESTRE_UNTREF.match(" ".join(t for _, t in sorted(l))):
                lineas[y] = l
        textos = sorted((y, " ".join(t for _, t in sorted(l))) for y, l in lineas.items())
        fin = next((y for y, t in textos if _FIN_DEL_ANEXO_UNTREF.match(t)), math.inf)
        filas = sorted(y for _, y in regimenes if y < fin)
        if not filas:
            return [] if arrastre else materias
        titulos, nombres = [], []
        for y, texto in textos:
            cuatrimestre = _CUATRIMESTRE_UNTREF.match(texto)
            if cuatrimestre:
                titulos.append((y, (_NUMERO_DEL_CUATRIMESTRE[cuatrimestre.group(1).lower()] + 1) // 2))
            # (The header above the first row -- near it on a page that goes on
            # with the term before, UNAHUR's -- and the degree a part leads to.)
            elif max(filas[0] - 30, techo) < y < fin and not re.match(r"(?i)t[íi]tulos?:|carga horaria", texto):
                nombres.append((y, texto))
        for fila in filas:
            anio = next((a for y, a in reversed(titulos) if y < fila), anterior)
            if anio is None:
                return []
            # Lines one below the other, from the first not taken.
            seguidas = 1
            while seguidas < len(nombres) and 10 < nombres[seguidas][0] - nombres[seguidas - 1][0] < 13:
                seguidas += 1
            n = next((n for n in range(1, seguidas + 1)
                      if abs(sum(y for y, _ in nombres[:n]) / n - fila) < 1.5), None) if nombres else None
            if n is None and nombres and fila == filas[-1]:
                n = next((n for n in range(1, seguidas + 1) if abs(nombres[n - 1][0] - fila) < 1.5), None)
            if n is None:
                return []
            tomadas = arrastre + nombres[:n]
            arrastre = []
            del nombres[:n]
            nombre = " ".join(t for _, t in tomadas)
            if not re.match(r"(?i)trayectos? formativos? alternativos?|seminario electivo", nombre):
                _agregar(materias, nombre, anio)
        if nombres and fin == math.inf and nombres[0][0] > filas[-1] + 1.5 \
                and all(10 < b[0] - a[0] < 13 for a, b in zip(nombres, nombres[1:])):
            arrastre, nombres = nombres, []
        if nombres:
            return []
        if fin < math.inf:
            break
        anterior = titulos[-1][1] if titulos else anterior
    return [] if arrastre else materias


plan_untref_anexo.cajas = True  # type: ignore[attr-defined]


_FILA_FCV = re.compile(r"^(?P<antes>.*?)\s{2,}(?:Obligatoria|Optativa)\s+(?:Cuatrimestral|Anual|Bimestral)\s+\d+\s*horas")


def plan_fcv_unlp(texto_con_columnas: str) -> list[tuple[str, int]]:
    """UNLP Veterinarias' plan sheet (``-layout``): under "PRIMER AÑO" …
    headings, a row per subject, its name and then "Obligatoria
    Cuatrimestral 70 horas", the term ("Primer" / "cuatrimestre") in the
    left margin. A name the cell wrapped sits on lines of its own above and
    below a row with none ("Infectología, zoonosis y enfermedades exóticas
    y" / "emergentes"): they are that row's. A yearly subject printed in
    both terms is one; "Microbiología l" is its roman "I"."""
    margen = re.compile(r"(?i)^\s*(?:primer|segundo)?\s*(?:cuatrimestre)?\s*$")
    materias: list[tuple[str, int]] = []
    anio = None
    filas: list[list] = []
    suelta: list[str] = []
    for linea in texto_con_columnas.splitlines():
        cabeza = re.match(r"(?i)^\s*(primer|segundo|tercer|cuarto|quinto|sexto)o?\s+a[ñn]o\s*$", linea)
        if cabeza:
            anio, suelta = _ORDINAL_DEL_ANIO[cabeza.group(1).lower()], []
            continue
        if not anio:
            continue
        fila = _FILA_FCV.match(linea)
        if fila:
            nombre = re.sub(r"(?i)^\s*(?:primer|segundo)?\s*(?:cuatrimestre)?\s{2,}", "", fila.group("antes")).strip()
            filas.append([" ".join(suelta + [nombre]).strip(), anio, not nombre])
            suelta = []
            continue
        texto = re.sub(r"(?i)^\s*(?:primer|segundo|cuatrimestre)\s{2,}", "", linea).strip()
        if not texto or margen.match(linea) or re.match(r"(?i)asignatura|carga horaria|plan de estudios|[….]{5,}|\d{4} \d{3}", texto):
            continue
        # A line below a row the name left empty ends that name; one above a row starts the next.
        if filas and filas[-1][2] and filas[-1][1] == anio and not suelta:
            filas[-1][0] += " " + texto
            filas[-1][2] = False
        else:
            suelta.append(texto)
    for nombre, anio, _ in filas:
        _agregar(materias, re.sub(r"\bll\b", "II", re.sub(r"\s+l$", " I", nombre)), anio)
    return materias


_FILA_UNAHUR_TABLA = re.compile(r"^\s*(\d)\s+[A-Z]{2,4}\s+(\d{1,2})\s+(?:(\S.*?)\s{2,})?[CAB]\s+\d")
# (Nutrición's: no year column, the year a heading "1° Año" over the rows.)
# (A row may end at its length, its hours on the next line: Nutrición's 28.)
_FILA_UNAHUR_SIN_ANIO = re.compile(r"^\s*()(\d{1,2})\s+(?:(\S.*?)\s{2,})?[CAB](?:\s+\d|\s*$)")


def plan_unahur_tabla(texto_con_columnas: str) -> list[tuple[str, int]]:
    """UNAHUR's plan documents of 2025 and 2026 ("Plan de Estudios: ...",
    ``-layout``): a table "Año | Campo | Nro | ASIGNATURA | C/A | hours",
    a row per subject ("2 CFB 9 Redes de computadoras C 4 64 61 125 5").
    A name the cell wrapped is centred on its row: its lines sit above and
    below a row left without one ("Introducción a lógica y problemas" /
    "1 CFB 2 C 4 ..." / "computacionales"), or above a row that holds the
    rest. Nothing unless the numbers run
    from 1 without a gap."""
    filas: dict[int, list] = {}
    arriba: list[str] = []
    falta_abajo = None
    anio = None
    for linea in texto_con_columnas.splitlines():
        cabeza = re.match(r"^\s*(\d)\s*[°º]\s*A[ñn]o\s*$", linea)
        if cabeza:
            anio, arriba = int(cabeza.group(1)), []
            continue
        fila = _FILA_UNAHUR_TABLA.match(linea) or (anio and _FILA_UNAHUR_SIN_ANIO.match(linea))
        if fila:
            nombre = (fila.group(3) or "").strip()
            numero = int(fila.group(2))
            if numero not in filas:
                # (Or its first line above a row that holds the rest: Ciberseguridad's.)
                filas[numero] = [" ".join(arriba + ([nombre] if nombre else [])), int(fila.group(1) or anio)]
                falta_abajo = filas[numero] if not nombre else None
            arriba = []
            continue
        texto = linea.strip()
        if re.match(r"TOTAL DE LA CARRERA", texto):
            break
        # (The rest of a name beside the hours its row left for this line.)
        if falta_abajo is not None and re.match(r"^[^\W\d_][^\d]*?\s{2,}\d", texto):
            falta_abajo[0] += " " + re.split(r"\s{2,}", texto)[0]
            falta_abajo = None
            continue
        # The table's head ("Camp", "Sema"/"nal", "HS."), a total, a term or a
        # page's number ends what was gathered above. ("Regional" ends in "nal" too.)
        cabecera = re.search(r"TOTAL|ASIGNATURA|HS\.|^Añ|CUATRIMESTRE|Unidad curricular|^(?:Camp|Sema|Total|nal|o)\b.{0,12}$|^\d+$", texto)
        if not texto or cabecera or re.search(r"\d", texto):
            arriba = [] if cabecera else arriba
            continue
        if falta_abajo is not None:
            falta_abajo[0] += " " + texto
            falta_abajo = None
        else:
            arriba.append(texto)
    if not filas or set(filas) != set(range(1, max(filas) + 1)) or any(not n for n, _ in filas.values()):
        return []
    materias: list[tuple[str, int]] = []
    for numero in sorted(filas):
        _agregar(materias, *filas[numero])
    return materias


# (The code a number, "0279", or a letter, "B" (Zootecnista's); "obligatorio" too.)
_FILA_UNSADA = re.compile(r"^\s*(\d)\s+\d\s*[°º]\s+[A-Z]{1,4}\s+(?:\d{3,4}|[A-Z]{1,2})\s+(?:(\S.*?)\s+)?"
                          r"((?i:obligatori[oa]|optativ[oa]|electiv[oa]))\b")


def plan_unsada(texto_con_columnas: str) -> list[tuple[str, int]]:
    """UNSAdA's plan sheets ("Plan de estudios | <carrera>", ``-layout``):
    a table "Año | Cuatrim. | Depto. | Código | Nombre de la asignatura |
    Carácter | hours", a row per subject, a long name centred on its row (a
    line above and one below a row left without it). The sheet states how
    many compulsory subjects the plan has ("8. Cantidad de asignaturas
    obligatorias: 19"): nothing unless the compulsory rows are as many. An
    elective's slot ("Electiva NFG (*)") is not a subject."""
    declarada = re.search(r"(?i)cantidad de asignaturas obligatorias\s*\n?\s*(\d+)", texto_con_columnas)
    filas: list[list] = []
    arriba: list[str] = []
    falta_abajo = None
    abajo = 0
    for linea in texto_con_columnas.splitlines():
        fila = _FILA_UNSADA.match(linea)
        if fila:
            nombre = (fila.group(2) or "").strip()
            filas.append([" ".join(arriba + ([nombre] if nombre else [])), int(fila.group(1)), fila.group(3)])
            # A name centred on a row without it takes as many lines below as
            # above ("Enfoques" / "Pedagógicos" / row / "Aplicados a la" /
            # "Fonoaudiología"); one cut after a connector goes on one line
            # below ("Gestión de Servicios Sanitarios y").
            abajo = len(arriba) if not nombre else (1 if _CORTADO_EN.search(nombre) else 0)
            falta_abajo = filas[-1] if abajo else None
            arriba = []
            continue
        texto = linea.strip()
        if not texto or re.search(r"\d|Total|Carga horaria|Nombre de la|Carrera:|T[íi]tulo:|\(1° o 2°\)", texto):
            arriba = []
            continue
        if falta_abajo is not None:
            falta_abajo[0] += " " + texto
            abajo -= 1
            falta_abajo = falta_abajo if abajo > 0 else None
        else:
            arriba.append(texto)
    obligatorias = [f for f in filas if f[2].lower().startswith("obligatori")]
    if not declarada or len(obligatorias) != int(declarada.group(1)) or any(not n for n, _, _ in filas):
        return []
    materias: list[tuple[str, int]] = []
    for nombre, anio, caracter in obligatorias:
        if re.match(r"(?i)electiva\b", nombre):
            continue
        _agregar(materias, re.sub(r"\s*\(\*+\)\s*$", "", nombre), anio)
    return materias
plan_unsada.respaldo = True  # type: ignore[attr-defined]


_ANIO_DE_TABLA = {"primer": 1, "primero": 1, "segundo": 2, "tercer": 3, "tercero": 3, "cuarto": 4, "quinto": 5, "sexto": 6}
_PLAN_ANTERIOR = re.compile(r"(?i)transici[óo]n|plan(?: de estudios?)?\s*(?:19|20)\d\d\b|plan anterior")


def plan_tablas_por_anio(html: str) -> list[tuple[str, int]]:
    """A page whose current plan is tables headed by "Primer Año", "Segundo
    Año" … one column per year (IUA's faculties), or one table per year and
    term ("PRIMER AÑO – PRIMER CUATRIMESTRE"). Only the tables before the
    page's next heading naming a transition or an older plan are read: the
    page keeps the plans it replaced below the current one. A table with no
    year in its head, or a cell that is not a name, ends nothing: it is left
    out. Empty when the page has no such table."""
    soup = BeautifulSoup(html or "", "html.parser")
    cuerpo = soup.find("article") or soup.find("main") or soup
    # The degree's own name closes the table of some pages ("Contador Público").
    titulo = comparison_key(re.split(r"\s+[–|-]\s+", soup.title.get_text(" ", strip=True))[0]) if soup.title else ""
    materias: list[tuple[str, int]] = []
    vistas_tablas = 0
    for el in cuerpo.find_all(["h1", "h2", "h3", "h4", "table"]):
        if el.name != "table":
            if vistas_tablas and _PLAN_ANTERIOR.search(el.get_text(" ", strip=True)):
                break
            continue
        filas = el.find_all("tr")
        if not filas:
            continue
        cabecera = [c.get_text(" ", strip=True) for c in filas[0].find_all(["td", "th"])]
        anios: list[int | None] = []
        for celda in cabecera:
            m = re.match(r"(?i)\s*(\w+)\s+a[ñn]o\b", celda)
            anios.append(_ANIO_DE_TABLA.get(comparison_key(m.group(1))) if m else None)
        if not any(anios):
            continue
        vistas_tablas += 1
        for fila in filas[1:]:
            for columna, celda in enumerate(fila.find_all(["td", "th"])):
                anio = anios[columna] if columna < len(anios) else None
                nombre = re.sub(r"\s*\(\*+\)\s*$|\s*\*+\s*$", "", " ".join(celda.get_text(" ", strip=True).split()))
                if re.fullmatch(r"(?i)\d+\s*[º°o]?\s*semestre|\d+\s*[º°o]?\s*cuatrimestre", nombre):
                    continue
                if anio and nombre and re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3}", nombre) \
                        and comparison_key(nombre) != titulo:
                    _agregar(materias, nombre, anio)
    return materias


def plan_up_semestres(html: str) -> list[tuple[str, int]]:
    """Palermo's one-year postdegree plan, written as "Primer semestre" and
    "Segundo semestre" over short lists of names (Escribanía): the whole plan
    is the names under both headings, up to the line that gives the degree.
    A page that does not print both headings is not read."""
    soup = BeautifulSoup(html or "", "html.parser")
    for etiqueta in soup(["script", "style"]):
        etiqueta.decompose()
    lineas = [clean_text(t) for t in soup.get_text("\n").split("\n")]
    lineas = [t for t in lineas if t]
    # A heading may be split over two lines ("Primer" / "semestre").
    unidas: list[str] = []
    i = 0
    while i < len(lineas):
        if re.fullmatch(r"(?i)(primer|segundo)", lineas[i]) and i + 1 < len(lineas) \
                and re.fullmatch(r"(?i)semestre", lineas[i + 1]):
            unidas.append(f"{lineas[i]} semestre")
            i += 2
            continue
        unidas.append(lineas[i])
        i += 1
    materias: list[tuple[str, int]] = []
    semestres = 0
    dentro = False
    for linea in unidas:
        if re.fullmatch(r"(?i)(primer|segundo) semestre", linea):
            semestres += 1
            dentro = True
            continue
        if dentro and re.match(r"(?i)los graduados|ver m[aá]s|contenidos acad", linea):
            break
        if dentro and re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3}", linea):
            _agregar(materias, linea, 1)
    return materias if semestres == 2 else []


_CONECTOR_FINAL = re.compile(r"(?i)(?:\b(?:de|del|la|las|los|y|e|en|a|con|para|por)|[(-])$")


def plan_um_filas(texto: str) -> list[tuple[str, int]]:
    """Universidad de Mendoza's health-faculty plan sheets (``-layout``
    text): a row per subject that opens with its year ("1°", "2º"), its term,
    its code ("K12", "Od-03", "Nu05"), then its name and its hours. A name the
    cell wrapped has its pieces in the lines above and below the row, at the
    name's column: they go with the row that is missing them (an empty name,
    a connector or an open bracket at its end), the one above first. A row
    whose name stays empty makes the sheet unreadable."""
    lineas = texto.splitlines()
    fila = re.compile(r"^(\s*)(\d)\s*[°º]\s+(?:\S+\s+){0,3}?([A-Za-z]{1,3}-?\d{1,3})\s{2,}(.*)$")
    filas: list[dict] = []
    columna = None
    for i, linea in enumerate(lineas):
        m = fila.match(linea)
        if not m:
            continue
        resto = m.group(4)
        # The name is what comes before the first run of spaces that precedes the hours.
        partes = re.split(r"\s{3,}", resto.strip())
        nombre = partes[0] if partes and not re.fullmatch(r"[\d\s.,-]*", partes[0]) else ""
        if nombre:
            columna = linea.index(nombre, linea.index(m.group(3)) + len(m.group(3)))
        filas.append({"i": i, "anio": int(m.group(2)), "nombre": clean_text(nombre),
                      "cod": linea.index(m.group(3), len(m.group(1)))})
    if not filas or columna is None:
        return []
    es_fila = {f["i"] for f in filas}

    def pieza(j: int, codigo: int) -> str | None:
        if j < 0 or j >= len(lineas) or j in es_fila:
            return None
        linea = lineas[j]
        # At or past the column of the row's code, where the names are.
        if not linea.strip() or len(linea) - len(linea.lstrip()) < codigo:
            return None
        cuerpo = clean_text(linea)
        if re.search(r"\s{3,}", linea.strip()) or not re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3}", cuerpo):
            return None
        # (A rule of the plan, not a piece of a name.)
        if re.match(r"(?i)(?:para|el|la|los|las|entre|a[nñ]o|c[oó]digo)\b.{20,}", cuerpo) and len(cuerpo) > 45:
            return None
        return cuerpo

    usadas: set[int] = set()
    materias: list[tuple[str, int]] = []
    for f in filas:
        nombre = f["nombre"]
        incompleto = not nombre or _CONECTOR_FINAL.search(nombre) or nombre.count("(") > nombre.count(")")
        arriba = pieza(f["i"] - 1, f["cod"]) if f["i"] - 1 not in usadas else None
        if arriba and (not nombre or incompleto):
            nombre = clean_text(f"{arriba} {nombre}")
            usadas.add(f["i"] - 1)
            incompleto = _CONECTOR_FINAL.search(nombre) or nombre.count("(") > nombre.count(")")
        if not nombre or incompleto or f["nombre"] == "":
            abajo = pieza(f["i"] + 1, f["cod"])
            if abajo and (f["i"] + 1) not in usadas:
                nombre = clean_text(f"{nombre} {abajo}")
                usadas.add(f["i"] + 1)
        if not nombre or _CONECTOR_FINAL.search(nombre) or nombre.count("(") > nombre.count(")"):
            return []
        nombre = re.sub(r"(?i)\s*\((?:promocional|anual|cuatrimestral)\)\s*$", "", nombre)
        _agregar(materias, nombre, f["anio"])
    return desde_el_primero(materias)


def plan_um_vinetas(texto: str) -> list[tuple[str, int]]:
    """Universidad de Mendoza's tecnicatura sheets: a heading per year
    ("1.º AÑO") over two columns of bullets, the first term's and the
    second's. Every bullet is a subject of that year; a line without a
    bullet is not read."""
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in texto.splitlines():
        cabecera = re.match(r"^\s*(\d)\s*\.?\s*[º°o]?\s*A[ÑN]O\b", linea)
        if cabecera:
            anio = int(cabecera.group(1))
            continue
        # The last year is headed by its stage, not by its number.
        if anio and re.match(r"^\s*PR[ÁA]CTICA FINAL SUPERVISADA\s*$", linea):
            anio += 1
            continue
        if re.match(r"^\s*INFORMACI[ÓO]N Y S[ÍI]NTESIS", linea):
            break
        if anio and "•" in linea:
            for pedazo in linea.split("•")[1:]:
                _agregar(materias, pedazo, anio)
    return desde_el_primero(materias)


def plan_umendoza_todos(texto: str) -> list[tuple[str, int]]:
    """Each of the UMendoza's plan sheets in the way it is written."""
    return plan_umendoza(texto) or plan_um_filas(texto) or plan_um_vinetas(texto)


plan_umendoza_todos.respaldo = True  # type: ignore[attr-defined]  # the general reader after these


def plan_ucu(html: str) -> list[tuple[str, int]]:
    """The UCU's career pages: under "Plan de estudios" a heading per year
    ("Primer Año") over its terms ("Primer cuatrimestre", "Segundo
    cuatrimestre"), each a run of short lines, one subject each. The lists
    under "Optativas" are the choices offered, not the plan's subjects, and
    are left out; a line of prose or a heading that is neither a year nor a
    term ends the plan."""
    soup = BeautifulSoup(html or "", "html.parser")
    for etiqueta in soup(["script", "style", "nav", "header", "footer"]):
        etiqueta.decompose()
    lineas = [clean_text(t) for t in soup.get_text("\n").split("\n")]
    lineas = [t for t in lineas if t]
    try:
        inicio = next(i for i, t in enumerate(lineas) if re.fullmatch(r"(?i)plan de estudios?", t))
    except StopIteration:
        return []
    materias: list[tuple[str, int]] = []
    anio, optativas = None, False
    for linea in lineas[inicio + 1:]:
        if re.fullmatch(r"(?i)(?:primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o", linea):
            anio, optativas = anio_de(linea), False
            continue
        if re.fullmatch(r"(?i)(?:primer|segundo)\s+cuatrimestre:?", linea):
            optativas = False
            continue
        if re.fullmatch(r"(?i)(?:optativas?|opcional(?:es)?):?", linea):
            optativas = True
            continue
        if anio is None:
            continue
        # The plan ends at its next heading: a long line, or one that closes with a colon.
        if len(linea) > 90 or linea.endswith(":") or re.match(r"(?i)(?:facultad|escuela|departamento) de\b|(?:elegir|solicit[aá]|consult[aá]|complet[aá])\b|(?:perfil|t[íi]tulo|alcances|requisitos|salida|contacto|consultas|solicit[áa]|duraci[óo]n|modalidad\b|sede|inscrip)", linea):
            break
        if not optativas:
            _agregar(materias, linea, anio)
    return desde_el_primero(materias)


_ANIO_UDA = re.compile(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o")


def plan_uda(html: str) -> list[tuple[str, int]]:
    """The UDA's career pages: a heading per year ("PRIMER AÑO") over its
    terms ("PRIMER SEMESTRE", "ASIGNATURA ANUAL"), each subject a numbered
    line ("7. Estadística*"). A page that prints a plan more than once (the
    old one and "Plan de estudio 2026") is read in its last: the newest. The
    plan ends at the line of the degree ("TÍTULO DE GRADO: …"); the
    intermediate degree's line, in the middle of it, does not end it."""
    soup = BeautifulSoup(html or "", "html.parser")
    for etiqueta in soup(["script", "style", "nav", "header", "footer"]):
        etiqueta.decompose()
    lineas = [clean_text(t) for t in soup.get_text("\n").split("\n")]
    lineas = [t for t in lineas if t]
    primeros = [i for i, t in enumerate(lineas) if re.fullmatch(r"(?i)primer a[ñn]o", t)]
    if not primeros:
        return []
    materias: list[tuple[str, int]] = []
    # (Criminalística's page: a panel per year, its subjects the list under a "Materias" heading.)
    anio = None
    impresos: list[list[tuple[str, int]]] = []
    for elemento in soup.find_all(True):
        texto = clean_text(elemento.get_text(" ")) if elemento.name in ("button", "h4", "h5", "a", "span") else ""
        if re.fullmatch(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o", texto):
            # (The page prints the plan twice, the old one and the newest: a year back is the new print.)
            if anio and anio_de(texto) < anio:
                impresos.append(materias)
                materias = []
            anio = anio_de(texto)
        elif elemento.name == "h5" and re.fullmatch(r"(?i)materias", texto) and anio:
            lista = elemento.find_next_sibling()
            if lista is not None and lista.name in ("ol", "ul"):
                for item in lista.find_all("li"):
                    _agregar(materias, clean_text(item.get_text(" ")), anio)
    if materias:
        # (Printed twice with different subjects, which one is the plan is not known.)
        if any({n for n, _ in otro} != {n for n, _ in materias} for otro in impresos):
            return []
        return desde_el_primero(materias)
    anio = None
    # A licenciatura prints its intermediate degree as "Título de pregrado: …" at
    # the end of the third year: only the line with no year after it ends the plan.
    anios = [i for i, t in enumerate(lineas) if _ANIO_UDA.fullmatch(t)]
    for i, linea in enumerate(lineas[primeros[-1]:], primeros[-1]):
        if re.match(r"(?i)t[íi]tulo (?:de grado|de pregrado|universitario|final)\b|t[íi]tulo:", linea):
            if anios[-1] > i:
                continue
            break
        cabecera = re.fullmatch(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o", linea)
        if cabecera:
            anio = anio_de(linea)
            continue
        fila = re.match(r"^(\d{1,2})\s*\.\s*(\S.*)$", linea)
        if fila and anio:
            _agregar(materias, re.sub(r"\s*\*+\s*$", "", fila.group(2)), anio)
    if not materias:
        materias = _plan_uda_sin_numerar(lineas, primeros[-1])
    return desde_el_primero(materias)


def _plan_uda_sin_numerar(lineas: list[str], inicio: int) -> list[tuple[str, int]]:
    """The UDA's complementation cycles: the subjects are bare lines under
    each year heading, up to the "Modular"/"CURSADO …" line. The page states
    how many subjects the career has ("8 materias"): a plan that does not
    add up to it is not read."""
    declaradas = {int(m.group(1)) for t in lineas if (m := re.fullmatch(r"(\d{1,2}) materias", t))}
    materias: list[tuple[str, int]] = []
    anio = None
    ultimo = max((i for i, t in enumerate(lineas) if _ANIO_UDA.fullmatch(t)), default=inicio)
    for i, linea in enumerate(lineas[inicio:], inicio):
        if re.match(r"(?i)(modular|cursado|la carrera|informes|sede|consultas|condici|ingreso)", linea):
            break
        # A licenciatura's: its terms' headings, and its degrees' lines (the intermediate one mid-plan).
        if re.match(r"(?i)t[íi]tulo (?:de )?(?:pre)?grado\b", linea):
            if ultimo > i:
                continue
            break
        if re.fullmatch(r"(?i)(?:(?:primer|segundo) (?:cuatrimestre|semestre)|(?:asignatura )?anual(?:es)?)", linea):
            continue
        cabecera = re.fullmatch(r"(?i)(primer|segundo|tercer|cuarto|quinto|sexto)\s+a[ñn]o", linea)
        if cabecera:
            anio = anio_de(linea)
        elif anio:
            _agregar(materias, linea, anio)
    return materias if len(declaradas) == 1 and len(materias) in declaradas else []


def plan_ucsf(html: str) -> list[tuple[str, int]]:
    """The UCSF's career pages, year by year, where a long name is printed as
    two bullets ("– Administración de las" / "– Organizaciones
    Agropecuarias"): a name that ends in a connector goes on in the next of
    the same year."""
    unidas: list[tuple[str, int]] = []
    pendiente: tuple[str, int] | None = None
    for nombre, anio in plan_texto_por_anio(html):
        if pendiente and pendiente[1] == anio:
            nombre = f"{pendiente[0]} {nombre}"
        pendiente = None
        if _CONECTOR_FINAL.search(nombre):
            pendiente = (nombre, anio)
            continue
        unidas.append((nombre, anio))
    return desde_el_primero(unidas) if pendiente is None else []


def plan_unvime(html: str) -> list[tuple[str, int]]:
    """The UNViMe's career pages (Elementor nested tabs): a tab per year
    ("1° Año", "2°", …) and, in the same order, a panel whose lines are the
    year's subjects, each after a "#" bullet. Tabs and panels must be as
    many as each other."""
    soup = BeautifulSoup(html or "", "html.parser")
    for contenedor in soup.select(".e-n-tabs"):
        titulos = [anio_de(_texto(t)) or (int(m.group(1)) if (m := re.match(r"\s*(\d)\s*[°º]", _texto(t))) else None)
                   for t in contenedor.select(".e-n-tabs-heading > .e-n-tab-title")]
        paneles = contenedor.select(".e-n-tabs-content > div")
        if not titulos or len(titulos) != len(paneles) or None in titulos:
            continue
        materias: list[tuple[str, int]] = []
        for anio, panel in zip(titulos, paneles):
            for linea in panel.get_text("\n").split("\n"):
                linea = clean_text(linea)
                if linea and linea != "#" and re.search(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3}", linea):
                    _agregar(materias, linea.rstrip("."), anio)
        if materias:
            return desde_el_primero(materias)
    return []


_COLUMNA_DE_CURSOS = re.compile(r"(?i)^(?:cursos?|asignaturas?|materias?)$")
# A row that holds a place for a choice: "Curso Electivo 1", "Electiva 2",
# "Créditos en Historia de la Música", the "Complementaria" of an orientation.
_LUGAR_A_ELEGIR = re.compile(r"(?i)^(?:(?:curso|asignatura|materia)s?\s+)?(?:electiv|optativ)|^cr[ée]ditos\s+en\b"
                             r"|^complementaria$")


def _lo_que_la_precede(tabla: Tag) -> str:
    """The words between a table and the one before it: its heading."""
    partes: list[str] = []
    for texto in tabla.find_all_previous(string=True):
        if texto.find_parent("table") not in (None, tabla):
            break
        partes.append(texto.strip())
        if sum(map(len, partes)) > 300:
            break
    return " ".join(reversed([p for p in partes if p]))


def plan_unq_cursos(html: str) -> list[tuple[str, None]]:
    """UNQ's plans by cycles and núcleos, without years: a table per núcleo
    ("Cursos Básicos del Ciclo Inicial", "Otros requisitos curriculares")
    with a column of courses and one of credits, and its total row. The
    obligatory tables are the plan; a table, or the rows after a heading
    inside one ("Asignaturas Electivas"), of electives is a pool to choose
    from and is left out, and so are the rows that hold a choice's place
    ("Curso Electivo 1").

    Nothing is read when the page cannot be taken whole: a table whose
    rows' credits do not add up to its total is a pool presented as a list
    (Arquitectura Naval's complementary courses: 108 credits listed, 48
    taken); a page with an orientation has its own pool or alternatives
    (Comunicación Social's two); and a table without its heading row is the
    plan going on where the columns are not known (Informática's from the
    sixth term)."""
    leidas: list[tuple[str, int]] = []
    for tabla in BeautifulSoup(html or "", "html.parser").find_all("table"):
        filas = [[_texto(c) for c in fila.find_all(["td", "th"])] for fila in tabla.find_all("tr")]
        filas = [celdas for celdas in filas if any(celdas)]
        if not filas:
            continue
        encabezado = [c.replace("A signatura", "Asignatura") for c in filas[0]]
        if re.search(r"(?i)\borientaci[óo]n\b", _lo_que_la_precede(tabla)[-150:]):
            return []
        cursos = next((i for i, c in enumerate(encabezado) if _COLUMNA_DE_CURSOS.match(c)), None)
        creditos = next((i for i, c in enumerate(encabezado) if re.match(r"(?i)cr[ée]ditos", c)), None)
        if cursos is None or creditos is None:
            if re.search(r"\d", " ".join(encabezado)) and not re.search(r"(?i)total|cr[ée]ditos", encabezado[0]) \
                    or re.fullmatch(r"(?i)\S+\s+(?:cuatrimestre|semestre|a[ñn]o)", encabezado[0]):
                return []
            continue
        # ("Tres cursos, a elegir de las áreas listadas a continuación".)
        if re.search(r"(?i)electiv|optativ|a elegir", _lo_que_la_precede(tabla)[-150:]):
            continue
        suma, nombres, total, electivas = 0, [], None, False
        for celdas in filas[1:]:
            if any(re.match(r"(?i)(?:sub)?total(?:es)?\b", c) for c in celdas):
                total = [int(re.sub(r"\s", "", c)) for c in celdas if re.fullmatch(r"\d[\d\s]{0,3}", c)]
                continue
            llenas = [c for c in celdas if c]
            # A row of one cell is a heading inside the table; the electives
            # after "Núcleo Electivo" run past its "Mención: ..." headings to
            # the next obligatory one ("Otros requisitos").
            if len(llenas) == 1:
                if re.search(r"(?i)electiv|optativ", llenas[0]):
                    electivas = True
                elif re.search(r"(?i)obligatori|requisito|b[áa]sic|orientad|formaci[óo]n general", llenas[0]):
                    electivas = False
                continue
            if electivas or not celdas[cursos]:
                continue
            if len(celdas) != len(encabezado) or not re.fullmatch(r"\d{1,2}", celdas[creditos]):
                return []
            suma += int(celdas[creditos])
            nombres.append(celdas[cursos])
        if total is not None and suma not in total:
            return []
        for nombre in nombres:
            if not _LUGAR_A_ELEGIR.search(nombre):
                # (_agregar keeps a subject with its year; these have none.)
                _agregar(leidas, nombre, -1)
    return [(nombre, None) for nombre, _ in leidas]


_ENCABEZADO_PERIO = re.compile(r"(?i)^(materias?\b|(primer|segundo|tercer)\s+(bimestre|cuatrimestre)$|optativa\b)")


def plan_perio_unlp(html: str) -> list[tuple[str, int]]:
    """UNLP Periodismo's "Asignaturas ..." page of a tecnicatura: a heading
    per year ("Primer año"), its term headings ("Primer cuatrimestre",
    "Materias Obligatorias de cursada cuatrimestral") and a subject per line,
    up to the share links. The "Tramo inicial" (an entry workshop outside the
    years) and the optatives to choose ("Optativa 1", "Optativa I: A/B") are
    not taken; a plan with a ciclo in place of a year is not read."""
    soup = BeautifulSoup(html or "", "html.parser")
    contenido = soup.select_one("article") or soup
    lineas = [clean_text(l) for l in contenido.get_text("\n").split("\n") if clean_text(l)]
    inicio = next((i for i, l in enumerate(lineas) if re.match(r"(?i)^asignaturas\b", l)), None)
    if inicio is None:
        return []
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in lineas[inicio:]:
        if linea.lower() == "facebook":
            break
        if re.match(r"(?i)^(tramo inicial|primer ciclo|segundo ciclo|tercer ciclo)$", linea):
            if "ciclo" in linea.lower():
                return []
            anio = None
            continue
        nuevo = anio_de(linea)
        if nuevo:
            anio = nuevo
        elif anio and not _ENCABEZADO_PERIO.match(linea):
            _agregar(materias, linea, anio)
    return desde_el_primero(materias)


_ANIO_UNAM = re.compile(r"(?i)^\s*(primer|segundo|tercer|cuarto|quinto)\s+a[ñn]o\s*$")
_CODIGO_UNAM = re.compile(r"^\s*(\d)\.(\d{1,2})\b\s*(.*)$")
_DATOS_UNAM = re.compile(r"(?:^|\s{2,})[LRP](?:-[LRP])*\s{2,}.*$")


def plan_unam_codigos(texto: str) -> list[tuple[str, int]]:
    """UNaM's plan PDFs (Tecnicatura en Industria Textil, ``-layout``): a
    heading per year ("PRIMER AÑO") and a row per subject numbered
    "year.order" ("1.14") with its condition ("L-R-P"), hours and term. A
    name too long for its cell wraps above and below the line with the
    number, and the rows may follow each other without a blank line, so each
    fragment between two numbers is the nearest number's; a fragment as
    near two numbers gives nothing. The area headings ("Área Diseño") close
    a stretch of rows, the table's headings and totals are not subjects. A
    number out of order, or from another year, gives nothing."""
    materias: list[tuple[str, int]] = []
    anio = None
    siguiente = 1
    tramo: list[tuple[str, "re.Match | None"]] = []

    def cerrar() -> bool:
        nonlocal tramo, siguiente
        codigos = [i for i, (_, m) in enumerate(tramo) if m]
        if not codigos:
            tramo = []
            return True
        dueno: dict[int, list[int]] = {j: [] for j in codigos}
        for i, (linea, m) in enumerate(tramo):
            if m:
                continue
            cerca = sorted((abs(i - j), j) for j in codigos)
            if len(cerca) > 1 and cerca[0][0] == cerca[1][0]:
                # As near the number above as the one below: a name starts in
                # capitals, so a fragment in lower case goes on the number
                # above; one in capitals opens the number below unless that
                # one has a name of its own on its line.
                if not cerca[0][1] < i < cerca[1][1]:
                    return False
                debajo = _DATOS_UNAM.sub("", tramo[cerca[1][1]][1].group(3)).strip()
                cerca = [cerca[1] if linea[:1].isupper() and (not debajo or debajo[:1].islower()) else cerca[0]]
            dueno[cerca[0][1]].append(i)
        for j in codigos:
            m = tramo[j][1]
            if int(m.group(1)) != anio or int(m.group(2)) != siguiente:
                return False
            partes = [tramo[i][0] for i in dueno[j] if i < j]
            partes.append(_DATOS_UNAM.sub("", m.group(3)))
            partes += [tramo[i][0] for i in dueno[j] if i > j]
            nombre = clean_text(" ".join(partes))
            if not nombre:
                return False
            materias.append((nombre, anio))
            siguiente += 1
        tramo = []
        return True

    for linea in (texto or "").splitlines():
        titulo = _ANIO_UNAM.match(linea)
        if titulo:
            if not cerrar():
                return []
            anio = _ORDINALES[titulo.group(1).lower()]
            siguiente = 1
        elif anio is None or not linea.strip():
            continue
        elif re.match(r"(?i)^\s*(?:[áa]rea\b|total horas)", linea):
            if not cerrar():
                return []
        else:
            tramo.append((clean_text(linea) if not _CODIGO_UNAM.match(linea) else linea, _CODIGO_UNAM.match(linea)))
    return materias if cerrar() else []


_ROMANOS_UNLU = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}


def plan_unlu_cuatrimestres(ruta: str) -> list[tuple[str, int]]:
    """UNLu's plan resolutions: "ESTRUCTURA CURRICULAR", a bordered table
    "CUAT. / CÓDIGO / ACTIVIDADES ACADÉMICAS" with a five-digit code per row
    and the term in roman numerals in a cell on the left that spans the rows
    of its term (a text read cannot tell where it ends: the numeral is
    centred on them). The cells are read by their borders: the row's term is
    the numeral of the cell that holds the row, its name the text of its
    name cell (wrapped over lines, as it is). Rows of a cell with no numeral
    ("-": the entry competencies) and rows with no code (the practices, the
    electives, the thesis) are not read, nor are tables with other first
    cells (the equivalences with the old plan). A term's cell cut by a page
    break leaves its last rows with no numeral at the top of the next page:
    they are the last numeral's. The year is the term's: term n is year
    ceil(n / 2)."""
    import pdfplumber

    materias: list[tuple[str, int]] = []
    anterior = ""
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.find_tables():
                columnas: dict[float, list[tuple[float, float, float, float]]] = {}
                for celda in tabla.cells:
                    columnas.setdefault(round(celda[0]), []).append(celda)
                if len(columnas) < 3:
                    continue
                izquierda, codigos, nombres = (sorted(columnas[x], key=lambda c: c[1]) for x in sorted(columnas)[:3])

                def texto(celda: tuple[float, float, float, float]) -> str:
                    return clean_text(pagina.crop(celda).extract_text() or "")

                trimestres = [(c[1], c[3], texto(c)) for c in izquierda]
                if trimestres and not trimestres[0][2]:
                    trimestres[0] = (*trimestres[0][:2], anterior)
                anterior = trimestres[-1][2] if trimestres and re.fullmatch(r"[IVX-]+", trimestres[-1][2]) else ""
                for celda_codigo, celda_nombre in zip(codigos, nombres):
                    if not re.fullmatch(r"\d{5}", texto(celda_codigo)):
                        continue
                    centro = (celda_codigo[1] + celda_codigo[3]) / 2
                    numeral = next((t for a, b, t in trimestres if a <= centro <= b), "")
                    if numeral in _ROMANOS_UNLU:
                        _agregar(materias, texto(celda_nombre), (_ROMANOS_UNLU[numeral] + 1) // 2)
    return desde_el_primero(materias)


plan_unlu_cuatrimestres.ruta = True  # type: ignore[attr-defined]
plan_unlu_cuatrimestres.respaldo = True  # the site's other layouts go to the general reader


_ANIO_UNLA = re.compile(r"^(Primer|Segundo|Tercer|Cuarto|Quinto|Sexto)\s+A[ñn]o\b", re.I)
_TRANSVERSAL_UNLA = re.compile(r"(?i)^(idioma|m[óo]dulo de inform|inform[áa]tica m[óo]dulo)|\*\*|Seminario\s*/\s*Taller")


def plan_unla_tabla(ruta: str) -> list[tuple[str, int]]:
    """UNLa's plan PDFs ("Primer Año - Primer Cuatrimestre" over a bordered
    table "Código / Unidad curricular / Régimen / Formato…"): a full-width row
    with the year and term, then a row per subject whose first cell is its
    number (a trailing "*" marks an equivalence), its name wrapped over the
    second cell, and its regime ("Anual", "Cuatrimestral"). The foreign
    language levels, the computing modules and the "Seminario / Taller **"
    electives are not read: each stands for a choice or a bundle of modules
    the plan does not name as one subject. A parenthetical note about the
    tutoring is not part of the name."""
    import pdfplumber

    materias: list[tuple[str, int]] = []
    anio = 0
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    primera = clean_text(fila[0] or "")
                    encabezado = _ANIO_UNLA.match(primera)
                    if encabezado:
                        anio = _ORDINALES[encabezado.group(1).lower()]
                        continue
                    if not anio or len(fila) < 4 or not re.fullmatch(r"\d{1,2}\*?", primera):
                        continue
                    if (fila[3] or "").strip() not in ("Anual", "Cuatrimestral", "Bimestral"):
                        continue
                    nombre = clean_text(re.sub(r"\(incluye[^)]*\)", "", (fila[1] or "").replace("\n", " ")))
                    if nombre and not _TRANSVERSAL_UNLA.search(nombre):
                        _agregar(materias, nombre, anio)
    return desde_el_primero(materias)


plan_unla_tabla.ruta = True  # type: ignore[attr-defined]
plan_unla_tabla.respaldo = True  # the site's other documents go to the general reader


# UNM's plan sheets: "year  term  code  name  correlatives  hours".
_FILA_UNM = re.compile(r"^\s*([1-7])\s+(\d{1,2}(?:\s*-\s*\d{1,2})?)\s+(\d{4,6})\s+(\S.*?)(?:\s{2,}|$)", re.M)
_NO_NOMBRADA_UNM = re.compile(r"(?i)optativ|espec[íi]fica|a elecci[óo]n|electiv")


def plan_unm(texto: str) -> list[tuple[str, int]]:
    """UNM's plan PDFs (``-layout``, "Organización curricular"): a row per
    subject with its year, term, four-digit code and name, then correlatives
    and hours. The organisation table is the first place the codes appear;
    the later syllabus lists repeat them without the year and term. Nothing if
    a row stands for subjects chosen later ("Asignatura Optativa"), a code
    repeats, or the years go back: the plan would be incomplete."""
    materias: list[tuple[str, int]] = []
    codigos: set[str] = set()
    anio_previo = 1
    for m in _FILA_UNM.finditer(texto):
        anio, codigo, nombre = int(m.group(1)), m.group(3), " ".join(m.group(4).split())
        if codigo in codigos or anio < anio_previo or _NO_NOMBRADA_UNM.search(nombre):
            return []
        codigos.add(codigo)
        anio_previo = anio
        _agregar(materias, nombre, anio)
    return materias if len(materias) == len(codigos) else []


_CIERRA_FRASE = re.compile(r"(?i)(?:^|\s)(?:de|del|de la|de los|y|en|la|los|el|e)$")


def plan_fceqyn_unam(ruta: str) -> list[tuple[str, int]]:
    """UNaM Exactas, Químicas y Naturales' plan grids (DNGU annex layout):
    a bordered table "COD / ASIGNATURA / REGIMEN ...", a heading row per year
    ("PRIMER AÑO") and a row per subject with its code. A name too long for
    its cell wraps over the rows above and below the code's row, centred on
    it, so a code has as many fragments above as below; where rows follow
    each other without a blank row, a run of fragments between two codes is
    split by that rule. A page break may cut a name: the first fragment at the
    top of a page goes on the last name of the page before if that one ends
    in a connector ("Fundamentos de"). The table ends at "OTRO REQUISITO" (the
    final practice) or the title and total hours footer. A repeated name (the three "Curso de Orientación
    Regional") or a thesis is not a subject; a year heading out of order, or
    a code with no name, gives nothing."""
    import pdfplumber

    # Each block: (year, rows of (code, text), whether it opens a page).
    bloques: list[tuple[int, list[tuple[str, str]], bool]] = []
    anio = 0
    filas: list[tuple[str, str]] = []
    abre_pagina = True

    def cerrar() -> None:
        nonlocal filas, abre_pagina
        if filas:
            bloques.append((anio, filas, abre_pagina))
            abre_pagina = False
        filas = []

    with pdfplumber.open(ruta) as pdf:
        fin = False
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                if fin or not tabla or len(tabla[0]) < 3 or not any(
                        "ASIGNATURA" in (c or "") for fila in tabla[:6] for c in fila):
                    continue
                for celdas in tabla:
                    codigo, nombre = clean_text(celdas[0] or ""), clean_text(celdas[1] or "")
                    titulo = _ANIO_UNAM.match(codigo)
                    if re.match(r"(?i)(?:otro requisito|t[íi]tulo:|carga horaria total)", codigo):
                        cerrar()
                        fin = True
                        break
                    if titulo:
                        cerrar()
                        if _ORDINALES[titulo.group(1).lower()] != anio + 1:
                            return []
                        anio += 1
                    elif codigo == "COD" or not anio:
                        continue
                    elif not codigo and not nombre:
                        cerrar()
                    elif not codigo or re.fullmatch(r"\d{1,2}(?:\.\d{1,2})?\.?", codigo):
                        filas.append((codigo, nombre))
                    else:
                        return []
                cerrar()
            abre_pagina = True
    materias: list[tuple[str, int, list[str]]] = []
    for anio_del_bloque, filas, abre in bloques:
        indices = [i for i, (c, _) in enumerate(filas) if c]
        if not indices:
            continue
        inicio = 0
        if abre and indices[0] and materias and _CIERRA_FRASE.search(materias[-1][2][-1]):
            materias[-1][2].append(filas[0][1])
            inicio = 1
        arriba = indices[0] - inicio
        for k, i in enumerate(indices):
            corrido = (indices[k + 1] if k + 1 < len(indices) else len(filas)) - i - 1
            abajo = corrido if k + 1 == len(indices) else min(arriba, corrido)
            partes = [t for _, t in filas[i - arriba:i]] + [filas[i][1]] + [t for _, t in filas[i + 1:i + 1 + abajo]]
            materias.append((anio_del_bloque, i, [p for p in partes if p]))
            arriba = corrido - abajo
    vistas: set[str] = set()
    resultado: list[tuple[str, int]] = []
    for anio_de_la_materia, _, partes in materias:
        nombre = clean_text(" ".join(partes))
        if not nombre:
            return []
        if re.search(r"(?i)orientaci[oó]n regional|^tesis\b", nombre) or nombre in vistas:
            continue
        vistas.add(nombre)
        resultado.append((nombre, anio_de_la_materia))
    return resultado


plan_fceqyn_unam.ruta = True  # type: ignore[attr-defined]
plan_fceqyn_unam.respaldo = True


_CODIGO_AGRO_UNLP = re.compile(r"^\s*((?:\d\d-)?[A-Z]{1,3}\d{2,4})\s+(.*)$")


def plan_agro_unlp(texto: str) -> list[tuple[str, int]]:
    """UNLP Agrarias' tecnicaturas (``pdftotext -layout``): a row per subject
    (its SIU code, its name, its régimen and correlatives) under "PRIMER AÑO"...
    A name the cell wrapped goes on the line after the code's (régimen
    "Cuatrimestral (1º Cuat.)" on the code's line) or on the line before it
    (the régimen's "(1ºcuatrimestre)" alone on the code's line); the sheet
    states its "TOTAL DE MATERIAS DEL PLAN", and a reading that does not count
    it is not the plan."""
    lineas = (texto or "").splitlines()
    filas = [(i, _CODIGO_AGRO_UNLP.match(l)) for i, l in enumerate(lineas)]
    filas = [(i, m) for i, m in filas if m]
    total = re.search(r"TOTAL DE MATERIAS DEL PLAN\s+(\d+)", texto or "")
    if not total or not filas:
        return []

    def nombre_de(linea: str) -> str:
        return clean_text(re.sub(r"\s+(?:Cuatrimestral|Bimestral|Anual)\b.*$", "", re.split(r"\s{2,}", linea.strip())[0]))

    def solo_nombre(i: int) -> str:
        """The name column of a line that has one and no code, régimen or year."""
        linea = lineas[i] if 0 <= i < len(lineas) else ""
        if not linea.strip() or _CODIGO_AGRO_UNLP.match(linea) or anio_de(linea) or re.match(r"\s*(TOTAL|\*|C[oó]digo|SIU|Guaran)", linea):
            return ""
        if linea.startswith(" " * 20) or not re.search(r"[A-Za-zÁÉÍÓÚáéíóúñ]{3}", nombre_de(linea)):
            return ""
        return nombre_de(linea)

    materias: list[tuple[str, int]] = []
    for i, m in filas:
        rest = re.split(r"\s{2,}", m.group(2).strip(), maxsplit=1)
        nombre, regimen = rest[0], (rest[1] if len(rest) > 1 else "")
        nombre = re.sub(r"\s+(?:Cuatrimestral|Bimestral|Anual)\b.*$", "", nombre)
        if regimen.startswith("("):
            # (The name's first part is on the line above, with the régimen's first word.)
            nombre = f"{solo_nombre(i - 1)} {nombre}"
        else:
            j = i + 1
            while solo_nombre(j) and not re.search(r"Cuatrimestral|Bimestral|Anual", lineas[j]):
                nombre += " " + solo_nombre(j)
                j += 1
        anio = next((anio_de(l) for l in reversed(lineas[:i]) if anio_de(l)), None)
        if not anio:
            return []
        _agregar(materias, nombre, anio)
    if len(materias) != int(total.group(1)):
        return []
    return desde_el_primero(materias)


def plan_unl_niveles(texto: str) -> list[tuple[str, int]]:
    """UNL's FADU plans (Diseño Industrial, Comunicación Visual): the text of
    the PDF lists, under "Nivel 1".."Nivel 8", the subjects of each level
    separated by ";" (a level is half a year: levels 1-2 are the first year).
    The first complete run of levels is the plan; its optional subjects are
    not listed there."""
    lineas = [renglon.strip() for renglon in texto.splitlines()
              if not re.match(r"(?i)\s*plan de estudios\b.*-\s*\d+\s*$", renglon)]
    niveles: dict[int, str] = {}
    i = 0
    while i < len(lineas):
        marca = re.fullmatch(r"(?i)nivel\s+(\d)", lineas[i])
        if not marca:
            i += 1
            continue
        numero = int(marca.group(1))
        if numero != len(niveles) + 1:
            if numero == 1 and niveles:
                break
            i += 1
            continue
        i += 1
        while i < len(lineas) and not lineas[i]:
            i += 1
        partes: list[str] = []
        while i < len(lineas) and lineas[i] and not re.fullmatch(r"(?i)nivel\s+\d", lineas[i]):
            partes.append(lineas[i])
            i += 1
        niveles[numero] = " ".join(partes)
    if len(niveles) < 6:
        return []
    materias: list[tuple[str, int]] = []
    for numero, renglon in niveles.items():
        for nombre in renglon.split(";"):
            _agregar(materias, clean_text(nombre).rstrip("."), (numero + 1) // 2)
    return desde_el_primero(materias)


plan_unl_niveles.respaldo = True  # the other UNL documents go to the general reader


def plan_unl_correlatividades(texto: str) -> list[tuple[str, int]]:
    """UNL's "Cuadro del Plan de Correlatividades" (Lic. en Saneamiento
    Ambiental): a numbered row per subject under "PRIMER AÑO".."QUINTO AÑO",
    the name first and then the columns of correlatives, set apart by wide
    gaps. A name wrapped over two lines has its number alone on the line
    between them ("...Ambiental y" / "4" / "Salud Ocupacional"). The optional
    and elective rows and the unnumbered "Trabajo Final (Tecnicatura)" are not
    the plan's sequence."""
    if not re.search(r"(?i)cuadro del plan de correlatividades", texto):
        return []
    anios = {"PRIMER": 1, "SEGUNDO": 2, "TERCER": 3, "CUARTO": 4, "QUINTO": 5}
    materias: list[tuple[str, int]] = []
    anio = 0
    suelto = ""
    pendiente = False
    for renglon in texto.splitlines():
        encabezado = re.fullmatch(r"\s*(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO)\s+AÑO\s*", renglon)
        if encabezado:
            anio = anios[encabezado.group(1)]
            suelto = ""
            pendiente = False
            continue
        if not anio:
            continue
        if re.match(r"\s*Los cursos de articulaci", renglon):
            break
        fila = re.match(r"\s*(?:(?:\d{1,2}º|Cuatrimestre)\s+)?(\d{1,2})(?:\s{2,}(\S.*))?$", renglon)
        if fila and not fila.group(2) and suelto:
            pendiente = True  # the number sits between the two halves of the name
            continue
        if fila and fila.group(2):
            nombre = re.split(r"\s{2,}", fila.group(2).strip())[0]
            if suelto:
                nombre = f"{suelto} {nombre}"
            suelto = ""
            if not re.match(r"(?i)(optativa|electiva)\b", nombre):
                _agregar(materias, clean_text(nombre), anio)
            continue
        trozo = re.split(r"\s{2,}", renglon.strip())
        if pendiente and len(trozo) >= 1 and trozo[0]:
            _agregar(materias, clean_text(f"{suelto} {trozo[0]}"), anio)
            suelto = ""
            pendiente = False
            continue
        suelto = trozo[0] if len(trozo) == 1 and re.search(r"\b(y|de|del|la|el|en|al|e)$", trozo[0]) else ""
    if not materias or materias[-1][1] < 4:
        return []
    return desde_el_primero(materias)


plan_unl_correlatividades.respaldo = True  # the other UNL documents go to the general reader


def plan_econo_unlp(texto: str) -> list[tuple[str, int]]:
    """UNLP, Ciencias Económicas (Lic. en Turismo): the plan's table, "Año |
    Nombre de la Asignatura | Régimen de Cursada | Semestre | Carácter", as
    ``pdftotext -layout`` gives it. The year is "1°" or "1º"; a name that
    wraps is centred on the row: its first line sits above the line that holds
    the year and the rest below it."""
    materias: list[tuple[str, int]] = []
    previa = ""
    abierta: tuple[int, str] | None = None
    dentro = False
    regimen = r"(?:Semestral|Mensual|Anual|Cuatrimestral|Bimestral)\b"
    for renglon in texto.splitlines():
        if re.search(r"(?i)nombre de la asignatura", renglon):
            dentro, previa, abierta = True, "", None
            continue
        if not dentro:
            continue
        if renglon.strip().startswith("*"):
            if materias:
                break
            continue
        fila = re.match(rf"\s*([1-6])\s*[°º]\s+(\S.*?)\s{{2,}}{regimen}", renglon)
        vacia = re.match(rf"\s*([1-6])\s*[°º]\s{{2,}}{regimen}", renglon)
        if fila:
            _agregar(materias, clean_text(f"{previa} {fila.group(2)}").rstrip("*").strip(), int(fila.group(1)))
            previa = ""
        elif vacia:
            abierta = (int(vacia.group(1)), previa)
            previa = ""
        elif renglon.strip() and not re.search(r"\s{2,}\S+\s{2,}", renglon.strip()):
            if abierta:
                _agregar(materias, clean_text(f"{abierta[1]} {renglon}").rstrip("*").strip(), abierta[0])
                abierta = None
            else:
                previa = renglon.strip()
        else:
            previa = ""
    return desde_el_primero(materias) if len(materias) >= 15 else []


plan_econo_unlp.respaldo = True


def plan_unau(html: str) -> list[tuple[str, int]]:
    """UNAU (unau.edu.ar): under "Plan de Estudios | 4 años de Duración", a
    line per year ("Primer Año"), one per term ("Primer Cuatrimestre") and a
    "› " line per subject; an annual subject is listed in both terms. It ends
    at the "Ver Plan de Estudio" links: past them comes the teaching staff."""
    soup = BeautifulSoup(html or "", "html.parser")
    for parte in soup.find_all(["script", "style", "nav", "footer", "aside"]):
        parte.decompose()
    lineas = [clean_text(linea) for linea in soup.get_text("\n").split("\n")]
    inicios = [i for i, linea in enumerate(lineas) if re.search(r"(?i)duraci[óo]n$", linea) and "|" in linea]
    if not inicios:
        return []
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in lineas[inicios[-1] + 1:]:
        if re.match(r"(?i)^(?:ver plan de estudio|mensaje del coordinador|claustro)", linea):
            break
        if re.match(r"(?i)^(?:primer|segundo)\s+cuatrimestre$", linea):
            continue
        nuevo = anio_de(linea)
        if nuevo:
            anio = nuevo
        elif anio and linea.startswith("›"):
            _agregar(materias, linea, anio)
    return desde_el_primero(materias)


_UNLC_INICIO_L = re.compile(r"(?<![\wáéíóúñ])l(?=[nd][a-záéíóúñ])")
_UNLC_NUMERAL_L = re.compile(r"(?<=\s)[lI]{1,3}$")
# What the page misspells beyond the capital "I" typed as "l": "Climatologla", "MicrobiologÍa".
_UNLC_ERRATA = re.compile(r"[a-záéíóúñ][ÁÉÍÓÚ]|logla\b")


def _unlc_i(nombre: str) -> str:
    """UNLC types a capital "I" as a lowercase "l": "lntroducción", "Física ll"."""
    nombre = _UNLC_INICIO_L.sub("I", nombre)
    return _UNLC_NUMERAL_L.sub(lambda m: "I" * len(m.group(0)), nombre)


def plan_unlc(html: str) -> list[tuple[str, int]]:
    """UNLC (unlc.edu.ar): under "Plan de estudios", a line per year
    ("PRIMER AÑO") and one per subject ("· Cálculo I"), up to "OPTATIVAS" or
    "TÍTULO A OTORGAR". The page types its capital "I" as "l"; a plan with
    any other misspelling in it, or whose last year has one subject, is not read."""
    soup = BeautifulSoup(html or "", "html.parser")
    for parte in soup.find_all(["script", "style", "nav", "footer", "aside"]):
        parte.decompose()
    lineas = [clean_text(linea) for linea in soup.get_text("\n").split("\n")]
    inicios = [i for i, linea in enumerate(lineas) if re.match(r"(?i)^plan de estudios?$", linea)]
    if not inicios:
        return []
    materias: list[tuple[str, int]] = []
    anio = None
    for linea in lineas[inicios[-1] + 1:]:
        if re.match(r"(?i)^(?:optativas|t[íi]tulo a otorgar)\b", linea):
            break
        nuevo = anio_de(linea)
        if nuevo:
            anio = nuevo
        elif anio and linea:
            linea = re.sub(r"^[·.]\s*", "", linea).replace(" · ", " ")
            if _UNLC_ERRATA.search(linea):
                return []
            _agregar(materias, _unlc_i(linea), anio)
    # (A last year with one subject is a page cut short: Planificación's "Práctica III".)
    ultimo = max((a for _, a in materias), default=0)
    if sum(1 for _, a in materias if a == ultimo) < 2:
        return []
    return desde_el_primero(materias)


_INCHAUSTI_MATERIA = re.compile(r"^[A-Z]{2}\s+\d+\s+[IVX]+\s+--\s+(.+)$")


def plan_inchausti(html: str) -> list[tuple[str, int]]:
    """Escuela Inchausti (inchausti.unlp.edu.ar): one block per year, each
    opened by a "Código -- Asignatura" header, with a "PA 2 I -- Cría Bovina"
    line per subject. The year is the block's position: the numeral in the
    code is not reliable ("PV 8 II" sits in the third year)."""
    soup = BeautifulSoup(html or "", "html.parser")
    for parte in soup.find_all(["script", "style", "nav", "footer", "aside"]):
        parte.decompose()
    materias: list[tuple[str, int]] = []
    anio = 0
    for linea in (clean_text(linea) for linea in soup.get_text("\n").split("\n")):
        if re.match(r"(?i)^c[óo]digo\s+--\s+asignatura$", linea):
            anio += 1
        elif anio and (m := _INCHAUSTI_MATERIA.match(linea)):
            _agregar(materias, m.group(1), anio)
    return materias


def plan_ucc(html: str) -> list[tuple[str, int]]:
    """The UCC's career pages (ucc.edu.ar/carreras/...): one accordion card per
    year ("Primer año" ... "Quinto año") whose list holds the year's subjects.
    A page that groups its subjects by area and names the year only in some
    of the groups (Ingeniería Mecánica) has no card per year, so it gives
    nothing: a subject without its year is not the plan."""
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    for tarjeta in soup.select("div.card"):
        encabezado = tarjeta.select_one("div.card-header-text")
        anio = anio_de(_texto(encabezado)) if encabezado else None
        if anio is None:
            continue
        for item in tarjeta.select("li"):
            _agregar(materias, _texto(item), anio)
    return desde_el_primero(materias)


# The faculty's "Planificación de asignaturas" (FCEIA's Ciencias de la
# Computación): one table, a row per year ("Primer año"), a row per term
# ("1° cuatrimestre") and a subject row whose second cell is its "Descargar"
# link. The electives under "Electivas" are not the plan's. A row of any other
# shape, or a subject with no year before it, leaves the plan unread.
def plan_planificacion_por_anio(html: str) -> list[tuple[str, int]]:
    soup = BeautifulSoup(html or "", "html.parser")
    materias: list[tuple[str, int]] = []
    anio = None
    for fila in soup.find_all("tr"):
        celdas = [_texto(celda) for celda in fila.find_all(["td", "th"])]
        if not celdas or (len(celdas) == 2 and celdas[0] == "Asignatura"):
            continue
        if re.match(r"(?i)^(electivas?|optativas?)$", celdas[0]):
            break
        if len(celdas) == 1 and re.match(r"(?i)^[12]\s*[°º]?\s*cuatrimestre$", celdas[0]):
            continue
        if len(celdas) == 1 and anio_de(celdas[0]):
            anio = anio_de(celdas[0])
            continue
        if len(celdas) == 2 and celdas[1] == "Descargar" and anio is not None:
            _agregar(materias, celdas[0], anio)
            continue
        return []
    return desde_el_primero(materias)


def plan_favaloro_pdf(texto: str) -> list[tuple[str, int]]:
    """Favaloro's plan document (``-layout`` text): a block per year ("PRIMER
    AÑO" … "CUARTO AÑO"), in it a subject per unindented line that ends in
    its code ("Química General (02)") over its description, hours and
    correlatives. The electives of the upper cycle (code "AE1") are a choice
    among the orientations' lists and are left out. A text without the year
    blocks gives nothing."""
    materias: list[tuple[str, int]] = []
    anio = 0
    for linea in texto.splitlines():
        cabecera = re.fullmatch(r"(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO|SEXTO)\s+AÑO", linea.strip())
        if cabecera and not linea.startswith(" "):
            anio = _ORDINAL_DEL_ANIO[cabecera.group(1).lower()]
            continue
        fila = re.fullmatch(r"([A-ZÁÉÍÓÚÑ][^()]*?)\s*\(([A-Z]?\d{1,2})\)", linea.rstrip())
        if anio and fila:
            _agregar(materias, fila.group(1), anio)
    return materias


def plan_palermo(html: str) -> list[tuple[str, int]]:
    """Palermo's plan pages: a box per year, each subject a link whose name is a
    ``strong.nombremateria`` over its codes (``<em>``), its keyword and its blurb.
    The name is split by a line break ("Diseño <br>de Indumentaria I"). A page
    without those boxes gives nothing."""
    materias: list[tuple[str, int]] = []
    for caja in BeautifulSoup(html, "html.parser").select("div.curso"):
        titulo = caja.select_one(".year")
        anio = re.match(r"\s*(\d)", titulo.get_text(" ", strip=True)) if titulo else None
        if not anio:
            continue
        for nombre in caja.select("strong.nombremateria"):
            for codigo in nombre.find_all("em"):
                codigo.decompose()
            _agregar(materias, clean_text(nombre.get_text(" ", strip=True)), int(anio.group(1)))
    return materias


_LINEA_DE_INDICE = re.compile(r"^\s*(\d+(?:\.\d+){1,5})\.?\s+(.+?)[\s.]*Pág\.?\s*\d+\s*$")
_ANIO_EN_EL_INDICE = re.compile(r"(?i)\s*\(?\s*\b(primer|segundo|tercer|cuarto|quinto)\s+año\b\s*\)?\s*$")
_ORDEN_DEL_ANIO = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5}


def plan_indice_numerado(texto: str) -> list[tuple[str, int]]:
    """A design whose numbered index names every unit and its year: after the
    unit ("Matemática y su Didáctica I (Primer año)", "Práctica Docente I
    PRIMER AÑO") or as the section it is listed under ("6.2.1 PRIMER AÑO",
    then "6.2.1.3 Pedagogía"; Río Negro's Primaria). A numbered line with no
    year of either kind is a chapter's heading, not a unit."""
    materias: list[tuple[str, int]] = []
    seccion: tuple[str, int] | None = None
    for linea in texto.splitlines():
        m = _LINEA_DE_INDICE.match(linea)
        if not m:
            continue
        numero, nombre = m.group(1), " ".join(m.group(2).split())
        con_anio = _ANIO_EN_EL_INDICE.search(nombre)
        if con_anio:
            nombre = nombre[:con_anio.start()].strip()
            anio = _ORDEN_DEL_ANIO[con_anio.group(1).lower()]
            if not nombre:  # "6.2.1 PRIMER AÑO": the section its units hang from
                seccion = (numero + ".", anio)
                continue
        elif seccion and numero.startswith(seccion[0]):
            anio = seccion[1]
        else:
            continue
        _agregar(materias, nombre, anio)
    return desde_el_primero(sorted(materias, key=lambda m: m[1]))


_PREFIJO_DE_MODULO = re.compile(r"(?i)^(?:(?:primer|segundo|tercer|cuarto)\s+año\s+)?"
                                r"(?:campo\s+de\s+(?:la\s+)?formaci[oó]n\s+(?:general|espec[ií]fica|de\s+fundamento)\s+)?"
                                r"(?:m[oó]dulo\s*:\s*)?")
_NO_ES_UNIDAD = re.compile(r"(?i)^(?:trayecto\b|integrado\s+por\b)")
_PALABRA_CORTA = {"de", "y", "en", "a", "la", "el", "e", "o", "u", "al", "un", "su", "se", "lo", "i", "ii", "iii", "iv", "v",
                  "vi", "1", "2", "3", "4", "tic", "tv", "ia", "es", "no", "ii:", "i:", "-", "–"}


def plan_pba_tecnicatura(texto: str) -> list[tuple[str, int]]:
    """A Buenos Aires tertiary technical design (``plan_carga_horaria_con_tildes``) with the table's own labels taken
    off its names ("Primer año Módulo: Economía" is "Economía"), the lines that describe a track left out, and
    nothing at all when the file's text comes with its words broken apart ("M at em át ica")."""
    materias: list[tuple[str, int]] = []
    for nombre, anio in plan_carga_horaria_con_tildes(texto):
        nombre = _PREFIJO_DE_MODULO.sub("", nombre).strip()
        # (The accents' vocabulary takes "de" and "el" for the verb and the pronoun in some of these files.)
        nombre = re.sub(r"\bdé\b", "de", re.sub(r"(?<![.:]) él\b", " el", nombre))
        if not nombre or _NO_ES_UNIDAD.match(nombre):
            continue
        materias.append((nombre[0].upper() + nombre[1:], anio))
    palabras = [p.lower().strip(".,()") for n, _ in materias for p in n.split()]
    sueltas = [p for p in palabras if 0 < len(p) <= 2 and p not in _PALABRA_CORTA and not p.isdigit()]
    return [] if palabras and len(sueltas) / len(palabras) > 0.03 else materias


_UNIDAD_NUMERADA = re.compile(r"^(\d{1,2})\s*\.\s*(\D.*)$")
_NO_CONTINUA = re.compile(r"(?i)^(sub\s*total|total|[1-5]\s*[°º]|campo|fundament|general|espec[ií]fica|pr[aá]ctica\s+prof|"
                          r"trayecto|a[ñn]o|unidad|m[oó]dulos?|cobertura|\d)|cuatri")


def unidades_numeradas_por_anio(filas: list[list[str]]) -> list[tuple[str, int]]:
    """The units of a table that numbers them, a column per term, a "Sub Total" row closing each year and a "Total"
    row the plan. Nothing unless the numbers run from 1 without a gap: that is what says the table was read whole."""
    unidades: dict[int, list] = {}
    abajo: dict[int, int] = {}
    anio, cerrado = 1, False
    for fila in filas:
        celdas = [" ".join((c or "").split()) for c in fila]
        primera = next((c for c in celdas if c), "")
        if unidades and re.match(r"(?i)^sub\s*total", primera):
            anio, abajo = anio + 1, {}
            continue
        if unidades and re.match(r"(?i)^total\b", primera):
            cerrado = True
            break
        numeradas = False
        for j, celda in enumerate(celdas):
            m = _UNIDAD_NUMERADA.match(celda)
            if not m:
                continue
            numero = int(m.group(1))
            if numero not in unidades and (unidades or numero == 1):
                unidades[numero] = [m.group(2), anio]
                abajo[j], numeradas = numero, True
        if not numeradas:
            # A name that goes on in the next row, under the same column.
            for j, celda in enumerate(celdas):
                if celda and j in abajo and not _NO_CONTINUA.search(celda):
                    unidades[abajo[j]][0] += " " + celda
    if not cerrado or len(unidades) < 15 or sorted(unidades) != list(range(1, len(unidades) + 1)):
        return []
    def limpio(nombre: str) -> str:
        # An asterisk and its footnote's number go; a course's own number ("Arte Culinario 2") stays. A word the
        # cell broke with a hyphen ("mineralo- gía") is one word again.
        return re.sub(r"(?<=[a-záéíóúñ])- (?=[a-záéíóúñ])", "", re.sub(r"\s*\*+\d?", "", nombre)).strip()

    return [(limpio(unidades[n][0]), unidades[n][1]) for n in sorted(unidades)]


def plan_pba_numerado(ruta: str) -> list[tuple[str, int]]:
    """A Buenos Aires design of the 2022-2025 resolutions: its "Estructura curricular" numbers every unit."""
    import pdfplumber

    filas: list[list[str]] = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages[:40]:
            for tabla in pagina.extract_tables():
                if filas or any(_UNIDAD_NUMERADA.match(" ".join((c or "").split())) and (c or "").strip().startswith("1")
                                for fila in tabla for c in fila):
                    filas += tabla
            leidas = unidades_numeradas_por_anio(filas)
            if leidas:
                return leidas
    return []


plan_pba_numerado.ruta = True  # type: ignore[attr-defined]


_TITULO_DE_ANIO = re.compile(r"(?i)^\s*(primer|segundo|tercer|cuarto|quinto)\s+año\s*$")
_NO_ES_FILA_DE_UNIDAD = re.compile(r"(?i)^(campo\b|unidad(es)?\s+curricular|total\b|hs\b|horas\b|carga\b|formato\b)")


def _plan_niveles_en_bloques(filas: list[list[str | None]]) -> list[tuple[str, int]]:
    """Rows of a table of levels (UNLP Arquitectura's Plan VI/24): blocks parted
    by a row with no label, code or name, each a level, whose label ("Nivel III") may stand in any of
    its rows; a row is a subject when it has a code. A block after the last
    labelled one is the following level (the plan's last semester, "cinco años y
    un semestre")."""
    romanos = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7}
    bloques: list[list[list[str]]] = [[]]
    for fila in filas:
        celdas = [clean_text((c or "").replace("\n", " ")) for c in fila]
        # (The row that parts them may carry the level's hours, "728".)
        if not any(celdas[:3]):
            bloques.append([])
        else:
            bloques[-1].append(celdas)
    materias: list[tuple[str, int]] = []
    nivel = None
    for bloque in bloques:
        rotulos = {romanos[m.group(1)] for celdas in bloque for c in celdas[:1]
                   for m in [re.search(r"\bNivel\s+([IVX]+)\b", c)] if m and m.group(1) in romanos}
        filas_con_codigo = [celdas for celdas in bloque if len(celdas) > 2 and re.fullmatch(r"\d{3}", celdas[1])]
        if not filas_con_codigo:
            continue
        if len(rotulos) > 1:
            return []
        nivel = rotulos.pop() if rotulos else (nivel + 1 if nivel else None)
        if nivel is None:
            return []
        for celdas in filas_con_codigo:
            _agregar(materias, celdas[2], nivel)
    return materias


def plan_fau_unlp(ruta: str) -> list[tuple[str, int]]:
    """UNLP Arquitectura's plan (PDF): the table of its subjects by level."""
    import pdfplumber

    filas: list[list[str | None]] = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables({"text_x_tolerance": 1}):
                if any(re.fullmatch(r"\d{3}", (c or "").strip()) for fila in tabla for c in fila[1:2]):
                    filas += tabla + [[]]
    return _plan_niveles_en_bloques(filas)


def plan_tablas_pdf_con_titulo(ruta: str) -> list[tuple[str, int]]:
    """A design with the year as a heading ("PRIMER AÑO", above its table or as one of its rows) and a column of its
    units, which goes on in the next page's table (Santa Fe's resolution 2090/15). It ends where the years start
    again."""
    import pdfplumber

    materias: list[tuple[str, int]] = []
    anio: int | None = None
    columna: int | None = None
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            if not (anio or re.search(r"(?i)primer\s+año", pagina.extract_text() or "")):
                continue
            titulos = [(l["top"], _ORDINALES[m.group(1).lower()]) for l in pagina.extract_text_lines()
                       if (m := _TITULO_DE_ANIO.match(l["text"]))]
            for tabla in sorted(pagina.find_tables(), key=lambda t: t.bbox[1]):
                while titulos and titulos[0][0] < tabla.bbox[1]:
                    anio = titulos.pop(0)[1]
                filas = [[" ".join((c or "").split()) for c in fila] for fila in tabla.extract()]
                for fila in filas:
                    primera = next((c for c in fila if c), "")
                    if (m := _TITULO_DE_ANIO.match(primera)):
                        nuevo = _ORDINALES[m.group(1).lower()]
                        if materias and nuevo < (anio or 0):
                            return desde_el_primero(materias)
                        anio = nuevo
                        continue
                    cabeza = next((j for j, c in enumerate(fila) if _COLUMNA_DE_UNIDADES.match(c)), None)
                    if cabeza is not None:
                        columna = cabeza
                        continue
                    if not anio or columna is None or columna >= len(fila):
                        continue
                    nombre = fila[columna]
                    if not nombre or _NO_ES_FILA_DE_UNIDAD.match(nombre):
                        continue
                    # (A unit's row says its hours; a heading that spans the row does not.)
                    if any(re.search(r"\d", c) for j, c in enumerate(fila) if j != columna):
                        _agregar(materias, re.sub(r"(?i)^uccv\s*:\s*(\w)", lambda m: "UCCV: " + m.group(1).upper(), nombre),
                                 anio)
                        materias[-1:] = [(re.sub(r"(?i)^uccv\s*:\s*(\w)", lambda m: "UCCV: " + m.group(1).upper(), n), a)
                                         for n, a in materias[-1:]]
                    elif materias and re.search(r"(?i)(?::|\b(?:de|del|la|el|las|los|y|en))$", materias[-1][0]):
                        # The name went on in the next row ("PRÁCTICA DOCENTE III: LA" / "CLASE...").
                        resto = [] 
                        _agregar(resto, nombre, anio)
                        if resto:
                            materias[-1] = (materias[-1][0] + " " + resto[0][0], materias[-1][1])
                # The years a table's rows opened are not applied again as headings.
                titulos = [t for t in titulos if t[0] > tabla.bbox[3]]
    return desde_el_primero(materias)


plan_tablas_pdf_con_titulo.ruta = True  # type: ignore[attr-defined]


_CARGA_DE_MODULO_OCR = re.compile(r"(?i)^carga\s+horaria\s*:")
_CAMPO_EN_EL_TITULO = re.compile(r"(?i)^campo\s+de\s+(?:la\s+)?formaci[oó]n\s+(?:(general)|de\s+fundamento|"
                                 r"espec[ií]fica|de\s+la\s+pr[aá]ctica\s+profesionalizante)\s*")


def _sin_marcas(nombre: str) -> str:
    """A name without the loose letter or mark the OCR left at its end ("Vitales o"): not a course's numeral."""
    return re.sub(r"(?:\s+(?:[^\w\s]+|(?!(?:I|V)\b)[^\W\d_]))+\s*$", "", nombre).strip(" .;:|-'")


def modulos_por_carga_horaria(texto: str) -> list[tuple[str, int]]:
    """A scanned Buenos Aires design (its OCR text): each module's title in capitals right over "Carga horaria:",
    with the OCR's loose marks between them, and each year opening with its field of general formation. A title is
    written as the same document writes it elsewhere in small letters ("SALUDO MENTAL" is the "Salud Mental" of its
    list of correlatives). The first year's "Prácticas Profesionalizantes 1", whose own line the OCR may lose, is
    taken from the document naming it when the later ones are read."""
    from rapidfuzz import fuzz, process

    lineas = [linea.strip() for linea in texto.replace("\f", "\n").splitlines()]
    limpias: dict[str, str] = {}
    for linea in lineas:
        sin_vineta = re.sub(r"^[^\wÁÉÍÓÚÑ]+", "", linea).strip(" .;:|")
        if 5 <= len(sin_vineta) <= 90 and not sin_vineta.isupper() and sin_vineta[:1].isupper():
            limpias.setdefault(comparison_key(sin_vineta), sin_vineta)
    frecuencia = Counter(comparison_key(texto).split())
    materias: list[tuple[str, int]] = []
    anio = 0
    for i, linea in enumerate(lineas):
        if not _CARGA_DE_MODULO_OCR.match(linea):
            continue
        titulo: list[str] = []
        for anterior in reversed(lineas[max(0, i - 8):i]):
            letras = [c for c in anterior if c.isalpha()]
            mayusculas = len(letras) > 3 and sum(c.isupper() for c in letras) / len(letras) > 0.7
            largo = max((len(p) for p in re.findall(r"[^\W\d_]+", anterior)), default=0)
            if mayusculas and largo >= 4 and not re.match(r"(?i)^(primer|segundo|tercer)", anterior):
                titulo.insert(0, anterior)
                continue
            prosa = len(re.findall(r"[a-záéíóúñ]{3,}", anterior)) >= 3
            if prosa or (titulo and (not anterior or mayusculas)):
                break
        nombre = " ".join(titulo)
        campo = _CAMPO_EN_EL_TITULO.match(nombre)
        if not anio or (campo and campo.group(1)):
            anio += 1
        nombre = _CAMPO_EN_EL_TITULO.sub("", nombre)
        nombre = re.sub(r"(?:\s+(?:[^\w\s]+|\b\w{1,2}\b))+\s*$", lambda m: m.group(0) if re.search(r"\b(?:\d|I{1,3}|IV)\b", m.group(0)) else "", nombre).strip(" :|.-'")
        if len(nombre) < 5:
            continue
        practica = re.match(r"(?i)^pr[aá]cticas?\s+profe\s?sionalizantes?\s*(\d)", nombre)
        if practica:
            _agregar(materias, f"Prácticas Profesionalizantes {practica.group(1)}", anio)
            continue
        variantes = [nombre] + [limpias[c] for c, _, _ in process.extract(
            comparison_key(nombre), limpias.keys(), scorer=fuzz.ratio, score_cutoff=88, limit=6)]
        elegida = max((_sin_marcas(v) for v in variantes), key=lambda v: (min(
            (frecuencia[p] for p in comparison_key(v).split() if len(p) > 2), default=0), v != v.upper()))
        _agregar(materias, elegida, anio)
    nombres = {n for n, _ in materias}
    if ("Prácticas Profesionalizantes 1" not in nombres and "Prácticas Profesionalizantes 2" in nombres
            and re.search(r"(?i)pr[aá]ctica\w*\s+profesionalizantes?\s*1\b", texto)):
        primeras = [n for n, (_, a) in enumerate(materias) if a == 1]
        if primeras:
            materias.insert(primeras[-1] + 1, ("Prácticas Profesionalizantes 1", 1))
    return desde_el_primero(materias)


def plan_modulos_ocr(ruta: str) -> list[tuple[str, int]]:
    """``modulos_por_carga_horaria`` over the scanned file, read by OCR."""
    from pathlib import Path

    from rumbo_scraper.parsers.ocr import texto

    return modulos_por_carga_horaria(texto(Path(ruta), paginas=60))


plan_modulos_ocr.ruta = True  # type: ignore[attr-defined]


_ANIO_DE_FILA = re.compile(r"(?i)^([1-4])\s?(?:°|º|ro|do|er|to)\.?(?:\s*año)?$")
_UNIDAD_CON_NUMERO = re.compile(r"^(\d{1,2})\s?[.\-–]\s?(?=\D)(.{3,})$")


def unidades_de_tablas_numeradas(filas: list[list[str | None]]) -> list[tuple[str, int]]:
    """Buenos Aires' structure tables that number their units: the year in the first column ("1° AÑO", "2do") and every
    unit as "7. Name", left to right and top to bottom. Only the run 1, 2, 3... is taken; anything out of turn (a
    certificate, a repeated cell) is not a unit of the plan. A name that ends in "y" or "de" goes on in the cell below;
    with nothing there, the table is not read."""
    limpias = [[" ".join((c or "").split()) for c in fila] for fila in filas]
    materias: list[tuple[str, int]] = []
    anio = 0
    for i, celdas in enumerate(limpias):
        marca = next((m for c in celdas[:2] if (m := _ANIO_DE_FILA.match(c))), None)
        if marca:
            anio = int(marca.group(1))
        for j, celda in enumerate(celdas):
            unidad = _UNIDAD_CON_NUMERO.match(celda)
            if not (unidad and anio and int(unidad.group(1)) == len(materias) + 1):
                continue
            nombre = unidad.group(2)
            if re.search(r"(?i)\b(y|e|de|del|la|las|los|en|para|al|con)$", nombre):
                abajo = limpias[i + 1][j] if i + 1 < len(limpias) and j < len(limpias[i + 1]) else ""
                if not abajo or _UNIDAD_CON_NUMERO.match(abajo):
                    return []
                nombre = f"{nombre} {abajo}"
            materias.append((nombre.strip(" .*"), anio))
    return materias if materias and materias[0][1] == 1 else []


def plan_pba_tabla_numerada(ruta: str) -> list[tuple[str, int]]:
    """`unidades_de_tablas_numeradas` over the ruled tables of a design's PDF."""
    import pdfplumber

    with pdfplumber.open(ruta) as documento:
        filas = [fila for pagina in documento.pages for tabla in pagina.extract_tables() for fila in tabla]
    return unidades_de_tablas_numeradas(filas)


plan_pba_tabla_numerada.ruta = True
