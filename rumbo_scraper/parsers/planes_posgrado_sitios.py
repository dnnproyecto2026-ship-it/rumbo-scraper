"""Readers for public universities' postgraduate plans, host by host: where each one keeps the plan (URL_DEL_PLAN, and
SIGUIENTE for a second hop) and how it writes it (LECTORES). The scraper reads with them and the verifier opens the same
links (`fuentes_del_plan`)."""
from __future__ import annotations
import re
from html import unescape
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from rumbo_scraper.normalizers.text import comparison_key
from rumbo_scraper.parsers import planes_posgrado_privadas as privadas
from rumbo_scraper.parsers.datos_posgrado import _grilla, documento_del_programa

_NO_FILA = re.compile(r"(?i)^((primer|segundo|tercer|cuarto) cuatrimestre|tesis, obra|elaboraci[óo]n del? trabajo|(sub)?total|carga horaria|asignaturas?\b|materias?$|horas|te[óo]ric|pr[áa]ctic|electivas?\b|optativ|"
                      r"cursos? (optativos?|electivos?)|seminarios? (optativos?|electivos?)$|actividades? (preparatorias|complementarias)|aprobad|ciclo\b|"
                      r"m[óo]dulo \w+$|correlativ|c[óo]digo|requisito|primer|segundo|tercer|materias (comunes|obligatorias|optativas)|"
                      r"trabajo (final|integrador)( final)?$|tesis$|elaboraci[óo]n de (la )?tesis|presentaci[óo]n|defensa|sin correlativ|(primer|segundo) (año|cuatrimestre))")


def _nombres(nombres, minimo=4, maximo=60):
    out, vistos = [], set()
    for n in nombres:
        n = " ".join(unescape(n).replace("\xa0", " ").split())
        n = re.sub(r"\s*\(\*+\)|\*+$|\s*\(\d{1,2}\)$", "", n).strip(" .;:,-–•\"“”")
        if not (3 < len(n) <= 160) or not n[0].isupper() or _NO_FILA.search(n):
            continue
        k = comparison_key(n)
        if k not in vistos:
            vistos.add(k)
            out.append(n)
    return out if minimo <= len(out) <= maximo else []


# ---------------------------------------------------------------- UBA Derecho
def url_derecho_uba(html: str, url: str) -> str | None:
    """The plan page ("Plan de estudios" / "Asignaturas"), resolved against the page's <base href>."""
    soup = BeautifulSoup(html or "", "html.parser")
    base = soup.find("base", href=True)
    for a in soup.find_all("a", href=True):
        if re.fullmatch(r"(?i)\s*(plan de estudios?|asignaturas)\s*", a.get_text(" ", strip=True)):
            return urljoin(base["href"].rstrip("/") + "/" if base else url, a["href"])
    return None


_CON_HORAS_AL_FINAL = re.compile(r"^(?:\d{1,2}\s*[.)\-]\s*|\.\s*)?(?P<n>[A-ZÁÉÍÓÚÑ].{2,170}?)[\s.:\-–—(]*\(?\b[\dI]{1,3}\s*(?:hs|horas|h)\b\.?\s*\)?\.?$")
_NO_ES_DE_DERECHO = re.compile(r"(?i)^(materias|[áa]rea\b|cursos?\b.*(exclusivos|optativos|v[áa]lidos)|m[óo]dulo \w+:?$|asignaturas|parte pr[áa]ctica|lunes|"
                               r"(primer|segundo) (año|ciclo|m[óo]dulo)|actividades|carga|total\b|seminarios y talleres para|talleres y seminarios|seminarios$|talleres$|pasant[íi]as?$|"
                               r"se (dictan|compone)|la totalidad|preparaci[óo]n|asistencia)|horas (de|correspondientes)|\boptativ|\belectiv")


def _lineas_de_bloques(html: str) -> list[str]:
    """The page's lines: a block or a <br> ends one; the source's own line breaks do not."""
    texto = re.sub(r"(?is)<(script|style|nav|header|footer)\b.*?</\1>|<!--.*?-->", " ", html)
    texto = re.sub(r"\s+", " ", texto)
    texto = re.sub(r"(?i)<br[^>]*>|</?(p|li|div|tr|h\d|ul|ol|table)\b[^>]*>", "\n", texto)
    texto = unescape(re.sub(r"<[^>]+>", "", texto))
    return [" ".join(l.split()) for l in texto.split("\n") if l.strip()]


