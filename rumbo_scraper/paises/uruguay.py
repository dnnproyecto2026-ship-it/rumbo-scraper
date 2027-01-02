"""Uruguay: the MEC's list of recognised programs of private universities ("Universidades", Área de Educación Superior).
One block of rows per program, blocks apart by an empty row; a name or a title can wrap over several rows and a program can
repeat on its plans and sites. The list has no duration; programs that ceased ("Obs", sometimes glued to
the name: "SociedadObs") are left out."""
import csv
import re
import sys
import unicodedata

NIVEL_POR_PALABRA = [  # (pattern on the program name, level), first match wins
    (r"\bdoctorado\b|\bdoctor en\b", "doctorado"),
    (r"\bmaestr[ií]a\b|\bmag[ií]ster\b|\bmaster\b", "maestria"),
    (r"especializaci[oó]n|\bpostgrado\b|\bposgrado\b", "especializacion"),
    (r"\bdiploma\b|\bdiplomado\b|\bcurso\b", "diplomado"),
    (r"\btnu\b|tecnicatura|\bt[eé]cnico\b|\basistente\b|\bdesarrollador\b|\bprocurador\b", "tecnicatura"),
    (r"licenciatura|ingenier[ií]a|arquitect|contador|\bm[eé]dic|abogac|derecho|odontolog|psicolog|escriban|dise[nñ]o|"
     r"profesor|notar|veterinari|qu[ií]mic|bioqu[ií]m|agr[oó]nom|nutrici|enfermer|fisioterap|kinesi|comunicaci|econom|"
     r"administraci|relaciones|educaci|trabajo social|ciencia|turismo|marketing|dirección|ingeniero|analista", "grado"),
]


