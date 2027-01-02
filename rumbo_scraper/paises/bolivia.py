"""Bolivia: the Ministry of Education's "Guía de Universidades del Estado Plurinacional de Bolivia 2016" (DGESU). Tables by
university: public ones list unit, career, degree, duration and year; private ones list career, degree, duration and the
resolution. The edition is from 2016, so what it gives is the offer of that year, kept apart in `observaciones`."""
import re
import unicodedata

NIVEL_POR_GRADO = {"LICENCIATURA": "grado", "TECNICO SUPERIOR": "tecnicatura", "TECNICO MEDIO": "tecnicatura",
                   "TECNICO UNIVERSITARIO SUPERIOR": "tecnicatura", "MAESTRIA": "maestria", "DOCTORADO": "doctorado",
                   "ESPECIALIDAD": "especializacion", "DIPLOMADO": "diplomado"}
MODALIDADES = {"PRESENCIAL": "Presencial", "SEMIPRESENCIAL": "Semipresencial", "SEMI PRESENCIAL": "Semipresencial",
               "VIRTUAL": "Virtual", "A DISTANCIA": "A distancia", "DISTANCIA": "A distancia"}
CORTE_DEL_NOMBRE = re.compile(r"\s+(?:D\.\s?SPR|D\.LEY|D\. LEY|RESOLUCI[OÓ]N|FECHA DE|DECRETO|LEY\b|SEDE CENTRAL|R\.S\.|R\.M\.|D\.S\.).*$", re.I)


def _sin_acentos(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.upper()) if unicodedata.category(c) != "Mn")


def _limpio(t) -> str:
    return " ".join((t or "").replace("\n", " ").split())


def anios_de(duracion: str):
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s*(A[NÑ]OS?|SEM\.?|SEMESTRES?|MESES|M\.)", _sin_acentos(_limpio(duracion)).replace("Ñ", "N"))
    if not m:
        return ""
    n = float(m.group(1).replace(",", "."))
    unidad = m.group(2)
    return round(n / (1 if unidad.startswith("AN") else 2 if unidad.startswith("SEM") else 12), 2)


def duracion_creible(anios, nivel: str):
    """"" for the guide's evident misprints: a postgraduate programme of over 8 years ("113 MESES"), a master's under half a year ("3 MESES")."""
    if anios and (nivel in ("maestria", "doctorado", "especializacion") and anios > 8 or nivel == "maestria" and anios < 0.5):
        return ""
    return anios


def cabecera_en(lineas: list[str], i: int):
    """The name and campus of the university whose heading starts at line i ("UNIVERSIDAD NUR – SUBSEDE LA PAZ" over its
    resolution, seat or address), or None when that line is not one."""
    l = lineas[i]
    if not (re.match(r"UNIVERSIDAD\b|ESCUELA MILITAR DE INGENIER", l, re.I)
            and not re.search(r"P[UÚ]BLICAS|PRIVADAS|R[EÉ]GIMEN|^UNIVERSIDADES\b|\.{4,}", l, re.I)):
        return None
    resto = " ".join(lineas[i:i + 5])
    if not re.search(r"SEDE CENTRAL|D\.\s?SPR|RESOLUCI[OÓ]N DE APERTURA|FECHA DE CREACI|DECRETO|D\. LEY|AUTORIZACI|DIRECCI[OÓ]N:", resto, re.I):
        return None
    nombre = l
    for sigue in lineas[i + 1:i + 4]:
        if ":" in sigue or re.match(r"(RESOLUCI|D\.\s?SPR|D\. ?LEY|SEDE CENTRAL|DIRECCI|FECHA|TEL[EÉ]F|CARRERA|UNIDAD|CORREO|DECRETO|MINISTERIO)", sigue, re.I):
            break
        if sigue.isupper() or sigue.startswith("("):
            nombre += " " + sigue
        else:
            break
    nombre = CORTE_DEL_NOMBRE.sub("", nombre).strip(" *")
    sede = ""
    if re.search(r"[–-]?\s*SUBSEDE", nombre, re.I):
        nombre, sede = re.split(r"\s*[–-]?\s*SUBSEDE\s*", nombre, maxsplit=1, flags=re.I)
    return nombre.strip(" *"), sede.strip(" *").title()