def plan_derecho_uba(html: str) -> list[str]:
    """The plan page: the first column of each table headed "Asignatura(s)"/"Cursos" (the rows that carry hours); with
    no such table, the lines that end in their hours, or names each over its hours; the Master of Criminal Law's
    numbered core subjects; the courses listed under each "Cursos" of the procedural law modules."""
    soup = BeautifulSoup(html or "", "html.parser")
    titulo = soup.title.get_text() if soup.title else ""
    if not re.search(r"(?i)plan|asignaturas|contenido", titulo):
        return []

    def limpia(celda):
        celda = re.sub(r"(?i)^(m[óo]dulo\s+(\d{1,2}|[IVX]+)\s*[:.\-–]\s*|\d{1,2}\s*[.\-)]\s*|[IVX]+\s+(?=[A-Z]))", "", " ".join(celda.split()))
        return "" if _NO_ES_DE_DERECHO.search(celda) else celda

    nombres, vista = [], False
    for tabla in soup.find_all("table"):
        if tabla.find("table"):
            continue
        g = _grilla(tabla)
        cab = " ".join(" ".join(f) for f in g[:3])
        if re.search(r"(?i)asignaturas?|materias|^cursos\b|carga horaria", cab):
            vista = True
        if not vista:
            continue
        columna = next((j for f in g[:2] for j, c in enumerate(f) if re.fullmatch(r"(?i)asignaturas?|cursos?|materias?", c)), 0)
        for f in g:
            if len(f) > 1 and any(re.fullmatch(r"\d{1,3}( ?hs?\.?| horas)?", c) for c in f[columna + 1:]):
                celda = f[columna]
                if re.fullmatch(r"\d{1,2}\.?|[IVX]+\.?", celda) and len(f) > 2:
                    celda = f[1]
                if not re.search(r"(?i)\bT[óo]tal\b|\btesis\b.*(director|acredit)", celda):
                    nombres.append(limpia(celda))
    de_tabla = _nombres(nombres)
    if de_tabla:
        return de_tabla
    lineas = _lineas_de_bloques(html)
    marcas = [i for i, l in enumerate(lineas) if re.match(r"(?i)plan de estudios?\s+del? ", l)]
    if not marcas:
        return []
    inicio = marcas[-1]
    fin = next((i for i in range(inicio, len(lineas)) if re.match(r"(?i)accesos directos", lineas[i])), len(lineas))
    lineas = lineas[inicio + 1:fin]
    texto = "\n".join(lineas)
    troncales = re.search(r"(?is)MATERIAS TRONCALES[^\n]*\n(.*?)\n[^\n]*MATERIAS OPTATIVAS", texto)
    if troncales:
        return _nombres([re.sub(r"^\d{1,2}\.\s*", "", l) for l in troncales.group(1).split("\n")])
    # A numbered line broken before its hours goes on in the next.
    unidas = []
    for l in lineas:
        if unidas and re.match(r"\d{1,2}\s*[)\-]", unidas[-1]) and not _CON_HORAS_AL_FINAL.match(unidas[-1]) and not re.match(r"\d{1,2}\s*[)\-]", l):
            unidas[-1] += " " + l
        else:
            unidas.append(l)
    con_horas = _nombres([limpia(m.group("n")) for l in unidas if (m := _CON_HORAS_AL_FINAL.match(l))])
    if con_horas:
        return con_horas
    sobre_horas = _nombres([limpia(l) for i, l in enumerate(lineas[:-1]) if re.fullmatch(r"\d{2}", lineas[i + 1]) and len(l) > 4])
    if sobre_horas:
        return sobre_horas
    cursos, dentro = [], False
    for l in lineas:
        if re.match(r"(?i)contenidos m[íi]nimos", l):
            break
        if l == "Cursos":
            dentro = True
        elif re.match(r"(?i)m[óo]dulo", l):
            dentro = False
        elif dentro:
            cursos.append(l)
    return _nombres(cursos)


CON_PROGRAMA: set[str] = set()
# host -> a second step (page, its url) -> the plan's url, from the page URL_DEL_PLAN gave.
SIGUIENTE: dict = {}
LECTORES = {"www.derecho.uba.ar": plan_derecho_uba}
URL_DEL_PLAN = {"www.derecho.uba.ar": url_derecho_uba}


def leer(host: str, contenido, programa: str) -> list[str]:
    """The reader of a host over a page (str) or a document (bytes); readers in CON_PROGRAMA also take the name."""
    lector = LECTORES[host]
    return lector(contenido, programa) if host in CON_PROGRAMA else lector(contenido)


