"""Plans of studies of the CFT Estatal de La Araucanía (Chile, 916): each career page has its modules in a table with a column per
semester, where a module may take several rows; two pages also list them, for phones, one semester under the other.

    python -m rumbo_scraper.paises.mallas_araucania SALIDA.tsv CARPETA    # CARPETA: <slug>.html, the slug of cftaraucania.cl/<slug>/
"""
from __future__ import annotations

import csv
import html
import re
import sys
from pathlib import Path

from rumbo_scraper.paises.planes import COLUMNAS

ROMANOS = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6}
CARRERAS = {  # slug -> programme of the registry
    "tns-analista-programador": "TECNICO DE NIVEL SUPERIOR ANALISTA PROGRAMADOR",
    "tns-asistente-del-educador-de-parvulos": "TECNICO DE NIVEL SUPERIOR EN ASISTENTE DEL EDUCADOR DE PARVULOS",
    "tns-asistente-del-educador-diferencial": "TECNICO DE NIVEL SUPERIOR EN ASISTENTE DEL EDUCADOR DIFERENCIAL",
    "climatizacion-y-refrigeracion": "TECNICO DE NIVEL SUPERIOR EN CLIMATIZACION Y REFRIGERACION",
    "tns-en-enfermeria": "TECNICO DE NIVEL SUPERIOR EN ENFERMERIA",
    "tns-en-podologia-clinica": "TECNICO DE NIVEL SUPERIOR EN PODOLOGIA CLINICA",
    "tns-electricidad-y-automatizacion": "TECNICO EN ELECTRICIDAD Y AUTOMATIZACION",
    "tns-gestion-de-empresas": "TECNICO EN GESTION DE EMPRESAS",
    "tns-logistica-empresarial": "TECNICO EN LOGISTICA EMPRESARIAL",
    "tns-mantenimiento-industrial": "TECNICO EN MANTENIMIENTO INDUSTRIAL",
}
LEYENDA = ("Módulos de Especialidad", "Módulos de Práctica en Contextos Reales", "Módulos Transversales/Sello")
ERRATAS = {"Educción": "Educación", "Podologíca": "Podológica", "Exámen": "Examen", "Mantenimineto": "Mantenimiento",
           "Aplicado al a ": "Aplicado a la ", "Pre - Práctica": "Pre-Práctica"}


def _corregido(nombre: str) -> str:
    for mal, bien in ERRATAS.items():
        nombre = nombre.replace(mal, bien)
    return nombre


def renglones(pagina: str) -> list[str]:
    pagina = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", pagina, flags=re.S | re.I)
    pagina = re.sub(r"</?(span|strong|b|em|i|a)\b[^>]*>", "", pagina)
    return [r for r in (" ".join(t.split()) for t in html.unescape(re.sub(r"<[^>]+>", "\n", pagina)).split("\n")) if r]


def plan_de_tabla(pagina: str) -> list[tuple[int, str]]:
    """(semester, module) of the table whose headings are "I Semestre", "II Semestre"..."""
    for tabla in re.findall(r"<table\b.*?</table>", pagina, re.S | re.I):
        ocupadas: dict[int, int] = {}  # column -> rows it is still taken by a cell from above
        semestres: list[int] = []
        plan = []
        for fila in re.findall(r"<tr\b.*?</tr>", tabla, re.S | re.I):
            celdas = re.findall(r"<t[dh]\b([^>]*)>(.*?)</t[dh]>", fila, re.S | re.I)
            textos = [" ".join(renglones(c)) for _, c in celdas]
            if not semestres:
                titulos = [re.fullmatch(r"(I{1,3}|IV|VI?)\s+SEMESTRE", t, re.I) for t in textos]
                if titulos and all(titulos):
                    semestres = [ROMANOS[t[1].upper()] for t in titulos]
                continue
            libres = [c for c in range(len(semestres)) if not ocupadas.get(c)]
            ocupadas = {c: n - 1 for c, n in ocupadas.items() if n > 1}
            for (atributos, _), texto in zip(celdas, textos):
                ancho, alto = (int(m[1]) if (m := re.search(rf'{a}="(\d+)"', atributos)) else 1 for a in ("colspan", "rowspan"))
                if len(libres) < ancho:
                    raise ValueError(f"celda sin columna: {texto}")
                columna, libres = libres[0], libres[ancho:]
                if texto and ancho > 1:
                    raise ValueError(f"celda de {ancho} columnas: {texto}")
                if texto:
                    plan.append((semestres[columna], texto))
                if alto > 1:
                    ocupadas |= {columna + k: alto - 1 for k in range(ancho)}
        if plan:
            return sorted(plan, key=lambda p: p[0])
    raise ValueError("sin tabla por semestre")


def plan_de(pagina: str) -> list[tuple[int, str]]:
    """(semester, module) of the list for phones: the run of headings, in order, that have modules between them."""
    plan: list[tuple[int, str]] = []
    semestre = 0
    for renglon in renglones(pagina):
        titulo = re.fullmatch(r"(I{1,3}|IV|VI?)\s+SEMESTRE", renglon, re.I)
        if titulo:
            numero = ROMANOS[titulo[1].upper()]
            if numero == 1:
                plan = []
            semestre = numero
        elif re.match(r"(?i)perfil de egreso", renglon):
            if len({s for s, _ in plan}) > 3:
                return plan
            semestre = 0
        elif semestre:
            plan.append((semestre, renglon))
    return plan_de_tabla(pagina)


def main() -> None:
    destino, carpeta = Path(sys.argv[1]), Path(sys.argv[2])
    filas = []
    for slug, programa in CARRERAS.items():
        try:
            plan = plan_de((carpeta / f"{slug}.html").read_text(errors="ignore"))
        except (ValueError, FileNotFoundError) as error:
            print(f"{slug}: {error}")
            continue
        print(slug, len(plan), sorted({s for s, _ in plan}))
        filas += [["CHL", "916", programa, "tecnicatura", (s + 1) // 2, f"semestre {s}", _corregido(t), f"https://cftaraucania.cl/{slug}/"] for s, t in plan if t not in LEYENDA]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas])


if __name__ == "__main__":
    main()