def _sin_acentos(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def _limpio(t: str) -> str:
    return " ".join((t or "").replace("\n", " ").split())


def nivel_de(nombre: str) -> str | None:
    k = _sin_acentos(nombre)
    for patron, nivel in NIVEL_POR_PALABRA:
        if re.search(patron, k):
            return nivel
    return None


def sin_marca_obs(nombre: str) -> tuple[str, bool]:
    """The name without the MEC's "Obs" mark (obsolete), and whether it had it, also when the PDF glues it to the name."""
    limpio = re.sub(r"(?:\s*\b|(?<=[a-záéíóúñ]))Obs\b", "", nombre).strip()
    return limpio, limpio != nombre.strip()


def _filas(ruta: str):
    import pdfplumber
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    yield [_limpio(c) if c else "" for c in fila] + [""] * (5 - len(fila))


def leer_programas(ruta: str) -> list[dict]:
    leer_programas.sin_nivel = []
    inst, codigo, sede_base = "", "", ""
    bloque: dict | None = None
    salida: dict[tuple, dict] = {}
    descartadas = 0

    def cerrar():
        nonlocal bloque, descartadas
        if not bloque:
            return
        crudo = " ".join(bloque["carrera"])
        nombre = re.sub(r"\s*\((?:TNU|T\.I)\)", "", crudo).strip()
        nombre, obsoleta = sin_marca_obs(nombre)
        obsoleta = obsoleta or any(re.search(r"\bObs\b", t) for t in bloque["titulo"])
        titulo = re.sub(r"\s*\bObs\b", "", " ".join(bloque["titulo"])).strip()
        nivel = nivel_de(crudo) or nivel_de(titulo)
        if obsoleta or not nombre or not nivel or not bloque["planes"]:
            if nombre and not obsoleta:
                leer_programas.sin_nivel.append(nombre)
            descartadas += 1 if (obsoleta or nombre) else 0
            bloque = None
            return
        k = (bloque["codigo"], nombre.lower(), nivel, titulo.lower())
        fila = salida.setdefault(k, {"pais": "URY", "codigo_universidad": bloque["codigo"], "universidad": bloque["inst"],
                                     "tipo_institucion": "Universidad privada", "gestion": "Privada", "programa": nombre,
                                     "nivel": nivel, "titulo": titulo, "grado_academico": "", "duracion_anios": "",
                                     "modalidad": "", "area": "", "acreditada": "", "observaciones": "", "sedes": set(), "planes": set()})
        for plan, sede in bloque["planes"]:
            fila["sedes"].add(sede or bloque["sede"])
            if plan:
                fila["planes"].add(plan)
        bloque = None

    for fila in _filas(ruta):
        a, b, c, d, e = fila[:5]
        if not any(fila):
            cerrar()
            continue
        if a and not any(fila[1:]):  # a heading row or a wrapped fragment of a name
            if a.isupper() and a.startswith("UNIVERSIDAD"):
                cerrar()
                inst = re.sub(r"\s*\(UDE\)", "", a.title()).replace(" De ", " de ").replace(" Del ", " del ").replace(" La ", " la ")
                inst = inst.replace("Ort", "ORT").replace("Claeh", "CLAEH")
                codigo = re.sub(r"[^a-z0-9]+", "-", _sin_acentos(inst)).strip("-")
                sede_base = ""
                continue
            if a.upper().startswith("SEDE AUTORIZADA"):
                sede_base = a.split("–")[-1].strip().title()
                continue
            if a.isupper():
                continue
            if bloque is None:
                bloque = {"codigo": codigo, "inst": inst, "sede": sede_base, "carrera": [], "titulo": [], "planes": []}
            bloque["carrera"].append(a)
            continue
        if a.upper() in ("UNIVERSIDADES", "CARRERA") or b.upper() in ("TÍTULO", "TITULO"):
            continue
        if re.fullmatch(r"\(.*\)|obs|\(modalidad.*", a, re.I) and not (b or c or d):
            continue
        if not inst:
            continue
        if bloque is None:
            bloque = {"codigo": codigo, "inst": inst, "sede": sede_base, "carrera": [], "titulo": [], "planes": []}
        if a:
            bloque["carrera"].append(a)
        if b:
            bloque["titulo"].append(b)
        if re.fullmatch(r"\d\d/\d\d/\d{4}", c) or d.lower().startswith("plan"):
            bloque["planes"].append((d, e.title() if e else ""))
    cerrar()
    filas = []
    for f in salida.values():
        f["sedes"] = "; ".join(sorted(s for s in f["sedes"] if s))
        f["observaciones"] = ("planes: " + ", ".join(sorted(f["planes"]))) if f["planes"] else ""
        del f["planes"]
        filas.append(f)
    leer_programas.descartadas = descartadas
    return filas


def con_duraciones(filas: list[dict], ruta: str) -> int:
    """Fills duracion_anios from data/paises/uruguay/duraciones_sitios.tsv: the duration each university publishes on the
    program's own page (the MEC list has none), with the page in observaciones. Returns how many rows got one."""
    with open(ruta, encoding="utf-8") as fh:
        sitio = {(d["codigo_universidad"], d["programa"], d["nivel"], d["titulo"]): d for d in csv.DictReader(fh, delimiter="\t")}
    n = 0
    for f in filas:
        d = sitio.get((f["codigo_universidad"], f["programa"], f["nivel"], f["titulo"]))
        if not d:
            continue
        f["duracion_anios"] = d["duracion_anios"]
        nota = "duración: " + d["url"]
        if nota not in f["observaciones"]:
            f["observaciones"] = "; ".join(x for x in (f["observaciones"], nota) if x)
        n += 1
    return n


if __name__ == "__main__":
    # python -m rumbo_scraper.paises.uruguay data/paises/uruguay/programas.csv data/paises/uruguay/duraciones_sitios.tsv
    with open(sys.argv[1], encoding="utf-8") as fh:
        filas = list(csv.DictReader(fh))
    n = con_duraciones(filas, sys.argv[2])
    with open(sys.argv[1], "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    print(n, "programas con duración del sitio de su universidad")
