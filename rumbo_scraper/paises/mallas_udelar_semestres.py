"""Plans of studies of two faculties of the Universidad de la República (Uruguay) whose pages have the grid as a table by
semester: Ciencias Económicas y de Administración, and Información y Comunicación.

    python -m rumbo_scraper.paises.mallas_udelar_semestres SALIDA.tsv

A row names the semester ("PRIMER SEMESTRE"), the ones below are its subjects, and a row "Opcionales" opens the ones a
student may choose among, which are not part of the plan everyone takes and are left out until the next "Obligatorias"
or semester. A plan enters only with its semesters in order from the first and as many as expected; one may have nothing
compulsory only if it does list what to choose. A second grid in the same page (another way in) is not read, except in
Comunicación, whose last two semesters go on in tables of their own. The two halves in which "Cálculo I" may be taken are not subjects
besides it. Where the page adds up the credits of the compulsory ones (Contador Público) the sum has to match.
"""
from __future__ import annotations

import csv
import html
import re
import sys

from rumbo_scraper.paises import planes

PAIS, CODIGO = "URY", "universidad-de-la-republica"
FCEA, FIC = "https://fcea.udelar.edu.uy/", "https://mallas-curriculares.fic.edu.uy/index.php/"
# (programme, level) in the base: (its page, the column of the name, its semesters)
FUENTES: dict[tuple[str, str], tuple[str, int, int]] = {
    ("Contador Público", "grado"): (FCEA + "ensenanza/las-carreras-de-fcea/7538-contador-publico-2024.html", 1, 8),
    ("Licenciatura en Administración", "grado"): (FCEA + "depto-adm-ensenanza/lic-adm-ciencias-adm.html", 1, 8),
    ("Licenciatura en Economía", "grado"): (FCEA + "ensenanza-dpto-economia/licenciatura-en-economia.html", 1, 8),
    ("Licenciatura en Estadística", "grado"): (FCEA + "depto-met-cuant-ensenanza/licenciatura-en-estadistica.html", 1, 8),
    ("Técnico en Administración", "tecnicatura"): (FCEA + "depto-adm-ensenanza/tecnicatura-admin-ciencias-adm.html", 1, 5),
    ("Tecnólogo en Gestión Universitaria", "tecnicatura"):
        (FCEA + "ensenanza/las-carreras-de-fcea/243-tecnico-en-gestion-universitaria.html", 1, 5),
    ("Archivología", "grado"): (FIC + "licenciatura-en-archivologia/", 0, 8),
    ("Bibliotecología", "grado"): (FIC + "licenciatura-en-bibliotecologia/", 0, 8),
    ("Licenciatura en Comunicación", "grado"): (FIC + "licenciatura-en-comunicacion/", 1, 8),
}
ORDEN = ["primer", "segundo", "tercer", "cuarto", "quinto", "sexto", "septimo", "octavo"]
# cells of Estadística that offer the same subject under several names or add a note: the first name
NOMBRES = {"Cálculo I Cálculo I/Est": "Cálculo I", "Computación I": "Computación I",
           "Econometría I Ver Resol del C. de Facultad 5/6/2023": "Econometría I"}
_NOTA = re.compile(r"(?i)\s*\((?:\*+|\d{4}|doble dictado|se (?:ofrece|puede|dicta)[^)]*|no se dicta[^)]*)\)|\*+$")
_FIN = re.compile(r"(?i)^(?:suma cr[eé]ditos|m[ií]nimos por [aá]reas?|semestre$|cr[eé]ditos totales)")


def celdas(pagina: str) -> list[list[str]]:
    pagina = re.sub(r"<!--.*?-->|<(script|style)\b.*?</\1>", " ", pagina, flags=re.S)
    pagina = re.sub(r"</?(?:span|strong|em|b|i|a|font|u)\b[^>]*>", "", pagina)
    return [[" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in re.findall(r"<t[dh]\b.*?</t[dh]>", f, re.S)]
            for f in re.findall(r"<tr\b.*?</tr>", pagina, re.S)]


def malla(filas: list[list[str]], columna: int, sigue: bool = False) -> tuple[dict[int, list[str]], str]:
    """({semester: its compulsory subjects}, "") or ({}, why not)."""
    semestres: dict[int, list[str]] = {}
    actual, elegible, creditos, cierre = None, False, 0, None
    con_opcionales: set[int] = set()
    for fila in filas:
        textos = [c for c in fila if c]
        titulo = next((m for c in textos if (m := re.fullmatch(r"(?i)(\w+) semestre", c.replace("é", "e").replace("É", "E")))), None)
        if titulo and titulo.group(1).lower() in ORDEN:
            numero = ORDEN.index(titulo.group(1).lower()) + 1
            if numero in semestres:
                if not sigue:
                    break
            elif numero != len(semestres) + 1:
                return {}, f"semestre {numero} fuera de orden"
            semestres.setdefault(numero, [])
            actual, elegible = numero, False
            continue
        if not textos or actual is None:
            continue
        if any(_FIN.match(c) for c in textos):
            cierre = textos
            actual = None
        elif any(re.match(r"(?i)opcionales|asignaturas (?:sugeridas )?de libre", c) for c in textos):
            elegible = True
            con_opcionales.add(actual)
        elif any(re.match(r"(?i)obligatorias$", c) for c in textos):
            elegible = False
        elif not elegible and len(fila) > columna + 1:
            nombre = _NOTA.sub("", _NOTA.sub("", fila[columna])).replace("_", " ").strip()
            nombre = NOMBRES.get(nombre.split(" (")[0], nombre)
            if not nombre or re.search(r"(?i)c[aá]lculo I/[AB]\b|^ciclo |^unidad curricular electiva$", nombre):
                continue
            semestres[actual].append(nombre)
            creditos += sum(int(c) for c in fila[columna + 1:] if re.fullmatch(r"\d{1,2}", c))
    if cierre and re.match(r"(?i)suma cr", cierre[0]):
        totales = [int(f[-1]) for f in filas if len(f) > 8 and all(re.fullmatch(r"\d*", c) for c in f) and f[-1]]
        if creditos not in totales:
            return {}, f"las obligatorias suman {creditos} y la página dice {totales}"
    if vacios := [s for s, ns in semestres.items() if not ns and s not in con_opcionales]:
        return {}, f"semestres sin materias: {vacios}"
    return semestres, ""


def filas_de(programa: str, nivel: str, pagina: str, columna: int, cuantos: int, url: str) -> tuple[list[list], str]:
    semestres, motivo = malla(celdas(pagina), columna, programa == "Licenciatura en Comunicación")
    if not motivo and len(semestres) != cuantos:
        motivo = f"{len(semestres)} semestres, se esperaban {cuantos}"
    if motivo:
        return [], motivo
    vistas: set[str] = set()
    return [[PAIS, CODIGO, programa, nivel, (s + 1) // 2, f"semestre {s}", n, url] for s, ns in semestres.items() for n in ns
            if not (n.lower() in vistas or vistas.add(n.lower()))], ""


def main(argv: list[str]) -> None:
    todas = []
    for (programa, nivel), (url, columna, cuantos) in FUENTES.items():
        filas, motivo = filas_de(programa, nivel, planes.descargar(url).read_text("utf-8", "ignore"), columna, cuantos, url)
        print(f"{programa:38} {len(filas):3} {motivo}")
        todas += filas
    with open(argv[0], "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow(planes.COLUMNAS)
        escritor.writerows(todas)
    print(f"{len(todas)} filas")


if __name__ == "__main__":
    main(sys.argv[1:])
