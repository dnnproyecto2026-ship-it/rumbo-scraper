"""Export the corrected catalogue, as the application's importer reads it.

The application (``~/Desktop/Rumbo``) imports the catalogue with
``database/scripts/importar_scraper.py``, which read the ``*_completo.json``
artifacts. Those are what each reading found, before the corrections applied
in this database afterwards: the sibling pages taken for careers, the lines
taken for addresses, the plans read later for the adapters, UCES's and
Favaloro's postgraduates. The database is the corrected catalogue, so this
writes it out whole in the shape the importer already understands, one entry
per university with the sections of the contract under ``datos``.

Student life, authorities and contacts go too, since the application's
migration 0028 gave them tables of their own.

    python -m rumbo_scraper.database.exportar_catalogo
"""

from __future__ import annotations

import argparse
import glob
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse
from typing import Any

from rumbo_scraper.normalizers.text import comparison_key

SALIDA = Path("data/catalogo_depurado.json")
VERIFICACIONES = Path("data/verificaciones.json")


def _urls_de_los_artefactos() -> dict[tuple[str, str], str]:
    """The page of each career, which only the readings kept.

    ``ofertas_academicas`` holds the address of the 663 offers that have a
    campus; the rest of the careers have theirs in the reading that found
    them, under the same name the database gives them.
    """
    urls: dict[tuple[str, str], str] = {}
    # A career's own page found in its faculty's list (`paginas_propias`)
    # goes before any reading's.
    propias = Path("data/urls_propias.json")
    for universidad, carreras in (json.loads(propias.read_text()) if propias.exists() else {}).items():
        for carrera, url in carreras.items():
            urls[(universidad, carrera)] = url
    # A university's official guide of careers (``*_guia_completo.json``)
    # goes first: its link is the university's, a crawl's is a guess.
    for archivo in sorted(glob.glob("data/*_completo.json"), key=lambda a: "_guia_" not in a):
        try:
            datos = json.loads(Path(archivo).read_text(encoding="utf-8"))["datos"]
            universidad = datos["universidades"][0]["nombre_oficial"]
        except (KeyError, IndexError, ValueError):
            continue
        for oferta in datos.get("ofertas") or []:
            if oferta.get("url_oficial") and oferta.get("carrera_nombre"):
                urls.setdefault((universidad, oferta["carrera_nombre"]), oferta["url_oficial"])
    return urls


_UN_CICLO = re.compile(
    r"\bccc\b|\bciclos? de (?:complementacion|licenciatura|profesorado|traductorado)\b|"
    r"complementacion curricular|\((?:ciclo|complementacion)\b|licenciatura \(ciclo\)")


# Named for whom it is: "... para egresados", "Licenciatura en Administración
# para Contadores Públicos", "Plan Especial para Profesores".
_PARA_TITULADOS = re.compile(
    r"\bpara (?:egresad|graduad|tecnic|profesor|docent|contador|licenciad|titulad)|\bplan especial para\b")
# Or its own description says it is one: "Este Ciclo de Complementación
# Curricular le permite..." (UNLaM), "La carrera se denomina 'Licenciatura en
# Gestión Ambiental - Ciclo de Licenciatura'" (UTN), "Página sobre el Ciclo de
# Complementación Curricular de..." (UCC). A career that only mentions one
# ("ofrece además un ciclo...") is not.
_SE_DICE_CICLO = re.compile(
    r"\b(?:este|sobre el|denomina [^.]{0,120}?)\s*ciclo de (?:complementacion|licenciatura)\b")


# Or its page says so where it gives the length: "Duración: 2 años (Ciclo de
# licenciatura)" (the UBP's distance licenciaturas, which take a previous
# title). Read from the page the verifier keeps (`verificar_catalogo`'s
# cache); a page of several careers, each a section of it ("#..."), is not
# any one's.
# Or under its name, with the resolution that approved it: "Licenciatura en
# Logística Integral Ciclo de Complementación Curricular Resolución Ministerial
# 1388/2017" (the UB's distance licenciaturas).
_SU_PAGINA_DICE_CICLO = re.compile(
    r"\bduracion:? (?:\d[\d ,]*|un|dos|tres) (?:ano|anos|cuatrimestres)(?: y medio)? ciclo de (?:licenciatura|complementacion)\b"
    r"|\bciclo de complementacion curricular resol(?:ucion)?\.? ministerial\b"
    # Its technical sheet: "Carrera: Licenciatura en Lengua Inglesa - Ciclo de
    # Complementación Curricular. Título final: ..." (the UB's).
    r"|\bcarrera:? [a-z ,]{3,90}? ciclo de complementacion curricular titulo final\b")


# The UTN's catalogue files each career under its kind, in the address:
# "id_tipos_carreras=2" is its "Ciclos de Complementación Curricular".
_CICLO_DE_LA_UTN = re.compile(r"^https?://(?:www\.)?utn\.edu\.ar/.*[?&]id_tipos_carreras=2(?:&|$)")


def la_pagina_dice_ciclo(url: str | None) -> bool:
    import hashlib

    if url and _CICLO_DE_LA_UTN.match(url):
        return True
    if not url or urlparse(url).fragment:
        return False
    archivo = Path("data/verificacion") / (hashlib.md5(url.encode()).hexdigest() + ".json")
    try:
        texto = json.loads(archivo.read_text()).get("texto") or ""
    except (OSError, ValueError):
        return False
    # Or its title, where the page begins, names it one: "Licenciatura en
    # Filosofía – Ciclo de Complementación Curricular" (UNGS), "Licenciatura en
    # Educación CCC | Universidad Siglo 21". (Not a menu that lists the
    # university's cycles: the title begins with the career.)
    titulo = texto[:120]
    if re.match(r"(?:licenciatura|profesorado|tecnicatura|ingenieria|ciclo)\b", titulo) and _UN_CICLO.search(titulo):
        return True
    return bool(_SU_PAGINA_DICE_CICLO.search(texto))


# A diploma is not a degree, and a programme its page calls ended is offered
# by no one: UCALP's "Diplomatura en Auditoría Gubernamental (actividad
# finalizada)" had reached the degrees. (A national university's
# "Diplomatura de Pregrado" is an official pregrado title, as the UNR's.)
_NO_ES_UNA_CARRERA = re.compile(r"^diplomatura\b(?! de pregrado)|\bactividad finalizada\b")


def no_es_una_carrera(nombre: str) -> bool:
    return bool(_NO_ES_UNA_CARRERA.search(comparison_key(nombre)))


