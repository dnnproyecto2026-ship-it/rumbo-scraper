"""Plans of studies of Universidad de Talca (Chile), from the grid PDF each career's admission page links.

    python -m rumbo_scraper.paises.mallas_utalca SALIDA.tsv [carrera …]

writes the rows `planes cargar` reads. The PDF's letters have no usable encoding, so each box of the drawing is read by OCR:
a subject is a box with a smaller one at its foot, its credits ("6 SCT"). Over the columns stand "AÑO 1"… and, below, a cell
"Trimestre" or "Semestre"; a subject may span several (half a year: a semester; the whole year: "anual"). A grid is taken only if
its years run 1..N, none is empty, every subject has a name and credits, and in every column the credits add up to the total
printed under it. Electives' slots count for that sum and are not subjects.
"""
from __future__ import annotations

import csv
import html
import io
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar

SITIO = "https://admision.utalca.cl"
CODIGO = "78"
ESCALA = 300 / 72
Caja = tuple[float, float, float, float]
# The page's career -> (the programme as the registry names it, its level there).
CARRERAS = {
    # In mallas_utalca_a_mano: Agronomía and Arquitectura, whose modules printed upwards share their boxes with others.
    "administracion-publica": "ADMINISTRACION PUBLICA",
    "auditoria-e-ingenieria-en-control-de-gestion": "AUDITORIA E INGENIERIA EN CONTROL DE GESTION", "bioquimica": "BIOQUIMICA",
    "contador-publico-y-auditor": "CONTADOR PUBLICO Y AUDITOR", "derecho": "DERECHO", "diseno": "DISEÑO", "enfermeria": "ENFERMERIA",
    "fonoaudiologia": "FONOAUDIOLOGIA", "ingenieria-civil-de-minas": "INGENIERIA CIVIL DE MINAS",
    "ingenieria-civil-electrica": "INGENIERIA CIVIL ELECTRICA",
    "ingenieria-civil-en-bioinformatica": "INGENIERIA CIVIL EN BIOINFORMATICA",
    "ingenieria-civil-en-computacion": "INGENIERIA CIVIL EN COMPUTACION",
    "ingenieria-civil-en-obras-civiles": "INGENIERIA CIVIL EN OBRAS CIVILES",
    "ingenieria-civil-en-sistemas-inteligentes-y-videojuegos": "INGENIERIA CIVIL EN SISTEMAS INTELIGENTES Y VIDEOJUEGOS",
    "ingenieria-civil-industrial": "INGENIERIA CIVIL INDUSTRIAL", "ingenieria-civil-mecanica": "INGENIERIA CIVIL MECANICA",
    "ingenieria-civil-mecatronica": "INGENIERIA CIVIL MECATRONICA", "ingenieria-comercial": "INGENIERIA COMERCIAL",
    "ingenieria-en-informatica-empresarial": "INGENIERIA EN INFORMATICA EMPRESARIAL", "kinesiologia": "KINESIOLOGIA",
    "licenciatura-en-interpretacion-y-formacion-musical-especializada":
        "LICENCIATURA EN INTERPRETACION Y FORMACION MUSICAL ESPECIALIZADA",
    "medicina": "MEDICINA", "nutricion-y-dietetica": "NUTRICION Y DIETETICA", "obstetricia-y-puericultura": "OBSTETRICIA Y PUERICULTURA",
    "odontologia": "ODONTOLOGIA", "pedagogia-en-educacion-media-en-aleman": "PEDAGOGIA EN EDUCACION MEDIA EN ALEMAN",
    "pedagogia-en-educacion-media-en-ingles": "PEDAGOGIA EN EDUCACION MEDIA EN INGLES", "psicologia": "PSICOLOGIA",
    "pedagogia-en-educacion-general-basica-con-mencion-en-aleman": "PEDAGOGIA EN EDUCACION GENERAL BASICA CON MENCION EN ALEMAN",
    "pedagogia-en-educacion-general-basica-mencion-ingles": "PEDAGOGIA EN EDUCACION GENERAL BASICA MENCION INGLES",
    "pedagogia-en-educacion-media-en-biologia-y-quimica": "PEDAGOGIA EN EDUCACION MEDIA EN BIOLOGIA Y QUIMICA",
    "pedagogia-en-educacion-media-en-matematica-y-fisica": "PEDAGOGIA EN EDUCACION MEDIA EN MATEMATICA Y FISICA",
    "pedagogia-en-educacion-parvularia-con-mencion-en-aleman": "PEDAGOGIA EN EDUCACION PARVULARIA CON MENCION EN ALEMAN",
    "pedagogia-en-educacion-parvularia-mencion-en-ingles": "PEDAGOGIA EN EDUCACION PARVULARIA MENCION EN INGLES",
    "quimica-y-farmacia": "QUIMICA Y FARMACIA", "tecnico-superior-en-administracion": "TECNICO SUPERIOR EN ADMINISTRACION",
    "tecnico-superior-en-turismo-enologico": "TECNICO SUPERIOR EN TURISMO ENOLOGICO",
    "tecnico-superior-en-vinificacion-y-enologia": "TECNICO SUPERIOR EN VINIFICACION Y ENOLOGIA",
    "tecnico-superior-en-viticultura": "TECNICO SUPERIOR EN VITICULTURA", "tecnologia-medica": "TECNOLOGIA MEDICA",
    "terapia-ocupacional": "TERAPIA OCUPACIONAL",
}
ERRATAS = {"Trbutario": "Tributario", "Transveral": "Transversal", "AgTech2": "AgTech", "Titulo": "Título", "Profesionaly": "Profesional y",
           "Managment": "Management", "Curriculum": "Currículum", "Modulo": "Módulo", "Comuntaria": "Comunitaria"}
