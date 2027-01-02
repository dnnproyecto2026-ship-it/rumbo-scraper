"""Plans of studies of Universidad de Antofagasta (Chile), from the leaflet PDF each career's page links.

    python -m rumbo_scraper.paises.mallas_uantof SALIDA.tsv

writes the rows `planes cargar` reads. The leaflet prints its grid turned 90 degrees: a red band with "SEMESTRE 01"… and, below,
a coloured bar along each subject. The words are taken from `pdftotext -bbox` (the letters are spaced, and it joins them) and
turned back; a word belongs to the bar it stands under. A grid is taken only if its semesters run 1..N, none is empty, every
bar has a name and a semester, and no word of the grid is left over but the notes in `NOTAS`. Electives' slots are not subjects.
"""
from __future__ import annotations

import csv
import html
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar

SITIO = "https://www.uantof.cl"
CODIGO = "73"
# The page's career -> the programme as the registry names it.
CARRERAS = {
    "administracion-publica": "ADMINISTRACION PUBLICA", "artes-escenicas": "ARTES ESCENICAS", "artes-musicales": "MUSICA",
    "biologia-marina": "BIOLOGIA MARINA", "bioquimica": "BIOQUIMICA", "derecho": "DERECHO",
    "diseno-grafico-con-mencion-en-diseno-estrategico": "DISEÑO GRAFICO MENCION DISEÑO ESTRATEGICO", "enfermeria": "ENFERMERIA",
    "fonoaudiologia": "FONOAUDIOLOGIA", "ingenieria-civil-electrica": "INGENIERIA CIVIL ELECTRICA",
    "ingenieria-civil-en-geomensura-y-geomatica": "INGENIERIA CIVIL EN GEOMENSURA Y GEOMATICA",
    "ingenieria-civil-en-minas": "INGENIERIA CIVIL EN MINAS",
    "ingenieria-civil-en-procesos-de-minerales": "INGENIERIA CIVIL EN PROCESOS MINERALES",
    "ingenieria-civil-industrial": "INGENIERIA CIVIL INDUSTRIAL", "ingenieria-civil-mecanica": "INGENIERIA CIVIL MECANICA",
    "ingenieria-comercial-con-mencion-en-negocios-mineros": "INGENIERIA COMERCIAL MENCION NEGOCIOS MINEROS",
    "kinesiologia": "KINESIOLOGIA",
    "licenciatura-en-ciencias-mencion-fisica-y-astrofisica": "LICENCIATURA EN CIENCIA, MENCION FISICA Y ASTROFISICA",
    "medicina": "MEDICINA", "nutricion-y-dietetica": "NUTRICION Y DIETETICA", "obstetricia": "OBSTETRICIA Y PUERICULTURA",
    "odontologia": "ODONTOLOGIA",
    "pedagogia-en-biologia-y-ciencias-naturales": "PEDAGOGIA EN BIOLOGIA Y CIENCIAS NATURALES",
    "pedagogia-en-educacion-basica-con-menciones": "PEDAGOGIA EN EDUCACION BASICA MENCIONES EN LENGUAJE Y COMUNICACION Y MATEMATICA",
    "pedagogia-en-educacion-parvularia-con-mencion-en-necesidades-educativas-especiales":
        "PEDAGOGIA EN EDUCACION PARVULARIA MENCION NECESIDADES EDUCATIVAS ESPECIALES",
    "pedagogia-en-ingles": "PEDAGOGIA EN INGLES PARA EDUCACION BASICA Y MEDIA",
    "pedagogia-en-lenguaje-y-comunicacion": "PEDAGOGIA EN LENGUAJE Y COMUNICACION", "pedagogia-en-matematica": "PEDAGOGIA EN MATEMATICA",
    "psicologia": "PSICOLOGIA", "quimica-y-farmacia": "QUIMICA Y FARMACIA", "tecnologia-medica": "TECNOLOGIA MEDICA",
    "terapia-ocupacional": "TERAPIA OCUPACIONAL", "trabajo-social": "TRABAJO SOCIAL",
}
CUPO = re.compile(r"(asignatura )?(electiv|optativ)|asignaturas? de (menci|formaci[oó]n (integral|profesional)$)|EFI$", re.I)
SIGLA = re.compile(r"[ -]*(\((AFI|AH|AT|AG|EFP|EFI|CI)\)|\bAFI$)")  # the kind of subject, printed after its name
# Misprints of the leaflets, put right.
ERRATAS = {
    "Anatmía": "Anatomía", "incial": "inicial", "Apredizaje": "Aprendizaje", "Recuersos": "Recursos", "Geneneral": "General",
    "Evaluaión": "Evaluación", "Métodogía": "Metodología", "Métodología": "Metodología", "Practiva": "Práctica", "Práctiva": "Práctica",
    "Sociedade": "Sociedades", "Profundizaciónal": "Profundización al", "Profundizaciónde": "Profundización de",
    "Transtornos": "Trastornos", "laComun": "la Comun", "Porpouses": "Purposes", "Fundamento Sociológicos": "Fundamentos Sociológicos",
    "Ecuación Diferenciales": "Ecuaciones Diferenciales", "Póliticas": "Políticas", "Políticas Publicas": "Políticas Públicas",
    "Estrategías": "Estrategias", "Estrategía": "Estrategia", "Matématicas": "Matemáticas", "Ánalisis": "Análisis", "Cliníca": "Clínica",
    "Didactica": "Didáctica", "Escenicas": "Escénicas", "Parvulo": "Párvulo", "Pedagògicas": "Pedagógicas", "Solidos": "Sólidos",
    "Patologica": "Patológica", "Metalurgico": "Metalúrgico", "Practica Clinica": "Práctica Clínica", "Lingüistica": "Lingüística",
    "Artistico": "Artístico", "Contemporanea": "Contemporánea", "Compañia": "Compañía", "Macro Economica": "Macroeconómica",
    "Sociocientifica": "Sociocientífica", "Ciudadania": "Ciudadanía", "Practica Profesional": "Práctica Profesional", "Didác y": "Didác. y", "Intenado": "Internado",
}
# The words printed next to the grid that are not subjects: the notes, the colours' legend and the degrees of the exits.
NOTAS = set("""(*) Malla curricular sujeta a modificaciones *Las carreras de pregrado acreditación no obligatoria sólo podrán volver
acreditarse partir del año 2025. Asignaturas Formación Básica Básicas Profesional la Carrera Técnico en Administración Pública Licenciado
Ciencias Comunicación Visual Disciplinar LICENCIATURA EN CIENCIAS""".split())