def es_un_ciclo(nombre: str, descripcion: str | None = None) -> bool:
    nombre = comparison_key(nombre)
    return bool(_UN_CICLO.search(nombre) or _PARA_TITULADOS.search(nombre)
                or _SE_DICE_CICLO.search(comparison_key(descripcion or "")))


# --- the name a career is shown under ---------------------------------------
#
# The same career reached the database several times over, because each site
# names its variants as if they were careers of their own: "Abogacía" and
# "Abogacía a distancia", "Contador Público" and "Contador Público (Pilar)",
# "Arquitectura" and "Arquitectura (9)", "Ingeniería Electrónica" and
# "Ingeniería en Electrónica". A student sees one career. Here each name is
# brought to the career it names, the modality and the campus it carried are
# kept on the offer, and careers that come out the same are merged.

_MODALIDAD_EN_EL_NOMBRE = re.compile(
    r"\s*[\(\-–]?\s*(?:modalidad\s+)?(?P<modo>a distancia|online|virtual|semipresencial|"
    r"presencial)\s*[\)\-–]?\s*$", re.I)
_COLA_PUBLICITARIA = re.compile(
    r"\s+(?:conoc[ée] la carrera|la um est[áa] donde vos est[áa]s|en la cat[óo]lica)\s*$", re.I)
_SIN_MAYUSCULA = frozenset("de del la las los el y e en a al con para por o u".split())
_STOP = frozenset("de del la las los el y e en con".split())
# A block of subjects published as if it were a degree: "Arquitectura I a V y PFC".
# The Ministry's national guide of degrees: a checklist, not the university's own page.
_ES_LA_GUIA = re.compile(r"^https?://(?:www\.)?guiadecarreras\.siu\.edu\.ar/")
_UN_BLOQUE_DE_MATERIAS = re.compile(r"\b[ivx]+ a [ivx]+\b")
# A university's department read as a career from its menu (UNLaM's
# "Ingeniería e Investigaciones Tecnológicas" gives several engineerings).
_UN_DEPARTAMENTO = re.compile(r"^(departamento de )?ingenieria e investigaciones tecnologicas$")


def _titulo(nombre: str) -> str:
    """ "CONTADOR PÚBLICO" -> "Contador Público"; leaves mixed case alone."""
    palabras = nombre.split()
    salida = []
    for i, palabra in enumerate(palabras):
        # Four letters or fewer in capitals is an acronym: "TUIB", "IAG", "UBA".
        sigla = len(palabra.strip("()")) <= 4 and palabra.lower() not in _SIN_MAYUSCULA
        if palabra.isupper() and len(palabra) > 1 and not sigla:
            minuscula = palabra.lower()
            palabra = minuscula if i and minuscula in _SIN_MAYUSCULA else minuscula.capitalize()
        elif palabra.isupper() and palabra.lower() in _SIN_MAYUSCULA and i:
            palabra = palabra.lower()
        salida.append(palabra)
    return " ".join(salida)


def nombre_de_la_carrera(nombre: str, sedes: list[str]) -> tuple[str, str | None, str | None]:
    """The career a name names, and the modality and campus it carried."""
    n = re.sub(r"^[^\wÁÉÍÓÚÑáéíóúñ¿¡]+|^_+", "", nombre or "").strip()
    n = _COLA_PUBLICITARIA.sub("", n)
    modalidad = None
    m = _MODALIDAD_EN_EL_NOMBRE.search(n)
    if m and m.start() > 0:
        modo = comparison_key(m.group("modo"))
        modalidad = {"online": "a distancia", "virtual": "a distancia"}.get(modo, modo)
        n = n[:m.start()]
    n = re.sub(r"\s*\(\d+\)$", "", n)
    # The acronym a site puts after the name: "... Sexual Integral (ESI)".
    n = re.sub(r"\s*\([A-ZÁÉÍÓÚÑ]{2,8}\)$", "", n)
    n = re.sub(r"(?i)\s*\(compartid[oa] con[^)]*\)$", "", n)
    sede = None
    m = re.search(r"\s*\(([^)]*)\)$", n)
    if m:
        dentro = comparison_key(m.group(1))
        encontrada = next((s for s in sedes if dentro and dentro in comparison_key(s)), None)
        if encontrada:
            sede, n = encontrada, n[:m.start()]
    n = re.sub(r"^Lic\.?\s+en\s+", "Licenciatura en ", n).rstrip(" +-–")
    n = _titulo(" ".join(n.split()))
    # "ingenieria electrica": a name written all in lower case gets its capital.
    if n and n[0].islower():
        n = n[0].upper() + n[1:]
    return n, modalidad, sede


def formas_nacionales(nombres: list[str]) -> dict[str, str]:
    """One spelling per career name across the country: "Ingenieria
    electrica" at one university and "Ingeniería Eléctrica" at another are
    one career, not two in the catalogue. The spelling kept is the one
    without a capital inside a word ("AntropologÍa"), then the one with the
    most accents, then the most used, then the one with more capitals."""
    variantes: dict[str, Counter[str]] = defaultdict(Counter)
    for nombre in nombres:
        variantes[clave_nacional(nombre)][nombre] += 1

    def puntaje(nombre: str, veces: int) -> tuple[int, int, int, int]:
        rara = len(re.findall(r"[a-záéíóúñ][A-ZÁÉÍÓÚÑ]", nombre))
        tildes = sum(ch in "áéíóúÁÉÍÓÚ" for ch in nombre)
        # The name most places use: "Profesorado de Educación Primaria" (620)
        # over "Profesorado en Educación Primaria" (35).
        return (-rara, veces, tildes, sum(ch.isupper() for ch in nombre))

    return {clave: max(cuenta.items(), key=lambda item: puntaje(*item))[0]
            for clave, cuenta in variantes.items() if len(cuenta) > 1}


# The words that join a career's name and change nothing of what it is:
# "Ingeniería en Informática" and "Ingeniería Informática", "Profesorado de
# Historia" and "Profesorado en Historia", "Higiene y Seguridad en el
# Trabajo" and "del Trabajo".
_CONECTORES = {"en", "de", "del", "la", "las", "los", "el", "para", "a", "al"}


