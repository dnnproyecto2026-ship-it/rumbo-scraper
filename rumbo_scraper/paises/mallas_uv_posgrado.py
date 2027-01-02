"""Plans of the postgraduate programmes of Universidad de Valparaíso (Chile, SIES 72), from the "Plan de Estudios" panel of
each programme's page on postgrados.uv.cl/magister/<programa> and /doctorado/<programa>.

    python -m rumbo_scraper.paises.mallas_uv_posgrado SALIDA.tsv

Each page prints its plan its own way: a heading per semester ("Semestre I", "1° semestre", "Primer semestre", "Año 1")
and under it the subjects, as list items, as headings or as plain lines, with their code ("MAG-101 -", "MGF101") and
credits ("8 créditos SCT", "/ 6 SCT") before or after the name. The panel is read line by line: a line that is only a code,
credits, a teacher ("Dr. …", a list of names), a note or an optional activity is not a subject; code and credits are cut from the rest. A slot of
electives ("Electivo I", "Curso Electivo:") is not a subject, and neither are the options listed under it. A plan is kept
only if its semesters run 1..N with none empty. A page whose plan is a table without semester headings, one where the
menciones print different plans, or one without a plan, is noted and left out (SIN_LECTOR). The programme of the base is
named by hand (PROGRAMAS): the page's title and the registry's name differ too often. A semester's year is (n + 1) // 2.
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

PAIS, CODIGO = "CHL", "72"
SITIO = "https://postgrados.uv.cl"
# Page -> (programme, level) as the registry names it.
PROGRAMAS = {
    "/doctorado/doctorado-en-astrofisica": ("DOCTORADO EN ASTROFISICA", "doctorado"),
    "/doctorado/doctorado-en-derecho": ("DOCTORADO EN DERECHO", "doctorado"),
    "/doctorado/doctorado-en-estadistica": ("DOCTORADO EN ESTADISTICA", "doctorado"),
    "/doctorado/doctorado-fisica": ("DOCTORADO EN CIENCIAS MENCION FISICA", "doctorado"),
    "/doctorado/informatica": ("DOCTORADO EN INGENIERIA INFORMATICA APLICADA", "doctorado"),
    "/magister/administracion-y-gestion-portuaria": ("MAGISTER EN ADMINISTRACION Y GESTION PORTUARIA", "maestria"),
    "/magister/astrofisica": ("MAGISTER EN ASTROFISICA", "maestria"),
    "/magister/bioactividad-de-productos-naturales-y-de-sintesis": ("MAGISTER EN CIENCIAS MENCION BIOACTIVIDAD DE PRODUCTOS NATURALES Y DE SINTESIS", "maestria"),
    "/magister/biodiversidad-conservacion": ("MAGISTER EN CIENCIAS BIOLOGICAS MENCION BIODIVERSIDAD Y CONSERVACION", "maestria"),
    "/magister/biologia-celular-y-molecular": ("MAGISTER EN CIENCIAS MEDICAS MENCION BIOLOGIA CELULAR Y MOLECULAR", "maestria"),
    "/magister/cine": ("MAGISTER EN CINE Y ARTES AUDIOVISUALES", "maestria"),
    "/magister/control-gestion": ("MAGISTER EN PLANIFICACION Y CONTROL DE GESTION", "maestria"),
    "/magister/diversificacion-ensenanza-inclusion": ("MAGISTER EN DIVERSIFICACION DE LA ENSEÑANZA PARA LA INCLUSION EN EL AULA", "maestria"),
    "/magister/educacion": ("MAGISTER EN EDUCACION PARA LA INCLUSION, LA DIVERSIDAD Y LA INTERCULTURALIDAD", "maestria"),
    "/magister/enfermeria": ("MAGISTER EN ENFERMERIA", "maestria"),
    "/magister/ergonomia": ("MAGISTER EN ERGONOMIA Y FACTORES HUMANOS", "maestria"),
    "/magister/estadistica": ("MAGISTER EN ESTADISTICA", "maestria"),
    "/magister/filosofia": ("MAGISTER EN FILOSOFIA CON MENCION EN LOGICA Y FILOSOFIA DE LAS CIENCIAS O EN PENSAMIENTO CONTEMPORANEO", "maestria"),
    "/magister/finanzas-magister": ("MAGISTER EN FINANZAS", "maestria"),
    "/magister/gerontologia-social": ("MAGISTER EN GERONTOLOGIA SOCIAL CON ENFOQUE TRANSDISCIPLINARIO", "maestria"),
    "/magister/gestion-ambiental": ("MAGISTER EN GESTION AMBIENTAL", "maestria"),
    "/magister/gestion-de-organizaciones": ("MAGISTER EN GESTION DE LAS ORGANIZACIONES", "maestria"),
    "/magister/gestion-de-servicios-de-alimentacion-y-nutricion": ("MAGISTER EN GESTION DE SERVICIOS DE ALIMENTACION Y NUTRICION", "maestria"),
    "/magister/gestion-farmaceutica-y-farmacia-asistencial": ("MAGISTER EN GESTION FARMACEUTICA Y FARMACIA ASISTENCIAL", "maestria"),
    "/magister/gobierno-y-gestion-publica": ("MAGISTER EN GOBIERNO Y GESTION PUBLICA", "maestria"),
    "/magister/historicos": ("MAGISTER EN ESTUDIOS HISTORICOS: CULTURA Y SOCIEDAD EN CHILE Y AMERICA LATINA", "maestria"),
    "/magister/informatica-aplicada": ("MAGISTER EN INFORMATICA APLICADA", "maestria"),
    "/magister/ingenieria-biomedica": ("MAGISTER EN CIENCIAS DE LA INGENIERIA MENCION INGENIERIA BIOMEDICA", "maestria"),
    "/magister/ingenieria-maritima": ("MAGISTER EN INGENIERIA MARITIMA, ADAPTACION Y RIESGOS", "maestria"),
    "/magister/ingenieria-sismorresistente": ("MAGISTER EN INGENIERIA SISMORRESISTENTE", "maestria"),
    "/magister/laboratorio-clinico": ("MAGISTER EN ANALISIS CLINICO", "maestria"),
    "/magister/liderazgo-estrategico": ("MAGISTER EN LIDERAZGO ESTRATEGICO", "maestria"),
    "/magister/magister-gestion-construccion": ("MAGISTER EN GESTION DE LA CONSTRUCCION", "maestria"),
    "/magister/magister-sociologia": ("MAGISTER EN SOCIOLOGIA: ESTRUCTURAS Y TRANSFORMACIONES CONTEMPORANEAS", "maestria"),
    "/magister/matematica": ("MAGISTER EN MATEMATICAS", "maestria"),
    "/magister/neurociencia": ("MAGISTER EN CIENCIAS BIOLOGICAS MENCION EN NEUROCIENCIAS", "maestria"),
    "/magister/odontologia": ("MAGISTER EN CIENCIAS ODONTOLOGICAS CON MENCIONES", "maestria"),
    "/magister/patrimonio": ("MAGISTER EN PATRIMONIO", "maestria"),
    "/magister/toxicologia": ("MAGISTER EN TOXICOLOGIA", "maestria"),
    "/magister/trabajo-social-clinico": ("MAGISTER EN TRABAJO SOCIAL CLINICO", "maestria"),
}
# Read and left out, and why (so a later run does not try them again without news).
SIN_LECTOR = {
    "/doctorado/ciencias-mencion-biofisica-y-biologia-computacional": "sin panel de plan",
    "/doctorado/ciencias-mencion-quimica": "sin panel de plan",
    "/doctorado/doctorado-en-matematica": "sin panel de plan",
    "/doctorado/doctorado-en-ciencias-mencion-neurociencias": "unidades troncales a elegir, en texto corrido",
    "/doctorado/doctorado-en-estudios-interdisciplinarios-sobre-pensamiento-cultura-y-sociedad": "plan descrito en prosa",
    "/doctorado/doctorado-envejecimiento": "panel de plan vacio",
    "/doctorado/doctorado-ingenieria": "tabla con especializaciones a elegir",
    "/doctorado/ingenieria-salud": "fundamentos y electivos por docente",
    "/magister/derecho": "un plan por mencion; la base tiene dos programas con menciones",
    "/magister/fisiologia-farmacologia": "tabla sin semestres",
    "/magister/gestion-instituciones-salud": "panel de plan vacio",
    "/magister/infecciones-intrahospitalarias-y-epidemiologia-hospitalaria": "modulos con fechas de una cohorte",
    "/magister/metodos-investigacion-social-multidisciplinaria": "tabla con descripciones",
    "/magister/neuropsicologia-adultos": "tabla sin semestres",
    "/magister/oceanografia": "sin panel de plan",
    "/magister/politicas-publicas": "sin panel de plan",
    "/magister/psicologia-clinica-infantojuvenil": "tabla por columnas",
    "/magister/psicologia-del-trabajo-y-las-organizaciones": "sin panel de plan",
    "/magister/psicologia-social": "plan comun y menciones",
    "/magister/salud-publica": "sin panel de plan",
}

_ROMANOS = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8}
_ORDINALES = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5, "sexto": 6}
_N = r"(\d{1,2}|[ivx]{1,4}|primer|segundo|tercer|cuarto|quinto|sexto)"
_PERIODO = [re.compile(rf"^(semestre|a[nñ]o)\s+{_N}$", re.I),
            re.compile(rf"^{_N}\s*(?:°|º|er|do|ro|to)?\s+(semestre)$", re.I),
            re.compile(rf"^{_N}[-/][ivx]+\s+(semestre)$", re.I)]  # "V-VIII Semestre": one period, numbered by its first
_CODIGO = r"[A-Z]{2,5}[- ]?\d{2,3}"
_CREDITOS = r"\d+\s*(?:cr[eé]ditos?)?\s*(?:SCT|CST)?"
_RUIDO = [
    re.compile(rf"^{_CODIGO}$"),
    re.compile(rf"^(?:{_CODIGO}\s*[,/]?\s*)?{_CREDITOS}$", re.I),
    re.compile(r"^(dr|dra|mg|prof|mtr|ps)\.?\s", re.I),
    re.compile(r"^[*º°]|^O="),
    re.compile(r"^(plan com[uú]n|total)", re.I),
]
_CUPO = re.compile(r"^(seminario |curso |asignatura )?(electiv|optativ)", re.I)


def _numero(texto: str) -> int:
    texto = texto.lower()
    return int(texto) if texto.isdigit() else _ROMANOS.get(texto) or _ORDINALES[texto]


def periodo(linea: str) -> tuple[str, int] | None:
    for patron in _PERIODO:
        m = patron.match(linea)
        if m:
            grupos = [g for g in m.groups()]
            tipo = "año" if any(g and g.lower().startswith("a") and g.lower() not in _ROMANOS for g in grupos[:1]) else "semestre"
            n = next(g for g in grupos if g and g.lower() not in ("semestre", "año", "ano"))
            return tipo, _numero(n)
    return None


def materia(linea: str) -> str:
    """The subject's name, without code, credits and marks; "" when the line is not a subject."""
    linea = linea.split(" / ")[0]  # "Subject / teacher / day and hours"
    if any(p.match(linea) for p in _RUIDO) or len(linea.split()) > 22 or "(opcional)" in linea.lower():
        return ""
    if linea.count(",") >= 2 and not re.search(r"\d|\b(de|la|el|en|del|los|las|para)\b", linea):
        return ""  # a list of teachers
    nombre = re.sub(rf"^{_CODIGO}\s*[-:,.]?\s*", "", linea)
    nombre = re.sub(rf"^{_CREDITOS}\s+", "", nombre, flags=re.I) if re.match(r"^\d+\s*(cr|SCT)", nombre, re.I) else nombre
    nombre = re.sub(r"[\s,.\-–]*\d+\s*(?:cr[eé]ditos?\s*(?:SCT|CST)?|SCT|CST)\.?$", "", nombre, flags=re.I)
    nombre = re.sub(r"\s*\((obligatorio|por menci[oó]n)\)$", "", nombre, flags=re.I)
    return nombre.strip(" .*º-–:")


