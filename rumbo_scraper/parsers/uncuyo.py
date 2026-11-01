"""The careers of the Universidad Nacional de Cuyo, from its catalogue.

``uncuyo.edu.ar/estudios/grado`` lists every grado and pregrado career as a
card with the name it is known by, its official name when it differs, the
unit that teaches it as the site abbreviates it and the link to its page:

    <span class="nombre_corto">Tecnicatura en Quirófano</span>
    <span class="nombre">Tecnicatura Universitaria en Quirófano</span>
    <span class="facultad">Cs. Médicas</span>

The card does not say where a career is taught: the Facultad de Ciencias
Aplicadas a la Industria is in San Rafael, the rest mostly in Mendoza, and
which is which the catalogue does not say.
"""

from __future__ import annotations

import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from rumbo_scraper.normalizers.text import clean_text
from rumbo_scraper.parsers.unc import CarreraDeLaGuia

CATALOGO = "https://www.uncuyo.edu.ar/estudios/grado"
_PREGRADO = re.compile(r"(?i)^(?:tecnicatura|t[ée]cnic[oa])\b")
_CICLO = re.compile(r"(?i)^ciclo\b")


def nombre_de_la_unidad(texto: str) -> str:
    """"Cs. Médicas" -> "Facultad de Ciencias Médicas", "Inst. Balseiro" ->
    "Instituto Balseiro"."""
    nombre = re.sub(r"\bCs\.\s*", "Ciencias ", clean_text(texto))
    if nombre.startswith("Inst."):
        return clean_text(re.sub(r"^Inst\.\s*", "Instituto ", nombre))
    return "Facultad de " + nombre


def leer_catalogo(html: str, pagina: str = CATALOGO) -> list[CarreraDeLaGuia]:
    carreras = []
    for tarjeta in BeautifulSoup(html or "", "html.parser").select("div.card-estudio"):
        enlace = tarjeta.select_one(".card-title a[href]")
        corto = tarjeta.select_one("span.nombre_corto")
        oficial = tarjeta.select_one("span.nombre")
        facultad = tarjeta.select_one("span.facultad")
        if not enlace or not corto or not facultad:
            continue
        nombres = [clean_text(n.get_text(" ")) for n in (oficial, corto) if n]
        # A completion cycle takes a student who holds a degree already.
        if any(_CICLO.match(n) for n in nombres):
            continue
        nombre = nombres[0]
        unidad = nombre_de_la_unidad(facultad.get_text(" "))
        carreras.append(CarreraDeLaGuia(
            nombre, unidad, "Instituto" if unidad.startswith("Instituto") else "Facultad",
            urljoin(pagina, enlace["href"].strip()),
            "Pregrado" if _PREGRADO.match(nombre) else "Grado"))
    return carreras


# The plan on a career's page: "Plan de estudios:", then each year ("Primer
# Año", ..., "Quinta año" as one page writes it), each term, and the
# subjects one per line, until the degree it awards ("Al finalizar la carrera
# obtendrás el título de:").
_INICIO_DEL_PLAN = re.compile(r"(?i)^plan de estudios:?$")
# "Primer Año", "Quinta año", "Primer Año:", "1er Año", "2do Año".
_ANIO = re.compile(r"(?i)^(primer|segund|tercer|cuart|quint|sext|1er|2do|3er|4to|5to|6to|\d)[oa]?\s*[°º]?\s+a[ñn]o\s*:?$")
_ANIOS = {"primer": 1, "segund": 2, "tercer": 3, "cuart": 4, "quint": 5, "sext": 6,
          "1er": 1, "2do": 2, "3er": 3, "4to": 4, "5to": 5, "6to": 6}
_PERIODO = re.compile(r"(?i)^(?:primer|segundo)\s+(?:semestre|cuatrimestre)$|^anual(?:es)?$")
_FIN_DEL_PLAN = re.compile(r"(?i)^(?:al finalizar|normativa|unidad acad[ée]mica|otras carreras|inscripciones"
                           r"|\*|(?:materias|espacios curriculares|cursos|asignaturas)\s+optativ|optativas?\s*:?$)")
# ("Optativa*", a year's slot, is not the electives' heading "Optativas:".)


