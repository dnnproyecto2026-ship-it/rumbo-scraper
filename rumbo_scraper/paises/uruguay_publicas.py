"""Uruguay's public universities, which the MEC list of private programs leaves out: the Universidad de la República
(udelar.edu.uy/carreras, one page per career with "Duración (meses)", credits and sites) and the Universidad Tecnológica
(utec.edu.uy/es/que-estudiar/carreras, one card per career with "DURACIÓN" and "UBICACIÓN"). Each row keeps its own page
as fuente_url. Udelar's "ciclos" (introductory cycles, not careers) are left out."""
import csv
import glob
import html
import os
import re
import sys

UDELAR = ("universidad-de-la-republica", "Universidad de la República")
UTEC = ("universidad-tecnologica-del-uruguay", "Universidad Tecnológica del Uruguay")
URL_UTEC = "https://utec.edu.uy/es/que-estudiar/carreras/"
MINUSCULAS = {"a", "al", "de", "del", "e", "el", "en", "la", "las", "los", "o", "para", "por", "y", "con"}
TECNICAS = r"^(tecn[oó]log|t[eé]cnic|tecnicatura|asistente|auxiliar|operador|gu[ií]a|int[eé]rprete|analista|ayudante|preparador)"
CAMPOS = ("Duración (meses)", "Créditos", "Sede", "Enlace externo", "Información adicional")


def _lineas(s: str) -> list[str]:
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S)
    return [" ".join(html.unescape(x).split()) for x in re.sub(r"<[^>]+>", "\n", s).split("\n") if x.strip()]


def _nombre(mayusculas: str) -> str:
    palabras = mayusculas.lower().split()
    return " ".join(p if (i and p in MINUSCULAS) else p[:1].upper() + p[1:] for i, p in enumerate(palabras))


def _nivel(nombre: str) -> str:
    if nombre.lower().startswith("curso"):
        return "diplomado"
    return "tecnicatura" if re.search(TECNICAS, nombre.lower()) else "grado"


def leer_udelar(pagina: str, url: str) -> dict | None:
    """One career page of udelar.edu.uy/carrera/..."""
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", pagina, re.S)
    if not h1:
        return None
    titular = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", h1.group(1))).split())
    if re.match(r"(?i)(ciclo|cio)\b", titular):
        return None
    lineas = _lineas(pagina)
    inicio = max(i for i, x in enumerate(lineas) if x == titular)
    bloque = lineas[inicio:inicio + 60]
    if "Anterior" in bloque:
        bloque = bloque[:bloque.index("Anterior")]
    campo, valores = None, {}
    for x in bloque[1:]:
        if x in CAMPOS:
            campo = x
            continue
        if campo:
            valores.setdefault(campo, []).append(x)
    meses = (valores.get("Duración (meses)") or [""])[0]
    creditos = (valores.get("Créditos") or [""])[0]
    nombre = _nombre(titular)
    notas = [f"{creditos} créditos"] if creditos.isdigit() else []
    if meses.isdigit() and creditos.isdigit() and abs(int(meses) / 12 - int(creditos) / 90) > 1.5:
        # a Udelar year is about 90 credits: a page whose months and credits disagree that much has one of them wrong
        notas.append(f"la página dice {meses} meses")
        meses = ""
    return {"pais": "URY", "codigo_universidad": UDELAR[0], "universidad": UDELAR[1], "tipo_institucion": "Universidad pública",
            "gestion": "Pública", "programa": nombre, "nivel": _nivel(nombre), "titulo": "", "grado_academico": "",
            "duracion_anios": f"{int(meses) / 12:g}" if meses.isdigit() and int(meses) else "", "modalidad": "",
            "area": bloque[1] if len(bloque) > 1 and bloque[1].startswith("Área") else "", "acreditada": "",
            "observaciones": ". ".join(notas),
            "sedes": "; ".join(valores.get("Sede", [])), "fuente_url": url,
            "fuente_institucion": "https://udelar.edu.uy/carreras"}


def _anios(texto: str) -> str:
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(años?|meses)(\s*y\s*medio)?", texto.lower())
    if not m:
        return ""
    n = float(m.group(1).replace(",", ".")) + (0.5 if m.group(3) else 0)
    return f"{(n / 12 if m.group(2) == 'meses' else n):g}"


NIVELES_POSGRADO = (("doctorado", "doctorado"), ("maestr", "maestria"), ("especializ", "especializacion"),
                    ("diploma de especializ", "especializacion"), ("diploma", "especializacion"))
