"""Plans of studies of Duoc UC (Chile, SIES 111), from the interactive grid (malla.duoc.cl) each career's page shows.

    python -m rumbo_scraper.paises.mallas_duoc SALIDA.tsv

writes the rows `planes cargar` reads. Careers whose grids are of different "menciones" are left out: no single plan stands
for them. Of an in-person and an online grid (five two-month terms a year) the in-person one is taken. A block that runs
over three or more terms is a requirement of the whole career (Christian formation, optional credits), not a subject,
unless it is a placement ("práctica"). A grid more than a year longer or shorter than the registry says is of another
programme with the same name (the short one for people who already hold a technical degree).
"""
from __future__ import annotations

import csv
import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.database.terciarios import prolijo
from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar
from rumbo_scraper.paises.mallas_web import clave

INDICE = "https://www.duoc.cl/wp-sitemap-posts-carrera_post_type-1.xml"
# The registry's name for the career whose page says it otherwise.
MISMO_PROGRAMA = {
    "auditoria y analisis de negocios": "AUDITORIA Y ANALISIS DE NEGOCIO",
    "contador general mencion legislacion tributaria": "CONTABILIDAD GENERAL MENCION LEGISLACION TRIBUTARIA",
    "tecnico en comercio exterior": "COMERCIO EXTERIOR",
}
SIGLAS = set("BIM SQL IOT TI TIC IA ERP CRM SAP UX UI SEO SEM CAD CAM KPI PLC CSS HTML DCS BPM SST CNC VFX FX RRSS MVP CX "
             "GPS SIG PMI API IIOT IBME TCA EERR BPA AWS GSCM NX RRHH NIIF IFRS IVA HVAC FTTH LAN WAN VR AR XR HACCP".split())


def nombre_de(texto: str) -> str:
    """"HERRAMIENTAS DE BI I" → as the catalogue writes names, with the acronyms in capitals."""
    return " ".join(p if not re.fullmatch(r"\W*[A-Za-z]{2,5}\W*", p) or (
                        re.sub(r"\W", "", p).upper() not in SIGLAS and re.search(r"(?i)[aeiouy]|^\W*[ivxlc]+\W*$", p)) else p.upper()
                    for p in prolijo(re.sub(r"^\s*-\s+", "", texto)).split())


def malla(pagina: str) -> tuple[int, dict[int, list[str]]]:
    """(terms in a year, {term: subjects})."""
    etiquetas = [html.unescape(x) for x in re.findall(r'mc-sem-label">([^<]*)<', pagina)]
    por_anio = 5 if etiquetas and "Bimestre" in etiquetas[0] else 2
    if por_anio == 5 and "5 Bimestres Anuales" not in pagina:
        return 0, {}
    ciclos: dict[int, list[str]] = {n: [] for n in range(1, len(etiquetas) + 1)}
    cubiertos: set[int] = set()  # terms with a placement that started before
    for clase, atributos, cuerpo in re.findall(r'<div class="(mc-subject(?: [^"]*)?)"([^>]*)>(.*?)mc-tags-row', pagina, re.S):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', atributos))
        nombre = re.search(r'class="mc-name">(.*?)</span>', cuerpo, re.S)
        lugar = re.search(r"grid-column:\s*(\d+)", a.get("style", ""))
        if "placeholder" in clase or not nombre or not lugar or "data-span" not in a:
            continue
        texto = " ".join(html.unescape(re.sub("<[^>]+>", " ", nombre[1])).split())
        # An online grid has a row of five columns per year: the term is the one the subject says, not its column.
        dicho = re.match(r"(\d+)", a.get("data-sem", ""))
        n = int(dicho[1]) if dicho else 0
        if n not in ciclos or not texto or int(lugar[1]) != (n if por_anio == 2 else (n - 1) % 5 + 1):
            return 0, {}
        if int(a["data-span"]) < 3 or re.match(r"(?i)pr[áa]ctica", texto):
            ciclos[n].append(nombre_de(texto))
            cubiertos.update(range(n + 1, n + int(a["data-span"])))
    if not any(ciclos.values()) or any(not ms and n not in cubiertos for n, ms in ciclos.items()):
        return por_anio, {}
    return por_anio, {n: ms for n, ms in ciclos.items() if ms}


def elegir(mallas: list[str]) -> str | None:
    """The career's grid, or none when its grids are of several "menciones"."""
    presenciales = [m for m in mallas if not re.search(r"(?i)-(fol|online|dual)\.html$", m)] or mallas
    return presenciales[0] if len(presenciales) == 1 else None


def escribir(destino: Path) -> None:
    indice = _bajar(INDICE)
    urls = [u for u in re.findall(r"<loc>([^<]+)</loc>", indice.read_text(errors="ignore") if indice else "") if "/carreras/" in u]
    base: dict[str, list[tuple[str, str, float]]] = {}
    for renglon in planes._psql("select programa, nivel, coalesce(max(duracion_anios), 0) from paises_programas where pais='CHL' and "
                                "codigo_institucion='111' and nivel in ('grado','tecnicatura') and not tiene_plan group by 1, 2;").splitlines():
        if renglon:
            programa, nivel, anios = renglon.split("\t")
            base.setdefault(clave(programa), []).append((programa, nivel, float(anios)))

    def leer(url: str) -> tuple[str, str | None, int, dict[int, list[str]]]:
        pagina = _bajar(url)
        texto = pagina.read_text(errors="ignore") if pagina else ""
        titulo = re.search(r"MALLA:</b>\s*([^<]+)<", texto)
        nombre = re.sub(r"\(\w+\)|- PRESENCIAL", "", html.unescape(titulo[1])).strip() if titulo else url.rstrip("/").rsplit("/", 1)[-1]
        # Every page links the nursing grid from its menu.
        mallas = [m for m in sorted(set(re.findall(r"https://malla\.duoc\.cl/mallas/[^\"'<> #]+\.html", texto)))
                  if not m.endswith("/tecnico-en-enfermeria.html")]
        cual = elegir(mallas)
        archivo = _bajar(cual) if cual else None
        return nombre, cual, *(malla(archivo.read_text(errors="ignore")) if archivo else (0, {}))

    iguales = {clave(k): v for k, v in MISMO_PROGRAMA.items()}
    filas = []
    with ThreadPoolExecutor(5) as hilos:
        for nombre, url, por_anio, ciclos in hilos.map(leer, urls):
            buscada = clave(nombre)
            destinos = base.pop(clave(iguales.get(buscada, nombre)), []) if ciclos else []
            largo = max(ciclos, default=0) / (por_anio or 1)
            for programa, _, anios in [d for d in destinos if d[2] and abs(d[2] - largo) > 1]:
                print(f"{programa}: la malla es de {largo:.1f} años y el registro dice {anios:.1f}")
            destinos = [(p, n) for p, n, anios in destinos if not anios or abs(anios - largo) <= 1]
            print(f"{nombre[:64]:64} {len(ciclos):2} x{por_anio} {sum(map(len, ciclos.values())):3} mat -> {len(destinos)} prog"
                  + ("" if ciclos else f"  {url or 'varias menciones o ninguna malla'}"))
            periodo = "bimestre" if por_anio == 5 else "semestre"
            filas += [["CHL", "111", programa, nivel, (n - 1) // por_anio + 1, f"{periodo} {n}", m, url]
                      for programa, nivel in destinos for n, ms in sorted(ciclos.items()) for m in ms]
    print("sin plan: " + "; ".join(sorted(p for ps in base.values() for p, _, _ in ps)))
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
