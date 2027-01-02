"""Plans of the Universidad Católica Boliviana, Santa Cruz (scz.ucb.edu.bo): each career's page lists its subjects by semester.

    python -m rumbo_scraper.paises.mallas_ucb_scz SALIDA.tsv

After the title "PLAN DE ESTUDIO", a heading per semester ("Semestre 3") or per year ("2° AÑO") is followed by the list of its
subjects. The first heading of another kind ends the plan (the site's menu and address are lists too). The rows carry `sede`,
because each campus has a plan of its own and the registry one programme for all.
"""
from __future__ import annotations

import csv
import html
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar
from rumbo_scraper.paises.mallas_ucb import CODIGO

SITIO = "https://scz.ucb.edu.bo"
SEDE = "Santa Cruz de la Sierra"
# The page's address -> the career as the registry names it. "Auditoría" and "Ingeniería de Sistemas" have no page.
CARRERAS = {
    "administracion-de-empresas": "Administración de Empresas", "arquitectura": "Arquitectura",
    "artes-dramaticas": "Artes Dramáticas", "comunicacion-audiovisual-diakonia": "Comunicación Audiovisual",
    "derecho": "Derecho", "ingenieria-civil": "Ingeniería Civil", "ingenieria-comercial": "Ingeniería Comercial",
    "ingenieria-en-agronegocios": "Ingeniería de Agronegocios", "ingenieria-financiera": "Ingeniería Financiera",
    "ingenieria-industrial": "Ingeniería Industrial", "ingenieria-mecatronica": "Ingeniería Mecatrónica",
    "licenciatura-en-ciencias-religiosas": "Ciencias Religiosas", "licenciatura-en-psicopedagogia": "Psicopedagogía",
    "licenciatura-en-trabajo-social": "Trabajo Social", "medicina": "Medicina", "odontologia": "Odontología",
    "tecnico-superior-y-licenciatura-en-educacion-especial": "Educación Especial",
}
_PIEZA = re.compile(r'<h\d[^>]*elementor-heading-title[^>]*>(?P<titulo>.*?)</h\d>|elementor-icon-list-text">(?P<item>.*?)</span>', re.S)


def _texto(trozo: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", trozo)).split())


def plan(pagina: str) -> list[tuple[str, int, list[str]]]:
    """[(period, year, subjects)] in the page's order; [] if the periods are not 1, 2, 3... each with its subjects."""
    inicio = re.search(r">\s*PLAN DE ESTUDIOS?\s*<", pagina)
    if not inicio:
        return []
    periodos: list[tuple[str, int, list[str]]] = []
    for m in _PIEZA.finditer(pagina, inicio.end()):
        if m["titulo"] is not None:
            t = re.fullmatch(r"(semestre) (\d+)|(\d+)\s*[°º] (año)", _texto(m["titulo"]), re.I)
            if not t:
                break
            n = int(t[2] or t[3])
            periodos.append((f"semestre {n}", (n + 1) // 2, []) if t[1] else (f"año {n}", n, []))
        elif not periodos:
            return []
        else:  # Medicina marks each subject as yearly (A) or of one semester (S); a footnote may follow a name after "*"
            periodos[-1][2].append(re.sub(r"\s*(\([AS]\)|\*.*)$", "", _texto(m["item"])))
    numeros = [int(p.split()[1]) for p, _, _ in periodos]
    if len(numeros) < 4 or numeros != list(range(1, len(numeros) + 1)) or not all(ms for _, _, ms in periodos):
        return []
    # Derecho's page has most of semester 6 copied into semester 7: with three names repeated, one semester is not the real one.
    nombres = Counter(m.lower() for _, _, ms in periodos for m in ms)
    return periodos if sum(n > 1 for n in nombres.values()) < 3 else []


def escribir(destino: Path) -> None:
    urls = {f"{SITIO}/{p}/": c for p, c in CARRERAS.items()}
    with ThreadPoolExecutor(4) as hilos:
        documentos = dict(zip(urls, hilos.map(_bajar, urls)))
    filas = []
    for url, programa in urls.items():
        periodos = plan(documentos[url].read_text(encoding="utf-8", errors="ignore")) if documentos[url] else []
        print(f"{programa:30} {len(periodos):2} períodos {sum(len(ms) for _, _, ms in periodos):3} materias")
        filas += [["BOL", CODIGO, programa, "grado", anio, periodo, m, url, "", SEDE] for periodo, anio, ms in periodos for m in ms]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow((*planes.COLUMNAS, "modalidad", "sede"))
        w.writerows(filas)
    print(f"{len(filas)} filas en {destino.name}")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
