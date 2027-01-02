"""Plans of studies of the Universidad Privada Norbert Wiener (Peru, SUNEDU 61), from each career's "malla curricular" PDF.

The grid prints the ten cycles as blocks ("/ 04. CICLO") in columns, and draws a small coloured square before every
subject: a line with no square goes on with the name above it, so a name in two lines is read whole.

    python -m rumbo_scraper.paises.wiener SALIDA.tsv
"""
from __future__ import annotations

import csv
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_web import clave

INDICE = "https://www.uwiener.edu.pe/carreras-a-distancia/"
_CARRERA = r"https://www\.uwiener\.edu\.pe/carreras/[a-z0-9-]+/"
_MALLA = r"https://www\.uwiener\.edu\.pe/wp-content/uploads/[^\"' ]*malla[^\"' ]*\.pdf"


def _lineas(palabras: list[dict]) -> list[list[dict]]:
    lineas: list[list[dict]] = []
    for p in sorted(palabras, key=lambda p: (p["top"], p["x0"])):
        if lineas and abs(lineas[-1][0]["top"] - p["top"]) < 3:
            lineas[-1].append(p)
        else:
            lineas.append([p])
    return [sorted(linea, key=lambda p: p["x0"]) for linea in lineas]


def _seguir(linea: list[dict], palabras: list[dict]) -> list[dict]:
    """The line and the words that go on after it with a normal space: a long name may run past its column."""
    linea = list(linea)
    for p in sorted(palabras, key=lambda p: p["x0"]):
        if abs(p["top"] - linea[-1]["top"]) < 3 and 0 <= p["x0"] - linea[-1]["x1"] < 5:
            linea.append(p)
    return linea


def malla(pdf: Path) -> dict[int, list[str]]:
    """{cycle: its subjects}; {} when the document has no whole grid."""
    import pdfplumber

    with pdfplumber.open(pdf) as documento:
        for pagina in documento.pages:
            palabras = pagina.extract_words(x_tolerance=1.5, extra_attrs=["size"])
            ciclos = [(p["x0"], p["top"], int(m.group(1))) for p, q in zip(palabras, palabras[1:])
                      if (m := re.fullmatch(r"(\d{1,2})\.", p["text"])) and q["text"].upper() == "CICLO"]
            if len(ciclos) < 8:
                continue
            marcas = [r for r in pagina.rects if 3.5 < r["width"] < 6 and 3.5 < r["height"] < 6]
            columnas = sorted({round(m["x0"]) for m in marcas})
            columnas = [c for i, c in enumerate(columnas) if i == 0 or c - columnas[i - 1] > 40]
            salida: dict[int, list[str]] = {n: [] for _, _, n in ciclos}
            for i, izquierda in enumerate(columnas):
                derecha = columnas[i + 1] - 2 if i + 1 < len(columnas) else izquierda + 173
                propios = sorted((t, n) for x, t, n in ciclos if izquierda - 5 <= x < derecha)
                for j, (arriba, n) in enumerate(propios):
                    abajo = propios[j + 1][0] - 2 if j + 1 < len(propios) else pagina.height
                    cuerpo = [p for p in palabras if izquierda + 4 < p["x0"] < derecha and arriba + 12 < p["top"] < abajo
                              and p["size"] < 12]
                    anterior = None
                    for linea in _lineas(cuerpo):
                        alto, texto = linea[0]["top"], " ".join(p["text"] for p in _seguir(linea, palabras))
                        if any(abs(m["x0"] - izquierda) < 4 and alto - 3 < m["top"] < alto + 9 for m in marcas):
                            salida[n].append(texto)
                        elif salida[n] and anterior is not None and alto - anterior < 13:
                            salida[n][-1] += " " + texto
                        else:
                            break
                        anterior = alto
            if sorted(salida) == list(range(1, max(salida) + 1)) and all(salida.values()):
                return salida
    return {}


def escribir(destino: Path) -> None:
    base: dict[str, list[tuple[str, str]]] = {}
    for r in planes._psql("select programa, nivel from paises_programas where pais='PER' and codigo_institucion='61' "
                          "and nivel='grado' and not tiene_plan group by 1, 2;").splitlines():
        programa, nivel = r.split("\t")
        base.setdefault(clave(programa), []).append((programa, nivel))
    urls = sorted(set(re.findall(_CARRERA, planes.descargar(INDICE).read_text(errors="ignore"))))

    def leer(url: str) -> tuple[str, str, dict[int, list[str]]]:
        try:
            pagina = planes.descargar(url).read_text(errors="ignore")
            pdfs = list(dict.fromkeys(re.findall(_MALLA, pagina)))
            # Only a page with one grid says whose it is.
            return url, " ".join(pdfs), malla(planes.descargar(pdfs[0])) if len(pdfs) == 1 else {}
        except Exception as error:  # a page or document that does not answer
            return url, str(error)[:80], {}

    filas = []
    with ThreadPoolExecutor(3) as hilos:
        for url, pdf, ciclos in hilos.map(leer, urls):
            destinos = base.get(clave(url.rstrip("/").rsplit("/", 1)[-1].replace("-", " ")), [])
            print(f"{url.split('/')[-2][:55]:55} {len(ciclos):2} ciclos {sum(map(len, ciclos.values())):3} mat -> "
                  f"{len(destinos)} prog {'' if ciclos else pdf[-90:]}", flush=True)
            for programa, nivel in destinos:
                filas += [["PER", "61", programa, nivel, (n + 1) // 2, f"semestre {n}", m, pdf]
                          for n, ms in sorted(ciclos.items()) for m in ms]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
