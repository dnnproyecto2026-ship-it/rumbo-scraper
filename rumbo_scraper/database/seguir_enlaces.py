"""Follow the links from a career's page to its plan, two hops deep, with code only.

    python -m rumbo_scraper.database.seguir_enlaces [SIGLA ...] [--limite N] [--paralelo 4]

The survey (``sondeo_universidades``) says where each pending career's page is and, often, the page it links for its
plan. The general reader follows one link from a page; many universities need two ("Carrera" -> "Plan de estudios" ->
"Plan 2019" -> the year-by-year list or a PDF), or keep the plan in a link the first page only names by the career. For
each career of ``data/planes_ia_tareas.csv`` this starts at the page the survey points to and follows, inside the
university's own site, only the links that say they are a plan, a curriculum, a year of study, or that name the
career. A page is taken as the plan when the general reader finds subjects under years (``generico.leer_plan``) or a
linked document gives them (``generico.leer_plan_documento``), and the page or document names the career.

Nothing is written to the base here. The result goes to ``data/planes_enlaces.csv`` in the shape of the AI reader's file
(a row per career, one subject per line, "año | nombre") and ``planes_manuales`` takes it, which checks every subject
literally against the document, that the link is on the university's own site and that it reads as a whole plan:

    python -m rumbo_scraper.database.planes_manuales data/planes_enlaces.csv --apply

A career already tried is not tried again for two weeks (``data/planes_enlaces_vistos.csv``).
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from rumbo_scraper.database.descubrir_enlaces import _plano, palabras_de
from rumbo_scraper.database.planes_ia import enlace_candidato

TAREAS = Path("data/planes_ia_tareas.csv")
SONDEO = Path("entregables/avance/sondeo_universidades.csv")
SALIDA = Path("data/planes_enlaces.csv")
VISTOS = Path("data/planes_enlaces_vistos.csv")
CAMPOS = ["universidad", "carrera", "duracion_anios", "donde_buscar", "pista", "link_del_plan_usado",
          "materias (una por renglón: año | nombre)", "cargado_por", "revisado_por", "notas", "nombre_universidad", "carrera_id"]
PROFUNDIDAD = 2
PAGINAS_POR_CARRERA = 10
ENLACES_POR_PAGINA = 6
REPETIR_A_LOS = 14
MINIMO_DE_MATERIAS = 12
CARGADO_POR = "lector enlaces (código; cotejo literal)"
_ES_PLAN = re.compile(r"(?i)plan(?:es)?\s*(?:de\s*)?estudios?|curr[ií]cula|curricular|materias|asignaturas|"
                      r"estructura\s+curricular|malla|plan\s+\d{4}|a[ñn]o\b")
_NO_ES_PLAN = re.compile(r"(?i)plan\s+estrat[ée]gico|plan\s+institucional|calendario|arancel|reglamento|"
                         r"cronograma|horarios?|mesas?\s+de\s+examen|programa\s+anal[ií]tico|login|facebook|instagram|"
                         r"twitter|youtube|whatsapp|mailto:|tel:")
_ESCRITURA = threading.Lock()


def _vistos() -> dict[str, date]:
    if not VISTOS.exists():
        return {}
    with VISTOS.open(encoding="utf-8") as archivo:
        return {f[0]: date.fromisoformat(f[1]) for f in csv.reader(archivo, delimiter=";") if len(f) >= 2}


def _anotar_visto(clave: str) -> None:
    with _ESCRITURA, VISTOS.open("a", encoding="utf-8") as archivo:
        csv.writer(archivo, delimiter=";").writerow([clave, date.today().isoformat()])


def tareas(siglas: list[str]) -> list[dict[str, str]]:
    """The careers to follow a link for, each with the page to start from."""
    if not TAREAS.exists():
        return []
    sondeo: dict[str, dict[str, str]] = {}
    if SONDEO.exists():
        with SONDEO.open(encoding="utf-8-sig") as archivo:
            for f in csv.DictReader(archivo, delimiter=";"):
                sondeo[f["url"]] = f
    salida = []
    with TAREAS.open(encoding="utf-8-sig") as archivo:
        for f in csv.DictReader(archivo, delimiter=";"):
            if siglas and f["universidad"] not in siglas:
                continue
            nota = sondeo.get(f["link"], {})
            inicio = enlace_candidato(nota.get("motivo", ""), f["link"], nota.get("enlace", "")) or f["link"]
            salida.append({**f, "inicio": inicio, "motivo": nota.get("motivo", "")})
    return salida


def _nombra_la_carrera(texto: str, carrera: str) -> bool:
    """The page names the career: every word that tells it apart is in the text."""
    plano = _plano(texto)
    palabras = palabras_de(carrera)
    return bool(palabras) and all(p in plano for p in palabras)


def _enlaces(html: str, pagina: str, dominios: tuple[str, ...], carrera: str) -> list[str]:
    """The links of a page worth following, the likeliest first: the page's own site, called a plan or a year, or the career."""
    from bs4 import BeautifulSoup

    from rumbo_scraper.spiders.generico import _es_propio

    puntos: dict[str, int] = {}
    palabras = palabras_de(carrera)
    for ancla in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        etiqueta = ancla.get_text(" ", strip=True)
        href = ancla["href"].strip()
        junto = re.sub(r"[-_+]+|%20", " ", f"{etiqueta} {href}")
        if _NO_ES_PLAN.search(junto) or href.startswith("#"):
            continue
        url = urljoin(pagina, href).split("#")[0]
        if url.rstrip("/") == pagina.rstrip("/") or not _es_propio(url, dominios):
            continue
        puntos_url = (3 if re.search(r"(?i)plan(?:es)?\s*(?:de\s*)?estudios?|curr[ií]cula|curricular", junto) else 0) \
            + (2 if _plano(junto).count(" ") and all(p in _plano(junto) for p in palabras) else 0) \
            + (1 if _ES_PLAN.search(junto) else 0) + (1 if url.lower().split("?")[0].endswith(".pdf") else 0)
        if puntos_url >= 2:
            puntos[url] = max(puntos.get(url, 0), puntos_url)
    return sorted(puntos, key=lambda u: -puntos[u])[:ENLACES_POR_PAGINA]


