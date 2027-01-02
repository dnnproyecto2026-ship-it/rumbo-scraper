"""Plans of studies of the Universidad Católica del Uruguay, from each program's own page on carreras.ucu.edu.uy.

The page names its plan (``var PlanId``, ``var CarreraId``) and fills "Cursos obligatorios" from the university's own
``aajax_getcursosobligatorios.aspx?PLAN,CARRERA``: a JSON whose ``periodo`` holds one ``<ul data-year='N'>`` per year,
one ``<li class='year__item'>`` per course. That address is the row's source, so the verifier reads the same names.

    python -m rumbo_scraper.paises.mallas_ucu SALIDA.tsv [--por-titulo | --posgrados]

A page joins a program of the base only if both names are the same once accents, case, "en/de/mención/con" and the
words "carrera", "–semipresencial/virtual" are left out. The same career is offered at several campuses (the address
ends in ``--mvd--presencial``, ``--salto--``…): when their lists differ the program gets none, since the base keeps one
program per name; the electives, "Core UCU" and English requirement are not courses of the plan and are not read.
"""
from __future__ import annotations

import csv
import hashlib
import html
import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_web import clave

PAIS, CODIGO = "URY", "universidad-catolica-del-uruguay"
SITEMAP = "https://carreras.ucu.edu.uy/programas/sitemaps_files/2026-12-24003007/sitemap-0001.xml.gz"
AJAX = "https://carreras.ucu.edu.uy/programas/aajax_getcursosobligatorios.aspx?{plan},{carrera}"
_SOBRAN = {"carrera", "semipresencial", "virtual", "modalidad", "presencial", "online", "licenciatura", "maestria",
           "tecnicatura", "doctorado", "postgrado", "especializacion", "especialidad"}
# The kind of page, from the start of its address, and the base's level for it.
NIVELES = {"carrera": "grado", "licenciatura": "grado", "maestria": "maestria", "tecnicatura": "tecnicatura",
           "doctorado": "doctorado", "especialidad": "especializacion", "postgrado": "especializacion",
           "diplomatura": "especializacion"}
# A career whose page could be either of two programs of the base with the same length: not joined.
DUDOSAS = {"inteligencia artificial ciencia datos"}
# Pages whose name is not the base's, joined by the title the page itself awards ("Título de grado: ..."): the base's
# programme for each. The shorter titles of the same page (Licenciado/a en Diseño Arquitectónico, en Agronomía, en IA)
# are not joined: the page does not say which courses they leave out.
POR_TITULO = {
    ("grado", "agronomia"): "Ingeniería Agronómica",
    ("grado", "filosofia"): "Filosofía",
    ("grado", "gestion humana"): "Licenciatura en Recursos Humanos y Relaciones Laborales Licenciatura en Gestión Humana y Relaciones Laborales",
    ("grado", "ingenieria audiovisual"): "Licenciatura en Ingeniería Audiovisual",
    ("grado", "ingenieria telecomunicaciones"): "Ingeniería en Telecomunicaciones1",
    ("grado", "inteligencia artificial ciencia datos"): "Ingeniería en Inteligencia Artificial y Ciencia de Datos",
}
# Careers whose campuses have different plans: each one is loaded with its campus.
POR_SEDE = {("grado", "direccion empresas"): "Licenciatura en Dirección de Empresas", ("grado", "notariado"): "Notariado"}
SEDES = {"mvd": "Montevideo", "pde": "Maldonado", "salto": "Salto"}
# Pages whose "obligatorios" are a menu of every emphasis' courses, not one plan.
MENUS = {("maestria", "ciencias ingenieria")}
# A slot of the grid ("Créditos Electivos", "Seminarios Electivos"), not a course.
_HUECO = re.compile(r"^(?:(?:cr[eé]ditos|cursos|materias|seminarios|actividades formativas)\s+)?electiv[ao]s$", re.I)

