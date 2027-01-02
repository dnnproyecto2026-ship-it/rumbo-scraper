"""Plans of studies of Universidad de Valparaíso (Chile, SIES 72), from the semester lists on each career's page.

    python -m rumbo_scraper.paises.mallas_uv SALIDA.tsv

writes the rows `planes cargar` reads. A page of admision.uv.cl/carreras/<career> prints a heading per semester and a list
of its subjects. Where the career parts into menciones, their semesters are printed again one after the other: only what
all of them share is taken. Subjects marked as a choice ("take three of those with an asterisk") are left out, and so are
the lists of workshops to choose from. A page is taken only if its semesters run 1..N without an empty one.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_pdf_peru import _bajar
from rumbo_scraper.paises.mallas_web import _limpio
from rumbo_scraper.verificacion import plano

SITIO = "https://admision.uv.cl"
CODIGO = "72"
# The page's career -> the programme as the registry names it, where the address does not say it.
CARRERAS = {
    "ingenieria-civil-informatica": "INGENIERIA CIVIL EN INFORMATICA",
    "ingenieria-plan-comun": "INGENIERIA - PLAN COMUN",
    "licenciatura-en-ciencias": "LICENCIATURA EN CIENCIAS MENCION EN BIOLOGIA O EN QUIMICA",
    "licenciatura-en-fisica": "LICENCIATURA EN FISICA CON MENCION ASTRONOMIA O MENCION CIENCIAS ATMOSFERICAS O MENCION COMPUTACION CIENTIFICA",
}
# Two plans under one page: the registry's programme (five years, "profesor") is the teaching one.
PLAN = {
    "pedagogia-en-historia-y-ciencias-sociales": "Plan Pedagogía en Historia y Ciencias Sociales",
    "pedagogia-en-matematicas-o-licenciatura-en-matematicas": "Plan Pedagogía en Matemáticas",
}
FUERA = {"medicina-veterinaria"}  # not in the registry's list
A_ELEGIR = {"psicologia"}  # its asterisk means "choose"; in the other page that has one it is a footnote
# career -> names the page misprints or parts between two items, as the career's own PDF prints them whole (the PDF is their source)
DEL_PDF = {
    "diseno": {"LABORATORIO": "", "BIDIMENSIONAL": "LABORATORIO BIDIMENSIONAL"},
    "ingenieria-en-estadistica-y-ciencia-de-datos": {
        "MODELOS LINEALES Y DISEÑO DE XPERIMENTOS": "MODELOS LINEALES Y DISEÑO DE EXPERIMENTOS"},
    "ingenieria-en-informatica": {"PRÁTICA PROFESIONAL": "PRÁCTICA PROFESIONAL"},
    "kinesiologia": {"TELLER DE GESTIÓN I": "TALLER DE GESTIÓN I"},
    "medicina": {"INTEGRADO SISTEMAS ENFERMEDADES OTORRI-NOLARINGOLÓGICAS": "INTEGRADO SISTEMAS ENFERMEDADES OTORRINOLARINGOLÓGICAS"},
    "obstetricia-y-puericultura": {
        "AUTERREGULACIÓN": "AUTORREGULACIÓN", "INVESTIGACIÓN": "",
        "BIOESTADÍSTICA PARA EL DISEÑO DE": "BIOESTADÍSTICA PARA EL DISEÑO DE INVESTIGACIÓN"},
    "ingenieria-civil-biomedica": {"MÉTODOS NÚMÉRICOS Y OPTIMIZACIÓN": "MÉTODOS NUMÉRICOS Y OPTIMIZACIÓN"},
    "pedagogia-en-historia-y-ciencias-sociales": {
        "TEORÍA DE LA HISTORIA GEOGRAFÍA DE LA POBLACIÓN Y DE LOS": "TEORÍA DE LA HISTORIA",
        "ASENTAMIENTOS HUMANOS": "GEOGRAFÍA DE LA POBLACIÓN Y DE LOS ASENTAMIENTOS HUMANOS"},
}
SIGLAS = {"tipe": "TIPE", "uv": "UV", "tic": "TIC", "ifrs": "IFRS", "sp": "SP", "nic": "NIC", "chile": "Chile", "valparaíso": "Valparaíso",
          "asia": "Asia", "áfrica": "África", "gpu": "GPU", "unix": "UNIX",
          "esg": "ESG", "fx": "FX", "gtc": "GTC", "icm": "ICM", "pta": "PTA", "obe": "OBE"}
_MARCA = re.compile(r'(<h3 class="el-title[^>]*>.*?</h3>|<div class="el-meta[^>]*>.*?</div>|<h[2-4][^>]*>.*?</h[2-4]>)', re.S)


def nombre(texto: str) -> str:
    texto = re.sub(r" / - .*", "", texto).rstrip("* ")  # "Taller integrado 7 / - Obra y materialidad - ...": its topics to choose
    if texto == texto.upper():
        texto = con_acentos(texto)
        texto = re.sub(r"[^\W\d_]+", lambda m: SIGLAS.get(m[0].lower(), m[0]), texto)
        texto = texto.replace("stados unidos", "stados Unidos").replace("estados Unidos", "Estados Unidos").replace("E.f.g.", "E.F.G.")
    return texto


def bloques(pagina: str, carrera: str) -> list[tuple[str, int, str, list[str]]]:
    """(track, year, heading, subjects) in the order of the page; the track is "" before the first one."""
    pagina = re.sub(r"<(script|style)\b.*?</\1>", " ", pagina, flags=re.S | re.I)
    trozos = _MARCA.split(pagina)
    salida, rama, anio, activo = [], "", 0, False
    for marca, cuerpo in zip(trozos[1::2], trozos[2::2]):
        titulo = _limpio(marca)
        if titulo == "Plan de estudios":
            activo = True
        elif titulo.startswith(("Posgrado y post", "Programa de continuidad")):
            break
        elif activo and re.match(r"(Plan )?(Mención|Pedagogía|Licenciatura|Producción)\b", titulo):
            rama = titulo
        elif m := re.fullmatch(r"Año (\d)", titulo):
            anio = int(m[1])
        elif activo and re.match(r"Semestre \d+$|Asignaturas ", titulo):
            lista = re.search(r"<ul[^>]*>(.*?)</ul>", cuerpo, re.S)  # the first: the ones after it belong to a mención
            materias = [_limpio(x) for x in re.findall(r"<li[^>]*>(.*?)</li>", lista[1], re.S)] if lista else []
            if carrera in A_ELEGIR:
                materias = [m for m in materias if not m.endswith("*")]
            salida.append((rama, anio, titulo, [m for m in materias if m]))
    return salida


def malla(pagina: str, carrera: str) -> list[tuple[int, str, str, bool]]:
    """(year, period, subject, whether the PDF is its source)."""
    leidos = bloques(pagina, carrera)
    ramas = list(dict.fromkeys(r for r, *_ in leidos if r))
    if carrera in PLAN:
        leidos = [b for b in leidos if b[0] in ("", PLAN[carrera])]
        ramas = []
    semestres = sorted({int(t.split()[1]) for _, _, t, _ in leidos if t.startswith("Semestre")})
    if (semestres and semestres != list(range(1, len(semestres) + 1))) or not leidos or any(not ms for *_, ms in leidos):
        return []
    de_rama = {r: {plano(m) for b in leidos if b[0] == r for m in b[3]} for r in ramas}
    corregidas = DEL_PDF.get(carrera, {})
    filas: list[tuple[int, str, str, bool]] = []
    vistas: set[str] = set()
    for rama, anio, titulo, materias in leidos:
        n = int(titulo.split()[1]) if titulo.startswith("Semestre") else 0
        periodo = f"semestre {n}" if n else {"Asignaturas anuales": "anual", "Asignaturas semestrales": "semestral"}.get(titulo, "")
        for materia in materias:
            if rama and not all(plano(materia) in de_rama[r] for r in ramas):
                continue
            propio = nombre(corregidas.get(materia, materia))
            if propio and plano(propio) not in vistas:
                vistas.add(plano(propio))
                filas.append(((n + 1) // 2 if n else anio, periodo, propio, materia in corregidas))
    return filas


def escribir(destino: Path) -> None:
    indice = _bajar(f"{SITIO}/")
    carreras = sorted(set(re.findall(r'href="/carreras/([a-z0-9-]+)"', indice.read_text(errors="ignore")))) if indice else []
    base = {tuple(l.split("\t")[:2]) for l in planes._psql(
        f"select programa, nivel from paises_programas where pais = 'CHL' and codigo_institucion = '{CODIGO}' "
        "and nivel in ('grado', 'pregrado');").splitlines()}
    por_clave = {plano(p): (p, n) for p, n in base}
    filas = []
    for carrera in carreras:
        if carrera in FUERA:
            continue
        programa = por_clave.get(plano(CARRERAS.get(carrera, carrera.replace("-", " "))))
        if not programa:
            print(f"{carrera[:60]:60} no está en la base")
            continue
        url = f"{SITIO}/carreras/{carrera}"
        pagina = _bajar(url)
        texto = pagina.read_text(errors="ignore") if pagina else ""
        materias = malla(texto, carrera)
        pdf = re.search(r'href="(/images/planes/[^"]+\.pdf)"', texto)
        print(f"{programa[0][:60]:60} {len(materias):3} mat")
        filas += [["CHL", CODIGO, *programa, anio, periodo, materia, SITIO + pdf[1] if del_pdf else url]
                  for anio, periodo, materia, del_pdf in materias]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