def seguir(lector: Any, inicio: str, carrera: str, universidad: str) -> tuple[list[dict[str, Any]], str]:
    """(subjects, the address they were read at) for one career, or ([], '')."""
    from rumbo_scraper.parsers import generico

    vistas: set[str] = set()
    nivel = [inicio]
    leidas = 0
    for profundidad in range(PROFUNDIDAD + 1):
        siguiente: list[str] = []
        for url in nivel:
            if url in vistas or leidas >= PAGINAS_POR_CARRERA:
                continue
            vistas.add(url)
            leidas += 1
            if url.lower().split("?")[0].endswith(".pdf"):
                materias = generico.leer_plan_documento(lector.get_documento(url), carrera, universidad)
                if len(materias) >= MINIMO_DE_MATERIAS:
                    return materias, url
                continue
            html = lector.get(url)
            if not html:
                continue
            materias = generico.leer_plan(html)
            if len(materias) >= MINIMO_DE_MATERIAS and _nombra_la_carrera(
                    re.sub(r"<[^>]+>", " ", html) + " " + url, carrera):
                return materias, url
            if profundidad < PROFUNDIDAD:
                siguiente += _enlaces(html, url, lector.dominios, carrera)
        nivel = siguiente
    return [], ""


def _renglones(materias: list[dict[str, Any]]) -> str:
    return "\n".join(f"{m['anio']} | {m['nombre']}" if m.get("anio") else str(m["nombre"]) for m in materias)


def _ya_tiene_materias(cliente: Any, carrera_id: str) -> bool:
    """The career already has subjects in the base (the task list is refreshed once a day and goes stale)."""
    if cliente is None or not carrera_id:
        return False
    try:
        return bool(cliente.table("materias").select("id").eq("carrera_id", carrera_id).limit(1).execute().data)
    except Exception:  # the base unreachable: follow the link and let planes_manuales decide
        return False


