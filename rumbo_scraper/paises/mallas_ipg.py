"""Plans of studies of IPG (Chile), from the HTML grid each career's page embeds: a column per term, row by row.

    python -m rumbo_scraper.paises.mallas_ipg SALIDA.tsv

writes the rows `planes cargar` reads. The in-person grid goes before the online one. A grid whose cells do not fill its
rows, or with a term without subjects, is not taken.
"""
from __future__ import annotations

import csv
import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_duoc import nombre_de
from rumbo_scraper.paises.mallas_pdf_peru import _bajar, _entera
from rumbo_scraper.paises.mallas_web import clave

INDICE = "https://admision.ipg.cl/carrera-sitemap.xml"
CODIGO = "113"
# As the site names the career → as the official registry does.
MISMO_PROGRAMA = {
    "tns en enfermeria": "TECNICO EN ENFERMERIA DE NIVEL SUPERIOR",
    "tns en ciencia de datos": "tecnico de nivel superior en ciencias de datos",
    "tns en construccion": "tecnico de nivel superior en construccion civil",
    "ingenieria de ejecucion en electricidad": "ingenieria en electricidad",
    "ingenieria de ejecucion en electricidad plan de continuidad": "ingenieria en electricidad plan de continuidad",
    "administracion publica mencion desarrollo local y regional": "administracion publica mencion gestion desarrollo local y regional",
}


def malla(pagina: str) -> tuple[int, dict[int, list[str]]]:
    """(terms in a year, {term: subjects})."""
    ciclos: dict[int, list[str]] = {}
    por_anio = 0
    for bloque in re.split(r'<div class="bloque"', pagina)[1:]:
        medidas = re.search(r"--cols:(\d+);--filas:(\d+)", bloque)
        grilla = re.search(r'<div class="grid">(.*?)</div>\s*</div>', bloque, re.S)
        rotulos = re.findall(r'class="ciclo"[^>]*>\s*(CICLO|SEMESTRE) (\d+)\s*<', bloque, re.I)
        if not medidas or not grilla or len(rotulos) != int(medidas[1]):
            return 0, {}
        celdas = re.findall(r"<div([^>]*)>(.*?)(?=<div|$)", grilla[1] + "</div>", re.S)
        if len(celdas) != int(medidas[1]) * int(medidas[2]) or any("span" in a for a, _ in celdas):
            return 0, {}
        por_anio = 5 if rotulos[0][0].upper() == "CICLO" else 2
        numeros = [int(n) for _, n in rotulos]
        ciclos.update({n: [] for n in numeros})
        for i, (_, cuerpo) in enumerate(celdas):
            texto = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r'<span class="mk">.*?</span>', "", cuerpo))).split())
            if texto:
                ciclos[numeros[i % len(numeros)]].append(nombre_de(texto.upper()))
    # The plan for people who already hold a technical degree starts at the fifth semester: it is the first of its own plan.
    primero = min(ciclos, default=1)
    return por_anio, _entera({n - primero + 1: ms for n, ms in ciclos.items()})


def programa_de(archivo: str) -> str:
    nombre = re.sub(r"-(online|presencial)\.html$", "", archivo).replace("-", " ")
    nombre = MISMO_PROGRAMA.get(nombre, nombre)
    return re.sub(r"^tns ", "tecnico de nivel superior ", nombre)


def escribir(destino: Path) -> None:
    indice = _bajar(INDICE)
    urls = sorted(set(re.findall(r"https://admision\.ipg\.cl/carrera/[a-z0-9-]+/", indice.read_text(errors="ignore") if indice else "")))
    with ThreadPoolExecutor(4) as hilos:
        paginas = [p.read_text(errors="ignore") if p else "" for p in hilos.map(_bajar, urls)]
        mallas = sorted({m for p in paginas for m in re.findall(
            r"https://admision\.ipg\.cl/wp-content/uploads/mallas-\d+/[^\"' ]+\.html", p)}, key=lambda m: ("presencial" not in m, m))
        leidas = [malla(p.read_text(errors="ignore")) if p else (0, {}) for p in hilos.map(_bajar, mallas)]
    base: dict[str, list[tuple[str, str, float]]] = {}
    for renglon in planes._psql("select programa, nivel, coalesce(max(duracion_anios), 0) from paises_programas where pais='CHL' "
                                f"and codigo_institucion='{CODIGO}' and nivel in ('grado','tecnicatura','pregrado') "
                                "and not tiene_plan group by 1, 2;").splitlines():
        if renglon:
            programa, nivel, anios = renglon.split("\t")
            base.setdefault(clave(programa), []).append((programa, nivel, float(anios)))
    filas = []
    for url, (por_anio, ciclos) in zip(mallas, leidas):
        nombre = programa_de(url.rsplit("/", 1)[-1])
        largo = max(ciclos, default=0) / (por_anio or 1)
        destinos = base.pop(clave(nombre), []) if ciclos else []
        for programa, _, anios in destinos:
            if anios and abs(anios - largo) > 1:
                print(f"{programa}: la malla es de {largo:.1f} años y el registro dice {anios:.1f}")
        destinos = [(p, n) for p, n, anios in destinos if not anios or abs(anios - largo) <= 1]
        print(f"{nombre[:80]:80} {len(ciclos):2} x{por_anio} {sum(map(len, ciclos.values())):3} mat -> {len(destinos)} prog")
        periodo = "bimestre" if por_anio == 5 else "semestre"
        filas += [["CHL", CODIGO, programa, nivel, (n - 1) // por_anio + 1, f"{periodo} {n}", m, url]
                  for programa, nivel in destinos for n, ms in sorted(ciclos.items()) for m in ms]
    print("sin plan: " + "; ".join(sorted(p for ps in base.values() for p, _, _ in ps)))
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
