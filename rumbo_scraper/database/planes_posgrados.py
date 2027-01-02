"""Give each postgraduate without subjects the plan its own page lists.

Most postgraduates were read from lists, and none of those says what each
one teaches. A programme's own page often does, under "Plan de estudios" or
"Cursos obligatorios" (`parsers.datos_posgrado.plan_de_posgrado`). This reads
each postgraduate's page when no other programme shares it and it names the
programme, and writes its subjects only if it has none. A plan the page does
not break into years is written without a year.

The preview keeps what it found in ``data/planes_posgrados_hallados.json``;
``--apply`` writes from that file.

    python -m rumbo_scraper.database.planes_posgrados [UNL UNCuyo ...]
    python -m rumbo_scraper.database.planes_posgrados --apply
"""

from __future__ import annotations

import argparse
import json
import re
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from rumbo_scraper.database.completar_posgrados import _NO_ES_SU_PAGINA, _documentos
from rumbo_scraper.spiders.generico import _documento_del_plan, _enlace_al_plan
from rumbo_scraper.parsers.datos_posgrado import (nombra_el_programa, plan_con_horas_entre_parentesis, plan_con_materias_rotuladas,
                                                  plan_de_posgrado, plan_economicas_uba, plan_en_lineas, plan_fiuba,
                                                  plan_unlu, plan_untref, plan_usal, plan_fcjs,
                                                  plan_unq, plan_ucasal, plan_en_tablas_pdf)
from rumbo_scraper.parsers.planes_posgrado_sitios import plan_del_sitio
from rumbo_scraper.parsers.planes_posgrado_unsa import plan_unsa
from rumbo_scraper.parsers.unidad import es_la_pagina_de
from rumbo_scraper.spiders.visitante import Visitante

PAUSA = 0.8
SITIOS_A_LA_VEZ = 8
MAX_PDF = 5_000_000
HALLADOS = Path("data/planes_posgrados_hallados.json")
# A programme page's asides read with its plan: a download, its director, the
# fees, a requirement, its accreditation (ITBA, UDE, UNC, UNaM, UBA).
_NO_ES_MATERIA = re.compile(r"(?i)descarg|^director|cuotas?\b|^otros? requisitos?|^acreditaci[óo]n|^generalidades$|^reglamentos?$"
                            r"|^conoc[ée]\b|^ejes? centrales$")


_DE_MENU = re.compile(r"(?i)^(ingreso|ingresantes|graduados|egresados|publicaciones|novedades|noticias|contacto|inicio|autoridades|institucional|"
                      r"extensi[oó]n|biblioteca|alumnos|estudiantes|docentes|inscripci[oó]n|requisitos|preguntas frecuentes|campus virtual|"
                      r"especializaci[oó]n|maestr[ií]a|doctorado|posgrados?)$")
# What a page puts between its subjects that is not one (2026-12-25: a search box's "Generic filters", "4 cursos
# obligatorios", "1° Trimestre", "(Es requisito tener aprobadas...)", "Total de horas"). Two of them mean the page
# is not the plan; one is dropped.
_RUIDO_DE_PAGINA = re.compile(
    r"(?i)generic filters|filter by custom post type|m[aá]s resultados|^search$|^[0-9]+\s*[°º]\s*(trimestre|cuatrimestre)\b|"
    r"^total( de horas)?\b|^(contenidos|objetivos)$|^[0-9]+\s+(cursos?|talleres?|seminarios?|asignaturas|pr[aá]cticas?)"
    r"(\s+obligatorios?)?$|^[0-9]+\s+(seminarios?|talleres?|cursos?) de\b|^\(.*\)$|^unidad\s+[0-9]+\b|^\d+(er|do|ro|to)?\s+trimestre$")
_CORTADO = re.compile(r"(?i)\b(de|del|la|las|los|el|en|y|e|con|para|a|al|por)$")


def parece_un_menu(materias: list[str]) -> bool:
    """A site's menu read as a plan ("Ingreso; Graduados; Publicaciones; Durante la"): every word of it is on the page, so
    the verifier cannot tell. Two menu items, or one with few subjects, or a fifth of the names cut short."""
    menu = sum(bool(_DE_MENU.match(m.strip())) for m in materias)
    cortados = sum(bool(_CORTADO.search(m.strip())) for m in materias)
    return menu >= 2 or (menu == 1 and len(materias) <= 6) or cortados * 5 > len(materias)


def _dominios_de(url: str) -> tuple[str, ...]:
    host = (urlparse(url).hostname or "").removeprefix("www.")
    return (host, host.split(".", 1)[-1]) if host.count(".") > 2 else (host,)


def _plan_untref(html: str) -> list[str]:
    """UNTREF's pages come in three layouts: a dashed list or table, bullets under "Seminarios:", or names with hours."""
    from rumbo_scraper.parsers.datos_posgrado import plan_untref_con_horas
    from rumbo_scraper.parsers.planes_posgrado_privadas import plan_untref_pagina
    return plan_untref(html) or plan_untref_pagina(html) or plan_untref_con_horas(html)