# ---------------------------------------------------------------- generic pieces
_HORAS_TRAS_NOMBRE = re.compile(r"(?i)^(?:\d{1,2}\s*[.)\-]\s*)?(?P<n>[A-ZÁÉÍÓÚÑ¿\"“].{3,170}?)\s*(?:[-–—:|]\s*|\(\s*)\(?\s*\d{1,3}\s*\.?\s*(?:hs|horas|h\b|cr[ée]ditos|UCAs?)\b.{0,40}$")
_APAGA = re.compile(r"(?i)propuesta de cursos|optativ|electiv|nivelaci|pasant[íi]a|opcional|complementari|a elecci[óo]n")
_PRENDE = re.compile(r"(?i)obligatori|troncal|talleres|seminarios de (investigaci|tesis|metodolog)|ciclo|tramo|formaci[óo]n (b[áa]sica|general)|^plan de estudios|^m[óo]dulo")
_NO_NOMBRE = re.compile(r"(?i)^((primer|segundo|tercer|cuarto) cuatrimestre|trabajo final integrador$|tesis, obra|total|subtotal|carga|ciclo\b|m[óo]dulos?\s*\w{0,4}$|seminarios? (obligatorios?|optativos?|electivos?)( \(.*)?$|"
                        r"materias (obligatorias|optativas|electivas)|talleres de (preparaci[óo]n de )?tesis$|actividades|duraci[óo]n|equivalente|"
                        r"[áa]rea\b|seminarios? espec[íi]ficos|seminario opt|cursos de lenguas|se |para |cursos? (obligatorios|optativos|electivos))|\b(horas|hs) (de|totales)\b|\boptativ[oa]s?\b|\belectiv[oa]s?\b")


def _con_horas(lineas: list[str]) -> list[str]:
    """Lines that give a subject and then its hours, outside the sections of optional ones."""
    activo, out = True, []
    for linea in lineas:
        m = _HORAS_TRAS_NOMBRE.match(linea)
        if m and not _NO_NOMBRE.search(m.group("n").strip(" -–:(")):
            if activo:
                out.append(m.group("n").strip(" -–:(,."))
            continue
        if len(linea) < 140:
            if _APAGA.search(linea) and not re.search(r"(?i)obligatori", linea):
                activo = False
            elif _PRENDE.search(linea):
                activo = True
    return _nombres(out)


def _columna_de_tablas(soup, cabecera=r"(?i)^(asignaturas?|materias?|seminarios?|cursos?( y seminarios)?|actividad(es)? curricular(es)?|espacios? curricular(es)?|nombre( de la (asignatura|materia|actividad))?|denominaci[óo]n)$") -> list[str]:
    """The column headed "Asignatura" (or the like) of each table and of the headingless tables of its width after it;
    rows of one cell across, and the rows of a section of optional ones, are left out."""
    out, col, ancho = [], None, 0
    for tabla in soup.find_all("table"):
        if tabla.find("table"):
            continue
        g = _grilla(tabla)
        if not g:
            continue
        desde = None
        for i, f in enumerate(g[:4]):
            j = next((j for j, c in enumerate(f) if re.match(cabecera, c.strip(" :"))), None)
            if j is not None and len(f) > 1:
                col, ancho, desde = j, len(f), i + 1
                break
        if desde is None:
            if col is None or len(g[0]) != ancho:
                continue
            desde = 0
        activo = True
        for f in g[desde:]:
            if len(set(f)) <= 1:
                if f and _APAGA.search(f[0]) and not re.search(r"(?i)obligatori", f[0]):
                    activo = False
                elif f and _PRENDE.search(f[0]):
                    activo = True
                continue
            if activo and col < len(f) and not _NO_NOMBRE.search(f[col]) and not re.match(cabecera, f[col]):
                out.append(re.sub(r"\s*\(\s*\d+\s*(hs|horas)[^)]*\)$|^\d{1,2}\s*[.)\-]\s*", "", f[col]))
    return _nombres(out)


# ---------------------------------------------------------------- UBA Filosofía y Letras
def url_filo_uba(html: str, url: str) -> str | None:
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        if a.get_text(" ", strip=True).lower().startswith("plan de estudio"):
            return urljoin(url, a["href"])
    return None


def plan_filo_uba(html: str) -> list[str]:
    """The plan page: its table's "Asignatura" column, else the lines that give each subject its hours (optional ones left out)."""
    soup = BeautifulSoup(html or "", "html.parser")
    cuerpo = soup.select_one("#block-system-main, .region-content, main") or soup
    lineas = _lineas_de_bloques(str(cuerpo))
    return _columna_de_tablas(cuerpo) or _con_horas(lineas) or _entre_ciclos(lineas) or _sobre_su_descripcion(lineas)


def _entre_ciclos(lineas: list[str]) -> list[str]:
    """Bare names between "PRIMER CICLO" and "TERCER CICLO"."""
    i = next((i for i, l in enumerate(lineas) if l == "PRIMER CICLO"), None)
    j = next((i for i, l in enumerate(lineas) if l == "TERCER CICLO"), None)
    if i is None or j is None or any(_APAGA.search(l) for l in lineas[i:j]):
        return []
    return _nombres([l for l in lineas[i + 1:j] if l != "SEGUNDO CICLO" and len(l) < 110])


