"""Plans of the Universidad Técnica de Oruro, from its own sites (the faculties' and the central one).

    python -m rumbo_scraper.paises.mallas_uto SALIDA.tsv

Every source says how much each period adds up to, and a plan enters only if all its periods do: Ingeniería prints the weekly
hours of each semester, Técnica too, Arquitectura the hours of the compulsory subjects, Económicas and Salud the number of subjects a year.
Economía and Contaduría print a day and an evening plan: the day one is read. Slots ("ELECTIVA 1") and Arquitectura's optional
subjects, which belong to its intermediate careers, are not subjects of the plan. Civil, Eléctrica, Electrónica, Química,
Sistemas and Informática have a plan per mention: only the subjects all of them have in the same semester are loaded, as the
user decided on 2026-12-27, so those six plans are incomplete on purpose.
"""
from __future__ import annotations

import csv
import html
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar

CODIGO = "universidad-tecnica-de-oruro"
FNI = "https://www.fni.uto.edu.bo/images/documentos/"
FCEFA = "https://fcefa.edu.bo/wp-content/uploads/2026/11/"
FUENTES = {
    "Ingeniería de Alimentos": FNI + "IngenieriaAlimentos2014.pdf",
    "Ingeniería de Materiales": FNI + "IngenieriaMetalurgia2011materiales.pdf",
    "Ingeniería de Minas": FNI + "IngenieriaMinas2011.pdf",
    "Ingeniería Electromecánica": FNI + "IngenieriaMecanica2012electromec.pdf",
    "Ingeniería Geológica": FNI + "IngenieriaGeologia2011.pdf",
    "Ingeniería Industrial": FNI + "IngenieriaIndustrial2011.pdf",
    "Ingeniería Mecánica": FNI + "IngenieriaMecanica2012mecanica.pdf",
    "Ingeniería Metalúrgica": FNI + "IngenieriaMetalurgia2011metalurgia.pdf",
    "Arquitectura": "https://www.fau.uto.edu.bo/wp-content/uploads/2026/11/PlanDeEstudios2004.pdf",
    "Contaduría Pública": FCEFA + "Plan_de_Estudios_Contaduria_UTO.pdf",
    "Economía": FCEFA + "plan-estudios-economia.pdf",
    "Ingeniería Comercial": FCEFA + "Plan_Estudios_Ing_Com.pdf",
    "Enfermería": "https://www.fcs.edu.bo/carreras/enfermeria",
    "Medicina": "https://www.fcs.edu.bo/carreras/medicina",
}
FT = "https://www.ft.uto.edu.bo/?page_id="
TECNICAS = {
    "Construcciones Civiles": FT + "175",
    "Electricidad Industrial": FT + "159",
    "Mantenimiento Equipo Pesado": FT + "189",
    "Mecánica Automotriz": FT + "183",
    "Mecánica Industrial": FT + "170",
    "Química Industrial": FT + "181",
}
CENTRAL = "https://www.uto.edu.bo/wp-content/uploads/2025/"
POR_CODIGO = {
    "Antropología": CENTRAL + "11/p_antro.pdf",
    "Ciencias de la Comunicación Social": CENTRAL + "11/p_com.pdf",
    "Derecho": CENTRAL + "11/p_der.pdf",
}
VETERINARIA = CENTRAL + "10/p_veterinaria.pdf"
AGRONOMICA = CENTRAL + "10/p_agronomica.pdf"
# The registry has two of its four mentions as careers of their own; "Ingeniería Agronómica" gets what the four share.
AGRONOMICAS = {"Ingeniería Agronómica": None, "Ingeniería Agronómica Fitotecnica": "FITOTECNIA",
               "Ing. Agronómica en Desarrollo Rural": "DESARROLLO"}
MENCIONES = {
    "Ingeniería Civil": ("IngenieriaCivil2011estructuras", "IngenieriaCivil2011hidraulica", "IngenieriaCivil2011sanit_amb",
                         "IngenieriaCivil2011vias"),
    "Ingeniería Eléctrica": ("IngenieriaElectrica2011potencia", "IngenieriaElectrica2011industriales"),
    "Ingeniería Electrónica": ("IngenieriaElectrica2011e_automatica", "IngenieriaElectrica2011e_telecom"),
    "Ingeniería Informática": ("IngenieriaSisInf2011des_sw", "IngenieriaSisInf2011telematica"),
    "Ingeniería Química": ("IngenieriaQuimica2011alimentos", "IngenieriaQuimica2011mambiente", "IngenieriaQuimica2011petr_gas"),
    "Ingeniería de Sistemas": ("IngenieriaSisInf2011dir_gestion", "IngenieriaSisInf2011gestion_inf", "IngenieriaSisInf2011mod_op_rp"),
}
_ANIOS = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5}
_CODIGO = r"\b[A-Z]{3,4} ?\d{3}[A-Z]?\b"
_HUECO = re.compile(r"(?i)^(asignatura )?electiva\b")
Plan = dict[int, list[str]]


