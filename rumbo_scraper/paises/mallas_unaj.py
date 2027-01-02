"""Plans of the Universidad Nacional de Juliaca, from the "Plan de Estudios" PDFs its academic system prints (portal.unaj.edu.pe).

A "CICLO n" heading, one row per course (code, name, credits, O or E, hours) and the credits of the cycle: a career with a cycle that does
not add up is not loaded. Of each career the newest curricula is taken. Electives and internships are left out.

    python -m rumbo_scraper.paises.mallas_unaj SALIDA.tsv
"""
from __future__ import annotations

import csv
import re
import subprocess
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import ROMANOS, materias

CODIGO = "98"
PLAN = "https://portal.unaj.edu.pe/sites/default/files/plan-estudios/{}.pdf"
CARRERAS = {
    "Administración y Emprendimiento Empresarial": "AEE_01",
    "Economía": "E_01",
    "Gestión Pública y Desarrollo Social": "GPDS_05",
    "Ingeniería de Software y Sistemas": "ISS_01",
    "Ingeniería en Energías Renovables": "IER_05",
    "Ingeniería en Industrias Alimentarias": "IIA_05",
    "Ingeniería Industrial": "II_01",
}

# Typing slips, and names the system cuts.
ERRATAS = {
    "ELETRONICA": "ELECTRÓNICA", "FORUMLACIÓN": "FORMULACIÓN", "MATENIMIENTO": "MANTENIMIENTO", "INSTRIMENTACIÓN": "INSTRUMENTACIÓN",
    "TRASNFERENCIA": "TRANSFERENCIA", "INDUSTRIA ALIMEN": "INDUSTRIA ALIMENTARIA", "DESARROLLO ECONÓMIC": "DESARROLLO ECONÓMICO",
}


def corregir(nombre: str) -> str:
    for mal, bien in ERRATAS.items():
        nombre = re.sub(rf"\b{mal}\b", bien, nombre)
    return nombre


def leer(texto: str) -> tuple[list[tuple[int, str]], list[int]]:
    """The compulsory courses with their cycle, and the cycles whose credits add up to the printed total."""
    ciclo, creditos, cursos, cierran = 0, 0, [], []
    for renglon in texto.split("\n"):
        if m := re.fullmatch(r"\s*CICLO ([IVX]+)\s*", renglon):
            ciclo, creditos = ROMANOS[m[1]], 0
        elif renglon.strip().startswith("ELECTIVOS"):
            break
        elif m := re.match(r"\s*[0-9A-Z]{6}\s+(\S.*?)\s+(\d+)\s+([OE])\s+\d+\s+\d+\b", renglon):
            creditos += int(m[2])
            if m[3] == "O" and ciclo:
                cursos.append((ciclo, corregir(m[1])))
        elif ciclo and (m := re.fullmatch(r"\s*(\d+)\s+\d+\s+\d+\s*", renglon)) and int(m[1]) == creditos and ciclo not in cierran:
            cierran.append(ciclo)
    return cursos, cierran


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for programa, archivo in CARRERAS.items():
            url = PLAN.format(archivo)
            cursos, cierran = leer(subprocess.run(["pdftotext", "-layout", planes.descargar(url), "-"], capture_output=True, text=True).stdout)
            if cierran != list(range(1, 11)):
                print(f"{programa}: solo cierran los ciclos {cierran}, no se carga", file=sys.stderr)
                continue
            quedan = materias(cursos)
            w.writerows(["PER", CODIGO, programa, "grado", (c + 1) // 2, f"ciclo {c}", n, url] for c, n in quedan)
            print(f"{programa}: {len(cursos)} obligatorias, {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
