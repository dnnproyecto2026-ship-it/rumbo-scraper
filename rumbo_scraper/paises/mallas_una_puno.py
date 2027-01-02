"""Plans of studies of Universidad Nacional del Altiplano (Puno, Peru, SUNEDU 12).

The university's transparency page (transparencia.unap.edu.pe/web/planes-de-estudio) links one PDF per undergraduate
programme: the "Estructura del plan de estudios" of its curriculum, a table with the cycle (I, II... in roman numerals), the
area, the course's code (EG101, ADM201, "EG 101", or "HUM" over "203" in two rows), its name, hours, credits and
prerequisite, closed per cycle by SUB TOTAL. The tables come from pdfplumber; the name is the first cell with letters after
the code. A clinical course that lists its rotations under the name ("Clínica Médica II − Cardiología − ...") keeps only its
name. Electives keep their name without the "(E)" mark.

    python -m rumbo_scraper.paises.mallas_una_puno SALIDA.tsv

writes the rows `planes cargar` reads. A plan is taken only when its cycles run from I without a gap and its last cycle
matches the programme's duration in the base (two cycles a year): otherwise half a plan, or another plan, would look like it.
"""
from __future__ import annotations

import csv
import re
import subprocess
import sys
from pathlib import Path

import pdfplumber

from rumbo_scraper.paises import planes

PAIS, CODIGO = "PER", "12"
LISTA = "https://transparencia.unap.edu.pe/web/planes-de-estudio"
BASE = "https://transparencia.unap.edu.pe/web/wp-content/uploads/2023/12/"
# file on the page -> programme as the base names it
PLANES = {
    "3.-PROGRAMA-DE-ESTUDIOS-ARQUITECTURA.pdf": "Arquitectura y Urbanismo",
    "4.-PROGRAMA-ACADEMICO-ARTES-PLASTICAS.pdf": "Arte: Artes Plásticas",
    "ESCUELA-PROFESIONAL-DE-ADMINSITRACION.pdf": "Administración",
    "Estructura-del-plan-de-estudios-de-Ingenieria-Civil.pdf": "Ingeniería Civil",
    "PLAN-DE-ESTUDIOS-DE-SECUNDARIA-CIENCIA-S-SOCIAL-E-S.pdf":
        "Educación Secundaria de la Especialidad de Ciencias Sociales",
    "PLAN-DE-ESTUDIOS-INGENIERIA-DE-SISTEMAS.pdf": "Ingeniería de Sistemas",
    "PLAN-DE-ESTUDIOS-INGENIERIA-ECONOMICA.pdf": "Ingeniería Económica",
    "PLAN-DE-ESTUDIOS-INGENIERIA-ELECTRONICA.pdf": "Ingeniería Electrónica",
    "PLAN-DE-ESTUDIOS-INGENIERIA-ESTADISTICA.pdf": "Ingeniería Estadística e Informática",
    "PLAN-DE-ESTUDIOS-INGENIERIA-GEOLOGICA.pdf": "Ingeniería Geológica",
    "PLAN-DE-ESTUDIOS-INGENIERIA-METALURGICA.pdf": "Ingeniería Metalúrgica",
    "PLAN-DE-ESTUDIOS-INGENIERIA-QUIMICA.pdf": "Ingeniería Química",
    "PLAN-DE-ESTUDIOS-INGENIERIA-TOPOGRAFICA.pdf": "Ingeniería Topográfica y Agrimensura",
    "PLAN-DE-ESTUDIOS-MECANICA-ELECTRICA.pdf": "Ingeniería Mecánica Eléctrica",
    "PLAN-DE-ESTUDIOS-MEDICINA-HUMANA.pdf": "Medicina Humana",
    "PLAN-DE-ESTUDIOS-NUTRICION-HUMANA.pdf": "Nutrición Humana",
    "PLAN-DE-ESTUDIOS-ODONTOLOGIA.pdf": "Odontología",
    "PLAN-DE-ESTUDIOS-SOCIOLOGIA.pdf": "Sociología",
    "PLAN-DE-ESTUDIOS-TRABAJO-SOCIAL.pdf": "Trabajo Social",
    "PLAN-DE-ESTUDIOS-TURISMO.pdf": "Turismo",
    "PROGRAMA-ACADEMICO-AGRONOMICA.pdf": "Ingeniería Agronómica",
    "PROGRAMA-ACADEMICO-BIOLOGIA-PESQUERIA.pdf": "Biología: Pesquería",
    "PROGRAMA-ACADEMICO-DE-ARTE-DANZA.pdf": "Arte: Danza",
    "PROGRAMA-ACADEMICO-DE-ARTE-MUSICA.pdf": "Arte: Música",
    "PROGRAMA-ACADEMICO-DE-CIENCIAS-CONTABLES.pdf": "Ciencias Contables",
    "PROGRAMA-ACADEMICO-DE-EDUCACION-PRIMARIA.pdf": "Educación Primaria",
    "PROGRAMA-ACADEMICO-INGENERIA-AGRICOLA.pdf": "Ingeniería Agrícola",
    "PROGRAMA-DE-ESTUDIOS-ANTROLOGIA.pdf": "Antropología",
    "SECUNDARIA-CIENCIA-Y-TECNOLOGIA.pdf": "Educación Secundaria de la Especialidad de Ciencia, Tecnología y Ambiente",
    "SECUNDARIA-COMPUTACION.pdf":
        "Educación Secundaria de la Especialidad de Matemática, Física, Computación e Informática",
    "SECUNDARIA-LENGUA-Y-LITERATURA.pdf":
        "Educación Secundaria de la Especialidad de Lengua, Literatura, Psicología y Filosofía",
    "plan-de-estudios-del-Programa-de-Derecho.pdf": "Derecho",
    "programa-academico-de-educacion-fisica.pdf": "Educación Física",
    "programa-academico-de-enfermeria.pdf": "Enfermería",
    "programa-academico-educacion-inicial.pdf": "Educación Inicial",
    "programa-academico-fisico-matematico-I.pdf": "Ciencias Físico Matemáticas: Física",
    "programa-academico-ingenieria-de-minas.pdf": "Ingeniería de Minas",
    "programa-de-Ciencias-de-la-Comunicacion-Social.pdf": "Ciencias de la Comunicación Social",
    "programa-de-Estudios-de-Ingenieria-Agroindustrial.pdf": "Ingeniería Agroindustrial",
    "programa-de-academico-de-Biologia-Ecologia.pdf": "Biología: Ecología",
    "programa-de-academico-de-Biologia-Microbiologia-y-Laboratorio-Clinico.pdf":
        "Biología: Microbiología y Laboratorio Clínico",
    "programa-fisico-matematicas-Matematicas..pdf": "Ciencias Físico Matemáticas: Matemáticas",
}
# plans whose positions put a word with the wrong course (the check against the PDF found the piece): left out whole
DESORDENADOS = {
    "Educación Primaria": "two courses of cycle IX read as one",
    "Antropología": "a course of cycle X not found as read",
    "Ingeniería de Minas": "an elective of cycle VI read in pieces",
    "Biología: Ecología": "the end of a name of cycle IX read apart",
}
ROMANOS = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11,
           "XII": 12, "XIII": 13, "XIV": 14}
