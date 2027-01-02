"""Plans of the Universidad de Ciencias y Humanidades (Lima), from the brochure of each on-campus career (www.uch.edu.pe).

The grid is drawn: a "CICLO nn" heading over a column of boxes, one course per box, with a small P or V (on campus or virtual) in its corner.
The courses are read box by box, so a name on several lines stays whole.
Not loaded: Derecho (ten cycles against the five and a half years of the registry), and the slots for free credits.

    python -m rumbo_scraper.paises.mallas_uch SALIDA.tsv
"""
from __future__ import annotations

import csv
import html
import re
import subprocess
import sys
import unicodedata

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import materias

CODIGO = "97"
FOLLETO = "https://www.uch.edu.pe/pci/cdn/MKT/brochurepresencial/{}.pdf"
CARRERAS = {
    "Administración": "administracionpresencial",
    "Contabilidad con Mención en Finanzas": "contabilidadpresencial",
    "Educación Inicial": "educacioninicialpresencial",
    "Educación Primaria e Interculturalidad": "educacionprimariapresencial",
    "Enfermería": "enfermeriainicial",
    "Farmacia y Bioquímica": "farmaciapresencial",
    "Ingeniería de Sistemas e Informática": "ingenieriadesistemaspresencial",
    "Ingeniería Electrónica con Mención en Telecomunicaciones": "ingenieriaelectronicapresencial",
    "Ingeniería Industrial": "ingenieriaindustrial",
    "Marketing y Negocios Internacionales": "mktpresencial",
    "Medicina Humana": "medicinahumanapresencial",
    "Nutrición y Dietética": "nutricionpresencial",
    "Psicología": "psicologiapresencial",
}
LIBRES = re.compile(r"(?i)cr[eé]ditos libres|\bminor\b|electiv")


def _dentro(palabra: dict, caja: tuple[float, float, float, float]) -> bool:
    x, y = (palabra["x0"] + palabra["x1"]) / 2, (palabra["top"] + palabra["bottom"]) / 2
    return caja[0] - 1 <= x <= caja[2] + 1 and caja[1] - 1 <= y <= caja[3] + 1


def nombre(palabras: list[dict], marca: str = "[PVpv]") -> str:
    """The words of a box in reading order, without the `marca` of its corner."""
    lineas: list[list[dict]] = []
    for p in sorted(palabras, key=lambda p: p["top"]):
        if lineas and p["top"] - lineas[-1][0]["top"] < 4:
            lineas[-1].append(p)
        else:
            lineas.append([p])
    texto = " ".join(p["text"] for linea in lineas for p in sorted(linea, key=lambda p: p["x0"]))
    return re.sub(rf"\s+{marca}$", "", texto).strip() if marca else texto


def leer(paginas) -> list[tuple[int, str]]:
    """`paginas` has, for each page, its words and its drawn rectangles (x0, top, x1, bottom)."""
    cursos = []
    for palabras, dibujos in paginas:
        titulos = []
        for p in palabras:
            if p["text"] == "CICLO":
                centro = (p["x0"] + p["x1"]) / 2
                titulos += [(centro, p["top"], int(q["text"])) for q in palabras
                            if re.fullmatch(r"\d\d", q["text"]) and abs((q["x0"] + q["x1"]) / 2 - centro) < 25 and 0 < q["top"] - p["top"] < 40][:1]
        cajas: list[tuple] = []
        for d in dibujos:
            if 70 < d[2] - d[0] < 102 and 25 < d[3] - d[1] < 75 and not any(abs(d[0] - c[0]) < 3 and abs(d[1] - c[1]) < 3 for c in cajas):
                cajas.append(d)
        for caja in sorted(cajas, key=lambda c: (c[0], c[1])):
            encima = [t for t in titulos if t[1] < caja[1] + 5 and abs(t[0] - (caja[0] + caja[2]) / 2) < 45]
            texto = nombre([p for p in palabras if _dentro(p, caja)])
            if encima and texto and not re.fullmatch(r"(?i)\d\d ciclo|ciclo.*", texto):
                cursos.append((max(encima, key=lambda t: t[1])[2], texto))
    return sorted(cursos, key=lambda c: c[0])


def palabras(documento) -> list[list[dict]]:
    """Words of each page with their place, by pdftotext: it joins the names these grids print letter by letter ("D e r e c h o")."""
    hecho = subprocess.run(["pdftotext", "-bbox", str(documento), "-"], capture_output=True, text=True, errors="ignore", stdin=subprocess.DEVNULL, timeout=60)
    return [[{"text": unicodedata.normalize("NFKC", html.unescape(t)), "x0": float(x0), "top": float(y0), "x1": float(x1), "bottom": float(y1)}
             for x0, y0, x1, y1, t in re.findall(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*?)</word>', pagina)]
            for pagina in hecho.stdout.split("<page ")[1:]]


def paginas(documento):
    with pdfplumber.open(documento) as pdf:
        for p, escritas in zip(pdf.pages, palabras(documento)):
            yield escritas, [(d["x0"], d["top"], d["x1"], d["bottom"]) for d in p.rects + p.curves]


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        vistos: dict[tuple, str] = {}
        for programa, archivo in CARRERAS.items():
            url = FOLLETO.format(archivo)
            cursos = leer(paginas(planes.descargar(url)))
            if {c for c, _ in cursos} != set(range(1, 15 if programa == "Medicina Humana" else 11)):
                print(f"{programa}: ciclos {sorted({c for c, _ in cursos})}, no se carga", file=sys.stderr)
                continue
            quedan = materias([c for c in cursos if not LIBRES.search(c[1])])
            if (gemela := vistos.setdefault(tuple(quedan), programa)) != programa:
                raise SystemExit(f"{programa} trae el mismo plan que {gemela}")
            w.writerows(["PER", CODIGO, programa, "grado", (c + 1) // 2, f"ciclo {c}", n, url] for c, n in quedan)
            print(f"{programa}: {len(cursos)} cajas, {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
