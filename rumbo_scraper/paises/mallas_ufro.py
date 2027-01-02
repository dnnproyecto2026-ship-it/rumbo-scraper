"""Plans of studies of Universidad de La Frontera (Chile), from the grid (PDF) each career's admission page links.

    python -m rumbo_scraper.paises.mallas_ufro SALIDA.tsv

writes the rows `planes cargar` reads. The grid has a column per level ("NIVEL 5", a semester), and a subject is a grey box with its
credits ("SCT: 6") in the box under it. A grid is taken only if every credits' box has its subject, no word of the grid is left
outside the boxes and the credits add up to the printed total. The slots of electives, the extracurricular activities and the exam
of English are not subjects. A PDF with a page per mención gives what all of them share.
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

SITIO = "https://admision.ufro.cl"
CODIGO = "76"
CARRERAS = {
    "agronomia": "AGRONOMIA", "bachillerato-en-ciencias-sociales": "BACHILLERATO EN CIENCIAS SOCIALES", "bioquimica": "BIOQUIMICA",
    "biotecnologia": "BIOTECNOLOGIA", "contador-publico-y-auditor": "CONTADOR PUBLICO Y CONTADOR AUDITOR", "derecho": "DERECHO",
    "enfermeria": "ENFERMERIA", "fonoaudiologia": "FONOAUDIOLOGIA", "ingenieria-civil": "INGENIERIA CIVIL",
    "ingenieria-civil-ambiental": "INGENIERIA CIVIL AMBIENTAL", "ingenieria-civil-electrica": "INGENIERIA CIVIL ELECTRICA",
    "ingenieria-civil-electronica": "INGENIERIA CIVIL ELECTRONICA",
    "ingenieria-civil-en-biotecnologia": "INGENIERIA CIVIL EN BIOTECNOLOGIA", "ingenieria-civil-fisica": "INGENIERIA CIVIL FISICA",
    "ingenieria-civil-industrial": "INGENIERIA CIVIL INDUSTRIAL", "ingenieria-civil-informatica": "INGENIERIA CIVIL INFORMATICA",
    "ingenieria-civil-matematica": "INGENIERIA CIVIL MATEMATICA", "ingenieria-civil-mecanica": "INGENIERIA CIVIL MECANICA",
    "ingenieria-civil-quimica": "INGENIERIA CIVIL QUIMICA", "ingenieria-civil-telematica": "INGENIERIA CIVIL TELEMATICA",
    "ingenieria-comercial": "INGENIERIA COMERCIAL", "ingenieria-en-construccion": "INGENIERIA EN CONSTRUCCION",
    "ingenieria-en-recursos-naturales": "INGENIERIA EN RECURSOS NATURALES", "ingenieria-informatica": "INGENIERIA INFORMATICA",
    "kinesiologia": "KINESIOLOGIA", "nutricion-y-dietetica": "NUTRICION Y DIETETICA",
    "obstetricia-y-puericultura": "OBSTETRICIA Y PUERICULTURA", "odontologia": "ODONTOLOGIA",
    "pedagogia-en-castellano-y-comunicacion": "PEDAGOGIA EN CASTELLANO Y COMUNICACION",
    "pedagogia-en-ciencias-mencion-biologia-quimica-o-fisica": "PEDAGOGIA EN CIENCIAS MENCION BIOLOGIA, QUIMICA O FISICA",
    "pedagogia-en-educacion-diferencial": "PEDAGOGIA EN EDUCACION DIFERENCIAL",
    "pedagogia-en-educacion-fisica-deportes-y-recreacion": "PEDAGOGIA EN EDUCACION FISICA, DEPORTES Y RECREACION",
    "pedagogia-en-ingles": "PEDAGOGIA EN INGLES", "pedagogia-en-matematica": "PEDAGOGIA EN MATEMATICAS", "periodismo": "PERIODISMO",
    "quimica-y-farmacia": "QUIMICA Y FARMACIA", "sociologia": "SOCIOLOGIA",
    "tecnologia-medica": "TECNOLOGIA MEDICA", "terapia-ocupacional": "TERAPIA OCUPACIONAL", "trabajo-social": "TRABAJO SOCIAL",
}
# Left out: Medicina, whose internships come as a list, and Plan Común Ingeniería Civil, which has no grid of its own.
CUPO = re.compile(r"(\w+ )?(electiv|optativ)|actividades extracurriculares|examen (de )?suf|bachiller en ", re.I)
ERRATAS = {"Riego, Drenaje Ingeniería y Topografía Genética": "Ingeniería Genética",  # a hidden text under the one seen
           "Riego, Drenaje Riego, Drenaje y Topografía y Topografía": "Riego, Drenaje y Topografía",  # printed twice
           "al Diseño Ingeniería": "al Diseño de Ingeniería",  # its "de" is drawn in a box of its own
           "Aministración": "Administración", "Indviduo": "Individuo", "Enérgética": "Energética", "Agrícola ÁgrÍcola": "Agrícola",
           "Principante": "Principiante", "Planta- Micro": "Planta-Micro", "Funcionas": "Funciones", "Atención Primeria": "Atención Primaria",
           "Ginecologia": "Ginecología", "Parton, Recien": "Parto, Recién", "Aliemantaación y Nutrivión": "Alimentación y Nutrición",
           "Ec. Diferenciales": "Ecuaciones Diferenciales", "Fund. Ing. en": "Fundamentos de Ingeniería en"}  # misprints and abbreviations
Caja = tuple[float, float, float, float]


def _nombre(palabras: list[dict]) -> str:
    renglones: list[list[dict]] = []
    for p in sorted(palabras, key=lambda p: (p["top"], p["x0"])):
        if renglones and abs(renglones[-1][0]["top"] - p["top"]) < 2:
            renglones[-1].append(p)
        else:
            renglones.append([p])
    texto = ""
    for r in renglones:
        linea = " ".join(p["text"] for p in sorted(r, key=lambda p: p["x0"]))
        texto = texto[:-1] + linea if re.search(r"[a-zñáéíóú]-$", texto) and linea[:1].islower() else f"{texto} {linea}"
    texto = re.sub(r"\s*\*+", "", texto).strip()
    texto = re.sub(r"(?<=\w) SCT: ?\d+$", "", texto) if "Inglés" in texto else texto
    texto = re.sub(r"\b[VI]*i[iVI]+\b", lambda m: m[0].upper(), texto)
    for mal, bien in ERRATAS.items():
        texto = re.sub(rf"\b{mal}\b", bien, texto)
    return texto


def _palabras(documento: Path, pagina: int) -> list[dict]:
    salida = subprocess.run(["pdftotext", "-bbox", "-f", str(pagina), "-l", str(pagina), str(documento), "-"], capture_output=True, timeout=60)
    palabras = []
    for x0, y0, x1, y1, t in re.findall(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*?)</word>',
                                        salida.stdout.decode(errors="ignore")):
        x0, y0, x1, y1 = float(x0), float(y0), float(x1), float(y1)
        if any(p["text"] == t and abs(p["x0"] - x0) < 1 and abs(p["top"] - y0) < 1 for p in palabras):  # printed twice
            continue
        texto = html.unescape(t).replace("ﬁ", "fi").replace("ﬂ", "fl")
        palabras.append({"text": texto, "x0": x0, "x1": x1, "top": y0, "bottom": y1, "upright": len(texto) < 4 or x1 - x0 > (y1 - y0) * 0.8})
    # The short words of a text printed upwards are known by the long ones over or under them.
    ejes = [(p["x0"] + p["x1"]) / 2 for p in palabras if not p["upright"]]
    for p in palabras:
        p["upright"] = p["upright"] and not (len(p["text"]) < 4 and any(abs(e - (p["x0"] + p["x1"]) / 2) < 4 for e in ejes))
    return palabras


def malla(palabras: list[dict], figuras: list[dict]) -> list[tuple[tuple[int, ...], str]]:
    """The page's subjects as (levels, name). Raises if any credits, word or level is left over."""
    niveles = []
    for a, b in zip(palabras, palabras[1:]):
        if a["text"] == "NIVEL" and b["text"].isdigit():
            niveles.append((int(b["text"]), (a["x0"] + b["x1"]) / 2, a["bottom"]))
    niveles.sort()
    if [n for n, *_ in niveles] != list(range(1, len(niveles) + 1)) or len(niveles) < 2:
        raise ValueError(f"niveles {[n for n, *_ in niveles]}")
    arriba = max(b for *_, b in niveles)
    cajas = []
    for f in figuras:
        c = (f["x0"], f["top"], f["x1"], f["bottom"])
        if 28 < c[2] - c[0] < 106 and 5 < c[3] - c[1] < 250 and c[1] > arriba - 3 and not any(all(abs(x - y) < 2 for x, y in zip(c, v)) for v in cajas):
            cajas.append(c)
    dentro: dict[Caja, list[dict]] = {c: [] for c in cajas}
    sueltas = []
    for p in palabras:
        x, y = (p["x0"] + p["x1"]) / 2, (p["top"] + p["bottom"]) / 2
        suyas = [c for c in cajas if c[0] - 1 <= x <= c[2] + 1 and c[1] - 1 <= y <= c[3] + 1]
        if suyas:
            dentro[min(suyas, key=lambda c: (c[2] - c[0]) * (c[3] - c[1]))].append(p)
        else:
            sueltas.append(p)
    for c in [c for c, ps in dentro.items() if sum(p["text"].startswith("SCT:") for p in ps) == 2]:  # one drawing for two subjects
        for d in [d for d in dentro if abs(d[0] - c[0]) < 3 and abs(d[2] - c[2]) < 3 and -3 < c[1] - d[3] < 5] + [c]:
            medio, ps = (d[0] + d[2]) / 2, dentro.pop(d)
            dentro[(d[0], d[1], medio - 1, d[3])] = [p for p in ps if (p["x0"] + p["x1"]) / 2 < medio]
            dentro[(medio + 1, d[1], d[2], d[3])] = [p for p in ps if (p["x0"] + p["x1"]) / 2 >= medio]
    creditos, nombres, total = {}, {}, None
    for c, ps in dentro.items():
        t = _nombre(ps)
        if m := re.match(r"(?:SCT|Hrs):? ?(\d+)(?:\+(\d+)| \d+)?$", t):
            creditos[c] = int(m[1]) + int(m[2] or 0)
        elif re.match(r"SCT:?$", t):  # the number is not printed
            creditos[c] = 0
        elif m := re.match(r"SCT Totales:? ?(\d+)$", t):
            total = int(m[1])
        elif t and "Totales" not in t and t != "de":
            nombres[c] = t
    filas, usados = [], set()
    for c, nombre in nombres.items():
        nombre = "Examen de Suficiencia Inglés" if re.match("Examen(de)?Suficiencia", nombre.replace(" ", "")) else nombre
        pie = [d for d in creditos if abs(d[0] - c[0]) < 5 and abs(d[2] - c[2]) < 5 and d[1] > c[1] + 5 and -12 < d[1] - c[3] < 5]
        usados |= set(pie)
        if CUPO.match(nombre):  # these may be drawn anywhere
            continue
        suyos = tuple(n for n, x, _ in niveles if c[0] < x < c[2])
        cerca = min(niveles, key=lambda v: abs(v[1] - (c[0] + c[2]) / 2))
        if "Inglés" in nombre:  # the modules of English are drawn under the grid
            suyos = suyos[:1] or (cerca[0],)
        elif not suyos and abs(cerca[1] - (c[0] + c[2]) / 2) < 25:
            suyos = (cerca[0],)
        if not suyos or (len(suyos) == 2 and suyos[0] % 2 == 0) or len(suyos) > 2:
            raise ValueError(f"niveles {suyos}: {nombre}")
        filas.append((suyos, c[1], re.sub(r"^Nivel (?=Inglés)| \((?:[A-Z]\.)+\)$", "", nombre)))
    if set(creditos) != usados:
        raise ValueError("créditos sin materia: " + str([tuple(round(x) for x in c) for c in set(creditos) - usados]))
    notas = [p["top"] for p in palabras if p["text"].startswith("*") and p["x0"] < niveles[0][1] and not any(p in ps for ps in dentro.values())]
    abajo = min([max(d[3] for d in creditos), *notas])
    avisos = [p["top"] for p, q in zip(palabras, palabras[1:]) if (p["text"], q["text"]) == ("Otras", "Actividades")]
    sueltas = [p for p in sueltas if not any(-2 < p["top"] - a < 22 for a in avisos)]
    otras = [p for p in sueltas if arriba < p["top"] < abajo - 8 and p.get("upright", True) and p["x0"] < niveles[-1][1] + 30]
    if otras:
        raise ValueError("palabras fuera de las cajas: " + " ".join(p["text"] for p in otras)[:80])
    # The total may count up to 18 credits of extracurricular activities and English that have no box.
    if total and not 0 <= total - sum(creditos.values()) <= 18:
        raise ValueError(f"los créditos suman {sum(creditos.values())} y la malla dice {total}")
    if vacios := {n for n, *_ in niveles} - {n for suyos, *_ in filas for n in suyos}:
        raise ValueError(f"niveles sin materias: {sorted(vacios)}")
    return [(suyos, nombre) for suyos, _, nombre in sorted(filas)]