def clave_nacional(nombre: str) -> str:
    """Two spellings of one career: accents, capitals, punctuation, the
    connecting words and the gendered endings ("Contador/a Público/a") left
    out. The words that name a different degree ("Universitario", "Sistemas
    de Información") stay."""
    k = comparison_key(re.sub(r"(?<=\w)/(?:a|as|o|os)\b", "", nombre))
    return " ".join(w for w in re.findall(r"[a-z0-9]+", k) if w not in _CONECTORES)


def clave_de_carrera(nombre: str) -> str:
    """Two names of one career share this: accents, punctuation, connecting
    words and word order left out."""
    palabras = re.findall(r"[a-z0-9]+", comparison_key(nombre).replace("licenciatura", "lic"))
    return " ".join(sorted({p for p in palabras if p not in _STOP}))


# --- what a plan lists that is not a subject --------------------------------
#
# The plan readers took whatever a page listed under a year, and three kinds
# of line came in that no student takes: the questions of a FAQ block
# ("¿Cuánto dura la carrera?"), the degree a plan awards on the way
# ("TÉCNICO/A UNIVERSITARIO/A EN MARKETING", "Licenciado/a en ..."), and the
# buttons around the plan ("Quiero inscribirme", "Consultas"). A comparison
# that says a university teaches "Quiero inscribirme" and the other does not
# is worse than one that says nothing, so these do not leave.
#
# Palermo prints each subject with its codes and the module it belongs to
# glued on: "Diseño Industrial I 022096 | 026490 ESTILO Personalizar para
# diferenciar (...)". The subject is what comes before the first code.

_CODIGO_DE_MATERIA = re.compile(r"\s+\d{5,6}\b")
_NO_ES_UNA_MATERIA = re.compile(
    r"^(?:licenciad[oa]s?\b|licenciatura\b|tecnic[oa]s?(?:/a)? universitari|tecnicatura\b|"
    r"ingenier[oa](?:/a)? en\b|abogad[oa]$|contador(?:/a)? publico|carrera de grado$|"
    r"consultas?\b|quiero\b|inscribi|matriculate\b|presenta la\b|proceso de admision|"
    r"programas? relacionados?$|universidad \S+$|titulo\b|"
    # "Segundo Cuatrimestre Finanzas Empresariales Management del ...": a
    # whole term run into one line. Its subjects cannot be told apart.
    r"(?:primer|segundo|tercer|cuarto|quinto|sexto|septimo|octavo|noveno|decimo)[oa]? "
    r"(?:cuatrimestre|semestre)\b)"
)


_NUMERAL_ROMANO = re.compile(r"^(?=[IVX])X{0,3}(?:IX|IV|V?I{0,3})[.:,]?$")


def _materia_sin_mayusculas(nombre: str) -> str:
    """ "PSICOLOGÍA EN LAS EMPRESAS" -> "Psicología en las empresas". UADE escribe el plan en mayúsculas, y al
    lado de otra universidad parece que grita. Sólo el nombre escrito todo en
    mayúsculas; los números romanos quedan: "MATEMÁTICA II" -> "Matemática II".
    """
    if not nombre.isupper() or len(nombre) <= 4:
        return nombre
    palabras = []
    for i, palabra in enumerate(nombre.split()):
        if _NUMERAL_ROMANO.match(palabra):
            palabras.append(palabra)
        elif i == 0:
            palabras.append(palabra.capitalize())
        else:
            palabras.append(palabra.lower())
    return " ".join(palabras)


# What a plan's document has around its subjects and the reader took for
# one: an address, a link, a file, a bibliography entry ("Ed. Trillas",
# "Recuperado de"), a letter repeated down a column ("c c c c").
_NO_ES_UN_NOMBRE = re.compile(
    r"@|https?:|www\.|\.(?:pdf|html?|php|docx?)\b|\b(?:isbn|ediciones)\b"
    # A publisher is "Editorial" and its name ("Editorial Paidós"); a subject
    # may end in the adjective ("Diseño Editorial", "Taller Editorial I").
    r"|\beditorial (?-i:(?!(?:I|II|III|IV|V|VI)\b)[A-ZÁÉÍÓÚ][a-záéíóúñ])"
    # (Letters only: a subject's "2 y 3 Año" is three one-character words too.)
    r"|\b(?:ed|pp|vol)\.|recuperado de|\bet al\b|(?:\b[^\W\d_]\b\s+){3}"
    # A page's banners, videos, address and notes read as a plan's lines ("A
    # cincuenta años del Golpe Nunca Más", "▶ Ver video en YouTube", "Paseo del
    # Bosque s/n", "Computación se podrá acreditar en cualquier momento ...").
    r"|youtube|\bver video\b|nunca m[áa]s|a[ñn]os de democracia|aniversario de la creaci"
    r"|^campus con\b|^otro requisito\b|\bavda\.|\bcp\s*\d{4}\b|\bs/n\b|se podr[áa]n?\s+acreditar"
    r"|^extracurricular|^(?:anuales|universitarios)$"
    # A postgraduate page's approvals, fees, staff and filters read as its
    # plan ("Resolución Ministerial 1578/15", "Acreditada por CONEAU Res. Nº
    # 497/2021", "1 matrícula + 8 cuotas", "Co-Director", "Días y horarios de
    # cursada", "Discontinuado"), and its goals ("Impartir docencia a nivel
    # superior").
    r"|^resoluci[óo]n (?:ministerial|rectoral|decanal|de estudiante|por coneau)|^resoluci[óo]n n[°º]"
    r"|acreditad[ao] por coneau|carrera aprobada por|aprobad[ao] por (?:rm|resoluci)"
    r"|\bmatr[íi]cula\b.*\bcuotas?\b|procedimiento en caso de mora|^aranceles\b"
    r"|^d[íi]as y horarios\b|^(?:equipo docente|co-?director[a]?|coordinador[a]? acad[ée]mic[oa]|presentaci[óo]n)$"
    r"|^(?:cualquiera\s*-?|discontinuado|aplicar|vigente|trayecto (?:no )?estructurado)$"
    r"|^(?:valorar|llevar a cabo|fortalecer|impartir) |^eje tem[áa]tico\b"
    # The degree a plan awards, gendered ("Ingeniero/a electromecánico/a"),
    # and the headings of its annex ("Contenidos mínimos de las materias",
    # "Tabla").
    r"|^(?:ingenier|licenciad|t[ée]cnic|profesor|bachiller|analista)[oa]?/[oa]s?\b"
    r"|^contenidos m[íi]nimos\b|^tabla$"
    # A plan table's sum and a prerequisite note: "Totales", "TODO 1º AÑO
    # APROBADO (1-9)".
    r"|^totales?$|^todo \d", re.I)
