"""Plans of studies of the Universidad Arturo Prat (Chile), from the PDF each career's page on admisionunap.cl links ("/assets/mallas/N.pdf").

The page of the plan has a heading "IV SEMESTRE" (or "VII – VIII SEMESTRE") over a list of subjects, one per bullet. The bullets are
drawings, so they come from pdfplumber.

    python -m rumbo_scraper.paises.mallas_unap SALIDA.tsv CARPETA     # CARPETA: <career's number>.html and .pdf, as downloaded
"""
from __future__ import annotations

import csv
import re
import sys
import unicodedata
from pathlib import Path

from rumbo_scraper.paises.mallas_uta import palabras_de

CODIGO = "81"
SITIO = "https://www.admisionunap.cl"
# The career's number on the site -> the programme as the registry names it. Derecho, Enfermería, Kinesiología and Psicología have another
# number in Victoria (82, 85, 83, 84) with the same plan.
CARRERAS = {
    "8": "EDUCACION PARVULARIA",
    "9": "INGENIERIA EN INFORMACION Y CONTROL DE GESTION",
    "10": "INGENIERIA COMERCIAL",
    "11": "CONTADOR PUBLICO Y AUDITOR",
    "12": "QUIMICA Y FARMACIA",
    "13": "PSICOLOGIA",
    "14": "ODONTOLOGIA",
    "15": "KINESIOLOGIA",
    "16": "FONOAUDIOLOGIA",
    "18": "INGENIERIA CIVIL METALURGICA",
    "19": "INGENIERIA CIVIL INDUSTRIAL",
    "20": "INGENIERIA CIVIL DE MINAS",
    "21": "INGENIERIA CIVIL ELECTRONICA",
    "22": "INGENIERIA CIVIL EN COMPUTACION E INFORMATICA",
    "23": "INGENIERIA CIVIL AMBIENTAL",
    "24": "ARQUITECTURA",
    "25": "PEDAGOGIA EN EDUCACION FISICA, PARA EL PRE ESCOLAR, BASICA Y MEDIA",
    "26": "PEDAGOGIA EN INGLES PARA ENSEÑANZA PRE-ESCOLAR, BASICA Y MEDIA",
    "27": "PEDAGOGIA EN LENGUA CASTELLANA Y COMUNICACION",
    "28": "PEDAGOGIA EN MATEMATICAS Y FISICA",
    "29": "SOCIOLOGIA",
    "30": "TRADUCCION INGLES CASTELLANO INGLES MENCION FRANCES",
    "31": "DERECHO",
    "32": "TRABAJO SOCIAL",
    "33": "AGRONOMIA",
    "34": "BIOLOGIA MARINA",
    "35": "INGENIERIA EN BIOTECNOLOGIA",
    "54": "PEDAGOGIA EN EDUCACION BASICA",
    "81": "ENFERMERIA",
    "104": "PEDAGOGIA EN EDUCACION DIFERENCIAL MENCION DIFICULTADES DE APRENDIZAJE",
    "119": "ADMINISTRACION Y GESTION PUBLICA",
    "128": "INGENIERIA COMERCIAL MENCION GESTION ESTRATEGICA",
    "37": "TECNICO DE NIVEL SUPERIOR ANALISIS QUIMICO",
    "39": "TECNICO DE NIVEL SUPERIOR ELECTRICIDAD Y ELECTRONICA INDUSTRIAL",
    "41": "TECNICO DE NIVEL SUPERIOR MECANICO MANTENEDOR DE MAQUINARIA PESADA",
    "44": "TECNICO DE NIVEL SUPERIOR EN COMPUTACION E INFORMATICA",
    "45": "TECNICO DE NIVEL SUPERIOR ACTIVIDAD FISICA Y DEL DEPORTE",
    "46": "TECNICO DE NIVEL SUPERIOR ENFERMERIA",
    "47": "TECNICO DE NIVEL SUPERIOR EN ADMINISTRACION DE EMPRESAS",
    "48": "TECNICO DE NIVEL SUPERIOR ADMINISTRACION Y GESTION DE PERSONAL",
    "49": "TECNICO DE NIVEL SUPERIOR COMERCIO EXTERIOR",
    "51": "TECNICO DE NIVEL SUPERIOR ASISTENTE EN EDUCACION DE PARVULOS",
    "52": "TECNICO DE NIVEL SUPERIOR AGROPECUARIO",
    "96": "TECNICO DE NIVEL SUPERIOR PREVENCION DE RIESGOS",
    "106": "TECNICO DE NIVEL SUPERIOR EN ADMINISTRACION LOGISTICA",
    "129": "TECNICO DE NIVEL SUPERIOR EN ODONTOLOGIA",
}
ERRATAS = {
    "Anatomía l": "Anatomía I", "Cardiorespiratorio ||": "Cardiorrespiratorio II", "Neurosicología": "Neuropsicología", "Transfrontertiza": "Transfronteriza",
    "Profesional Interculturalidad Pueblos": "Interculturalidad, Pueblos", "Peparación": "Preparación", "Transtornos": "Trastornos",
    "Linguística": "Lingüística", "Operaciónes": "Operaciones", "Bucomáxilofacial": "Bucomaxilofacial", "Hándbol l": "Hándbol I", "Ed.Física": "Ed. Física",
}
# Two subjects printed as one; the site's sister career (Ingeniería en Información y Control de Gestión) prints them apart.
JUNTAS = {"Formación Personal y Profesional Sistemas Operativos y Redes Computacionales":
          ("Formación Personal y Profesional", "Sistemas Operativos y Redes Computacionales"),
          "Taller Campo Recursos Naturales II Interculturalidad, Pueblos Originarios, Realidad Nacional y Transfronteriza":
          ("Taller Campo Recursos Naturales II", "Interculturalidad, Pueblos Originarios, Realidad Nacional y Transfronteriza")}
