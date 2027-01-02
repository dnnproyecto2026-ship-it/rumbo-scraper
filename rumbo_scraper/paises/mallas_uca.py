"""Study plans of the Universidad Católica "Nuestra Señora de la Asunción" (Paraguay): one document per career and campus.

    python -m rumbo_scraper.paises.mallas_uca CARPETA SALIDA.tsv      # CARPETA: the documents, with indice.tsv (name, bytes, words, url)
    python -m rumbo_scraper.paises.mallas_uca paginas CARPETA SALIDA.tsv      # CARPETA: the career pages, NAME.html
    python -m rumbo_scraper.paises.mallas_uca transcriptas CARPETA SALIDA.tsv      # the plans copied by hand; CARPETA: for indice.tsv

Each campus draws its own table, so every document says how it is read:
  sem     a heading before each semester ("SEGUNDO CURSO - TERCER SEMESTRE")
  total   no heading that can be read, but a "Total" row closes each semester
  par     two semesters side by side; a total row closes the year
  tabla   one table per year, in the order of CURSOS (the page puts course 3 beside course 1)
  codigo  one line per subject with its code (the tables lose the row at the page break); headings give the year
  lineas  a heading, then one line per subject with its hours
  columnas  names alone, two semesters side by side under their headings
The admission course, electives without a name and totals are left out. `control` adds up the weekly hours of each block and compares
them with the printed total: a row lost at a page break shows there.
Left out: Hernandarias and Villarrica where the registry does not say the campus, documents with abbreviated names, and Enfermería
of San Ignacio, whose table does not let the semesters be told apart.
"""

import html
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

from .mallas_uaa import PROPIAS
from .acentos import con_acentos

INSTITUCION = "universidad-catolica-nuestra-senora-de-la-asuncion"
PJC, SIG, GUA, CAR = "Pedro Juan Caballero", "San Ignacio Guazú", "Guarambaré", "Carapeguá"
DOCUMENTOS = {
    "2998a4": ("sem", "Licenciatura en Ciencias Contables", [PJC]), "ddc58e": ("sem", "Licenciatura en Administración de Empresas", [PJC]),
    "df6a9e": ("sem", "Administración de Empresas", ["Asunción"]), "edda10": ("sem", "Licenciatura en Comercio Internacional", ["Asunción"]),
    "fa729b": ("sem", "Licenciatura en Marketing", ["Asunción"]), "2da3b0": ("sem", "Enfermería", [PJC]),
    "8e7335": ("sem", "Nutrición", [SIG]), "756bae": ("sem", "Derecho", [SIG, "San Pedro del Paraná"]),
    "555235": ("total", "Ingeniería Informática", ["Encarnación", SIG]),
    "446d5f": ("total", "Licenciatura en Marketing", [GUA]), "aee25e": ("total", "Licenciatura en Psicología", [GUA]),
    "648ff2": ("par", "Arquitectura", [PJC]), "6eb713": ("par", "Análisis de Sistemas", [CAR]),
    "1ad6a8": ("par", "Administración de Empresas", [CAR]), "2a6ace": ("par", "Ciencias Contables", [CAR]),
    "818feb": ("tabla", "Licenciatura en Administración Cooperativa", ["Fernando de la Mora"]),
    "93d232": ("codigo", "Ciencias Contables", [GUA]), "e19f62": ("codigo", "Administración de Empresas", [GUA]),
    "f53bf9": ("codigo", "Licenciatura en Análisis de Sistemas Informáticos", [GUA]), "a75f6a": ("codigo", "Derecho", [GUA]),
    "351ddc": ("lineas", "Economía", ["Asunción"]), "eec43d": ("lineas", "Ciencias Contables", ["Asunción"]),
    "826a95": ("lineas", "Licenciatura en Nutrición", ["Asunción"]), "bf333c": ("columnas", "Licenciatura en Publicidad", ["Asunción"]),
    "ea38ff": ("total", "Contador Público Nacional", [SIG]), "66ec10": ("total", "Licenciatura en Administración de Empresas", [SIG]),
    "101f0d": ("columnas", "Licenciatura en Química Industrial", [""]),
    "c51c55": ("sem", "Ingeniería Electromecánica con Orientación Electrónica", [""]),
}
# slips of the documents: the verifier does not find the corrected name, the user accepts it
ERRATAS = {"Cristriana": "Cristiana", "Sofware": "Software", "Penai": "Penal", "Psicològica": "Psicológica", "context": "contexto",
            "Ingl.s5": "Inglés", "Ingles": "Inglés", "MYPYMES": "MIPYMES"}
