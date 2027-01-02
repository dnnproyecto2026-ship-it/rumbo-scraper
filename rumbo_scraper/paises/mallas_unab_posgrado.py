"""Plans of the postgraduate programmes of Universidad Andrés Bello (Chile, SIES 20), from each programme's own page on
postgrado.unab.cl/programas/<programa>/.

The page prints its grid as `mallas_web` reads it for UNAB's careers: one `<section class="malla-semestre">` per period
("Semestre 1", "Trimestre 2", "Módulo 3"…), one `malla-asignatura-nombre` per subject. The programme is the page's
<h1>.

    python -m rumbo_scraper.paises.mallas_unab_posgrado SALIDA.tsv

reads the magísteres' and MBAs' addresses from https://postgrado.unab.cl/programa-sitemap.xml, each page through
`planes.descargar`, one every four seconds (the site answers 503 to a quicker run; such a page is left for another run). A page joins a programme of the base only if both names are the same once
accents, case and "en/de/mención/con/y" are left out and the page's kind (Magíster, Doctorado, Diplomado…) is the base's
level. A page with more than one grid (one per modality) is taken only when they are all the same; a page with a period
missing in the middle or an empty period keeps it out, as does a single subject; a slot of electives is not a subject and
is left out, and so are the subjects of a single mención. The doctorates' pages move to doctorados.unab.cl (403) and the diplomas print their plan as a picture: neither is read. A semester's year is (n + 1) // 2; trimesters, cuatrimesters and modules have no year the page states.
"""
from __future__ import annotations

import csv
import hashlib
import re
import sys
import time
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_web import _limpio, clave

PAIS, CODIGO = "CHL", "20"
SITEMAP = "https://postgrado.unab.cl/programa-sitemap.xml"
_PAGINA = re.compile(r"https://postgrado\.unab\.cl/programas/(?:magister|mba|tech-mba|master)[a-z0-9-]*/")
_PERIODO = re.compile(r"^(semestre|trimestre|cuatrimestre|m[oó]dulo|bimestre|a[nñ]o)\s+(\d{1,2})$", re.I)
_NIVEL = [(re.compile(r"^(mag[ií]ster|mba|master|m[aá]ster)\b", re.I), "maestria"),
          (re.compile(r"^doctorado\b", re.I), "doctorado"),
          (re.compile(r"^(diplomado|post[ií]tulo|programa de diplomado)\b", re.I), "diplomado"),
          (re.compile(r"^(especialidad|especializaci[oó]n|programa de especializaci[oó]n)\b", re.I), "especializacion")]
# A slot ("ELECTIVO", "Electivo II", "Optativo de Profundización") is not a subject: it is left out, the rest is kept.
_CUPO = re.compile(r"^(asignatura |curso )?(electiv|optativ)", re.I)
# A subject of one mención ("Mención Cuidados Clínicos: Cuidados Clínicos Avanzados I"): the programme of the base is one for
# all its menciones, so only what they share is its plan.
_DE_MENCION = re.compile(r"^menci[oó]n\b[^:]*:", re.I)


def titulo(pagina: str) -> str:
    """The programme's name, from the page's <h1> (its <title> is written for search engines: "Magíster Ingeniería Industrial | Postgrado Unab")."""
    m = re.search(r"<h1[^>]*>(.*?)</h1>", pagina, re.S)
    return _limpio(m.group(1)) if m else ""


def nivel_de(nombre: str) -> str:
    return next((nivel for patron, nivel in _NIVEL if patron.search(nombre)), "")


def mallas(pagina: str) -> list[tuple[str, dict[int, list[str]]]]:
    """Every grid of the page: (kind of period, {n: subjects}); a grid that is not whole is left out."""
    pagina = re.sub(r"<(script|style)\b.*?</\1>", " ", pagina, flags=re.S | re.I)
    hechas = []
    for slide in re.split(r'<div\s+class="malla-carrera-slide"(?=[\s>])', pagina)[1:]:
        periodos: dict[int, list[str]] = {}
        tipos = set()
        secciones = re.split(r'<h2 class="malla-semestre-titulo">(.*?)</h2>', slide, flags=re.S)
        for encabezado, cuerpo in zip(secciones[1::2], secciones[2::2]):
            m = _PERIODO.match(_limpio(encabezado))
            if not m:
                periodos = {}
                break
            tipos.add(m.group(1).lower().replace("ó", "o").replace("ñ", "n"))
            periodos.setdefault(int(m.group(2)), []).extend(
                _limpio(x) for x in re.findall(r'<span class="malla-asignatura-nombre">(.*?)</span>', cuerpo, re.S))
        vistas: set[str] = set()  # a name printed twice in the grid is one subject
        periodos = {n: [x for x in ms if x and not _CUPO.match(x) and not _DE_MENCION.match(x)
                        and not (x.lower() in vistas or vistas.add(x.lower()))] for n, ms in periodos.items()}
        if (len(tipos) == 1 and periodos and sorted(periodos) == list(range(1, max(periodos) + 1))
                and all(periodos.values()) and sum(map(len, periodos.values())) > 1):
            hechas.append((tipos.pop(), periodos))
        else:
            hechas.append(("", {}))
    return hechas


def _pagina(url: str) -> str:
    """The page, through the plans' cache (so the verifier reads the same copy); "" when the site does not answer."""
    if not any(planes.CACHE.glob(hashlib.md5(url.encode()).hexdigest() + ".*")):
        time.sleep(4)
    return planes.descargar(url).read_text(errors="ignore")


def escribir(destino: Path) -> None:
    base = [r.split("\t") for r in planes._psql(
        f"select programa, nivel from paises_programas where pais='{PAIS}' and codigo_institucion='{CODIGO}' "
        "and nivel in ('maestria','doctorado','diplomado','especializacion') and not tiene_plan group by 1, 2;").splitlines() if r]
    por_clave: dict[tuple[str, str], list[str]] = {}
    for programa, nivel in base:
        por_clave.setdefault((clave(programa), nivel), []).append(programa)
    filas, notas = [], []
    for url in sorted(set(_PAGINA.findall(planes.descargar(SITEMAP).read_text(errors="ignore")))):
        try:
            pagina = _pagina(url)
        except ValueError as error:
            notas.append(f"sin pagina  {url}  {error}")
            continue
        nombre = titulo(pagina)
        nivel = nivel_de(nombre)
        destinos = por_clave.get((clave(nombre), nivel), [])
        if not destinos:
            continue
        hechas = mallas(pagina)
        distintas = {repr(m) for m in hechas}
        if not hechas or len(distintas) != 1 or not hechas[0][1]:
            notas.append(f"sin malla   {nombre[:70]:70} grillas={len(hechas)} distintas={len(distintas)}")
            continue
        tipo, periodos = hechas[0]
        total = sum(map(len, periodos.values()))
        notas.append(f"tomada      {nombre[:70]:70} {len(periodos)} {tipo} {total} mat -> {len(destinos)} prog")
        for programa in destinos:
            filas += [[PAIS, CODIGO, programa, nivel, (n + 1) // 2 if tipo == "semestre" else (n if tipo == "ano" else ""),
                       f"{tipo} {n}".replace("ano ", "año ").replace("modulo ", "módulo "), m, url]
                      for n, ms in sorted(periodos.items()) for m in ms]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print("\n".join(sorted(notas)))
    print(f"{len(filas)} filas, {len({f[2] for f in filas})} programas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