# One subject printed as two: its second line has a bullet or the first one a full stop.
PARTIDAS = {"Estandarizadas.", "Computacionales.", "Multidisciplinarios.", "Profesional."}
ROMANOS = {r: n for n, r in enumerate("I II III IV V VI VII VIII IX X XI XII XIII XIV".split(), 1)}
NO_SON = re.compile(r"\belectiv[oa]s?\b|\boptativ[oa]s?\b|^Menci[oó]n [IVX]+ \(", re.I)
# Grids whose headings are drawings; looked at one by one: I, III, V, VII, IX over II, IV, VI, VIII, X.
DIBUJADOS = {"10", "35", "81", "85", "128"}
PIE_DIBUJADOS = 440
PIES = {("Los", "planes"), ("Impartida", "en"), ("Las", "menciones")}
SIGUE = re.compile(r"(?:\b(?:de|del|la|las|el|los|en|y|e|a|al|para|con|por|o|u)|[,:(-])$", re.I)  # a line that cannot be the end of a name


def malla_de(palabras: list[dict], vinetas: list[tuple[float, float]], dibujados: bool = False) -> list[tuple[int, int, str]]:
    """(first semester, last semester, subject as printed). `vinetas`: the middle of each bullet. Raises if the semesters do not run 1..N, one is empty, or a line is under no heading."""
    cabezas = []
    for i, p in enumerate(palabras):
        if p["text"] == "CERTIFICADO":  # a technical career's box, set as one more list
            cabezas.append(((0, 0), (p["x0"] + p["x1"]) / 2, p["bottom"]))
        if p["text"] != "SEMESTRE":
            continue
        sigue = palabras[i + 1] if i + 1 < len(palabras) else p
        if sigue["text"].isdigit() and abs(sigue["top"] - p["top"]) < 4:  # "SEMESTRE 1", in the technical careers
            cabezas.append(((int(sigue["text"]),) * 2, (p["x0"] + sigue["x1"]) / 2, p["bottom"]))
            continue
        antes = [q for q in palabras[max(0, i - 3):i] if abs(q["top"] - p["top"]) < 4 and 0 < p["x0"] - q["x0"] < 60 and q["text"] in ROMANOS]
        if not antes or len(antes) > 2:
            raise ValueError("un encabezado sin número")
        cabezas.append(((ROMANOS[antes[0]["text"]], ROMANOS[antes[-1]["text"]]), (antes[0]["x0"] + p["x1"]) / 2, p["bottom"]))
    if dibujados and not cabezas:  # ten lists in two rows; the second starts after the widest gap between lines
        lineas = sorted({round(p["top"], 1) for p in palabras if p["top"] > 180 and p["top"] < PIE_DIBUJADOS})
        salto = max(zip(lineas, lineas[1:]), key=lambda ab: ab[1] - ab[0])[1]
        cabezas = [((2 * k + 1 + f,) * 2, 88 + 150 * k, y) for k in range(5) for f, y in ((0, 171), (1, salto - 22))]
    semestres = sorted(n for (a, b), *_ in cabezas for n in range(a, b + 1) if n)
    if semestres != list(range(1, len(semestres) + 1)) or len(semestres) < 4:
        raise ValueError(f"semestres {semestres}")
    pie = min((p["top"] for p, q in zip(palabras, palabras[1:]) if (p["text"], q["text"]) in PIES), default=None)
    if pie is None:
        raise ValueError("sin la nota del pie")
    alturas = sorted({round(y) for *_, y in cabezas})
    filas_de = [[c for c in cabezas if abs(c[2] - y) < 6] for y in alturas if not any(0 < y - z < 6 for z in alturas)]
    medios = sorted(x for _, x, _ in filas_de[0])
    ancho = min(b - a for a, b in zip(medios, medios[1:])) if len(medios) > 1 else 400
    listas: dict[tuple[int, int], list[dict]] = {n: [] for n, *_ in cabezas}
    puestas: list[tuple[dict, tuple[int, int]]] = []
    for p in palabras:
        arriba = [f for f in filas_de if f[0][2] + 2 < p["top"]]
        if not arriba or p["top"] >= pie - 2 or any(
                f[0][2] - 25 < p["top"] < f[0][2] + 2 for f in filas_de):
            continue
        # The lists start at the left of the heading's bracket, half a column before its middle.
        pegada = [n for q, n in puestas if abs(q["bottom"] - p["bottom"]) < 2 and -1 < p["x0"] - q["x1"] < 6]  # a line longer than its column
        suya = pegada[-1:] or [n for n, x, _ in arriba[-1] if x - ancho / 2 - 6 <= p["x0"] < x + ancho / 2 - 6]
        if len(suya) != 1:
            raise ValueError(f"sin semestre: {p['text']}")
        listas[suya[0]].append(p)
        puestas.append((p, suya[0]))
    salida = []
    for n, suyas in listas.items():
        if n == (0, 0):
            continue
        renglones: list[list[dict]] = []
        for p in sorted(suyas, key=lambda p: p["bottom"]):
            if renglones and abs(renglones[-1][0]["bottom"] - p["bottom"]) < 4:
                renglones[-1].append(p)
            else:
                renglones.append([p])
        nombres: list[str] = []
        for r in renglones:
            r.sort(key=lambda p: p["x0"])
            texto = " ".join(p["text"] for p in r)
            punto = any(0 < r[0]["x0"] - x < 8 and r[0]["top"] - 1 < y < r[0]["bottom"] + 1 for x, y in vinetas)
            # A bullet set by mistake before the second line of a name does not open another.
            if nombres and (SIGUE.search(nombres[-1]) or texto in PARTIDAS or not punto and not nombres[-1].endswith(".")):
                nombres[-1] = nombres[-1].rstrip(".") + " " + texto
            else:
                nombres.append(texto)
        if not nombres:
            raise ValueError(f"semestre {n} vacío")
        salida += [(*n, x) for x in nombres]
    return sorted(salida, key=lambda f: f[0])