CODIGO_CURSO = re.compile(r"^[A-Z]{2,4}\d{3}[A-Z]?$")
SIGLA = re.compile(r"^[A-Z]{2,4}$")
NUMERO = re.compile(r"^\d{1,2}$")
MARCA = re.compile(r"\s*\(\s*(?:E\d?|e|AE|electivo)\s*\)\s*", re.I)
CORTADO = re.compile(r"(?i)(\b(de|del|la|las|el|los|y|e|en|a|al|para|con|por|o|u)|[,–-])$")


def nombres_de(texto: str) -> list[str]:
    """The course's names in its cell: up to a list of rotations (after a minus sign), without the elective's mark; two
    names in one cell ("X (AE) Y (AE)") are two courses."""
    texto = re.split(r"\s−", texto)[0].replace("(*)", "")
    texto = re.sub(r"(\w)- (\w)", r"\1\2", re.sub(r"\s+", " ", texto)).strip(" *")  # "Evalua- ción"
    if not MARCA.search(texto + " ") or not re.search(MARCA.pattern + "$", texto, re.I):
        # no mark, or a mark printed on the name's first line ("Formulación de proyectos (e) ambientales")
        return [n for n in [MARCA.sub(" ", texto).strip(" .,-:")] if n]
    return [n.strip(" .,*-:") for n in MARCA.split(texto) if n.strip(" .,*-:")]


def _codigos(palabras: list[dict]) -> list[dict]:
    """The words that are a course's code, "EG101", "EG 101" (two words) or "HUM" over "203", as one word."""
    salida = []
    for i, w in enumerate(palabras):
        if CODIGO_CURSO.match(w["text"]):
            salida.append(w)
        elif SIGLA.match(w["text"]) and w["text"] not in ROMANOS:
            for v in palabras:
                if re.match(r"^\d{3}$", v["text"]) and abs(v["x0"] - w["x0"]) < 25 and -2 < v["top"] - w["top"] < 22:
                    salida.append({**w, "x1": max(w["x1"], v["x1"]), "bottom": v["bottom"]})
                    break
    # a code right of the codes' column is a prerequisite
    return [c for c in salida if c["x0"] <= min(d["x0"] for d in salida) + 40] if salida else []


def _bandas(pagina, x0: float, x1: float) -> list[float]:
    """Heights of the horizontal rules that cross the column from x0 to x1."""
    alturas = sorted({round(e["top"], 1) for e in pagina.edges
                      if e["orientation"] == "h" and e["x0"] <= x0 + 4 and e["x1"] >= x1 - 4})
    return alturas


