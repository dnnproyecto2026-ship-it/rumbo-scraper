"""Plans of studies that two Peruvian universities draw in a PDF per career.

* Universidad Privada del Norte (SUNEDU 55), brochures: one block of "- Subject" lines per cycle, alternately at the left
  and the right of the page, each with its "Ciclo" label. Their font loses "fi" and "fl" ("cientí ca"): put back only when
  the result is a word of the known subjects; the loader then has to find the name in the document read by OCR.
* Universidad Científica del Sur (SUNEDU 68), the grid PDF of each career's page: big cycle numbers, two columns.

    python -m rumbo_scraper.paises.mallas_pdf_peru SALIDA.tsv

writes the rows `planes cargar` reads. A career joins a program only if the names are the same; a grid with a cycle missing
or empty is not taken.
"""
from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_web import clave
from rumbo_scraper.paises.wiener import _lineas

UPN = "https://www.upn.edu.pe/carreras"
CIENTIFICA = "https://www.cientifica.edu.pe/carreras"


def reponer_fi(nombre: str, vocabulario: set[str]) -> str:
    """"información cientí ca" -> "información científica"; what gives no known word is left as it is."""
    palabras, salida = nombre.split(), []
    while palabras:
        p = palabras.pop(0)
        sigue = palabras[0] if palabras else ""
        junta = next((p + x + sigue for x in ("fi", "fl") if sigue and (p + x + sigue).lower() in vocabulario), "")
        sola = next((x + p for x in ("fi", "fl") if (x + p).lower() in vocabulario), "")
        if junta and not (p.lower() in vocabulario and sigue.lower() in vocabulario):
            salida.append(junta)
            palabras.pop(0)
        elif sola and p.lower() not in vocabulario:
            salida.append(sola)
        else:
            salida.append(p)
    return " ".join(salida)


def _entera(ciclos: dict[int, list[str]]) -> dict[int, list[str]]:
    return ciclos if ciclos and sorted(ciclos) == list(range(1, len(ciclos) + 1)) and all(ciclos.values()) else {}


def bloques_upn(palabras: list[dict]) -> tuple[int, list[list[str]]]:
    """(number of "Ciclo" labels, the subjects of each block) of one page's words."""
    etiquetas = [p for p in palabras if p["text"] == "Ciclo"]
    if not etiquetas:
        return 0, []
    arriba = min(p["top"] for p in etiquetas) - 60
    cuerpo = [p for p in palabras if p["text"] != "Ciclo" and "UltraBold" not in p["fontname"] and p["top"] > arriba
              and 26 < p["size"] < 34]
    bloques: list[list[str]] = []
    anterior = None
    for linea in _lineas(cuerpo):
        texto, alto = " ".join(p["text"] for p in linea), linea[0]["top"]
        if anterior is None or alto - anterior > 70:
            bloques.append([])
        anterior = alto
        if texto.startswith("-"):
            bloques[-1].append(texto.lstrip("- ").strip())
        elif bloques[-1]:
            bloques[-1][-1] += " " + texto
        else:
            return len(etiquetas), []  # a block that starts half way through a name: not this layout
    return len(etiquetas), bloques


def malla_upn(pdf: Path, vocabulario: set[str]) -> dict[int, list[str]]:
    import pdfplumber

    ciclos: list[list[str]] = []
    with pdfplumber.open(pdf) as documento:
        for pagina in documento.pages:
            n, bloques = bloques_upn(pagina.extract_words(x_tolerance=3, extra_attrs=["size", "fontname"]))
            if n != len(bloques):
                return {}
            ciclos += bloques
    return _entera({i: [reponer_fi(m, vocabulario) for m in ms] for i, ms in enumerate(ciclos, 1)}) if len(ciclos) >= 8 else {}


def sigue(anterior: str, texto: str) -> bool:
    """Whether a line can only be the rest of the name above it, however far apart the file sets its lines."""
    return texto[:1].islower() or bool(re.search(r"(/|\s(de|del|la|las|los|el|y|e|en|para|con|al|por))$", anterior))


def columnas_cientifica(palabras: list[dict]) -> dict[int, list[str]]:
    numeros = [p for p in palabras if p["size"] > 13 and re.fullmatch(r"\d{1,2}", p["text"])]
    if len(numeros) < 8 or len({p["text"] for p in numeros}) != len(numeros):
        return {}
    bajos = sorted({round(p["top"]) for p in numeros})
    abajo_de = {t: next((b for b in bajos if b > t + 20), t + 150) for t in bajos}
    derecha = max(p["x0"] for p in numeros)
    zona = [p for p in palabras if bajos[0] < p["top"] < abajo_de[bajos[-1]] and p["size"] < 13
            and min(q["x0"] for q in numeros) - 5 < p["x0"]]
    tamano = Counter(round(p["size"], 1) for p in zona if p["x0"] < derecha).most_common(1)[0][0]
    ciclos: dict[int, list[str]] = {}
    for q in numeros:
        fin = next((r["x0"] - 5 for r in sorted(numeros, key=lambda r: r["x0"])
                    if abs(r["top"] - q["top"]) < 8 and r["x0"] > q["x0"] + 20), q["x0"] + 190)
        propias = [p for p in zona if q["x0"] - 5 < p["x0"] < fin and q["top"] + 10 < p["top"] < abajo_de[round(q["top"])] - 3
                   and abs(p["size"] - tamano) < 0.3]
        materias, anterior = [], None
        for linea in _lineas(propias):
            texto, alto = " ".join(p["text"] for p in linea), linea[0]["top"]
            # Lines of one name are up to 1.29 letters apart; between subjects, from 1.36 on. One name in the files read has
            # its last word at 1.46 ("Administración y Gestión / Farmacéutica"): a lone word that close is the end of a name.
            salto = (alto - anterior) / tamano if anterior is not None else 9
            if salto < 1.34 or (salto < 1.47 and len(linea) == 1) or (salto < 2.2 and materias and sigue(materias[-1], texto)):
                materias[-1] += " " + texto
            else:
                materias.append(texto)
            anterior = alto
        ciclos[int(q["text"])] = [m.rstrip(" ,") for m in materias]
    if any("*" in m for ms in ciclos.values() for m in ms):  # a footnote runs into the subjects
        return {}
    return _entera(ciclos)