def _universidad(lineas: list[str]):
    """The name and the site heading of the university a page opens, or None when it continues the previous one."""
    for i in range(min(8, len(lineas))):
        hallada = cabecera_en(lineas, i)
        if hallada:
            return hallada
    return None


# The guide marks some careers with signs or numbers ("DERECHO *", "ECONOMÍA (2)", "5 AÑOS (5)", "INGENIERÍA AGROPECUARIA4")
# that a note under the table explains: "* Programa actualmente no vigente", "(5): 5 años + 1 semestre turno vespertino".
MARCA_AL_FINAL = re.compile(r"(?:\s*,?\s*(?:\(\*+\)|\(\d{1,2}\)|\*+|\^)|(?<=[A-ZÁÉÍÓÚÑa-záéíóúñ])\d)\s*,?\s*$")
NOTA_AL_PIE = re.compile(r"^(\(\*+\)|\*{1,4}|\(\d{1,2}\)|\d{1,2}|\^)\s*[:.-]?\s+(.*[a-záéíóúñ].*)$")
CERRADA = re.compile(r"no vigente|etapa de cierre|proceso de cierre|finaliza en la gesti|suspensi[oó]n definitiva|no ofertad|"
                     r"no aperturad|no aperturas", re.I)
# Notes that list renames or name one career ("Cambio de nombre: • Lic. en Auditoría ... por Contaduría Pública") say nothing
# about the other rows that carry the same sign.
NOTA_DE_OTRA = re.compile(r"cambi[oó] de nombre|•|se aclara que", re.I)
# A unit column holds either a faculty ("FACULTAD DE MEDICINA", "CIENCIAS PURAS") or the town where the careers are taught.
NO_ES_LUGAR = re.compile(r"^(FACULTAD|[ÁA]REA|CIENCIAS|CS\.|CARRERA|CENTRO|ESCUELA|INSTITUTO|DIRECCI|POSGRADO|POSTGRADO|UNIVERSIDAD|"
                         r"INGENIER|MEDICINA|ODONTOLOG|ENFERMER|SALUD|SOCIALES|HUMANIDADES|TECNOLOG|POLIT[EÉ]CNICA|DERECHO|EDUCACI|"
                         r"INFORM[AÁ]TICA|ADMINISTRACI|AGRONOM|ARQUITECTURA|ARTES|AUDITOR|INTEGRAL|EJ[EÉ]RCITO|ARMADA|FUERZA|EN LOS|IPI\b|"
                         r"ABIERTO|CHIQUITANA|SEDE CENTRAL|SEDE VILLA|UNIDAD ACAD[EÉ]MICA DE)", re.I)
REGION_CON_LUGAR = re.compile(r"^(ANDINA|CONO SUR|VALLES|TR[OÓ]PICO)\s*\((.+)\)$", re.I)


def sin_marcas(texto: str):
    """The text without the trailing note signs, and the signs ("*", "**", "(2)", "4") it had."""
    marcas = []
    texto = _limpio(texto)
    if re.fullmatch(r"[\s,*^]+", texto):
        return "", [s for s in re.findall(r"\*+|\^", texto)]
    while True:
        m = MARCA_AL_FINAL.search(texto)
        if not m or m.start() == 0:
            break
        marcas += [s.strip("()") if re.fullmatch(r"\(\d+\)", s) else s for s in re.findall(r"\(\*+\)|\(\d+\)|\*+|\^|\d", m.group(0))]
        texto = texto[:m.start()].rstrip(" ,")
    return texto, [s.strip("()") if s.startswith("(*") else s for s in reversed(marcas)]


