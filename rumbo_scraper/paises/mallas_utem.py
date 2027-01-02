"""Plans of studies of Universidad Tecnológica Metropolitana (Chile), from the semester lists on each career's page.

    python -m rumbo_scraper.paises.mallas_utem SALIDA.tsv

writes the rows `planes cargar` reads. A page of utem.cl/carreras/<career> prints a card "Semestre IV" per semester with the list of
its subjects. A page is taken only if its cards run I..N without an empty one and N is the length the page declares. The slots of
electives are not subjects.
"""
from __future__ import annotations

import csv
import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar

SITIO = "https://www.utem.cl"
CODIGO = "85"
CARRERAS = {
    "administracion-publica": "ADMINISTRACION PUBLICA", "arquitectura": "ARQUITECTURA",
    "bachillerato-en-ciencias-de-la-ingenieria": "BACHILLERATO EN CIENCIAS DE LA INGENIERIA",
    "bibliotecologia-y-documentacion": "BIBLIOTECOLOGIA Y DOCUMENTACION",
    "contador-publico-y-auditor": "CONTADOR PUBLICO AUDITOR", "derecho": "DERECHO",
    "diseno-en-comunicacion-visual": "DISEÑO EN COMUNICACION VISUAL", "diseno-industrial": "DISEÑO INDUSTRIAL",
    "ingenieria-civil-biomedica": "INGENIERIA CIVIL BIOMEDICA",
    "ingenieria-civil-en-ciencia-de-datos": "INGENIERIA CIVIL EN CIENCIA DE DATOS",
    "ingenieria-civil-en-computacion-mencion-informatica": "INGENIERIA CIVIL EN COMPUTACION MENCION INFORMATICA",
    "ingenieria-civil-en-prevencion-de-riesgos-y-medioambiente": "INGENIERIA CIVIL EN PREVENCION DE RIESGOS Y MEDIO AMBIENTE",
    "ingenieria-civil-electronica": "INGENIERIA CIVIL EN ELECTRONICA", "ingenieria-civil-en-mecanica": "INGENIERIA CIVIL EN MECANICA",
    "ingenieria-civil-en-obras-civiles": "INGENIERIA CIVIL EN OBRAS CIVILES",
    "ingenieria-civil-industrial": "INGENIERIA CIVIL INDUSTRIAL", "ingenieria-civil-matematica": "INGENIERIA CIVIL MATEMATICA",
    "ingenieria-civil-quimica": "INGENIERIA CIVIL QUIMICA", "ingenieria-comercial": "INGENIERIA COMERCIAL",
    "ingenieria-en-biotecnologia": "INGENIERIA EN BIOTECNOLOGIA",
    "ingenieria-en-comercio-internacional": "INGENIERIA EN COMERCIO INTERNACIONAL",
    "ingenieria-en-construccion": "INGENIERIA EN CONSTRUCCION", "ingenieria-en-geomensura": "INGENIERIA EN GEOMENSURA",
    "ingenieria-en-gestion-turistica": "INGENIERIA EN GESTION TURISTICA", "ingenieria-en-informatica": "INGENIERIA EN INFORMATICA",
    "ingenieria-industrial": "INGENIERIA INDUSTRIAL", "psicologia": "PSICOLOGIA", "quimica-industrial": "QUIMICA INDUSTRIAL",
    "quimica-y-farmacia": "QUIMICA Y FARMACIA", "trabajo-social": "TRABAJO SOCIAL",
}
SOLO_PRESENCIAL = {"INGENIERIA CIVIL INDUSTRIAL"}  # the registry has a distance continuity programme with the same name
# Left out: the careers the registry does not list (Ingeniería Civil en Minas, Ingeniería en Información y Control de Gestión).
CUPO = re.compile(r"(asignatura |curso |taller )?(electiv|optativ)|(EFE|EPPS ?\d?)$|Formación (Integral|Sello)|Práctica (Intermedia|Profesional)|Trabajo de T[ií]tul|Diploma: Asignatura|.*\((s[oó]lo) ", re.I)  # and what only an intermediate exit asks
ERRATAS = {"Probalidades": "Probabilidades", "Aplicaos": "Aplicados", "Ciudanía": "Ciudadanía", "Desing Trinking": "Design Thinking",
           "Elctrotecnia": "Electrotecnia", "Políticas Publicas": "Políticas Públicas",
           "Residuos Solidos": "Residuos Sólidos", "Riegos de Desastres": "Riesgos de Desastres", "Estrátegica": "Estratégica",
           "Introducción a La": "Introducción a la"}  # misprints of the pages
ROMANOS = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11, "XII": 12}


def _texto(marcado: str) -> str:
    texto = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", marcado)).split()).strip(" .*")
    return re.sub(r" (ICOC|\(mínimo \d+ horas\))$", "", texto)


def malla(pagina: str) -> list[tuple[int, str]]:
    """The page's subjects as (semester, name). Raises if its semesters are not whole."""
    tarjetas = re.findall(r'section__card__title">\s*Semestre\s+([IVX]+)\s*</h4>\s*<div class="section__card__content">(.*?)</div>', pagina, re.S)
    numeros = [ROMANOS.get(r, 0) for r, _ in tarjetas]
    declara = re.search(r"Duración:\s*(\d+)\s+[Ss]emestres", _texto(pagina))
    if not numeros or numeros != list(range(1, len(numeros) + 1)):
        raise ValueError(f"semestres {numeros}")
    if declara and int(declara[1]) != len(numeros):
        raise ValueError(f"{len(numeros)} semestres y la página declara {declara[1]}")
    filas = []
    for n, (_, contenido) in zip(numeros, tarjetas):
        nombres = [t for li in re.findall(r"<li[^>]*>(.*?)</li>", contenido, re.S) if (t := _texto(li))]
        if not nombres:
            raise ValueError(f"semestre {n} vacío")
        for mal, bien in ERRATAS.items():
            nombres = [t.replace(mal, bien) for t in nombres]
        filas += [(n, t) for t in nombres if not CUPO.match(t)]
    return filas


def _leer(carrera: str) -> tuple[str, list[tuple[int, str]], str]:
    url = f"{SITIO}/carreras/{carrera}/"
    documento = _bajar(url)
    if documento is None:
        return url, [], "sin respuesta"
    try:
        return url, malla(documento.read_text(errors="ignore")), ""
    except ValueError as e:
        return url, [], str(e)


def escribir(destino: Path) -> None:
    filas = []
    with ThreadPoolExecutor(4) as ex:
        for (carrera, programa), (url, materias, error) in zip(CARRERAS.items(), ex.map(_leer, CARRERAS)):
            print(f"{programa[:50]:50} {max((n for n, _ in materias), default=0):2} sem {len(materias):3} mat {error}")
            filas += [["CHL", CODIGO, programa, "pregrado" if programa.startswith("BACHILLERATO") else "grado", (n + 1) // 2,
                       f"semestre {n}", nombre, url, "presencial" if programa in SOLO_PRESENCIAL else "", ""] for n, nombre in materias]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow((*planes.COLUMNAS, "modalidad", "sede"))
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
