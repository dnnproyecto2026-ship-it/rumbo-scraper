"""New readers for tertiary plans of Córdoba, Mendoza, Misiones, Corrientes, Jujuy, Formosa and Entre Ríos.

HTML readers have .ruta = True and read the saved page as it was served."""
import html
import re
import unicodedata

from bs4 import BeautifulSoup

_ORD = {"primer": 1, "primero": 1, "1": 1, "segundo": 2, "2": 2, "tercer": 3, "tercero": 3, "3": 3, "cuarto": 4, "4": 4,
        "quinto": 5, "5": 5, "i": 1, "ii": 2, "iii": 3, "iv": 4}


def _plano(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return " ".join(re.findall(r"[a-z0-9]+", "".join(c for c in t if unicodedata.category(c) != "Mn")))


def _limpio(t: str) -> str:
    return re.sub(r"\s+", " ", t.replace("\xa0", " ").replace("​", "")).strip(" .;*•-–")


def _sopa(ruta: str) -> BeautifulSoup:
    return BeautifulSoup(open(ruta, "rb").read(), "html.parser")


def _seguidos(materias):
    anios = [a for _, a in materias]
    if not materias or anios != sorted(anios) or set(anios) != set(range(1, max(anios) + 1)):
        return []
    return materias


def _registrar(nombre, funcion):
    funcion.__name__ = funcion.__qualname__ = nombre
    funcion.ruta = True
    globals()[nombre] = funcion


# --- Instituto Superior Antonio Ruiz de Montoya (Misiones), isparm.edu.ar: a "Plan de Estudios" tab, a header per
# year over a definition list (unit, term).
def _isparm(ruta: str, titulo: str):
    sopa = _sopa(ruta)
    cabezas = [_plano(h.get_text(" ")) for h in sopa.find_all(["h1", "h2"])]
    cabezas.append(_plano(sopa.title.get_text()) if sopa.title else "")
    texto = _plano(sopa.get_text(" "))
    if not re.search(titulo, " | ".join(cabezas)) and not re.search("el " + titulo + " tiene una duracion", texto):
        return []
    plan = sopa.select_one(".planDeEstudios")
    if plan is None:
        return []
    materias, anio = [], 0
    for e in plan.find_all(["h2", "h3", "h4", "dt"]):
        t = _limpio(e.get_text(" "))
        m = re.match(r"(?i)^(primer|segundo|tercer|cuarto|quinto)o? año", t)
        if e.name != "dt":
            if not m:
                return []
            anio = _ORD[m.group(1).lower()]
        elif anio and t:
            materias.append((t, anio))
    return _seguidos(materias)


for _n, _t in {
        "historia": "profesorado de educacion secundaria en historia",
        "geografia": "profesorado de educacion secundaria en geografia",
        "matematica": "profesorado de educacion secundaria en matematica",
        "lengua": "profesorado de educacion secundaria en lengua y literatura",
        "ingles": "profesorado (de educacion secundaria )?(de |en )?ingles",
        "inicial": "profesorado de educacion inicial",
        "biologia": "profesorado de educacion secundaria en biologia",
        "quimica": "profesorado de educacion secundaria en quimica",
        "fisica": "profesorado (de |en )?educacion fisica",
        "politica": "profesorado de educacion secundaria en ciencia politica",
        "psicologia": "profesorado de educacion secundaria en psicologia",
        "filosofia": "profesorado de educacion secundaria en filosofia",
        "visuales": "profesorado (de |en )?artes visuales",
        "sagradas": "profesorado (de |en )?ciencias sagradas",
        "tic": "profesorado de educacion secundaria en tecnologias de la informacion y la comunicacion",
}.items():
    _registrar("plan_isparm_" + _n, lambda ruta, t=_t: _isparm(ruta, t))


# --- Instituto Hernando Arias de Saavedra (Misiones), ariasdesaavedra.edu.ar: after "Plan de Estudio", a tab per
# year with a list.
def _saavedra(ruta: str, titulo: str):
    sopa = _sopa(ruta)
    primera = sopa.find(["h1", "h2", "h3"])
    cabeza = " | ".join(_plano(x.get_text(" ")) for x in (primera, sopa.title) if x)
    if not re.search(titulo, cabeza):
        return []
    materias, vistos = [], []
    for seccion in sopa.select("section.av_tab_section"):
        pestania = seccion.select_one(".tab")
        m = pestania and re.match(r"(?i)^(primer|segundo|tercer|cuarto|quinto)o? año", _limpio(pestania.get_text(" ")))
        if not m:
            continue
        anio = _ORD[m.group(1).lower()]
        if anio in vistos:
            return []
        vistos.append(anio)
        cuerpo = seccion.select_one(".tab_inner_content")
        filas = cuerpo.find_all("li") or cuerpo.find_all("p")
        for fila in filas:
            for br in fila.find_all("br"):
                br.replace_with("\n")
            for t in fila.get_text("").split("\n"):
                t = _limpio(t)
                # (a unit the page breaks over two items: "Residencia" / "Pedagógica.")
                if t == "Pedagógica" and materias and materias[-1] == ("Residencia", anio):
                    materias[-1] = ("Residencia Pedagógica", anio)
                elif t:
                    materias.append((t, anio))
        if not any(a == anio for _, a in materias):
            return []
    return _seguidos(materias)


for _n, _t in {
        "sistemas": "analisis de sistemas",
        "rrhh": "administracion de recursos humanos",
        "comercio": "comercio exterior",
        "contable": "gestion contable",
        "ambiental": "gestion ambiental",
        "higiene": "(seguridad e higiene|higiene y seguridad)",
        "matematica": "matematica",
        "agronomia": "agronomia",
        "biologia": "biologia",
        "portugues": "portugues",
        "politica": "ciencia politica",
        "informatica": "informatica",
        "economia": "economia",
}.items():
    _registrar("plan_saavedra_" + _n, lambda ruta, t=_t: _saavedra(ruta, t))


# --- A career's page on an institute's own site: the career's title, a heading per year over a line (or table row)
# per unit. As planes_sitios' Córdoba page reader, for three or four years, with the end of the plan marked per site.
from rumbo_scraper.parsers.disenos_caba_cba import _NO_ES_UNIDAD, _ORDINAL

_SIGLAS = {"edi", "esi", "tic", "tics", "ntic", "udi", "pyme", "pymes", "rrhh"}


def _nombre_de_pagina(t: str) -> str:
    t = re.sub(r"\s+", " ", t).strip(" .*|:;")
    if not t.isupper():
        return t
    salida = []
    for i, p in enumerate(t.split()):
        nucleo = re.sub(r"\W", "", p).lower()
        if re.fullmatch(r"[ivx]{1,4}", nucleo) or nucleo in _SIGLAS:
            salida.append(p)
        elif i and nucleo in {"de", "del", "la", "las", "los", "el", "y", "e", "en", "a", "al", "con", "para", "por", "su", "o", "u"}:
            salida.append(p.lower())
        else:
            salida.append(p.lower() if i else p.capitalize())
    return " ".join(salida)

_ANIO = re.compile(r"(?i)^(?:(primero?|segundo|tercero?|cuarto)(?:\s*año)?|([1-4])\s*(?:[º°]|er|do|ro|to)?\.?\s*año"
                   r"|año\s*([1-4])|(I{1,3}|IV)\s*año)\s*(?:de estudios?)?\s*(?:[:(–·-].*)?$")
_FIN = re.compile(r"(?i)^(?:in?s?cripci|requisitos|para rendir|perfil|clic\b|powered|profesorado (?:de|en)\b|tecnicatura\b|"
                  r"descarg|modalidad|duraci[óo]n|estructura curricular|correlativ|entradas? |compartir|comentari|deja un|"
                  r"condiciones de|relacionados$|¡quiero|ciudad capital|scroll al inicio|res\.|redes sociales y canales|c[óo]mo ingresar|certificaciones|organiz[áa] tu|campo profesional|navegaci|contacto|copyright|©|horarios?\b|r[ée]gimen|volver|leer m[áa]s|t[íi]tulo\b|autoridades|"
                  r"alcances|campo (?:laboral|ocupacional)|incumbencias|publicad|categor[íi]as|buscar|m[áa]s informaci)")
_SALTA = re.compile(r"(?i)^(?:c[áa]tedra|[12](?:er|do|°)\.? cuat\.?|pr[áa]cticas docentes|tec\d{3}|c[óo]digo|electivas|certificaci[óo]n intermedia.*|(?:primer|segundo|1er\.?|2do\.?|[12]\s*[°º])\s*cuatrimestre|cuatrimestral\b.*|anual\b.*|"
                    r"materias?|unidades? curricular(?:es)?|asignaturas?|formato|carga horaria.*|total.*|horas?.*|"
                    r"\d+ espacios(?: curriculares)?|espacios? curricular(?:es)?|(?:taller|seminario|asignatura|m[óo]dulo)|campo de .*|\d+(?:\s*(?:hs?|horas).*)?)\s*:?$")


def plan_pagina(titulo: str, fin: str | None, ruta: str) -> list[tuple[str, int]]:
    sopa = _sopa(ruta)
    for fuera in sopa.find_all(["script", "style", "nav", "header", "footer", "aside"]):
        fuera.decompose()
    cuerpo = sopa.select_one(".entry-content") or sopa.body or sopa
    for etiqueta in cuerpo.select(".lf-tag"):
        etiqueta.decompose()
    for br in cuerpo.find_all("br"):
        br.replace_with("\n")
    for celda in cuerpo.find_all(["td", "th"]):
        for dentro in celda.find_all(["p", "div"]):
            dentro.unwrap()
        celda.insert_after(" | ")
    for bloque in cuerpo.find_all(["p", "li", "div", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "dt", "dd"]):
        bloque.insert_before("\n")
        bloque.insert_after("\n")
    lineas = [re.sub(r"\s+", " ", l.replace("\xa0", " ").replace("​", "")).strip(" |") for l in cuerpo.get_text("").split("\n")]
    lineas = [l for l in lineas if l]
    primero = next((i for i, l in enumerate(lineas) if _ANIO.match(l.strip(" .*•-–"))), len(lineas))
    cabeza = [sopa.title.get_text() if sopa.title else ""] + [h.get_text(" ") for h in sopa.select(".entry-title, h1")]
    # the page's own title, or the career named in full just above the first year
    antes = [l for l in lineas[max(0, primero - 15):primero] if re.search(r"(?i)tecnicatura|profesorado|t[ée]cnico superior|carrera", l)]
    junto = _plano(" ".join(lineas[max(0, primero - 15):primero])) if antes else ""
    if not re.search(titulo, " | ".join(_plano(c) for c in cabeza) + " | " + junto):
        return []
    materias, numeros, anio = [], [], 0
    for linea in lineas:
        marca = _ANIO.match(linea.strip(" .*•-–"))
        if marca:
            palabra = (marca.group(1) or "").lower()
            nuevo = _ORDINAL.get(palabra) or _ORD.get((marca.group(2) or marca.group(3) or marca.group(4) or "").lower())
            if nuevo == anio + 1:
                anio = nuevo
                continue
            if nuevo == anio:
                continue
            if anio and materias:
                break
            continue
        if not anio:
            continue
        if _FIN.match(linea) or (fin and re.search(fin, linea)):
            if materias and materias[-1][1] == anio:
                break
            continue
        partes = [p.strip() for p in linea.split("|") if p.strip()]
        if not partes:
            continue
        nombre = partes[0]
        if len(partes) > 1 and re.fullmatch(r"\d{1,2}\.?", nombre):
            numeros.append(int(nombre.rstrip(".")))
            nombre = partes[1]
        nombre = re.sub(r"^(?:\d{1,2}\s*[.)\-–]+\s*|[•●▪\-–*·]\s*)", "", nombre)
        # (the term glued to the name: "Inglés IAnual", "Compras2.º cuatrimestre")
        nombre = re.sub(r"\s*[–-]\s*(?:Anual|Cuat\.?)[\s.;]*$", "", nombre.strip())
        nombre = re.sub(r"(?<=[\wáéíóú)])(?:Anual|\d\s*\.?\s*(?:er|º|do|°)\.? cuatrimestre)$", "", nombre).strip(" .;*:–-")
        if len(nombre) < 3 or not re.search(r"[^\W\d_]{2}", nombre) or _NO_ES_UNIDAD.match(nombre) or _SALTA.match(nombre):
            continue
        if len(nombre) > 180:
            break
        materias.append((_nombre_de_pagina(nombre), anio))
    if numeros and len(numeros) >= len(materias) - 1 and numeros != list(range(1, len(numeros) + 1)):
        return []
    anios = {a for _, a in materias}
    if not anios or anios != set(range(1, max(anios) + 1)) or max(anios) < 3 or any(sum(a == y for _, a in materias) < 3 for y in anios):
        return []
    return materias


# --- Instituto Tecnológico en Minería (Mendoza), insutec.edu.ar: "PRIMER AÑO" over "- Módulo N: name", a long name
# going on in the next line.
def plan_insutec_petroleo(ruta: str):
    sopa = _sopa(ruta)
    if "tecnicatura superior en petroleo" not in _plano(sopa.title.get_text()):
        return []
    for fuera in sopa.find_all(["script", "style", "nav"]):
        fuera.decompose()
    lineas = [_limpio(l) for l in sopa.get_text("\n").split("\n")]
    materias, anio, numeros, abierta = [], 0, [], False
    for linea in filter(None, lineas):
        cabeza = re.match(r"(?i)^(primer|segundo|tercer) año$", linea)
        modulo = re.match(r"^M[óo]dulo (\d+)\s*[:.]\s*(.+)$", linea)
        if cabeza:
            anio, abierta = _ORD[cabeza.group(1).lower()], False
        elif anio and modulo:
            numeros.append(int(modulo.group(1)))
            materias.append((modulo.group(2).strip(" .,"), anio))
            abierta = modulo.group(2).endswith(",") or modulo.group(2).endswith((" y", " de"))
            if abierta:
                materias[-1] = (modulo.group(2), anio)
        elif anio and materias and linea[:1].islower():
            materias[-1] = (f"{materias[-1][0]} {linea}", anio)
        elif anio and materias:
            break
    if numeros != list(range(1, len(materias) + 1)):
        return []
    return _seguidos(materias)


plan_insutec_petroleo.ruta = True


def _de_pagina(titulo: str, fin: str | None = None):
    return lambda ruta: plan_pagina(titulo, fin, ruta)


# The pages read with plan_pagina, one named reader each: (name, the career in the page's title, where the plan ends).
PAGINAS = [
    ("plan_ies7_psicologia", "psicologia", None), ("plan_ies7_historia", "historia", None),
    ("plan_ies7_lengua", "lengua y literatura", None), ("plan_ies7_politica", "ciencia politica", None),
    ("plan_ies7_sagradas", "ciencias sagradas", None), ("plan_ies7_especial_intelectual", "discapacidad intelectual", None),
    ("plan_ies7_software", "desarrollo de software", None), ("plan_ies7_laboratorio", "laboratorio de analisis clinicos", None),
    ("plan_ies7_pyme", "administracion de empresas con orientacion en pyme", None),
    ("plan_goya_hoteleria", "hoteleria", None), ("plan_goya_vial", "seguridad vial", None),
    ("plan_goya_infraestructura", "infraestructura informatica", None), ("plan_goya_bromatologia", "bromatologia", None),
    ("plan_goya_tecnologica", "educacion tecnologica", None), ("plan_goya_historia", "historia", None),
    ("plan_goya_agronomia", "agronomia", None),
    ("plan_ituzaingo_gastronomia", "gastronomia", None), ("plan_ituzaingo_higiene", "higiene y seguridad en el trabajo", None),
    ("plan_ituzaingo_enfermeria", "enfermeria", None),
    ("plan_cossio_enfermeria", "enfermeria", None),
    ("plan_llano_hoteleria", "hoteleria", None), ("plan_llano_gastronomia", "gastronomia", None),
    ("plan_llano_bromatologia", "bromatologia", None), ("plan_llano_bibliotecologia", "bibliotecologia", None),
    ("plan_llano_agente", "agente sanitario y promotor de salud", None),
    ("plan_isteec_logistica", "logistica", None), ("plan_isteec_turismo", "turismo", None),
    ("plan_isteec_administracion", "administracion de empresas", None), ("plan_isteec_marketing", "marketing", None),
    ("plan_isteec_comercio", "comercio internacional", None), ("plan_isteec_contabilidad", "contabilidad", None),
    ("plan_isteec_enologia", "enologia", None),
    ("plan_insutec_mineria", "mineria", None),
    ("plan_iaes_administracion", "administracion de empresas", None),
]
PAGINAS += [("plan_arte9014_musica", "profesorado de musica", None), ("plan_arte9014_danza", "profesorado de danzas", None),
            ("plan_arte9014_teatro", "profesorado de teatro", None), ("plan_arte9014_visuales", "profesorado de artes visuales", None),
            ("plan_itesposadas_gastronomia", "gastronomia", None), ("plan_hasenkamp_economia", "profesorado de economia", None)]
PAGINAS += [("plan_virasoro_fisica", "educacion secundaria en fisica", None), ("plan_delta_higiene", "higiene y seguridad en el trabajo", None),
            ("plan_ist232_diseno", "diseno grafico y comunicacion visual", None), ("plan_concordia_tecnologica", "profesorado de educacion tecnologica", None),
            ("plan_ies9011_historia", "historia", None), ("plan_ies9011_geografia", "geografia", None),
            ("plan_isce_rrhh", "administracion de recursos humanos", None), ("plan_isce_marketing", "marketing", None),
            ("plan_cortazar_hoteleria", "hoteleria", None), ("plan_sagarna_software", "analisis y desarrollo de software", None),
            ("plan_isju_diseno", "diseno grafico", None), ("plan_isju_software", "desarrollo de software", None),
            ("plan_alberti_geografia", "profesorado de educacion secundaria en geografia", None),
            ("plan_alberti_economia", "profesorado en economia y gestion de las organizaciones", None)]
for _n, _t, _f in PAGINAS:
    _registrar(_n, _de_pagina(_t, _f))


# --- Instituto Santo Cura de Ars (Mercedes, Buenos Aires), institutosantocuradears.edu.ar: the Profesorado en Ciencias
# Sagradas page lists its plan by year ("Primer año" ... "Cuarto año") and closes with a note that the plan may change.
# The EDI (the unit the institute defines) is not a named unit and stays out; the page prints "Historia de la Iglesia I"
# in both the first and the second year, kept once (where it first appears).
def plan_isca_sagradas(ruta: str):
    materias, vistos = [], set()
    for nombre, anio in plan_pagina("ciencias sagradas", r"El plan de estudios puede sufrir", ruta):
        if re.match(r"EDI\b", nombre) or nombre.lower() in vistos:
            continue
        vistos.add(nombre.lower())
        materias.append((nombre, anio))
    return _seguidos(materias)


plan_isca_sagradas.ruta = True


# --- Corrientes, the designs as the Instituto Superior Curuzú Cuatiá publishes them: "1º año" over numbered rows
# (number, unit, term, format, hours), a long name set above and below its number.
def _curuzu(texto: str, titulo: str):
    if titulo not in _plano(texto[:600]):
        return []
    materias, numeros, anio, dentro, arriba = [], [], 0, False, ""
    pendiente = False
    for linea in texto.splitlines():
        limpia = linea.strip()
        if "PLAN DE ESTUDIO" in limpia:
            dentro = True
            continue
        cabeza = re.match(r"^([123])\s*[º°]\s*año$", limpia)
        if dentro and cabeza:
            anio, arriba, pendiente = int(cabeza.group(1)), "", False
            continue
        if not anio or not limpia:
            continue
        if re.match(r"(?i)^(unidad curricular|horas$|did[áa]cticas|gral\.|3774|inst\.|total|correlativ|r[ée]gimen de)", limpia) \
                or "@" in limpia:
            if re.match(r"(?i)^correlativ|^r[ée]gimen de", limpia):
                break
            arriba = ""
            continue
        fila = re.match(r"^(\d{1,2})\s+(.*?)\s*(?:(?:[12]\s*[º°]\s*)?Cuatrimest\w+|Anual)\b.*?\d+\s*horas?$", limpia)
        if fila:
            numeros.append(int(fila.group(1)))
            nombre = fila.group(2).strip()
            if not nombre:
                nombre, pendiente = arriba, True
            materias.append((nombre, anio))
            arriba = ""
        elif pendiente:
            materias[-1] = (f"{materias[-1][0]} {limpia}".strip(), materias[-1][1])
            pendiente = False
        else:
            arriba = limpia
    if not numeros or numeros != list(range(1, len(numeros) + 1)):
        return []
    return _seguidos([(re.sub(r"\s+", " ", n), a) for n, a in materias])


def plan_curuzu_enfermeria(texto: str):
    return _curuzu(texto, "enfermer")


def plan_curuzu_infraestructura(texto: str):
    return _curuzu(texto, "tecnicatura superior en infraestructura informatica")


def plan_curuzu_higiene(texto: str):
    return _curuzu(texto, "higiene y seguridad en el trabajo")


def plan_curuzu_agropecuaria(texto: str):
    return _curuzu(texto, "gestion de la produccion agropecuaria")


# --- Corrientes, the "Diseño Curricular Jurisdiccional" of a tecnicatura: a ruled table of numbered units
# ("Año | Ref | UNIDADES CURRICULARES"), the year at the first row of each.
def _jurisdiccional(ruta: str, titulo: str):
    import pdfplumber

    materias, anio = [], 0
    with pdfplumber.open(ruta) as pdf:
        if titulo not in _plano(" ".join(p.extract_text() or "" for p in pdf.pages[:3])):
            return []
        for pagina in pdf.pages[:30]:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [re.sub(r"\s+", " ", (c or "")).strip() for c in fila]
                    marca = next((c for c in celdas[:2] if re.fullmatch(r"[123]\s*[º°](?:\s*año)?", c, re.I)), None)
                    for i, c in enumerate(celdas[:-1]):
                        siguiente = len(materias) + 1
                        if re.fullmatch(r"\d{1,2}\.?", c) and int(c.rstrip(".")) == siguiente:
                            nombre = next((x for x in celdas[i + 1:] if re.search(r"[^\W\d_]{3}", x)), "")
                            if marca:
                                anio = int(marca[0])
                            if nombre and anio:
                                materias.append((nombre, anio))
                            break
                    else:
                        if marca and materias:
                            anio = int(marca[0])
            if materias and len({a for _, a in materias}) == 3 and "profesionalizante iii" in _plano(materias[-1][0]):
                break
    return _seguidos(materias)


def plan_jurisdiccional_agropecuaria_corrientes(ruta: str):
    return _jurisdiccional(ruta, "gestion de la produccion agropecuaria")


def plan_jurisdiccional_higiene_corrientes(texto: str):
    """Its "Distribución de la carga horaria": a table per year and term of numbered units; an annual one stands in
    both terms under one number."""
    if "higiene y seguridad en el trabajo" not in _plano(texto[:1500]):
        return []
    materias, anio = {}, 0
    inicio = [m.start() for m in re.finditer(r"Distribución de la carga horaria", texto)]
    if not inicio:
        return []
    for linea in texto[inicio[-1]:].splitlines():
        cabeza = re.match(r"^\s*([123])(?:er|do)\.? Año\s+(?:1er|2do)\.? Cuatrimestre", linea)
        if cabeza:
            anio = int(cabeza.group(1))
            continue
        if re.match(r"^\s*3\.2\.4", linea):
            break
        fila = re.match(r"^\s*(\d\d)\s+(?:\(\*\))?\s*(\S.*?)\s{2,}(?:Cuatrimestral|Anual)\b", linea)
        if anio and fila:
            materias.setdefault(int(fila.group(1)), (fila.group(2), anio))
    if sorted(materias) != list(range(1, len(materias) + 1)):
        return []
    return _seguidos([materias[n] for n in sorted(materias)])


plan_jurisdiccional_agropecuaria_corrientes.ruta = True


# --- A tecnicatura design as a ruled table of numbered units, a "TOTAL" row closing each year (Jujuy's annexes).
def _totales(ruta: str, titulo: str):
    import pdfplumber

    materias, anio, vistos = [], 1, 0
    with pdfplumber.open(ruta) as pdf:
        paginas = pdf.pages[:45]
        if titulo not in _plano(" ".join(p.extract_text() or "" for p in paginas[:4])):
            return []
        for pagina in paginas:
            for tabla in pagina.extract_tables():
                # (the units sorted by field of formation are not the plan by year)
                if tabla and "campo" in _plano(" ".join(c or "" for c in tabla[0])):
                    continue
                for fila in tabla:
                    celdas = [(c or "").strip() for c in fila]
                    todo = _plano(" ".join(celdas))
                    if re.search(r"\btotal\b", todo):
                        if materias and materias[-1][1] == anio:
                            anio += 1
                        continue
                    for i, c in enumerate(celdas):
                        if re.fullmatch(r"\d{1,2}", c) and int(c) == len(materias) + 1:
                            nombre = next((x for x in celdas[i + 1:] if re.search(r"[^\W\d_]{4}", x)
                                           and not re.fullmatch(r"(?i)(materia|taller|seminario|esp\.?|fund\.?|gral\.?|p\.? ?prof\.?)", x)), "")
                            if nombre and anio <= 3:
                                materias.append((_nombre_de_pagina(re.sub(r"\s+", " ", nombre)), anio))
                                vistos = anio
                            break
            if anio > 3:
                break
    if anio != 4:
        return []
    # (two numbered rows the table cuts in the wrong place)
    nombres = [n for n, _ in materias]
    for i in range(len(materias) - 1):
        if nombres[i] == "Recursos y Herramientas" and nombres[i + 1] == "Informáticas Legislación":
            materias[i] = ("Recursos y Herramientas Informáticas", materias[i][1])
            materias[i + 1] = ("Legislación", materias[i + 1][1])
    return _seguidos(materias)


for _n, _t in {"plan_jujuy_software_ies1": "desarrollo de software", "plan_jujuy_indumentaria_ies10": "indumentaria",
               "plan_jujuy_turismo": "tecnicatura superior en turismo", "plan_jujuy_pyme_ies6": "con orientacion en pymes",
               "plan_jujuy_agroecologia": "agro", "plan_jujuy_soporte": "soporte de infraestructura de tecnologia de la informacion",
               "plan_jujuy_higiene_ies6": "seguridad e higiene laboral"}.items():
    _registrar(_n, lambda ruta, t=_t: _totales(ruta, t))


# --- Mendoza's DGE annexes, "Distribución de espacios curriculares por año": a table per year, two columns of terms,
# the units numbered in their cells ("7.Organización y Conducción Empresaria"); an annual one stands in both.
def _numeradas_por_tabla(ruta: str, titulo: str, depurar: bool = False):
    import pdfplumber

    anios: dict[int, dict] = {1: {}, 2: {}, 3: {}}
    with pdfplumber.open(ruta) as pdf:
        if titulo not in _plano(" ".join(p.extract_text() or "" for p in pdf.pages[:3])):
            return []
        anio, dentro = 0, False
        for pagina in pdf.pages[:60]:
            texto = pagina.extract_text() or ""
            if re.search(r"(?i)distribuci[óo]n (?:y organizaci[óo]n )?de (?:los )?espacios curriculares", texto) \
                    and re.search(r"(?i)primer a[ñn]o", texto):
                dentro = True
            if not dentro:
                continue
            fin = False
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [re.sub(r"\s+", " ", c or "").strip() for c in fila]
                    todo = _plano(" ".join(celdas))
                    cabeza = re.fullmatch(r"(primer|segundo|tercer)o? ano", todo)
                    if cabeza:
                        anio = _ORD[cabeza.group(1)]
                        continue
                    if re.search(r"total horas.*(tecnicatura|carrera)", todo):
                        fin = anio == 3
                        anio = 0
                    if not anio:
                        continue
                    for t in celdas:
                        m = re.match(r"^(\d{1,2})\s?[.\-]\s?([^\d\W].+)$", t)
                        if m and not any(int(m.group(1)) in a for a in anios.values()):
                            anios[anio][int(m.group(1))] = m.group(2).strip(" .*")
                    if depurar:
                        print(anio, celdas)
            if fin:
                break
    numeros = [n for a in (1, 2, 3) for n in sorted(anios[a])]
    if not all(anios.values()) or numeros != list(range(1, len(numeros) + 1)):
        return []
    return _seguidos([(anios[a][n], a) for a in (1, 2, 3) for n in sorted(anios[a])])


for _n, _t in {"plan_mendoza_logistica": "tecnicatura superior en logistica",
               "plan_mendoza_comunicacion": "tecnicatura superior en comunicacion social",
               "plan_mendoza_indumentaria": "diseno de indumentaria",
               "plan_mendoza_redes": "redes", "plan_mendoza_laboratorio": "laboratorio de analisis clinicos",
               "plan_mendoza_gastronomia": "gastronomia", "plan_mendoza_mecatronica": "mecatronica",
               "plan_mendoza_alimentos": "enologia e industria", "plan_mendoza_locucion": "locucion"}.items():
    _registrar(_n, lambda ruta, t=_t: _numeradas_por_tabla(ruta, t))


# (its modules carry their number: "1 SISTEMAS MECÁNICOS")
def plan_ies9023_mecatronica(ruta: str):
    materias = plan_pagina("tecnicatura superior en mecatronica", None, ruta)
    numeros = [re.match(r"(\d{1,2})\s+(.+)", n) for n, _ in materias]
    if not materias or not all(numeros) or [int(m.group(1)) for m in numeros] != list(range(1, len(materias) + 1)):
        return []
    return [(m.group(2)[0].upper() + m.group(2)[1:], a) for m, (_, a) in zip(numeros, materias)]


plan_ies9023_mecatronica.ruta = True


# --- Formosa, the Diseño Curricular Jurisdiccional of the Profesorado de Educación Primaria: the "Distribución por
# año" table, a unit per line in capitals. Its year labels float beside the rows, so the years open at the units the
# design's own "Unidad Curricular | Año" lists put first in each, and "Sujeto de la Educación Primaria", whose year
# no list gives, is the one the units' descriptions place it in.
def plan_primaria_formosa(texto: str):
    if "profesorado de educacion primaria" not in _plano(texto):
        return []
    i = texto.find("Distribución por año de horas presenciales")
    j = texto.find("LA INSTITUCIÓN DEFINIRÁ", i)
    segundo = re.search(r"(?s)\n\s*SEGUNDO AÑO\s*\n(.*?)\n\s*TERCER AÑO\s*\n", texto[texto.find("PRIMER AÑO", j):])
    if i < 0 or j < 0 or not segundo or "Sujeto de la Educación Primaria" not in segundo.group(1):
        return []
    abre = {"TIC I": 2, "SOCIOLOGIA DE LA EDUCACION": 3, "INGLES": 4}
    materias, anio = [], 1
    for linea in texto[i:j].splitlines():
        t = re.sub(r"^\s*(?:[1-4]º|año)(?=\s)", "", linea).strip()
        t = re.split(r"\s{2,}|\s+(?=ANUAL\b|CUATRIMESTRAL\b)", t)[0].strip()
        if not re.fullmatch(r"[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ :\-]{2,}", t) \
                or t in ("ANUAL", "CUATRIMESTRAL", "TOTAL", "UNIDAD CURRICULAR", "REGIME", "REGIMEN", "HORAS RELOJ", "HORAS CATEDRAS", "HORAS CÁTEDRAS"):
            continue
        anio = abre.get(t, anio)
        # (the one unit of the second year the table prints after the page break)
        propio = 2 if t == "SUJETO DE LA EDUCACION PRIMARIA" else anio
        materias.append((re.sub(r"\b(argentina|latinoamericana|formosa)\b", lambda m: m.group(1).capitalize(), _nombre_de_pagina(t)), propio))
    return materias if [sum(a == y for _, a in materias) >= 7 for y in (1, 2, 3, 4)] == [True] * 4 else []


# --- Formosa's designs of secondary profesorados: the index of "9.- Unidades curriculares", a heading per year over
# "9.N.- Unidad Curricular: name ... page", numbered without a gap.
def _indice_formosa(texto: str, titulo: str, seccion: str = "9"):
    if titulo not in _plano(texto[:20000]):
        return []
    i = re.search(r"(?i)" + seccion + r"\.- Unidades Curriculares[ \t\d]*\n", texto)
    if not i:
        return []
    materias, numeros, anio = [], [], 0
    for linea in texto[i.end():].splitlines():
        cabeza = re.match(r"(?i)^\s*(PRIMER|SEGUNDO|TERCER|CUARTO) AÑO\b", linea)
        if cabeza:
            nuevo = _ORD[cabeza.group(1).lower()]
            if nuevo != anio + 1:
                break
            anio = nuevo
            continue
        if re.match(r"^\s*Agradecimientos", linea):
            break
        fila = re.match(r"^\s*" + seccion + r"[.\- ]+(\d{1,2})\s*\.?\s*-?\s*Unidad Curricular:\s*(.*?)(?:\s{2,}\d+)?\s*$", linea)
        if fila and anio:
            numeros.append(int(fila.group(1)))
            materias.append((fila.group(2).strip(), anio))
    if anio != 4 or numeros != list(range(1, len(numeros) + 1)):
        return []
    return _seguidos(materias)


def plan_lengua_formosa(texto: str):
    return _indice_formosa(texto, "lengua y literatura")


def plan_fisica_formosa(texto: str):
    return _indice_formosa(texto, "en fisica")


def plan_inicial_formosa(texto: str):
    return _indice_formosa(texto, "educacion inicial", "8")


# --- Entre Ríos, Ciencia Política teaching degree (Res. 4800/15 CGE), as the Profesorado Superior de Ciencias Sociales
# of Concordia publishes it: its correlatives app carries the plan as data, one object per unit with its name and year.
# The two UDI (units the institute defines) are not named by the design and stay out.
def plan_concordia_ciencia_politica(ruta: str):
    crudo = open(ruta, "rb").read().decode("utf-8", "replace")
    if not re.search(r"RESOLUCI[ÓO]N N° 4800 C\.G\.E", crudo) or "Ciencia Política" not in crudo:
        return []
    inicio = crudo.find("const materias = [")
    if inicio < 0:
        return []
    bloque = crudo[inicio:crudo.find("];", inicio)]
    materias = [(html.unescape(nombre).strip(), int(anio))
                for nombre, anio in re.findall(r'\{\s*id:\s*"[^"]+",\s*codigo:\s*"[^"]*",\s*nombre:\s*"([^"]+)",\s*año:\s*(\d)', bloque)]
    if len(materias) != bloque.count("nombre:") or max((a for _, a in materias), default=0) != 4:
        return []
    return _seguidos([(n, a) for n, a in materias if not re.match(r"UDI\b", n)])


plan_concordia_ciencia_politica.ruta = True


# --- Entre Ríos, Ciencias de la Educación teaching degree (Res. 4796/15 CGE), as Gualeguaychú's ISPED D-149 publishes
# it: one column per year ("1º AÑO" … "5º AÑO") of numbered units (code, name, format). The UDI (units the institute
# defines) carry no code and stay out; unit 32's name is kept abbreviated, as the page and its PDF both print it.
_ANIO_ISPED = {"1º AÑO": 1, "2º AÑO": 2, "3º AÑO": 3, "4º AÑO": 4, "5º AÑO": 5}


def plan_isped_ciencias_educacion(ruta: str):
    sopa = _sopa(ruta)
    texto = sopa.get_text(" ")
    if "Res. 4796/15 CGE" not in texto or "Ciencias de la Educación" not in texto:
        return []
    materias, codigos = [], []
    for columna in sopa.select("section.year-column"):
        cabeza = columna.select_one(".year-header")
        anio = _ANIO_ISPED.get(_limpio(cabeza.get_text(" ")) if cabeza else "")
        if not anio:
            return []
        for unidad in columna.select(".subject-info"):
            codigo, nombre = unidad.select_one(".subject-code"), unidad.select_one(".subject-name")
            if not nombre:
                return []
            if not codigo or not _limpio(codigo.get_text()).isdigit():
                continue  # an UDI
            codigos.append(int(_limpio(codigo.get_text())))
            materias.append((re.sub(r"\s+", " ", nombre.get_text(" ")).strip(), anio))  # keeps "Sup."'s point
    if codigos != list(range(1, 35)):
        return []
    return _seguidos(materias)


plan_isped_ciencias_educacion.ruta = True


# --- Entre Ríos, Filosofía (Res. 4793/15 CGE) and Psicología (Res. 4797/15 CGE) teaching degrees, as the Instituto de
# Profesorado "Concordia" publishes them: one table row per unit (year, name, hours, regime), years in order. The UDI
# (units the institute defines) are not named by the design and stay out; the row count is the plan's.
_ANIO_IPPC = {"1º año": 1, "2º año": 2, "3º año": 3, "4º año": 4}


def _ippc(resolucion: str, titulo: str, filas: int):
    def lector(ruta: str):
        sopa = _sopa(ruta)
        cabeza = next((h for h in sopa.find_all("h3") if resolucion in h.get_text()), None)
        if not cabeza or titulo not in cabeza.get_text():
            return []
        tabla = cabeza.find_next("table")
        materias, vistas = [], 0
        for fila in tabla.select("tbody tr") if tabla else []:
            celdas = [_limpio(c.get_text(" ")) for c in fila.find_all("td")]
            if len(celdas) != 4 or celdas[0] not in _ANIO_IPPC or not celdas[2].isdigit():
                return []
            vistas += 1
            if celdas[1] != "UDI":
                materias.append((celdas[1], _ANIO_IPPC[celdas[0]]))
        if vistas != filas:
            return []
        return _seguidos(materias)
    lector.ruta = True
    return lector


plan_ippc_filosofia = _ippc("Res. 4793/15 C.G.E.", "Profesor de Educación Secundaria en Filosofía", 39)
plan_ippc_psicologia = _ippc("Resol. 4797/15 CGE", "Profesor de Educación Secundaria en Psicología", 38)
