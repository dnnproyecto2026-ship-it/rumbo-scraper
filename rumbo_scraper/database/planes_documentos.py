"""The plans the national universities publish as documents.

Most careers of the national universities link their plan from their own
page as a PDF: the annex of the resolution that approved it. The general
reader followed those links and read the PDF's text, and the text of a
resolution is mostly "VISTO el Expediente..." -- it stored nothing, rightly.
This reads the PDF's tables instead (`parsers.plan_por_columnas`, and
`parsers.plan_por_cuatrimestre` for the tables by term), and takes a plan only
when everything says it is this career's whole plan:

- the document is linked by one career only: one linked by several is a
  common cycle or a faculty's catalogue, not any one career's plan;
- the document names the career in its first pages: UNLaM's "Ingeniería
  Mecánica" links the plan of a teacher-training course;
- no two careers come out with the same subjects: that is a common first
  cycle (UNMdP's agronomies) or a degree's plan linked from its
  intermediate title;
- a tecnicatura does not run past its third year, for the same reason;
- no subject name starts in lower case or ends on a connecting word: both
  are pieces of a name the cell wrapped ("social", "Comprensión y
  Producción de" over "Textos en Artes");
- a plan that does not say the year has at least twenty subjects: fewer is
  the first cycle alone;
- no year has more than twenty: that is the pool of electives listed under
  the last year as if it were taken whole;
- a plan that says the year reaches at least the year before the career's
  last: a five-year career whose plan stops in the third is missing a cycle.

A document is the one the page calls a plan of studies, or, failing that,
a PDF the page links whose file is named after the career: UNAHUR links
"Ingenieria-Metalurgica.pdf" with no word around it.

Before the document, the career's own page: UNQ lays its plans out in HTML
tables, with the terms as rows ("Segundo Cuatrimestre") or each cycle
announced with its count ("Núcleo Básico Obligatorio: 12 asignaturas").

Optional subjects ("(optativa)") and the degree's title are not the plan's
sequence and are left out. A career gets subjects only if it has none.
Downloads are kept in ``data/planes_documentos/``. Reading every career's
page takes a while, so the preview keeps what it found in
``data/planes_documentos.json`` and ``--apply`` writes from that file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

from bs4 import BeautifulSoup

from rumbo_scraper.database.exportar_catalogo import _urls_de_los_artefactos
from rumbo_scraper.normalizers.text import clean_text, comparison_key
import math

from rumbo_scraper.parsers import plan_por_ciclos, plan_por_codigo, plan_por_columnas, plan_por_cuatrimestre, planes_sitios
from rumbo_scraper.parsers import uncuyo, unl
from rumbo_scraper.parsers.unc import leer_plan_fcefyn, plan_mas_nuevo, planes_con_anio
from rumbo_scraper.parsers.unidad import es_la_pagina_de
from rumbo_scraper.spiders.generico import _documento_del_plan, _enlace_al_plan
from rumbo_scraper.spiders.visitante import Visitante

CACHE = Path("data/planes_documentos")
HALLADOS = Path("data/planes_documentos.json")


def hallados_de(universidades: list[str]) -> Path:
    """The preview file of a run: the shared one when no university is named, else one of its own, so runs of
    different universities at the same time do not write over each other."""
    return Path(f"data/planes_documentos_{'_'.join(sorted(universidades))}.json") if universidades else HALLADOS
# Sites with a reader of their own where the general one, year by year, still
# reads the careers theirs does not (checked by hand, 2026-09-28).
_RESPALDO_POR_ANIOS = ("unl.edu.ar", "uncuyo.edu.ar", "uncoma.edu.ar", "servicios.uns.edu.ar",
                       "csnat.unt.edu.ar", "artes.unt.edu.ar", "humanas.unvm.edu.ar",
                       "sociales.unvm.edu.ar", "unp.edu.ar", "upc.edu.ar", "ucalp.edu.ar",
                       "artes.unne.edu.ar", "unicen.edu.ar")
_PLANES_EN_LA_PAGINA = (("ungs.edu.ar", planes_sitios.plan_ungs), ("unl.edu.ar", planes_sitios.plan_unl_pagina), ("fce.unse.edu.ar", planes_sitios.plan_fce_unse), ("ubp.edu.ar", planes_sitios.plan_ubp), ("uflouniversidad.edu.ar", planes_sitios.plan_uflo), ("eco.unc.edu.ar", planes_sitios.plan_por_semestres), ("famaf.unc.edu.ar", planes_sitios.plan_famaf), ("info.unlp.edu.ar", planes_sitios.plan_tabla_por_encabezados), ("econo.unlp.edu.ar", planes_sitios.plan_tabla_por_encabezados), ("fi.unju.edu.ar", planes_sitios.plan_tabla_por_encabezados), ("odn.unne.edu.ar", planes_sitios.plan_odn_unne), ("upc.edu.ar", planes_sitios.plan_upc), ("uns.edu.ar", planes_sitios.plan_uns),
                        ("unicen.edu.ar", planes_sitios.plan_unicen),
                        # (UNICEN's central pages that list the plan without years.)
                        ("unicen.edu.ar", planes_sitios.plan_unicen_sin_anios), ("unp.edu.ar", planes_sitios.plan_unpsjb),
                        ("unne.edu.ar", planes_sitios.plan_unne), ("unse.edu.ar", planes_sitios.plan_tabla_con_anios),
                        # UNSE Forestales: the curriculum tab its "Plan de estudio" links.
                        ("fcf.unse.edu.ar", planes_sitios.plan_fcf_unse),
                        ("fcyt.uader.edu.ar", planes_sitios.plan_fcyt_uader),
                        # UNaM Forestales (both its domains): numbered rows under each year.
                        ("facfor.unam.edu.ar", planes_sitios.plan_forestales_unam),
                        ("fcf.unam.edu.ar", planes_sitios.plan_forestales_unam),
                        ("uncoma.edu.ar", planes_sitios.plan_uncoma),
                        ("unt.edu.ar", planes_sitios.plan_tabla_con_anios),
                        ("fcpolit.unr.edu.ar", planes_sitios.plan_fcpolit_por_anio),
                        ("upso.edu.ar", planes_sitios.plan_upso), ("unvm.edu.ar", planes_sitios.plan_unvm),
                        ("ucalp.edu.ar", planes_sitios.plan_ucalp), ("unlpam.edu.ar", planes_sitios.plan_unlpam),
                        ("unlc.edu.ar", planes_sitios.plan_unlc),
                        ("exactas.unsa.edu.ar", planes_sitios.plan_exa_unsa),
                        ("untdf.edu.ar", planes_sitios.plan_untdf),
                        ("unlu.edu.ar", planes_sitios.plan_unlu),
                        # UNNE Artes: a heading per year and the list under it.
                        ("artes.unne.edu.ar", planes_sitios.plan_titulo_y_lista),
                        ("natura.unsa.edu.ar", planes_sitios.plan_natura_unsa),
                        ("ing.unsa.edu.ar", planes_sitios.plan_ing_unsa),
                        ("exactas.unca.edu.ar", planes_sitios.plan_tabla_con_anios),
                        ("fba.unlp.edu.ar", planes_sitios.plan_fba_unlp),
                        ("fahce.unlp.edu.ar", planes_sitios.plan_fahce_unlp),
                        ("fbqfuntedu.ar", planes_sitios.plan_fbqf_unt),
                        ("exactas.mdp.edu.ar", planes_sitios.plan_tabla_con_anios),
                        ("ucongreso.edu.ar", planes_sitios.plan_ucongreso),
                        # The general reader, year by year, where it was
                        # checked against one career's page each (2026-09-28).
                        *((sitio, planes_sitios.plan_por_anios) for sitio in (
                            "unlc.edu.ar", "ucaece.edu.ar", "fhumyar.unr.edu.ar", "udc.edu.ar",
                            "ugr.edu.ar", "carreras.unsl.edu.ar", "upso.edu.ar", "uean.edu.ar",
                            "exa.unrc.edu.ar", "lenguas.unc.edu.ar", "med.unlp.edu.ar", "iss.edu.ar",
                            "ucu.edu.ar", "udemm.edu.ar", "unsta.edu.ar", "uda.edu.ar", "usi.edu.ar",
                            "uap.edu.ar", "uncaus.edu.ar", "unau.edu.ar", "maimonides.edu",
                            "iuriverplate.edu.ar", "uca.edu.ar", "abarbanel.edu.ar", "upatagonia.edu.ar",
                            "go.eseade.edu.ar", "um.edu.ar", "unraf.edu.ar")),
                        ("huma.unca.edu.ar", planes_sitios.plan_filas_numeradas),
                        ("derecho.unlz.edu.ar", planes_sitios.plan_cr_year),
                        ("fhycs.unam.edu.ar", planes_sitios.plan_anio_y_lista),
                        ("fce.unam.edu.ar", planes_sitios.plan_fce_unam),
                        ("unq.edu.ar", planes_sitios.plan_unq),
                        ("unq.edu.ar", planes_sitios.plan_unq_cursos),
                        ("lenguas.unc.edu.ar", planes_sitios.plan_titulo_y_lista),
                        ("carreras.unsl.edu.ar", planes_sitios.plan_titulo_y_lista),
                        ("go.eseade.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("unsta.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("frn.unf.edu.ar", planes_sitios.plan_kt_tabs),
                        ("exa.unrc.edu.ar", planes_sitios.plan_titulo_y_lista),
                        ("hum.unrc.edu.ar", planes_sitios.plan_obligatorias),
                        ("fadu.uba.ar", planes_sitios.plan_fadu),
                        ("fhumyar.unr.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("fveter.unr.edu.ar", planes_sitios.plan_por_codigo),
                        ("umaza.edu.ar", planes_sitios.plan_titulo_y_lista),
                        ("21.edu.ar", planes_sitios.plan_siglo21), ("udemm.edu.ar", planes_sitios.plan_ucalp),
                        # (After the general ones: theirs ran on into USI's "Contenidos
                        # Mínimos" and UdeMM's electives.)
                        ("usi.edu.ar", planes_sitios.plan_anios_y_renglones),
                        ("udemm.edu.ar", planes_sitios.plan_anios_y_renglones),
                        *((sitio, planes_sitios.plan_anios_y_renglones) for sitio in (
                            "ucema.edu.ar", "kennedy.edu.ar", "umsa.edu.ar", "ffha.unsj.edu.ar", "unisud.edu.ar",
                            "umaza.edu.ar")),
                        # UNT Filosofía y Letras: the Profesorado's and the Licenciatura's plans on one page.
                        ("filo.unt.edu.ar", planes_sitios.plan_filo_unt_pagina),
                        # UNCA Agrarias: one page, a window per career.
                        ("agrarias.unca.edu.ar", planes_sitios.plan_agrarias_unca),
                        # The UGD's career landing pages, a column per year.
                        ("ugd.edu.ar", planes_sitios.plan_ugd),
                        # The UMendoza's "Plan de estudio" tab.
                        ("um.edu.ar", planes_sitios.plan_umendoza_pagina),
                        ("atlantida.edu.ar", planes_sitios.plan_upso),
                        ("maimonides.edu", planes_sitios.plan_texto_por_anio),
                        ("ugr.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("unsta.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("uean.edu.ar", planes_sitios.plan_titulo_y_lista),
                        ("unimoron.edu.ar", planes_sitios.plan_tabla_con_anios),
                        # (Its new site, since 2026: a <details> per year.)
                        ("unimoron.edu.ar", planes_sitios.plan_um),
                        ("uda.edu.ar", planes_sitios.plan_upso),
                        ("unisud.edu.ar", planes_sitios.plan_titulo_y_lista),
                        ("faud.mdp.edu.ar", planes_sitios.plan_titulo_y_lista),
                        ("unraf.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("upatagonia.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("usba.edu.ar", planes_sitios.plan_titulo_y_lista),
                        ("usi.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("uap.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("musicalesysonoras.una.edu.ar", planes_sitios.plan_en_lista),
                        ("unau.edu.ar", planes_sitios.plan_unau),
                        ("inchausti.unlp.edu.ar", planes_sitios.plan_inchausti),
                        ("ucema.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("barcelo.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("fono.fcm.unc.edu.ar", planes_sitios.plan_en_lista),
                        ("planesdeestudio.unnoba.edu.ar", planes_sitios.plan_unnoba),
                        ("um.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("ucaece.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("ucsf.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("fcf.unam.edu.ar", planes_sitios.plan_fcf_unam),
                        ("facfor.unam.edu.ar", planes_sitios.plan_fcf_unam),
                        ("csnat.unt.edu.ar", planes_sitios.plan_texto_por_anio),
                        ("faz.unt.edu.ar", planes_sitios.plan_faz_unt),
                        ("unla.edu.ar", planes_sitios.plan_tabla_por_columna))
PAUSA = 0.7
MINIMO_SIN_ANIO = 20
MAS_POR_ANIO = 20
_VACIAS = frozenset("de del la las los el y e en a con para por licenciatura tecnicatura "
                    "universitaria carrera profesorado ingenieria ciclo".split())
# "Mat. Biológicas": an area heading over a plan's last year (UNT's
# Enfermería), not a subject.
# "(*) Régimen promocional: 9 espacios curriculares", "Anuales", "Acreditación
# de Inglés" (UDA, UNSL): a note, a heading, a requirement.
_FUERA_DEL_PLAN = re.compile(r"(?i)^cbc$|\s(?-i:CN)$|\(optativa\)|^t[íi]tulo\s*:|^mat\.\s|^\(\*\)|^anuales$|^acreditaci[óo]n\b"
                             # What the subject filter of the site readers also turns away.
                             r"|^\d+\s*[°º]?\s*cuatrimestre\.?$|^\d+\s+a[ñn]os(?:\s+y\s+medio)?\.?$|^(?:sub)?total$"
                             r"|^\d+\s+horas$|^(?:equipo|docentes|director(?:a)?|coordinador(?:a)?)$|^:\s"
                             # A page's address, and notes about the plan, are not subjects
                             # ("Avda. Benjamín Aráoz 800 | CP 4000", "Paseo del Bosque s/n",
                             # "Computación se podrá acreditar en cualquier momento ...").
                             r"|\bavda\.|\bcp\s*\d{4}\b|\bs/n\b|se podr[áa]n?\s+acreditar|^extracurricular\b"
                             # The running header of a design's page, read as a unit (Buenos Aires' secondary teaching designs).
                             r"|^dise[ñn]o curricular$"
                             r"|^electivas:\s"
                             # A term's heading taken for a subject ("Cuatrimestre 1-1", "1er. Cuatrimestre"),
                             # an elective's slot ("Electiva 3 (a elección de la institución)"), the form.
                             r"|^cuatrimestre\s+\d|^\d+\s*(?:er|do|ro|to|vo|mo)?\.?\s*cuatrimestre\b"
                             r"|^(?:electiva|optativa)\s+\d|^ficha de inscripci|^director(?:a)? de (?:la )?carrera$|^testimonios$"
                             # The heading of the plan's last years ("Ciclo Superior: Orientación en
                             # Canto Lírico", UNR's music), and a brochure's selling points (UCU).
                             r"|^ciclo superior\b|^respaldo institucional$|^educaci[óo]n a distancia con experiencia")


def _nombra(texto: str, carrera: str) -> bool:
    palabras = set(re.findall(r"[a-z0-9]+", comparison_key(texto)))
    # A name set on its side down a margin comes out backwards (Austral's
    # brochures: "rodatnoC :arerraC").
    palabras |= {palabra[::-1] for palabra in palabras}
    # A plan sheet names the title, not the career: UCASAL's "CARRERA (109)
    # TRADUCTOR PÚBLICO EN INGLÉS" for its Traductorado.
    if "traductor" in palabras:
        palabras.add("traductorado")
    propias = [p for p in re.findall(r"[a-z0-9]+", comparison_key(carrera)) if p not in _VACIAS]
    return all(p in palabras for p in propias)


_TITULO_DE_CARRERA = re.compile(r"(?i)^(licenciatura|profesorado|traductorado|tecnicatura|ingenier[íi]a|"
                                r"t[ée]cnic[oa]|analista|contador|abogac[íi]a)\b")


def _es_de_otra_carrera(html: str, carrera: str) -> bool:
    # (UNC's Lenguas titles its pages with an <h1-parallax>.)
    titulo = BeautifulSoup(html or "", "html.parser").find(re.compile(r"^h1"))
    texto = clean_text(titulo.get_text(" ")) if titulo else ""
    # (UNAU's title is two headings: "Licenciatura en" and "Nutrición".)
    if titulo and _TERMINA_CORTADA.search(texto):
        siguiente = titulo.find_next(re.compile(r"^h1"))
        texto = clean_text(f"{texto} {siguiente.get_text(' ')}") if siguiente else texto
    return bool(_TITULO_DE_CARRERA.match(texto) and len(texto) < 120 and not _nombra(texto, carrera))


# A word the PDF broke at the end of a line: "Alimen- tos".
_PALABRA_PARTIDA = re.compile(r"(\w)- (?=[a-záéíóúñ])")
_ENCABEZADO_DEL_DOCUMENTO = re.compile(r"(?i)correlatividades detalladas|modalidad:\s*presencial")
_TERMINA_CORTADA = re.compile(r"(?i)\s(de|del|la|las|los|el|y|e|o|u|en|con|para|por|a|al)$")


_PLAN_EN_UN_MARCO = (("fhycs.unju.edu.ar", planes_sitios.plan_list_group),)
# The UDC's pages of a Licenciatura and its Tecnicatura: each career's part
# (after the general reader, which gave both the same plan).
_PLANES_EN_LA_PAGINA += (("udc.edu.ar", planes_sitios.plan_udc),)
# UNSJ Filosofía, Humanidades y Artes: each subject ends in its term ("Anual", "Semestral (1º)").
_PLANES_EN_LA_PAGINA += (("ffha.unsj.edu.ar", planes_sitios.plan_unsj_regimen),)

_PLAN_EN_OTRA_PAGINA = (# UNT Exactas y Tecnología: Informática's plan page, a table per term.
                        ("facet.unt.edu.ar", re.compile(r"/ingenieriainformatica/plan-de-estudios/?$"), planes_sitios.plan_facet_unt),
                        ("facet.unt.edu.ar", re.compile(r"/(?:ingelectronica/plan-de-estudios|ingcomputacion/carrera/plan-de-estudios[^/]*)/?$"),
                         planes_sitios.plan_facet_modulos_unt),
                        ("facet.unt.edu.ar", "programas", planes_sitios.plan_en_lista),
                        ("ucalp.edu.ar", "plan de estudio", planes_sitios.plan_ucalp),
                        # UNSa's Económicas: the career's first plan listed, its newest.
                        ("economicas.unsa.edu.ar", re.compile(r"/carreras/[^/]+/item/\d+$"), planes_sitios.plan_eco_unsa),
                        # UNLP Naturales: the career's plan on a page under its own.
                        ("fcnym.unlp.edu.ar", "plan de estudios", planes_sitios.plan_fcnym),
                        # ISALUD: the career's plan on a page of its own.
                        ("isalud.edu.ar", "plan de estudios", planes_sitios.plan_isalud),
                        # UNNOBA: its plans system, the Junín campus' whole plan.
                        ("elegi.unnoba.edu.ar", re.compile(r"planesdeestudio\.unnoba\.edu\.ar/\?planversion="),
                         planes_sitios.plan_unnoba),
                        # UNSE Humanidades: the career's menu links its "Asignaturas".
                        ("fhu.unse.edu.ar", "asignaturas", planes_sitios.plan_fhu_unse),
                        # (Its Tecnicatura en Educación Intercultural Bilingüe: the plan page of its menu.)
                        ("fhu.unse.edu.ar", "plan de estudios", planes_sitios.plan_fhu_unse_intercultural),
                        # UNC Nutrición: the career's "Plan de Estudio 2024" (not the 1986 one, nor the Drive copies).
                        ("nutricion.fcm.unc.edu.ar", "plan de estudio 2024", planes_sitios.plan_nutricion_fcm),
                        # UNC Fonoaudiología: the "Malla Académica" of the 2021 plan, a list per year. Its two
                        # unnamed "Optativa" slots make the reader give nothing (the plan is not whole).
                        ("fono.fcm.unc.edu.ar", "malla académica", planes_sitios.plan_malla_por_anio),
                        # UNC Trabajo Social: its "plan de estudio" page, a paragraph per year (the reader
                        # reads only that career's page).
                        ("sociales.unc.edu.ar", "plan de estudio", planes_sitios.plan_parrafo_por_anio))


# Universities that link every resolution of a career's plan (the
# Ministry's, the council's changes, the intermediate title's, the plan's
# own text) with nothing to tell which is the plan: each is read, and the
# plan is the one document whose reading is the whole plan.
_ENTRE_SUS_DOCUMENTOS = (("unrn.edu.ar", re.compile(r"/archivos/planes/")),)


def _plan_entre_los_documentos(visitante: Any, html: str, url: str, host: str, carrera: dict[str, Any]
                               ) -> tuple[list, str] | None:
    patron = next((p for dominio, p in _ENTRE_SUS_DOCUMENTOS if host.endswith(dominio)), None)
    if not patron:
        return None
    soup = BeautifulSoup(html or "", "html.parser")
    # (UNRN's pages say <base href="/carrera.php">: its links are under the site's root.)
    base = soup.find("base", href=True)
    base = urljoin(url, base["href"]) if base else url
    enteros = []
    for documento in dict.fromkeys(urljoin(base, a["href"]) for a in soup.find_all("a", href=True) if patron.search(a["href"])):
        archivo = CACHE / (hashlib.md5(documento.encode()).hexdigest() + ".pdf")
        if not archivo.exists():
            try:
                respuesta = visitante.client.get(documento)
                archivo.write_bytes(respuesta.content if respuesta.status_code == 200 else b"")
            except Exception:
                archivo.write_bytes(b"")
            time.sleep(PAUSA)
        if archivo.stat().st_size < 1000:
            continue
        materias = _leer_documento(archivo, documento)
        # Read without its years, a plan cut short does not show it (UNRN's
        # Geología stops at the second year's electives): seven subjects a
        # year of the career's length at least.
        sin_anios = materias and all(anio is None for _, anio in materias)
        if sin_anios and len(materias) < 7 * (carrera.get("duracion_anios") or 99):
            continue
        if materias and _parece_el_plan_entero(carrera["nombre_carrera"], materias, carrera.get("duracion_anios")):
            enteros.append((materias, documento))
    # Two whole plans (an engineering's and its tecnicatura's): which is this career's is not known.
    return enteros[0] if len(enteros) == 1 else None


# UNMdP Exactas: each career's page now links its plan page beneath it
# (".../licenciatura-en-fisica/lic-en-fisica-plan-de-estudios/").
_PLAN_EN_OTRA_PAGINA += (("exactas.mdp.edu.ar", re.compile(r"plan-de-estudios/?$"), planes_sitios.plan_tabla_con_anios),)
# Barceló's careers keep their plan on a page of its own, linked "Plan de
# estudios" from the career's page.
_PLAN_EN_OTRA_PAGINA += (("barcelo.edu.ar", "plan de estudios", planes_sitios.plan_por_anios),)


# Sites whose every career page links every career's plan page, the right
# one named like the career's own: Favaloro's "licenciatura-en-nutricion-
# admision/" and "licenciatura-en-nutricion-plan-de-estudio/". Taken only
# if the career's page links it.
_PLAN_POR_SU_DIRECCION = (("favaloro.edu.ar", (r"-admision/?$", "-plan-de-estudio/"), planes_sitios.plan_favaloro),)


# UNLPam Ingeniería: the career page ("carreras?p=ingenieriaensistemas") fills
# its plan link in with a script (carreras.js), each career's newest plan.
_PLAN_ING_UNLPAM = {"analistaprogramador": "1", "ingenieriaensistemas": "11&pl=22", "ingenieriaindustrial": "12",
                    "ingenieriaencomputacion": "13", "ingenieriaelectromecanica": "14",
                    "ingenieriabiomedica": "16", "tecnicatura": "17", "ingenieriamecatronica": "18"}


def _plan_del_menu(visitante: Any, html: str, url: str, host: str) -> tuple[list, str] | None:
    """The plan a page of the site's menu lists ("Programas", "Programas
    Analíticos"), from the career's page or from the career's own site it
    links ("Sitio web de la carrera")."""
    if host == "ing.unlpam.edu.ar":
        clave = _PLAN_ING_UNLPAM.get((parse_qs(urlparse(url).query).get("p") or [""])[0])
        if not clave:
            return None
        pagina = f"https://www.ing.unlpam.edu.ar/planestudio?pk={clave}"
        materias = planes_sitios.plan_ing_unlpam(visitante.get(pagina))
        time.sleep(PAUSA)
        return (materias, pagina) if materias else None
    for dominio, (patron, reemplazo), lector in _PLAN_POR_SU_DIRECCION:
        if not host.endswith(dominio) or not re.search(patron, url):
            continue
        pagina = re.sub(patron, reemplazo, url)
        enlazadas = {urljoin(url, a["href"]).lower().replace("http://", "https://").rstrip("/")
                     for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True)}
        if pagina.lower().replace("http://", "https://").rstrip("/") not in enlazadas:
            return None
        materias = lector(visitante.get(pagina))
        time.sleep(PAUSA)
        return (materias, pagina) if materias else None
    for dominio, texto, lector in _PLAN_EN_OTRA_PAGINA:
        if not host.endswith(dominio):
            continue
        for _ in range(2):
            enlaces = BeautifulSoup(html or "", "html.parser").find_all("a", href=True)
            # The link is named by its text, or by its address (a pattern).
            pagina = next((urljoin(url, a["href"]) for a in enlaces
                           # (Under the career's own address, or on the other site the pattern names.)
                           if (texto.search(a["href"]) and (urljoin(url, a["href"]).startswith(url.rstrip("/") + "/")
                                                            or urlparse(urljoin(url, a["href"])).netloc != urlparse(url).netloc)
                               if isinstance(texto, re.Pattern)
                               else clean_text(a.get_text(" ")).lower().startswith(texto))), None)
            if pagina:
                materias = lector(visitante.get(pagina))
                time.sleep(PAUSA)
                return (materias, pagina) if materias else None
            sitio = next((urljoin(url, a["href"]) for a in enlaces
                          if clean_text(a.get_text(" ")).lower() == "sitio web de la carrera"), None)
            if not sitio:
                break  # (the site's next way of linking its plan, if it has one)
            url, html = sitio, visitante.get(sitio)
            time.sleep(PAUSA)
    return None


# Universities whose plan documents are laid out their own way, read from
# the text as ``pdftotext -layout`` gives it.
_DOCUMENTOS_PROPIOS = (("fmed.uba.ar", planes_sitios.plan_fmed_uba), ("dch.unne.edu.ar", planes_sitios.plan_bloques_numerados), ("ffyb.uba.ar", planes_sitios.plan_ffyb_uba), ("unahur.edu.ar", planes_sitios.plan_unahur_documento), ("ucse.edu.ar", planes_sitios.plan_ucse), ("fio.unam.edu.ar", planes_sitios.plan_fio_unam),
                       ("ucasal.edu.ar", planes_sitios.plan_ucasal), ("uch.edu.ar", planes_sitios.plan_uch), ("medicina.uncoma.edu.ar", planes_sitios.plan_uncoma_listado), ("uncoma.edu.ar", planes_sitios.plan_uncoma_ordenanza), ("unab.edu.ar", planes_sitios.plan_unab), ("ub.edu.ar", planes_sitios.plan_ub_documento), ("um.edu.ar", planes_sitios.plan_umendoza_todos), ("fca.unju.edu.ar", planes_sitios.plan_fca_unju),
                       ("fodonto.unr.edu.ar", planes_sitios.plan_por_codigo_en_texto),
                       # UNSJ's Filosofía: SIU Guaraní's plan report.
                       ("ffha.unsj.edu.ar", planes_sitios.plan_siu_guarani),
                       # The Hospital Italiano's university: its plans are on the hospital's site.
                       ("hiba.hospitalitaliano.org.ar", planes_sitios.plan_uhiba_todos),
                       ("iucbc.edu.ar", planes_sitios.plan_iucbc),
                       ("universidad-policial.edu.ar", planes_sitios.plan_iupfa),
                       ("unpilar.edu.ar", planes_sitios.plan_unpilar),
                       ("ude.edu.ar", planes_sitios.plan_ude),
                       # UNLP Ingeniería: the plan its system prints (plan.php?carrera=...).
                       ("ing.unlp.edu.ar", planes_sitios.plan_ing_unlp),
                       ("filo.unt.edu.ar", planes_sitios.plan_filo_unt),
                       # UNPAZ's career brochures: a table per year.
                       ("unpaz.edu.ar", planes_sitios.plan_unpaz),
                       ("uno.edu.ar", planes_sitios.plan_uno_todos),
                       # UNRC Económicas: the current plans' PDFs (its pages list the old ones).
                       ("eco.unrc.edu.ar", planes_sitios.plan_eco_unrc),
                       # Mendoza's IUCE and IUAS: their career brochures.
                       ("i-uce.edu.ar", planes_sitios.plan_iuce),
                       ("iuas.edu.ar", planes_sitios.plan_iuas),
                       # UNLP Agrarias' tecnicaturas: the sheet's rows, each with its SIU code.
                       ("agro.unlp.edu.ar", planes_sitios.plan_agro_unlp),
                       # The YMCA university's career sheets, on Drive.
                       ("drive.google.com", planes_sitios.plan_iuymca))
# Sites that link the plan's document by a word of their own (UNaM's
# Ingeniería: "Plan de Estudios: Resumido | Completo").
_DOCUMENTO_POR_SU_ENLACE = (("fio.unam.edu.ar", "resumido"),
                            # IUPA: each career's own plan is "DESCARGAR PLAN"; the other
                            # "Plan" links are its department's other careers.
                            ("iupa.edu.ar", "descargar plan"),
                            # (UNDelta: each career's section, its plan on Drive.)
                            ("undelta.edu.ar", (re.compile(r"(?i)descargar el plan de estudios"),
                                                re.compile(r"drive\.google\.com/file/d/[\w-]+|\.pdf$"))),
                            # (Its "DESCARGAR" also links a Drive folder: the PDF by its address.)
                            ("eco.unrc.edu.ar", re.compile(r"eco\.unrc\.edu\.ar/wp-content/uploads/\d{4}/\d{2}/[^/]+-MODALIDAD-PRESENCIAL\.pdf$")),
                            ("carreras.hospitalitaliano.edu.ar", "descargá el plan de estudios"),
                            ("unpilar.edu.ar", "plan de la licenciatura"),
                            # The Federal Police's: or by its address ("pdf/PlanesEstudio/plan-Abogacia-...").
                            ("universidad-policial.edu.ar", re.compile(r"(?i)/PlanesEstudio/plan[_-]")),
                            ("ing.unlp.edu.ar", re.compile(r"asignaturas/plan\.php\?carrera=")),
                            # UNT Filosofía: the career's brochure has its plan.
                            ("filo.unt.edu.ar", re.compile(r"/folleto_[^/]+\.pdf$")),
                            # The IUCE's brochure is on its API's host, the IUAS's beside the page.
                            ("i-uce.edu.ar", re.compile(r"//api\.i-uce\.edu\.ar/wp-content/uploads/[^#?]+\.pdf$")),
                            ("iuas.edu.ar", re.compile(r"iuas\.edu\.ar/wp-content/uploads/\d{4}/\d{2}/PDF-[^/]+\.pdf$")),
                            # The YMCA's: on Drive, beside its enrolment form; the link says "plan de estudio(s)".
                            ("iuymca.edu.ar", (re.compile(r"(?i)plan de estudios?"), re.compile(r"drive\.google\.com/file/d/[\w-]+"))),
                            # UADER's entrants' pages: "Plan de Estudios", on Drive too.
                            ("ingresantes.uader.edu.ar", (re.compile(r"(?i)plan de estudios?"), re.compile(r"drive\.google\.com/file/d/[\w-]+"))))

_DOCUMENTOS_PROPIOS += (("iupa.edu.ar", planes_sitios.plan_iupa),)
# UTN's Tecnicatura Superior sheets (numbered rows under each "Año") and Tecnicatura Universitaria's
# (a header per term); a wrapped name rejects the sheet.
_DOCUMENTOS_PROPIOS += (("utn.edu.ar", planes_sitios.plan_utn_documento),)
# UNL's FADU plans: the subjects of each "Nivel" in one paragraph.
_DOCUMENTOS_PROPIOS += (("unl.edu.ar", planes_sitios.plan_unl_niveles),)
# UNL's correlatives table (Saneamiento Ambiental): numbered rows under "PRIMER AÑO".."QUINTO AÑO".
_DOCUMENTOS_PROPIOS += (("unl.edu.ar", planes_sitios.plan_unl_correlatividades),)
# UNLP's Económicas (Turismo): "Año | Nombre de la Asignatura | Régimen" with "º" and "°" years.
_DOCUMENTOS_PROPIOS += (("econo.unlp.edu.ar", planes_sitios.plan_econo_unlp),)
# UPLaB's plans: the table goes on in another shape after each page break.
_DOCUMENTOS_PROPIOS += (("uplab.edu.ar", plan_por_columnas.leer_pdf_partido),)
# UPE's plan sheets: the terms' cells closed by the table's rules.
_DOCUMENTOS_PROPIOS += (("upe.edu.ar", planes_sitios.plan_upe),)
# UBA Agronomía's plan sheets: two terms side by side, credits after each name.
_DOCUMENTOS_PROPIOS += (("agro.uba.ar", planes_sitios.plan_agro_uba),)
# UNRN's career sheets: SIU code, order number and name, a name wrapped beside its row.
_DOCUMENTOS_PROPIOS += (("unrn.edu.ar", planes_sitios.plan_unrn),)
# FAPyD's plan PDFs (UNR Arquitectura, Res. 713/08): numbered rows ("01.01 …  ANUAL.") under each year.
_DOCUMENTOS_PROPIOS += (("fapyd.unr.edu.ar", planes_sitios.plan_codigo_y_anio),)
# UNMa's plan maps (doc/mapas/…PLAN…pdf, "Descargar Plan Completo"): coded boxes under each year.
_DOCUMENTOS_PROPIOS += (("unma.edu.ar", planes_sitios.plan_unma),)
# CEMIC's plan sheets ("Plan de estudios_<Carrera>.pdf"), all linked from one page: coded rows under each year.
_DOCUMENTOS_PROPIOS += (("cemic.edu.ar", planes_sitios.plan_cemic),)
# Sites whose one page lists every career's plan, each document named for
# its career (CEMIC's "Plan de estudios_Enfermeria.pdf"): that one first.
_DOCUMENTO_POR_SU_NOMBRE = ("cemic.edu.ar",)
# UNaM Artes y Diseño's plan PDFs: rows numbered "year.order" under each year, names wrapped around the number.
_DOCUMENTOS_PROPIOS += (("fayd.unam.edu.ar", planes_sitios.plan_unam_codigos),)
# UNLu's plan resolutions: a bordered table, the term's numeral in a cell that spans its rows
# (other documents of its site to the general reader).
_DOCUMENTOS_PROPIOS += (("unlu.edu.ar", planes_sitios.plan_unlu_cuatrimestres),)
_DOCUMENTOS_PROPIOS += (("unla.edu.ar", planes_sitios.plan_unla_tabla),)
_DOCUMENTOS_PROPIOS += (("fceqyn.unam.edu.ar", planes_sitios.plan_fceqyn_unam),)
# UNM's plan sheets: a row per subject with year, term and four-digit code.
_DOCUMENTOS_PROPIOS += (("unm.edu.ar", planes_sitios.plan_unm),)
# UNSAdA's plan sheets: a coded row per subject, as many compulsory ones as the sheet states
# (other documents of its site to the general reader).
_DOCUMENTOS_PROPIOS += (("unsada.edu.ar", planes_sitios.plan_unsada),)
# IUSE's plan sheets: numbered rows under each year's heading.
_DOCUMENTOS_PROPIOS += (("iuse.edu.ar", planes_sitios.plan_iuse),)
# UNTREF's career pages: the "Plan de estudios" block, by year or by term.
_PLANES_EN_LA_PAGINA += (("untref.edu.ar", planes_sitios.plan_untref),)
# Its "Programas para descargar": the Ministry's annex, each name centred on its row.
_DOCUMENTOS_PROPIOS += (("untref.edu.ar", planes_sitios.plan_untref_anexo),)
# UNLP Veterinarias' plan sheet: rows "Obligatoria Cuatrimestral 70 horas" under each year.
_DOCUMENTOS_PROPIOS += (("fcv.unlp.edu.ar", planes_sitios.plan_fcv_unlp),)
# (UTN's Tecnicatura Universitaria sheets are the plan's section of the ordinance, which names no career;
# the file is linked by the career's own page and named after it.)
_PLANES_SIN_SU_NOMBRE = ("fcv.unlp.edu.ar", "utn.edu.ar")
# UDE's career pages link their plan sheet from a picture, a link without
# text, the file named in lower case ("indumentaria.pdf"); the resolution and
# the enrolment guide beside it are named otherwise.
_DOCUMENTO_POR_SU_ENLACE += (("ude.edu.ar", (re.compile(r"^$"), re.compile(r"/wp-content/uploads/\d{4}/\d{2}/[a-z][a-z0-9-]*\.pdf$"))),)
# Austral's career brochures ("Plan de Estudios", a download): the plan in columns of years.
_DOCUMENTOS_PROPIOS += (("austral.edu.ar", planes_sitios.plan_folleto_columnas),)
_DOCUMENTOS_PROPIOS += (("favaloro.edu.ar", planes_sitios.plan_favaloro_pdf),)
# Favaloro: the career page's "Descarga el plan de estudio completo" (its other PDFs are forms and study material).
_DOCUMENTO_POR_SU_ENLACE += (("favaloro.edu.ar", (re.compile(r"(?i)plan de estudio completo"), re.compile(r"\.pdf$"))),)
_DOCUMENTO_POR_SU_ENLACE += (("austral.edu.ar", (re.compile(r"(?i)plan de estudios?"), re.compile(r"jet_download="))),)
_DOCUMENTO_POR_SU_ENLACE += (("unma.edu.ar", re.compile(r"/doc/mapas/[^/]*PLAN[^/]*\.pdf$", re.I)),)

def _documento_utn(visitante: Any, url: str) -> str | None:
    """UTN's career pages build their documents with JavaScript from the
    site's own JSON (``web-oferta.php?doc_id_carreras=``): the one typed
    "Plan de estudio" that is a file on the site."""
    id_carrera = parse_qs(urlparse(url).query).get("idSeleccion", [""])[0]
    if not urlparse(url).netloc.endswith("utn.edu.ar") or not id_carrera.isdigit():
        return None
    try:
        documentos = visitante.client.get(
            f"https://www.utn.edu.ar/modules/mod_oferta_acad/web-oferta.php?tipo_busqueda=carreras&doc_id_carreras={id_carrera}").json()
    except Exception:
        return None
    for d in documentos if isinstance(documentos, list) else []:
        if d.get("id_tipos_doc_carreras") == "1" and d.get("archivo") and d.get("tipo_archivo") == "pdf":
            return f"https://www.utn.edu.ar/images/oferta_academica/planes_estudio/{d['archivo']}.pdf"
    return None


def _documento_por_su_enlace(html: str, url: str, host: str) -> str | None:
    for dominio, texto in _DOCUMENTO_POR_SU_ENLACE:
        if host.endswith(dominio):
            return next((urljoin(url, a["href"]) for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True)
                         if (texto.search(a["href"]) if isinstance(texto, re.Pattern)
                             # (A pattern for the link's text and one for its address.)
                             else texto[0].search(clean_text(a.get_text(" "))) and texto[1].search(a["href"])
                             if isinstance(texto, tuple)
                             else clean_text(a.get_text(" ")).lower() == texto)), None)
    return None


# Sites whose career page links a "Materias" page before its plan page (UNLP
# Agrarias): the plan page is the one whose address says so.
_PAGINA_DEL_PLAN_POR_SU_DIRECCION = (("agro.unlp.edu.ar", re.compile(r"/planes-de-estudio/?$")),)


# Sites whose career page links, or frames, a landing page that carries the
# plan (UGD's "<iframe src=.../landing-carreras/contador-publico/>"): the plan
# page is the one whose address says so.
_PAGINA_DEL_PLAN_HTML = (("ugd.edu.ar", re.compile(r"/landing-carreras/[\w-]+/?$")),)


def _pagina_html_del_plan(html: str, url: str, host: str) -> str | None:
    for dominio, patron in _PAGINA_DEL_PLAN_HTML:
        if host.endswith(dominio):
            soup = BeautifulSoup(html or "", "html.parser")
            direcciones = [a["href"] for a in soup.find_all("a", href=True)] + [
                f["src"] for f in soup.find_all("iframe", src=True)]
            return next((urljoin(url, d) for d in direcciones if patron.search(d)), None)
    return None


def _pagina_del_plan_por_su_direccion(html: str, url: str, host: str) -> str | None:
    for dominio, patron in _PAGINA_DEL_PLAN_POR_SU_DIRECCION:
        if host.endswith(dominio):
            return next((urljoin(url, a["href"]) for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True)
                         if patron.search(a["href"])), None)
    return None


def _leer_documento(archivo: Path, documento: str, carrera: str = "") -> list[tuple[str, int | None]]:
    host = urlparse(documento).netloc.removeprefix("www.")
    for dominio, lector in _DOCUMENTOS_PROPIOS:
        if host.endswith(dominio):
            import subprocess

            # A reader of the PDF's own tables takes the file.
            if getattr(lector, "ruta", False):
                try:
                    leidas = _sin_encabezado([m for m in lector(str(archivo)) if not _FUERA_DEL_PLAN.search(m[0])])
                except Exception:
                    return []
                if leidas or not getattr(lector, "respaldo", False):
                    return leidas
                continue
            # A reader of a table's cells takes the text's boxes (``-bbox-layout``).
            modo = "-bbox-layout" if getattr(lector, "cajas", False) else "-layout"
            try:
                texto = subprocess.run(["pdftotext", modo, str(archivo), "-"], capture_output=True,
                                       text=True, timeout=60).stdout
            except Exception:
                return []
            leidas = _sin_encabezado([m for m in lector(texto) if not _FUERA_DEL_PLAN.search(m[0])])
            # A site whose documents come in several layouts (UBA's Medicina):
            # the ones its reader does not know go to the general reader.
            if leidas or not getattr(lector, "respaldo", False):
                return leidas
    return _leer(archivo, carrera)


def _de_cada_carrera(archivo: Path) -> bool:
    """A document that holds a tecnicatura and the licenciatura it leads to,
    each its own part (UADER's Ciencias de la Gestión)."""
    texto = _texto(archivo)
    return bool(re.match(r"(?i)\s*tecnicatura y licenciatura", texto)) and len(re.findall(r"\b20\d{4}\b", texto)) >= 8


def _primer_ciclo(archivo: Path) -> int | None:
    """The last year of a Ministry annex's first cycle, when the annex has two
    ("PRIMER CICLO" over the tecnicatura's years, its "TÍTULO: TÉCNICO/A …"
    footer, then the "SEGUNDO CICLO" of the licenciatura): the highest year
    heading above that footer. A year's heading can carry the wrong cycle
    (UADER's Higiene y Seguridad Laboral prints "PRIMER CICLO. CUARTO AÑO"
    below the footer), so the footer is the boundary."""
    import subprocess

    try:
        texto = subprocess.run(["pdftotext", "-layout", str(archivo), "-"], capture_output=True,
                               text=True, timeout=60).stdout
    except Exception:
        return None
    pie = re.search(r"(?im)^\s*T[ÍI]TULO:\s*T[ÉE]CNIC[OA]/?A?\b.*\n\s*CARGA HORARIA TOTAL", texto)
    if not pie or not re.search(r"(?im)^\s*SEGUNDO CICLO\b", texto[pie.end():]):
        return None
    anios = [planes_sitios._ORDINALES_UHIBA[o.lower()] for o in re.findall(
        r"(?im)^\s*PRIMER CICLO\.\s*(primer|segundo|tercer|cuarto|quinto|sexto)\s+A[ÑN]O\s*$", texto[:pie.start()])]
    return max(anios) if anios else None


def _lo_titula(archivo: Path, carrera: str) -> bool:
    """A document headed "Plan de estudios" and the career's whole name."""
    return f" plan de estudios {comparison_key(carrera)} " in f" {comparison_key(_texto(archivo))} "


def _leer(archivo: Path, carrera: str = "") -> list[tuple[str, int | None]]:
    # A Ministry resolution's annex (DNGU's table) has a reader of its own;
    # the general ones split its centred names ("Introducción a la" / "Computación").
    import subprocess

    try:
        texto = subprocess.run(["pdftotext", "-layout", str(archivo), "-"], capture_output=True,
                               text=True, timeout=60).stdout
    except Exception:
        texto = ""
    # (Its rows can start with a five-digit code split over two lines, "31310" / "1".)
    if "DNGU" in texto and "ASIGNATURA" in texto:
        if len(re.findall(r"(?m)^\s*\d{5}\s*$", texto)) >= 8:
            leidas = [m for m in planes_sitios.plan_dngu_codigo_pdf(str(archivo)) if not _FUERA_DEL_PLAN.search(m[0])]
            if leidas:
                return leidas
        return [m for m in planes_sitios.plan_dngu(texto) if not _FUERA_DEL_PLAN.search(m[0])]
    # UADER's Ciencias de la Gestión documents (on Drive): a row per subject
    # under its six-digit code ("202101"), the tecnicatura and its
    # licenciatura in one document, each career its own part.
    if len(re.findall(r"(?m)^\s*20\d{4}\s.*\b(?:ANUAL|C[12]|A)\b", texto)) >= 8 and re.search(r"(?i)plan de estudio", texto):
        leidas = [m for m in planes_sitios.plan_uader_gestion(texto, carrera) if not _FUERA_DEL_PLAN.search(m[0])]
        if leidas:
            return leidas
    # UNDelta's documents (on Drive): each field of the training and its
    # subjects, without years.
    if re.search(r"(?i)comprende las siguientes asignaturas", texto) and "Delta" in texto:
        return [m for m in planes_sitios.plan_undelta(texto) if not _FUERA_DEL_PLAN.search(m[0])]
    # The same table with its years as "1º Año" (UADER's Economics plans):
    # read as the annex, or by the general readers if it is not one.
    if re.search(r"(?m)^\s*[1-6]\s*[º°]\s*Año\s*$", texto) and "asignatura" in texto.lower():
        leidas = [m for m in planes_sitios.plan_dngu(texto) if not _FUERA_DEL_PLAN.search(m[0])]
        if leidas:
            return leidas
    # A table with a code before each subject ("01", "Introducción al Diseño"),
    # as UNDAV's Diseño Industrial: read only when the codes run whole.
    if re.search(r"(?m)^\s*(?:COD|CÓD)\b", texto):
        try:
            leidas = [m for m in plan_por_codigo.leer_pdf(str(archivo)) if not _FUERA_DEL_PLAN.search(m[0])]
        except Exception:
            leidas = []
        if leidas:
            return leidas
    try:
        materias = plan_por_columnas.leer_pdf(str(archivo))
        if not materias:
            materias = plan_por_cuatrimestre.leer_pdf(str(archivo))
    except Exception:
        return []
    return _sin_encabezado([(_PALABRA_PARTIDA.sub(r"\1", nombre), anio) for nombre, anio in materias
                            if not _FUERA_DEL_PLAN.search(nombre)])


def _sin_encabezado(materias: list[tuple[str, int | None]]) -> list[tuple[str, int | None]]:
    # UCASAL's tables run the page header ("Plan de Estudio y Correlatividades
    # Detalladas / Carrera: / Modalidad: Presencial") into a subject's name. That
    # name is not the document's, so the whole reading is left out, not trimmed.
    if any(_ENCABEZADO_DEL_DOCUMENTO.search(nombre) for nombre, _ in materias):
        return []
    return materias


def _texto(archivo: Path) -> str:
    import pdfplumber

    try:
        with pdfplumber.open(str(archivo)) as pdf:
            return " ".join((pagina.extract_text() or "") for pagina in pdf.pages[:4])
    except Exception:
        return ""


def _parece_el_plan_entero(carrera: str, materias: list[tuple[str, int | None]],
                           duracion: float | None = None, anios_de_tecnicatura: int = 3) -> bool:
    # A completion cycle ("Licenciatura en Administración (CCC)") is part of
    # a degree: UNQ's page for it shows the whole degree's plan.
    if re.search(r"(?i)\(ccc\)|complementaci[óo]n curricular", carrera):
        return False
    # ("Seminario A", "Optativa B": a capital alone is a label, not a cut "a".)
    # ("e-Business" opens in lower case and is whole.)
    # ("Análisis Matemático I - a", UNLPam: the letter of a split subject, not a cut "a".)
    # (A name ending on a comma or with a bracket left open goes on in a
    # line that was not read: "Algunas materias optativas: Management Político,".)
    if len(materias) < 10 or any((nombre[:1].islower() and not re.match(r"e-[A-Z]", nombre)) or (_TERMINA_CORTADA.search(nombre)
                                                          and not re.search(r"\s[A-Z]$|\s[-–]\s[a-z]$", nombre))
                                 or nombre.endswith(",") or nombre.count("(") > nombre.count(")")
                                 for nombre, _ in materias):
        return False
    anios = [anio for _, anio in materias if anio]
    if not anios:
        return len(materias) >= MINIMO_SIN_ANIO
    # A plan with its first year, or a year between, missing is a part of
    # the plan (the UNNE's Abogacía from its second year).
    if set(anios) != set(range(1, max(anios) + 1)):
        return False
    # More than twenty subjects in one year is the pool of electives listed
    # under the last year (Río Cuarto's Psicopedagogía: 52 in the fourth).
    if max(Counter(anios).values()) > MAS_POR_ANIO:
        return False
    # (The province's four-year tecnicaturas, Psicopedagogía and Trabajo Social, say so in their design.)
    if comparison_key(carrera).startswith("tecnicatura") and max(anios) > anios_de_tecnicatura:
        return False
    # Terms counted as years: UNL's design pages run to a "seventh year" of
    # a four-year degree. No degree here runs past six (Medicina).
    if max(anios) > 6 or (duracion and max(anios) > math.ceil(duracion) + 1):
        return False
    # Two years with a single subject each are what a profesorado adds to
    # a licenciatura it shares its subjects with (UNS: only the teaching
    # practice from the second year on).
    if sum(1 for veces in Counter(anios).values() if veces == 1) >= 2:
        return False
    if duracion and max(anios) < math.ceil(duracion) - 1:
        return False
    # A short career has no final year of thesis alone: a two-year
    # tecnicatura whose plan stops in the first is half of it.
    if duracion and duracion <= 3 and max(anios) < math.ceil(duracion):
        return False
    # Without a duration, a degree (not a cycle, not a tecnicatura) runs at
    # least four years: UNQ's Informática page lists the first three alone.
    clave = comparison_key(carrera)
    if not duracion and not clave.startswith(("ciclo", "tecnicatura")) and max(anios) < 4:
        return False
    # A licenciatura, Abogacía, an engineering, Medicina or a profesorado
    # stopping in its third year is its first cycle, whatever duration the
    # career carries (UDA's Abogacía and Administración were stored at three).
    if re.match(r"(?:licenciatura|abogacia|ingenieria|arquitectura|medicina|profesorado)\b", clave) \
            and not re.search(r"ciclo|complementaci|para profesionales", clave) and max(anios) < 4:
        return False
    return True


def _de_la_pagina(html: str) -> list[tuple[str, int | None]]:
    materias: list[tuple[str, int | None]] = list(plan_por_columnas.leer_html(html))
    if not materias:
        materias = [(m, None) for m in plan_por_ciclos.leer_tablas_html(html)]
    return materias


def _de_la_pagina_del_plan(html: str) -> list[tuple[str, int | None]]:
    """A page that is the plan itself: by code (the UNC's engineering) or
    in tables. Read as bare lines year by year, the UNC's Nutrición came out
    with "Ingreso" and "Page load link" in its fifth year: not read so."""
    return leer_plan_fcefyn(html) or _de_la_pagina(html)


def _documento_con_su_nombre(html: str, pagina: str, carrera: str) -> str | None:
    """The one PDF the page links whose file name has all the career's words."""
    from bs4 import BeautifulSoup
    from urllib.parse import unquote, urljoin

    candidatos = set()
    for enlace in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        url = urljoin(pagina, enlace["href"])
        archivo = unquote(urlparse(url).path.rsplit("/", 1)[-1])
        if not archivo.lower().endswith(".pdf") or (urlparse(url).netloc.removeprefix("www.")
                                                    != urlparse(pagina).netloc.removeprefix("www.")):
            continue
        # ("Plan de estudios_TerapiaFisica.pdf": CEMIC runs the words together.)
        if _nombra(re.sub(r"(?<=[a-zá-ú])(?=[A-ZÁ-Ú])", " ", re.sub(r"[-_.]+", " ", archivo)), carrera):
            candidatos.add(url)
    # Beside the plan, the resolution that approved it names the career too
    # (UNAHUR: "Licenciatura-en-Nutricion.pdf", "RES-1468-21-LIC-EN-NUTRICION.pdf"):
    # the plan is the one that is not a resolution, a FAQ or the prerequisites.
    if len(candidatos) > 1:
        candidatos = {url for url in candidatos if not re.match(
            r"(?i)(res|resoluci[oó]n|di|rm|rcs|dispo?)[-_ ]|.*preguntas|.*correlativ",
            unquote(urlparse(url).path.rsplit("/", 1)[-1]))}
    # Beside it, the programme of its subjects (CEMIC's "IUC_Carreras_Programa
    # Enfermería.pdf"): the plan is the one its file calls a plan.
    if len(candidatos) > 1:
        candidatos = {url for url in candidatos
                      if re.search(r"(?i)plan", unquote(urlparse(url).path.rsplit("/", 1)[-1]))} or candidatos
    return candidatos.pop() if len(candidatos) == 1 else None


def leer(client: Any, solo: set[str]) -> dict[str, dict[str, Any]]:
    """For each career that has no subjects, the plan its document gives."""
    from rumbo_scraper.database.supabase import select_all

    universidades = {u["id"]: u for u in select_all(client.table("universidades").select("*"))
                     if not solo or u.get("nombre_corto") in solo}
    carreras = [c for c in select_all(client.table("carreras").select(
        "id,universidad_id,nombre_carrera,nivel,duracion_anios"))
        if c["universidad_id"] in universidades]
    con_materias = {m["carrera_id"] for m in select_all(
        client.table("materias").select("carrera_id")) if m["carrera_id"]}
    artefactos = _urls_de_los_artefactos()
    url_de = {c["id"]: artefactos.get((universidades[c["universidad_id"]]["nombre_oficial"],
                                       c["nombre_carrera"])) for c in carreras}
    # Of a career's offers, the one at the page the spider read the career
    # from: the career's own page, not one campus's (UMaza's
    # "recursoshumanos/inicio" has the four years; "recursoshumanosSE/inicio"
    # only its tecnicatura). Else the last one's, as before.
    de_las_ofertas: dict[str, list[str]] = defaultdict(list)
    for oferta in select_all(client.table("ofertas_academicas").select("carrera_id,url_oficial")):
        if oferta["url_oficial"] and oferta["carrera_id"] in url_de:
            de_las_ofertas[oferta["carrera_id"]].append(oferta["url_oficial"])
    for carrera_id, urls_suyas in de_las_ofertas.items():
        if url_de[carrera_id] not in urls_suyas:
            url_de[carrera_id] = urls_suyas[-1]

    documento_de: dict[str, str] = {}
    de_la_pagina: dict[str, list[tuple[str, int | None]]] = {}
    pagina_del_plan: dict[str, str] = {}
    CACHE.mkdir(parents=True, exist_ok=True)
    with Visitante(timeout=30) as visitante:
        for carrera in carreras:
            url = url_de.get(carrera["id"])
            if carrera["id"] in con_materias or not url:
                continue
            host = urlparse(url).netloc.removeprefix("www.")
            dominios = (host, host.split(".", 1)[-1]) if host.count(".") > 2 else (host,)
            # A career whose own address is its plan's document (UNCA Exactas: ".../tcd.pdf").
            if urlparse(url).path.lower().endswith(".pdf"):
                archivo = CACHE / (hashlib.md5(url.encode()).hexdigest() + ".pdf")
                if not archivo.exists():
                    try:
                        respuesta = visitante.client.get(url)
                        archivo.write_bytes(respuesta.content if respuesta.status_code == 200 else b"")
                    except Exception:
                        archivo.write_bytes(b"")
                    time.sleep(PAUSA)
                documento_de[carrera["id"]] = url
                continue
            html = visitante.get(url)
            time.sleep(PAUSA)
            # A page of every career, each in a section its address points to
            # (UNDelta's "carreras/#licenciatura-en-agua"): that section is the
            # career's page, with its own "Descargar el plan de estudios".
            seccion = urlparse(url).fragment and BeautifulSoup(html or "", "html.parser").find(
                id=urlparse(url).fragment)
            if seccion:
                html = str(seccion)
            # A guide that links a career to another's page (UNC's links its
            # Licenciatura en Lengua y Literatura Italianas to the Inglesas'):
            # the page's own title names the other one, and its plan is not
            # this career's.
            # (UNCuyo gives each career its own page, whose title may be the
            # short name: its "Licenciatura en Biología" is the Ciencias
            # Básicas' orientation in Biología, with that plan.)
            if not host.endswith("uncuyo.edu.ar") and _es_de_otra_carrera(html, carrera["nombre_carrera"]):
                continue
            # A page that shows the plan in a frame of another page (UNJu's
            # Humanidades: <iframe src="carreras/LicLetras.html">).
            marco = next((lector for dominio, lector in _PLAN_EN_UN_MARCO if host.endswith(dominio)), None)
            iframe = BeautifulSoup(html or "", "html.parser").find("iframe", src=True) if marco else None
            if iframe:
                pagina = urljoin(url, iframe["src"])
                del_marco = marco(visitante.get(pagina))
                time.sleep(PAUSA)
                if del_marco:
                    de_la_pagina[carrera["id"]], pagina_del_plan[carrera["id"]] = del_marco, pagina
                    continue
            entre_sus_documentos = _plan_entre_los_documentos(visitante, html, url, host, carrera)
            if entre_sus_documentos:
                de_la_pagina[carrera["id"]], pagina_del_plan[carrera["id"]] = entre_sus_documentos
                continue
            # A site that lists the plan on a page of its own menu (the
            # FACET's "Programas"), maybe from the career's own site.
            del_menu = _plan_del_menu(visitante, html, url, host)
            # (A menu page that is not the whole plan - Favaloro's lists the orientations'
            # electives as a fourth year - leaves the search to the plan's document.)
            if del_menu and _parece_el_plan_entero(carrera["nombre_carrera"], del_menu[0], carrera.get("duracion_anios")):
                de_la_pagina[carrera["id"]], pagina_del_plan[carrera["id"]] = del_menu
                continue
            en_la_pagina = _de_la_pagina(html)
            # The UNL lays its plan out as a list of bullets, without years.
            if not en_la_pagina and host.endswith("unl.edu.ar"):
                en_la_pagina = [(materia, None) for materia in unl.leer_plan(html)]
            # The UNCuyo, year by year and term by term.
            # (Its table of one cell a row first: a page with a broken name reads as none.)
            if not en_la_pagina and host.endswith("uncuyo.edu.ar"):
                tabla = uncuyo.leer_plan_tabla(html)
                en_la_pagina = uncuyo.leer_plan(html) if tabla is None else tabla
            # Universities that lay the plan out their own way on the page:
            # their reader knows it better than the general one (which read
            # UNLZ Derecho's hours as a plan).
            # Of two readers of one site, the later one's reading, unless only
            # the other's is the whole plan (UNR Piano: the text reader stops
            # in the third year, the year one reads all five).
            lecturas = []
            for dominio, lector in _PLANES_EN_LA_PAGINA:
                if host.endswith(dominio):
                    # (A page of several careers: its reader takes the one it is for.)
                    leido = (lector(html, carrera["nombre_carrera"]) if getattr(lector, "carrera", False)
                             else lector(html))
                    lecturas += [leido] if leido else []
            enteras = [leido for leido in lecturas if _parece_el_plan_entero(
                carrera["nombre_carrera"], leido, carrera.get("duracion_anios"))]
            en_la_pagina = (enteras or lecturas or [en_la_pagina])[-1]
            # Where the site's own reader finds nothing, the general one, year
            # by year, on the sites it was checked on.
            # (A UNCuyo page whose table does not read as a plan is not read year by year, either.)
            if not en_la_pagina and any(host.endswith(d) for d in _RESPALDO_POR_ANIOS) \
                    and not (host.endswith("uncuyo.edu.ar") and uncuyo.leer_plan_tabla(html) is not None):
                en_la_pagina = planes_sitios.plan_por_anios(html)
            # (A reading that is not the whole plan does not stop the search:
            # the UNL's page gives a few lines, its plan is the document.)
            if en_la_pagina and _parece_el_plan_entero(carrera["nombre_carrera"], en_la_pagina,
                                                       carrera.get("duracion_anios")):
                de_la_pagina[carrera["id"]] = en_la_pagina
                continue
            # A page that links its plans as pages of their own, by year
            # ("Plan de estudios 2025", the UNC's engineering faculty): the
            # newest is read.
            # Or links one page as its plan ("plan de estudios", Sociales and
            # the FAUD of the UNC), which says it the way a page does.
            # The newest plan the page links, if it is this career's: a menu
            # links every career's plans (the UNLPam's gave Biología the
            # Química plan of 2023).
            nuevo = plan_mas_nuevo(html, url)
            propia = [p for p in urlparse(url).path.split("/") if len(p) > 5]
            if nuevo and propia and propia[-1] not in nuevo:
                nuevo = None
                # Of the year's plans the menu links (UNLP Informática links every
                # career's "Plan 2021"), the newest whose page names this career.
                for otro in planes_con_anio(html, url)[:4]:
                    if es_la_pagina_de(visitante.get(otro), carrera["nombre_carrera"]):
                        nuevo = otro
                        break
                    time.sleep(PAUSA)
            nuevo = nuevo or _pagina_html_del_plan(html, url, host) or _enlace_al_plan(html, url, dominios)
            # (The UNL's "asignaturas electivas" page is the electives on offer, not a plan.)
            if nuevo and "/asignaturas-electivas" in nuevo:
                nuevo = None
            if nuevo:
                html_del_plan = visitante.get(nuevo)
                time.sleep(PAUSA)
                del_plan = _de_la_pagina_del_plan(html_del_plan)
                otro_host = urlparse(nuevo).netloc.removeprefix("www.")
                for dominio, lector in _PLANES_EN_LA_PAGINA:
                    if not del_plan and otro_host.endswith(dominio):
                        del_plan = (lector(html_del_plan, carrera["nombre_carrera"])
                                    if getattr(lector, "carrera", False) else lector(html_del_plan))
                if del_plan:
                    de_la_pagina[carrera["id"]] = del_plan
                    pagina_del_plan[carrera["id"]] = nuevo
                    continue
            # A site's own rule for its plan's link goes first: it is the
            # one that knows (UNLP Ingeniería's page also links a PDF named
            # after the career: its profile).
            documento = (_documento_utn(visitante, url)
                         or (host.endswith(_DOCUMENTO_POR_SU_NOMBRE) and _documento_con_su_nombre(html, url, carrera["nombre_carrera"]))
                         or _documento_por_su_enlace(html, url, host)
                         or _documento_del_plan(html, url, dominios)
                         or _documento_con_su_nombre(html, url, carrera["nombre_carrera"]))
            if not documento:
                enlace = _pagina_del_plan_por_su_direccion(html, url, host) or _enlace_al_plan(html, url, dominios)
                if enlace:
                    documento = _documento_del_plan(visitante.get(enlace), enlace, dominios)
                    time.sleep(PAUSA)
            if not documento:
                continue
            # A page over https that links its plan over http, on its own
            # site (UNSJ's Filosofía, whose http does not answer).
            if (url.startswith("https://") and documento.startswith("http://")
                    and urlparse(documento).netloc == urlparse(url).netloc):
                documento = "https://" + documento.removeprefix("http://")
            # A file on Drive is downloaded from its own address, not its viewer's.
            en_drive = re.search(r"drive\.google\.com/file/d/([\w-]+)", documento)
            if en_drive:
                documento = f"https://drive.google.com/uc?export=download&id={en_drive.group(1)}"
            archivo = CACHE / (hashlib.md5(documento.encode()).hexdigest() + ".pdf")
            if not archivo.exists():
                try:
                    respuesta = visitante.client.get(documento)
                    archivo.write_bytes(respuesta.content if respuesta.status_code == 200 else b"")
                except Exception:
                    archivo.write_bytes(b"")
                time.sleep(PAUSA)
            documento_de[carrera["id"]] = documento

    usos = Counter(documento_de.values())
    planes: dict[str, dict[str, Any]] = {}
    for carrera in carreras:
        materias = [m for m in de_la_pagina.get(carrera["id"]) or [] if not _FUERA_DEL_PLAN.search(m[0])]
        if materias and _parece_el_plan_entero(carrera["nombre_carrera"], materias,
                                               carrera.get("duracion_anios")):
            planes[carrera["id"]] = {
                "carrera": carrera, "materias": materias,
                "documento": pagina_del_plan.get(carrera["id"]) or url_de[carrera["id"]],
                "universidad": universidades[carrera["universidad_id"]].get("nombre_corto"),
            }
            continue
        documento = documento_de.get(carrera["id"])
        if not documento:
            continue
        archivo = CACHE / (hashlib.md5(documento.encode()).hexdigest() + ".pdf")
        # A document linked by several careers is no one career's plan, but
        # for one that says each career's part (UADER's "Tecnicatura y
        # Licenciatura en Marketing"): each takes its own.
        # Nor does one titled with one career's name ("Plan de estudios
        # Licenciatura en Logística", which UPE's Tecnicatura en Logística
        # links too): that one takes it.
        # Or one with two cycles (a Ministry annex whose first is the
        # tecnicatura's): the tecnicatura takes the first cycle's years, the
        # licenciatura all of them.
        ciclo = _primer_ciclo(archivo) if archivo.exists() and re.match(
            r"(?i)(tecnicatura|licenciatura)\b", carrera["nombre_carrera"]) else None
        if usos[documento] > 1 and not (archivo.exists() and (
                _de_cada_carrera(archivo) or _lo_titula(archivo, carrera["nombre_carrera"]) or ciclo)):
            continue
        # (A site whose plan sheets name no career, each linked by its own
        # career's page only, is believed: UNLP Veterinarias' "PLAN DE ESTUDIOS".)
        sin_nombre = usos[documento] == 1 and urlparse(documento).netloc.removeprefix("www.").endswith(_PLANES_SIN_SU_NOMBRE)
        if archivo.stat().st_size < 1000 or not (sin_nombre or _nombra(_texto(archivo), carrera["nombre_carrera"])):
            continue
        materias = _leer_documento(archivo, documento, carrera["nombre_carrera"])
        if ciclo and usos[documento] > 1 and carrera["nombre_carrera"].lower().startswith("tecnicatura"):
            materias = [m for m in materias if m[1] and m[1] <= ciclo]
        if _parece_el_plan_entero(carrera["nombre_carrera"], materias,
                                  carrera.get("duracion_anios")):
            planes[carrera["id"]] = {
                "carrera": carrera, "materias": materias, "documento": documento,
                "universidad": universidades[carrera["universidad_id"]].get("nombre_corto"),
            }

    iguales = Counter(tuple(sorted(n.lower() for n, _ in p["materias"])) for p in planes.values())
    return {cid: p for cid, p in planes.items()
            if iguales[tuple(sorted(n.lower() for n, _ in p["materias"]))] == 1}


def main() -> None:
    parser = argparse.ArgumentParser(description="Cargar los planes publicados como documento")
    parser.add_argument("--apply", action="store_true",
                        help=f"Escribir en Supabase lo que dejó la vista previa en {HALLADOS}")
    parser.add_argument("universidades", nargs="*", help="Nombres cortos; todas si se omite")
    args = parser.parse_args()

    from rumbo_scraper.database.supabase import get_supabase_client
    client = get_supabase_client()
    if args.apply:
        # The preview's plans, of the universities asked for, and never one
        # for a career that has its subjects by now (a second --apply, or a
        # preview of other universities run since, wrote the file).
        from rumbo_scraper.database.supabase import select_all
        planes = {cid: plan for cid, plan in json.loads(hallados_de(args.universidades).read_text()).items()
                  if not args.universidades or plan["universidad"] in args.universidades}
        if planes:
            ya = {m["carrera_id"] for m in select_all(client.table("materias").select("carrera_id").in_(
                "carrera_id", [plan["carrera"]["id"] for plan in planes.values()]))}
            for cid in [cid for cid, plan in planes.items() if plan["carrera"]["id"] in ya]:
                print(f"(ya tiene materias: {planes.pop(cid)['carrera']['nombre_carrera']})", flush=True)
    else:
        planes = leer(client, set(args.universidades))
        hallados_de(args.universidades).write_text(json.dumps(planes, ensure_ascii=False, indent=1) + "\n")

    filas = []
    por_universidad: dict[str, int] = defaultdict(int)
    for plan in planes.values():
        carrera = plan["carrera"]
        por_anio = dict(Counter(anio for _, anio in plan["materias"]))
        print(f"{plan['universidad']:8} {carrera['nombre_carrera'][:48]:48} "
              f"{len(plan['materias']):3} {por_anio}", flush=True)
        por_universidad[plan["universidad"]] += 1
        vistas: set[str] = set()
        for materia, anio in plan["materias"]:
            if materia.lower() in vistas:
                continue
            vistas.add(materia.lower())
            filas.append({"universidad_id": carrera["universidad_id"], "carrera_id": carrera["id"],
                          "nombre_materia": materia, "anio_cursada": anio})

    if args.apply and filas:
        for inicio in range(0, len(filas), 500):
            client.table("materias").insert(filas[inicio:inicio + 500]).execute()
    if args.apply:
        guardar_las_fuentes(planes.values())
    print(f"Planes: {len(planes)} {dict(por_universidad)}; materias "
          f"{'cargadas' if args.apply else 'a cargar'}: {len(filas)}", flush=True)


def guardar_las_fuentes(planes: Any) -> None:
    """The page or document each plan was read from, kept where the
    verifier looks for it (``data/<university>_planes.json``): a plan read
    from a page the career's own does not link directly (a menu's) is
    verified there."""
    por_universidad: dict[str, dict[str, str]] = defaultdict(dict)
    for plan in planes:
        if plan.get("documento"):
            por_universidad[plan["universidad"].lower()][plan["carrera"]["nombre_carrera"]] = plan["documento"]
    for corto, fuentes in por_universidad.items():
        archivo = Path("data") / f"{corto}_planes.json"
        datos = json.loads(archivo.read_text()) if archivo.exists() else {}
        otros = [p for p in datos.get("planes") or [] if p.get("nombre") not in fuentes]
        datos["planes"] = otros + [{"nombre": nombre, "url": url} for nombre, url in sorted(fuentes.items())]
        archivo.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n")


# Palermo's Escribanía keeps its plan on a page of its own, by semester.
_PLAN_EN_OTRA_PAGINA += (("palermo.edu", "plan de estudios", planes_sitios.plan_up_semestres),)
# The UCU's career pages: a heading per year over its terms' short lists.
_PLANES_EN_LA_PAGINA += (("ucu.edu.ar", planes_sitios.plan_ucu),)
# The UDA's career pages: numbered subjects under a heading per year; the newest plan the page prints.
_PLANES_EN_LA_PAGINA += (("uda.edu.ar", planes_sitios.plan_uda),)
# The UCSF's career pages: the year-by-year reading, with a name printed as two bullets joined.
_PLANES_EN_LA_PAGINA += (("ucsf.edu.ar", planes_sitios.plan_ucsf),)
# The UNViMe's career pages: a tab per year over a panel of its subjects.
_PLANES_EN_LA_PAGINA += (("unvime.edu.ar", planes_sitios.plan_unvime),)
# UNLPam Veterinaria: a block per subject under a heading per year; the sixth year's orientations are left out.
_PLANES_EN_LA_PAGINA += (("vet.unlpam.edu.ar", planes_sitios.plan_vet_unlpam),)
# UNRaf's career pages: a heading per term over its subjects; a plan with an unnamed elective is not read.
_PLANES_EN_LA_PAGINA += (("unraf.edu.ar", planes_sitios.plan_unraf_por_cuatrimestre),)
# The UCC's career pages: an accordion card per year over its subjects (the area-grouped pages give nothing).
_PLANES_EN_LA_PAGINA += (("ucc.edu.ar", planes_sitios.plan_ucc),)
# Palermo's plan pages (the page of the career links "Plan de estudios" as a page of its own).
_PLANES_EN_LA_PAGINA += (("palermo.edu", planes_sitios.plan_palermo),)


if __name__ == "__main__":
    main()
