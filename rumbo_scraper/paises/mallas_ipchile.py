"""Plans of studies of IP de Chile, from each career's page: a panel per semester (per year in
the online plans, which are kept with the year alone), in a tab per modality.
A subject drawn in two terms of the same year is one subject.

    python -m rumbo_scraper.paises.mallas_ipchile SALIDA.tsv

writes the rows `planes cargar` reads. The regular plan is taken, the in-person one first; the plans for people who
already hold a degree are left out, and so is a plan with a semester without subjects.
"""
from __future__ import annotations

import csv
import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar, _entera
from rumbo_scraper.paises.mallas_web import clave

INDICE = "https://www.ipchile.cl/carreras-sitemap.xml"
CODIGO = "123"


def mallas(pagina: str) -> dict[str, dict[int, list[str]]]:
    """{modality: {semester: subjects}}."""
    salida: dict[str, dict[int, list[str]]] = {}
    trozos = re.split(r'id="malla_([a-z0-9_]+?)_s_(\d+)"', pagina)
    for modalidad, n, cuerpo in zip(trozos[1::3], trozos[2::3], trozos[3::3]):
        nombres = [" ".join(html.unescape(re.sub("<[^>]+>", " ", x)).split()) for x in re.findall(r'class="card-title">(.*?)</p>', cuerpo, re.S)]
        salida.setdefault(modalidad, {}).setdefault(int(n), []).extend(dict.fromkeys(x for x in nombres if x))
    return salida


def por_anio(pagina: str, modalidad: str) -> int:
    """Panels in a year, as the tabs of the modality say: 2 (SEMESTRE), 1 (AÑO) or 0 (neither, or both)."""
    rotulos = {html.unescape(x).upper() for x in re.findall(
        rf"tabActivo == 'malla_{modalidad}_s_\d+'\">\s*([^\s<]+)\s*<br", pagina)}
    return {("SEMESTRE",): 2, ("AÑO",): 1}.get(tuple(rotulos), 0)


def elegir(todas: dict[str, dict[int, list[str]]]) -> tuple[str, dict[int, list[str]]]:
    regulares = {m: c for m, c in todas.items() if m.startswith("regular") and _entera(c)}
    if not regulares:
        return "", {}
    modalidad = min(regulares, key=lambda m: ("presencial" not in m or "semi" in m, len(m), m))
    return modalidad, regulares[modalidad]


def escribir(destino: Path) -> None:
    indice = _bajar(INDICE)
    urls = sorted(set(re.findall(r"https://www\.ipchile\.cl/carreras/[a-z0-9-]+/", indice.read_text(errors="ignore") if indice else "")))
    with ThreadPoolExecutor(4) as hilos:
        paginas = [p.read_text(errors="ignore") if p else "" for p in hilos.map(_bajar, urls)]
    base: dict[str, list[tuple[str, str, float]]] = {}
    for renglon in planes._psql("select programa, nivel, coalesce(max(duracion_anios), 0) from paises_programas where pais='CHL' "
                                f"and codigo_institucion='{CODIGO}' and nivel in ('grado','tecnicatura','pregrado') "
                                "and not tiene_plan group by 1, 2;").splitlines():
        if renglon:
            programa, nivel, anios = renglon.split("\t")
            base.setdefault(clave(programa), []).append((programa, nivel, float(anios)))
    filas = []
    for url, pagina in zip(urls, paginas):
        nombre = url.rstrip("/").rsplit("/", 1)[-1].replace("-", " ").removesuffix(" 2")
        todas = mallas(pagina)
        modalidad, ciclos = elegir(todas)
        en_anio = por_anio(pagina, modalidad)
        if not en_anio:
            ciclos = {}
        destinos: list[tuple[str, str, float]] = []
        for variante in dict.fromkeys([nombre, nombre.replace("tecnico de nivel superior en", "tecnico en"),
                                       nombre.replace("tecnico en", "tecnico de nivel superior en")]):
            if ciclos and not destinos:
                destinos = base.pop(clave(variante), [])
        sin_prefijo = clave(re.sub(r"^tecnico (de nivel superior )?(en )?", "", nombre))
        if ciclos and not destinos and nombre.startswith("tecnico") and all(d[1] == "tecnicatura" for d in base.get(sin_prefijo, [])):
            destinos = base.pop(sin_prefijo, [])
        largo = max(ciclos, default=0) / (en_anio or 1)
        for programa, _, anios in destinos:
            if anios and abs(anios - largo) > 1:
                print(f"{programa}: la malla es de {largo:.1f} años y el registro dice {anios:.1f}")
        destinos = [d for d in destinos if not d[2] or abs(d[2] - largo) <= 1]
        print(f"{nombre[:66]:66} {len(ciclos):2} x{en_anio} {sum(map(len, ciclos.values())):3} mat -> {len(destinos)} prog  {modalidad or list(todas)}")
        filas += [["CHL", CODIGO, programa, nivel, (n - 1) // en_anio + 1, f"semestre {n}" if en_anio == 2 else "", m, url]
                  for programa, nivel, _ in destinos for n, ms in sorted(ciclos.items()) for m in ms]
    print("sin plan: " + "; ".join(sorted(p for ps in base.values() for p, _, _ in ps)))
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