# Grids looked at one by one: some printed total is not the sum of its boxes, which were all read.
# The number is that of the boxes counted by eye, electives included, and is checked instead of the sum.
SUMAS_MAL = {"ingenieria-civil-de-minas": 49, "auditoria-e-ingenieria-en-control-de-gestion": 67, "contador-publico-y-auditor": 56,
             "ingenieria-civil-en-sistemas-inteligentes-y-videojuegos": 50, "kinesiologia": 47, "psicologia": 52,
             "quimica-y-farmacia": 52}
# Boxes tesseract misreads, put right looking at the grid: (career, its reading, how many of them come before) -> the name.
MAL_LEIDAS = {
    ("fonoaudiologia", "Gestión en Clínica II", 1): "Gestión en Clínica III",
    ("medicina", "Fisiología Médica l]", 0): "Fisiología Médica II",
    ("tecnico-superior-en-turismo-enologico", "Herramientas Tecnológicas Aplicaciones ERP'e lA?", 0):
        "Herramientas Tecnológicas Aplicaciones ERP e IA",
    ("tecnico-superior-en-administracion", "Herramientas Tecnológicas Aplicaciones l.A", 0): "Herramientas Tecnológicas Aplicaciones I.A.",
    ("ingenieria-en-informatica-empresarial", "Práctica II", 1): "Práctica III",
    ("ingenieria-en-informatica-empresarial", "al h:] 33 =3 E < 365 o0> 3: 8 =l", 0): "Proyecto de Titulación",
}


def corregidas(carrera: str, materias: list[tuple[int, str, str]]) -> list[tuple[int, str, str]]:
    vistas: dict[str, int] = {}
    buenas = []
    for anio, p, nombre in materias:
        bien = MAL_LEIDAS.get((carrera, nombre, vistas.get(nombre, 0)), nombre)
        vistas[nombre] = vistas.get(nombre, 0) + 1
        buenas.append((anio, p, bien))
    return buenas


CUPO = re.compile(r"(electiv|optativ)[oa]s?( (disciplinar|profesional|de especialidad))?( [IVX\d]+)?$", re.I)


