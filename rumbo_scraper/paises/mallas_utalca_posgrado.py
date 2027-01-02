"""Plans of the postgraduate programmes of Universidad de Talca (Chile, SIES 78), from the "Malla Curricular" panel of each
programme's page on postgrado.utalca.cl/programa/<programa>/.

    python -m rumbo_scraper.paises.mallas_utalca_posgrado SALIDA.tsv [--ver]

The panel is an Elementor accordion: its items are headed "Año N", "Plan de Estudios" or a mención, and each holds blocks
whose first paragraph, in bold, names the period ("Trimestre I", "Semestre II", "Trimestre V y VI"); every other paragraph
is a subject, its name (sometimes broken by a <br>) followed by its credits in italics ("6 SCT-Chile – 162 horas"). The
name is the paragraph's text before the italics. A slot of electives or optatives ("Electivo I", "Optativo
especializado 1") is not a subject; notes ("*…", "Nota:", "(Hito …)") are not either. A plan is kept only if its periods
run 1..N, each one once, of one kind: a page with a plan per mención or perfil repeats its periods and is left out, as is
a page without periods (SIN_LECTOR). A period's year is the "Año N" heading above it, or empty when the page gives none; when
each year numbers its periods from I again, they are counted on from the year before ("Año 2, Trimestre I" is trimestre
4). What a bare year holds with no period under it ("Año 3: Tesis") is not read, unless the page names no period at all:
then each year, 1..N, is read whole, with an empty period (the medical specialities). Credits written in the paragraph's
own text, not in italics ("Bioética 1 SCT-Chile", "Periodoncia<br />2 SCT-Chile – 54 horas"), are cut from the name.
"""
from __future__ import annotations

import csv
import hashlib
import html
import re
import sys
import time
from pathlib import Path

from rumbo_scraper.paises import planes

