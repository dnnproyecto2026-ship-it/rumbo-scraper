"""Plans of the Universidad Católica de Trujillo Benedicto XVI (SUNEDU 74), from the brochure of each career in its admissions site.

admision.uct.edu.pe/carreras-pregrado links a PDF per career with the grid of each modality: the number of the cycle is drawn, so a
cycle is told by the gap that comes before its first subject. With two modalities only what both share is taken. Not loaded: electives,
internships and thesis work.

    python -m rumbo_scraper.paises.mallas_uct_trujillo SALIDA.tsv
"""
from __future__ import annotations

import csv
import html
import logging
import re
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from urllib.parse import quote, unquote

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON, bajar
from rumbo_scraper.verificacion import plano

INDICE = "https://admision.uct.edu.pe/carreras-pregrado"
NO = re.compile(r"(?i)^elecc?tivo|^internado|^pr[aá]cticas? pre|^(proyecto|informe|taller|seminario) de tesis|^trabajo de investigaci")
PROPIOS = {"bim": "BIM", "vdc": "VDC", "afp": "AFP", "perú": "Perú", "marcs": "MARCS", "matématico": "matemático"}


def ciclos(lineas: list[tuple[float, str]]) -> list[list[str]]:
    """The groups of subjects of a page: (top, text) of each line. A subject is 27 points below the one before; a cycle, 50 or more."""
    grupos: list[list[str]] = []
    antes = -1000.0
    for alto, texto in lineas:
        if alto - antes > 45:
            grupos.append([texto])
        elif grupos[-1][-1].endswith("-"):  # a word cut at the end of the line
            grupos[-1][-1] = grupos[-1][-1][:-1] + texto
        elif alto - antes < 24.5:
            grupos[-1][-1] += " " + texto
        else:
            grupos[-1].append(texto)
        antes = alto
    return grupos


def leer(ruta: str) -> dict[str, list[list[str]]]:
    """Modality -> its cycles."""
    import pdfplumber

    logging.disable(logging.ERROR)
    mallas: dict[str, list[list[str]]] = {}
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            palabras = pagina.extract_words(extra_attrs=["size"])
            titulo = " ".join(p["text"] for p in palabras if p["size"] > 27)
            modalidad = re.search(r"MODALIDAD (?:A )?(PRESENCIAL|SEMIPRESENCIAL|DISTANCIA)", titulo)
            if not modalidad or pagina.width > 1200:
                continue
            renglones: dict[int, list[dict]] = {}
            pie = min((p["top"] for p in palabras if p["text"] == "Modalidad"), default=pagina.height)
            for p in palabras:
                if 17 < p["size"] < 24 and p["top"] < pie - 5 and p["x0"] > 250:
                    renglones.setdefault(round(p["top"] / 5), []).append(p)
            lineas = [(ps[0]["top"], " ".join(p["text"] for p in sorted(ps, key=lambda p: p["x0"]))) for _, ps in sorted(renglones.items())]
            mallas.setdefault(modalidad[1].lower(), []).extend(ciclos(lineas))
    return mallas


def nombre(m: str) -> str:
    m = con_acentos(m)
    return re.sub(r"\w+", lambda x: PROPIOS.get(x[0].lower(), x[0]), m).replace("la iglesia", "la Iglesia")


def comunes(mallas: dict[str, list[list[str]]]) -> list[tuple[int, str]]:
    listas = [[(n, nombre(m)) for n, ms in enumerate(malla, 1) for m in ms] for malla in mallas.values()]
    claves = [{(n, plano(m)) for n, m in lista} for lista in listas]
    filas, vistas = [], set()
    for n, m in listas[0]:
        if all((n, plano(m)) in c for c in claves) and plano(m) not in vistas and not NO_SON.search(m) and not NO.search(m):
            vistas.add(plano(m))
            filas.append((n, m))
    return filas


def filas() -> list[list]:
    base = {}
    for linea in planes._psql("select programa, nivel, duracion_anios from paises_programas where pais = 'PER' and nivel = 'grado' "
                              "and codigo_institucion = '74';").splitlines():
        programa, nivel, anios = linea.split("\t")
        base[plano(programa)] = (programa, nivel, float(anios) if anios else None)
    enlaces = sorted({html.unescape(u) for u in re.findall(r"""https://admision\.uct\.edu\.pe/storage/docsPregrado/[^"'<>)]+?\.pdf""", bajar(INDICE))})
    documentos = {}
    for u in enlaces:
        clave = plano(re.sub(r" SP$", "", unquote(u).split("/")[-1][:-4]))
        if clave in base:
            documentos[clave] = quote(u, safe=":/%")
        else:
            print(f"{clave:60} no está en la base")
    with ThreadPoolExecutor(3) as hilos:
        rutas = [str(r) for r in hilos.map(planes.descargar, documentos.values())]
    with ProcessPoolExecutor(3) as procesos:
        leidas = dict(zip(documentos, procesos.map(leer, rutas)))
    salida = []
    for clave, url in documentos.items():
        programa, nivel, anios = base[clave]
        mallas = leidas[clave]
        largos = {len(m) for m in mallas.values()}
        esperado = round(anios * 2) if anios else 10
        suyas = comunes(mallas) if mallas else []
        ilegible = any("(cid:" in m.lower() for malla in mallas.values() for ms in malla for m in ms)  # letters without a code
        entera = not ilegible and largos == {esperado}  # the last cycles may have only thesis work and internships
        print(f"{programa[-50:]:50} {({k: sum(map(len, v)) for k, v in mallas.items()})} comunes {len(suyas)} {'' if entera else f'AFUERA: ciclos {[len(m) for m in mallas.values()]}, {anios} años'}")
        salida += [["PER", "74", programa, nivel, (n + 1) // 2, f"ciclo {n}", m, url] for n, m in suyas] if entera else []
    return salida


if __name__ == "__main__":
    todas = filas()
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(todas)
    print(len(todas), "materias,", len({f[2] for f in todas}), "carreras")