# Sites whose plan has a layout of its own, read by its reader.
_LECTORES_PROPIOS = {"economicas.uba.ar": plan_economicas_uba, "untref.edu.ar": _plan_untref, "unlu.edu.ar": plan_unlu,
                     "usal.edu.ar": plan_usal, "unq.edu.ar": plan_unq,
                     "ucasal.edu.ar": plan_ucasal, "unsa.edu.ar": plan_unsa}


def _plan_propio(html: str, url: str) -> list[str]:
    host = urlparse(url).hostname or ""
    for dominio, lector in _LECTORES_PROPIOS.items():
        if host == dominio or host.endswith("." + dominio):
            return lector(html)
    return []


def _plan_enlazado(html: str, url: str) -> list[str]:
    """The plan a programme's linked page lists; FIUBA's has a layout of its own."""
    if "fcjs.unl.edu.ar" in url:
        return plan_fcjs(html)
    if "fi.uba.ar" in url:
        return plan_fiuba(html)
    return plan_de_posgrado(html) or plan_con_horas_entre_parentesis(html) or plan_con_materias_rotuladas(html)


def _plan_del_documento(visitante: Visitante, url: str, programa: str) -> list[str]:
    try:
        contenido = visitante.client.get(url).content
    except Exception:
        return []
    if not contenido.startswith(b"%PDF") or len(contenido) > MAX_PDF:
        return []
    return plan_en_tablas_pdf(contenido, programa)


def _contenido(visitante: Visitante, url: str) -> str | bytes:
    """A page's HTML, or a PDF's bytes."""
    if "/api/" in url:
        # A record as data (UCA's): the browser would wrap it in a page.
        try:
            return visitante.client.get(url).text
        except Exception:
            return ""
    if ".pdf" not in url.lower():
        return visitante.get(url) or ""
    try:
        contenido = visitante.client.get(url).content
    except Exception:
        return b""
    time.sleep(PAUSA)
    return contenido if contenido.startswith(b"%PDF") and len(contenido) <= MAX_PDF else b""


def sin_paginas_repetidas(hallados: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """A plan page that came out for two programmes is a list or a common cycle, the plan of neither (the page of a
    programme itself, read once, is always its own)."""
    veces = Counter(h["fuente"] for h in hallados if h["fuente"] != h["url"])
    return [h for h in hallados if h["fuente"] == h["url"] or veces[h["fuente"]] == 1]


def leer(client: Any, solo: set[str] = frozenset(), documentos: bool = False, guardar: Any = None) -> list[dict[str, Any]]:
    from rumbo_scraper.database.supabase import select_all

    corto = {u["id"]: u.get("nombre_corto") or "" for u in select_all(
        client.table("universidades").select("id,nombre_corto"))}
    # A diplomatura lists its units with their contents: only the careers.
    posgrados = [p for p in select_all(client.table("posgrados").select(
        "id,universidad_id,nombre_programa,url_oficial,tipo_posgrado"))
        if p["tipo_posgrado"] in ("Doctorado", "Maestría", "Especialización")]
    con_materias = {m["posgrado_id"] for m in select_all(
        client.table("materias").select("posgrado_id")) if m["posgrado_id"]}
    veces = Counter(p["url_oficial"] for p in posgrados if p["url_oficial"])
    pendientes = [p for p in posgrados
                  if p["id"] not in con_materias
                  and (not solo or corto.get(p["universidad_id"]) in solo)
                  and p["url_oficial"] and veces[p["url_oficial"]] == 1
                  and not _NO_ES_SU_PAGINA.search(p["url_oficial"])
                  and not p["url_oficial"].lower().endswith(".pdf")]
    por_sitio: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for p in pendientes:
        por_sitio[urlparse(p["url_oficial"]).hostname or ""].append(p)

    # Kept programme by programme: one site with many programmes can outlast the engine's window on its own.
    parciales: list[dict[str, Any]] = []
    candado = threading.Lock()

    def anotar(hallado: dict[str, Any]) -> None:
        with candado:
            parciales.append(hallado)
            if guardar:
                guardar(sin_paginas_repetidas(parciales))

    def un_sitio(programas: list[dict[str, Any]]) -> list[dict[str, Any]]:
        hallados = []
        with Visitante(timeout=25) as visitante:
            for p in programas:
                html = visitante.get(p["url_oficial"])
                time.sleep(PAUSA)
                if not html or not (es_la_pagina_de(html, p["nombre_programa"])
                                    or nombra_el_programa(html, p["nombre_programa"])):
                    continue
                # A site whose plan has a layout of its own, read by its reader.
                propio = _plan_propio(html, p["url_oficial"])
                materias, fuente = plan_del_sitio(html, p["url_oficial"], p["nombre_programa"],
                                                  lambda u: _contenido(visitante, u))
                if not materias:
                    materias, fuente = propio or plan_de_posgrado(html) or plan_con_horas_entre_parentesis(html) \
                        or plan_con_materias_rotuladas(html), p["url_oficial"]
                # The plan the page leaves to a page of its own ("Plan de estudios", linked): the verifier follows the same
                # link, so the subjects are found there.
                if not materias:
                    enlace = _enlace_al_plan(html, p["url_oficial"], _dominios_de(p["url_oficial"]))
                    if enlace:
                        otra = visitante.get(enlace)
                        time.sleep(PAUSA)
                        materias, fuente = (_plan_enlazado(otra, enlace) if otra else []), enlace
                # The plan's own document, read by the cells of its tables (the one the verifier opens too).
                if not materias and (documento := _documento_del_plan(html, p["url_oficial"], _dominios_de(p["url_oficial"]))):
                    materias = _plan_del_documento(visitante, documento, p["nombre_programa"])
                    if materias:
                        fuente = documento
                    time.sleep(PAUSA)
                # A plan's PDF flattens its table: names run into their
                # columns and teachers' names in (tried 2026-09-28, 17 plans,
                # most unusable). Only on request.
                if not materias and documentos:
                    # The plan the page leaves to a document of its own.
                    for documento, lineas in _documentos(
                            html, p["url_oficial"], visitante,
                            solo=r"plan|malla|curr[íi]cul|asignatur|estructura", paginas_max=20):
                        materias = plan_en_lineas(lineas, documento=True)
                        if materias:
                            fuente = documento
                            break
                # "3.Gestión Medioambiental", "1-Teoría...", "\"Inglés\"": a number, quotes.
                # ("01 Introducción a la Bioética": a number with no mark, UNC's.)
                materias = [re.sub(r'^\d{1,2}\s*[.\-)]\s*|^\d{2}\s+(?=[A-ZÁÉÍÓÚ])|^["“]|["”]$', "", m).strip() for m in materias]
                materias = [m for m in materias if not _NO_ES_MATERIA.search(m)]
                if sum(bool(_RUIDO_DE_PAGINA.search(m)) for m in materias) >= 2:
                    materias = []
                materias = [m for m in materias if not _RUIDO_DE_PAGINA.search(m)]
                # A plan of three lines is a fragment, not the programme's plan.
                if len(materias) < 4 or parece_un_menu(materias):
                    materias = []
                if materias:
                    u = corto.get(p["universidad_id"], "")
                    print(f"{u:9} | {p['nombre_programa'][:50]:50} | {len(materias):2} | "
                          + " ; ".join(m[:25] for m in materias[:4]), flush=True)
                    hallados.append({"posgrado_id": p["id"], "universidad_id": p["universidad_id"],
                                     "universidad": u, "programa": p["nombre_programa"],
                                     "url": p["url_oficial"], "fuente": fuente, "materias": materias})
                    anotar(hallados[-1])
        return hallados

    todos: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=SITIOS_A_LA_VEZ) as pool:
        for futuro in as_completed([pool.submit(un_sitio, programas) for programas in por_sitio.values()]):
            todos += futuro.result()
    return sin_paginas_repetidas(todos)


