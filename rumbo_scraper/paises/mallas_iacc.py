"""IP IACC (Chile, code 117): the grid of each career's malla.pdf (iacc.cl/carrera-<profesional|tecnica>/<name>/malla.pdf), in cycles of nine weeks.

    python -m rumbo_scraper.paises.mallas_iacc SALIDA.tsv CARPETA     (CARPETA: <name>.pdf and urls.txt)

The optional introductory module is left out.
"""

import csv
import re
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from rumbo_scraper.paises.mallas_recuadros import cajas_con_texto
from rumbo_scraper.paises.mallas_uta import palabras_de

CODIGO = "117"
ROMANOS = {r: n for n, r in enumerate("I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX".split(), 1)}
# The page's name -> the registry's, where they differ.
OTROS = {
    "ingenieria-en-ciencia-de-datos-e-inteligencia-artificial": "INGENIERIA DE DATOS",
    "tecnico-en-analisis-y-programacion-computacional": "TECNICO EN ANALISIS Y PROGRAMACION",
    "tecnico-en-gestion-de-mantenimiento-industrial": "TECNICO EN GESTION DEL MANTENIMIENTO INDUSTRIAL",
    "tecnico-en-rehabilitacion-de-adicciones": "TECNICO EN PREVENCION Y REHABILITACION DE ADICCIONES",
}
# Not in the 2026 registry.
SIN_REGISTRO = {"ingenieria-en-gestion-del-mantenimiento-industrial", "ingenieria-en-procesamiento-de-minerales"}
COLA = re.compile(r"\s*(?:◆|\bC ?I ?C ?L ?O D ?E T|\bF ?O ?R ?M ?A ?C ?I ?Ó ?N C|\b\d Cursos? de formaci|\b\d Años?\b).*$")


def nombre(texto: str) -> str:
    texto = COLA.sub("", " ".join(unicodedata.normalize("NFKC", texto).split()))
    # This box is drawn twice, one text over the other.
    if texto.startswith("Transversal") and "Comunicación" in texto and "II" in texto:
        return "Transversal II: Herramientas de IA para la Comunicación Social"
    return texto.strip()


def leer(documento: Path) -> list[tuple[int, str]]:
    """(cycle, subject)."""
    import pdfplumber

    materias = []
    hojas = palabras_de(documento)
    with pdfplumber.open(documento) as pdf:
        for hoja, pagina in zip(hojas, pdf.pages):
            if not any(a["text"] == "Primer" and b["text"] == "Año" or a["text"] == "Tercer" and b["text"] == "Año" for a, b in zip(hoja, hoja[1:])):
                continue
            ciclos = [(ROMANOS[p["text"]], p["x0"], p["top"]) for p in hoja if p["text"] in ROMANOS and p["bottom"] - p["top"] > 18]
            palabras = [p for p in hoja if p["upright"]]
            # The letter in the corner of a box is the certificate the subject counts for; an "I" elsewhere is a numeral.
            cajas = [c for c in cajas_con_texto(palabras, pagina.rects + pagina.curves) if 200 < c[1] - c[0] < 340]
            palabras = [p for p in palabras if not (re.fullmatch(r"[A-Z]", p["text"]) and any(-6 < p["x0"] - x0 < 22 and a - 8 < p["top"] < b for x0, _, a, b, _ in cajas))]
            for x0, x1, arriba, _, texto in cajas_con_texto(palabras, pagina.rects + pagina.curves):
                texto = nombre(texto)
                if not 200 < x1 - x0 < 340 or not texto or re.search(r"\bAño$", texto):
                    continue
                encima = [c for c in ciclos if c[2] < arriba and abs(c[1] - 25 - x0) < 60]
                if not encima:
                    raise ValueError(f"no cycle for {texto}")
                materias.append((max(encima, key=lambda c: c[2])[0], arriba, texto))
    return [(c, t) for c, _, t in sorted(materias)]


def main(destino: str, carpeta: Path) -> None:
    urls = {u.rstrip("/").split("/")[-1]: u for u in (carpeta / "urls.txt").read_text().split()}
    carreras = [c for c in sorted(urls) if c not in SIN_REGISTRO and (carpeta / f"{c}.pdf").exists()]
    with ProcessPoolExecutor(4) as ex:
        leidas = list(ex.map(leer, [carpeta / f"{c}.pdf" for c in carreras]))
    filas = []
    for carrera, materias in zip(carreras, leidas):
        programa = OTROS.get(carrera, carrera.replace("-", " ").upper())
        nivel = "tecnicatura" if programa.startswith("TECNICO") or programa == "CONTABILIDAD GENERAL" else "grado"
        ciclos = {c for c, _ in materias}
        print(f"{programa:58} {len(materias)} materias, ciclos {min(ciclos)}-{max(ciclos)} ({len(ciclos)})")
        for ciclo, materia in dict.fromkeys(materias):
            filas.append(["CHL", CODIGO, programa, nivel, (ciclo + 4) // 5, f"ciclo {ciclo}", materia, urls[carrera] + "malla.pdf"])
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        escritor.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