PAIS, CODIGO = "CHL", "78"
SITIO = "https://postgrado.utalca.cl/programa/"
# Page slug -> programme of the registry ("maestria", "doctorado" or "especializacion").
PROGRAMAS = {
    "doctorado-en-ciencias-agrarias": ("DOCTORADO EN CIENCIAS AGRARIAS", "doctorado"),
    "doctorado-en-ciencias-biomedicas": ("DOCTORADO EN CIENCIAS BIOMEDICAS", "doctorado"),
    "doctorado-en-ciencias-de-la-ingenieria-electrica": ("DOCTORADO EN CIENCIAS DE LA INGENIERIA ELECTRICA", "doctorado"),
    "doctorado-en-ciencias-humanas": ("DOCTORADO EN CIENCIAS HUMANAS", "doctorado"),
    "doctorado-en-ciencias-mencion-biologia-vegetal-y-biotecnologia": ("DOCTORADO EN CIENCIAS MENCION BIOLOGIA VEGETAL Y BIOTECNOLOGIA", "doctorado"),
    "doctorado-en-ciencias-mencion-investigacion-y-desarrollo-de-productos-bioactivos": ("DOCTORADO EN CIENCIAS MENCION INVESTIGACION Y DESARROLLO DE PRODUCTOS BIOACTIVOS", "doctorado"),
    "doctorado-en-ciencias-mencion-modelado-de-sistemas-quimicos-y-biologicos": ("DOCTORADO EN CIENCIAS, MENCION MODELADO DE SISTEMAS QUIMICOS Y BIOLOGICOS", "doctorado"),
    "doctorado-en-derecho": ("DOCTORADO EN DERECHO", "doctorado"),
    "doctorado-en-economia": ("DOCTORADO EN ECONOMIA", "doctorado"),
    "doctorado-en-envejecimiento": ("DOCTORADO EN ENVEJECIMIENTO", "doctorado"),
    "doctorado-en-ingenieria": ("DOCTORADO EN INGENIERIA", "doctorado"),
    "doctorado-en-management": ("DOCTORADO EN MANAGEMENT", "doctorado"),
    "doctorado-en-matematicas": ("DOCTORADO EN MATEMATICA", "doctorado"),
    "doctorado-en-psicologia": ("DOCTORADO EN PSICOLOGIA", "doctorado"),
    "doctorado-en-sistemas-de-ingenieria": ("DOCTORADO EN SISTEMAS DE INGENIERIA", "doctorado"),
    "magister-en-bioquimica-y-biologia-molecular": ("MAGISTER EN BIOQUIMICA Y BIOLOGIA MOLECULAR", "maestria"),
    "magister-en-ciencias-con-mencion-en-matematicas": ("MAGISTER EN CIENCIAS MENCION MATEMATICAS", "maestria"),
    "magister-en-ciencias-de-la-ingenieria-con-mencion-en-conversion-de-energia": ("MAGISTER EN CIENCIAS DE LA INGENIERIA MENCION CONVERSION DE ENERGIA", "maestria"),
    "magister-en-ciencias-de-la-salud-bucal-y-maxilofacial": ("MAGISTER EN CIENCIAS DE LA SALUD BUCAL Y MAXILOFACIAL", "maestria"),
    "magister-en-derecho-constitucional": ("MAGISTER EN DERECHO CONSTITUCIONAL", "maestria"),
    "magister-en-derecho-procesal-penal": ("MAGISTER EN DERECHO PROCESAL PENAL", "maestria"),
    "magister-en-ecologia-aplicada": ("MAGISTER EN ECOLOGIA APLICADA", "maestria"),
    "magister-en-economia": ("MAGISTER EN ECONOMIA", "maestria"),
    "magister-en-educacion-basada-en-competencias": ("MAGISTER EN EDUCACION BASADA EN COMPETENCIAS", "maestria"),
    "magister-en-geotecnia-y-medioambiente-aplicados-a-la-mineria": ("MAGISTER EN GEOTECNIA Y MEDIO AMBIENTE APLICADOS A LA MINERIA", "maestria"),
    "magister-en-gestion-ambiental-territorial": ("MAGISTER EN GESTION AMBIENTAL TERRITORIAL", "maestria"),
    "magister-en-gestion-de-sistemas-de-salud": ("MAGISTER EN GESTION DE SISTEMAS DE SALUD", "maestria"),
    "magister-en-gestion-tecnologica": ("MAGISTER EN GESTION TECNOLOGICA", "maestria"),
    "magister-en-gestion-y-politicas-publicas": ("MAGISTER EN GESTION Y POLITICAS PUBLICAS", "maestria"),
    "magister-en-gobernanza-innovacion-y-gestion-publica": ("MAGISTER EN GOBERNANZA, INNOVACION Y GESTION PUBLICA", "maestria"),
    "magister-en-hortofruticultura": ("MAGISTER EN HORTOFRUTICULTURA", "maestria"),
    "magister-en-politica-y-gestion-educacional": ("MAGISTER EN POLITICA Y GESTION EDUCACIONAL", "maestria"),
    "masters-in-second-language-learning-msll": ("MASTERS IN SECOND LANGUAGE LEARNING", "maestria"),
    "especializacion-en-endodoncia": ("ESPECIALIZACION EN ENDODONCIA", "especializacion"),
    "especializacion-en-imagenologia-oral-y-maxilofacial": ("ESPECIALIZACION EN IMAGENOLOGIA ORAL Y MAXILOFACIAL", "especializacion"),
    "especializacion-en-medicina-familiar-y-comunitaria": ("ESPECIALIZACION EN MEDICINA FAMILIAR Y COMUNITARIA", "especializacion"),
    "especializacion-en-medicina-interna": ("PROGRAMA DE ESPECIALIZACION EN MEDICINA INTERNA", "especializacion"),
    "especializacion-en-odontogeriatria": ("ESPECIALIZACION EN ODONTOGERIATRIA", "especializacion"),
    "especializacion-en-odontopediatria": ("ESPECIALIZACION EN ODONTOPEDIATRIA", "especializacion"),
    "especializacion-en-ortodoncia-y-ortopedia-dentomaxilofacial": ("ESPECIALIDAD EN ORTODONCIA Y ORTOPEDIA DENTOMAXILOFACIAL", "especializacion"),
    "especializacion-en-pediatria": ("PROGRAMA DE ESPECIALIZACION EN PEDIATRIA", "especializacion"),
    "especializacion-en-periodoncia": ("ESPECIALIZACION EN PERIODONCIA", "especializacion"),
    "especializacion-en-psiquiatria-adultos": ("ESPECIALIZACION EN PSIQUIATRIA ADULTOS", "especializacion"),
    "especializacion-en-rehabilitacion-oral": ("ESPECIALIZACION EN REHABILITACION ORAL", "especializacion"),
}
# Diplomados: their page has no accordion but a second "Malla Curricular" block of "Módulo N°k" items, each followed by
# the module's name; a diplomado's plan is its modules, with no year or period.
DIPLOMADOS = {
    "diplomado-de-actualizacion-en-derecho-penal": "DIPLOMADO EN ACTUALIZACION EN DERECHO PENAL",
    "diplomado-en-derecho-procesal-penal": "DIPLOMADO EN DERECHO PROCESAL PENAL",
    "diplomado-en-diseno-y-gestion-curricular": "DIPLOMADO EN DISEÑO Y GESTION CURRICULA",
    "diplomado-en-evaluacion-y-tratamiento-del-tept-y-tept": "DIPLOMADO EN EVALUACION Y TRATAMIENTO DEL TEPT Y TEPT COMPLEJO DESDE LA PERSPECTIVA COGNITIVO CONDUCTUAL",
    "diplomado-en-gestion-estrategica-de-la-vinculacion-con-el-medio": "DIPLOMADO EN GESTION ESTRATEGICA DE LA VINCULACION CON EL MEDIO",
    "diplomado-en-hidrografia-y-gestion-de-cuencas-hidrograficas": "DIPLOMADO EN HIDROLOGIA Y GESTION DE CUENCAS HIDROGRAFICAS",
    "diplomado-en-matematica-actuarial": "DIPLOMADO EN MATEMATICA ACTUARIAL",
    "diplomado-en-medicina-oral": "DIPLOMADO EN MEDICINA ORAL",
    "diplomado-en-riego-tecnificado": "DIPLOMADO EN RIEGO TECNIFICADO",
    "diplomado-en-salud-publica": "DIPLOMADO EN SALUD PUBLICA",
    "diplomado-en-tecnicas-de-cirugia-plastica-periodontal-y-periimplantaria": "DIPLOMADO EN TECNICAS DE CIRUGIA PLASTICA PERIODONTAL Y PERIIMPLANTARIA",
}
# Read and left out, and why.
SIN_LECTOR = {
    "magister-en-administracion-de-empresas": "una malla por mencion; la base tiene un solo MBA Ejecutivo",
    "magister-en-derecho": "una malla por mencion (4)",
    "magister-en-derecho-penal": "plan academico y profesional",
    "magister-en-derecho-del-trabajo-y-de-la-seguridad-social": "plan academico y profesional",
    "magister-en-ciencias-de-la-ingenieria-con-mencion-en-ingenieria-mecanica": "cursos genericos (General 1..4)",
    "magister-en-innovacion-basada-en-ciencias": "no esta en la base",
    "masters-in-second-language-learning-msll-english": "version en ingles de la misma pagina",
    "especializacion-en-implantologia-bucomaxilofacial": "semestres I-IV y luego Trimestre V",
    "diplomado-en-geomecanica-y-geotecnia-para-disenos-mineros": "el modulo 6 esta cortado en la pagina ('... en Geomecanica y Geo')",
    "diplomado-en-transformacion-digital": "la base tiene 'Gestion Publica con enfoque en Transformacion Digital', no se une",
}
_MODULO = re.compile(r"^m[oó]dulo\s+n?[°º]?\s*(\d{1,2})\b[\s:.–-]*(.*)$", re.I)