def _sobre_su_descripcion(lineas: list[str]) -> list[str]:
    """Names each standing over the paragraph of its contents, after "contenidos mínimos se detallan"."""
    i = next((i for i, l in enumerate(lineas) if re.search(r"(?i)contenidos m[íi]nimos se detallan", l)), None)
    if i is None:
        return []
    resto = lineas[i + 1:]
    return _nombres([l for k, l in enumerate(resto[:-1]) if len(l) < 110 and len(resto[k + 1]) > 150 and not l.endswith(".")])


LECTORES["posgrado.filo.uba.ar"] = plan_filo_uba
URL_DEL_PLAN["posgrado.filo.uba.ar"] = url_filo_uba


# ---------------------------------------------------------------- UBA Psicología ("Objetivos y Plan de Estudio", PDF)
def url_psi_uba(html: str, url: str) -> str | None:
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        if re.search(r"(?i)plan de estudio", a.get_text(" ")) and a["href"].lower().endswith(".pdf"):
            return urljoin(url, a["href"])
    return None


def _pdf(contenido: bytes, paginas_max: int = 40):
    import io
    import pdfplumber
    if not contenido or not contenido.startswith(b"%PDF"):
        return "", []
    with pdfplumber.open(io.BytesIO(contenido)) as d:
        ps = d.pages[:paginas_max]
        return "\n".join(p.extract_text() or "" for p in ps), [t for p in ps for t in p.extract_tables()]


def plan_psi_uba(contenido: bytes) -> list[str]:
    """The subjects of the plan's table (up to the electives), or the bulleted ones with their hours. Many of these
    PDFs hold the plan as an image: nothing from them."""
    texto, tablas = _pdf(contenido)
    out = []
    for t in tablas:
        for f in t:
            f = [" ".join((c or "").split()) for c in f]
            if any(re.search(r"(?i)electivas|optativas", c) for c in f[:2]):
                return _nombres(out)
            if len(f) >= 4 and f[0].isdigit() and f[1]:
                out.append(f[1].strip(" ."))
    if out:
        return _nombres(out)
    plan = re.split(r"(?i)cursos optativos", texto)[0]
    b = "[\u2022\u25aa\u25cf\uf0b7\uf0a7\uf076\uf0d8\uf0fc]"
    trozos = re.findall(b + r"\s*((?:(?!" + b + r")[^(]|\([^\d])+?)\s*\(\s*\d+\s*horas\s*\)", plan)
    return _nombres([t for t in trozos if "Optativ" not in t])


LECTORES["www.psi.uba.ar"] = plan_psi_uba
URL_DEL_PLAN["www.psi.uba.ar"] = url_psi_uba


# ---------------------------------------------------------------- UNPAZ ("Estructura y contenidos mínimos", PDF)
def url_unpaz(html: str, url: str) -> str | None:
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        t = a.get_text(" ", strip=True)
        if a["href"].lower().endswith(".pdf") and re.search(r"(?i)^(estructura.*contenidos|plan de estudios? (del? )?(la )?(doctorado|maestr|especializ|carrera))", t):
            return urljoin(url, a["href"])
    return None


_CAB_PDF = r"(?i)^(actividad|nombre del curso|asignaturas?|materias?|seminarios?( / talleres?)?|actividad(es)? curricular(es)?|espacios? curricular(es)?|unidad(es)? curricular(es)?|" \
           r"nombre( de la (asignatura|materia|actividad|unidad)( curricular)?)?|denominaci[óo]n( de la (asignatura|materia|actividad|unidad)( curricular)?)?|cursos?|m[óo]dulos?)$"
_NO_FILA_PDF = re.compile(r"(?i)^(sub)?total|^propuesta de tesis|^tesis de |^actividades pr[áa]cticas$|^cursos de |^materias (campo|del)|^talleres$|^carga|^ciclo\b|^eje\b|^trayecto|^tramo|^(primer|segundo|tercer)\b|\boptativ|\belectiv|^horas|^actividades? (complementarias|de investigaci)|"
                          r"^(a[ñn]o|cuatrimestre)\b|^trabajo final|^tesis$|^seminarios$")