def malla_cientifica(pdf: Path) -> dict[int, list[str]]:
    import pdfplumber

    with pdfplumber.open(pdf) as documento:
        for pagina in documento.pages:
            ciclos = columnas_cientifica(pagina.extract_words(x_tolerance=1.5, extra_attrs=["size", "fontname"]))
            if ciclos:
                return ciclos
    return {}


def _bajar(url: str) -> Path | None:
    try:
        return planes.descargar(url)
    except Exception as error:  # reported as a page with no grid
        print(f"no se pudo leer {url}: {str(error)[:80]}", file=sys.stderr)
        return None


def _leer(tarea: tuple[str, str, str, set[str]]) -> tuple[str, str, str, dict[int, list[str]]]:
    codigo, nombre, url, vocabulario = tarea
    documento = _bajar(url)
    if documento is None or documento.suffix != ".pdf":
        return codigo, nombre, url, {}
    return codigo, nombre, url, malla_upn(documento, vocabulario) if codigo == "55" else malla_cientifica(documento)


def _vocabulario() -> set[str]:
    texto = planes._psql("select distinct lower(nombre_materia) from paises_materias union select distinct lower(nombre_materia) from materias;")
    return {p for p, n in Counter(re.findall(r"[^\W\d_]{3,}", texto)).items() if n > 1}


def escribir(destino: Path) -> None:
    vocabulario = _vocabulario()
    tareas = []
    indice = _bajar(UPN)
    for url in sorted(set(re.findall(r"https://www\.upn\.edu\.pe/hubfs/[^\"'<> ]*Brochures/[^\"'<> ]+\.pdf",
                                     indice.read_text(errors="ignore") if indice else ""))):
        tramo = re.sub(r"^(\d+_)?ug[-_]|_[a-z]+$", "", url.rsplit("/", 1)[-1].removesuffix(".pdf"))
        tareas.append(("55", tramo.replace("-", " "), url, vocabulario))
    indice = _bajar(CIENTIFICA)
    carreras = sorted(set(re.findall(r"https://www\.cientifica\.edu\.pe/carreras/(?!feed)[a-z0-9-]+/",
                                     indice.read_text(errors="ignore") if indice else "")))
    with ThreadPoolExecutor(4) as hilos:
        for url, pagina in zip(carreras, hilos.map(_bajar, carreras)):
            pdfs = [x for x in dict.fromkeys(re.findall(r"https://www\.cientifica\.edu\.pe/wp-content/uploads/[^\"'<> ]+\.pdf",
                                                        pagina.read_text(errors="ignore") if pagina else ""))
                    if not re.search(r"mision|vision|politica-|reglamento", x)]
            nombre = url.rstrip("/").rsplit("/", 1)[-1].replace("-", " ")
            if len(pdfs) == 1:  # only a page with one grid says whose it is
                tareas.append(("68", nombre, pdfs[0], set()))
            else:
                print(f"68 {nombre[:55]:55} {len(pdfs)} mallas en la página")
    base: dict[tuple[str, str], list[tuple[str, str]]] = {}
    for renglon in planes._psql("select distinct codigo_institucion, programa, nivel from paises_programas where pais='PER' and "
                                "codigo_institucion in ('55','68') and nivel='grado' and not tiene_plan;").splitlines():
        if renglon:
            codigo, programa, nivel = renglon.split("\t")
            base.setdefault((codigo, clave(programa)), []).append((programa, nivel))
    filas = []
    with ProcessPoolExecutor(4) as procesos:
        for codigo, nombre, url, ciclos in procesos.map(_leer, tareas):
            destinos = base.pop((codigo, clave(nombre)), []) if ciclos else []
            print(f"{codigo} {nombre[:55]:55} {len(ciclos):2} ciclos {sum(map(len, ciclos.values())):3} mat -> {len(destinos)} prog")
            filas += [["PER", codigo, programa, nivel, (n + 1) // 2, f"ciclo {n}", m, url]
                      for programa, nivel in destinos for n, ms in sorted(ciclos.items()) for m in ms]
    print("sin plan: " + "; ".join(sorted(f"{c} {p}" for (c, _), ps in base.items() for p, _ in ps)))
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
