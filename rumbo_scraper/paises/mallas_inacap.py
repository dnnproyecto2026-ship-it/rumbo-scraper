"""Plans of studies of the Instituto Profesional INACAP (Chile, 100), read from the PDF each career page links.

The grid's letters are written as the codes of their font (code + 31 is the letter, and the accented ones apart), and each subject is
in a box of its own under the box of its semester or cycle. A code that is not known stops the career: no name is guessed.
Not here: the electives ("Electivo de Tendencias..."), a slot without a subject's name.
An online year has four cycles; a face-to-face one, two semesters.

    python -m rumbo_scraper.paises.mallas_inacap CARPETA SALIDA.tsv      (CARPETA: the grids, pdf/PAGE.pdf, and pdfs.txt: PAGE ADDRESS)
"""
from __future__ import annotations

import csv
import re
import sys
import unicodedata
from pathlib import Path

from rumbo_scraper.paises.planes import COLUMNAS

# the codes past the plain alphabet, each one seen in a name whose reading leaves no doubt
ACENTOS = {171: "Á", 178: "É", 182: "Í", 186: "Ñ", 187: "Ó", 200: "á", 207: "é", 211: "í", 215: "ñ", 216: "ó", 222: "ú", 246: "fi"}
# the titles' font has its own codes
TITULO = {3: " ", 4: "A", 5: "Á", 29: "C", 35: "D", 39: "E", 57: "F", 58: "G", 62: "H", 65: "I", 66: "Í", 79: "L", 84: "M", 85: "N", 90: "O", 113: "P", 116: "R",
          76: "J", 89: "Ñ", 115: "Q", 119: "S", 125: "T", 128: "U", 40: "É", 91: "Ó", 147: "V", 154: "Y", 162: "Z", 562: "(", 563: ")", **{489 + n: str(n) for n in range(10)}}
# the grid's name -> the registry's
NOMBRES = {"TECNICO ANALISTA PROGRAMADOR": "ANALISTA PROGRAMADOR",
           "TECNICO EN PREVENCION DE RIESGOS Y GESTION DE EMERGENCIAS": "TECNICO EN PREVENCION DE RIESGOS Y GESTION DE EMERGENCIA",
           "TECNICO DE NIVEL SUPERIOR EN MEDIOAMBIENTE Y SUSTENTABILIDAD": "TECNICO EN MEDIOAMBIENTE Y SUSTENTABILIDAD",
           "TECNICO EN GASTRONOMIA": "GASTRONOMIA"}
PERIODO = re.compile(r"(CICLO|SEMESTRE|TRIMESTRE)\s+(\d+)")


def letra(caracter: dict) -> str:
    codigo = re.fullmatch(r"\(cid:(\d+)\)", caracter["text"])
    if not codigo:
        return caracter["text"]
    n = int(codigo[1])
    if "Barlow" in caracter["fontname"]:
        if n not in TITULO:
            raise ValueError(f"letra de título desconocida: {n}")
        return TITULO[n]
    if n in ACENTOS:
        return ACENTOS[n]
    if n < 96:
        return chr(n + 31)
    raise ValueError(f"letra desconocida: {n}")


def texto(letras: list[dict]) -> str:
    """The letters of a box as they are read: line by line, from left to right. Some boxes have their text drawn twice, one copy over
    the other: the one on top, the last, is read."""
    escritas = [c for c in letras if letra(c).strip()]
    mitad = len(escritas) // 2
    if mitad and [letra(c) for c in escritas[:mitad]] == [letra(c) for c in escritas[mitad:]]:
        letras = letras[letras.index(escritas[mitad]):]
    renglones: list[list[dict]] = []
    for c in sorted(letras, key=lambda c: c["top"]):
        if renglones and c["top"] - renglones[-1][0]["top"] < c["size"] * 0.5:
            renglones[-1].append(c)
        else:
            renglones.append([c])
    leidos = ("".join(letra(c) for c in sorted(r, key=lambda c: c["x0"])) for r in renglones)
    return re.sub(r"\s+", " ", " ".join(leidos)).strip()


def titulos_de(pagina) -> list[tuple[str, int]]:
    """The careers of a grid page and how many of its periods each one takes: "ADMINISTRACIÓN DE EMPRESAS (4 SEMESTRES)" -> (name, 4)."""
    letras = [c for c in pagina.chars if "BarlowCondensed-Bold" in c["fontname"] and c["top"] < pagina.height * 0.25]
    mitades = [[c for c in letras if (c["x0"] < pagina.width / 2) == izquierda] for izquierda in (True, False)]
    leidos = (re.fullmatch(r"(.+?) ?\((\d+) [A-Z]+\)", texto(m)) for m in mitades)
    return [(t[1], int(t[2])) for t in leidos if t]