def _columna_pdf(tablas) -> list[str]:
    """The column headed "Asignatura" (or the like) of a document's tables and their headingless continuations, without
    the elective rows; names broken over a page's rows without a number are not joined."""
    out, col, ancho, activo = [], None, 0, True
    for t in tablas:
        filas = [[" ".join((c or "").split()) for c in f] for f in t]
        if not filas:
            continue
        desde = None
        for i, f in enumerate(filas[:4]):
            j = next((j for j, c in enumerate(f) if re.match(_CAB_PDF, c.strip(" :."))), None)
            if j is not None and len(f) > 1 and not any(c.isdigit() for c in f):
                col, ancho, desde = j, len(f), i + 1
                break
        if desde is None:
            if col is None or len(filas[0]) != ancho:
                col = None
                continue
            desde = 0
        for f in filas[desde:]:
            llenas = [c for c in f if c]
            if len(llenas) == 1 and col < len(f):
                if re.search(r"(?i)optativ|electiv", llenas[0]) and not re.search(r"(?i)obligatori", llenas[0]):
                    activo = False
                elif re.search(r"(?i)obligatori", llenas[0]):
                    activo = True
                continue
            if not activo or col >= len(f) or any(re.fullmatch(r"(?i)(electiv|optativ)[oa]", c) for c in f):
                continue
            n = re.sub(r"^\d{1,2}\s*[.\-)]\s*", "", f[col])
            if n and not _NO_FILA_PDF.search(n) and not re.match(_CAB_PDF, n):
                out.append(n)
    pegados = sum(len(n) > 14 and " " not in n for n in out)
    return _nombres(out) if pegados * 4 <= len(out) else []


def plan_unpaz(contenido: bytes, programa: str) -> list[str]:
    texto, tablas = _pdf(contenido)
    if not documento_del_programa(texto[:6000], programa):
        return []
    return _columna_pdf(tablas) or _celdas_numeradas(tablas) or _titulos_numerados(texto)


def _celdas_numeradas(tablas) -> list[str]:
    """A grid by terms whose cells are the numbered subjects ("01. Name"): all of them, when the numbers run unbroken."""
    por_numero = {}
    for t in tablas:
        for f in t:
            for c in f:
                if m := re.match(r"(?s)^\s*(\d{2})\.\s*(\D.{4,160})$", c or ""):
                    por_numero.setdefault(int(m.group(1)), " ".join(m.group(2).split()))
    if sorted(por_numero) != list(range(1, len(por_numero) + 1)):
        return []
    return _nombres([por_numero[k] for k in sorted(por_numero)])


def _titulos_numerados(texto: str) -> list[str]:
    """Contents given subject by subject under "N. Name" headings, numbered in a row, each over its paragraph; nothing
    if a heading is long enough to have been broken."""
    lineas = [" ".join(l.split()) for l in texto.split("\n") if l.strip()]
    out, sigue = [], 1
    for i, l in enumerate(lineas[:-1]):
        m = re.match(r"^(\d{1,2})\.\s+([A-ZÁÉÍÓÚ¿].{3,})$", l)
        if m and int(m.group(1)) == sigue and len(lineas[i + 1]) > 60:
            if len(l) > 78 or re.search(r"(?i)\b(de|del|la|las|los|el|en|y|e|con|para|a)$|[.,;]$", l):
                return []
            out.append(m.group(2))
            sigue += 1
    if any(re.match(rf"{sigue}\.\s+[A-ZÁÉÍÓÚ¿]", l) for l in lineas):
        return []
    return _nombres(out)


LECTORES["www.unpaz.edu.ar"] = plan_unpaz
URL_DEL_PLAN["www.unpaz.edu.ar"] = url_unpaz
CON_PROGRAMA.add("www.unpaz.edu.ar")


# ---------------------------------------------------------------- UNGS (the career's "Plan de estudios" subpage)
def url_ungs(html: str, url: str) -> str | None:
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        u = urljoin(url, a["href"]).split("#")[0]
        if re.fullmatch(r"(?i)plan de estudios?|contenidos", a.get_text(" ", strip=True)) and u.startswith("https://www.ungs.edu.ar/carrera/") and u.rstrip("/") != url.rstrip("/"):
            return u
    return None


def plan_ungs(html: str) -> list[str]:
    soup = BeautifulSoup(html or "", "html.parser")
    for t in soup(["nav", "header", "footer", "script", "style"]):
        t.extract()
    return _columna_de_tablas(soup) or _grillas_por_anio(soup) or _con_horas(_lineas_de_bloques(str(soup)))


def _grillas_por_anio(soup) -> list[str]:
    """Tables headed by a year across, their cells the subjects."""
    out = []
    for tabla in soup.find_all("table"):
        g = _grilla(tabla)
        if g and len(set(g[0])) == 1 and re.match(r"(?i)(primer|segundo|tercer) año", g[0][0]):
            out += [c for f in g[1:] for c in f if not re.search(r"(?i)^curso orientado|\bhs\b|^(primer|segundo) ", c)]
    return _nombres(out)


