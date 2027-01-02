"""Bolivia: Universidad Adventista de Bolivia (UAB, Cochabamba), from the "plan de estudios" of its career pages.

The site is drawn by the browser: the plan of each career is a list of semesters inside that page's own script file. The reader
takes it from there and keeps, as the page's document, those lists word for word, which is what the loader checks the names with.

Electives, practices, internships and degree work are left out. Not loaded: Psicología's "Auditoría II" and "Dirección de
Auditoría Interna", leftovers of Contaduría's plan; the pages whose career the registry has under another name or not at all
(Administración y Negocios Internacionales, Derecho, Arquitectura, Ingeniería Civil, Comunicación, Bioquímica, Actividad Física).

    python -m rumbo_scraper.paises.mallas_adventista_bolivia SALIDA.tsv
"""
from __future__ import annotations

import csv
import hashlib
import html
import re
import sys

from rumbo_scraper.paises import planes

CODIGO = "universidad-adventista-de-bolivia"
SITIO = "https://www.uab.edu.bo/"
# Career -> its page and the page's script file, as listed by the site on 2026-12-30.
CARRERAS = {
    "Contaduría Pública": ("public-accounting", "chunk-KIVWZL6Y"),
    "Enfermería": ("nurse", "chunk-CK2XJ7ZD"),
    "Fisioterapia y Kinesiología": ("physiotherapy-kinesiology", "chunk-XTMKBUHX"),
    "Ingeniería Comercial": ("commercial-engineer", "chunk-UCVMD2VD"),
    "Ingeniería de Sistemas": ("systems-engineering", "chunk-JOUGD27J"),
    "Nutrición": ("nutrition", "chunk-YWD3XIVB"),
    "Psicología": ("psychology", "chunk-RI75VXHS"),
    "Psicopedagogía": ("psychopedagogy", "chunk-LSDXOFU6"),
    "Teología": ("theology", "chunk-WTXYYF7S"),
}
SEMESTRES = ["primer", "segundo", "tercer", "cuarto", "quinto", "sexto", "séptimo", "octavo", "noveno", "décimo"]
FUERA = re.compile(r"(?i)^(electiv[ao]|pr[aá]ctica (profesional|empresarial|pastoral|cl[ií]nica)|internado|taller de grado|trabajo de grado)\b")
AJENAS = {"Psicología": {"Auditoría II", "Dirección de Auditoría Interna"}}
# Misprints of the pages.
ERRATAS = {
    "CPsicometría": "Psicometría",
    "Tecnologias Electroficas Basicas": "Tecnologías Electrofísicas Básicas",
    "Neourokinesioterapia del Adulto": "Neurokinesioterapia del Adulto",
    "Imageneología y Diagnóstico": "Imagenología y Diagnóstico",
    "Fundamentos Físico Kinéstesicos": "Fundamentos Físico Kinestésicos",
    "Fundamentos Neuropsicológicos Aprendizaje I": "Fundamentos Neuropsicológicos del Aprendizaje I",
    "Ciencia Y Biblia": "Ciencia y Biblia",
    "Perspectiva Bíblica De La Historia": "Perspectiva Bíblica de la Historia",
}
# Fisioterapia's page prints most of its words without their accents.
ACENTOS = {
    "Cientifica": "Científica", "Medico": "Médico", "Kinesico": "Kinésico", "Psicologia": "Psicología", "Tecnica": "Técnica",
    "Fisiologia": "Fisiología", "Ergonomia": "Ergonomía", "Traumatologia": "Traumatología", "Cinetico": "Cinético",
    "Kinesiologia": "Kinesiología", "Pediatrica": "Pediátrica", "Estetica": "Estética", "estetica": "estética",
    "Traumatologica": "Traumatológica", "Rehabilitacion": "Rehabilitación", "Uroginecologia": "Uroginecología",
    "Obstetrica": "Obstétrica", "Tecnologias": "Tecnologías", "Electrofisicas": "Electrofísicas", "Biomecanicos": "Biomecánicos",
    "Cardiorespiratoria": "Cardiorrespiratoria", "Reumatologia": "Reumatología", "Geriatria": "Geriatría",
    "Bioestadistica": "Bioestadística", "Religion": "Religión", "Oncologia": "Oncología", "gestion": "gestión", "Etica": "Ética",
    "Profesion": "Profesión", "Biblica": "Bíblica", "Epidemiologia": "Epidemiología",
}


def listas(guion: str) -> list[tuple[int, list[str]]]:
    """The semesters of a page's script with their subjects, as published."""
    texto = re.sub(r"\\x([0-9A-Fa-f]{2})|\\u([0-9A-Fa-f]{4})", lambda p: chr(int(p[1] or p[2], 16)), guion)
    return [(SEMESTRES.index(t.lower()) + 1, re.findall(r'"([^"]*)"', s))
            for t, s in re.findall(r'title:"(\w+) [Ss]emestre"\s*,\s*subjects:\[(.*?)\]', texto)]


def documento(semestres: list[tuple[int, list[str]]]) -> str:
    return "\n".join(f"<h3>Semestre {s}</h3>\n" + "\n".join(f"<li>{html.escape(m)}</li>" for m in ms) for s, ms in semestres)


def leer(programa: str, semestres: list[tuple[int, list[str]]]) -> list[tuple[int, str]]:
    if [s for s, _ in semestres] != list(range(1, len(semestres) + 1)):
        return []
    salida, vistas = [], set()
    for semestre, materias in semestres:
        for publicada in materias:
            materia = publicada.strip()
            if FUERA.search(materia) or materia in AJENAS.get(programa, ()):
                continue
            materia = ERRATAS.get(materia) or re.sub(r"\w+", lambda p: ACENTOS.get(p[0], p[0]), materia)
            if materia.lower() not in vistas:
                vistas.add(materia.lower())
                salida.append((semestre, materia))
    return salida


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as archivo:
        w = csv.writer(archivo, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for programa, (pagina, guion) in CARRERAS.items():
            url = f"{SITIO}carrers/{pagina}"
            semestres = listas(planes.descargar(f"{SITIO}{guion}.js").read_text(encoding="utf-8"))
            clave = hashlib.md5(url.encode()).hexdigest()
            (planes.CACHE / f"{clave}.html").write_text(documento(semestres), encoding="utf-8")
            materias = leer(programa, semestres)
            print(f"{programa}: {len(materias)} materias en {max((s for s, _ in materias), default=0)} semestres")
            w.writerows(["BOL", CODIGO, programa, "grado", (s + 1) // 2, f"semestre {s}", m, url] for s, m in materias)


if __name__ == "__main__":
    main(sys.argv[1])