def plan(pagina: str) -> dict[tuple[str, int], list[str]]:
    """The plan of the page's "Plan de Estudios" panel, {(kind, n): subjects}; {} when it is not whole."""
    paneles = re.split(r'uk-accordion-title" href>', pagina)
    cuerpo = next((p for p in paneles[1:] if re.match(r"\s*Plan de Estudios\s*<", p)), "")
    if not cuerpo:
        return {}
    cuerpo = re.sub(r'<a class="el-title\s*$', "", cuerpo)  # the start of the next panel
    cuerpo = re.sub(r"<(h\d|li|p|br|tr|td|th|div|ul)\b[^>]*>", "\n", cuerpo)
    lineas = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", x)).split()) for x in cuerpo.split("\n")]
    lineas = [x.lstrip("- ").strip() for x in lineas if x.strip()]
    periodos: dict[tuple[str, int], list[str]] = {}
    actual = None
    opciones = False  # inside the list of options of an elective slot
    con_cupo = set()  # periods with a slot of electives: not empty even if they have no subject
    for linea in lineas:
        p = periodo(linea)
        if p:
            actual, opciones = p, False
            periodos.setdefault(actual, [])
            continue
        if actual is None:
            continue
        if _CUPO.match(materia(linea) or linea):
            con_cupo.add(actual)
            opciones = linea.rstrip().endswith((":", "*"))  # its options follow, up to the next credits
            continue
        if opciones:
            if re.match(rf"^(?:{_CODIGO}\s*[,/]?\s*)?{_CREDITOS}$", linea, re.I):
                opciones = False
            continue
        nombre = materia(linea)
        if nombre and nombre.lower() not in {m.lower() for m in periodos[actual]}:
            periodos[actual].append(nombre)
    tipos = {t for t, _ in periodos}
    numeros = sorted(n for _, n in periodos)
    if len(tipos) != 1 or numeros != list(range(1, len(numeros) + 1)) or not all(v or k in con_cupo for k, v in periodos.items()):
        return {}
    return periodos


def _pagina(url: str) -> str:
    if not any(planes.CACHE.glob(hashlib.md5(url.encode()).hexdigest() + ".*")):
        time.sleep(3)
    return planes.descargar(url).read_text(errors="ignore")


def escribir(destino: Path, ver: bool = False) -> None:
    filas = []
    for ruta, (programa, nivel) in PROGRAMAS.items():
        url = SITIO + ruta
        periodos = plan(_pagina(url))
        if not periodos:
            print(f"sin plan entero  {ruta}")
            continue
        for (tipo, n), materias in sorted(periodos.items(), key=lambda x: x[0][1]):
            anio = (n + 1) // 2 if tipo == "semestre" else n
            for m in materias:
                filas.append([PAIS, CODIGO, programa, nivel, anio, f"{tipo} {n}", m, url])
                if ver:
                    print(f"{ruta[:40]:40} {tipo[:3]} {n}  {m}")
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas, {len({f[2] for f in filas})} programas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]), ver="--ver" in sys.argv)
