"""Plans of the Universidad Católica Boliviana, Tarija (tja.ucb.edu.bo): each career's page lists its subjects by semester.

    python -m rumbo_scraper.paises.mallas_ucb_tja SALIDA.tsv

An accordion has a title per semester ("3ᵉʳ Semestre") and its subjects as "• name" lines. Free, optional and complementary
places are left out. `NOMBRES` corrects misprints and writes in full what the page abbreviates. Arquitectura's page repeats
three subjects by mistake, so its plan is transcribed from the grid of 2024 the page links. The rows carry `sede`, because
each campus has a plan of its own. The site asks for 10 seconds between requests.
"""
from __future__ import annotations

import csv
import html
import re
import sys
import time
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_ucb import CODIGO

SITIO = "https://tja.ucb.edu.bo/carreras"
SEDE = "Tarija"
CARRERAS = {
    "administracion-de-empresas": "Administración Empresas", "ingenieria-civil": "Ingeniería Civil",
    "ingenieria-comercial": "Ingeniería Comercial", "ingenieria-de-sistemas": "Ingeniería de Sistemas",
    "ingenieria-financiera": "Ingeniería Financiera", "ingenieria-industrial": "Ingeniería Industrial",
    "ingenieria-mecatronica": "Ingeniería Mecatrónica",
}
NOMBRES = {
    "Algebra Lineal": "Álgebra Lineal", "Algebra Superior": "Álgebra Superior", "Antropologia Cristiana": "Antropología Cristiana",
    "Antrolpologia Cristiana": "Antropología Cristiana", "Epistemologia": "Epistemología", "Microeconomia I": "Microeconomía I",
    "Practicas Pre Profesionales": "Prácticas Pre Profesionales", "Practica Profesional": "Práctica Profesional",
    "Ingenieria Sanitaria II": "Ingeniería Sanitaria II", "Mejora Contínua y Gestión de la Calidad": "Mejora Continua y Gestión de la Calidad",
    "Modelado,Dinámica de Sistemas y Simulación": "Modelado, Dinámica de Sistemas y Simulación",
    "Producción Más Limpia y ética": "Producción Más Limpia y Ética", "Introducción a la Ing. mecatrónica": "Introducción a la Ingeniería Mecatrónica",
    "Introducción Ingeniería Industrial": "Introducción a la Ingeniería Industrial",
    "Análisis Estructural Por Elementos Finitos": "Análisis Estructural por Elementos Finitos",
    "Ec. Diferenciales Ordinarias": "Ecuaciones Diferenciales Ordinarias", "Sist. Información Geográfica": "Sistemas de Información Geográfica",
    "Estruc. Hormigón Armado I": "Estructuras de Hormigón Armado I", "Estruc. Hormigón Armado II": "Estructuras de Hormigón Armado II",
    "Prep y Eval Proy para Ingeniería": "Preparación y Evaluación de Proyectos para Ingeniería",
    "Gerencia de Operaciones y Tecnol.": "Gerencia de Operaciones y Tecnología",
    "Optimización de Operaciones Empres": "Optimización de Operaciones Empresariales",
    "Innovación, Desarrollo y Tecnol": "Innovación, Desarrollo y Tecnología",
    "Tecnologías y Sistemas de Inform.": "Tecnologías y Sistemas de Información",
}
ARQUITECTURA = ("https://tja.ucb.edu.bo/wp-content/uploads/2024/10/MALLA-ARQUITECTURA.pdf", """
Taller de Diseño I; Técnicas de Representación I; Historia y Crítica I; Materiales y Tecnología I; Metodología de la Investigación; Pensamiento Crítico
Taller de Diseño II; Técnicas de Representación II; Historia y Crítica II; Materiales y Tecnología II; Antropología Cristiana
Taller de Diseño III; Fabricación Digital; Teoría e Historia I; Sistemas de Materialización I; Medioambiente y Arquitectura Sustentable; Epistemología
Taller de Diseño IV; Teoría e Historia II; Sistemas de Materialización II; Instalaciones I; Urbanismo
Taller de Diseño V; Teoría e Historia III; Sistemas de Materialización III; Instalaciones II; Diseño Urbano I
Taller de Diseño VI; Sistemas de Materialización IV; Diseño Urbano II; Cristología
Taller de Diseño VII; Ética Profesional
Taller de Diseño VIII; Investigación Aplicada al Diseño; Doctrina Social de la Iglesia
Taller de Grado I; Práctica Pre-profesional
Taller de Grado II
""")
# Two names of that grid the OCR does not read; the career's page has them written.
ARQUITECTURA_PAGINA = {"Técnicas de Representación I", "Sistemas de Materialización I"}
_SEMESTRE = re.compile(r'accordion-title"[^>]*>\s*(\d+)[^<]*Semestre\s*</a>.*?<div id="elementor-tab-content[^>]*>(.*?)</div>', re.S)
_FUERA = re.compile(r"(libre|optativa|(taller )?complementari[ao]) [\dIVA]+$", re.I)


def plan(pagina: str) -> list[list[str]]:
    """The subjects of each semester, in order; ValueError if a semester is missing or a subject comes twice."""
    semestres = []
    for numero, lista in _SEMESTRE.findall(html.unescape(pagina)):
        if int(numero) != len(semestres) + 1:
            raise ValueError(f"semestre {numero} en el lugar {len(semestres) + 1}")
        nombres = [" ".join(n.split()) for n in re.sub(r"<[^>]+>", " ", lista).split("•")]
        semestres.append([NOMBRES.get(n, n) for n in nombres if n and not _FUERA.match(n)])
    vistos = [m.lower() for ms in semestres for m in ms]
    if len(semestres) < 8 or not all(semestres) or len(set(vistos)) != len(vistos):
        raise ValueError("plan incompleto o con materias repetidas")
    return semestres


def escribir(destino: Path) -> None:
    todos = [("Arquitectura", ARQUITECTURA[0], [linea.split("; ") for linea in ARQUITECTURA[1].strip().split("\n")])]
    for pagina, programa in CARRERAS.items():
        url = f"{SITIO}/{pagina}/"
        inicio = time.monotonic()
        documento = planes.descargar(url)
        if time.monotonic() - inicio > 0.2:  # it came from the site, not from the cache
            time.sleep(10)
        todos.append((programa, url, plan(documento.read_text(encoding="utf-8", errors="ignore"))))
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow((*planes.COLUMNAS, "modalidad", "sede"))
        for programa, url, semestres in todos:
            print(f"{programa:26} {len(semestres):2} semestres {sum(map(len, semestres)):3} materias")
            w.writerows(["BOL", CODIGO, programa, "grado", (n + 1) // 2, f"semestre {n}", m,
                         f"{SITIO}/arquitectura/" if programa == "Arquitectura" and m in ARQUITECTURA_PAGINA else url, "", SEDE]
                        for n, ms in enumerate(semestres, 1) for m in ms)


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
