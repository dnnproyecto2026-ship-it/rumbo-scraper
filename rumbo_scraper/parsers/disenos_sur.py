"""Readers of provincial curricular designs, southern and northern provinces (third pass)."""
from __future__ import annotations

import re
import unicodedata

import pdfplumber


def _k(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", (texto or "").lower()) if unicodedata.category(c) != "Mn")


_HORAS = re.compile(r"\(?\s*\d+\s*(?:hs|l[ií]s)\b", re.I)
_ANIO_DE_CAJA = re.compile(r"^\s*([1-5])\s*(?:[º°o]|er|do|ro|to)?\.?\s*ano\s*$")


def _nombre_de_caja(texto: str) -> str:
    lineas = []
    for linea in (texto or "").split("\n"):
        corte = _HORAS.search(linea)
        if corte:
            lineas.append(linea[:corte.start()])
            break
        lineas.append(linea)
    nombre = " ".join(" ".join(lineas).split())
    nombre = re.sub(r"\b(Socio|Psico|Bio) ?-? ?(?=ling|tecnol)", r"\1", nombre)
    nombre = re.sub(r"(?<=[a-záéíóúñ])- (?=[a-záéíóúñ])", "", nombre)
    return nombre.strip(" *.–-(")


def plan_caja_chubut(ruta: str, sueltas: list | None = None) -> list[tuple[str, int]]:
    """Chubut's designs: the "Estructura curricular" page draws one box per unit, in a column under its
    year's heading, the unit's name over its weekly and yearly hours ("3hs (96hs)")."""
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.find_tables():
                columnas: list[tuple[float, float, int]] = []
                cajas = []
                for fila in tabla.rows:
                    celdas = [(c, (pagina.crop(c).extract_text() or "")) for c in fila.cells if c]
                    cabeza = [(c[0], c[2], int(m[1])) for c, t in celdas if (m := _ANIO_DE_CAJA.match(_k(t)))]
                    if len(cabeza) >= 3 and not columnas:
                        columnas = cabeza
                        continue
                    if columnas:
                        cajas += [(c, t) for c, t in celdas if t.strip()]
                if not columnas:
                    continue
                izquierda = min(x0 for x0, _, _ in columnas)
                cajas = [(c, t) for c, t in cajas if (c[0] + c[2]) / 2 > izquierda and not re.search(r"cuat", _k(t))]
                # A box the rulings cut in slices: those without hours go on in the one below.
                enteras = []
                for c, t in [x for x in cajas if _HORAS.search(x[1])]:
                    union = list(c)
                    while True:
                        arriba = [d for d, u in cajas if not _HORAS.search(u) and abs(d[0] - c[0]) < 3
                                  and abs(d[2] - c[2]) < 3 and d[1] < union[1] - 0.5 and d[3] >= union[1] - 3]
                        if not arriba:
                            break
                        union[1] = min(d[1] for d in arriba)
                    enteras.append((c, pagina.crop(tuple(union)).extract_text() if union[1] < c[1] else t))
                if sueltas is not None:
                    sueltas += [(None, t) for c, t in cajas if not _HORAS.search(t)]
                cajas = enteras
                materias: list[tuple[str, int]] = []
                for c, texto in cajas:
                    centro = (c[0] + c[2]) / 2
                    anio = next((a for x0, x1, a in columnas if x0 <= centro < x1), None)
                    nombre = _nombre_de_caja(texto)
                    nombre = re.sub(r"^[a-z] (?=[A-ZÁÉÍÓÚ])", "", nombre)
                    # (An abbreviation the box prints keeps its point.)
                    nombre = re.sub(r"\bHistoriograf$", "Historiograf.", nombre)
                    nombre = nombre.replace("Interdisciplin ario.", "Interdisciplinario")
                    if anio and len(nombre) > 3:
                        materias.append((nombre, anio))
                if len(materias) >= 15:
                    return sorted(materias, key=lambda m: m[1])
    return []


plan_caja_chubut.ruta = True


def _tramos(pagina) -> list[dict]:
    """The page's words as runs of one line: a wide gap starts another run."""
    tramos: list[dict] = []
    for p in sorted(pagina.dedupe_chars().extract_words(), key=lambda p: (round(p["top"]), p["x0"])):
        t = tramos[-1] if tramos else None
        if t and abs(t["top"] - p["top"]) < 2 and 0 <= p["x0"] - t["x1"] < 5:
            t["text"] += " " + p["text"]
            t["x1"] = p["x1"]
        else:
            tramos.append(dict(text=p["text"], x0=p["x0"], x1=p["x1"], top=p["top"], bottom=p["bottom"]))
    return tramos


def plan_caja_chubut_renglones(ruta: str) -> list[tuple[str, int]]:
    """The same page where no ruling closes a unit's box: its name's lines are the ones centred above its
    hours."""
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            tramos = _tramos(pagina)
            cabeza = sorted((t["x0"] + t["x1"]) / 2 for t in tramos if _ANIO_DE_CAJA.match(_k(t["text"])))
            if len(cabeza) != 4:
                continue
            paso = (cabeza[-1] - cabeza[0]) / 3
            materias: list[tuple[str, int]] = []
            for h in [t for t in tramos if re.match(r"\s*\d+\s*hs\s*\(", t["text"])]:
                centro, arriba, nombre = (h["x0"] + h["x1"]) / 2, h, []
                while True:
                    previas = [t for t in tramos if abs((t["x0"] + t["x1"]) / 2 - centro) < 5
                               and 0 < arriba["top"] - t["top"] < 16]
                    if not previas:
                        break
                    arriba = max(previas, key=lambda t: t["top"])
                    if _HORAS.search(arriba["text"]) or re.search(r"cuat|ano$", _k(arriba["text"])):
                        break
                    nombre.insert(0, arriba["text"])
                anio = int((centro - (cabeza[0] - paso / 2)) // paso) + 1
                texto = _nombre_de_caja("\n".join(nombre))
                if 1 <= anio <= 4 and len(texto) > 3:
                    materias.append((texto, anio))
            if len(materias) >= 15:
                return sorted(materias, key=lambda m: m[1])
    return []


plan_caja_chubut_renglones.ruta = True


_MENORES = {"de", "del", "la", "las", "el", "los", "y", "e", "o", "u", "en", "a", "su", "sus", "para", "con", "por", "al"}


def _en_minusculas(nombre: str) -> str:
    """A name printed in capitals, in title case (roman numerals as they are)."""
    if (nombre != nombre.upper() and sum(c.islower() for c in nombre) > 3) or re.fullmatch(r"(?:[A-Z]\.){2,}.*", nombre):
        return nombre
    palabras = []
    for i, p in enumerate(nombre.split()):
        if re.fullmatch(r"\(?(?:I{1,4}|IV|V|VI{0,3}|TIC|ESI|UDI|EDI|FEC|XX|XXI)\)?[:,.]?", p.upper()) and p.upper() != "VI":
            palabras.append(p.upper())
        elif i and p.lower() in _MENORES:
            palabras.append(p.lower())
        else:
            palabras.append(re.sub(r"[^\W\d_]", lambda m: m[0].upper(), p.lower(), count=1))
    return " ".join(palabras)


def plan_fichas_pampa(texto: str) -> list[tuple[str, int]]:
    """La Pampa's designs (2015-2016): the "Caja curricular" is a picture, but each unit has its sheet,
    "Denominación de la Unidad Curricular" over its name, and its "Ubicación en el diseño" gives the year."""
    lineas = texto.replace("\f", "\n").split("\n")
    marcas = [i for i, l in enumerate(lineas) if re.search(r"denominacion de la unidad curricular", _k(l))]
    materias: list[tuple[str, int]] = []
    for n, i in enumerate(marcas):
        fin = marcas[n + 1] if n + 1 < len(marcas) else len(lineas)
        ficha = lineas[i + 1:min(fin, i + 30)]
        nombre, j = [], 0
        for j, l in enumerate(ficha):
            if re.search(r"\bformato\b", _k(l)) and re.search(r"regimen|ubicacion", _k(l)):
                break
            if l.strip():
                nombre.append(l.strip())
        cabeza = " ".join(ficha[j:j + 12])
        anios = re.findall(r"\b([1-5])\s*(?:°|º|er\.?|do\.?|ro\.?|to\.?)\s*año", cabeza, re.I)
        if nombre and len(nombre) <= 4 and anios:
            limpio = re.sub(r"(?<=[A-ZÁÉÍÓÚÑa-z])\d{1,2}\b", "", " ".join(" ".join(nombre).split())).strip(" *")
            materias.append((_en_minusculas(limpio), int(anios[0])))
    return sorted(materias, key=lambda m: m[1])


_ORDEN = {"primer": 1, "primero": 1, "1": 1, "i": 1, "segundo": 2, "2": 2, "ii": 2, "tercer": 3, "tercero": 3,
          "3": 3, "iii": 3, "cuarto": 4, "4": 4, "iv": 4, "quinto": 5, "5": 5}
_ENCABEZADO_ANIO = re.compile(r"^\s*(?:(primero?|segundo|tercero?|cuarto|quinto|[1-5])\s*(?:[°º]|er|do|ro|to)?\.?"
                              r"\s*ano(?:\s+de\s+estudios?)?|ano\s*:?\s*([1-5]|i{1,3}|iv))\s*:?\s*$")
_COLUMNA_UNIDAD = re.compile(r"unidad(?:es)?\s+curricular|^\s*(?:denominacion|asignaturas?|materias?|espacios?"
                             r"\s+curriculares?)\s*$")
_NO_ES_UNIDAD = re.compile(r"^(?:total|sub ?total|carga|horas|hs\b|campo|unidades? curricular|denominacion|"
                           r"formato|regimen|n[°º]|condicion|anual|cuatrimestr)|\bano$")


def _anio_de(texto: str) -> int | None:
    m = _ENCABEZADO_ANIO.match(_k(texto))
    return _ORDEN.get(m[1] or m[2]) if m else None


def plan_tablas_por_anio(ruta: str, quita_numero: bool = True) -> list[tuple[str, int]]:
    """A design whose structure is one ruled table per year: a heading ("Primer año", "2° Año"), on its own
    line or as a row of the table, and the units in the column headed "Unidades curriculares" (or
    "Denominación", "Asignaturas")."""
    materias: list[tuple[str, int]] = []
    anio, columna, cerrado = 0, None, False
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            tablas = pagina.find_tables()
            if not tablas and not materias:
                continue
            renglones = [(t["top"], t["text"]) for t in _renglones(pagina)]
            marcas = [(y, a) for y, texto in renglones if (a := _anio_de(texto))]
            for tabla in tablas:
                datos = tabla.extract()
                for fila, celdas in zip(tabla.rows, datos):
                    y = fila.bbox[1]
                    sobre = [a for top, a in marcas if top <= fila.bbox[3] - 3]
                    de_fila = next((a for c in celdas if c and (a := _anio_de(c.replace("\n", " ")))), None)
                    nuevo = de_fila or (sobre[-1] if sobre else None)
                    if nuevo and nuevo != anio:
                        if nuevo == anio + 1:
                            anio = nuevo
                        elif materias and anio >= 3:
                            cerrado = True
                    if materias and any(celda and re.match(r"\s*(?:contenidos|perfil docente|instituto)", _k(celda)) for celda in celdas):
                        cerrado = True
                    cabeza = next((c for c, celda in zip(fila.cells, celdas)
                                   if c and celda and _COLUMNA_UNIDAD.search(_k(" ".join(celda.split())))
                                   and len(celda) < 45
                                   and not any(x and re.fullmatch(r"\s*\d{1,3}\s*", x) for x in celdas)), None)
                    if cabeza:
                        columna = (cabeza[0], cabeza[2])
                        continue
                    if columna:
                        for c, celda in zip(fila.cells, celdas):
                            palabra = _k(celda or "").strip()
                            if (c and c[2] <= columna[0] + 2 and re.fullmatch(r"primero?|segundo|tercero?|cuarto", palabra)
                                    and _ORDEN[palabra] == anio + 1):
                                anio += 1
                    if cerrado or not anio or not columna or de_fila:
                        continue
                    for c, celda in zip(fila.cells, celdas):
                        if not c or not celda:
                            continue
                        comun = min(c[2], columna[1]) - max(c[0], columna[0])
                        if comun < 0.6 * min(c[2] - c[0], columna[1] - columna[0]):
                            continue
                        nombre = _celda_de_nombre(celda, quita_numero)
                        if len(nombre) > 3 and not _NO_ES_UNIDAD.search(_k(nombre)) and re.search(
                                r"(?i)[a-záéíóú]{3}|E\.[SD]\.I", nombre):
                            if materias and materias[-1][1] == anio and (nombre[0].islower() or re.search(r"\s(?:y|de|la|e|en|Instituciones)$", materias[-1][0])):
                                materias[-1] = (f"{materias[-1][0]} {nombre}", anio)
                            else:
                                materias.append((_en_minusculas(nombre), anio))
            if cerrado:
                break
            if marcas and marcas[-1][1] == anio + 1:
                anio = marcas[-1][1]
    return materias


plan_tablas_por_anio.ruta = True


def _celda_de_nombre(celda: str, quita_numero: bool) -> str:
    celda = re.sub(r"(?<=[a-záéíóúñ])-\n(?=[a-záéíóúñ])", "", celda)
    nombre = " ".join(celda.split())
    if quita_numero:
        nombre = re.sub(r"^\d{1,2}\s*[.\-)–]\s*", "", nombre)
    return nombre.strip(" *.–-")


def _renglones(pagina) -> list[dict]:
    lineas: list[dict] = []
    for t in _tramos(pagina):
        if lineas and abs(lineas[-1]["top"] - t["top"]) < 3:
            lineas[-1]["text"] += " " + t["text"]
        else:
            lineas.append(dict(top=t["top"], text=t["text"]))
    return lineas


def plan_fichas_rioja(texto: str) -> list[tuple[str, int]]:
    """La Rioja's designs (2014): one sheet per unit, "Unidad curricular: <name>" and further down its
    "Ubicación en el diseño curricular" (or "en plan de estudios") with the year."""
    lineas = texto.replace("\f", "\n").split("\n")
    marcas = [i for i, l in enumerate(lineas) if re.match(r"\s*(?:UNIDAD\s+CURRICULAR\b|Unidad [Cc]urricular\s*:)", l)]
    materias: list[tuple[str, int]] = []
    for n, i in enumerate(marcas):
        fin = marcas[n + 1] if n + 1 < len(marcas) else len(lineas)
        nombre = [re.sub(r"(?i)^\s*unidad\s+curricular\s*:?", "", lineas[i])]
        for l in lineas[i + 1:i + 5]:
            if not l.strip() or re.match(r"\s*(formato|regimen|ubicacion|campo|carga)", _k(l)):
                break
            nombre.append(l)
        if re.search(r"\b(?:de|los|las|y)\s*$", nombre[-1]):
            nombre.append(next((l for l in lineas[i + len(nombre):i + 8] if l.strip()), ""))
        anio = None
        for j in range(i + 1, min(fin, i + 30)):
            if re.match(r"\s*ubicacion en (?:el )?(?:diseno|plan)", _k(lineas[j])):
                cola = _k(" ".join(lineas[j:j + 3]).split(":", 1)[-1])
                m = re.search(r"\b(primer|segundo|tercer|cuarto|[1-4])\s*(?:°|º|er|do|ro|to)?\.?\s*ano", cola)
                anio = _ORDEN[m[1]] if m else None
                break
        limpio = " ".join(" ".join(nombre).split())
        limpio = re.sub(r"\s+\d{1,3}(?=\s+[a-záéíóú])|\s+\d{1,3}$", "", limpio)
        limpio = re.sub(r"^(?:Taller|Seminario|Materia)\s*:\s*", "", limpio).strip(" .")
        if anio and len(limpio) > 3:
            materias.append((limpio[0].upper() + limpio[1:], anio))
    return sorted(materias, key=lambda m: m[1])


def plan_campos_rioja(ruta: str) -> list[tuple[str, int]]:
    """La Rioja's designs: one load table per field of formation ("Año | Unidad curricular | ..."), its units
    numbered and the year in the cell that opens each year's rows."""
    materias: list[list] = []
    anio, columna = 0, None
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages[:40]:
            for tabla in pagina.find_tables():
                datos = tabla.extract()
                if any(tabla.bbox[1] >= o[1] - 1 and tabla.bbox[3] <= o[3] + 1 and tabla.bbox[0] >= o[0] - 1
                       and tabla.bbox[2] <= o[2] + 1 for o in (t.bbox for t in pagina.find_tables())
                       if o != tabla.bbox):
                    continue
                if not any(t and re.match(r"(?:\d{1,2}\s*\.\s*[^\W\d]|unidad(es)? curricular)", _k(" ".join(t.split())))
                           for f in datos for t in f):
                    continue
                for fila, celdas in zip(tabla.rows, datos):
                    pares = [(c, t) for c, t in zip(fila.cells, celdas) if c and t and t.strip()]
                    cabeza = next((c for c, t in pares if re.fullmatch(r"unidad(es)? curricular(es)?",
                                                                       _k(" ".join(t.split())))), None)
                    if cabeza:
                        columna, anio = (cabeza[0], cabeza[2]), 0
                        continue
                    if not columna:
                        continue
                    for c, t in pares:
                        m = re.fullmatch(r"([1-5])\s*[º°]", " ".join(t.split()))
                        if m and c[2] <= columna[0] + 8:
                            anio = int(m[1])
                    propias = [t for c, t in pares if min(c[2], columna[1]) - max(c[0], columna[0]) > 0.8 * (c[2] - c[0])]
                    if not propias or not anio:
                        continue
                    texto = " ".join(propias[0].split())
                    numerada = re.match(r"\d{1,2}\s*\.\s*(.+)", texto)
                    if numerada:
                        materias.append([numerada[1], anio])
                    elif len(pares) == 1 and materias and not re.match(r"(?i)total", texto):
                        materias[-1][0] += " " + texto
    salida = []
    for nombre, anio in materias:
        nombre = re.sub(r"^Taller\s*:\s*", "", nombre).strip(" .")
        practica = re.match(r"Pr[aá]ctica (IV|I{1,3})\b", nombre)
        if practica:
            anio = _ORDEN[practica[1].lower()]
        nombre = re.sub(r"( evaluación de los aprendizajes)\1$", r"\1", nombre)
        nombre = re.sub(r"coordinación de grupos de$", "coordinación de grupos de aprendizaje", nombre)
        if nombre != "E. D. I":
            salida.append((nombre, anio))
    return sorted(salida, key=lambda m: m[1])


plan_campos_rioja.ruta = True


def plan_grilla_villa_mercedes(ruta: str) -> list[tuple[str, int]]:
    """The IFDC Villa Mercedes' one-page plans: a grid with a column per term, the year in the first cell
    of its rows, a unit per cell (a yearly one across both terms)."""
    materias: list[tuple[str, int]] = []
    anio, borde = 0, None
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.find_tables():
                for fila, celdas in zip(tabla.rows, tabla.extract()):
                    for c, t in zip(fila.cells, celdas):
                        if not c or not t:
                            continue
                        m = re.fullmatch(r"(primer|segundo|tercer|cuarto) ano", _k(" ".join(t.split())))
                        if m:
                            anio, borde = _ORDEN[m[1]], c[2]
                        elif anio and c[0] >= borde - 2:
                            lineas = [l.strip() for l in t.split("\n") if l.strip()]
                            juntas: list[str] = []
                            for l in lineas:
                                if juntas and (juntas[-1].endswith(":") or re.search(
                                        r"(?i)\b(?:de|del|la|las|los|y|o|en|para|el)$", juntas[-1])
                                        or re.match(r"(?i)(?:de|del|y) ", l) or juntas[-1].count("(") > juntas[-1].count(")") or juntas[-1].upper().endswith("DISEÑO DE PROPUESTAS")):
                                    juntas[-1] += " " + l
                                else:
                                    juntas.append(l)
                            for nombre in juntas:
                                if len(nombre) > 3 and not re.search(r"(?i)cuatrimestre", nombre):
                                    materias.append((_en_minusculas(nombre.upper()), anio))
    return sorted(materias, key=lambda m: m[1])


plan_grilla_villa_mercedes.ruta = True


_TITULO_DE_ANIO = re.compile(r"^\s*(primer|segundo|tercer|cuarto)\s+ano\s*$")


def plan_fichas_san_juan(texto: str) -> list[tuple[str, int]]:
    """San Juan's design of Educación Física (2020): unit sheets ("Denominación: <name>") under each field's
    year headings."""
    lineas = texto.replace("\f", "\n").split("\n")
    anio, materias = 0, []
    for i, l in enumerate(lineas):
        if m := _TITULO_DE_ANIO.match(_k(l)):
            anio = _ORDEN[m[1]]
        elif anio and (m := re.match(r"\s*Denominación\s*:\s*(.+)", l)):
            nombre = [m[1]]
            for s in lineas[i + 1:i + 4]:
                if not s.strip() or re.match(r"\s*(formato|despliegue|carga)", _k(s)):
                    break
                nombre.append(s)
            materias.append((" ".join(" ".join(nombre).split()).strip(" ."), anio))
    return sorted(materias, key=lambda m: m[1])


def plan_lista_san_juan(texto: str) -> list[tuple[str, int]]:
    """San Juan's one-page plans: "Primer año" over a numbered list of units, and so on."""
    anio, materias = 0, []
    for l in texto.replace("\f", "\n").split("\n"):
        if m := _TITULO_DE_ANIO.match(_k(l)):
            anio = _ORDEN[m[1]]
        elif anio and (m := re.match(r"\s*\d{1,2}\.\s+(.+?)\s*$", l)):
            materias.append((" ".join(m[1].split()), anio))
    return materias


_ORDINAL_RN = re.compile(r"\b(primer|segundo|tercer|cuarto)\s*ano\b")


def plan_indice_rio_negro(texto: str) -> list[tuple[str, int]]:
    """Río Negro's designs (2015-2017): the table of contents numbers every unit under its field and year
    ("6.3.2.4 Geografía Argentina"; practice, "6.4.2 Práctica Docente II SEGUNDO AÑO"). A number the contents
    lack is taken from its heading in the body."""
    lineas = texto.replace("\f", "\n").split("\n")
    unidades: dict[tuple, tuple[str, int]] = {}
    for indice in (True, False):
        anios: dict[str, int] = {}
        for i, l in enumerate(lineas):
            con_pagina = bool(re.search(r"P[áa]g\.\s*\d", l))
            if m := re.search(r"\b6\.\s?([2-5])\.\s?(\d)\.?\s+(?:PRIMER|SEGUNDO|TERCER|CUARTO)\s*AÑO", l):
                anios[m[1]] = _ORDEN[_ORDINAL_RN.search(_k(l))[1]]
                continue
            if m := re.search(r"(?<![\d.])6\.([2-5])\.(\d)\.(\d{1,2})\.?\s+(\S.*)$", l):
                if indice != con_pagina and indice:
                    nombre = [m[4]]
                    for s in lineas[i + 1:i + 3]:
                        if re.search(r"^\s*6\.", s) or not s.strip():
                            break
                        nombre.append(s.strip())
                        if re.search(r"P[áa]g\.\s*\d", s):
                            break
                    if not re.search(r"P[áa]g\.\s*\d", " ".join(nombre)):
                        continue
                    texto_n = " ".join(nombre)
                else:
                    texto_n = m[4]
                if m[1] in anios:
                    clave = (m[1], int(m[2]), int(m[3]))
                    limpio = " ".join(re.sub(r"P[áa]g\.?\s*\d+.*$", "", texto_n).split()).strip(" .:")
                    limpio = re.sub(r"\bll$", "II", limpio)
                    unidades.setdefault(clave, (limpio, anios[m[1]]))
            elif (m := re.search(r"(?<![\d.])6\.4\.([1-4])\.?\s+(?:Unidad Curricular:\s*)?(\S.*?)\.?\s*"
                                 r"(?:PRIMER|SEGUNDO|TERCER|CUARTO)\s*AÑO", l)) or (
                    m := re.search(r"(?<![\d.])6\.4\.([1-4])\.?\s+(Taller.*?IV.*?)\s*(?:P[áa]g|$)", l)):
                unidades.setdefault(("4", int(m[1]), 0), (m[2].strip(" .:"), int(m[1])))
    return sorted(unidades.values(), key=lambda m: m[1])


def plan_hoja_rio_negro(texto: str) -> list[tuple[str, int]]:
    """Río Negro's one-page plans: "PRIMER AÑO  1º CUAT. ..." over rows "N - Unit   x"."""
    anio, materias = 0, []
    for l in texto.replace("\f", "\n").split("\n"):
        if m := re.match(r"\s*(primer|segundo|tercer|cuarto)\s+ano\b", _k(l)):
            anio = _ORDEN[m[1]]
        elif anio and (m := re.match(r"\s*\d{1,2}\s*[-–]\s*(.+?)\s+x(?:\s+x)*\s*$", l)):
            materias.append((" ".join(m[1].split()), anio))
    return materias


_CURSADO = r"(?:Anual|[12](?:er|do)\.?\s*Cuatrimestre)"


def plan_horas_neuquen(texto: str) -> list[tuple[str, int]]:
    """Neuquén's plans (Plan N° 640 and its like): under each year, "Espacio curricular | horas | cursado";
    a long name wraps around the line that carries its figures."""
    anio, materias, pendientes, abierto = 0, [], [], False
    for l in texto.replace("\f", "\n").split("\n"):
        if m := re.match(r"\s*(primer|segundo|tercer|cuarto)\s+ano\s*$", _k(l)):
            anio, pendientes, abierto = _ORDEN[m[1]], [], False
            continue
        if re.search(r"total", _k(l)):
            pendientes, abierto = [], False
            if "carrera" in _k(l):
                anio = 0
            continue
        if not anio or not l.strip() or re.match(r"\s*(horas|espacio curricular|curriculares|semanales)\b.*"
                                                 r"(horas|cursado|curriculares|semanales)?\s*$", _k(l)) \
                and not re.search(r"\d", l):
            continue
        if re.fullmatch(rf"\s*\d{{1,2}}(?:\s+{_CURSADO})?\s*", l):
            materias.append((" ".join(pendientes), anio))
            pendientes, abierto = [], True
        elif m := re.match(rf"\s*(\S.*?)\s{{2,}}\d{{1,2}}\s+{_CURSADO}\s*$", l):
            materias.append((" ".join(pendientes + [m[1]]), anio))
            # (A row cut in mid-phrase goes on in the next line.)
            pendientes, abierto = [], bool(re.search(r"(?:\s(?:y|e|en|de|Lenguaje)|,)$", m[1]))
        else:
            trozo = re.sub(rf"\s{{2,}}{_CURSADO}\s*$", "", l).strip()
            if abierto:
                materias[-1] = (f"{materias[-1][0]} {trozo}", anio)
                abierto = False
            else:
                pendientes.append(trozo)
    return [(" ".join(n.split()).strip(" ."), a) for n, a in materias if len(n.strip()) > 3]


def plan_numeradas_neuquen(texto: str) -> list[tuple[str, int]]:
    """Neuquén's "Estructura curricular por campo de formación": rows numbered 01..N under each year, the
    field, format and term in columns; a long name wraps around its figures."""
    anio, materias = 0, []
    for l in texto.replace("\f", "\n").split("\n"):
        if m := re.match(r"\s*(primer|segundo|tercer|cuarto)\s+ano\s*$", _k(l)):
            anio = _ORDEN[m[1]]
            continue
        if not anio:
            continue
        resto = re.sub(r"\s(?:FG|FE|FPP)\s+[A-Z]\s+[AC]\b\s*$", "", " " + l).strip()
        if m := re.match(r"(\d{2})\b\s*(.*)$", resto):
            if int(m[1]) != len(materias) + 1:
                break
            materias.append([m[2], anio])
        elif resto and materias and materias[-1][1] == anio and re.match(r"\s{2,12}\S", l):
            materias[-1][0] += " " + resto
    return [(" ".join(n.split()).strip(" ."), a) for n, a in materias]


def plan_quimica_chaco(texto: str) -> list[tuple[str, int]]:
    """Chaco's design of Química: the unit sheets ``plan_fichas_chaco`` reads, whose names are in capitals."""
    from rumbo_scraper.parsers.disenos_litoral import plan_fichas_chaco

    return [(_en_minusculas(nombre), anio) for nombre, anio in plan_fichas_chaco(texto)]


def plan_academico_santa_cruz(texto: str) -> list[tuple[str, int]]:
    """Santa Cruz's "Plan académico" (2015): numbered units in capitals under each year, beside their
    correlatives; a parenthesis on the next line tells apart two units of the same name."""
    anio, materias = 0, []
    for l in texto.replace("\f", "\n").split("\n"):
        if m := re.match(r"\s*(primer|segundo|tercer|cuarto)\s+ano\s*$", _k(l)):
            anio = _ORDEN[m[1]]
        elif anio and (m := re.match(r"\s{0,4}(\d{1,2})\s+(\S.*?)(?:\s{3,}.*)?$", l)) and int(m[1]) == len(materias) + 1:
            materias.append([m[2], anio])
        elif materias and re.match(r"\s{3,12}\(.+\)", l):
            materias[-1].append(re.match(r"\s+(\(.+?\))", l)[1])
    return [(" ".join([_en_minusculas(" ".join(n.split()))] + resto), a) for n, a, *resto in materias]


def plan_fichas_santiago(texto: str) -> list[tuple[str, int]]:
    """Santiago del Estero's designs (2014-2017): a sheet per unit, "Unidad Curricular:" over its name and
    format ("-Materia-"), then its "Ubicación en el plan de estudios: 1º Año"."""
    lineas = texto.replace("\f", "\n").split("\n")
    marcas = [i for i, l in enumerate(lineas) if re.match(r"\s*Unidad Curricular\s*(?::|$)", l)]
    materias: list[tuple[str, int]] = []
    for n, i in enumerate(marcas):
        fin = marcas[n + 1] if n + 1 < len(marcas) else len(lineas)
        nombre = [re.sub(r"^\s*Unidad Curricular\s*:?", "", lineas[i])]
        anio = None
        for j in range(i + 1, min(fin, i + 14)):
            if m := re.match(r"\s*ubicacion\b.*?:\s*([1-5])\s*[°º]?\s*(?:er\.?|do\.?)?\s*ano", _k(lineas[j])):
                anio = int(m[1])
                break
            if re.match(r"\s*(formato|campo|carga|regimen|ubicacion)", _k(lineas[j])):
                continue
            nombre.append(lineas[j])
        limpio = " ".join(" ".join(nombre).split())
        limpio = re.sub(r"\s+[-–]\s*(?:Materia|Taller|Seminario|Práctica(?! )|M[oó]dulo|Asignatura)\b.*$", "", limpio,
                        flags=re.I)
        limpio = re.sub(r"\s*\((?:Materia|Taller|Seminario|Asignatura)\)\s*$", "", limpio, flags=re.I).strip(" .-–:")
        if anio and 3 < len(limpio) < 160:
            materias.append((_en_minusculas(limpio), anio))
    return sorted(materias, key=lambda m: m[1])


def plan_codigos_salta(texto: str) -> list[tuple[str, int]]:
    """Salta's plans of 2024-2025: a sheet per unit, "Código: 2.03" (its year, then its number) over
    "Espacio curricular: <name>"."""
    lineas = re.sub(r"(?<=\b[1-4])J(?=\d\b)", ".1", texto).replace("\f", "\n").split("\n")
    unidades: dict[tuple[int, int], str] = {}
    for i, l in enumerate(lineas):
        m = re.match(r"\s*C[óo6]digo[,.]?\s*:?\s*([1-4])\s*[.,]\s*(\d{1,2})", l)
        if not m:
            continue
        for j in range(i + 1, min(i + 8, len(lineas))):
            if n := re.match(r"\s*(?:Espaci[oó]|Unidad)\s+curricular\s*:\s*(.+)", lineas[j], re.I):
                nombre = [n[1]]
                for s in lineas[j + 1:j + 3]:
                    # (A name goes on only in a line that starts in lower case; anything else is the sheet or a stamp.)
                    if not re.match(r"\s*[a-záéíóúñ(]", s):
                        break
                    nombre.append(s)
                unidades.setdefault((int(m[1]), int(m[2])), " ".join(" ".join(nombre).split()).strip(" ."))
                break
    # The numbering runs through the plan (or starts again each year): a number skipped is a sheet not read.
    numeros = sorted(n for _, n in unidades)
    if numeros != list(range(1, len(numeros) + 1)):
        return []
    return [(nombre, anio) for (anio, _), nombre in sorted(unidades.items())]


# Neuquén, Profesorado de Educación Física: the province's Plan N° 688 as the private IFES (Neuquén and Zapala) lists it
# on its own career page, by year; its five EDI are each institute's own and stay out.
def _plan_ifes_educacion_fisica():
    from rumbo_scraper.parsers.disenos_santa_fe import _transcripto_de_pagina

    lector = _transcripto_de_pagina([
        "Psicología Educacional;Didáctica General;Lectura y Escritura de Textos Académicos;Biomotricidad I;"
        "Prácticas de Movimiento Expresivo;Prácticas Atléticas;Prácticas Lúdicas;Prácticas Deportivas I;Práctica Docente I",
        "Pedagogía;Historia Social Argentina y Latinoamericana;Tecnologías y Alfabetizaciones;Biomotricidad II;"
        "Prácticas Gimnásticas I;Prácticas Acuáticas y su Enseñanza;Prácticas Deportivas II;"
        "Didáctica de la Educación Física;Práctica Docente II;Sujetos de la Educación I;Sujetos de la Educación II",
        "Filosofía y Educación;Sociología y Educación;Prácticas Gimnásticas II;Prácticas de Ambientes Naturales;"
        "Prácticas Deportivas III;Educación Física y Discapacidad;Didáctica de la Educación Física II;"
        "Práctica y Residencia I;Historia de la Educación Física",
        "E.S.I. y Género;Investigación de la Educación Física;Juegos y Deportes Regionales;Prácticas Deportivas IV;"
        "Práctica y Residencia II;Cultura y Educación",
    ])
    lector.__name__ = "plan_ifes_educacion_fisica"
    return lector


plan_ifes_educacion_fisica = _plan_ifes_educacion_fisica()