_ROMANOS = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10, "xi": 11, "xii": 12}
_PERIODO = re.compile(r"^(trimestre|semestre)\s+([ivx]+|\d{1,2})(?:\s*(?:y|-|–)\s*([ivx]+|\d{1,2}))?$", re.I)
_ANIO = re.compile(r"^a[ñn]o\s+(\d)$", re.I)
_CUPO = re.compile(r"^(electiv|optativ|curso electiv|asignatura electiv|formaci[oó]n optativa|seminario electiv)", re.I)
_CREDITOS = re.compile(r"\s*\d+(?:[.,]\d+)?\s*SCT\b")
_RUIDO = re.compile(r"^(\*|\(|nota\b|importante\b|plan de estudios?\b|menci[oó]n\b|\d+\s*sct)", re.I)


def _numero(texto: str) -> int:
    texto = texto.lower()
    return int(texto) if texto.isdigit() else _ROMANOS[texto]


def _texto(fragmento: str) -> str:
    fragmento = re.sub(r"<br\s*/?>", " ", fragmento)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragmento)).split())


def _panel(pagina: str) -> str:
    i = pagina.find("Malla Curricular")
    if i < 0:
        return ""
    fin = [j for j in (pagina.find(m, i) for m in ("Cuerpo Acad", "Académicos/as del programa", "Arancel")) if j > 0]
    return pagina[i:min(fin) if fin else len(pagina)]


def nombre(parrafo: str) -> str:
    """The subject of a paragraph: its text before the italic credits, with its trailing marks cut."""
    texto = _texto(parrafo)
    creditos = _CREDITOS.search(texto)  # "Bioética 1 SCT-Chile", "Patología Bucal<br />2 SCT-Chile – 54 horas"
    texto = texto[:creditos.start()] if creditos else _texto(re.split(r"<em\b", parrafo, maxsplit=1)[0])
    texto = re.sub(r"\s*\(\s*\*+\s*\)\s*$|\s*\*+\s*$", "", texto)
    return texto.strip(" .–-:")