# course of each table, for the documents read by `tabla`
CURSOS = {"818feb": [1, 3, 4, 2, 5, 5]}
# tables of the plan in force, where the document also prints an older one
VIGENTE = {"c51c55": 4}
# rows the table loses at the page break, seen by `control`
PERDIDAS = {"2998a4": [(4, "Control Interno"), (4, "Contabilidad de Costos I")]}
# plans written on the career's own page: programme and campus (no campus where the registry gives none)
PAGINAS = {
    "administracion-de-empresas-encarnacion": ("Administración de Empresas", "Encarnación"), "enfermeria": ("Enfermería", "Encarnación"),
    "ingenieria-agronomica-maria-auxiliadora": ("Ingeniería Agronómica", "María Auxiliadora"),
    "licenciatura-en-atencion-integral-temprana-asuncion": ("Licenciatura en Atención Integral Temprana", "Asunción"),
    "comunicacion-institucional": ("Licenciatura en Comunicación Institucional", "Asunción"),
    "periodismo": ("Licenciatura en Periodismo", "Asunción"), "odontologia-encarnacion": ("Odontología", ""),
}
TRANSCRIPTAS = Path(__file__).parents[2] / "data/paises/paraguay/uca_transcriptas.txt"
SITIO = "https://universidadcatolica.edu.py/producto/"
ORDINAL = {"primer": 1, "primero": 1, "segundo": 2, "tercer": 3, "tercero": 3, "cuarto": 4, "quinto": 5, "sexto": 6, "septimo": 7, "octavo": 8,
           "noveno": 9, "decimo primer": 11, "undecimo": 11, "decimo segundo": 12, "duodecimo": 12, "decimo": 10}
_O = "|".join(sorted(ORDINAL, key=len, reverse=True))
_N = rf"({_O}|\d{{1,2}}) ?(?:°|º|er|do|to|vo|mo|ro|no)?\.?"
FUERA = re.compile(r"(?i)^(sub ?)?total|^optativ[ao]s?( [ivx\d]+)?$|^electiva|^m[oó]dulo electivo|^optativo \(|^ex[aá]menes|asignatura del cf|^importe|^diferencia|^cr[eé]dito|^materias|^asignatura|^\*|^carga horaria"
                   r"|^c[oó]digo|^horas|^trabajo final|en ca$|^nff$|^ninguno$|^semanal|^mensual|^semestral|^presencial|^curso|^prerr?e")
CODIGO = re.compile(r"(?i)^[a-z]{1,6} ?[-–]? ?\d+\w?$")
ADMISION = re.compile(r"(?i)^(f[eé] y ciencia|l[oó]gica simb[oó]lica)$")