def cursos(ruta: Path) -> tuple[dict[int, list[str]], int]:
    """{cycle: [course]} from the plan's ruled tables, and how many courses could not be read whole (a name cut at a
    connector, or a code with no rule around it): a plan with any of them is not taken. A cycle closes at its SUB TOTAL."""
    salida: dict[int, list[str]] = {}
    dudosos = 0
    ciclo = 1
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            palabras = pagina.extract_words(keep_blank_chars=False, use_text_flow=False)
            codigos = _codigos(palabras)
            totales = [w for w in palabras if re.match(r"(?i)^sub(total)?$", w["text"])]
            if not codigos:
                ciclo += len(totales)
                continue
            # the name's column: from the codes' right edge to the first number (hours) right of it on a code's line
            borde = max(c["x1"] for c in codigos)
            horas = [w["x0"] for c in codigos for w in palabras if NUMERO.match(w["text"]) and w["x0"] > borde + 20
                     and abs((w["top"] + w["bottom"]) / 2 - (c["top"] + c["bottom"]) / 2) < 30]
            if not horas:
                dudosos += len(codigos)
                continue
            col0, col1 = borde + 1, min(horas) - 1
            # each word of the name's column goes with the nearest line that is a code, a SUB TOTAL or a header: a
            # name is centred on its row, one, two or three lines around its code
            def medio(w):
                return (w["top"] + w["bottom"]) / 2
            cabeceras = [w for w in palabras
                         if re.match(r"(?i)^(cursos?|asignaturas?|horas|ciclo|c[óo]digo|ht|hp|th|hv)$", w["text"])]
            lineas = [(medio(c), i) for i, c in enumerate(codigos)] + [(medio(w), -1) for w in totales + cabeceras]
            piezas: dict[int, list[dict]] = {}
            for v in palabras:
                if v["x0"] < col0 - 2 or v["x1"] > col1 + 2:
                    continue
                y, cual = min(lineas, key=lambda l: abs(l[0] - medio(v)))
                if cual >= 0 and abs(y - medio(v)) < 30:
                    piezas.setdefault(cual, []).append(v)
            eventos = sorted([(c["top"], "c", i) for i, c in enumerate(codigos)] + [(t["top"], "t", 0) for t in totales])
            for _, tipo, i in eventos:
                if tipo == "t":
                    ciclo += 1
                    continue
                texto = " ".join(v["text"] for v in sorted(piezas.get(i, []), key=lambda v: (round(v["top"]), v["x0"])))
                nombres = nombres_de(texto)
                if not nombres or any(CORTADO.search(n) or not re.search(r"[A-Za-zÁÉÍÓÚáéíóú]{3}", n) for n in nombres):
                    dudosos += 1
                    continue
                salida.setdefault(ciclo, []).extend(nombres)
    return salida, dudosos


def duraciones() -> dict[str, int]:
    """Years of each undergraduate programme in the base."""
    texto = subprocess.run([sys.executable, "-m", "rumbo_scraper.paises.planes", "programas", PAIS, CODIGO],
                           capture_output=True, text=True, check=True).stdout
    salida = {}
    for linea in texto.splitlines()[1:]:
        partes = linea.split("\t")
        if len(partes) >= 4 and partes[1] == "grado" and partes[3].isdigit():
            salida[partes[0]] = int(partes[3])
    return salida


def main(salida: Path) -> None:
    anios = duraciones()
    filas, fuera = [], []
    for archivo, programa in PLANES.items():
        url = BASE + archivo
        if programa in DESORDENADOS:
            fuera.append(f"{programa}: {DESORDENADOS[programa]}")
            continue
        if programa not in anios:
            fuera.append(f"{programa}: no figura sin plan en la base")
            continue
        try:
            plan, dudosos = cursos(planes.descargar(url))
        except Exception as error:
            fuera.append(f"{programa}: {str(error)[:80]}")
            continue
        if not plan or sorted(plan) != list(range(1, max(plan) + 1)):
            fuera.append(f"{programa}: ciclos {sorted(plan)}")
            continue
        if dudosos:
            fuera.append(f"{programa}: {dudosos} cursos sin leer enteros")
            continue
        if max(plan) != 2 * anios[programa]:
            fuera.append(f"{programa}: {max(plan)} ciclos vs {anios[programa]} años")
            continue
        for ciclo, nombres in sorted(plan.items()):
            for nombre in dict.fromkeys(nombres):
                filas.append({"pais": PAIS, "codigo_institucion": CODIGO, "programa": programa, "nivel": "grado",
                              "anio": (ciclo + 1) // 2, "periodo": ciclo, "nombre_materia": nombre, "fuente_url": url})
    with open(salida, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0]), delimiter="\t")
        w.writeheader()
        w.writerows(filas)
    print(f"{len(filas)} filas de {len({f['programa'] for f in filas})} programas", file=sys.stderr)
    for f in fuera:
        print("  fuera:", f, file=sys.stderr)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