# What a plan adds after a subject's name: its hours, credits or
# prerequisites ("Fenomenología (18hs.)", "Sanidad Vegetal – 4 UCAs",
# "Planeamiento y Control Financiero (correlativa 3)").
_AGREGADO_AL_NOMBRE = re.compile(
    r"\s*(?:\(\s*\d+(?:[.,]\d+)?\s*(?:hs?\.?|horas?(?: reloj| c[áa]tedra)?|ucas?|cr[ée]ditos?)\.?\s*\)"
    r"|[–-]\s*\d+(?:[.,]\d+)?\s*(?:ucas?|cr[ée]ditos?)|\(correlativas? [^)]*\))\s*$", re.I)
# The mark that sends a subject to a footnote: "(**) Análisis Político",
# also after the name: "Bioprocesos I (***)", "Práctica Pre-Profesional (***) (****)".
_LLAMADA = re.compile(r"^\(\*+\)\s*|(?:\s*\(\*+\))+$")
# A bullet or dash before the name, a period after it: "-Cambio climático."
_VINETA = re.compile(r"^[-–—•·>]+\s*")
MAS_LARGO = 150


def nombre_de_la_materia(nombre: str | None) -> str | None:
    """The subject a plan line names, or None when the line names none."""
    # A PDF's typographic ligatures ("Planiﬁcación") are two letters.
    n = (nombre or "").replace("\ufb01", "fi").replace("\ufb02", "fl")
    n = _CODIGO_DE_MATERIA.split(" ".join(n.split()), maxsplit=1)[0].strip()
    # A footnote of the plan ("* a partir del plan 2017...", "(***) La carga
    # horaria...") is not a subject; a bullet in front of one is not its name.
    # The mark before a sentence is the footnote itself: "(***) La carga horaria total ...".
    if re.match(r"\(\*+\)\s*(?:la|el|los|las|se)\s", n, re.I):
        return None
    n = _LLAMADA.sub("", n)
    if n.startswith(("*", "(")):
        return None
    n = _AGREGADO_AL_NOMBRE.sub("", _VINETA.sub("", n)).rstrip(" .;,:")
    # A name the page cut in two starts with the piece's first word in lower
    # case ("de Carga", "sector"); a subject's name starts with a capital.
    if n[:1].islower() or len(n) > MAS_LARGO or _NO_ES_UN_NOMBRE.search(n):
        return None
    # A question is a FAQ entry, unless it is the title of a seminar that
    # asks one halfway: "Derechos Humanos ¿paradigma vigente ...?".
    if len(n) < 3 or n.startswith("¿") or n.endswith("?") and "¿" not in n[1:] \
            or any(signo in n for signo in "¡!"):
        return None
    if _NO_ES_UNA_MATERIA.match(comparison_key(n)):
        return None
    return _materia_sin_mayusculas(n)


def _verificadas(ruta: Path) -> list[tuple[str, dict[str, Any]]]:
    if not ruta.exists():
        return []
    return [(universidad, fila)
            for universidad, hallado in (json.loads(ruta.read_text()).get("universidades") or {}).items()
            for fila in hallado.get("materias") or []]


def materias_corregidas(ruta: Path = VERIFICACIONES) -> dict[tuple[str, str, str], str]:
    """The name the plan gives a subject the reader glued a code to
    ("Agroecología CFB" is "Agroecología" in the plan), by (university,
    career, subject as read)."""
    return {(universidad, fila["carrera"], fila["materia"]): fila["como_la_dice_la_fuente"]
            for universidad, fila in _verificadas(ruta) if fila.get("como_la_dice_la_fuente")}


def materias_contradichas(ruta: Path = VERIFICACIONES) -> set[tuple[str, str, str]]:
    """The subjects the career's own plan, found on the university's site,
    does not have: (university, career, subject).

    The verifier (`database.verificar_catalogo`) says a subject is not in the
    plan only when it found the plan: at least half of the career's subjects
    are in it, word for word. What is left out is what the reader took for a
    subject and the plan does not list: a bibliography entry, a column's
    heading, a name with a code glued to it. A wrong subject is worse than a
    missing one, so they are not exported.
    """
    return {(universidad, fila["carrera"], fila["materia"])
            for universidad, fila in _verificadas(ruta) if fila["estado"] == "no_lo_dice"}


# More subjects than this in one year of a plan is not a year: it is the
# pool of electives listed under the last year as if it were taken whole
# (UNAHUR's Enfermería, 45 in the fifth), or a whole plan filed under one
# year (the UCC's Computación, 21 in the fifth and none before). The plan
# reader refuses these now; this keeps the ones read before it out too.
MAS_POR_ANIO = 20


TEXTO_DE_PAGINA = Path("relevamiento/texto_de_pagina.json")
# What no plan calls a subject, whatever the university: a site's own buttons and forms, and the gambling spam injected in a page.
_NUNCA_ES_MATERIA = re.compile(
    r"(?i)jojobet|giri[sş]|\bcasino\b|^(?:cerrar|cont[aá]ctanos|preguntas frecuentes|te reconocemos asignaturas\b.*|"
    r"d[eé]janos tus datos\b.*|complet[aá] (?:tus datos|el formulario)\b.*|solicit[aá] informaci[oó]n\b.*|"
    r"atenci[oó]n de lunes\b.*|pre-?inscripci[oó]n abierta\b.*|cuerpo (?:docente|de profesores)\b.*|"
    # An events box, a progress bar, a term's or year's heading, and the CONEAU line under a programme's name.
    r"registrarse|ver agenda completa|m[aá]s info|pr[oó]ximos eventos|testimonios(?: de graduados)?|reuni[oó]n informativa\b.*|"
    r"caf[eé] virtual\b.*|elegir centro regional\b.*|progreso: *\d+% completado|\d+% online|"
    r"[1-6](?:er|do|ro|to|vo)\.? *(?:a[nñ]o|cuatrimestre|semestre)|materias?|asignaturas?|"
    # A table's own column or total row, and a fee read from the price list under a programme.
    r"anual|total|observaciones|(?:u\$s|\$) *[\d.,]+|sub ?total(?: nivel)?|total de horas\b.*|carga horaria total\b.*|total general|"
    r"(?:n\.?o\s*)?res(?:\.|oluci[oó]n)?\s*coneau\b.*|acreditaci[oó]n coneau por\b.*|acreditado por resoluci[oó]n de coneau\b.*|resfc-.*)$")


