"""Plans of the Universidad de Lima, from the "Plan de estudios" PDF each career's page links (www.ulima.edu.pe).

One table per level, with "O" for compulsory courses and "E" for electives; only the compulsory ones are taken. Each level declares its
compulsory credits (a few add the electives' slots): when the courses read do not add up to it, or to the total of the plan, the career is not loaded. Names printed in
two languages keep the Spanish one. Derecho's document begins at level 3: levels 1 and 2 are those of its grid, 20 credits each.
Not loaded: Psicología, twelve levels against the five years of the registry.

    python -m rumbo_scraper.paises.mallas_ulima SALIDA.tsv
"""
from __future__ import annotations

import csv
import re
import sys

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import materias

CODIGO = "18"
BASE = "https://www.ulima.edu.pe/sites/default/files/career/files/"
CARRERAS = {
    "Carrera de Administración": "5200_plan_de_estudios_2027_002.pdf",
    "Carrera de Arquitectura": "7000_plan_de_estudios_2026-1.pdf",
    "Carrera de Comunicación": "plan_de_estudios.pdf",
    "Carrera de Contabilidad y Finanzas": "2026-1_contabilidad_y_finanzas_plan_de_estudios.pdf",
    "Carrera de Derecho": "plan_de_estudio_2026-2.pdf",
    "Carrera de Economía": "2_plan_de_estudios_formato_web_v6_16.12.25.pdf",
    "Carrera de Ingeniería Ambiental": "ing_ambiental_plan_de_estudios_formato_web_1.pdf",
    "Carrera de Ingeniería Civil": "cic_plan_de_estudios_2026-1.pdf",
    "Carrera de Ingeniería de Sistemas": "plan_de_estudios_eegg-2026-1.pdf",
    "Carrera de Ingeniería Industrial": "ingenieria_industrial_plan_de_estudios_2026-1.pdf",
    "Carrera de Ingeniería Mecatrónica": "plan_de_estudios_mc_2026-1.pdf",
    "Carrera de Marketing": "planestudio.pdf",
    "Carrera de Negocios Internacionales": "negocios_internacionales_plan_de_estudios_final_2026-1.pdf",
}
MALLA_DERECHO = "https://www.ulima.edu.pe/sites/default/files/2026-02/malla_derecho_2026.pdf"
DERECHO = {1: ["Lenguaje y Comunicación I", "Procesos Psicológicos", "Ética Ciudadana", "Metodologías de Investigación",
               "Historia Económica Nacional Contemporánea", "Lógica y Análisis Cuantitativo"],
           2: ["Lenguaje y Comunicación II", "Filosofía Aplicada", "Economía y Empresa", "Introducción al Comercio Internacional",
               "Apreciación Literaria", "Historia General del Arte"]}

RESUMEN = re.compile(r"(?i)(estudios generales|asignaturas obligatorias)\D*(\d+)$")


def renglones(documento) -> list[tuple[int, list[str]]]:
    """Every table row of the document, in reading order, with the level printed above its table."""
    salida, nivel = [], 0
    with pdfplumber.open(documento) as pdf:
        for pagina in pdf.pages:
            hechos: list[tuple[float, int, list[str]]] = []
            for linea in pagina.extract_text_lines():
                if m := re.match(r"\s*Nivel (\d+)\b", linea["text"]):
                    hechos.append((linea["top"], int(m[1]), []))
                elif RESUMEN.match(linea["text"].strip()):  # not every document draws it as a table
                    hechos.append((linea["top"], 0, [linea["text"].strip()]))
            for tabla in pagina.find_tables():
                hechos += [(fila.bbox[1], 0, [" ".join((c or "").split()) for c in celdas]) for fila, celdas in zip(tabla.rows, tabla.extract())]
            for _, numero, celdas in sorted(hechos, key=lambda h: h[0]):
                nivel = numero or nivel
                if celdas:
                    salida.append((nivel, celdas))
    return salida


def leer(filas: list[tuple[int, list[str]]]) -> tuple[list[tuple[int, str]], list[int], int]:
    """Compulsory courses, the levels whose credits do not add up to the declared total, and the credits the whole plan lacks."""
    cursos: list[tuple[int, str]] = []
    suma: dict[int, int] = {}
    electivos: dict[int, int] = {}
    total: dict[int, int] = {}
    resumen: dict[str, int] = {}
    for nivel, celdas in filas:
        llenas = [c for c in celdas if c]
        junto = " ".join(llenas)
        if re.match(r"(?i)total de cr[eé]ditos obligatorios", junto):
            if m := re.search(r"\d+", junto):
                total[nivel] = int(m[0])
            continue
        if m := RESUMEN.match(junto):
            resumen[m[1].lower()] = int(m[2])
            continue
        if llenas and re.fullmatch(r"[\d ]{4,7}", llenas[0]):
            llenas = llenas[1:]
        # The mark follows the name; one document prints a zero for the letter.
        marca = next((i for i, c in enumerate(llenas) if i and c in ("O", "0", "E")), 0)
        if not marca:
            continue
        # A name cut by a column line: "Automatización Industria" + "l".
        llenas[:marca] = [re.sub(r" (?=[a-z]{1,2}$)", "", " ".join(llenas[:marca]))]
        if len(llenas) > 3 and re.fullmatch(r"[A-Z]{1,2}", llenas[2]):  # Marketing prints the modality before the credits
            del llenas[2]
        if len(llenas) < 3 or not llenas[2].isdigit():
            continue
        if llenas[1] == "E":
            electivos[nivel] = electivos.get(nivel, 0) + int(llenas[2])
            continue
        suma[nivel] = suma.get(nivel, 0) + int(llenas[2])
        cursos.append((nivel, re.split(r"\s*/\s*", llenas[0])[0]))
    return cursos, [n for n, t in total.items() if t not in (suma.get(n, 0), suma.get(n, 0) + electivos.get(n, 0))], sum(resumen.values()) - sum(suma.values())


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        vistos: dict[tuple, str] = {}
        for programa, archivo in CARRERAS.items():
            cursos, mal, faltan = leer(renglones(planes.descargar(BASE + archivo)))
            niveles = {n for n, _ in cursos}
            if programa == "Carrera de Derecho" and not niveles & {1, 2}:
                cursos = [(n, c) for n, lista in DERECHO.items() for c in lista] + cursos
                niveles |= {1, 2}
                faltan -= 40
            # The total of the plan decides: some levels add only part of the electives' slots. Comunicación's level 10 has only electives.
            if faltan or niveles - {10} != set(range(1, 13 if programa == "Carrera de Derecho" else 11)) - {10}:
                print(f"{programa}: créditos que no cierran en {mal}, faltan {faltan}, niveles {sorted(niveles)}, no se carga", file=sys.stderr)
                continue
            quedan = materias(cursos)
            if (gemela := vistos.setdefault(tuple(quedan), programa)) != programa:
                raise SystemExit(f"{programa} trae el mismo plan que {gemela}")
            for n, materia in quedan:
                url = MALLA_DERECHO if programa == "Carrera de Derecho" and n < 3 else BASE + archivo
                w.writerow(["PER", CODIGO, programa, "grado", (n + 1) // 2, f"ciclo {n}", materia, url])
            print(f"{programa}: {len(cursos)} obligatorias, {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