def por_semestre(filas: list[list]) -> Plan:
    """Ingeniería: rows [semester, code, name, T, P, L, total, prerequisite], and one with the semester's hours."""
    plan: Plan = {}
    horas: dict[int, int] = {}
    dichas: dict[int, int] = {}
    semestre = 0
    for fila in filas:
        x = [" ".join((c or "").split()) for c in fila]
        if len(x) > 8:  # a table read with empty columns in between
            x = [c for c in x if c]
        if len(x) >= 7 and re.fullmatch(r"\d{1,2}", x[0]) and re.fullmatch(r"\d+", x[6]):
            semestre = int(x[0])
            horas[semestre] = horas.get(semestre, 0) + int(x[6])
            plan.setdefault(semestre, []).append(x[2] or x[1])  # an elective may have its name where the code goes
        elif semestre and "TOTAL HORAS" in " ".join(x):
            dichas[semestre] = int([c for c in x if c.isdigit()][-1])
    return plan if horas == dichas and list(plan) == list(range(1, len(plan) + 1)) and len(plan) >= 8 else {}


def comunes(planes_: list[Plan]) -> Plan:
    """The subjects every mention has in the same semester; {} if one of the plans could not be read."""
    if not planes_ or not all(planes_):
        return {}
    return {n: [m for m in ms if all(m in p.get(n, []) for p in planes_[1:])] for n, ms in planes_[0].items()}


def por_anio(texto: str) -> Plan:
    """Económicas: "Primer año", then "A10104  Contabilidad I   5  Anual"; the year says its subjects before or after them."""
    plan: Plan = {}
    dichas: dict[int, int] = {}
    anio = 0
    for linea in re.split(r"(?i)turno vespertino", texto)[0].splitlines():
        if m := re.match(r"\s*(\w+) año\b", linea, re.I):
            anio = _ANIOS.get(m[1].lower(), 0)
        if anio and (m := re.search(r"(\d+) (?:asignaturas|materias)\b", linea)):
            dichas[anio] = int(m[1])
        if anio and (m := re.match(r"\s*[A-Z]\d{5}\s+(.+?)\s+(?:\d+|\*|—)(?:\s+(?:Anual|Semestral|Modalidad|Según).*)?\s*$", linea)):
            plan.setdefault(anio, []).append(m[1])
    return plan if len(plan) == 5 and {a: len(m) for a, m in plan.items()} == dichas else {}


def arquitectura(texto: str) -> Plan:
    """Compulsory subjects are numbered 1, 2, 3...; their weekly hours times the weeks of the year are the total it prints."""
    plan: Plan = {}
    numeros, horas, anio = [], 0, 0
    for linea in texto.splitlines():
        if m := re.match(r"\s*(\w+) AÑO\s*$", linea):
            anio = _ANIOS.get(m[1].lower(), 0)
        elif anio and (m := re.match(r"\s*(\d+)\s+[A-Z]\w{5}\s+(.+?)\s+(\d+)\s+(?:DISEÑO|SOCIALES|TECNOLOG[IÍ]A)\s*$", linea)):
            numeros.append(int(m[1]))
            horas += int(m[3])
            plan.setdefault(anio, []).append(m[2])
    semanas = re.search(r"SEMANAS POR AÑO\s+(\d+)", texto)
    total = re.search(r"MATERIAS OBLIGATORIAS\s+(\d+)", texto)
    bien = semanas and total and horas * int(semanas[1]) == int(total[1]) and numeros == list(range(1, len(numeros) + 1))
    return plan if bien and len(plan) == 5 else {}