RECHAZO_DURACION = r"(?i)m[ií]nimo de|al menos|requisit|graduad|t[ií]tulo (universitario|de grado)|carrera (terciaria|de grado)"
NUMEROS = {"un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "doce": 12, "dieciocho": 18,
           "veinticuatro": 24, "treinta": 30, "treinta y seis": 36}


def _duracion_en_texto(linea: str) -> str:
    t = linea.lower()
    for w in sorted(NUMEROS, key=len, reverse=True):
        t = re.sub(r"\b" + w + r"\b", str(NUMEROS[w]), t)
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(años?|semestres?|meses)\b", t)
    if not m:
        return ""
    n = float(m.group(1).replace(",", "."))
    return f"{n / {'a': 1, 's': 2, 'm': 12}[m.group(2)[0]]:g}"


def leer_posgrado(pagina: str) -> tuple[str, str]:
    """The duration a faculty's program page states in a line that says "duración", and that line; ("", "") if none."""
    for x in _lineas(pagina):
        if re.search(r"(?i)duraci[oó]n", x) and len(x) < 400 and not re.search(RECHAZO_DURACION, x):
            d = _duracion_en_texto(x)
            if d:
                return d, x
    return "", ""


def posgrados_udelar(listado: list[tuple[str, str, str, str]]) -> list[dict]:
    """Rows from (faculty name, program name as linked, page url, page html). "Especialización y Maestría en X" is two
    programs; news items and bare level words are left out; a program linked twice is kept once."""
    filas, vistas = [], set()
    for facultad, nombre, url, pagina in listado:
        nombre = re.sub(r"(?i)^(especializaci[oó]n|maestr[ií]a|doctorado) de ", r"\1 en ", re.sub(r"\s+", " ", nombre).strip())
        if re.search(r"(?i)abre inscripci|inscripciones|convocatoria", nombre) or len(nombre.split()) < 3:
            continue
        m = re.match(r"(?i)especializaci[oó]n y maestr[ií]a (.*)", nombre)
        nombres = [f"Especialización {m.group(1)}", f"Maestría {m.group(1)}"] if m else [nombre]
        dur, frase = leer_posgrado(pagina)
        for n in nombres:
            nivel = next(v for k, v in NIVELES_POSGRADO if n.lower().startswith(k))
            if (n.lower(), nivel) in vistas:
                continue
            vistas.add((n.lower(), nivel))
            filas.append({"pais": "URY", "codigo_universidad": UDELAR[0], "universidad": UDELAR[1],
                          "tipo_institucion": "Universidad pública", "gestion": "Pública", "programa": n, "nivel": nivel,
                          "titulo": "", "grado_academico": "", "duracion_anios": dur if len(nombres) == 1 else "",
                          "modalidad": "", "area": "", "acreditada": "",
                          "observaciones": "; ".join(x for x in (facultad, f"duración: {frase}" if dur and len(nombres) == 1 else "") if x),
                          "sedes": "", "fuente_url": url, "fuente_institucion": "https://udelar.edu.uy/carreras"})
    return filas


def leer_utec(pagina: str) -> list[dict]:
    """The cards of one page of utec.edu.uy/es/que-estudiar/carreras/."""
    filas = []
    for m in re.finditer(r'<h5 class="card-title[^"]*">(.*?)</h5>.*?<p class="card-footer[^"]*">(.*?)</p>.*?'
                         r'<a href="(/es/que-estudiar/carreras/[^"]+)"', pagina, re.S):
        nombre = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).split())
        pie = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(2))).split())
        dur = re.search(r"DURACIÓN:\s*(.*?)(?:UBICACIÓN:|MODALIDAD:|$)", pie)
        lugar = re.search(r"UBICACIÓN:\s*(.*?)(?:MODALIDAD:|$)", pie)
        modo = re.search(r"MODALIDAD:\s*(.*?)(?:UBICACIÓN:|$)", pie)
        filas.append({"pais": "URY", "codigo_universidad": UTEC[0], "universidad": UTEC[1], "tipo_institucion": "Universidad pública",
                      "gestion": "Pública", "programa": nombre, "nivel": _nivel(nombre), "titulo": "", "grado_academico": "",
                      "duracion_anios": _anios(dur.group(1)) if dur else "", "modalidad": modo.group(1).strip() if modo else "",
                      "area": "", "acreditada": "", "observaciones": "",
                      "sedes": "; ".join(x.strip() for x in lugar.group(1).split("·")) if lugar else "",
                      "fuente_url": "https://utec.edu.uy" + m.group(3), "fuente_institucion": URL_UTEC})
    return filas


