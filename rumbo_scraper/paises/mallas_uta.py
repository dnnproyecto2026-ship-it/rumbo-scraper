"""Plans of studies of the Universidad de Tarapacá (Chile), from the grid each career's page on admision.uta.cl links ("Malla Curricular").

The second page of the PDF draws one box per subject under the headings "SEMESTRE n", with its text. A subject is the text inside a box.

    python -m rumbo_scraper.paises.mallas_uta SALIDA.tsv CARPETA     # CARPETA: <career's address>.html and .pdf, as downloaded
"""
from __future__ import annotations

import csv
import html
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

CODIGO = "80"
# The career's address on the site -> the programme as the registry names it; "-2" is the same career at the other campus (Iquique).
CARRERAS = {
    "789": "PSICOLOGIA",
    "administracion-publica": "ADMINISTRACION PUBLICA",
    "contador-auditor-contador-publico": "CONTADOR AUDITOR-CONTADOR PUBLICO",
    "derecho": "DERECHO",
    "derecho-2": "DERECHO",
    "enfermeria": "ENFERMERIA",
    "enfermeria-2": "ENFERMERIA",
    "ingenieria-civil-electrica": "INGENIERIA CIVIL ELECTRICA",
    "ingenieria-civil-en-computacion-e-informatica": "INGENIERIA CIVIL EN COMPUTACION E INFORMATICA",
    "ingenieria-civil-en-informatica": "INGENIERIA CIVIL EN INFORMATICA",
    "ingenieria-civil-industrial": "INGENIERIA CIVIL INDUSTRIAL",
    "ingenieria-civil-industrial-2": "INGENIERIA CIVIL INDUSTRIAL",
    "ingenieria-civil-mecanica": "INGENIERIA CIVIL MECANICA",
    "ingenieria-mecatronica": "INGENIERIA MECATRONICA",
    "ingenieria-comercial-c-m-en-gestion-y-comercio-exterior": "INGENIERIA COMERCIAL CON MENCION EN GESTION Y COMERCIO EXTERIOR",
    "ingenieria-comercial": "INGENIERIA COMERCIAL",
    "ingenieria-en-administracion-de-empresas": "INGENIERIA EN ADMINISTRACION DE EMPRESAS",
    "ingenieria-en-informacion-y-control-de-gestion": "INGENIERIA EN INFORMACION Y CONTROL DE GESTION",
    "ingenieria-industrial": "INGENIERIA INDUSTRIAL",
    "kinesiologia-y-rehabilitacion": "KINESIOLOGIA Y REHABILITACION",
    "kinesiologia-y-rehabilitacion-2": "KINESIOLOGIA Y REHABILITACION",
    "licenciatura-en-ingles": "LICENCIATURA EN INGLES",
    "medicina": "MEDICINA",
    "nutricion-y-dietetica": "NUTRICION Y DIETETICA",
    "nutricion-y-dietetica-2": "NUTRICION Y DIETETICA",
    "obstetricia-y-puericultura": "OBSTETRICIA Y PUERICULTURA",
    "pedagogia-en-castellano-y-comunicacion": "PEDAGOGIA EN CASTELLANO Y COMUNICACION",
    "pedagogia-en-educacion-basica": "PEDAGOGIA EN EDUCACION BASICA",
    "pedagogia-en-educacion-diferencial": "PEDAGOGIA EN EDUCACION DIFERENCIAL",
    "pedagogia-en-historia-geografia-y-ciencias-sociales": "PEDAGOGIA EN HISTORIA, GEOGRAFIA Y CIENCIAS SOCIALES",
    "quimica-y-farmacia": "QUIMICA Y FARMACIA",
    "quimico-laboratorista": "QUIMICO LABORATORISTA",
    "sociologia": "SOCIOLOGIA",
    "tecnologia-medica-en-imagenologia-y-fisica-medica": "TECNOLOGIA MEDICA EN IMAGENOLOGIA Y FISICA MEDICA",
    "tecnologia-medica-en-laboratorio-clinico-y-medicina-transfusional": "TECNOLOGIA MEDICA EN LABORATORIO CLINICO Y MEDICINA TRANSFUSIONAL",
    "tecnologia-medica-en-oftalmologia-y-optometria": "TECNOLOGIA MEDICA EN OFTALMOLOGIA Y OPTOMETRIA",
}
# Grids with two subjects in the height of one box. In Ingeniería Civil Electrónica the half boxes are its two "planes variables": not read.
MEDIAS = {"ingenieria-civil-mecanica", "ingenieria-mecatronica"}
ERRATAS = {"Analísis": "Análisis", "Cáculo": "Cálculo", "Electromagnetísmo": "Electromagnetismo", "Estadísitica": "Estadística", "Fisíco": "Físico",
           "Grámatica": "Gramática", "Fisiologíca": "Fisiológica", "Especialidades Medicas": "Especialidades Médicas", "Compartimiento Organizacional": "Comportamiento Organizacional"}