def salud(pagina: str) -> Plan:
    """Salud: a table per year, in order, each after its "7 materias"; the last one is the internship."""
    pagina = re.sub(r"<(script|style).*?</\1>", " ", pagina, flags=re.S)
    plan: Plan = {}
    antes = 0
    for anio, tabla in enumerate(re.finditer(r"<table.*?</table>", pagina, re.S), 1):
        dichas = re.findall(r"(\d+) materias", _texto(pagina[antes:tabla.start()]))
        filas = [[_texto(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", f, re.S)] for f in re.findall(r"<tr.*?</tr>", tabla[0], re.S)]
        columna = filas[0].index("MATERIA") if filas and "MATERIA" in filas[0] else None
        if columna is None or not dichas:
            return {}
        plan[anio] = [f[columna] for f in filas[1:] if len(f) > columna and f[columna - 1]]
        if len(plan[anio]) != int(dichas[-1]):
            return {}
        antes = tabla.end()
    return plan if len(plan) >= 5 else {}


def por_codigo(filas: list[list], texto: str) -> Plan:
    """Derecho and Ciencias Sociales print no totals: a heading row starts each of the five years, and every code of the text
    has to be in the tables."""
    plan: Plan = {}
    codigos = []
    for fila in filas:
        x = [" ".join((c or "").split()) for c in fila if (c or "").strip()]
        if "SIGLA" in (c.upper() for c in x):
            plan[len(plan) + 1] = []
        elif plan and len(x) > 1 and re.fullmatch(_CODIGO, x[0]):
            codigos.append(x[0].replace(" ", ""))
            plan[len(plan)].append(re.sub(r"(?<=[A-ZÑ])- (?=[A-ZÑ])", "", x[1]).rstrip("*"))
    lineas = texto.splitlines()
    escritos = [c.replace(" ", "") for c in re.findall(_CODIGO, texto)]
    anios = dict(zip(codigos, [n for n, ms in plan.items() for _ in ms]))
    for i, linea in enumerate(lineas):  # a row at the page break may be out of the tables: it is read if it is whole in its line
        m = re.match(rf"({_CODIGO}) (\D+?) \d[\d ]*$", linea)
        if m and i and (codigo := m[1].replace(" ", "")) not in anios and (previo := re.match(_CODIGO, lineas[i - 1])):
            anio = anios.get(previo[0].replace(" ", ""))
            if anio:
                anios[codigo] = anio
                codigos.append(codigo)
                plan[anio].append(m[2])
    return plan if len(plan) == 5 and all(plan.values()) and sorted(codigos) == sorted(escritos) else {}


def bloques(filas: list[list]) -> list[list[str]]:
    """Ciencias Agrarias: the subjects of each table that ends in its hours; [] if one does not add up. Tables whose hours are
    missing are taken only if the whole career's, which it also prints, do add up."""
    hechos: list[list[str]] = []
    actual: list[tuple[str, int]] = []
    suma = 0
    practicas = sin_total = confirmado = False
    for fila in filas:
        linea = " ".join(" ".join((c or "").split()) for c in fila if (c or "").strip())
        numeros = [int(n) for n in re.findall(r"\d+", linea)]
        if actual and linea.startswith(("Asignaturas", "Prácticas Laborales")):
            sin_total = True
            suma += sum(h for _, h in actual)
            hechos.append([n for n, _ in actual])
            actual = []
        if m := re.match(r"\d (?:[A-Z]{4} ?\d{3,4}(?: \d)?|SEMI[A-Z]+) (\D+?) (\d[\d ]*?)(?: (?:[A-Z]|100%).*)?$", linea):
            actual.append((re.sub(r"^([A-Z]) (?=[A-ZÁÉÍÓÚÑ]{3})", r"\1", m[1]), int(m[2].split()[-1])))
        elif linea.startswith("Prácticas Laborales"):
            practicas = True
        elif re.match(r"TOTAL HORAS ?/ ?SEMANA", linea):
            if practicas:
                practicas = False
                continue
            if not actual or sum(h for _, h in actual) != numeros[-1]:
                return []
            suma += numeros[-1]
            hechos.append([n for n, _ in actual])
            actual = []
        elif len(numeros) >= 5 and re.fullmatch(r"[\d ]+", linea):
            confirmado = numeros[-1] == suma
    return [] if actual or sin_total and not confirmado else hechos


def agronomica(filas: list[list], texto: str, mencion: str | None) -> Plan:
    """Six semesters and part of the seventh for all; then, for each mention, the rest of the seventh, the eighth and the ninth."""
    hechos = bloques(filas)
    nombres = re.findall(r"Mención:? ([A-ZÍ ]+?)\s*$", texto, re.M)
    if len(nombres) != 4 or len(hechos) != 7 + 3 * 4 or sum(map(len, hechos[:7])) != 40:
        return {}
    comun: Plan = {n: list(b) for n, b in enumerate(hechos[:7], 1)}
    ramas = {n: {7 + j: hechos[7 + 3 * i + j] for j in range(3)} for i, n in enumerate(nombres)}
    propias = comunes(list(ramas.values())) if mencion is None else ramas.get(mencion)
    if not propias:
        return {}
    return {n: comun.get(n, []) + propias.get(n, []) for n in range(1, 10)}


def tecnica(pagina: str) -> Plan:
    """Técnica: a table per semester; the last number of its nameless rows is the hours of the semester."""
    plan: Plan = {}
    for tabla in re.findall(r"<table.*?</table>", re.sub(r"<(script|style).*?</\1>", " ", pagina, flags=re.S), re.S):
        filas = [[_texto(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", f, re.S)] for f in re.findall(r"<tr.*?</tr>", tabla, re.S)]
        materias = [f for f in filas[1:] if f[0] and f[1]]
        totales = [c for f in filas[1:] if not f[0] and not f[1] for c in f if c.isdigit()]
        if not totales:  # the electives
            continue
        con_total = "TOT" in filas[0]
        horas = sum(int(f[4]) if con_total else int(f[2] or 0) + int(f[3] or 0) for f in materias)
        if horas != int(totales[-1]):
            return {}
        plan[len(plan) + 1] = [f[1] for f in materias]
    return plan if len(plan) == 6 else {}


def _texto(trozo: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", trozo)).split())


def _leer(tarea: tuple[str, str]) -> tuple[str, str, Plan]:
    programa, url = tarea
    documento = _bajar(url)
    if documento is None:
        return programa, url, {}
    if "fcs.edu.bo" in url or url.startswith(FT):
        return programa, url, (tecnica if url.startswith(FT) else salud)(documento.read_text(encoding="utf-8", errors="ignore"))
    with pdfplumber.open(documento) as pdf:
        if url.startswith((FNI, CENTRAL)):
            filas = [f for p in pdf.pages for t in p.extract_tables() for f in t]
            if url.startswith(FNI):
                return programa, url, por_semestre(filas)
            if url == VETERINARIA:
                semestres = bloques(filas)
                return programa, url, dict(enumerate(semestres, 1)) if len(semestres) == 9 else {}
            texto = "\n".join(p.extract_text() or "" for p in pdf.pages)
            if url == AGRONOMICA:
                return programa, url, agronomica(filas, texto, AGRONOMICAS[programa])
            return programa, url, por_codigo(filas, texto)
        texto = "\n".join(p.extract_text(layout=True) or "" for p in pdf.pages)
    return programa, url, (arquitectura if programa == "Arquitectura" else por_anio)(texto)


def escribir(destino: Path) -> None:
    filas = []
    tareas = [*FUENTES.items(), *TECNICAS.items(), *POR_CODIGO.items(), ("Medicina Veterinaria y Zootecnia", VETERINARIA),
              *((p, AGRONOMICA) for p in AGRONOMICAS), *((p, f"{FNI}{d}.pdf") for p, ds in MENCIONES.items() for d in ds)]
    with ProcessPoolExecutor(4) as procesos:
        leidos = list(procesos.map(_leer, tareas))
    uno = [x for x in leidos if x[0] not in MENCIONES]
    varios = [(p, f"{FNI}{ds[0]}.pdf", comunes([x[2] for x in leidos if x[0] == p])) for p, ds in MENCIONES.items()]
    for programa, url, plan in uno + varios:
        semestral = url.startswith((FNI, FT, CENTRAL + "10/"))
        materias = [(n, m) for n, ms in sorted(plan.items()) for m in ms if not _HUECO.match(m)]
        print(f"{programa:28} {len(plan):2} {'semestres' if semestral else 'años'} {len(materias):3} materias{'' if plan else '  -> afuera'}")
        filas += [["BOL", CODIGO, programa, "tecnicatura" if programa in TECNICAS else "grado", (n + 1) // 2 if semestral else n, f"semestre {n}" if semestral else "", m, url]
                  for n, m in materias]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas en {destino.name}")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
