"""Plans of the Universidad Andina del Cusco (SUNEDU 39), from the "Malla Curricular" PDF each career's page links.

The PDF (apiwww.uandina.edu.pe, the university's own server) has one table per cycle with the number of the cycle in a box just below
it; the tables without a number are the electives and the practice, and are not read. Not loaded: electives' slots, internships and
thesis seminars.

    python -m rumbo_scraper.paises.mallas_uandina SALIDA.tsv
"""
from __future__ import annotations

import csv
import html
import logging
import re
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from urllib.parse import urljoin

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON, bajar, limpio
from rumbo_scraper.verificacion import plano

SITIO = "https://uandina.edu.pe/"
TESIS = re.compile(r"(?i)^(seminario |taller )*(taller |seminario )?(de )?(elaboraci[oó]n de )?tesis\b|^externado|^(rotaci[oó]n )?internado")


def ciclo_bajo(caja: tuple[float, float, float, float], numeros: list[tuple[int, float, float]]) -> int | None:
    """The number printed right below a table: (number, x, top) of the big ones of the page."""
    x0, _, x1, abajo = caja
    cerca = sorted((alto - abajo, n) for n, x, alto in numeros if x0 - 5 <= x <= x1 + 5 and -5 <= alto - abajo <= 45)
    return cerca[0][1] if cerca else None


def materias(celdas: list[list[str | None]]) -> list[str]:
    """The subjects of a table of names and credits. A name without credits is the rest of the one above, unless its credits are
    alone in the row before or after."""
    filas = [[" ".join((c or "").split()) for c in fila] for fila in celdas]
    if {len(f) for f in filas} == {1} and filas[0][0].upper() == "ASIGNATURA":
        return [f[0] for f in filas[1:] if f[0]]
    if {len(f) for f in filas} != {2}:
        return []
    salida = []
    for i, (m, creditos) in enumerate(filas):
        if m and m.upper() != "ASIGNATURA":
            sueltos = any(not otra[0] and otra[1] for otra in filas[max(0, i - 1):i] + filas[i + 1:i + 2])
            if creditos or sueltos or not salida:
                salida.append(m)
            else:
                salida[-1] += " " + m
    return salida


def leer(ruta: str) -> list[tuple[int, str]]:
    import pdfplumber

    logging.disable(logging.ERROR)
    filas = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            numeros = [(int(p["text"]), (p["x0"] + p["x1"]) / 2, p["top"]) for p in pagina.extract_words()
                       if re.fullmatch(r"1?\d", p["text"]) and p["bottom"] - p["top"] > 13]
            for tabla in pagina.find_tables():
                if n := ciclo_bajo(tabla.bbox, numeros):
                    filas += [(n, m) for m in materias(tabla.extract())]
    return filas


def malla(leidas: list[tuple[int, str]], anios: float) -> tuple[list[tuple[int, str]], str]:
    ciclos = sorted({n for n, _ in leidas})
    if ciclos != list(range(1, len(ciclos) + 1)) or (len(ciclos) != round(anios * 2) and (len(ciclos), anios) != (12, 7)):
        return [], f"ciclos {ciclos} y {anios} años"
    filas, vistas = [], set()
    for n, cruda in sorted(leidas, key=lambda f: f[0]):
        m = con_acentos(cruda).replace("quecthua", "quechua").replace(": quechua", ": Quechua")
        if not NO_SON.search(m) and not TESIS.search(m) and plano(m) not in vistas:
            vistas.add(plano(m))
            filas.append((n, m))
    return filas, ""


def filas() -> list[list]:
    base = {}
    for linea in planes._psql("select programa, nivel, duracion_anios from paises_programas where pais = 'PER' and nivel = 'grado' "
                              "and codigo_institucion = '39';").splitlines():
        programa, nivel, anios = linea.split("\t")
        base[plano(programa)] = (programa, nivel, float(anios or 0))
    enlaces = dict.fromkeys(urljoin(SITIO, u).rstrip("/") for u in re.findall(r'href="([^"#?]*pregrado/facultad[^"#?]*/[^"#?/]+)"', bajar(SITIO)))
    with ThreadPoolExecutor(3) as hilos:
        paginas = dict(zip(enlaces, hilos.map(bajar, enlaces)))
    documentos = {}
    for url, pagina in paginas.items():
        titulo = re.search(r"<title>(.*?)</title>", pagina, re.S)
        clave = plano(limpio(titulo[1]).split("|")[0]) if titulo else ""
        pdf = sorted(x for x in re.findall(r'https://apiwww[^"\\ <]+view-pdf[^"\\<]+', html.unescape(pagina))
                     if re.search("(?i)malla|plan.{0,4}(de)?.{0,3}estud|curric", x))
        if clave in base and pdf:
            documentos[clave] = pdf[0].replace(" ", "%20")
        else:
            print(f"{url.split('/')[-1]:45} {'sin PDF' if clave in base else 'no está en la base'}")
    with ProcessPoolExecutor(3) as procesos:
        leidas = dict(zip(documentos, procesos.map(leer, [str(planes.descargar(u)) for u in documentos.values()])))
    salida = []
    for clave, url in documentos.items():
        programa, nivel, anios = base[clave]
        suyas, motivo = malla(leidas[clave], anios)
        print(f"{programa[:45]:45} leídas {len(leidas[clave]):3} quedan {len(suyas):3} {motivo}")
        salida += [["PER", "39", programa, nivel, (n + 1) // 2, f"ciclo {n}", m, url] for n, m in suyas]
    return salida


if __name__ == "__main__":
    todas = filas()
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(todas)
    print(len(todas), "materias,", len({f[2] for f in todas}), "carreras")
