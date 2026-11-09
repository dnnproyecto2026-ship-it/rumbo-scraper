"""Plans proposed by an AI reader, in batch, for the careers the survey says have their plan in a document or a page.

    python -m rumbo_scraper.database.planes_ia --preparar UNNE UNComa ...      (where production's data is read)
    python -m rumbo_scraper.database.planes_ia UNNE UNComa ... [--paralelo 3] [--limite 40]

For each career of the given universities that has no subjects yet, the survey (``entregables/avance/
sondeo_universidades.csv``) says where its plan is: a PDF (``pdf_con_texto``), the page itself
(``plan_en_pagina``) or a page it links (``plan_en_otra_pagina``). The document is read as the verifier reads it
(``Fuentes.leer``), a ``claude -p`` session reads that text and answers the subjects by year, and the answers go to
``data/planes_ia.csv`` in the sheet ``planes_manuales`` takes. Nothing is written to the database here: that module
loads a row only if every name is written in the document, so an invented or misspelt name is sent back with its
reason. Several sessions run at once; only this process writes the sheet.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

SONDEO = Path("entregables/avance/sondeo_universidades.csv")
SALIDA = Path("data/planes_ia.csv")
CUOTA = Path("data/planes_ia_cuota.json")
PAUSA = 1.5
MODELO = "haiku"      # extracting a plan's subjects from its text is a small task: the cheapest model does it
DIARIO = 360          # careers asked per day at most, so the credits do not run out (it was 120 before the discovered links made it worth more)
CAMPOS = ["universidad", "carrera", "duracion_anios", "donde_buscar", "pista", "link_del_plan_usado",
          "materias (una por renglón: año | nombre)", "cargado_por", "revisado_por", "notas", "nombre_universidad",
          "carrera_id"]
MAXIMO_DE_TEXTO = 60000
INSTRUCCIONES = """Sos el lector de planes de estudio de un catálogo de carreras argentinas. Del texto de abajo (un documento o
una página de la universidad) sacá las materias del plan de la carrera "{carrera}" ({duracion}).

Reglas:
- Copiá cada nombre de materia tal como está escrito en el texto, letra por letra (mayúsculas, tildes, abreviaturas). No lo corrijas ni lo completes.
- "anio" es el año de la carrera en que se cursa, según el propio texto (por año, por cuatrimestre o por semestre: dos cuatrimestres son un año). Si el texto no dice el año, poné null en todas.
- Dejá afuera las optativas y electivas genéricas ("Optativa I"), los seminarios sin nombre, el trabajo final, las prácticas sin nombre, los idiomas a elección y los requisitos de graduación.
- Si el texto tiene más de una carrera o más de un plan, tomá solo el de "{carrera}", el vigente.
- Si el texto no es el plan de esta carrera, o lo cortó o no lo podés leer entero, respondé completo=false y la razón.

Respondé SOLO con un JSON, sin texto antes ni después:
{{"completo": true, "materias": [{{"anio": 1, "nombre": "..."}}], "motivo": ""}}