def _leer(carrera: str) -> tuple[str, list[tuple[tuple[int, ...], str]], str]:
    import pdfplumber

    pagina = _bajar(f"{SITIO}/{carrera}/")
    if pagina is None:
        return "", [], "sin respuesta"
    enlaces = [html.unescape(u) for u in re.findall(r"https://admision\.ufro\.cl/wp-content/uploads/[^\"'\s]+\.pdf", pagina.read_text(errors="ignore"), re.I)
               if not re.search("Programa|Cronograma|mapa", u)]
    if not enlaces:
        return "", [], "sin malla enlazada"
    url = max(dict.fromkeys(enlaces), key=lambda u: (re.findall(r"uploads/(\d{4}/\d\d)", u) or ["0"])[0])  # the latest one
    documento = _bajar(url)
    if documento is None:
        return url, [], "sin respuesta"
    try:
        with pdfplumber.open(documento) as pdf:
            leidas = [malla(_palabras(documento, i), p.rects + p.curves) for i, p in enumerate(pdf.pages, 1)]
    except Exception as e:  # the career is left out and said
        return url, [], f"{type(e).__name__}: {e}"
    return url, [m for m in leidas[0] if all(m in otra for otra in leidas[1:])], f"{len(leidas)} menciones" if len(leidas) > 1 else ""


def escribir(destino: Path) -> None:
    filas = []
    with ProcessPoolExecutor(4) as ex:
        for (carrera, programa), (url, materias, error) in zip(CARRERAS.items(), ex.map(_leer, CARRERAS)):
            print(f"{programa[:50]:50} {max((n[-1] for n, _ in materias), default=0):2} niv {len(materias):3} mat {error}", flush=True)
            filas += [["CHL", CODIGO, programa, "pregrado" if programa.startswith("BACHILLERATO") else "grado", (n[0] + 1) // 2,
                       "anual" if len(n) == 2 else f"semestre {n[0]}", nombre, url] for n, nombre in materias]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
