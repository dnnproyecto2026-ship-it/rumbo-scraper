"""Plans of studies of the Universidad de la Empresa (UDE, Uruguay), from each career's own page on ude.edu.uy: under
"Plan de estudios", one heading per semester ("Primer semestre") with the list of its subjects; the health careers have
one tab per year instead.

    python -m rumbo_scraper.paises.mallas_ude SALIDA.tsv

A plan enters only whole: semesters in order from the first, none empty, and as many as twice the years the base keeps
for the career. The slots of an elective ("Electiva Técnica I", "Optativa") are not subjects.
"""
from __future__ import annotations

import csv
import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from rumbo_scraper.paises import planes

PAIS, CODIGO = "URY", "universidad-de-la-empresa-ude"
SITIO = "https://ude.edu.uy/"
_E, _I, _J = "facultades-de-ciencias-empresariales/", "facultad-de-ingenieria/", "facultad-de-ciencias-juridicas/"
_D, _S, _A = "facultad-de-diseno-y-comunicacion/", "facultad-de-ciencias-de-la-salud/", "facultad-de-ciencias-agrarias/"
_ED = "facultad-de-ciencias-de-la-educacion/"
# programme and level in the base: (its page, its years in the base; None when the base has none). Técnico en Informática:
# 3 in the base, five semesters in the page, whose third year is only the "Proyecto Integrador".
FUENTES: dict[tuple[str, str], tuple[str, float | None]] = {
    ("Contador Público", "grado"): (_E + "contador-publico/", 4),
    ("Licenciatura en Administración de Empresas", "grado"): (_E + "licenciatura-en-administracion-de-empresas/", 4),
    ("Licenciatura en Comercio Exterior", "grado"): (_E + "licenciado-en-comercio-exterior/", None),
    ("Licenciatura en Economía y Finanzas", "grado"): (_E + "licenciatura-en-economia-y-finanzas/", 4),
    ("Licenciatura en Marketing", "grado"): (_E + "licenciatura-en-marketing/", 4),
    ("Licenciatura en Recursos Humanos", "grado"): (_E + "licenciatura-en-recursos-humanos/", 4),
    ("Ingeniería en Informática", "grado"): (_I + "ingenieria-en-informatica/", 5),
    ("Licenciatura en Informática", "grado"): (_I + "licenciatura-en-informatica/", 4),
    ("Licenciatura en Logística", "grado"): (_I + "licenciatura-en-logistica/", 4),
    ("Analista en Ingeniería Informática", "grado"): (_I + "analista-en-ingenieria-informatica/", None),
    ("Técnico en Informática", "tecnicatura"): (_I + "tecnico-en-informatica/", 2.5),
    ("Escribanía", "grado"): (_J + "escribania/", 5),
    ("Doctor en Derecho Abogacía", "doctorado"): (_J + "abogacia/", None),
    ("Licenciatura en Relaciones Internacionales", "grado"): (_J + "licenciatura-en-relaciones-internacionales/", 4),
    ("Licenciatura en Diseño de Indumentaria", "grado"): (_D + "licenciatura-en-diseno-de-indumentaria/", 4),
    ("Licenciatura en Diseño Gráfico", "grado"): (_D + "licenciatura-en-diseno-grafico/", 4),
    ("Licenciatura en Diseño Industrial", "grado"): (_D + "licenciatura-en-diseno-industrial/", 4),
    ("Licenciatura en Enfermería", "grado"): (_S + "licenciatura-en-enfermeria/", 4),
    ("Licenciatura en Fisioterapia", "grado"): (_S + "licenciatura-en-fisioterapia/", 4),
    ("Licenciatura en Imagenología", "grado"): (_S + "licenciatura-en-imagenologia/", 4),
    ("Ingeniero Agrónomo", "grado"): (_A + "ingeniero-agronomo/", 5),
    ("Licenciatura en Gestión Agropecuaria", "grado"): (_A + "licenciatura-en-gestion-agropecuaria/", 4),
    ("Técnico en Ciencias Veterinarias", "tecnicatura"): (_A + "tecnico-en-ciencias-veterinarias/", 2),
    ("Licenciatura en Educación Física, Deporte y Recreación", "grado"):
        (_ED + "licenciatura-en-educacion-fisica-deportes-y-recreacion/", 4),
}
ORDEN = ["primer", "segundo", "tercer", "cuarto", "quinto", "sexto", "septimo", "octavo", "noveno", "decimo"]
# The health careers' pages, by year.
POR_ANIO = {"Licenciatura en Enfermería", "Licenciatura en Fisioterapia", "Licenciatura en Imagenología"}
_HUECO = re.compile(r"(?i)^opcionales?$|^(?:materias?|asignaturas?|unidad(?:es)?|cr[eé]ditos)?\s*(?:optativ|electiv)[ao]s?\b")