def notas_al_pie(lineas: list[str]) -> dict:
    """The notes under a page's tables, by their sign: {"*": "Programa actualmente no vigente", "5": "5 años + 1 semestre ..."}."""
    notas, actual = {}, None
    for l in lineas:
        m = NOTA_AL_PIE.match(l)
        if m:
            # "(**)" under a table means the "**" after a career; a sign already explained on the page keeps its first note.
            actual = m.group(1).strip("()")
            if actual in notas:
                actual = None
                continue
            notas[actual] = m.group(2).strip()
        elif actual and not notas[actual].endswith(".") and re.search(r"[a-záéíóúñ]", l) and not re.match(r"(MINISTERIO|GU[IÍ]A|UNIVERSIDADES)\b", l):
            notas[actual] += " " + l
        else:
            actual = None
    return {k: v for k, v in notas.items() if len(v) >= 15 and not NOTA_DE_OTRA.search(v)}


def lugar_de_unidad(unidad: str) -> str:
    """The town of a unit cell ("HUANUNI", "BATALLAS (LA PAZ)", "CRU-NA SEDE UNIVERSITARIA LOCAL IXIAMAS"), or "" for a faculty."""
    u = sin_marcas(unidad)[0]
    m = re.search(r"(?:SEDE UNIVERSITARIA LOCAL|CENTRO REGIONAL)\s+(.+)$", u, re.I)
    if m:
        u = m.group(1)
    elif re.match(r"UNIDAD ACAD[EÉ]MICA\s+(?!DE\b)", u, re.I):
        u = re.sub(r"^UNIDAD ACAD[EÉ]MICA\s+", "", u, flags=re.I)
    m = REGION_CON_LUGAR.match(u)
    if m:
        u = m.group(2)
    elif NO_ES_LUGAR.match(u):
        return ""
    u = re.sub(r"\s*\(.*?\)\s*", " ", u).strip()
    partes = [p for p in re.split(r"\s*[–-]\s+|\s+[–-]\s*|\s*/\s*", u) if p and not re.fullmatch(r"(?i)e?pc|mpd", p.strip())]
    return "; ".join(_titulo(p.strip()) for p in partes)


def anios_de_nota(nota: str):
    """The years a duration note adds up ("5 años + 12 meses de internado rotatorio + 3 meses de servicio rural"), or ""."""
    if not re.match(r"\d", nota) or "+" not in nota or re.search(r"turno", nota, re.I):
        return ""
    total = 0.0
    for n, unidad in re.findall(r"(\d+)\s*(años?|meses|semestres?)", nota, re.I):
        total += int(n) / (1 if unidad.lower().startswith("a") else 12 if unidad.lower().startswith("m") else 2)
    return round(total, 2) if total else ""


MENORES = {"de", "del", "la", "las", "los", "el", "y", "e", "en", "para", "por", "a"}


def _mayuscula_inicial(w: str) -> str:
    for i, c in enumerate(w):
        if c.isalpha():
            return w[:i] + c.upper() + w[i + 1:]
    return w


def _titulo(texto: str) -> str:
    return " ".join(w if (w in MENORES and i) else _mayuscula_inicial(w) for i, w in enumerate(texto.lower().split()))