TEXTO:
{texto}
"""


TAREAS = Path("data/planes_ia_tareas.csv")
DESCUBIERTAS = Path("data/planes_ia_tareas_descubiertas.csv")
VEREDICTOS = Path("data/planes_ia_veredictos.csv")


def _clave(nombre: str) -> str:
    import unicodedata

    plano = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", plano).strip()


def preparar(siglas: list[str]) -> None:
    """The work list: the offers production publishes without a plan, the survey's place for each one's plan,
    and the career of the scraper base with the same name (the base the subjects are written to)."""
    import psycopg

    from rumbo_scraper.database.avance_produccion import url_de_la_base
    from rumbo_scraper.database.sondeo_universidades import ofertas_sin_plan
    from rumbo_scraper.database.supabase import get_supabase_client, select_all

    with SONDEO.open(encoding="utf-8-sig") as archivo:
        sondeo = {f["url"]: f for f in csv.DictReader(archivo, delimiter=";")}
    with psycopg.connect(url_de_la_base(), autocommit=True) as conexion:
        conexion.execute("set statement_timeout = 120000")
        sql = """select u.nombre_corto, c.nombre, coalesce(o.url_oficial, '') from ofertas_publicadas op join ofertas o on o.id = op.oferta_id
            join carreras c on c.id = o.carrera_id join universidades u on u.id = o.universidad_id
            where c.nivel in ('grado', 'pregrado') and u.tipo_institucion in ('universidad', 'instituto_universitario') and (u.nombre_corto = any(%s) or cardinality(%s::text[]) = 0)
              and not exists (select 1 from planes_estudio pe join planes_materias pm on pm.plan_id = pe.id
                              where pe.oferta_id = o.id and pe.vigente)"""
        with conexion.cursor() as cursor:
            cursor.execute(sql, (siglas, siglas))
            sin_plan = cursor.fetchall()
    cliente = get_supabase_client()
    universidades = {u["id"]: u for u in select_all(cliente.table("universidades").select("id,nombre_corto,nombre_oficial"))
                     if not siglas or u.get("nombre_corto") in set(siglas)}
    por_nombre = {(universidades[c["universidad_id"]]["nombre_corto"], _clave(c["nombre_carrera"])): c
                  for c in select_all(cliente.table("carreras").select("id,universidad_id,nombre_carrera,duracion_anios"))
                  if c["universidad_id"] in universidades}
    sitios = {u["nombre_corto"]: u for u in universidades.values()}
    hechas, filas = set(), []
    for sigla, carrera, url in sin_plan:
        fila = sondeo.get(url)
        # (An offer without a page, or whose page gives no plan, is still a task: the search of the site may find one.)
        enlace = (enlace_candidato(fila["motivo"], url, fila["enlace"]) if fila else None) or ""
        base = por_nombre.get((sigla, _clave(carrera)))
        if not base or base["id"] in hechas:
            continue
        hechas.add(base["id"])
        filas.append({"universidad": sigla, "nombre_universidad": sitios[sigla]["nombre_oficial"], "carrera": base["nombre_carrera"],
                      "carrera_id": base["id"], "duracion": base.get("duracion_anios") or "", "link": enlace})
    with TAREAS.open("w", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=["universidad", "nombre_universidad", "carrera", "carrera_id", "duracion", "link"],
                                  delimiter=";")
        escritor.writeheader()
        escritor.writerows(filas)
    print(f"{len(filas)} carreras de {len(set(f['universidad'] for f in filas))} universidades -> {TAREAS}")


def texto_original(cliente: Any, link: str) -> str:
    """The document's text with its case and accents, read once: a page's text, or a PDF's own (``pdftotext``). A
    scanned PDF gives next to nothing: reading it is ``planes_escaneados``'s work, not worth a session's."""
    from rumbo_scraper import verificacion as v

    try:
        respuesta = cliente.get(link)
    except Exception:
        return ""
    if respuesta.status_code != 200:
        return ""
    if respuesta.content[:5] == b"%PDF-":
        with tempfile.NamedTemporaryFile(suffix=".pdf") as archivo:
            archivo.write(respuesta.content)
            archivo.flush()
            try:
                return subprocess.run(["pdftotext", "-layout", "-l", "60", archivo.name, "-"], capture_output=True,
                                      text=True, errors="replace", timeout=120).stdout
            except Exception:
                return ""
    return v.texto_de_html(respuesta.text)


def vale_la_pena(texto: str, carrera: str, link: str = "") -> str:
    """Why a document is not worth a session ("" when it is): neither it nor its address names the career, or nothing
    in it reads like a plan and its address does not say it is one. Menus and other careers' pages were more than half
    of what the sessions were asked; on documents whose answer is known this drops 56% of the useless ones."""
    from urllib.parse import unquote, urlparse

    from rumbo_scraper.database.descubrir_enlaces import _plano, nombra, palabras_de

    plano = _plano(texto)
    palabras = palabras_de(carrera)
    if palabras and sum(p in plano for p in palabras) < max(1, round(len(palabras) * 0.75)) and not nombra(link, carrera):
        return "descartado sin IA: el documento no nombra la carrera"
    if len(re.findall(r"\b(?:ano|anos|cuatrimestre|semestre|asignaturas?|materias?|plan de estudios?)\b", plano)) < 3 \
            and not re.search(r"(?i)plan|curricul|malla", unquote(urlparse(link).path)):
        return "descartado sin IA: no parece un plan"
    return ""


_MARCA_DEL_PLAN = re.compile(r"(?i)plan de estudios?|estructura curricular|primer\s+a[ñn]o|1\s*[°ºer]*\s*a[ñn]o|primer\s+cuatrimestre")


def recortar(texto: str, maximo: int = MAXIMO_DE_TEXTO) -> str:
    """A long document from where its plan starts: a resolution's plan is often past what a session is sent."""
    if len(texto) <= maximo:
        return texto
    marca = _MARCA_DEL_PLAN.search(texto)
    desde = max(0, marca.start() - 500) if marca else 0
    # (A resolution names its plan first in its articles: the plan is at the last mention that still leaves room.)
    for otra in _MARCA_DEL_PLAN.finditer(texto):
        if otra.start() > len(texto) - maximo:
            break
        desde = max(0, otra.start() - 500) if re.match(r"(?i)primer|1", otra.group(0)) else desde
    return texto[desde:desde + maximo]