LECTORES["www.ungs.edu.ar"] = plan_ungs
URL_DEL_PLAN["www.ungs.edu.ar"] = url_ungs


# ---------------------------------------------------------------- UBA Odontología (tabs "#detalle-N" in the page itself)
def plan_odontologia_uba(html: str) -> list[str]:
    """The tab that gives the subjects: dashed lines under the years, or (under "Contenidos mínimos") the bold headings."""
    soup = BeautifulSoup(html or "", "html.parser")
    for k in range(1, 8):
        tab = soup.find(id=f"detalle-{k}")
        if tab is None:
            continue
        lineas = _lineas_de_bloques(str(tab))
        cabeza = " ".join(lineas[:4])
        if re.search(r"(?i)^\W*(contenidos m[íi]nimos|asignaturas)|primer año[.:]", cabeza):
            con_guion = _nombres([re.sub(r"^:?\s*[-–]\s*", "", l) for l in lineas if re.match(r"^:?\s*[-–]", l)])
            if con_guion:
                return con_guion
        negritas = [" ".join(b.get_text(" ", strip=True).split()) for b in tab.find_all(["strong", "b"])]
        negritas = [b for b in negritas if len(b) > 8 and not b.endswith(":") and not re.search(r"(?i)contenidos|año|m[óo]dulo \d|plan de estudio|perfil|^taller$", b)]
        if re.search(r"(?i)contenidos m[íi]nimos", cabeza) or len(negritas) >= 8:
            if r := _nombres(negritas):
                return r
    return []


LECTORES["posgrado.odontologia.uba.ar"] = plan_odontologia_uba


# ---------------------------------------------------------------- UNCuyo (every faculty's "estudios/posgrado/N"; its ordinance PDF)
def url_uncuyo(html: str, url: str) -> str | None:
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        if "/upload/" in a["href"] and a["href"].lower().endswith(".pdf") and re.search(r"(?i)plan|programa de estudio", a.get_text(" ")):
            return urljoin(url, a["href"])
    return None


_CORTADA = re.compile(r"(?i)\b(de|del|la|las|los|el|en|y|e|con|para|a|al|por|un|una|su|sus)$")


def _enteros(nombres: list[str]) -> list[str]:
    """Nothing from a list where a name is cut short."""
    return [] if any(_CORTADA.search(n) or n.count("(") != n.count(")") for n in nombres) else nombres


def _modulos(texto: str) -> list[str]:
    """"Módulo I. Name" headings in a row, from I, each name whole on its line."""
    lineas = [" ".join(l.split()) for l in texto.split("\n") if l.strip()]
    por = {}
    for l in lineas:
        if m := re.match(r"(?i)^m[óo]dulo\s+([IVX]+|\d{1,2})\s*[.:\-–]\s*(\D.{5,110})$", l):
            if l.endswith((":", ",")):
                return []
            if "..." not in l:
                por.setdefault(m.group(1).upper(), m.group(2).strip(" ."))
    romanos = "I II III IV V VI VII VIII IX X XI XII XIII XIV XV".split()
    claves = romanos if "I" in por else [str(i) for i in range(1, 16)]
    out = []
    for c in claves:
        if c not in por:
            break
        out.append(por[c])
    return _enteros(_nombres(out)) if len(out) == len(por) else []


def plan_uncuyo(contenido: bytes, programa: str) -> list[str]:
    texto, tablas = _pdf(contenido, 30)
    texto = re.sub(r"(?m)^\s*(ORDENANZA( N.*)?|DIGITAL|\d{4}|\d)\s*$\n?", "", texto)
    if not documento_del_programa(texto[:6000], programa):
        return []
    return _enteros([re.sub(r"^[IVX]+\s*-\s*", "", n) for n in _columna_pdf(tablas)]) or _modulos(texto)


for _h in ("ffyl", "fca", "ingenieria", "fcm", "fcp", "derecho", "www.fodonto", "educacion", "fce", "fcai", "fad", "fcen"):
    LECTORES[f"{_h}.uncuyo.edu.ar"] = plan_uncuyo
    URL_DEL_PLAN[f"{_h}.uncuyo.edu.ar"] = url_uncuyo
    CON_PROGRAMA.add(f"{_h}.uncuyo.edu.ar")


# ---------------------------------------------------------------- UNL (the faculty's plan page, reached from unl.edu.ar's)
_FAC_UNL = re.compile(r"(?i)^https?://(www\.)?(fce|fhuc|fadu|fcm|fca|fcv|fich|fiq|fbcb|fcv)\.unl\.edu\.ar/.")