NO_SON = re.compile(r"\belectiv[oa]s?\b|\boptativ[oa]s?\b|^formaci[oó]n general|^E\.F\.[GP]\.", re.I)


MARCAS = {"C", "M", "Y", "K", "CM", "MY", "CY", "CMY"}  # the printer's colour marks
NOTA = re.compile(r"^(\*|Hasta el|Los y las postulantes|Perfil de)")


def cajas_de(figuras: list[dict], alto: float = 16) -> list[tuple[float, float, float, float]]:
    vistas: list[tuple[float, float, float, float]] = []
    for f in figuras:
        c = (f["x0"], f["top"], f["x1"], f["bottom"])
        if c[2] - c[0] > 30 and alto < c[3] - c[1] < 70 and not any(all(abs(a - b) < 3 for a, b in zip(c, v)) for v in vistas):
            vistas.append(c)
    # A subject of two semesters is drawn as two boxes that touch or overlap.
    unidas: list[tuple[float, float, float, float]] = []
    for c in sorted(vistas):
        toca = next((u for u in unidas if abs(u[1] - c[1]) < 2 and abs(u[3] - c[3]) < 2 and c[0] < u[2] + 1.5), None)
        if toca:
            unidas[unidas.index(toca)] = (toca[0], toca[1], c[2], toca[3])
        else:
            unidas.append(c)
    return unidas


def malla_de(palabras: list[dict], figuras: list[dict], alto: float = 16) -> list[tuple[int, int, str]]:
    """(first semester, last semester, subject as printed). Raises if a word under the headings is left out of the boxes, or a box out of the semesters."""
    cabezas: dict[tuple[int, int], tuple[float, float]] = {}
    for i, a in enumerate(palabras):
        if a["text"].upper() == "SEMESTRE":
            siguen = [q["text"] for q in palabras[i + 1:i + 4] if abs(q["top"] - a["top"]) < 3]
            if siguen and siguen[0].isdigit():
                doble = len(siguen) == 3 and siguen[1] == "y" and siguen[2].isdigit()  # "SEMESTRE 11 y 12"
                ultima = palabras[i + (3 if doble else 1)]
                cabezas[int(siguen[0]), int(siguen[2 if doble else 0])] = ((a["x0"] + ultima["x1"]) / 2, a["bottom"])
    corridos = [n for par in sorted(cabezas) for n in range(par[0], par[1] + 1)]
    if corridos != list(range(1, len(corridos) + 1)) or len(corridos) < 4:
        raise ValueError(f"semestres {corridos}")
    arriba = max(y for _, y in cabezas.values())
    renglon = {}
    for p in palabras:
        renglon.setdefault(round(p["top"]), []).append(p)
    abajo = min((y for y, r in renglon.items() if y > arriba and NOTA.match(" ".join(p["text"] for p in r if p["text"] not in MARCAS))), default=1e9)
    cajas = [c for c in cajas_de(figuras, alto) if arriba - 2 < c[1] and c[3] < abajo + 12]
    dentro: dict[tuple, list[dict]] = {}
    sueltas = []
    for p in palabras:
        x, y = (p["x0"] + p["x1"]) / 2, (p["top"] + p["bottom"]) / 2
        if not arriba + 1 < y < abajo - 1 or not p.get("upright", True):
            continue
        suya = [c for c in cajas if c[0] - 3 <= x <= c[2] + 3 and c[1] - 3 <= y <= c[3] + 3]
        if suya:
            dentro.setdefault(min(suya, key=lambda c: abs((c[1] + c[3]) / 2 - y) + abs((c[0] + c[2]) / 2 - x)), []).append(p)
        elif p["text"] not in MARCAS:
            sueltas.append(p["text"])
    if sueltas:
        raise ValueError(f"palabras fuera de las cajas: {' '.join(sueltas)[:120]}")
    filas = []
    for c, suyas in dentro.items():
        renglones: list[list[dict]] = []
        for p in sorted(suyas, key=lambda p: p["top"]):
            if renglones and abs(renglones[-1][0]["top"] - p["top"]) < 2.5:
                renglones[-1].append(p)
            else:
                renglones.append([p])
        texto = " ".join(p["text"] for r in renglones for p in sorted(r, key=lambda p: p["x0"]))
        if texto.startswith("*") or texto.startswith("Evaluación Intermedia"):  # a note of the grid; an exam between semesters
            continue
        propias = [k for k, (x, _) in cabezas.items() if c[0] < x < c[2]]
        medio = (c[0] + c[2]) / 2
        if not propias or len(propias) == 1 and abs(cabezas[propias[0]][0] - medio) > 14:
            raise ValueError(f"una caja entre semestres: {texto[:60]}")
        filas.append((min(propias)[0], max(propias)[1], c[1], texto))
    if {n for a, b, *_ in filas for n in range(a, b + 1)} != set(corridos):
        raise ValueError("un semestre vacío")
    return [(a, b, t) for a, b, _, t in sorted(filas)]


