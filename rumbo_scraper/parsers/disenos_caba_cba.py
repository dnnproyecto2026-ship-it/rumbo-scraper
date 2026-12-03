"""Readers for the study plans of CABA's and Córdoba's tertiary careers (official designs)."""
from __future__ import annotations

import functools
import re

import pdfplumber

from rumbo_scraper.normalizers.text import comparison_key
from rumbo_scraper.parsers import planes_sitios

_ANIO = re.compile(r"(?i)(\d)\s*['’]?\s*[º°o]?\s*:?\s*AÑO\b")
_TOTAL = re.compile(r"(?i)total\s*:?\s*(\d+)\s+unidades\s+curriculares")


def _limpio(celda: str | None) -> str:
    texto = re.sub(r"\s+", " ", celda or "").replace(" ,", ",")
    # A footnote's number stuck to the acronym that closes a name ("TIC y su enseñanza en DA11").
    return re.sub(r"(?<=\b[A-Z]{2})\d{1,2}$", "", texto.strip(" *"))


def _entero(materias):
    anios = {a for _, a in materias}
    return materias if anios and anios == set(range(1, max(anios) + 1)) else []


def plan_cba_tablas(encabezado: str, ruta: str) -> list[tuple[str, int]]:
    """Córdoba's DGES "estructura curricular": a table per year headed "... : 1º AÑO", a row per unit
    (name, weekly hours, yearly hours...) and "Total: N Unidades Curriculares". A name cell split in two
    sub-rows (the level a didactics is for) is two units. Nothing unless every year has its total's units."""
    materias: list[tuple[str, int]] = []
    vistos: set[int] = set()
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                cabeza = " ".join(_limpio(c) for fila in tabla[:3] for c in fila if c)
                anio = _ANIO.search(cabeza)
                if not anio or not re.search(encabezado, cabeza, re.I):
                    continue
                anio = int(anio.group(1))
                del_anio: list[str] = []
                total = None
                madre = None
                for fila in tabla:
                    primera = _limpio(fila[0])
                    cierre = _TOTAL.match(primera)
                    if cierre:
                        total = int(cierre.group(1))
                        break
                    horas = [c for c in fila[1:] if c and re.fullmatch(r"\s*\d{1,3}\s*\**\s*", c)]
                    sub = next((_limpio(c) for c in fila[1:3] if c and re.match(r"(?i)\s*nivel\b", c)), None)
                    if sub:
                        if primera:
                            madre = primera
                        if madre:
                            del_anio.append(f"{madre}: {sub}")
                        continue
                    if primera and len(horas) >= 2 and not re.match(r"(?i)campo|total|hs", primera):
                        del_anio.append(primera)
                if total is None or total != len(del_anio) or anio in vistos:
                    return []
                vistos.add(anio)
                materias += [(n, anio) for n in del_anio]
    return _entero(materias)


def _plan_modular(ruta: str) -> list[tuple[str, int]]:
    """A modular tecnicatura of Córdoba: "8.2 Estructura modular", a table per year with each unit numbered
    through the career and "Total de Espacios Curriculares: N" closing each year."""
    materias: list[tuple[str, int]] = []
    totales: dict[int, int] = {}
    anio, orden = 0, 0
    empezado = False
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                # From the first table of units on (a year cut by the page goes on in a table with no head).
                empezado = empezado or any(re.search(r"(?i)ESPACIO\s+CURRICULAR", c or "") for f in tabla[:3] for c in f)
                if not empezado:
                    continue
                for fila in tabla:
                    texto = " ".join(c for c in fila if c)
                    if re.match(r"\d+$", (fila[0] or "").strip()) and len(fila) > 3:
                        numero = int(fila[0])
                        if numero != orden + 1:
                            return []
                        orden = numero
                        if numero == 1:
                            anio = 1
                        materias.append((_limpio(fila[2]).rstrip("."), anio))
                    total = re.search(r"Total de Espacios Curriculares:\s*(\d+)", texto)
                    if total:
                        totales[anio] = int(total.group(1))
                        anio += 1
            if len(totales) == 3:
                break
    if len(totales) != 3 or any(sum(a == y for _, a in materias) != n for y, n in totales.items()):
        return []
    return _entero(materias)