def _ocr(imagen, modo: str = "6") -> str:
    b = io.BytesIO()
    imagen.save(b, "PNG")
    salida = subprocess.run(["tesseract", "-", "-", "-l", "spa", "--psm", modo], input=b.getvalue(), capture_output=True,
                            env={**os.environ, "OMP_THREAD_LIMIT": "1"}, timeout=60).stdout.decode(errors="ignore")
    return " ".join(salida.split())


def _creditos(texto: str) -> int | None:
    m = re.search(r"\b(\d{1,3}) ?[S5][sS]?[cC][cC]?[tT7]\b", texto) or re.match(r"(\d{1,2})$", texto)  # a narrow box may show the number alone
    return int(m[1]) if m else None


def _nombre(texto: str) -> str:
    """A box's text with what OCR makes of the roman numerals put right."""
    def romano(m: re.Match) -> str:
        return "I" * len(m[1]) + m[2]

    texto = texto.replace("úí", "üí").replace("gúe", "güe").replace("| Gold", "I Gold").replace("- Gold", "I Gold")
    texto = re.sub(r"(?<= )([Il1!|]{2,3}|[l!|])([:,]?)(?= |$)", romano, texto.replace(' "', " II") if texto.endswith(' "') else texto)
    texto = re.sub(r"(?<=A2-)1{1,2}$", lambda m: "I" * len(m[0]), texto)
    texto = re.sub(r"(?<=Extranjera )Al$", "A1", texto)
    for mal, bien in ERRATAS.items():
        texto = re.sub(rf"\b{mal}\b", bien, texto)
    return re.sub(r" ?\(\*+\)$", "", texto).strip(" -_.|")


def _cajas(figuras: list[dict]) -> list[Caja]:
    vistas: list[Caja] = []
    for f in figuras:
        c = (f["x0"], f["top"], f["x1"], f["bottom"])
        if 14 < c[2] - c[0] < 900 and 7 < c[3] - c[1] < 420 and not any(all(abs(a - b) < 2 for a, b in zip(c, v)) for v in vistas):
            vistas.append(c)
    return vistas


def _en(chica: Caja, grande: Caja) -> bool:
    return chica != grande and grande[0] - 2 <= chica[0] and chica[2] <= grande[2] + 2 and grande[1] - 2 <= chica[1] and chica[3] <= grande[3] + 2


def periodo(caja: Caja, anios: list[tuple[int, Caja]], columnas: list[tuple[str, Caja]]) -> tuple[int, str]:
    """The year and the period a box falls in, from the headings above it."""
    medio = (caja[0] + caja[2]) / 2
    for n, a in anios:
        if a[0] - 3 <= medio <= a[2] + 3:
            suyas = [(t, c) for t, c in columnas if a[0] - 3 <= (c[0] + c[2]) / 2 <= a[2] + 3]
            for i, (tipo, c) in enumerate(suyas):
                if abs(c[0] - caja[0]) < 6 and abs(c[2] - caja[2]) < 6:
                    return n, f"{tipo} {(n - 1) * (3 if tipo == 'trimestre' else 2) + i + 1}"
            parte = (caja[2] - caja[0]) / (a[2] - a[0])
            if parte > 0.9:
                return n, "anual"
            if 0.4 < parte < 0.6 and (abs(caja[0] - a[0]) < 6 or abs(caja[2] - a[2]) < 6):
                return n, f"semestre {2 * n - (1 if abs(caja[0] - a[0]) < 6 else 0)}"
            return n, ""
    antes = [n for n, a in anios if a[2] <= medio]
    if not antes:
        raise ValueError(f"una materia fuera de los años (x {caja[0]:.0f})")
    return antes[-1], ""  # a module printed between two years