def leer_universidad(sigla: str, filas: list[dict[str, str]]) -> list[dict[str, str]]:
    from rumbo_scraper.catalogo import buscar
    from rumbo_scraper.spiders.generico import Lector

    try:
        universidad = buscar(sigla)
    except SystemExit:
        print(f"{sigla}: sin ficha en el catálogo, se salta", flush=True)
        return []
    lector = Lector(universidad)
    hallados = []
    try:
        from rumbo_scraper.database.supabase import get_supabase_client
        cliente = get_supabase_client()
    except Exception:
        cliente = None
    try:
        for f in filas:
            if _ya_tiene_materias(cliente, f["carrera_id"]):
                _anotar_visto(f["carrera_id"])
                continue
            try:
                materias, donde = seguir(lector, f["inicio"], f["carrera"], universidad.nombre_oficial)
            except Exception as error:  # one broken page does not stop the university
                print(f"{sigla} {f['carrera']}: {type(error).__name__}", flush=True)
                materias, donde = [], ""
            _anotar_visto(f["carrera_id"] or f["link"])
            if materias:
                hallados.append({
                    "universidad": sigla, "carrera": f["carrera"], "duracion_anios": f.get("duracion", ""),
                    "donde_buscar": donde, "pista": "", "link_del_plan_usado": donde,
                    "materias (una por renglón: año | nombre)": _renglones(materias),
                    "cargado_por": CARGADO_POR, "revisado_por": "", "notas": f"{len(materias)} materias, dos saltos",
                    "nombre_universidad": f["nombre_universidad"], "carrera_id": f["carrera_id"]})
                print(f"{sigla} {f['carrera'][:50]}: {len(materias)} materias <- {donde[:80]}", flush=True)
    finally:
        lector.close()
    return hallados


def sin_compartidos(filas: list[dict[str, str]]) -> list[dict[str, str]]:
    """Only a plan that is one career's own: a link or a list of subjects that came out for two careers is a faculty's
    catalogue or a common cycle, the plan of none of them (the same rule ``planes_documentos`` keeps)."""
    campo = "materias (una por renglón: año | nombre)"
    por_link: dict[str, int] = defaultdict(int)
    por_lista: dict[str, int] = defaultdict(int)
    for f in filas:
        por_link[f["link_del_plan_usado"].split("#")[0]] += 1
        por_lista[f[campo]] += 1
    return [f for f in filas if por_link[f["link_del_plan_usado"].split("#")[0]] == 1 and por_lista[f[campo]] == 1]


def main() -> None:
    parser = argparse.ArgumentParser(description="Seguir los enlaces de cada carrera hasta su plan")
    parser.add_argument("siglas", nargs="*")
    parser.add_argument("--limite", type=int, default=300, help="carreras por corrida")
    parser.add_argument("--paralelo", type=int, default=4)
    args = parser.parse_args()

    vistos = _vistos()
    corte = date.today() - timedelta(days=REPETIR_A_LOS)
    pendientes = [t for t in tareas(args.siglas) if vistos.get(t["carrera_id"] or t["link"], date.min) < corte][:args.limite]
    por_universidad: dict[str, list[dict[str, str]]] = defaultdict(list)
    for t in pendientes:
        por_universidad[t["universidad"]].append(t)
    print(f"{len(pendientes)} carreras de {len(por_universidad)} universidades", flush=True)
    if not pendientes:
        return
    with ThreadPoolExecutor(max_workers=args.paralelo) as pool:
        resultados = list(pool.map(lambda kv: leer_universidad(*kv), por_universidad.items()))
    hallados = sin_compartidos([fila for grupo in resultados for fila in grupo])
    nuevo = not SALIDA.exists()
    with SALIDA.open("a", encoding="utf-8-sig" if nuevo else "utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=CAMPOS, delimiter=";")
        if nuevo:
            escritor.writeheader()
        escritor.writerows(hallados)
    print(f"Planes: {len(hallados)} -> {SALIDA}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