def leer_plan(html: str) -> list[tuple[str, int]]:
    soup = BeautifulSoup(html or "", "html.parser")
    for parte in soup.find_all(["script", "style", "nav", "header", "footer"]):
        parte.decompose()
    materias: list[tuple[str, int]] = []
    dentro, anio = False, None
    for linea in soup.get_text("\n").split("\n"):
        linea = clean_text(linea)
        if not linea:
            continue
        if _INICIO_DEL_PLAN.match(linea):
            dentro = True
            continue
        if not dentro:
            continue
        if _FIN_DEL_PLAN.match(linea):
            break
        encabezado = _ANIO.match(linea)
        if encabezado:
            clave = encabezado.group(1).lower()
            anio = _ANIOS.get(clave) or int(clave)
            continue
        if _PERIODO.match(linea) or not anio or linea.endswith(":") or len(linea) > 120:
            continue
        # A year's elective slot ("Optativa*"): not a subject.
        if re.fullmatch(r"(?i)optativas?\s*\**", linea):
            continue
        if linea not in [m for m, _ in materias]:
            materias.append((linea, anio))
    return materias


# The same plan as a table, one cell a row: a row for each year, a row for
# each term ("Anual:", "Primer Semestre:") and one for each subject. The
# electives are not the plan's subjects here: a heading of them ("Optativas:")
# skips the rows under it until the next year, an elective row ("Optativa:
# Inglés") skips only itself. The notes after the plan end it.
_FIN_DE_LA_TABLA = re.compile(r"(?i)^(?:para obtener|al finalizar)")
# Rows of trajectories ("Trayecto Periodismo…"): the student takes one of
# them, so the table is not one plan.
_TRAYECTOS = re.compile(r"(?i)^(?:trayecto\b|materias \d)")
_TITULO_DE_OPTATIVAS = re.compile(r"(?i)^(?:espacios curriculares )?optativ(?:as|os)"
                                  r"(?:\s+(?:anual(?:es)?|primer\s+semestre|segundo\s+semestre|cuatrimestral))?\s*:?$")
_OPTATIVA_DE_UNA_FILA = re.compile(r"(?i)^(?:optativas?|electivas?)(?:\s+[IVX\d]+)?\s*:\s*\S")
_SUBTITULO_DE_TERMINO = re.compile(r"(?i)^(?:anual(?:es)?|(?:primer|segundo)\s+(?:semestre|cuatrimestre))\s*[:;]?$")
# A row that is a rule or a slot, not a subject: "Optativa/Electiva I", "2 Electivas",
# "Espacio curricular optativo", "Idioma: Inglés o Francés se podrá acreditar…", "NOTA: (*)…".
_NO_ES_UNA_MATERIA = re.compile(r"(?i)\b(?:optativ|electiv)|^espacio\s+(?:curricular\s+)?(?:optativo|electivo)"
                                r"|^idioma\s*(?::|$)|^nota\b|^\(\*\)|\bacreditar\b"
                                r"|\bsolo examen\b|\bEC de\b|\(se cursa\b")


def leer_plan_tabla(html: str) -> list[tuple[str, int]] | None:
    """The plan of a page whose table has one cell a row. ``None`` when the
    page has no such table; ``[]`` when a subject's name is broken on the page
    ("Preparacio?n"): a name not written as the document has it is not loaded."""
    soup = BeautifulSoup(html or "", "html.parser")
    filas = []
    for fila in soup.find_all("tr"):
        celdas = [clean_text(c.get_text(" ")) for c in fila.find_all(["td", "th"])]
        celdas = [c for c in celdas if c]
        if len(celdas) == 1:
            filas.append(celdas[0])
    if not any(_ANIO.match(linea) for linea in filas):
        return None
    materias: list[tuple[str, int]] = []
    anio, bloque_optativo = None, False
    for linea in filas:
        if _FIN_DE_LA_TABLA.match(linea):
            break
        if _TRAYECTOS.match(linea):
            return []
        encabezado = _ANIO.match(linea)
        if encabezado:
            clave = encabezado.group(1).lower()
            anio, bloque_optativo = _ANIOS.get(clave) or int(clave), False
            continue
        if _TITULO_DE_OPTATIVAS.match(linea):
            bloque_optativo = True
            continue
        if bloque_optativo or not anio or _SUBTITULO_DE_TERMINO.match(linea):
            continue
        # A heading that groups the rows under it ("Rotaciones clínicas:", "Optativa 1:"
        # with its options): whether those rows are the plan's or its choices is not
        # on the page, so the plan is not read.
        if linea.endswith(":") and not _OPTATIVA_DE_UNA_FILA.match(linea):
            return []
        # (A row of a whole sentence, a seminar's list of areas, is no subject's name.)
        if _OPTATIVA_DE_UNA_FILA.match(linea) or len(linea) > 150 or _NO_ES_UNA_MATERIA.search(linea):
            continue
        if re.search(r"\w\?\w", linea):
            return []
        if (linea, anio) not in materias:
            materias.append((linea, anio))
    return materias