def malla(figuras: list[dict], leer, contadas: int = 0) -> list[tuple[int, str, str]]:
    """The subjects as (year, period, name). `leer` gives the text inside a box. Raises if anything does not add up."""
    cajas = _cajas(figuras)
    pies = {}  # subject's box -> its credits' box
    for c in cajas:
        dentro = [d for d in cajas if _en(d, c) and abs(d[3] - c[3]) < 4 and d[2] - d[0] > (c[2] - c[0]) * 0.9 and d[3] - d[1] < 16]
        if len(dentro) == 1 and c[3] - c[1] < 420:
            pies[c] = dentro[0]
    altos = [c[3] - c[1] for c in pies]
    for c in cajas:  # a box without the line over its credits
        if altos and c not in pies and min(altos) - 3 < c[3] - c[1] < max(altos) + 3 and not any(_en(d, c) or _en(c, d) for d in cajas) \
                and c[1] > min(p[1] for p in pies) - 3 and _creditos(leer((c[0], c[3] - 12, c[2], c[3]))) is not None:
            pies[c] = (c[0], c[3] - 12, c[2], c[3])
    materias = [c for c in pies if not any(_en(o, c) for o in pies)]
    if len(materias) < 6:
        raise ValueError(f"{len(materias)} cajas con créditos")
    arriba = min(c[1] for c in materias)
    abajo = max(c[3] for c in materias)
    cabeza = {c: leer(c) for c in cajas if c[3] < arriba + 2 and c[3] - c[1] < 40}
    anios = sorted((1 if m[1] in "Il|" else int(m[1]), c) for c, t in cabeza.items() if (m := re.match(r"A[^ ]?OS? ?([\dIl|])\b", t, re.I)))
    dobles = {n for n, c in anios if re.match(r"A[^ ]?OS ", cabeza[c], re.I)}  # "AÑOS 6 Y 7": no period can be told
    columnas = sorted(((t.lower(), c) for c, t in cabeza.items() if t.lower() in ("semestre", "trimestre")), key=lambda x: x[1][0])
    if not anios or [n for n, _ in anios] != list(range(1, len(anios) + 1)):
        raise ValueError(f"años {[n for n, _ in anios]}")
    filas, creditos = [], {}
    for c in materias:
        creditos[c] = _creditos(leer(pies[c])) or _creditos(leer(pies[c], 2))
        nombre = _nombre(leer((c[0], c[1], c[2], pies[c][1])))
        if creditos[c] is None or len(nombre) < 3:
            raise ValueError(f"caja sin leer: {nombre!r} {leer(pies[c])!r}")
        n, p = periodo(c, anios, columnas)
        filas.append((n, c[0], c[1], "" if n in dobles else p, nombre))
    # A practice printed upwards, with its credits in a box of its own below or only in the total.
    sueltas = [c for c in cajas if c not in pies and c[3] - c[1] > 100 and c[2] - c[0] < 40 and not any(_en(c, o) or _en(o, c) for o in materias)]
    for c in sueltas:
        nombre = _nombre(leer(c))
        if len(nombre) < 5:
            raise ValueError(f"caja vertical sin leer: {nombre!r}")
        n, p = periodo(c, anios, columnas)
        filas.append((n, c[0], c[1], p, nombre))
    totales = [(c, _creditos(leer(c)) or _creditos(leer(c, 2))) for c in cajas if c[1] > abajo - 2 and c[3] - c[1] < 20]
    totales = [(c, t) for c, t in totales if t is not None and not any(_en(o, c) or (o != c and o[0] >= c[0] - 2 and o[2] <= c[2] + 2) for o, _ in totales)]
    if not totales:
        raise ValueError("sin totales de créditos")
    contados = set()
    for t, total in totales:
        suyas = [c for c in materias if t[0] - 3 <= (c[0] + c[2]) / 2 <= t[2] + 3]
        contados |= set(suyas)
        if not suyas:
            if not any(abs(c[0] - t[0]) < 4 and abs(c[2] - t[2]) < 4 for c in sueltas):
                raise ValueError(f"un total de {total} sin materias")
            continue
        falta = total - sum(creditos[c] for c in suyas)
        # The printed total tells which of two readings of one box's credits is right.
        if falta and not contadas and not any((_creditos(leer(pies[c], 2)) or 0) - creditos[c] == falta for c in suyas):
            raise ValueError(f"créditos: {sum(creditos[c] for c in suyas)} y el total dice {total} (año {periodo(t, anios, columnas)})")
    if contadas and len(filas) != contadas:
        raise ValueError(f"{len(filas)} cajas leídas de {contadas}")
    if contados != set(materias):
        raise ValueError("materias sin total que las controle")
    if {n for n, *_ in filas} != {n for n, _ in anios}:
        raise ValueError("un año sin materias")
    return [(n, p, nombre) for n, _, _, p, nombre in sorted(filas) if not CUPO.match(nombre)]