def url_unl(html: str, url: str) -> str | None:
    """The faculty's page the programme links to. The plan is one link further (see siguiente_unl)."""
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        u = urljoin(url, a["href"]).split("#")[0]
        if (_FAC_UNL.match(u) or re.search(r"(?i)unl\.edu\.ar/wp-content/.*plan.de.estudio.*\.pdf$", u)) and not re.search(r"(?i)electivas|\.(jpg|png)$", u):
            return u
    return None


def siguiente_unl(html: str, url: str) -> str | None:
    """From the faculty's page of a programme, its "Plan de estudios" (page or PDF)."""
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        u = urljoin(url, a["href"]).split("#")[0]
        t = a.get_text(" ", strip=True)
        if re.search(r"(?i)^(estructura del )?plan de estudios?\b|plan[-_ ]de[-_ ]estudio", t + " " + u) and u.rstrip("/") != url.rstrip("/") \
                and not re.search(r"(?i)electivas", u) and "unl.edu.ar" in u:
            return u
    return None


def _entre(lineas: list[str], desde: str, hasta: str) -> list[str]:
    marcas = [i for i, l in enumerate(lineas) if re.search(desde, l)]
    if not marcas:
        return []
    resto = lineas[marcas[-1] + 1:]
    fin = next((i for i, l in enumerate(resto) if re.search(hasta, l)), None)
    return resto[:fin] if fin is not None else []


def plan_unl(contenido, programa: str) -> list[str]:
    """Economics: the "Denominación"/"Asignatura" table; Humanities: the list between "Plan de Estudios" and "Volver";
    Agrarian Sciences and others: subjects with their UCAs or hours; a PDF: "Módulo" bullets or its subject table."""
    if isinstance(contenido, bytes):
        texto, tablas = _pdf(contenido, 40)
        if not documento_del_programa(texto[:8000], programa):
            return []
        # Hydrics: "CFB" are the compulsory courses, the rest optional.
        basicos = [" ".join((f[1] or "").split()) for t in tablas for f in t if len(f) > 2 and re.match(r"CFB\d", f[0] or "") and f[1]]
        if basicos:
            return _nombres(basicos)
        # A doctorate's list is the courses on offer, not its plan.
        if re.match(r"(?i)doctorado", programa):
            return []
        return _columna_pdf(tablas)
    soup = BeautifulSoup(contenido or "", "html.parser")
    cuerpo = soup.select_one(".entry-content, #contenido, main, article") or soup
    tabla = _columna_de_tablas(cuerpo, r"(?i)^denominaci[óo]n$") or _columna_de_tablas(cuerpo, r"(?i)^(asignaturas?|materias?|nombre del curso)$")
    if tabla:
        return [n for n in tabla if not n.isdigit()]
    lineas = _lineas_de_bloques(str(cuerpo))
    lista = _entre(lineas, r"^Plan de Estudios$", r"^⇐ Volver")
    if lista and all(len(l) < 100 for l in lista):
        return _nombres([l for l in lista if not re.search(r"(?i)^(tesis|cursos?|seminarios)$|optativ|electiv", l)])
    return _con_horas(lineas)


LECTORES["www.unl.edu.ar"] = plan_unl
URL_DEL_PLAN["www.unl.edu.ar"] = url_unl
SIGUIENTE["www.unl.edu.ar"] = siguiente_unl
CON_PROGRAMA.add("www.unl.edu.ar")


# ---------------------------------------------------------------- smaller sites
def _cuerpo(html: str):
    soup = BeautifulSoup(html or "", "html.parser")
    for t in soup(["nav", "header", "footer", "script", "style"]):
        t.extract()
    return soup


def plan_fau_unlp(html: str) -> list[str]:
    """Architecture, La Plata: the seminar table, or the coded list ("A.1. ... (20 horas)")."""
    soup = _cuerpo(html)
    r = _columna_de_tablas(soup) or _con_horas(_lineas_de_bloques(str(soup)))
    return _nombres([re.sub(r"^[A-C]\.?\s?\d\.\s*", "", n) for n in r if not re.match(r"(?i)(c\.?2\.\s*)?pasant", n)])


def url_exactas_mdp(html: str, url: str) -> str | None:
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        u = urljoin(url, a["href"])
        if u.startswith(url.rstrip("/") + "/") and "plan-de-estudio" in u:
            return u
    return None


def plan_exactas_mdp(html: str) -> list[str]:
    r = _columna_de_tablas(_cuerpo(html), r"(?i)^obligaci[óo]n acad[ée]mica$")
    return [n for n in r if not re.match(r"(?i)elaboraci[óo]n", n)]