def _palabras(documento: Path, pagina: int, alto: float) -> list[dict]:
    """The page's words turned back: `x0`, `x1` along the band of semesters, `y` across it. Text printed twice counts once."""
    salida = subprocess.run(["pdftotext", "-bbox", "-f", str(pagina), "-l", str(pagina), str(documento), "-"],
                            capture_output=True, text=True, timeout=60).stdout
    palabras, vistas = [], set()
    for a in re.finditer(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*?)</word>', salida):
        x0, y0, x1, y1 = map(float, a.groups()[:4])
        clave = (round(x0 / 3), round(y0 / 3), a[5])
        if clave not in vistas:
            vistas.add(clave)
            palabras.append({"text": html.unescape(a[5]), "x0": alto - y1, "x1": alto - y0, "y": (x0 + x1) / 2, "alto": x1 - x0})
    return palabras


def _renglon(palabras: list[dict]) -> str:
    """A line's text; one whose letters are so spaced that each came as a word is put together by its gaps."""
    if len(palabras) < 4 or sum(len(p["text"]) == 1 for p in palabras) < len(palabras) * 0.8:
        return " ".join(p["text"] for p in palabras)
    huecos = [b["x0"] - a["x1"] for a, b in zip(palabras, palabras[1:])]
    corte = sorted(huecos)[len(huecos) // 2] + 0.18 * palabras[0]["alto"]
    return palabras[0]["text"] + "".join((" " if h > corte else "") + p["text"] for h, p in zip(huecos, palabras[1:]))


def _nombre(palabras: list[dict]) -> str:
    renglones: list[list[dict]] = []
    for p in sorted(palabras, key=lambda p: p["y"]):
        if renglones and p["y"] - renglones[-1][0]["y"] < 4:
            renglones[-1].append(p)
        else:
            renglones.append([p])
    nombre = " ".join(_renglon(sorted(r, key=lambda p: p["x0"])) for r in renglones)
    nombre = nombre.replace("ﬁ", "fi").replace("ﬂ", "fl")
    nombre = re.sub(r"(?<=\w)f (?=[ií])", "f", nombre)  # "Filosof ía": the ligature leaves a gap
    nombre = re.sub(r"(?<=[a-záéíóúñ])- (?=[a-záéíóúñ])", "", nombre)
    nombre = re.sub(r"\b(\w*[cC]u|[Aa]du|A|[Dd]ificu|[Mm]u)l (?=t[a-z])", r"\1l", nombre)  # and so does "lt"
    nombre = SIGLA.sub("", nombre).strip()
    nombre = re.sub(r"(?<= )Il$", "II", re.sub(r"(?<= )ll$", "II", re.sub(r"(?<= )l$", "I", nombre)))
    for mal, bien in ERRATAS.items():
        nombre = re.sub(rf"\b{mal}\b", bien, nombre)
    return nombre


def _semestres(palabras: list[dict]) -> list[tuple[tuple[int, ...], float, float]]:
    """The headings: the semesters each names, its centre and its height on the page (Medicina has a second band)."""
    cabezas = {}
    for p in palabras:
        if p["text"].upper() in ("SEMESTRE", "SEMESTRES"):
            resto = sorted((q for q in palabras if abs(q["y"] - p["y"]) < 3 and 0 < q["x0"] - p["x1"] < 45), key=lambda q: q["x0"])
            if m := re.match(r"(\d+)(?: Y (\d+))?(?!\d)", " ".join(q["text"] for q in resto)):
                cabezas[tuple(int(n) for n in m.groups() if n)] = ((p["x0"] + resto[2 if m[2] else 0]["x1"]) / 2, p["y"])
    return sorted((ns, x, y) for ns, (x, y) in cabezas.items())


def _suyos(barra: tuple[float, float, float, float], cabezas: list[tuple[tuple[int, ...], float, float]]) -> tuple[int, ...]:
    banda = max((y for _, _, y in cabezas if y < barra[0]), default=0)
    aqui = [(ns, x) for ns, x, y in cabezas if abs(y - banda) < 6]
    justos = [n for ns, x in aqui if barra[2] - 3 <= x <= barra[3] + 3 for n in ns]
    if justos or not aqui:
        return tuple(sorted(justos))
    ns, _ = min(aqui, key=lambda c: abs(c[1] - (barra[2] + barra[3]) / 2))
    return ns if len(ns) > 1 else ()  # a heading of two semesters stands over several columns


def malla(palabras: list[dict], barras: list[tuple[float, float, float, float]]) -> list[tuple[tuple[int, ...], str]]:
    """The subjects with the semesters each covers. `barras`: y0, y1 (its thickness), x0, x1 (its length). Raises if anything is off."""
    cabezas = _semestres(palabras)
    todos = [n for ns, _, _ in cabezas for n in ns]
    if len(cabezas) < 2 or sorted(todos) != list(range(1, len(todos) + 1)):
        raise ValueError(f"encabezados {todos}")
    dentro: dict[tuple, list[dict]] = {b: [] for b in barras}
    primera, ultima = min(b[1] for b in barras), max(b[1] for b in barras)
    sueltas = []
    bandas = {round(y) for _, _, y in cabezas}
    for p in sorted(palabras, key=lambda p: p["x0"]):
        if any(abs(p["y"] - y) < 4 for y in bandas):
            continue
        medio = (p["x0"] + p["x1"]) / 2
        suyas = [b for b in barras if 0 < p["y"] - b[1] + 1 < 37 and b[2] - 1.5 <= medio <= b[3] + 1.5]
        if suyas:
            dentro[max(suyas, key=lambda b: b[1])].append(p)
        elif primera - 2 < p["y"] < ultima + 34 and p["text"] not in NOTAS:
            # A name wider than its bar: the word goes with the one before it in its line.
            antes = [(p["x0"] - q["x1"], b) for b, qs in dentro.items() for q in qs if abs(q["y"] - p["y"]) < 1 and -1 < p["x0"] - q["x1"] < 5]
            if antes:
                dentro[min(antes)[1]].append(p)
            else:
                sueltas.append(p["text"])
    if sueltas:
        raise ValueError(f"palabras sueltas: {' '.join(sueltas)[:80]}")
    filas = []
    for b, suyas in dentro.items():
        if not suyas and any(o != b and dentro[o] and abs(o[1] - b[1]) < 8 and o[2] < b[3] and b[2] < o[3] for o in dentro):
            continue  # a bar drawn twice
        nombre = _nombre(suyas)
        ns = _suyos(b, cabezas)
        if not nombre or not ns:
            raise ValueError(f"barra sin {'semestre: ' + nombre if nombre else f'nombre {b}'}")
        filas.append((ns, b[1], nombre))
    if {n for ns, _, _ in filas for n in ns} != set(todos):
        raise ValueError("un semestre sin materias")
    return [(ns, n) for ns, _, n in sorted(filas) if not CUPO.match(n)]


def _leer(carrera: str) -> tuple[str, list[tuple[tuple[int, ...], str]], str]:
    import pdfplumber

    pagina = _bajar(f"{SITIO}/carreras/{carrera}/")
    if pagina is None:
        return "", [], "sin pagina"
    enlaces = re.findall(r'href="([^"]+\.pdf)"[^>]*>(?:(?!</a>).)*?malla', pagina.read_text(errors="ignore"), re.S | re.I)
    if len(set(enlaces)) != 1:
        return "", [], f"{len(set(enlaces))} mallas enlazadas"
    url = html.unescape(enlaces[0])
    documento = _bajar(url)
    if documento is None or documento.suffix != ".pdf":
        return url, [], "no es un PDF"
    try:
        with pdfplumber.open(documento) as pdf:
            for i, p in enumerate(pdf.pages, 1):
                palabras = _palabras(documento, i, float(p.height))
                if len(_semestres(palabras)) < 2:
                    continue
                barras = {(round(f["x0"], 1), round(f["x1"], 1), round(p.height - f["bottom"], 1), round(p.height - f["top"], 1))
                          for f in p.rects + p.curves if 1.5 < f["width"] < 6 and 40 < f["height"] < 800}
                return url, malla(palabras, sorted(barras)) if barras else [], ""
    except Exception as e:  # a damaged file or a grid that does not add up: the career is left out and said
        return url, [], f"{type(e).__name__}: {e}"
    return url, [], "sin grilla"


def escribir(destino: Path) -> None:
    filas = []
    with ProcessPoolExecutor(4) as ex:
        for (carrera, programa), (url, materias, error) in zip(CARRERAS.items(), ex.map(_leer, CARRERAS)):
            print(f"{programa[:50]:50} {max((n for s, _ in materias for n in s), default=0):2} sem {len(materias):3} mat {error}")
            filas += [["CHL", CODIGO, programa, "grado", (s[0] + 1) // 2, f"semestre {s[0]}" if len(s) == 1 else "anual", nombre, url]
                      for s, nombre in materias]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