def nombres_de(impreso: str) -> tuple[str, ...]:
    texto = re.sub(r"\s*\.$", "", unicodedata.normalize("NFKC", " ".join(impreso.split()))).strip()
    for mal, bien in ERRATAS.items():
        texto = texto.replace(mal, bien)
    return JUNTAS.get(texto, (texto,))


def leer(documento: Path) -> list[tuple[int, int, str]]:
    import pdfplumber

    for n, palabras in enumerate(palabras_de(documento)):
        dibujados = documento.stem in DIBUJADOS and n == 1
        if dibujados or any(p["text"] == "SEMESTRE" for p in palabras):
            with pdfplumber.open(documento) as pdf:
                figuras = pdf.pages[n].curves + pdf.pages[n].rects
            return malla_de(palabras, [((c["x0"] + c["x1"]) / 2, (c["top"] + c["bottom"]) / 2) for c in figuras
                                       if c["x1"] - c["x0"] < 4 and c["bottom"] - c["top"] < 4], dibujados)
    raise ValueError("sin texto")


def main(destino: str, carpeta: Path) -> None:
    filas = []
    for carrera, programa in CARRERAS.items():
        try:
            malla = leer(carpeta / f"{carrera}.pdf")
        except ValueError as e:
            print(f"{programa}: {e}")
            continue
        ruta = re.search(r"/assets/mallas/\d+\.pdf", (carpeta / f"{carrera}.html").read_text(errors="ignore"))[0]
        nivel = "tecnicatura" if programa.startswith("TECNICO") else "grado"
        vistas = set()
        for s, hasta, impreso in malla:
            for materia in nombres_de(impreso):
                if materia not in vistas and materia != "Carrera Certificada" and not NO_SON.search(materia):
                    vistas.add(materia)
                    filas.append(["CHL", CODIGO, programa, nivel, (s + 1) // 2, f"semestre {s}" if s == hasta else "anual", materia, SITIO + ruta])
        print(f"{programa[:70]:70} {max(b for _, b, _ in malla):2} semestres {len(vistas)}")
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        escritor.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