def aplicar(client: Any, hallados: list[dict[str, Any]]) -> int:
    from rumbo_scraper.database.load_utdt import _insert_chunks
    from rumbo_scraper.database.supabase import select_all

    # A plan written since the preview is not written twice.
    con_materias = {m["posgrado_id"] for m in select_all(
        client.table("materias").select("posgrado_id")) if m["posgrado_id"]}
    filas = [{
        "universidad_id": h["universidad_id"], "carrera_id": None, "posgrado_id": h["posgrado_id"],
        "nombre_materia": materia, "anio_cursada": None, "turno": None, "area_tematica_id": None,
        "descripcion_breve": None, "regimen": None, "carga_horaria_semanal": None,
    } for h in hallados if h["posgrado_id"] not in con_materias for materia in h["materias"]]
    return _insert_chunks(client, "materias", filas) if filas else 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Leer el plan de cada posgrado sin materias")
    parser.add_argument("--apply", action="store_true",
                        help=f"Escribir en Supabase lo que dejó la vista previa en {HALLADOS}")
    parser.add_argument("--documentos", action="store_true",
                        help="Buscar también en los PDF de plan que enlaza la página (poco confiable)")
    parser.add_argument("universidades", nargs="*", help="Nombres cortos; todas si se omite")
    args = parser.parse_args()

    from rumbo_scraper.database.supabase import get_supabase_client
    client = get_supabase_client()
    if args.apply:
        print("Materias escritas:", aplicar(client, json.loads(HALLADOS.read_text())))
        return
    # What earlier runs found stays (the writer writes only a programme with no subjects), so a run cut short loses nothing.
    previos = {h["posgrado_id"]: h for h in (json.loads(HALLADOS.read_text()) if HALLADOS.exists() else [])}

    def guardar(nuevos: list[dict[str, Any]]) -> None:
        unidos = {**previos, **{h["posgrado_id"]: h for h in nuevos}}
        HALLADOS.write_text(json.dumps(list(unidos.values()), ensure_ascii=False, indent=1) + "\n")

    hallados = leer(client, set(args.universidades), args.documentos, guardar)
    guardar(hallados)
    hallados = json.loads(HALLADOS.read_text())
    print(f"Posgrados con plan: {len(hallados)}, materias: {sum(len(h['materias']) for h in hallados)}"
          f" — vista previa en {HALLADOS}", flush=True)


if __name__ == "__main__":
    main()