def plan(pagina: str) -> dict[tuple[str, int], tuple[int | None, list[str]]]:
    """{(kind, n): (year, subjects)} of the page's panel; {} when the plan is not whole or not one."""
    panel = _panel(pagina)
    if not panel:
        return {}
    # Headings of the accordion items ("Año 1") and paragraphs, in the order they come.
    piezas = re.findall(r'<div class="e-n-accordion-item-title-text">(.*?)</div>|<p\b[^>]*>(.*?)</p>', panel, re.S)
    periodos: dict[tuple[str, int], tuple[int | None, list[str]]] = {}
    anuales: dict[int, list[str]] = {}  # subjects under a bare year, used only when the page names no period at all
    actual, anio, vistos = None, None, []
    desde = 0  # periods of the years before: a page that numbers each year's periods from I counts on from them
    for titulo, parrafo in piezas:
        texto = _texto(titulo or parrafo)
        if not texto:
            continue
        m = _ANIO.match(texto)
        if m:
            anio, actual = int(m.group(1)), None  # what follows a bare year, with no period, is not read
            continue
        if titulo:
            continue
        m = _PERIODO.match(texto)
        if m:
            n = _numero(m.group(2))
            hasta = _numero(m.group(3)) if m.group(3) else n  # "Trimestre I y II" takes two periods, named by the first
            if vistos and anio and anio > 1 and n == 1 and desde + n <= vistos[-1][2]:
                desde = vistos[-1][2]
            actual = (m.group(1).lower(), desde + n)
            vistos.append((actual[0], desde + n, desde + hasta))
            periodos.setdefault(actual, (anio, []))
            continue
        if actual is None and anio is None:
            continue
        materia = nombre(parrafo)
        if not materia or _CUPO.match(materia) or _RUIDO.match(materia) or len(materia.split()) > 25:
            continue
        lista = periodos[actual][1] if actual else anuales.setdefault(anio, [])
        if materia.lower() not in {x.lower() for x in lista}:
            lista.append(materia)
    if not vistos:  # a plan by years only ("Año 1", "Año 2"...), each year a period of its own
        if anuales and sorted(anuales) == list(range(1, len(anuales) + 1)) and all(anuales.values()):
            return {("año", a): (a, lista) for a, lista in anuales.items()}
        return {}
    tipos = {t for t, _ in periodos}
    seguidos = all(v[1] == (vistos[i - 1][2] if i else 0) + 1 for i, v in enumerate(vistos))
    if len(tipos) != 1 or not seguidos:
        return {}
    if not any(v[1] for v in periodos.values()):
        return {}
    return periodos


def modulos(pagina: str) -> list[str]:
    """The modules of a diplomado's page, in order; [] unless they are numbered 1..N, each with a name."""
    inicios = [m.end() for m in re.finditer("Malla Curricular", pagina)]
    if not inicios:
        return []
    bloque = pagina[inicios[-1]:]
    fin = bloque.find("Arancel")
    bloque = re.sub(r"</span>\s*<span\b[^>]*>", "", bloque[:fin if fin > 0 else len(bloque)])  # Word runs split words
    piezas = [_texto(p) for p in re.findall(r"<p\b[^>]*>(.*?)</p>", bloque, re.S)]
    piezas = [p for p in piezas if p]
    nombres, numeros = [], []
    for i, pieza in enumerate(piezas):
        m = _MODULO.match(pieza)
        if not m:
            continue
        nombre_ = m.group(2) or (piezas[i + 1] if i + 1 < len(piezas) and not _MODULO.match(piezas[i + 1]) else "")
        if nombre_:  # "Módulo N°2 Penas", or the name in the paragraph after; the classes listed under it are not read
            numeros.append(int(m.group(1)))
            nombres.append(nombre_.strip(" .–-:"))
    if numeros != list(range(1, len(numeros) + 1)):
        return []
    return nombres


def _pagina(url: str) -> str:
    if not any(planes.CACHE.glob(hashlib.md5(url.encode()).hexdigest() + ".*")):
        time.sleep(3)
    return planes.descargar(url).read_text(errors="ignore")


def escribir(destino: Path, ver: bool = False) -> None:
    filas = []
    for slug, (programa, nivel) in PROGRAMAS.items():
        url = SITIO + slug + "/"
        periodos = plan(_pagina(url))
        if not periodos:
            print(f"sin plan entero  {slug}")
            continue
        for (tipo, n), (anio, materias) in sorted(periodos.items(), key=lambda x: x[0][1]):
            for m in materias:
                filas.append([PAIS, CODIGO, programa, nivel, anio or "", "" if tipo == "año" else f"{tipo} {n}", m, url])
                if ver:
                    print(f"{slug[:40]:40} {anio or '-'} {tipo[:4]} {n}  {m}")
    for slug, programa in DIPLOMADOS.items():
        url = SITIO + slug + "/"
        lista = modulos(_pagina(url))
        if not lista:
            print(f"sin modulos  {slug}")
            continue
        for m in lista:
            filas.append([PAIS, CODIGO, programa, "diplomado", "", "", m, url])
            if ver:
                print(f"{slug[:40]:40} modulo  {m}")
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas, {len({f[2] for f in filas})} programas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]), ver="--ver" in sys.argv)