def cuota_de_hoy(diario: int = DIARIO, ruta: Path = CUOTA) -> int:
    """How many more careers may be asked today."""
    from datetime import date

    usadas = 0
    if ruta.exists():
        datos = json.loads(ruta.read_text())
        usadas = datos.get("usadas", 0) if datos.get("fecha") == str(date.today()) else 0
    return max(0, diario - usadas)


def gastar_cuota(n: int, ruta: Path = CUOTA) -> None:
    from datetime import date

    ya = DIARIO - cuota_de_hoy(DIARIO, ruta)
    ruta.write_text(json.dumps({"fecha": str(date.today()), "usadas": ya + n}))


def respuesta_a_materias(salida: str) -> tuple[list[tuple[str, int | None]], str]:
    """The subjects of the JSON an AI session answered, or the reason it gave none."""
    cuerpo = re.search(r"\{.*\}", salida, re.S)
    if not cuerpo:
        return [], "la respuesta no trae JSON"
    try:
        datos = json.loads(cuerpo.group(0))
    except ValueError:
        return [], "el JSON de la respuesta no se lee"
    if not datos.get("completo"):
        return [], str(datos.get("motivo") or "la IA no lo dio por completo")[:200]
    materias: list[tuple[str, int | None]] = []
    for m in datos.get("materias") or []:
        nombre = " ".join(str(m.get("nombre") or "").split())
        anio = m.get("anio")
        if nombre:
            materias.append((nombre, int(anio) if isinstance(anio, (int, float)) and 1 <= anio <= 7 else None))
    anios = {a for _, a in materias}
    if None in anios and len(anios) > 1:
        return [], "algunas materias con año y otras sin"
    return materias, ""


def enlace_candidato(motivo: str, url: str, enlace: str) -> str | None:
    """Where a survey row says the plan is (a link built by a script, with quotes or '+', is not one)."""
    if motivo in ("pdf_con_texto", "plan_en_otra_pagina") and enlace and not re.search(r"['\"+ ]", enlace):
        return enlace
    return url if motivo == "plan_en_pagina" else None


def a_renglones(materias: list[tuple[str, int | None]]) -> str:
    return "\n".join(f"{a} | {n}" if a else n for n, a in materias)


# The session asks for nothing but the answer: no tools, no settings, no skills, no project around it. A plain
# ``claude -p`` in the repository sent some 48,000 tokens of context with each question; this sends about 560.
COMANDO = ["claude", "-p", "--model", MODELO, "--output-format", "json", "--tools", "", "--no-session-persistence",
           "--system-prompt", "Respondés solo con el JSON que se te pide.", "--setting-sources", "",
           "--strict-mcp-config", "--disable-slash-commands"]
_SIN_CUOTA = threading.Event()


