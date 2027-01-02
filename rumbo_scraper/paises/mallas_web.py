"""Plans of studies that a university prints on each career's own page, one heading per semester.

* Universidad Técnica Federico Santa María (Chile, SIES 88): a table whose cells go "1º Semestre", "<ul>…</ul>".
* Universidad Privada Domingo Savio (Bolivia): one Elementor toggle per semester, its subjects inside.
* Universidad Andrés Bello (Chile, SIES 20): a page per malla, `<section class="malla-semestre">` with "Semestre N" and one
  `malla-asignatura-nombre` per subject; the page has no title, the career is its address.

    python -m rumbo_scraper.paises.mallas_web SALIDA.tsv

writes the rows `planes cargar` reads. A page joins a program of the base only if both names are the same once accents,
case and "en/mención/con" are left out, and only if the base's duration is within a year of the grid's semesters (the base
also lists, under the same name, shorter programs for those who already hold a degree); a page with a semester missing in
the middle, or with an empty one, is not taken.
"""
from __future__ import annotations

import csv
import html
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes

_SEMESTRE = re.compile(r"^(\d{1,2})(?:er|do|to|mo|vo|no)?[º°.\s]*semestre$", re.I)
SITIOS = {
    ("CHL", "88"): ("https://usm.cl/admision/carreras/", r"https://usm\.cl/admision/carreras/[a-z0-9-]+/"),
    ("BOL", "universidad-privada-domingo-savio"): (
        "https://www.upds.edu.bo/investigacion/carreras-upds-tarija/", r"https://www\.upds\.edu\.bo/carrera/[a-z0-9-]+/"),
    ("CHL", "20"): ("https://admision.unab.cl/malla-sitemap.xml", r"https://admision\.unab\.cl/malla/[a-z0-9-]+/"),
}

# The registry writes "INGENIERIA CIVIL METALURGIA", with the title "INGENIERO CIVIL METALURGICO".
MISMO_PROGRAMA = {"Ingeniería Civil Metalúrgica": "INGENIERIA CIVIL METALURGIA"}

# UNAB's "bachillerato en ciencias" page shows a Health Sciences grid with "8 Electivos Profesionales": not that program's plan.
NO_TOMAR = {"bachillerato en ciencias"}


def _limpio(trozo: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", trozo)).split())


def clave(nombre: str) -> str:
    plano = "".join(c for c in unicodedata.normalize("NFD", nombre.lower()) if unicodedata.category(c) != "Mn")
    return " ".join(p for p in re.findall(r"[a-z0-9]+", plano) if p not in {"en", "de", "del", "la", "mencion", "con", "y"})


def titulo(pagina: str, url: str = "") -> str:
    m = re.search(r"<title>(.*?)</title>", pagina, re.S)
    if m:
        return re.split(r" [-|–] ", _limpio(m.group(1)))[0]
    return url.rstrip("/").rsplit("/", 1)[-1].replace("-", " ")


def malla(pagina: str) -> dict[int, list[str]]:
    """{semester: its subjects}, in the order of the page; {} when it has no whole grid."""
    pagina = re.sub(r"<(script|style)\b.*?</\1>", " ", pagina, flags=re.S | re.I)
    semestres: dict[int, list[str]] = {}
    secciones = re.split(r'<h2 class="malla-semestre-titulo">(.*?)</h2>', pagina, flags=re.S)
    for encabezado, cuerpo in zip(secciones[1::2], secciones[2::2]):
        m = re.fullmatch(r"semestre (\d{1,2})", _limpio(encabezado), re.I)
        if m:
            semestres[int(m.group(1))] = [
                _limpio(x) for x in re.findall(r'<span class="malla-asignatura-nombre">(.*?)</span>', cuerpo, re.S)]
    celdas = [] if semestres else re.findall(r'<div class="td-content">(.*?)</div>', pagina, re.S)
    if any(_SEMESTRE.match(_limpio(celda)) for celda in celdas):
        actual = None
        for celda in celdas:
            m = _SEMESTRE.match(_limpio(celda))
            if m:
                actual = int(m.group(1))
            elif actual and "<li" in celda:
                semestres.setdefault(actual, []).extend(_limpio(x) for x in re.findall(r"<li[^>]*>(.*?)</li>", celda, re.S))
                actual = None
    elif not semestres:
        partes = re.split(r'<a class="elementor-toggle-title"[^>]*>(.*?)</a>', pagina, flags=re.S)
        for encabezado, cuerpo in zip(partes[1::2], partes[2::2]):
            m = _SEMESTRE.match(_limpio(encabezado))
            if m and int(m.group(1)) not in semestres:
                materias = [_limpio(x) for x in re.findall(r'<(?:h[1-6]|li|p)\b[^>]*>(.*?)</(?:h[1-6]|li|p)>', cuerpo, re.S)]
                # The page prints the semester again for phones, under its own heading.
                corte = next((i for i, x in enumerate(materias) if _SEMESTRE.match(x)), len(materias))
                semestres[int(m.group(1))] = materias[:corte]
    semestres = {n: [m for m in ms if m] for n, ms in semestres.items()}
    if not semestres or sorted(semestres) != list(range(1, max(semestres) + 1)) or not all(semestres.values()):
        return {}
    return semestres


def _pagina(url: str) -> str:
    """The page's text, after up to three tries (UNAB answers 503 to a quick run of pages); "" if it never comes."""
    for intento in range(3):
        try:
            return planes.descargar(url).read_text(errors="ignore")
        except ValueError as error:
            print(f"  {error}", file=sys.stderr)
            time.sleep(5 * (intento + 1))
    return ""


def escribir(destino: Path) -> None:
    filas, notas = [], []
    for (pais, codigo), (indice, patron) in SITIOS.items():
        base = [r.split("\t") for r in planes._psql(
            f"select programa, nivel, string_agg(coalesce(duracion_anios::text, ''), ',') from paises_programas "
            f"where pais='{pais}' and codigo_institucion='{codigo}' "
            "and nivel in ('grado','pregrado','tecnicatura') and not tiene_plan group by 1, 2;").splitlines() if r]
        por_clave: dict[str, list[tuple[str, str, list[float]]]] = {}
        for programa, nivel, duraciones in base:
            por_clave.setdefault(clave(programa), []).append(
                (programa, nivel, [float(d) for d in duraciones.split(",") if d]))
        urls = sorted(set(re.findall(patron, planes.descargar(indice).read_text(errors="ignore"))))
        with ThreadPoolExecutor(2) as hilos:
            paginas = list(hilos.map(_pagina, urls))
        for url, pagina in zip(urls, paginas):
            semestres, nombre = malla(pagina), titulo(pagina, url)
            if clave(nombre) in {clave(x) for x in NO_TOMAR}:
                semestres = {}
            destinos = [(programa, nivel) for programa, nivel, duraciones in por_clave.get(
                clave(MISMO_PROGRAMA.get(nombre, nombre)), []) if semestres and all(
                    abs(d - len(semestres) / 2) <= 1 for d in duraciones)]
            total = sum(map(len, semestres.values()))
            notas.append(f"{codigo[:12]:12} {nombre[:62]:62} {len(semestres):2} sem {total:3} mat -> {len(destinos)} prog")
            for programa, nivel in destinos:
                filas += [[pais, codigo, programa, nivel, (n + 1) // 2, f"semestre {n}", m, url]
                          for n, ms in sorted(semestres.items()) for m in ms]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print("\n".join(notas))
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