def _leer_pdf(documento: Path, contadas: int = 0) -> list[tuple[int, str, str]]:
    import pdfplumber
    from PIL import Image

    with tempfile.TemporaryDirectory() as d, pdfplumber.open(documento) as pdf:
        subprocess.run(["pdftoppm", "-r", "300", "-f", "1", "-l", "1", "-png", "-singlefile", str(documento), f"{d}/p"],
                       capture_output=True, timeout=60)
        imagen = Image.open(f"{d}/p.png").convert("L")
        p = pdf.pages[0]

        def leer(c: Caja, zoom: int = 1) -> str:
            x0, y0, x1, y1 = (v * ESCALA for v in c)
            corte = imagen.crop((int(x0 + 5), int(y0 + 5), int(x1 - 5), int(y1 - 5)))
            if corte.size[0] < 10 or corte.size[1] < 10:
                return ""
            if corte.size[1] > corte.size[0] * 2.5:  # a name printed upwards
                corte = corte.rotate(-90, expand=True)
            if zoom > 1:
                corte = corte.resize((corte.size[0] * zoom, corte.size[1] * zoom), Image.LANCZOS)
            if corte.size[1] < 45 * zoom:  # one line, the credits
                lienzo = Image.new("L", (corte.size[0], corte.size[1] + 40), corte.getpixel((2, 2)))
                lienzo.paste(corte, (0, 20))
                return _ocr(lienzo, "7")
            return _ocr(corte)

        return malla(p.rects + p.curves, leer, contadas)


def _leer(carrera: str) -> tuple[str, list[tuple[int, str, str]], str]:
    pagina = _bajar(f"{SITIO}/carreras/{carrera}/")
    if pagina is None:
        return "", [], "sin pagina"
    enlaces = re.findall(r'href="([^"]+\.pdf)"[^>]*>(?:(?!</a>).)*?plan de estudios', pagina.read_text(errors="ignore"), re.S | re.I)
    leidas, url = [], ""
    for enlace in dict.fromkeys(enlaces):
        documento = _bajar(html.unescape(enlace))
        if documento is None or documento.suffix != ".pdf":
            return enlace, [], "no es un PDF"
        url = url or html.unescape(enlace)
        try:
            leidas.append(_leer_pdf(documento, SUMAS_MAL.get(carrera, 0)))
        except Exception as e:  # the career is left out and said
            return enlace, [], f"{type(e).__name__}: {e}"
    if not leidas:
        return "", [], "sin malla enlazada"
    # A page with a grid per mención: what all of them share.
    return url, corregidas(carrera, [m for m in leidas[0] if all(m in otra for otra in leidas[1:])]), ""


def escribir(destino: Path) -> None:
    filas = []
    with ProcessPoolExecutor(4) as ex:
        for (carrera, programa), (url, materias, error) in zip(CARRERAS.items(), ex.map(_leer, CARRERAS)):
            print(f"{programa[:50]:50} {max((n for n, _, _ in materias), default=0):2} años {len(materias):3} mat {error}", flush=True)
            nivel = "tecnicatura" if programa.startswith("TECNICO") else "grado"
            filas += [["CHL", CODIGO, programa, nivel, n, p, nombre, url] for n, p, nombre in materias]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    if len(sys.argv) > 2:  # only the careers named after the file
        CARRERAS = {c: CARRERAS[c] for c in sys.argv[2:]}
    escribir(Path(sys.argv[1]))