def palabras_de(documento: Path) -> list[list[dict]]:
    """The words of each page. pdftotext's: pdfplumber takes apart the names set with their letters spaced."""
    crudo = subprocess.run(["pdftotext", "-bbox", str(documento), "-"], capture_output=True, text=True, errors="replace", timeout=60).stdout
    paginas = []
    for pagina in crudo.split("<page ")[1:]:
        palabras: list[dict] = []
        for x0, y0, x1, y1, t in re.findall(r'xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*?)</word>', pagina):
            p = {"x0": float(x0), "top": float(y0), "x1": float(x1), "bottom": float(y1), "text": html.unescape(t)}
            if not any(q["text"] == p["text"] and abs(q["x0"] - p["x0"]) < 1 and abs(q["top"] - p["top"]) < 1 for q in palabras):
                palabras.append(p)
        # The vertical bands ("LICENCIATURA EN ENFERMERÍA"): the long words are taller than wide, the short ones share their column.
        bandas = [p for p in palabras if len(p["text"]) > 3 and p["bottom"] - p["top"] > 1.5 * (p["x1"] - p["x0"])]
        for p in palabras:
            p["upright"] = not any(abs(p["x0"] - b["x0"]) < 1 and abs(p["x1"] - b["x1"]) < 1 for b in bandas)
        paginas.append(palabras)
    return paginas


def leer(documento: Path) -> list[tuple[int, int, str]]:
    import pdfplumber

    for n, palabras in enumerate(palabras_de(documento)):
        if any(w["text"].upper() == "SEMESTRE" for w in palabras):
            with pdfplumber.open(documento) as pdf:
                return malla_de(palabras, pdf.pages[n].rects + pdf.pages[n].curves, 9 if documento.stem in MEDIAS else 16)
    raise ValueError("sin texto")


def _intento(ruta: Path) -> list[tuple[int, int, str]] | str:
    try:
        return leer(ruta)
    except Exception as e:  # the career is left out and said
        return f"{type(e).__name__} {e}"


def nombre(impreso: str) -> str:
    texto = re.sub(r"\bl(?=[bcdfghjklmnpqrstvwxyz])", "I", " ".join(unicodedata.normalize("NFKC", impreso).split()))  # an "I" set as a lower-case "l"
    texto = re.sub(r"\*+$| \(\d+ semanas\)$", "", texto)
    for mal, bien in ERRATAS.items():
        texto = texto.replace(mal, bien)
    return texto


def main(destino: str, carpeta: Path) -> None:
    from concurrent.futures import ProcessPoolExecutor

    rutas = [carpeta / f"{c}.pdf" for c in CARRERAS]
    with ProcessPoolExecutor(3) as ex:
        leidas = dict(zip(CARRERAS, ex.map(_intento, rutas)))
    filas = []
    for carrera, programa in CARRERAS.items():
        malla = leidas[carrera]
        otra = leidas.get(f"{carrera}-2")
        sedes = {"Arica": malla, "Iquique": otra} if otra is not None and otra != malla else {"": malla}
        if isinstance(malla, str) or carrera.endswith("-2"):
            print(f"{carrera}: {malla if isinstance(malla, str) else 'la otra sede'}")
            continue
        if any(isinstance(m, str) for m in sedes.values()):
            print(f"{carrera}: {otra}")
            continue
        for sede, suya in sedes.items():
            pagina = carpeta / f"{carrera}{'-2' if sede == 'Iquique' else ''}.html"
            url = re.search(r'href="([^"]*malla[^"]*\.pdf)"', pagina.read_text(errors="ignore"), re.I)[1]
            vistas = set()
            for s, hasta, impreso in suya:
                materia = nombre(impreso)
                if (s + 1) // 2 != (hasta + 1) // 2:
                    raise ValueError(f"{programa}: {materia} en dos años")
                if materia not in vistas and not NO_SON.search(materia):
                    vistas.add(materia)
                    filas.append(["CHL", CODIGO, programa, "grado", (s + 1) // 2, f"semestre {s}" if hasta == s else "anual", materia, url, "", sede])
            print(f"{programa[:60]:60} {sede:8} {len(vistas)}")
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url modalidad sede".split())
        escritor.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