def _sin_invalidos(texto: str) -> str:
    """The text without what cannot be sent: a PDF's text can carry lone surrogates, which no encoding writes."""
    return texto.encode("utf-8", "ignore").decode("utf-8")


def leer_sobre(salida: str) -> tuple[str, str]:
    """(the session's answer, why there is none). The reason is empty when there is an answer."""
    try:
        sobre = json.loads(salida)
    except ValueError:
        return "", "la sesión no devolvió JSON"
    resultado = str(sobre.get("result") or "")
    if sobre.get("is_error") or not resultado:
        return "", resultado[:120] or "la sesión falló"
    return resultado, ""


def _preguntar(tarea: dict[str, Any]) -> dict[str, Any]:
    """The answer about one career. ``transitorio`` marks a failure of the session, not a verdict on the document:
    it is not recorded, and the career is asked again in a later run."""
    if _SIN_CUOTA.is_set():
        return {**tarea, "materias": [], "motivo": "sin cuota", "transitorio": True, "preguntada": False}
    prompt = _sin_invalidos(INSTRUCCIONES.format(
        carrera=tarea["carrera"], texto=recortar(tarea["texto"]),
        duracion=f"{tarea['duracion']} años" if tarea["duracion"] else "duración no indicada"))
    try:
        with tempfile.TemporaryDirectory() as carpeta:   # (nothing of the repository around the session)
            salida = subprocess.run(COMANDO, input=prompt, capture_output=True, text=True, encoding="utf-8",
                                    errors="replace", timeout=420, cwd=carpeta).stdout
    except Exception as error:
        return {**tarea, "materias": [], "motivo": f"falló la sesión: {type(error).__name__}", "transitorio": True, "preguntada": True}
    respuesta, falla = leer_sobre(salida)
    if falla:
        if re.search(r"(?i)limit|quota|credit|not logged", falla):
            _SIN_CUOTA.set()
        return {**tarea, "materias": [], "motivo": falla, "transitorio": True, "preguntada": True}
    materias, motivo = respuesta_a_materias(respuesta)
    return {**tarea, "materias": materias, "motivo": motivo, "transitorio": False, "preguntada": True}