def leer_programas(ruta: str) -> list[dict]:
    import pdfplumber
    salida: dict[tuple, dict] = {}
    universidad, sede_base, gestion, columnas = "", "", "", None
    notas_por_pagina: dict[int, tuple[str, dict]] = {}
    with pdfplumber.open(ruta) as pdf:
        for n_pagina, pagina in enumerate(pdf.pages):
            texto = pagina.extract_text() or ""
            lineas = [l.strip() for l in texto.split("\n") if l.strip()]
            pie = " ".join(lineas[-2:]).upper()
            if "PRIVADAS" in pie and "ADSCRITAS" not in pie:
                gestion = "Privada"
            elif "ADSCRITAS" in pie:
                gestion = "Privada adscrita al CEUB"
            elif "PÚBLICAS AUTÓNOMAS" in pie or "PUBLICAS AUTONOMAS" in pie:
                gestion = "Pública autónoma"
            elif "RÉGIMEN ESPECIAL" in pie or "REGIMEN ESPECIAL" in pie:
                gestion = "Régimen especial"
            elif "INDÍGENAS" in pie or "INDIGENAS" in pie:
                gestion = "Pública indígena"
            # A university can start halfway down a page: each table belongs to the last heading above it.
            renglones = pagina.extract_text_lines()
            textos = [r["text"].strip() for r in renglones]
            cabeceras = [(renglones[i]["top"], c) for i in range(len(textos)) for c in [cabecera_en(textos, i)] if c]
            if not universidad and not cabeceras:
                continue
            for tabla_hallada in sorted(pagina.find_tables(), key=lambda x: x.bbox[1]):
                arriba = [c for top, c in cabeceras if top < tabla_hallada.bbox[1]]
                if arriba:
                    universidad, sede_base = arriba[-1]
                if not universidad:
                    continue
                tabla = tabla_hallada.extract()
                unidad = ""
                for fila in tabla:
                    celdas = [_limpio(c) for c in fila]
                    clave = [_sin_acentos(c) for c in celdas]
                    if any(re.search(r"\bGRADO\b", c) for c in clave) and any(re.search(r"CARRERA|PROGRAMA|ESPECIALIDAD", c) for c in clave):
                        columnas = {"carrera": next(i for i, c in enumerate(clave) if re.search(r"CARRERA|PROGRAMA|ESPECIALIDAD", c)),
                                    "grado": next(i for i, c in enumerate(clave) if re.fullmatch(r"GRADO.*", c) or c.startswith("GRADO")),
                                    "duracion": next((i for i, c in enumerate(clave) if "DURACI" in c), None),
                                    "modalidad": next((i for i, c in enumerate(clave) if "MODALIDAD" in c), None),
                                    "unidad": 0 if re.search(r"UNIDAD|SEDE|FACULTAD", clave[0]) else None}
                        unidad = ""
                        continue
                    if not columnas or len(celdas) <= max(columnas["carrera"], columnas["grado"]):
                        continue
                    if columnas["unidad"] is not None and celdas[columnas["unidad"]]:
                        unidad = celdas[columnas["unidad"]]
                    nombre, marcas = sin_marcas(celdas[columnas["carrera"]])
                    grado = _sin_acentos(celdas[columnas["grado"]])
                    nivel = NIVEL_POR_GRADO.get(grado)
                    # "FACULTAD NACIONAL DE INGENIERÍA (1)": a faculty that only teaches the first subjects in a town, not a career.
                    if not nombre or not nivel or nombre.upper() == "CARRERA" or re.match(r"FACULTAD\b", nombre, re.I):
                        continue
                    nombre = nombre.replace(" (PROGRAMA)", "")
                    duracion = celdas[columnas["duracion"]] if columnas["duracion"] is not None and columnas["duracion"] < len(celdas) else ""
                    duracion, marcas_duracion = sin_marcas(duracion)
                    # The postgraduate tables say how each programme is taught; "-" is the guide saying nothing.
                    modalidad = MODALIDADES.get(_sin_acentos(celdas[columnas["modalidad"]])) \
                        if columnas.get("modalidad") is not None and columnas["modalidad"] < len(celdas) else None
                    k = (universidad, _sin_acentos(nombre), nivel)
                    f = salida.setdefault(k, {"pais": "BOL", "codigo_universidad": re.sub(r"[^a-z0-9]+", "-", _sin_acentos(universidad).lower()).strip("-"),
                                              "universidad": _titulo(universidad), "tipo_institucion": "Universidad", "gestion": gestion,
                                              "programa": _titulo(nombre), "nivel": nivel, "titulo": "", "grado_academico": celdas[columnas["grado"]].title(),
                                              "duracion_anios": "", "modalidad": "", "area": "", "acreditada": "",
                                              "observaciones": "Guía de Universidades 2016 (Ministerio de Educación)", "_veces": []})
                    if modalidad and not f["modalidad"]:
                        f["modalidad"] = modalidad
                    lugar = lugar_de_unidad(unidad) if columnas["unidad"] is not None else ""
                    f["_veces"].append({"pagina": n_pagina, "universidad": universidad, "sedes": [s for s in (lugar or sede_base).split("; ") if s],
                                        "marcas": marcas, "marcas_duracion": marcas_duracion, "duracion": duracion_creible(anios_de(duracion), nivel)})
            if cabeceras:
                universidad, sede_base = cabeceras[-1][1]
            notas_por_pagina[n_pagina] = (universidad, notas_al_pie(lineas))
    for f in salida.values():
        _resolver(f, notas_por_pagina)
    return list(salida.values())