def llano(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def _numero(texto: str) -> int:
    return ORDINAL.get(texto) or int(texto)


def anio_de(encabezado: str) -> int | None:
    """Year a heading opens: from the course if it says one, else from the semester."""
    texto = llano(encabezado)
    curso, semestre = re.search(rf"\b{_N} *(?:curso|ano)\b", texto), re.search(rf"\b{_N} *semestre", texto) or re.search(r"semestre:? *n?[°º]? *(\d{1,2})\b", texto)
    n = _numero(curso.group(1)) if curso else (_numero(semestre.group(1)) + 1) // 2 if semestre else None
    return n if n and n <= 7 else None


def materia(crudo: str) -> str | None:
    nombre = re.sub(r"^\d{1,2}\. ", "", " ".join(crudo.split())).strip(" .-")
    nombre = re.sub(r" ?\((?:AA|LAE|ACI|LCI|AMKT|LMKT|T ?- ?P)\)$| T-P$", "", re.sub(r"\bI I\b", "II", nombre))
    for mal, bien in ERRATAS.items():
        nombre = re.sub(rf"(?i)\b{mal}\b", bien if not nombre.isupper() else bien.upper(), nombre)
    letras = re.sub(r"[^A-Za-zÁÉÍÓÚÑÜáéíóúñü]", "", nombre)
    if len(letras) < 4 or FUERA.search(nombre) or CODIGO.match(nombre) or re.match(r"(?:\w{1,3} ){5,}", nombre + " "):
        return None
    if len(nombre) > 60 and "Fe y Ciencia" in nombre:  # the whole admission course in one cell
        return None
    if letras.isupper():
        return re.sub(r"[^\W\d_]+", lambda m: PROPIAS.get(m[0].lower(), m[0]), con_acentos(nombre)).replace("mipymes", "MIPYMES").replace("Tic para", "TIC para")
    return nombre[0].upper() + nombre[1:]


def _celdas(fila: list[str]) -> list[str]:
    """Names of a row: the cells followed by a number (what comes after the last number is the prerequisite)."""
    salida, celdas = [], [c.strip() for c in fila if c and c.strip()]
    for i, celda in enumerate(celdas[:-1]):
        if re.match(r"[\d.,]+( [\d.,]+)*$", celdas[i + 1]) and materia(celda):
            salida.append(materia(celda))
    return salida


def leer(tablas: list, modo: str, cursos: list[int] = ()) -> list[tuple[int, str]]:
    if modo == "tabla":
        return list(dict.fromkeys((n, m) for n, tabla in zip(cursos, tablas) for fila in tabla for m in _celdas(fila)))
    salida, bloque, cerrados, anio = [], [], 0, 0 if modo == "sem" else 1

    def cerrar(n: int) -> int:
        nonlocal bloque
        if not bloque:
            return cerrados
        if len({m for m in bloque if ADMISION.search(m)}) == 2:
            bloque = []
            return cerrados
        salida.extend((n, m) for m in bloque)
        bloque = []
        return cerrados + 1

    for i, tabla in enumerate(tablas):
        for fila in tabla:
            texto = " ".join(c for c in fila if c)
            nuevo = anio_de(texto) if modo == "sem" and len(texto) < 110 and not _celdas(fila) else None
            if nuevo:
                cerrados = cerrar(anio or 1)
                anio = nuevo
            elif re.search(r"(?i)\btotal(es)?\b", texto) and not _celdas(fila):
                cerrados = cerrar({"sem": anio or 1, "total": cerrados // 2 + 1, "par": cerrados + 1}[modo])
            else:
                bloque += _celdas(fila)
    cerrar({"sem": anio or 1, "total": cerrados // 2 + 1, "par": cerrados + 1}[modo])
    return list(dict.fromkeys(salida))


def leer_codigos(texto: str) -> list[tuple[int, str]]:
    salida, anio = [], 0
    for linea in texto.splitlines():
        m = re.match(r"\s*(z[a-z]+ ?\d+)\s+(\S.*?)\s{2,}\d+\s+\d+\s+\d+(\s+\d+)?\s*$", linea, re.I)
        if m:
            if not m.group(1).lower().startswith("zca") and materia(m.group(2)):
                salida.append((max(anio, 1), materia(m.group(2))))
        elif re.search(r"(?i)curso|semestre", linea) and "admis" not in llano(linea):
            anio = anio_de(linea) or anio
    return list(dict.fromkeys(salida))


def leer_lineas(texto: str) -> list[tuple[int, str]]:
    """The year never goes back: a page that repeats the header of the first semester goes on with the one it was in."""
    salida, anio = [], 0
    for linea in texto.splitlines():
        nuevo = anio_de(linea) if len(linea.strip()) < 40 else None
        m = re.match(r"\s*(\S.*?)(?:\s{2,}(?:\d+|--))+\s*$", linea)
        if nuevo:
            anio = max(anio, nuevo)
        elif m and anio and materia(m.group(1)):
            salida.append((anio, materia(m.group(1))))
    return list(dict.fromkeys(salida))


def leer_columnas(tablas: list) -> list[tuple[int, str]]:
    salida, anio = [], 0
    for fila in (f for t in tablas for f in t):
        nuevo = anio_de(" ".join(c for c in fila if c)) if re.search(r"(?i)semestre", " ".join(c for c in fila if c)) else None
        anio = nuevo or anio
        salida += [] if nuevo or not anio else [(anio, materia(c)) for c in fila if c and not re.match(r"\(|\w+ CURSO$", c.strip()) and materia(c)]
    return list(dict.fromkeys(salida))


def leer_pagina(pagina: str) -> list[tuple[int, str]]:
    """Plan written on the page. Where the headings only say "Primer Semestre / Segundo Semestre", each new first semester is a new year."""
    texto = html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"<(script|style)\b.*?</\1>", "", pagina, flags=re.S)))
    lineas = [x for x in (" ".join(x.split()) for x in texto.split("\n")) if x]
    salida, anio, con_curso = [], 0, False
    for linea in lineas[lineas.index("Plan de Estudios") + 1:]:
        if re.match(r"(?i)a[ñn]os de estudio|suficiencia en|examen conjunto", linea):
            break
        if len(linea) < 40 and re.search(r"(?i)\bsemestre\b|\bcurso$", linea):
            curso = re.search(r"(?i)curso", linea)
            con_curso = con_curso or bool(curso)
            if curso:
                anio = anio_de(linea) or anio
            elif not con_curso and re.match(r"(?i)primer|semestre .nico", linea):
                anio += 1
        elif not re.match(r"(?i)investigaci.n y extensi.n|para el desarrollo de", linea) and materia(linea):
            salida.append((max(anio, 1), materia(linea)))
    return list(dict.fromkeys(salida))


def control(tablas: list) -> list[str]:
    """Blocks whose weekly hours do not add up to the printed total."""
    avisos, suma, nombres = [], 0.0, []
    for tabla in tablas:
        for fila in tabla:
            celdas = [c.strip() for c in fila if c and c.strip()]
            numeros = [float(c.replace(",", ".")) for c in celdas if re.fullmatch(r"\d+([.,]\d+)?", c)]
            if re.match(r"(?i)(sub ?)?total", " ".join(celdas)) and numeros:
                if suma and abs(suma - numeros[0]) > 0.01:
                    avisos.append(f"{suma:g} de {numeros[0]:g} h tras {nombres[-1] if nombres else '?'}")
                suma, nombres = 0.0, []
            elif numeros:
                utiles = [n for n, c in zip(numeros, numeros) if n < 60]
                i = 1 if re.fullmatch(r"\d{1,2}", celdas[0]) and len(utiles) > 1 else 0
                suma += utiles[i] if len(utiles) > i else 0
                nombres.append(celdas[min(1, len(celdas) - 1)][:30])
    return avisos


def leer_transcriptas(texto: str) -> list[tuple[str, str, str, list[tuple[int, str]]]]:
    """(document, programme, campus, [(year, subject)]) of the plans copied by hand."""
    salida = []
    for linea in texto.splitlines():
        if linea.startswith("## "):
            salida.append((*linea[3:].split(" | "), []))
        elif re.match(r"\d: ", linea):
            salida[-1][3].extend((int(linea[0]), m) for m in linea[3:].split("|"))
    return salida


def escribir(filas: list[list[str]], salida: str) -> None:
    Path(salida).write_text("\t".join(["pais", "codigo_institucion", "programa", "nivel", "anio", "periodo", "nombre_materia", "fuente_url", "modalidad", "sede"])
                             + "\n" + "".join("\t".join(f) + "\n" for f in filas))
    print(len(filas), "filas")


def main(argv: list[str]) -> None:
    import pdfplumber

    if argv[0] == "paginas":
        filas = []
        for nombre, (programa, sede) in PAGINAS.items():
            leidas = leer_pagina((Path(argv[1]) / f"{nombre}.html").read_text(errors="ignore"))
            print(f"{nombre}: {len(leidas)} {[sum(1 for a, _ in leidas if a == n) for n in range(1, 7)]}")
            filas += [["PRY", INSTITUCION, programa, "grado", str(a), "", m, SITIO + nombre, "", sede] for a, m in leidas]
        return escribir(filas, argv[2])
    if argv[0] == "transcriptas":
        urls = {linea[:6]: linea.split("\t")[3] for linea in (Path(argv[1]) / "indice.tsv").read_text().splitlines()}
        planes = leer_transcriptas(TRANSCRIPTAS.read_text())
        return escribir([["PRY", INSTITUCION, p, "grado", str(a), "", m, urls[d], "", s] for d, p, s, leidas in planes for a, m in leidas], argv[2])
    carpeta, filas = Path(argv[0]), []
    for linea in (carpeta / "indice.tsv").read_text().splitlines():
        nombre, _, _, url = linea.split("\t")
        if nombre[:6] not in DOCUMENTOS:
            continue
        modo, programa, sedes = DOCUMENTOS[nombre[:6]]
        ruta, avisos = next(carpeta.glob(nombre[:10] + "*.pdf")), []
        if modo in ("codigo", "lineas"):
            leidas = {"codigo": leer_codigos, "lineas": leer_lineas}[modo](subprocess.run(["pdftotext", "-layout", str(ruta), "-"], capture_output=True, text=True, check=True).stdout)
        else:
            with pdfplumber.open(ruta) as pdf:
                tablas = [[[" ".join((c or "").split()) for c in f] for f in t] for p in pdf.pages for t in p.extract_tables()]
            tablas = tablas[:VIGENTE.get(nombre[:6])]
            leidas = leer_columnas(tablas) if modo == "columnas" else leer(tablas, modo, CURSOS.get(nombre[:6], ()))
            avisos = control(tablas) if modo not in ("par", "columnas") else []
        leidas += PERDIDAS.get(nombre[:6], [])
        anios = [sum(1 for a, _ in leidas if a == n) for n in range(1, 8)]
        print(f"{nombre[:6]} {programa} ({', '.join(sedes)}): {len(leidas)} {anios} {'; '.join(avisos)}")
        filas += [["PRY", INSTITUCION, programa, "grado", str(a), "", m, url, "", sede] for sede in sedes for a, m in leidas]
    escribir(filas, argv[1])


if __name__ == "__main__":
    main(sys.argv[1:])