def materias_de(pagina) -> list[tuple[str, int, str]]:
    """(kind of period, its number, subject) of a grid page; [] for a page without a grid."""
    letras = [c for c in pagina.chars if "Myriad" in c["fontname"] and c.get("upright", True)]  # the vertical ones are a drawing's labels
    cajas = {(round(o["x0"]), round(o["top"]), round(o["x1"]), round(o["bottom"])) for o in pagina.rects + pagina.curves
             if 60 < o["width"] < pagina.width * 0.4 and o["height"] > 30}
    dentro: dict[tuple, list[dict]] = {}
    for c in letras:
        x, y = (c["x0"] + c["x1"]) / 2, (c["top"] + c["bottom"]) / 2
        suyas = [k for k in cajas if k[0] <= x <= k[2] and k[1] <= y <= k[3]]
        if suyas:
            dentro.setdefault(min(suyas, key=lambda k: (k[2] - k[0]) * (k[3] - k[1])), []).append(c)
    leidas = {caja: texto(ls) for caja, ls in dentro.items()}
    periodos = {caja: m for caja, t in leidas.items() if (m := PERIODO.fullmatch(t.upper()))}
    if not periodos:
        return []
    materias = []
    for caja, nombre in sorted(leidas.items(), key=lambda par: (par[0][0], par[0][1])):
        medio = (caja[0] + caja[2]) / 2
        # the online grids have two rows of cycles: a subject belongs to the nearest one above it
        arriba = [p for p in periodos if p[0] <= medio <= p[2] and p[3] <= caja[1] + 5]
        if caja in periodos or not nombre or nombre.startswith("(*)") or not arriba:
            continue
        duenio = periodos[max(arriba, key=lambda p: p[3])]
        materias.append((duenio[1].lower(), int(duenio[2]), nombre))
    return materias


def sin_tildes(nombre: str) -> str:
    """As the registry writes the names: capitals, no accents, but with "Ñ"."""
    return "".join(c if c == "Ñ" else unicodedata.normalize("NFD", c)[0] for c in nombre.upper())


def planes_de(titulos: list[tuple[str, int]], materias: list[tuple[str, int, str]]) -> dict[tuple[str, str], list[tuple[int, str, str]]]:
    """(programme, level) -> its (year, period, subject). A grid with two titles is the technician's (its first half) and the
    professional's, that goes on from it."""
    planes = {}
    for i, (titulo, cuantos) in enumerate(titulos):
        suyas = [m for m in materias if m[1] <= cuantos]
        if {m[1] for m in suyas} != set(range(1, cuantos + 1)):
            raise ValueError(f"faltan periodos en {titulo}")
        por_anio = 4 if suyas[0][0] == "ciclo" else 2
        nivel = "tecnicatura" if ((len(titulos) == 2 and i == 0) or titulo.startswith("TÉCNICO")
                                  or (por_anio == 2 and cuantos <= 5)) else "grado"
        programa = sin_tildes(titulo)
        planes[NOMBRES.get(programa, programa), nivel] = [((n - 1) // por_anio + 1, f"{clase} {n}", nombre) for clase, n, nombre in suyas
                                             if not re.match(r"Electivo\b|Proyecto de Título", nombre)]
    return planes


def main() -> None:
    import pdfplumber

    carpeta, filas = Path(sys.argv[1]), {}
    fuentes = dict(linea.split() for linea in (carpeta / "pdfs.txt").read_text().splitlines() if len(linea.split()) == 2)
    for pagina, url in fuentes.items():
        ruta = carpeta / "pdf" / f"{pagina}.pdf"
        try:
            with pdfplumber.open(ruta) as pdf:
                # a technician's career with two professional ones after it has a grid page for each
                planes = [par for p in pdf.pages if (materias := materias_de(p)) and (titulos := titulos_de(p))
                          for par in planes_de(titulos, materias).items()]
        except Exception as error:  # noqa: BLE001 - one grid that cannot be read does not stop the others
            print(f"{pagina}: NO, {type(error).__name__} {str(error)[:100]}")
            continue
        if not planes:
            print(f"{pagina}: NO, sin malla")
        for (programa, nivel), plan in planes:
            modalidad = "distancia" if plan[0][1].startswith("ciclo") else "presencial"
            anterior = filas.setdefault((programa, nivel, modalidad), (url, plan))
            print(f"{pagina}: {programa} ({nivel}, {modalidad}) {len(plan)} materias" + ("" if anterior[1] == plan else "  DISTINTO de otra página"))
    with open(sys.argv[2], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow([*COLUMNAS, "modalidad"])
        for (programa, nivel, modalidad), (url, plan) in filas.items():
            # the modality is only said where the registry gives the same programme in both
            ambas = (programa, nivel, "distancia") in filas and (programa, nivel, "presencial") in filas
            w.writerows(["CHL", "100", programa, nivel, anio, periodo, materia, url, modalidad if ambas else ""] for anio, periodo, materia in plan)


if __name__ == "__main__":
    main()