def sin_texto_de_pagina(sigla: str, materias: list[dict[str, Any]], ruta: Path = TEXTO_DE_PAGINA) -> list[dict[str, Any]]:
    """Without the page's own text read as subjects: what never is one, and
    the names of a menu or a staff list already found in a career's plan
    (``relevamiento/texto_de_pagina.json``: university, career, names), so a
    new reading of the same page does not bring them back."""
    filas = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []
    vistos = {(f["universidad"], comparison_key(f["carrera"]), comparison_key(n)) for f in filas for n in f["nombres"]}
    return [m for m in materias if not _NUNCA_ES_MATERIA.search(m["nombre_materia"].strip())
            and (sigla, comparison_key(m["carrera_o_programa"]), comparison_key(m["nombre_materia"])) not in vistos]


def sin_planes_amontonados(materias: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The subjects, without the plans that have a year with more than
    ``MAS_POR_ANIO``: a wrong plan is worse than none."""
    por_anio: dict[tuple[str, Any], int] = defaultdict(int)
    for m in materias:
        if m["anio_cursada"] is not None:
            por_anio[(m["carrera_o_programa"], m["anio_cursada"])] += 1
    amontonados = {programa for (programa, _), n in por_anio.items() if n > MAS_POR_ANIO}
    return [m for m in materias if m["carrera_o_programa"] not in amontonados]


def _profesorado_y_licenciatura(a: str, b: str) -> bool:
    """The Profesorado and the Licenciatura of one discipline ("Profesorado de
    Filosofía", "Licenciatura en Filosofía"): a faculty may publish a single
    page and a single list for both (UNJu Humanidades'), and they share it
    rightly."""
    from rumbo_scraper.database.par_de_carrera import _palabras

    (propias_a, titulo_a), (propias_b, titulo_b) = _palabras(a), _palabras(b)
    return bool(propias_a) and propias_a == propias_b and {*titulo_a, *titulo_b} == {"profesorado", "licenciatura"}


# Two names of one career, which an institute lists as two and share its plan rightly (the person's decision, 2026-12-05).
_DOS_NOMBRES_DE_UNA = ({"profesorado de administracion", "profesorado de ciencias de la administracion"},)


def _la_misma_carrera(a: str, b: str) -> bool:
    return {comparison_key(a), comparison_key(b)} in _DOS_NOMBRES_DE_UNA


def sin_planes_repartidos(materias: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The subjects, without a plan several different careers share whole:
    one faculty's list handed to each of its careers (the UNLP's Psicología,
    Obstetricia and Bioquímica with the same subjects), or another career's
    plan picked from a menu. The same career at two campuses ("... Bs As",
    "... Rosario") has one plan, and keeps it."""
    from difflib import SequenceMatcher

    por_programa: dict[Any, set[str]] = defaultdict(set)
    for m in materias:
        por_programa[m["carrera_o_programa"]].add(comparison_key(m["nombre_materia"]))
    grupos: dict[frozenset[str], list[Any]] = defaultdict(list)
    for programa, nombres in por_programa.items():
        if len(nombres) >= 10:
            grupos[frozenset(nombres)].append(programa)
    repartidos = set()
    for programas in grupos.values():
        if len(programas) > 1 and any(
                SequenceMatcher(None, comparison_key(a), comparison_key(b)).ratio() < 0.8
                and not _profesorado_y_licenciatura(a, b) and not _la_misma_carrera(a, b)
                for i, a in enumerate(programas) for b in programas[i + 1:]):
            repartidos |= set(programas)
    return [m for m in materias if m["carrera_o_programa"] not in repartidos]


def sin_filas_sin_anio(materias: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The subjects, without the rows of no year in a plan that gives years:
    the electives' catalogue listed after the plan (ITBA's), or a banner of
    the page ("Aniversario de la creación ..."). Neither is the plan's
    sequence."""
    con_anios = {m["carrera_o_programa"] for m in materias if m["anio_cursada"] is not None}
    return [m for m in materias if m["anio_cursada"] is not None or m["carrera_o_programa"] not in con_anios]


_PEGADA = re.compile(r"[a-záéíóúñ][A-ZÁÉÍÓÚÑ][a-záéíóúñ]")


def palabras_conocidas(nombres: list[str]) -> dict[str, int]:
    """How often each word shows in the plans' names: the vocabulary a name
    the PDF ran together is taken apart with."""
    cuenta: dict[str, int] = defaultdict(int)
    for nombre in nombres:
        for palabra in re.findall(r"[A-Za-zÁÉÍÓÚÑáéíóúñü]+", nombre or ""):
            if not _PEGADA.search(palabra):
                cuenta[palabra.lower()] += 1
    return cuenta


def con_espacios(nombre: str, conocidas: dict[str, int]) -> str:
    """A name whose words the PDF ran together ("IntroducciónalFerrocarril",
    "Ecuaciones Diferenciales yCálculo"), with them apart: only when every
    piece is a word the plans' names use (seen at least three times);
    otherwise as it was."""
    def partir(palabra: str) -> list[str] | None:
        minuscula = palabra.lower()
        mejor: list[list[str] | None] = [[]] + [None] * len(minuscula)
        for fin in range(1, len(minuscula) + 1):
            for inicio in range(max(0, fin - 25), fin):
                previo = mejor[inicio]
                trozo = minuscula[inicio:fin]
                # (A piece of one letter only as the words of one letter are, or
                # a part's numeral at the end: "HistoriadelaArquitecturaI".)
                corto = (len(trozo) == 1 and not (trozo in "yeaou" or (trozo == "i" and fin == len(minuscula)))
                         or len(trozo) == 2 and trozo not in ("de", "la", "el", "en", "al", "lo", "un", "su"))
                if previo is not None and not corto and (conocidas.get(trozo, 0) >= 3 or trozo == "i") and (
                        mejor[fin] is None or len(previo) + 1 < len(mejor[fin])):
                    mejor[fin] = previo + [palabra[inicio:fin]]
        return mejor[-1]

    def arreglar(match: re.Match) -> str:
        palabra = match.group(0)
        if not _PEGADA.search(palabra):
            return palabra
        partes = partir(palabra)
        return " ".join(partes) if partes and len(partes) > 1 else palabra

    return re.sub(r"[A-Za-zÁÉÍÓÚÑáéíóúñü]+", arreglar, nombre)


def sin_planes_salteados(materias: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The subjects, without the plans whose years do not run from the first
    on (the UNPAZ's Abogacía from its second year, a plan with its third
    year missing): a part of a plan is not the plan."""
    anios: dict[Any, set[int]] = defaultdict(set)
    for m in materias:
        if m["anio_cursada"] is not None:
            anios[m["carrera_o_programa"]].add(m["anio_cursada"])
    salteados = {programa for programa, a in anios.items() if a != set(range(1, max(a) + 1))}
    return [m for m in materias if m["carrera_o_programa"] not in salteados]


def tipo_de_institucion(nombre_oficial: str) -> str:
    """"instituto_terciario" as the guide that read it says (a police cadet
    school); otherwise "instituto_universitario" for an "Instituto", or "universidad"."""
    from rumbo_scraper.database.carreras_de_guias import GUIAS

    dicho = next((g.tipo_institucion for g in GUIAS.values() if g.nombre_oficial == nombre_oficial), None)
    if dicho:
        return dicho
    # The institutes a province's registry lists (`database/terciarios`).
    terciarios = Path("relevamiento/terciarios.json")
    if terciarios.exists() and nombre_oficial in json.loads(terciarios.read_text()):
        return "instituto_terciario"
    # An "Instituto" of the university system is an instituto universitario
    # even when its name does not say so (the Instituto Tecnológico de Buenos
    # Aires); the tertiary ones are marked by their guide.
    return "instituto_universitario" if comparison_key(nombre_oficial).startswith("instituto") else "universidad"


def exportar(client: Any) -> dict[str, Any]:
    from rumbo_scraper.database.supabase import select_all

    def todo(tabla: str, columnas: str = "*") -> list[dict[str, Any]]:
        return select_all(client.table(tabla).select(columnas))

    universidades = todo("universidades")
    sedes = todo("sedes")
    facultades = {f["id"]: f for f in todo("facultades")}
    carreras = todo("carreras")
    posgrados = todo("posgrados")
    ofertas = todo("ofertas_academicas")
    materias = todo("materias", "universidad_id,carrera_id,posgrado_id,nombre_materia,"
                                "anio_cursada,descripcion_breve")
    becas = todo("becas")
    localidades = {l["id"]: l["nombre_localidad"] for l in todo("localidades")}
    urls = _urls_de_los_artefactos()

    por_uni: dict[str, dict[str, list[Any]]] = defaultdict(lambda: defaultdict(list))
    sede_nombre = {s["id"]: s["nombre_sede"] for s in sedes}
    carrera_nombre = {c["id"]: c["nombre_carrera"] for c in carreras}
    posgrado_nombre = {p["id"]: p["nombre_programa"] for p in posgrados}
    nombre_uni = {u["id"]: u["nombre_oficial"] for u in universidades}

    for s in sedes:
        por_uni[s["universidad_id"]]["sedes"].append({
            "nombre_sede": s["nombre_sede"], "calle": s["calle"],
            "numero": str(s["numero"]) if s["numero"] is not None else None,
            "localidad": localidades.get(s["localidad_id"]),
        })
    for f in facultades.values():
        por_uni[f["universidad_id"]]["facultades"].append({
            "nombre_facultad": f["nombre_facultad"], "tipo_unidad": f["tipo_unidad"]})

    ofertas_por_carrera: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for o in ofertas:
        ofertas_por_carrera[o["carrera_id"]].append(o)

    # A completion cycle ("CCC Licenciatura en ...", "Ciclo de Complementación
    # Curricular ...", or one its description says is one) takes a student who already holds a tecnicatura or a
    # teaching degree; nobody leaving secondary school can start one. They
    # stay in this database and out of the application's catalogue, with
    # their subjects.
    ciclos = {c["id"] for c in carreras if no_es_una_carrera(c["nombre_carrera"])
              or es_un_ciclo(c["nombre_carrera"], c.get("descripcion_breve"))
              or any(la_pagina_dice_ciclo(u) for u in [o.get("url_oficial") for o in ofertas_por_carrera.get(c["id"], [])]
                     + [urls.get((nombre_uni.get(c["universidad_id"]), c["nombre_carrera"]))])}
    carreras = [c for c in carreras if c["id"] not in ciclos]
    carrera_nombre = {c["id"]: c["nombre_carrera"] for c in carreras}

    sedes_de: dict[str, list[str]] = defaultdict(list)
    for s_ in sedes:
        sedes_de[s_["universidad_id"]].append(s_["nombre_sede"])
    # A campus that is itself a faculty: the UTN teaches in "Facultad Regional
    # San Nicolás", which is both where and who. A career read off the
    # national catalogue carries the campus and not the faculty; it is the
    # same unit, under the same name.
    unidad_llamada: dict[tuple[str, str], str] = {
        (f["universidad_id"], comparison_key(f["nombre_facultad"])): f["nombre_facultad"]
        for f in facultades.values()
    }
    # Each career under the name of the career it is, merged with the others
    # of its university that come out the same.
    representante: dict[tuple[str, str], str] = {}
    # The plan of a merged career is one of theirs, not all of them put
    # together: Morón's "Abogacía" and "Abogacía a distancia" each list the
    # fourth year, and both at once made a year of 22 subjects that dropped
    # the plan as crowded. The first one that has subjects (the shortest
    # name: the one without a modality) gives it.
    con_materias = {m["carrera_id"] for m in materias if m["carrera_id"]}
    plan_de: dict[tuple[str, str], str] = {}
    forma = formas_nacionales(
        [n for c in carreras if (n := nombre_de_la_carrera(c["denominacion_canonica"] or c["nombre_carrera"],
                                                             sedes_de[c["universidad_id"]])[0])]
        + [n for p in posgrados if (n := nombre_de_la_carrera(p["nombre_programa"], sedes_de[p["universidad_id"]])[0])])
    for c in sorted(carreras, key=lambda c: len(c["nombre_carrera"])):
        uid = c["universidad_id"]
        if (_UN_BLOQUE_DE_MATERIAS.search(comparison_key(c["nombre_carrera"]))
                or _UN_DEPARTAMENTO.match(comparison_key(c["nombre_carrera"]))):
            continue
        base, modalidad_del_nombre, sede_del_nombre = nombre_de_la_carrera(
            c["denominacion_canonica"] or c["nombre_carrera"], sedes_de[uid])
        if not base:
            continue
        base = forma.get(clave_nacional(base), base)
        # Only official sources: a career whose every page is the Ministry's
        # national guide (guiadecarreras), not the university's own, is not
        # published (user's decision, 2026-10-10).
        propias = ofertas_por_carrera.get(c["id"]) or [None]
        paginas = [(o and o["url_oficial"]) or urls.get((nombre_uni[uid], c["nombre_carrera"])) for o in propias]
        if all(_ES_LA_GUIA.search(u or "") for u in paginas):
            continue
        clave = (uid, clave_de_carrera(base))
        nuevo = clave not in representante
        nombre = representante.setdefault(clave, base)
        carrera_nombre[c["id"]] = nombre
        if c["id"] in con_materias:
            plan_de.setdefault((uid, nombre), c["id"])
        facultad = facultades.get(c["facultad_id"])
        facultad_nombre = facultad["nombre_facultad"] if facultad else None
        if nuevo:
            por_uni[uid]["carreras"].append({
                "nombre_carrera": nombre, "denominacion_canonica": nombre,
                # A master's, doctorate or specialization a university listed
                # among its degrees is a postgraduate programme all the same.
                "nivel": "posgrado" if re.match(r"(?i)^(?:maestr[íi]a|doctorado|especializaci[óo]n)\b", nombre)
                else c["nivel"],
                "titulo_otorgado": c["titulo_otorgado"],
                "duracion_anios": c["duracion_anios"],
                "descripcion_breve": c["descripcion_breve"],
                "facultad_nombre": facultad_nombre,
            })
        for o, pagina in zip(propias, paginas):
            if _ES_LA_GUIA.search(pagina or ""):
                continue
            sede = (sede_nombre.get(o["sede_id"]) if o else None) or sede_del_nombre
            por_uni[uid]["ofertas"].append({
                "carrera_nombre": nombre,
                "sede": sede,
                "facultad_nombre": facultad_nombre
                or unidad_llamada.get((uid, comparison_key(sede or ""))),
                "modalidad": modalidad_del_nombre or (o["modalidad"] if o else None),
                "regimen_ingreso": o["regimen_ingreso"] if o else None,
                "url_oficial": pagina,
            })

    vistos_posgrado: dict[tuple[str, str], str] = {}
    for p in sorted(posgrados, key=lambda p: len(p["nombre_programa"])):
        base, modalidad_del_nombre, _ = nombre_de_la_carrera(
            p["nombre_programa"], sedes_de[p["universidad_id"]])
        if not base:
            continue
        base = forma.get(clave_nacional(base), base)
        clave = (p["universidad_id"], clave_de_carrera(base))
        nuevo = clave not in vistos_posgrado
        posgrado_nombre[p["id"]] = vistos_posgrado.setdefault(clave, base)
        if not nuevo:
            continue
        facultad = facultades.get(p["facultad_id"])
        por_uni[p["universidad_id"]]["posgrados"].append({
            "nombre_programa": base, "tipo_posgrado": p["tipo_posgrado"],
            "titulo_otorgado": p["titulo_otorgado"],
            "modalidad": modalidad_del_nombre or p["modalidad"],
            "duracion_meses": p["duracion_meses"], "url_oficial": p["url_oficial"],
            "descripcion_breve": p["descripcion_breve"], "sede": sede_nombre.get(p["sede_id"]),
            "facultad_nombre": facultad["nombre_facultad"] if facultad else None,
        })

    contradichas = materias_contradichas()
    corregidas = materias_corregidas()
    nombre_oficial = {u["id"]: u["nombre_oficial"] for u in universidades}
    conocidas = palabras_conocidas([m["nombre_materia"] for m in materias])
    for m in materias:
        programa = carrera_nombre.get(m["carrera_id"]) or posgrado_nombre.get(m["posgrado_id"])
        materia = nombre_de_la_materia(m["nombre_materia"])
        materia = con_espacios(materia, conocidas) if materia else materia
        if not programa or not materia:
            continue
        if m["carrera_id"] and plan_de.get((m["universidad_id"], programa), m["carrera_id"]) != m["carrera_id"]:
            continue
        clave = (nombre_oficial.get(m["universidad_id"]), programa, materia)
        if clave in contradichas:
            continue
        materia = corregidas.get(clave, materia)
        por_uni[m["universidad_id"]]["materias"].append({
            "nombre_materia": materia, "carrera_o_programa": programa,
            "anio_cursada": m["anio_cursada"], "descripcion_breve": m["descripcion_breve"],
        })
    siglas = {u["id"]: u.get("nombre_corto") for u in universidades}
    for universidad_id, datos in por_uni.items():
        datos["materias"] = sin_planes_repartidos(sin_planes_salteados(sin_planes_amontonados(
            sin_filas_sin_anio(sin_texto_de_pagina(siglas.get(universidad_id), datos["materias"])))))

    for b in becas:
        por_uni[b["universidad_id"]]["becas"].append({
            "nombre_beca": b["nombre_beca"], "tipo_beca": b["tipo_beca"],
            "cobertura_descripcion": b["cobertura_descripcion"],
            "porcentaje_maximo": b["porcentaje_maximo"], "requisitos": b["requisitos"],
            "proceso_postulacion": b["proceso_postulacion"], "fecha_cierre": b["fecha_cierre"],
            "url": b["url_postulacion"] or b["fuente_url"],
        })

    carrera_de = {c["id"]: c["nombre_carrera"] for c in carreras}
    for fila in todo("contactos"):
        facultad = facultades.get(fila["facultad_id"])
        por_uni[fila["universidad_id"]]["contactos"].append({
            "canal": fila["canal"], "valor": fila["usuario_o_direccion"],
            "facultad_nombre": facultad["nombre_facultad"] if facultad else None})
    for fila in todo("autoridades"):
        facultad = facultades.get(fila["facultad_id"])
        if not facultad:
            continue
        por_uni[facultad["universidad_id"]]["autoridades"].append({
            "nombre": fila["nombre_autoridad"], "cargo": fila["cargo"], "tipo": fila["tipo"],
            "facultad_nombre": facultad["nombre_facultad"]})
    for tabla, nombre in (("servicios_estudiantiles", "nombre_servicio"),
                          ("actividades_extracurriculares", "nombre_actividad")):
        for fila in todo(tabla):
            por_uni[fila["universidad_id"]][tabla].append({
                "nombre": fila[nombre], "categoria": fila["categoria"],
                "descripcion": fila["descripcion"], "url": fila["url"],
                "fuente_url": fila["fuente_url"]})
    for fila in todo("programas_internacionales"):
        por_uni[fila["universidad_id"]]["programas_internacionales"].append({
            "nombre": fila["nombre_programa"], "tipo": fila["tipo_programa"],
            "nivel": fila["nivel"], "requisitos": fila["requisitos"],
            "reconocimiento_academico": fila["reconocimiento_academico"],
            "url": fila["url"], "fuente_url": fila["fuente_url"]})
    for fila in todo("convenios_intercambio"):
        por_uni[fila["universidad_id"]]["convenios_intercambio"].append({
            "carrera_origen": fila["programa_origen"] or carrera_de.get(fila["carrera_id"]),
            "universidad_destino": fila["universidad_destino"], "pais": fila["pais"],
            "ciudad": fila["ciudad"], "fuente_url": fila["fuente_url"]})
    # The agreements a university publishes for all its students, one list
    # for the whole institution (``load_convenios --propios``): they say no
    # career, and a university that lists them by career (Di Tella) keeps its.
    generales = Path("data/convenios_universidad.json")
    if generales.exists():
        por_nombre = json.loads(generales.read_text())
        for uid, nombre in nombre_uni.items():
            if por_uni[uid]["convenios_intercambio"]:
                continue
            for c in por_nombre.get(nombre) or []:
                por_uni[uid]["convenios_intercambio"].append({
                    "carrera_origen": None, "universidad_destino": c["universidad_destino"],
                    "pais": c.get("pais"), "ciudad": c.get("ciudad"), "fuente_url": c.get("fuente")})
    for fila in todo("alojamientos"):
        por_uni[fila["universidad_id"]]["alojamientos"].append({
            "tipo": fila["tipo_alojamiento"], "descripcion": fila["descripcion"],
            "residencia_propia": fila["residencia_propia"], "url": fila["url"],
            "fuente_url": fila["fuente_url"]})

    # Los turnos de cada oferta, que van a la oferta de la aplicación.
    turnos_por_oferta: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for fila in todo("turnos_anio"):
        turnos_por_oferta[fila["oferta_id"]].append(
            {"anio": fila["anio_carrera"], "turno": fila["turno"]})
    for o in ofertas:
        if not turnos_por_oferta.get(o["id"]):
            continue
        carrera = next((c for c in carreras if c["id"] == o["carrera_id"]), None)
        if carrera:
            por_uni[carrera["universidad_id"]]["turnos"].append({
                "carrera_nombre": carrera["nombre_carrera"],
                "sede": sede_nombre.get(o["sede_id"]),
                "turnos": turnos_por_oferta[o["id"]]})

    # Los docentes y las materias que dictan. La materia sale del catálogo
    # semestral por su nombre, que es como la aplicación la encuentra; el
    # contenido de la comisión es la única descripción de materia relevada.
    catalogo = {m["id"]: m for m in todo("materias_catalogo")}
    comisiones = {c["id"]: c for c in todo("comisiones_materia")}
    dicta: dict[str, set[str]] = defaultdict(set)
    for fila in todo("docentes_comision"):
        comision = comisiones.get(fila["comision_id"])
        materia = catalogo.get(comision["materia_catalogo_id"]) if comision else None
        if materia and fila["persona_id"]:
            dicta[fila["persona_id"]].add(materia["nombre"])
    descripciones: dict[tuple[str, str], str] = {}
    for comision in comisiones.values():
        materia = catalogo.get(comision["materia_catalogo_id"])
        if materia and comision["contenido"]:
            descripciones.setdefault((materia["universidad_id"], materia["nombre"]),
                                     comision["contenido"])
    for (uid, nombre), texto in descripciones.items():
        por_uni[uid]["descripciones_materias"].append({"materia": nombre, "descripcion": texto})
    for persona in todo("personas"):
        if not persona["universidad_id"] or persona["activa"] is False:
            continue
        # A teacher is a name: "a definir", "con inicio de clases" or a
        # lone surname in lower case ("dotto") are a timetable's blanks.
        if not re.match(r"^[A-ZÁÉÍÓÚÑ][^\s]*\s+\S", (persona["nombre_completo"] or "").strip()):
            continue
        por_uni[persona["universidad_id"]]["docentes"].append({
            "nombre": persona["nombre_completo"],
            "biografia": persona["biografia"] or persona["formacion"],
            "perfil_url": persona["perfil_url"],
            "materias": sorted(dicta.get(persona["id"], ())),
        })

    salida = []
    for u in sorted(universidades, key=lambda u: u["nombre_oficial"]):
        datos = por_uni[u["id"]]
        salida.append({"datos": {
            "universidades": [{
                "nombre_oficial": u["nombre_oficial"], "nombre_corto": u["nombre_corto"],
                "tipo_gestion": u["tipo_gestion"], "sitio_web": u["sitio_web"],
                "anio_fundacion": u["anio_fundacion"],
                "tipo_institucion": tipo_de_institucion(u["nombre_oficial"]),
            }],
            **{seccion: list(datos.get(seccion, [])) for seccion in
               ("sedes", "facultades", "carreras", "ofertas", "materias", "posgrados", "becas",
                "contactos", "autoridades", "servicios_estudiantiles",
                "actividades_extracurriculares", "programas_internacionales",
                "convenios_intercambio", "alojamientos", "docentes",
                "descripciones_materias", "turnos")},
        }})
    return {"universidades": salida}


def main() -> None:
    parser = argparse.ArgumentParser(description="Exportar el catálogo corregido")
    parser.add_argument("--output", type=Path, default=SALIDA)
    args = parser.parse_args()
    from rumbo_scraper.database.supabase import get_supabase_client
    catalogo = exportar(get_supabase_client())
    args.output.write_text(json.dumps(catalogo, ensure_ascii=False, indent=1) + "\n",
                           encoding="utf-8")
    for entrada in catalogo["universidades"]:
        d = entrada["datos"]
        print(f"{d['universidades'][0]['nombre_corto'] or '':10} "
              + " ".join(f"{k}={len(d[k])}" for k in
                         ("sedes", "facultades", "carreras", "materias", "posgrados",
                          "becas", "contactos", "autoridades", "servicios_estudiantiles",
                          "actividades_extracurriculares", "programas_internacionales",
                          "convenios_intercambio", "alojamientos", "docentes",
                          "descripciones_materias", "turnos")))
    print(f"Archivo: {args.output}")


if __name__ == "__main__":
    main()