def completar(filas: list[dict], datos: list[dict]) -> int:
    """Fill a row's empty title or duration with what the program's own page says (datos_publicas_sitios.tsv:
    universidad, programa, nivel, campo, valor, fuente). A value already read is kept; nivel may be empty.
    "duracion_corregida" replaces the general catalogue's duration with the faculty's, or empties it when nothing supports it."""
    n = 0
    for d in datos:
        if d["campo"] == "duracion_corregida":
            for f in filas:
                if (f["codigo_universidad"], f["programa"]) == (d["universidad"], d["programa"]) \
                        and d["nivel"] in ("", f["nivel"]) and f["duracion_anios"] != d["valor"]:
                    f["duracion_anios"] = d["valor"]
                    n += 1
            continue
        for f in filas:
            if (f["codigo_universidad"], f["programa"]) == (d["universidad"], d["programa"]) \
                    and d["nivel"] in ("", f["nivel"]) and not f[d["campo"]]:
                f[d["campo"]] = d["valor"]
                n += 1
    return n


def leer_datos(ruta: str) -> list[dict]:
    with open(ruta, encoding="utf-8") as fh:
        return [d for d in csv.DictReader(fh, delimiter="\t") if d["campo"] in ("titulo", "duracion_anios", "duracion_corregida")]


if __name__ == "__main__" and sys.argv[1:2] == ["--completar"]:
    # python -m rumbo_scraper.paises.uruguay_publicas --completar data/paises/uruguay/programas_publicas.csv data/paises/uruguay/datos_publicas_sitios.tsv
    with open(sys.argv[2], encoding="utf-8") as fh:
        filas = list(csv.DictReader(fh))
    n = completar(filas, leer_datos(sys.argv[3]))
    with open(sys.argv[2], "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    print(n, "datos completados")
elif __name__ == "__main__":
    # python -m rumbo_scraper.paises.uruguay_publicas DIR_UDELAR DIR_UTEC data/paises/uruguay/programas_publicas.csv [DIR_POSGRADOS]
    # DIR_UDELAR: the pages of udelar.edu.uy/carrera/<slug>, saved as <slug>.html; DIR_UTEC: utec_<n>.html listing pages.
    filas, vistas = [], set()
    por_clave = {}
    for ruta in sorted(glob.glob(os.path.join(sys.argv[1], "*.html"))):
        slug = os.path.basename(ruta)[:-5]
        f = leer_udelar(open(ruta, encoding="utf-8", errors="ignore").read(), "https://udelar.edu.uy/carrera/" + slug)
        if not f:
            continue
        otra = por_clave.get((f["programa"], f["nivel"]))
        if otra is None:
            por_clave[(f["programa"], f["nivel"])] = f
            filas.append(f)
            continue
        # the same career on two pages (one per site): one row, with both sites; two lengths are both said
        if otra["duracion_anios"] != f["duracion_anios"]:
            otra["observaciones"] = "; ".join(x for x in (otra["observaciones"], f"{otra['duracion_anios']} años en {otra['sedes']}, "
                                                          f"{f['duracion_anios']} en {f['sedes']}") if x)
            otra["duracion_anios"] = ""
        otra["sedes"] = "; ".join(dict.fromkeys(otra["sedes"].split("; ") + f["sedes"].split("; ")))
    if len(sys.argv) > 4:
        # DIR_POSGRADOS: programas.tsv (faculty, name, url, file) and the pages it names, collected from each faculty's site
        base = sys.argv[4]
        listado = [(fac, n, u, open(os.path.join(base, f), encoding="utf-8", errors="ignore").read())
                   for fac, n, u, f in (l.rstrip("\n").split("\t") for l in open(os.path.join(base, "programas.tsv"), encoding="utf-8"))]
        filas += posgrados_udelar(listado)
    for ruta in sorted(glob.glob(os.path.join(sys.argv[2], "utec_*.html"))):
        for f in leer_utec(open(ruta, encoding="utf-8", errors="ignore").read()):
            if f["fuente_url"] not in vistas:
                vistas.add(f["fuente_url"])
                filas.append(f)
    datos = os.path.join(os.path.dirname(sys.argv[3]), "datos_publicas_sitios.tsv")
    if os.path.exists(datos):
        completar(filas, leer_datos(datos))
    with open(sys.argv[3], "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    print(len(filas), "carreras;", sum(1 for f in filas if f["duracion_anios"]), "con duración")