# Postgraduate pages of postgrados.ucu.edu.uy, joined by the title each page awards: {page: (programme of the base, tabs
# that are years)}. The other tabs are lists of electives; None: the tabs are kinds of course, so no year is known.
POSGRADOS_VER = "https://postgrados.ucu.edu.uy/programas/ver/"
POSGRADOS = {
    "maestria-en-cambio-organizacional-en-entornos-digitales": ("Maestría en Cambio Organizacional en Entornos Digitales – Semipresencial", 2),
    "maestria-en-liderazgo-y-gestion-educativa": ("Maestría en Liderazgo y Gestión Educativa – Semipresencial", 2),
    "maestria-en-ortodoncia": ("Maestría en Ortodoncia", 3),
    "maestria-en-rehabilitacion-oral": ("Maestría en Rehabilitación Oral", 3),
    "maestria-en-psicoterapia-cognitiva-en-ninos-y-familia-modalidad-first-experience": ("Maestría en Psicoterapia Cognitiva en Niños y Familia", 2),
    "maestria-en-psicoterapia-cognitiva-de-adultos-y-familias-modalidad-first-experience": ("Maestría en Psicoterapia Cognitiva", 2),
    "maestria-en-salud-y-pnie": ("Maestría en Salud y Psiconeuroinmunoendocrinología", 2),
    "maestria-en-psicoterapia-psicologia-analitica-junguiana": ("Maestría en Psicoterapia orientación Psicología Analítica Junguiana", None),
    # The Ministry's list keeps the older name; both pages say "Carrera reconocida por el MEC". One tab for the whole programme.
    "maestria-en-fisioterapia-traumatologica": ("Maestría en Fisioterapia con énfasis en Ortopedia y Traumatología", None),
    "diplomatura-en-diabetologia": ("Especialización en Diabetología", None),
}
AJAX_POSGRADOS = "https://postgrados.ucu.edu.uy/programas/aajax_getcursosobligatorios.aspx?{plan},{carrera}"
# The final work, the practice and the electives' slot are not courses.
_NO_CURSO = re.compile(r"^(trabajo final( de)? maestr[ií]a.*|pr[aá]ctica profesional|pr[aá]ctica cl[ií]nica(?! basada).*|electivas|actividades formativas electivas)$", re.I)


def _bajar(url: str) -> bytes:
    """Through the plans' cache, so the verifier later reads the very same copy."""
    if not any(planes.CACHE.glob(hashlib.md5(url.encode()).hexdigest() + ".*")):
        time.sleep(1)  # one request a second to the university
    try:
        return planes.descargar(url).read_bytes()
    except ValueError:
        return b""