def plan_cba_artes_visuales_tec(ruta: str) -> list[tuple[str, int]]:
    return _plan_modular(ruta)


def plan_cba_economia(texto: str) -> list[tuple[str, int]]:
    """Córdoba's Economía design: ``plan_cordoba``, with the two halves of "Derecho" named whole."""
    mitades = {"Civil y Comercial": "Derecho Civil y Comercial", "Laboral": "Derecho Laboral"}
    return [(mitades.get(n, n), a) for n, a in planes_sitios.plan_cordoba("ECONOM", texto)]


plan_cba_musica = functools.partial(plan_cba_tablas, r"PROFESORADO DE MÚSICA")
plan_cba_visuales = functools.partial(plan_cba_tablas, r"PROFESORADO DE ARTES VISUALES")
plan_cba_especial_intelectual = functools.partial(plan_cba_tablas, r"DISCAPACIDAD INTELECTUAL")
plan_cba_especial_sordos = functools.partial(plan_cba_tablas, r"SORDOS E HIPOAC")
plan_cba_psicologia = functools.partial(plan_cba_tablas, r"SECUNDARIA\s+EN\s+PSICOLOG")
for _f in (plan_cba_musica, plan_cba_visuales, plan_cba_especial_intelectual, plan_cba_especial_sordos,
           plan_cba_psicologia, plan_cba_artes_visuales_tec):
    _f.ruta = True


def plan_cba_sagradas(texto: str) -> list[tuple[str, int]]:
    return planes_sitios.plan_cordoba("SAGRADAS", texto)


# ---------------------------------------------------------------- CABA

def _compacto(texto: str) -> str:
    return "".join(re.findall(r"[a-z0-9]+", comparison_key(texto)))


_MINUSCULAS = {"de", "del", "la", "las", "el", "los", "y", "en", "su", "e"}
_PROPIOS = {"cfg": "CFG", "cfe": "CFE", "argentina": "Argentina"}


def _tipo_titulo(nombre: str) -> str:
    palabras = nombre.lower().split()
    salida = []
    for i, p in enumerate(palabras):
        salida.append(_PROPIOS.get(p, p if i and p in _MINUSCULAS else p[:1].upper() + p[1:]))
    return " ".join(salida)