def main() -> None:
    parser = argparse.ArgumentParser(description="Planes propuestos por una IA, para verificar con planes_manuales")
    parser.add_argument("siglas", nargs="*", help="sin siglas: todas las universidades")
    parser.add_argument("--paralelo", type=int, default=3)
    parser.add_argument("--limite", type=int, default=60)
    parser.add_argument("--desde", type=int, default=0)
    parser.add_argument("--diario", type=int, default=DIARIO, help="tope de carreras por día")
    parser.add_argument("--preparar", action="store_true", help="arma la lista de tareas desde producción")
    args = parser.parse_args()
    if args.preparar:
        return preparar(args.siglas)

    from rumbo_scraper.database.supabase import get_supabase_client, select_all
    from rumbo_scraper.database.verificar_catalogo import Fuentes

    cliente = get_supabase_client()
    universidades = {u["nombre_corto"]: u for u in select_all(cliente.table("universidades").select("nombre_corto,sitio_web"))}
    con_materias = {m["carrera_id"] for m in select_all(cliente.table("materias").select("carrera_id")) if m["carrera_id"]}
    intentadas = set()
    if VEREDICTOS.exists():
        with VEREDICTOS.open(encoding="utf-8-sig") as archivo:
            intentadas = {(f[0], f[1], f[2]) for f in csv.reader(archivo, delimiter=";") if len(f) > 2}
    filas_de_tareas = []
    for ruta in (DESCUBIERTAS, TAREAS):   # (the links found in the site first: the survey's own were the ones that did not give the plan)
        if ruta.exists():
            with ruta.open(encoding="utf-8-sig") as archivo:
                filas_de_tareas += list(csv.DictReader(archivo, delimiter=";"))
    if True:
        tareas = [{**t, "duracion": float(t["duracion"]) if t["duracion"] else None, "sitio": universidades[t["universidad"]]["sitio_web"]}
                  for t in filas_de_tareas
                  if (not args.siglas or t["universidad"] in set(args.siglas)) and t["carrera_id"] not in con_materias
                  and t["universidad"] in universidades and t["link"]
                  and (t["universidad"], t["carrera"], t["link"]) not in intentadas]
    # One link per career in a run, the likeliest (the discovered ones come first, in their order): the next is asked
    # only if this one gives nothing.
    vistas: set[str] = set()
    tareas = [t for t in tareas if not (t["carrera_id"] in vistas or vistas.add(t["carrera_id"]))]
    permitidas = min(cuota_de_hoy(args.diario), args.limite)
    if len(tareas) > permitidas:
        print(f"{permitidas} carreras en esta corrida (de {len(tareas)} pendientes)", flush=True)
        tareas = tareas[:permitidas]
    print(f"{len(tareas)} carreras con documento para leer", flush=True)

    # The documents are fetched site by site at the same time (a site is asked one at a time, politely): a slow site
    # does not hold the others.
    por_sitio: dict[str, list[dict[str, Any]]] = {}
    for t in tareas:
        por_sitio.setdefault(t["sitio"], []).append(t)

    def traer(grupo: tuple[str, list[dict[str, Any]]]) -> list[tuple[dict[str, Any], str]]:
        import time

        from rumbo_scraper.spiders.visitante import Visitante

        with Visitante(timeout=30) as visitante:
            leidos = []
            for t in grupo[1]:
                leidos.append((t, texto_original(visitante.client, t["link"])))
                time.sleep(PAUSA)
            return leidos

    legibles = []
    descartadas: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for resultados in pool.map(traer, por_sitio.items()):
            for t, texto in resultados:
                motivo = "sin texto legible (imagen, caída o muy corto)" if len(texto) <= 800 else vale_la_pena(texto, t["carrera"], t["link"])
                if motivo:
                    descartadas.append({**t, "motivo": motivo})
                else:
                    legibles.append({**t, "texto": texto})
    print(f"{len(legibles)} para preguntar, {len(descartadas)} descartadas sin gastar una sesión", flush=True)

    with ThreadPoolExecutor(max_workers=args.paralelo) as pool:
        respuestas = list(pool.map(_preguntar, legibles))
    gastar_cuota(sum(1 for r in respuestas if r["preguntada"]))
    transitorias = [r for r in respuestas if r["transitorio"]]
    if transitorias:
        print(f"{len(transitorias)} sin respuesta de la sesión (se preguntan otra vez): {transitorias[0]['motivo']}", flush=True)
    respuestas = [r for r in respuestas if not r["transitorio"]]

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    with VEREDICTOS.open("a", newline="", encoding="utf-8-sig") as archivo:
        veredictos = csv.writer(archivo, delimiter=";")
        for r in respuestas:
            veredictos.writerow([r["universidad"], r["carrera"], r["link"], len(r["materias"]), r["motivo"]])
        for t in descartadas:
            veredictos.writerow([t["universidad"], t["carrera"], t["link"], 0, t["motivo"]])
    with SALIDA.open("w", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=CAMPOS, delimiter=";")
        escritor.writeheader()
        for r in respuestas:
            if not r["materias"]:
                print(f"  sin plan: {r['universidad']} {r['carrera'][:45]} — {r['motivo']}", flush=True)
                continue
            escritor.writerow({"universidad": r["universidad"], "carrera": r["carrera"], "duracion_anios": r["duracion"] or "",
                               "link_del_plan_usado": r["link"], "materias (una por renglón: año | nombre)": a_renglones(r["materias"]),
                               "cargado_por": f"IA lector en lote ({MODELO}; cotejo literal)", "revisado_por": "",
                               "notas": "", "nombre_universidad": r["nombre_universidad"], "carrera_id": r["carrera_id"]})
    print(f"{sum(1 for r in respuestas if r['materias'])} propuestas -> {SALIDA}; "
          f"verificarlas: python -m rumbo_scraper.database.planes_manuales {SALIDA} [--apply]")


if __name__ == "__main__":
    main()