def _limpio(trozo: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", trozo)).split())


def clave_ucu(nombre: str) -> str:
    return " ".join(p for p in clave(nombre).split() if p not in _SOBRAN)


def paginas() -> list[str]:
    import gzip

    xml = gzip.decompress(_bajar(SITEMAP)).decode("utf-8", "ignore")
    return sorted({u for u in re.findall(r"<loc>([^<]+)</loc>", xml) if "/programas/ver/" in u})


def leer_pagina(url: str) -> dict | None:
    pagina = _bajar(url).decode("utf-8", "ignore")
    plan = re.search(r"var PlanId\s*=\s*'(\d+)'", pagina)
    carrera = re.search(r"var CarreraId\s*=\s*'(\d+)'", pagina)
    titulo = re.search(r"<h1[^>]*>.*?<strong>(.*?)</strong>", pagina, re.S)
    if not (plan and carrera and titulo):
        return None
    tipo = url.split("/ver/", 1)[1].split("-", 1)[0]
    if tipo not in NIVELES:
        return None
    return {"url": url, "nivel": NIVELES[tipo], "titulo": _limpio(titulo.group(1)), "fuente": AJAX.format(plan=plan.group(1), carrera=carrera.group(1))}


def malla(crudo: bytes) -> dict[int, list[str]]:
    """{year: its courses} from the JSON; {} when a year is missing in the middle or empty."""
    try:
        periodo = json.loads(crudo.decode("utf-8", "ignore")).get("periodo") or ""
    except ValueError:
        return {}
    anios: dict[int, list[str]] = {}
    for anio, cuerpo in re.findall(r"<ul[^>]*data-year='(\d+)'[^>]*>(.*?)</ul>", periodo, re.S):
        anios[int(anio)] = [n for n in (_limpio(x) for x in re.findall(r"<li[^>]*>(.*?)</li>", cuerpo, re.S)) if n]
    if not anios or sorted(anios) != list(range(1, max(anios) + 1)) or not all(anios.values()):
        return {}
    return anios


def sede_de(url: str) -> str:
    return SEDES[url.split("/ver/", 1)[1].split("--")[1]]


def filas_de(programa: str, nivel: str, fuente: str, grilla: dict[int, list[str]], sede: str = "") -> list[list]:
    return [[PAIS, CODIGO, programa, nivel, anio, "", curso, fuente, "", sede]
            for anio, cursos in grilla.items() for curso in dict.fromkeys(c for c in cursos if not _HUECO.match(c))]


def por_titulo_y_sede(urls: list[str]) -> list[list]:
    """The careers of POR_TITULO and POR_SEDE."""
    filas, vistos = [], {}
    for url in urls:
        datos = leer_pagina(url)
        if not datos:
            continue
        k = (datos["nivel"], clave_ucu(datos["titulo"]))
        if k not in POR_TITULO and k not in POR_SEDE:
            continue
        grilla = malla(_bajar(datos["fuente"]))
        if not grilla:
            raise SystemExit(f"plan vacío: {url}")
        if k in POR_SEDE:
            filas += filas_de(POR_SEDE[k], k[0], datos["fuente"], grilla, sede_de(url))
        elif k not in vistos:
            vistos[k] = grilla
            filas += filas_de(POR_TITULO[k], k[0], datos["fuente"], grilla)
        elif vistos[k] != grilla:
            raise SystemExit(f"sedes con planes distintos: {url}")
    return filas


def filas_posgrado(programa: str, anios: int | None, fuente: str, grilla: dict[int, list[str]], nivel: str = "maestria") -> list[list]:
    if anios:
        grilla = {a: c for a, c in grilla.items() if a <= anios}
    filas = filas_de(programa, nivel, fuente, {a: [c for c in cursos if not _NO_CURSO.match(c)] for a, cursos in grilla.items()})
    return filas if anios else [[*f[:4], "", *f[5:]] for f in filas]


def posgrados() -> list[list]:
    filas = []
    for pagina, (programa, anios) in POSGRADOS.items():
        datos = leer_pagina(POSGRADOS_VER + pagina)
        if not datos:
            raise SystemExit(f"página sin plan: {pagina}")
        fuente = AJAX_POSGRADOS.format(**dict(zip(("plan", "carrera"), datos["fuente"].rsplit("?", 1)[1].split(","))))
        grilla = malla(_bajar(fuente))
        if len(grilla) < (anios or 1):
            raise SystemExit(f"plan vacío: {pagina}")
        filas += filas_posgrado(programa, anios, fuente, grilla, datos["nivel"])
    return filas


def main(argv: list[str]) -> None:
    salida = Path(argv[0])
    if "--posgrados" in argv:
        filas = posgrados()
        with open(salida, "w", encoding="utf-8", newline="") as fh:
            escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
            escritor.writerow(planes.COLUMNAS[:8])
            escritor.writerows(f[:8] for f in filas)
        print(f"{len(filas)} filas en {salida}", file=sys.stderr)
        return
    if "--por-titulo" in argv:
        extra = ["https://carreras.ucu.edu.uy/programas/ver/licenciatura-en-ingenieria-audiovisual--mvd--presencial"]
        filas = por_titulo_y_sede(sorted({*paginas(), *extra}))
        with open(salida, "w", encoding="utf-8", newline="") as fh:
            escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
            escritor.writerow([*planes.COLUMNAS[:8], "modalidad", "sede"])
            escritor.writerows(filas)
        print(f"{len(filas)} filas en {salida}", file=sys.stderr)
        return
    base = planes._psql(
        f"select programa, nivel, coalesce(duracion_anios::text, '') from paises_programas where pais = '{PAIS}' and codigo_institucion = '{CODIGO}' "
        "and not tiene_plan;")
    por_clave: dict[tuple[str, str], list[tuple[str, str, str]]] = defaultdict(list)
    for linea in base.splitlines():
        if linea.strip():
            programa, nivel, duracion = linea.split("\t")
            por_clave[(nivel, clave_ucu(programa))].append((programa, nivel, duracion))
    mallas: dict[tuple[str, str], list[tuple[str, dict]]] = defaultdict(list)
    for url in paginas():
        datos = leer_pagina(url)
        if not datos:
            print(f"  sin plan: {url}", file=sys.stderr)
            continue
        grilla = malla(_bajar(datos["fuente"]))
        if not grilla:
            print(f"  plan vacío: {datos['titulo']} {url}", file=sys.stderr)
            continue
        mallas[(datos["nivel"], clave_ucu(datos["titulo"]))].append((datos["fuente"], grilla))
        print(f"  {datos['titulo']}: {sum(map(len, grilla.values()))} cursos en {len(grilla)} años", file=sys.stderr)
    filas = []
    for k, ofertas in sorted(mallas.items()):
        programas = por_clave.get(k, [])
        if k in MENUS:
            print(f"  lista de cursos de todos los énfasis, no se carga: {k}", file=sys.stderr)
            continue
        if k in POR_TITULO or k in POR_SEDE:
            continue  # with --por-titulo
        if k[1] in DUDOSAS:
            print(f"  dos programas posibles, no se carga: {k}", file=sys.stderr)
            continue
        if not programas:
            print(f"  sin programa en la base: {k}", file=sys.stderr)
            continue
        if len({json.dumps(g, sort_keys=True) for _, g in ofertas}) > 1:
            print(f"  sedes con planes distintos, no se carga: {k}", file=sys.stderr)
            continue
        fuente, grilla = ofertas[0]
        for programa, nivel, duracion in dict.fromkeys(programas):
            if duracion and round(float(duracion)) != len(grilla):
                print(f"  {programa}: {duracion} años en la base, {len(grilla)} en el plan; no se carga", file=sys.stderr)
                continue
            for anio, cursos in grilla.items():
                for curso in dict.fromkeys(c for c in cursos if not _HUECO.match(c)):
                    filas.append([PAIS, CODIGO, programa, nivel, anio, "", curso, fuente])
    with open(salida, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow(planes.COLUMNAS[:8])
        escritor.writerows(filas)
    print(f"{len(filas)} filas en {salida}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])