def plan_caba_secuencia(ruta: str) -> list[tuple[str, int]]:
    """The jurisdictional designs of CABA (2025) for Inicial and Primaria: the table "Secuenciación sugerida
    de la cursada por años académicos", two columns (terms) per year; a unit spanning several is of the year
    it begins in. The cells' broken words are spelled as the document writes them elsewhere. The institution's
    own spaces (EDI) are outside the design's count of units ("Total Unidades Curriculares"), which the
    reading has to match."""
    arreglos = {"leoenlaeducacionsuperior": "LECTURA, ESCRITURA Y ORALIDAD EN LA EDUCACIÓN SUPERIOR",
                "problematicasfilosoficascontemp": "PROBLEMÁTICAS FILOSÓFICAS CONTEMPORÁNEAS"}
    with pdfplumber.open(ruta) as pdf:
        textos = [p.extract_text() or "" for p in pdf.pages]
        total = next((m for m in (re.search(r"Total\s+Unidades\s+(\d+)", t) for t in textos) if m), None)
        pagina = next((i for i, t in enumerate(textos)
                       if "Secuenciación sugerida de la cursada" in t and "cuatrimestre" in t), None)
        if total is None or pagina is None:
            return []
        tabla = pdf.pages[pagina].extract_tables()[0]
    corrido = re.sub(r"\s+", " ", " ".join(textos))
    palabras = corrido.split()
    compactas = [_compacto(p) for p in palabras]
    todo = "".join(compactas)
    materias: list[tuple[str, int]] = []
    empezado = False
    for fila in tabla:
        if any(c and re.match(r"(?i)pedagog", c) for c in fila):
            empezado = True
        if not empezado or len(fila) != 8:
            continue
        for columna, celda in enumerate(fila):
            celda = _limpio(celda)
            if not celda or celda.startswith("EDI"):
                continue
            celda = celda.replace(" CS ", " CIENCIAS ")
            # The integrated units are named by what follows their format, except those of the practice.
            celda = re.sub(r"(?i)^unidad curricular integral\s*:\s*(?!observaci|pr[áa]ctica|residencia)", "", celda)
            clave = _compacto(celda)
            celda = arreglos.get(clave, celda)
            reconstruido = clave in arreglos
            nombre = celda
            if re.search(r"(?i)\b(?![yeoau]\b)[^\W\d] |\b(?![yeoau]\b)[^\W\d]$|E S$|ZACI ÓN|CACIÓ N|CIONA L|CULARE S|CIONE S|ÁNEA S", celda):
                nombre, reconstruido = _reescrito(celda, palabras, compactas), True
            if not nombre or reconstruido and _compacto(nombre) not in todo:
                return []
            materias.append((_tipo_titulo(nombre), columna // 2 + 1))
    if len(materias) != int(total.group(1)):
        return []
    return _entero(sorted(materias, key=lambda m: m[1]))


def _reescrito(celda: str, palabras: list[str], compactas: list[str]) -> str | None:
    """A cell whose words the layout broke ("PROFESIONALIZACI ÓN"), as the document's text has it unbroken."""
    meta = _compacto(celda)
    formas: dict[str, int] = {}
    for i, primera in enumerate(compactas):
        if not primera or not meta.startswith(primera):
            continue
        junto, j = "", i
        while j < len(compactas) and len(junto) < len(meta):
            junto += compactas[j]
            j += 1
        if junto == meta:
            forma = " ".join(palabras[i:j]).strip(" .,;:()●-“”\"").upper()
            if not re.search(r"(?:^| )[B-DF-HJ-NP-TV-XZ]( |$)|CULARE S|CIONE S|ZACI ÓN|CACIÓ N|CIONA L|ÁNEA S", forma):
                formas[forma] = formas.get(forma, 0) + 1
    return max(formas, key=formas.get) if formas else None


plan_caba_secuencia.ruta = True


# ---------------------------------------------------------------- CABA: Enfermería and Danza

def plan_caba_secuencia_cuatrimestres(ruta: str) -> list[tuple[str, int]]:
    """The plans CABA's private institutes present together (Res. MEDGC/25, e.g. Enfermería 872, Instrumentación
    869, Radiología 876, Laboratorio 884): "Secuencia de implementación", a table per term headed "PRIMER AÑO -
    Primer cuatrimestre", a row per unit numbered through the career, with its type and yearly hours. The numbers
    run from 1 without a gap and each year's hours add up to the plan's own summary of the career ("Primer año
    1072"), or nothing is read."""
    anios = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4}
    materias: list[tuple[str, int]] = []
    horas: dict[int, int] = {}
    with pdfplumber.open(ruta) as pdf:
        texto = "\n".join(p.extract_text() or "" for p in pdf.pages)
        anio = 0
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [_limpio(c) for c in fila]
                    if not any(celdas):
                        continue
                    cabeza = re.match(r"(?i)(primer|segundo|tercer|cuarto) año\s*[-–]", celdas[0])
                    if cabeza:
                        anio = anios[cabeza.group(1).lower()]
                        continue
                    if not anio:
                        continue
                    nombre, resto = celdas[0], celdas[1:]
                    if nombre.isdigit() and len(celdas) > 2:
                        numero, nombre, resto = int(nombre), celdas[1], celdas[2:]
                    elif unidad := re.match(r"(\d{1,2})\.\s*(\D.*)$", nombre):
                        numero, nombre = int(unidad.group(1)), unidad.group(2)
                    else:
                        continue
                    llenas = [c for c in celdas if c]
                    if (numero == len(materias) + 1 and llenas[-1].isdigit() and re.search("[a-záéíóú]|EDI", nombre)
                            and any(re.fullmatch(r"(?:PP|TC|Sem|[MTSL](?: ?[-.,] ?[MTSL])*\.?)", c) for c in resto[:3])):
                        horas[anio] = horas.get(anio, 0) + int(llenas[-1])
                        materias.append((re.sub(r"\*+", "", nombre).strip(" ."), anio))
    resumen: dict[int, int] = {}
    for m in re.finditer(r"(?im)^\s*(?:carga horaria total del )?(primer|segundo|tercer|[123]°) ?año:?\s+(\d\.?\d{3}|\d{3})\b", texto):
        clave = anios.get(m.group(1).lower()) or int(m.group(1)[0])
        resumen[clave] = int(m.group(2).replace(".", ""))
    if len(resumen) != 3 or resumen != horas:
        return []
    return _entero(materias)


def plan_caba_enfermeria_grierson(ruta: str) -> list[tuple[str, int]]:
    """The Escuela Cecilia Grierson's Enfermería (Res. 88/MEDGC/26): "Cuadro Nº 1: Estructura curricular", a
    row per unit with code, year, order, term, name, ... and yearly hours; the codes run without a gap and the
    hours add up to the table's total."""
    materias: list[tuple[str, int]] = []
    suma = 0
    total = None
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    if (len(fila) == 11 and re.fullmatch(r"\d\d", fila[0] or "") and (fila[1] or "") in "123"
                            and int(fila[0]) == len(materias) + 1):
                        materias.append((_limpio(fila[4]), int(fila[1])))
                        suma += int(fila[8])
                    elif materias and total is None and _limpio(fila[0]) == "" and "Total" in (fila[1:2] or [""]):
                        total = int(_limpio(fila[2]))
                    elif materias and total is None and _limpio(fila[0]) == "Total":
                        total = int(_limpio(fila[1]))
            if total:
                break
    return _entero(materias) if total == suma else []


def plan_caba_danza_ramicone(texto: str) -> list[tuple[str, int]]:
    """The ESEA en Danza Nelly Ramicone's plan: "1er AÑO" over a line per unit, its character and regime
    in columns to the right; a long name goes on in the line below."""
    materias: list[tuple[str, int]] = []
    anio = 0
    for linea in texto.splitlines():
        cabeza = re.match(r"\s*(\d)(?:er|do|to)\s+AÑO\s*$", linea)
        if cabeza:
            anio = int(cabeza.group(1))
            continue
        if not anio or not linea.strip() or re.search(r"(?i)ramicone|pag\.|plan de estudio", linea):
            continue
        fila = re.match(r"\s*(\S.*?)\s{2,}(?:Materia|Taller|Seminario)\s+(?:Anual|Cuatri?\.?)\s*$", linea)
        if fila:
            materias.append((fila.group(1), anio))
        elif materias and re.match(r"[a-záéíóú]", linea.strip()) and materias[-1][0].endswith((" la", " de", " y")):
            materias[-1] = (f"{materias[-1][0]} {linea.strip()}", anio)
        else:
            return []
    return _entero(materias)


for _f in (plan_caba_secuencia_cuatrimestres, plan_caba_enfermeria_grierson):
    _f.ruta = True


# ---------------------------------------------------------------- Córdoba: the institutes' own pages on the INFoD

_ORDINAL = {"primer": 1, "primero": 1, "segundo": 2, "tercer": 3, "tercero": 3, "cuarto": 4}
_CABEZA_ANIO = re.compile(r"(?i)^(?:(primero?|segundo|tercero?|cuarto)(?:\s*año)?|([1-4])\s*(?:[º°]|er|do|ro|to)\.?\s*año)"
                          r"\s*(?:[:(–-].*)?$")
_NO_ES_UNIDAD = re.compile(r"(?i)^(?:año|anual(?:es)?|cuatrim\w*\.?|(?:primer|segundo)\s+cuatrimestre|orden|espacio curricular|"
                           r"hs\.?.*|\d+\s*(?:hs\.?)?|[•.\-–]|r[ée]gimen|correlativas?|res\.? ?min.*|resoluci[óo]n.*)\s*:?$")
_FIN = re.compile(r"(?i)^(?:in?s?cripci|incripci|requisitos|para rendir|perfil|escuela suite|clic|powered|profesorado de|"
                  r"tecnicatura\b|descarg|modalidad|duraci[óo]n|estructura curricular)")


def _nombre_de_pagina(texto: str) -> str:
    texto = re.sub(r"\s+", " ", texto).strip(" .*|")
    if texto.isupper():
        texto = " ".join(p.upper() if re.fullmatch(r"(?i)[ivx]{1,4}", p) else
                         p.lower() if i and p.lower() in _MINUSCULAS | {"a", "al"} else p.capitalize()
                         for i, p in enumerate(texto.split()))
    return texto


def plan_cba_pagina(titulo: str, ruta: str) -> list[tuple[str, int]]:
    """An institute's page of a career: the career's title (``titulo``), then a heading per year over a line (or a
    table row) per unit. Headings of terms and the columns of hours are not units; a numbered table has to number
    them from 1 without a gap. Three years, or nothing."""
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(open(ruta, "rb").read(), "html.parser")
    for fuera in soup.find_all(["script", "style", "nav"]):
        fuera.decompose()
    cuerpo = soup.select_one(".entry-content") or soup.body or soup
    for br in cuerpo.find_all("br"):
        br.replace_with("\n")
    for celda in cuerpo.find_all(["td", "th"]):
        for dentro in celda.find_all(["p", "div"]):
            dentro.unwrap()
        celda.insert_after(" | ")
    for bloque in cuerpo.find_all(["p", "li", "div", "tr", "h1", "h2", "h3", "h4", "h5", "h6"]):
        bloque.insert_before("\n")
        bloque.insert_after("\n")
    lineas = [re.sub(r"\s+", " ", l.replace("\xa0", " ")).strip(" |") for l in cuerpo.get_text("").split("\n")]
    lineas = [l for l in lineas if l]
    cabeza = " ".join([soup.title.get_text() if soup.title else ""]
                      + [h.get_text(" ") for h in soup.select(".entry-title, h1")] + lineas)
    inicio = next((i for i, l in enumerate(lineas) if re.search(titulo, l, re.I)), None)
    if inicio is None:
        if not re.search(titulo, cabeza, re.I):
            return []
        inicio = -1
    materias: list[tuple[str, int]] = []
    numeros: list[int] = []
    anio, suelto = 0, None
    for linea in lineas[inicio + 1:]:
        # "Primer" and "Año" on two lines.
        if suelto and re.fullmatch(r"(?i)año\s*:?", linea):
            anio, suelto = suelto, None
            continue
        marca = _CABEZA_ANIO.match(linea)
        if marca:
            nuevo = _ORDINAL.get((marca.group(1) or "").lower()) or int(marca.group(2) or 0)
            if nuevo != anio and nuevo != anio + 1:
                break
            if re.fullmatch(r"(?i)primero?|segundo|tercero?|cuarto", linea):
                suelto = nuevo
            else:
                anio = nuevo
            continue
        if not anio:
            continue
        if _FIN.match(linea):
            if re.match(r"(?i)modalidad|duraci", linea) and not materias:
                continue
            break
        partes = [p.strip() for p in linea.split("|")]
        nombre = partes[0]
        if len(partes) > 1 and nombre.isdigit():
            numeros.append(int(nombre))
            nombre = partes[1]
        if not nombre or _NO_ES_UNIDAD.match(nombre):
            continue
        if len(nombre) > 100:
            break
        materias.append((_nombre_de_pagina(nombre), anio))
    if numeros and numeros != list(range(1, len(materias) + 1)):
        return []
    if {a for _, a in materias} != {1, 2, 3} or any(sum(a == y for _, a in materias) < 3 for y in (1, 2, 3)):
        return []
    return materias


def _pagina(titulo: str):
    lector = functools.partial(plan_cba_pagina, titulo)
    lector.ruta = True
    return lector


plan_cba_pagina_enfermeria = _pagina(r"tecnicatura superior en enfermer[ií]a")
plan_cba_pagina_administracion = _pagina(r"tecnicatura superior en administraci[óo]n\b")
plan_cba_pagina_marketing_digital = _pagina(r"marketing digital")
plan_cba_pagina_maquinarias = _pagina(r"maquinarias y equipos agropecuarios")
plan_cba_pagina_software = _pagina(r"desarrollo de software")
plan_cba_pagina_redes = _pagina(r"redes e infraestructura")
plan_cba_pagina_diseno_espacios = _pagina(r"dise[ñn]o de espacios")
plan_cba_pagina_diseno_grafico = _pagina(r"tecnicatura superior en dise[ñn]o gr[áa]fico")
plan_cba_pagina_diseno_interiores = _pagina(r"tecnicatura superior en dise[ñn]o de interiores")
plan_cba_pagina_alimentos = _pagina(r"tecnicatura superior en tecnolog[ií]a de los alimentos")