def plan_unr(html: str) -> list[str]:
    """UNR's long pages: the seminars of the "Área de Formación Específica" table."""
    return _columna_de_tablas(_cuerpo(html))


def url_fcefyn(html: str, url: str) -> str | None:
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        u = urljoin(url, a["href"])
        if re.search(r"(?i)asignaturas-y-modalidad|\d\._Plan_de_Estudio\.pdf$", u):
            return u
    return None


def plan_fcefyn(contenido, programa: str) -> list[str]:
    if isinstance(contenido, bytes):
        texto, tablas = _pdf(contenido)
        return _columna_pdf(tablas) if documento_del_programa(texto, programa) else []
    lineas = _entre(_lineas_de_bloques(str(_cuerpo(contenido))), r"^[ÁA]reas$", r"(?i)^cursos optativos")
    return _nombres([l for l in lineas if l not in ("Fundamentos", "Orientación didáctica", "Innovación e investigación")])


for _host, _lector, _url in (("www.fau.unlp.edu.ar", plan_fau_unlp, None), ("exactas.mdp.edu.ar", plan_exactas_mdp, url_exactas_mdp),
                             ("unr.edu.ar", plan_unr, None), ("fcefyn.unc.edu.ar", plan_fcefyn, url_fcefyn)):
    LECTORES[_host] = _lector
    if _url:
        URL_DEL_PLAN[_host] = _url
CON_PROGRAMA.add("fcefyn.unc.edu.ar")


def fuentes_del_plan(html: str, url: str, abrir) -> list[str]:
    """The pages or documents a programme's page leads to for its plan, on the hosts with a reader here. ``abrir`` gives
    the HTML of a page (for the second hop)."""
    host = urlparse(url).hostname or ""
    if dominio := _dominio_privado(host):
        return _fuentes_privadas(dominio, html, url)
    buscar = URL_DEL_PLAN.get(host)
    primera = buscar(html, url) if buscar else None
    if not primera:
        return []
    segundo = SIGUIENTE.get(host)
    otra = segundo(abrir(primera) or "", primera) if segundo and not primera.lower().endswith(".pdf") else None
    return [primera] + ([otra] if otra else [])


def plan_del_sitio(html: str, url: str, programa: str, abrir) -> tuple[list[str], str]:
    """(subjects, their source) for a programme of a host with a reader here; nothing for any other. ``abrir`` gives a
    URL's content: text for a page, bytes for a PDF."""
    host = urlparse(url).hostname or ""
    if dominio := _dominio_privado(host):
        return _plan_privado(dominio, html, url, abrir)
    if host not in LECTORES:
        return [], url
    if host not in URL_DEL_PLAN:
        return leer(host, html, programa), url
    fuentes = fuentes_del_plan(html, url, lambda u: abrir(u) if isinstance(abrir(u), str) else "")
    if not fuentes:
        return [], url
    contenido = abrir(fuentes[-1])
    es_pdf = isinstance(contenido, bytes)
    # A reader of documents takes no page, and the other way round.
    if es_pdf != (host in _DE_DOCUMENTO) and host not in _DE_AMBOS:
        return [], url
    return (leer(host, contenido, programa) if contenido else []), fuentes[-1]


_DE_DOCUMENTO = {h for h in LECTORES if h.endswith("uncuyo.edu.ar")} | {"www.psi.uba.ar", "www.unpaz.edu.ar"}
_DE_AMBOS = {"www.unl.edu.ar", "fcefyn.unc.edu.ar"}


def _dominio_privado(host: str) -> str | None:
    todos = {*privadas.LECTORES, *privadas.LECTORES_PDF, *privadas.PLAN_URL}
    return next((d for d in todos if host == d or host.endswith("." + d)), None)


def _fuentes_privadas(dominio: str, html: str, url: str) -> list[str]:
    try:
        if dominio == "utn.edu.ar":
            # The page's own record lists its ordinances (a request of its own).
            return list(privadas.documentos_utn(html, url))
        buscar = privadas.PLAN_URL.get(dominio)
        otra = buscar(html, url) if buscar else None
    except Exception:
        return []
    return [otra] if otra else []


def _plan_privado(dominio: str, html: str, url: str, abrir) -> tuple[list[str], str]:
    pagina, documento = privadas.LECTORES.get(dominio), privadas.LECTORES_PDF.get(dominio)
    try:
        if pagina and (materias := pagina(html)):
            return materias, url
        for otra in _fuentes_privadas(dominio, html, url):
            contenido = abrir(otra)
            lector = documento if isinstance(contenido, bytes) else pagina
            if lector and contenido and (materias := lector(contenido)):
                return materias, otra
    except Exception:
        # A page or a document laid out another way gives nothing.
        pass
    return [], url