def _limpio(trozo: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", trozo)).split()).strip(" .;*")


def malla(pagina: str) -> dict[int, list[str]]:
    """{semester: its subjects}; {} when the semesters are not 1, 2, 3… or one has none."""
    semestres: dict[int, list[str]] = {}
    for titulo, cuerpo in re.findall(r"<h[2-6][^>]*>(.*?)</h[2-6]>(.*?)(?=<h[1-6]\b|</body)", pagina, re.S):
        m = re.fullmatch(r"(\w+) semestre", _limpio(titulo).lower().replace("é", "e").replace("novemo", "noveno"))
        if not m or m.group(1) not in ORDEN:
            continue
        numero = ORDEN.index(m.group(1)) + 1
        nombres = [n for n in map(_limpio, re.findall(r"<li\b[^>]*>(.*?)</li>", cuerpo, re.S)) if n]
        if numero in semestres or not nombres:
            return {}
        semestres[numero] = nombres
    return semestres if list(semestres) == list(range(1, len(semestres) + 1)) else {}


def malla_por_anio(pagina: str) -> dict[int, list[str]]:
    """{year: its subjects} from the tabs "Primer año"…, each one's lists up to the contact form or the questions."""
    anios: dict[int, list[str]] = {}
    for solapa, cuerpo in re.findall(r'<div id="tab-(\w+)-ano" role="tabpanel"(.*?)(?=<div id="tab-|</body)', pagina, re.S):
        solapa = {"primera": "primer"}.get(solapa, solapa)
        cuerpo = re.split(r"<h\d[^>]*>[^<]*(?:Cont[aá]ctenos|Preguntas frecuentes)|<form\b|<footer\b", cuerpo)[0]
        nombres = [n for n in map(_limpio, re.findall(r"<li\b[^>]*>(.*?)</li>", cuerpo, re.S)) if n]
        if solapa not in ORDEN or not nombres:
            return {}
        anios[ORDEN.index(solapa) + 1] = nombres
    return anios if list(anios) == list(range(1, len(anios) + 1)) else {}


def filas_de(programa: str, nivel: str, pagina: str, url: str, anios: float | None) -> list[list]:
    por_anio = programa in POR_ANIO
    grilla = malla_por_anio(pagina) if por_anio else malla(pagina)
    if len(grilla) < 3 or (anios and len(grilla) != round(anios * (1 if por_anio else 2))):
        return []
    vistas: set[str] = set()
    filas = []
    for parte, nombres in grilla.items():
        for nombre in nombres:
            if _HUECO.match(nombre) or nombre.lower() in vistas:
                continue
            vistas.add(nombre.lower())
            filas.append([PAIS, CODIGO, programa, nivel, parte if por_anio else (parte + 1) // 2,
                          "" if por_anio else f"semestre {parte}", nombre, url])
    return filas


def main(argv: list[str]) -> None:
    def leer(item):
        (programa, nivel), (ruta, anios) = item
        pagina = planes.descargar(SITIO + ruta).read_text(encoding="utf-8", errors="ignore")
        filas = filas_de(programa, nivel, pagina, SITIO + ruta, anios)
        return programa, filas, {s: len(n) for s, n in malla(pagina).items()}

    todas = []
    with ThreadPoolExecutor(3) as grupo:
        for programa, filas, cuenta in grupo.map(leer, FUENTES.items()):
            print(f"{programa:52} {len(filas):3} materias  {cuenta if not filas else ''}")
            todas += filas
    with open(argv[0], "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow(planes.COLUMNAS)
        escritor.writerows(todas)
    print(f"{len(todas)} filas")


if __name__ == "__main__":
    main(sys.argv[1:])