def _nota(marca: str, vez: dict, notas_por_pagina: dict) -> str:
    """What a sign means: the note on the row's page, or on the next page when that page still belongs to the same university."""
    _, notas = notas_por_pagina.get(vez["pagina"], ("", {}))
    if marca in notas:
        return notas[marca]
    dueno, notas = notas_por_pagina.get(vez["pagina"] + 1, ("", {}))
    return notas.get(marca, "") if dueno == vez["universidad"] else ""


def _resolver(f: dict, notas_por_pagina: dict) -> None:
    """Turns the times a career appears into one row: duration, campuses still open, and what the notes say."""
    veces = f.pop("_veces")
    for v in veces:
        v["notas"] = [n for n in (_nota(m, v, notas_por_pagina) for m in v["marcas"] + v["marcas_duracion"]) if n]
        v["cerrada"] = any(CERRADA.search(n) for n in v["notas"])
        if not v["duracion"] and v["marcas_duracion"]:
            v["duracion"] = next((a for a in (anios_de_nota(n) for n in v["notas"]) if a), "")
    abiertas = [v for v in veces if not v["cerrada"]]
    f["duracion_anios"] = next((v["duracion"] for v in (abiertas or veces) if v["duracion"]), "")
    f["sedes"] = "; ".join(sorted({s for v in (abiertas or veces) for s in v["sedes"]}))
    notas = []
    for v in veces:
        donde = ", ".join(v["sedes"])
        for n in v["notas"]:
            texto = f"{donde}: {n}" if donde and len(veces) > 1 else n
            if texto not in notas:
                notas.append(texto)
    if not abiertas:
        notas.insert(0, "Sin oferta vigente según la guía")
    if notas:
        f["observaciones"] += ". " + "; ".join(n.rstrip(".") for n in notas)


COLUMNAS = ["pais", "codigo_universidad", "universidad", "tipo_institucion", "gestion", "programa", "nivel", "titulo", "grado_academico",
            "duracion_anios", "modalidad", "area", "acreditada", "observaciones", "sedes"]


def con_duraciones(filas: list[dict], ruta: str) -> int:
    """Fills an empty duracion_anios from data/paises/bolivia/duraciones_sitios.tsv: what the university publishes on the
    program's own page (the 2016 guide has none for it), with the page in observaciones. Returns how many rows got one."""
    import csv
    with open(ruta, encoding="utf-8") as fh:
        sitio = {(d["universidad"], d["programa"], d["nivel"]): d for d in csv.DictReader(fh, delimiter="\t")}
    n = 0
    for f in filas:
        d = sitio.get((f["universidad"], f["programa"], f["nivel"]))
        if not d or f["duracion_anios"]:
            continue
        f["duracion_anios"] = d["duracion_anios"]
        nota = "duración: " + d["url"]
        if nota not in f["observaciones"]:
            f["observaciones"] = "; ".join(x for x in (f["observaciones"], nota) if x)
        n += 1
    return n


if __name__ == "__main__":
    import csv
    import os
    import sys
    filas = leer_programas(sys.argv[1])
    sitios = os.path.join(os.path.dirname(sys.argv[2]), "duraciones_sitios.tsv")
    if os.path.exists(sitios):
        print(con_duraciones(filas, sitios), "con duración del sitio de su universidad")
    with open(sys.argv[2], "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNAS)
        w.writeheader()
        w.writerows(filas)
    print(len(filas), "programas;", sum(1 for f in filas if f["duracion_anios"]), "con duración;",
          sum(1 for f in filas if f["sedes"]), "con sede;", sum(1 for f in filas if "Sin oferta vigente" in f["observaciones"]), "sin oferta vigente")
