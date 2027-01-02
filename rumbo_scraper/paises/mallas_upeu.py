"""Plans of the Universidad Peruana Unión (SUNEDU 38), from the grid each career's page writes as a carousel: one card per cycle.

A card may state the credits of its cycle but not of each course, so the control is that the cards go from the first cycle to the last with
none missing. Ciencias de la Comunicación is left out: its page mixes two plans.

    python -m rumbo_scraper.paises.mallas_upeu SALIDA.tsv
"""
from __future__ import annotations

import csv
import html
import re
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import ROMANOS, materias

CODIGO = "38"
SITIO = "https://upeu.edu.pe/facultad-de-{}/"
CARRERAS = {
    "Comunicación Audiovisual y Medios Interactivos": "educacion/comunicacion-audiovisual-y-medios-interactivos",
    "Comunicación Organizacional": "educacion/comunicacion-organizacional",
    "Comunicación y Periodismo": "educacion/comunicacion-y-periodismo",
    "Comunicación y Publicidad": "educacion/comunicacion-y-publicidad",
    "Contabilidad, Gestión Tributaria y Aduanera": "empresariales/contabilidad-gestion-tributaria-y-aduanera",
    "Educación, Especialidad Ciencias Naturales y Tecnología": "educacion/educacion-especialidad-ciencias-naturales-y-tecnologia",
    "Educación, Especialidad Inglés y Español": "educacion/educacion-especialidad-ingles-espanol",
    "Educación, Especialidad Matemática, Análisis de Datos y Computación": "educacion/educacion-matematica-analisis-de-datos-y-computacion",
    "Enfermería": "salud/enfermeria",
    "Ingeniería de Ciberseguridad": "ingenieria/ciberseguridad",
    "Ingeniería de Ciencia de Datos e Inteligencia Artificial": "ingenieria/ciencia-de-datos",
    "Ingeniería de Software": "ingenieria/ingenieria-de-software",
    "Ingeniería Industrial": "ingenieria/ingenieria-industrial",
    "Tecnología Médica en Terapia Física y Rehabilitación": "salud/tecnologia-medica-terapia-fisica-y-rehabilitacion",
}
ORDINALES = {n: i for i, n in enumerate("PRIMER SEGUNDO TERCER CUARTO QUINTO SEXTO SÉPTIMO OCTAVO NOVENO DÉCIMO".split(), 1)} | {"SEPTIMO": 7, "DECIMO": 10}
ORDINALES |= {"TECER": 3, "DESCIMO": 10}
# Courses the pages print stuck together, split in two items or misspelt.
ERRATAS = [
    (["MineríadeDatosAvanzados"], ["Minería de Datos Avanzados"]),
    (["InteligenciaArtificial"], ["Inteligencia Artificial"]),
    (["FormaciónCristianaX"], ["Formación Cristiana X"]),
    (["Gobiernode Ciberseguridad y Cumplimiento"], ["Gobierno de Ciberseguridad y Cumplimiento"]),
    (["Auditoría de la Comunicación Gestión del Talento Humano"], ["Auditoría de la Comunicación", "Gestión del Talento Humano"]),
    (["Edición Audiovisual Básica Semiótica"], ["Edición Audiovisual Básica", "Semiótica"]),
    (["Fundamentos de Enfermería", "Clínica"], ["Fundamentos de Enfermería Clínica"]),
    (["Animación Digital", "Multimedia II"], ["Animación Digital Multimedia II"]),
    (["Fisioterapia en Pediatrita"], ["Fisioterapia en Pediatría"]),
    (["Racionamiento Clínico en Fisioterapia"], ["Razonamiento Clínico en Fisioterapia"]),
    (["Proyectos Integrador I"], ["Proyecto Integrador I"]),
    (["Ciencias de los Orígenes: Petrología, Palenotología y Arqueología"], ["Ciencias de los Orígenes: Petrología, Paleontología y Arqueología"]),
]
FUERA = re.compile(r"(?i)^(electiv|optativ|salud y cultura física|cultura física|internado|prácticas? (pre)?-?\s?profesional|tesis|proyecto de tesis)")


def _texto(trozo: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", trozo)).split())


def _ciclo(titulo: str, subtitulo: str) -> int | None:
    t = f"{titulo} {subtitulo}".upper()
    if m := re.search(r"\b(\d{1,2})\b", t):
        return int(m[1])
    if m := re.search(r"\b(" + "|".join(ORDINALES) + r")", t):
        return ORDINALES[m[1]]
    m = re.search(r"\b([IVX]+)\b", t)
    return ROMANOS.get(m[1]) if m else None


def leer(pagina: str) -> list[tuple[int, str]]:
    """The courses with their cycle; empty when a cycle is missing or repeated."""
    cursos: list[tuple[int, str]] = []
    vistos: list[int] = []
    for tarjeta in re.split(r'<div class="[^"]*dsm_card_carousel_child ', pagina)[1:]:
        titulo = re.search(r'dsm_card_title[^>]*>(.*?)</h\d>', tarjeta, re.S)
        if not titulo or "CICLO" not in titulo[1].upper():
            continue
        sub = re.search(r'dsm_card_carousel_child_subtitle">(.*?)</div>', tarjeta, re.S)
        ciclo = _ciclo(_texto(titulo[1]), _texto(sub[1]) if sub else "")
        if ciclo is None:
            return []
        vistos.append(ciclo)
        # The last card is followed by the rest of the page, which has lists of its own.
        lista = re.search(r'dsm_card_carousel_child_description">(.*?)</div>', tarjeta, re.S)
        nombres = [n for li in re.findall(r"<li[^>]*>(.*?)</li>", lista[1] if lista else "", re.S) if (n := _texto(li).rstrip(" ."))]
        for mal, bien in ERRATAS:
            if all(m in nombres for m in mal):
                i = nombres.index(mal[0])
                nombres = [n for n in nombres if n not in mal]
                nombres[i:i] = bien
        cursos += [(ciclo, n) for n in nombres]
    return cursos if vistos and vistos == list(range(1, len(vistos) + 1)) and {c for c, _ in cursos} == set(vistos) else []


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for programa, ruta in CARRERAS.items():
            url = SITIO.format(ruta.split("/")[0]) + ruta.split("/")[1] + "/"
            cursos = leer(planes.descargar(url).read_text(encoding="utf-8", errors="ignore"))
            quedan = materias([c for c in cursos if not FUERA.match(c[1])])
            if not quedan:
                print(f"{programa}: la malla de la página no está completa, no se carga", file=sys.stderr)
                continue
            w.writerows(["PER", CODIGO, programa, "grado", (c + 1) // 2, f"ciclo {c}", n, url] for c, n in quedan)
            print(f"{programa}: {max(c for c, _ in cursos)} ciclos, {len(cursos)} filas, {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
