"""Plans of studies of Universidad Miguel de Cervantes, from the 2027 brochure of each career.

    python -m rumbo_scraper.paises.mallas_umcervantes SALIDA.tsv CARPETA_DE_PDF

The grid is two pages of bulleted lists, a block per semester, and says how many subjects it has: that is the check.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from rumbo_scraper.paises import planes

CODIGO = "68"
BASE = "https://admision.umcervantes.cl/wp-content/uploads/2026/11/"
CARRERAS = {
    "Administracion-Publica": "CIENCIA POLITICA Y ADMINISTRACION PUBLICA", "Auditoria-1": "AUDITORIA", "Derecho": "DERECHO",
    "Ingenieria-Comercial": "INGENIERIA COMERCIAL", "Ingenieria-en-Informatica": "INGENIERIA EN INFORMATICA",
    "Ingenieria-en-Recursos-Humanos": "INGENIERIA EN ADMINISTRACION DE RECURSOS HUMANOS", "Psicologia": "PSICOLOGIA",
    "Trabajo-Social-1": "TRABAJO SOCIAL", "Licenciatura-Educacion": "LICENCIATURA EN EDUCACION",
    "Licenciatura-Trabajo-Social": "LICENCIATURA EN TRABAJO SOCIAL",
}
NO_SON = re.compile(r"(?i)^(optativ[oa]s?|electiv[oa]s?)\b")


def pagina(palabras: list[dict], figuras: list[dict]) -> dict[int, list[str]]:
    """The subjects of each semester of a page."""
    from rumbo_scraper.paises.mallas_ucm import renglones

    vinetas = [f for f in figuras if 2 < f["x1"] - f["x0"] < 8 and abs((f["x1"] - f["x0"]) - (f["bottom"] - f["top"])) < 1.5]
    numeros = sorted((p for p in palabras if re.fullmatch(r"\d\d", p["text"]) and p["bottom"] - p["top"] > 18 and p["x0"] < 80),
                     key=lambda p: p["top"])
    lineas = sorted({round(f["top"]) for f in figuras if f["x1"] - f["x0"] > 400 and f["bottom"] - f["top"] < 3})
    ciclos: dict[int, list[str]] = {}
    for i, n in enumerate(numeros):
        pie = min([y for y in lineas if y > n["bottom"]] + [numeros[i + 1]["top"] if i + 1 < len(numeros) else n["top"] + 130])
        propias = sorted((v for v in vinetas if n["top"] - 8 < v["top"] < pie), key=lambda v: (round(v["top"]), v["x0"]))
        for v in propias:
            derecha = min([w["x0"] for w in propias if w["x0"] > v["x0"] + 20] + [10_000])
            abajo = min([w["top"] for w in propias if abs(w["x0"] - v["x0"]) < 5 and w["top"] > v["top"] + 4] + [pie])
            texto = [p for p in palabras if v["x1"] - 1 < p["x0"] < derecha and v["top"] - 6 < (p["top"] + p["bottom"]) / 2 < abajo - 3]
            seguidas: list[dict] = []  # a name ends where the line spacing breaks: what follows is the foot of the page
            for q in sorted(texto, key=lambda q: (q["top"] + q["bottom"]) / 2):
                if seguidas and (q["top"] + q["bottom"] - seguidas[-1]["top"] - seguidas[-1]["bottom"]) / 2 > 18:
                    break
                seguidas.append(q)
            nombre = re.sub(r"(?<=\w)- (?=\w)", "-", " ".join(renglones(seguidas)))
            if nombre:
                ciclos.setdefault(int(n["text"]), []).append(nombre)
    return ciclos


def leer(documento: Path) -> tuple[dict[int, list[str]], int]:
    """The subjects per semester and how many the brochure says there are (0 if it does not)."""
    import pdfplumber

    ciclos: dict[int, list[str]] = {}
    dichas = 0
    with pdfplumber.open(documento) as pdf:
        for p in pdf.pages:
            texto = p.extract_text() or ""
            if not re.search(r"(?i)malla\s*curricular", texto):
                continue
            total = re.search(r"(?i)(\d+)\s+asignaturas", texto)
            dichas = max(dichas, int(total.group(1)) if total else 0)
            for n, ms in pagina(p.extract_words(use_text_flow=True), p.rects + p.curves).items():
                ciclos.setdefault(n, []).extend(ms)
    return ciclos, dichas


def main(salida: str, carpeta: str) -> None:
    filas = []
    for k, programa in CARRERAS.items():
        ciclos, dichas = leer(Path(carpeta) / f"{k}.pdf")
        total = sum(map(len, ciclos.values()))
        bien = total and total == dichas and sorted(ciclos) == list(range(1, len(ciclos) + 1))
        print(f"{k:32} {len(ciclos)} sem {total} materias, dice {dichas} {'' if bien else 'NO'}")
        if bien:
            filas += [["CHL", CODIGO, programa, "grado", (n + 1) // 2, f"semestre {n}", m, f"{BASE}{k}.pdf"]
                      for n, ms in sorted(ciclos.items()) for m in ms if not NO_SON.match(m)]
    with open(salida, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(len(filas), "filas")


if __name__ == "__main__":
    main(*sys.argv[1:3])
