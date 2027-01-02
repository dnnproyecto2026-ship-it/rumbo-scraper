"""Plans of studies of the Universidad Autónoma de Asunción (Paraguay): every career page carries its grid, by year and semester, in the
page's own data (`__NEXT_DATA__`).

    python -m rumbo_scraper.paises.mallas_uaa CARPETA SALIDA.tsv

CARPETA has the pages of https://www.uaa.edu.py/carreras/<slug> as <slug>.html. The names are printed in capitals and written as the app
writes them. Not here: the elective slots, the sufficiency exams (English, computing, Spanish) and the general degree examination.
The registry keeps two entries for some careers (an old one, "Comercio Internacional", and "Licenciatura en Comercio Internacional"): the
university teaches one plan, both take it. Three emphases registered as one career take only the subjects common to them.
"Fonoadiológica", a slip in every document of Fonoaudiología, is corrected: the verifier does not find that name, so the career waits
until the user accepts it.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.planes import COLUMNAS

CODIGO = "universidad-autonoma-de-asuncion"
SITIO = "https://www.uaa.edu.py/carreras/"
PROGRAMAS = {  # page -> the registry's names
    "administracion-empresas": ["Administración de Empresas"],
    "ciencias-deporte": ["Licenciatura en Ciencias del Deporte"],
    "ciencias-educacion": ["Licenciatura en Ciencias de la Educación", "Ciencias de la Educación"],
    "comercio-internacional": ["Licenciatura en Comercio Internacional", "Comercio Internacional"],
    "comunicacion-audiovisual": ["Licenciatura en Comunicación Audiovisual"],
    "contabilidad": ["Contabilidad"],
    "derecho": ["Derecho"],
    "fisioterapia": ["Licenciatura en Fisioterapia", "Fisioterapia"],
    "fonoaudiologia": ["Licenciatura en Fonoaudiología"],
    "ingeniera-comercial": ["Ingeniería Comercial"],
    "marketing-publicidad": ["Licenciatura en Marketing y Publicidad", "Marketing y Publicidad"],
    "nutricion": ["Nutrición", "Licenciatura en Nutrición"],
    "odontologia": ["Odontología"],
    "periodismo": ["Licenciatura en Periodismo"],
    "psicologia-clinica": ["Psicología Clínica", "Licenciatura en Psicología Clínica"],
    "psicopedagogia": ["Licenciatura en Psicopedagogía", "Psicopedagogía"],
    "relaciones-internacionales": ["Licenciatura en Relaciones Internacionales", "Relaciones Internacionales"],
    "licenciatura-informatica-sistemas-informaticos": ["Licenciatura en Ciencias Informáticas con Énfasis en Sistemas Informáticos"],
}
COMUNES = {  # the registry's career -> the pages of its emphases
    "Ingeniería en Informáticas con Énfasis en Sistemas Informáticos y en Ciencias de Computación": [
        "ingenieria-informatica-sistemas-informaticos", "ingenieria-informatica-ciencias-computacion"],
    "Licenciatura en Ciencias Informáticas con Énfasis en Sistemas Informáticos, en Bases de Datos y en Redes e Internet": [
        "licenciatura-informatica-sistemas-informaticos", "licenciatura-informatica-base-datos", "licenciatura-informatica-redes-internet"],
}
NO_ES_MATERIA = re.compile(r"electiva\b|suficiencia en |evaluaci[oó]n general de grado", re.I)
SIGLA = re.compile(r"\s*\((?:[A-Z]{2,5}|[12])\)$")
PROPIAS = {"paraguay": "Paraguay", "mercosur": "MERCOSUR", "java": "Java", "sql": "SQL", "linux": "Linux", "rx": "RX", "c": "C"}


def materia(crudo: str) -> str:
    nombre = con_acentos(SIGLA.sub("", " ".join(crudo.split()).replace("FONOADIOL", "FONOAUDIOL")))
    return re.sub(r"[^\W\d_]+", lambda m: PROPIAS.get(m[0].lower(), m[0]), nombre)


def leer(pagina: str) -> list[tuple[int, str]]:
    """(semester, subject), in the page's order."""
    datos = json.loads(re.search(r'__NEXT_DATA__"[^>]*>(.*?)</script>', pagina, re.S)[1])["props"]["pageProps"]["carrera"]
    filas = [(int(n), materia(m)) for anio in datos["Año"].values() for n, ms in anio["Semestre"].items() for m in ms
             if m.strip() and not NO_ES_MATERIA.match(m.strip())]
    return list(dict.fromkeys(filas))


def main(carpeta: str, salida: str) -> None:
    registro = {f["programa"] for f in csv.DictReader(open("data/paises/paraguay/programas.csv", encoding="utf-8"))
                if f["codigo_universidad"] == CODIGO and f["nivel"] == "grado"}
    plan = {p.stem: leer(p.read_text(encoding="utf-8")) for p in Path(carpeta).glob("*.html")}
    filas = []
    for pagina, nombres in PROGRAMAS.items():
        filas += [(n, s, m, pagina) for n in nombres if n in registro for s, m in plan[pagina]]
        if not registro & set(nombres):
            print("sin programa en el registro:", pagina)
    for nombre, paginas in COMUNES.items():
        comunes = set.intersection(*({m for _, m in plan[p]} for p in paginas))
        filas += [(nombre, s, m, paginas[0]) for s, m in plan[paginas[0]] if m in comunes and nombre in registro]
    with open(salida, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(COLUMNAS)
        w.writerows(("PRY", CODIGO, n, "grado", (s + 1) // 2, f"{s}° semestre", m, SITIO + p) for n, s, m, p in filas)
    print(f"{len(filas)} materias de {len({f[0] for f in filas})} programas; sin usar: {sorted(registro - {f[0] for f in filas})}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
