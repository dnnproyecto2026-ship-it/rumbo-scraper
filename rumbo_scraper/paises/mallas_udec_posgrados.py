"""Chile: subjects of the master's and doctoral degrees of Universidad de Concepción, from each programme's page on
postgrado.udec.cl. The page lists the subjects by kind; only the compulsory ones ("Básica") are taken: "Especialidad" and
"Complementaria" are pools to choose from. Thesis work, exams and internships are left out. No year or term is published.

Usage: python -m rumbo_scraper.paises.mallas_udec_posgrados PAGES_DIR BASE.txt OUT.tsv
PAGES_DIR has one <kind>_<id>.html per page and direcciones.txt (one address per line); BASE.txt, "code|programme|level|..." lines."""
import csv
import html
import re
import sys
import unicodedata
from pathlib import Path

from rumbo_scraper.paises import planes

CODIGO = "87"
NO_ES_MATERIA = re.compile(r"(?i)\b(tesis|tesina|examen|trabajo final|pasant[ií]a|pr[aá]ctica profesional|actividad (final )?de (grado|graduaci[oó]n)|"
                           r"proyecto de (grado|graduaci[oó]n)|trabajo de (grado|graduaci[oó]n)|electiv[oa]|optativ[oa])\b")
ROMANO = re.compile(r"\b(i{1,3}|iv|vi{0,3})(?=$|[:.,)])")
# page name (as clave() leaves it) -> the base's name, where they differ
OTRO_NOMBRE = {
    "doctorado ciencias ambientales": "doctorado ciencias ambientales mencion sistemas acuaticos continentales",
    "doctorado ciencias mencion manejo recursos acuaticos": "doctorado ciencias mencion manejo recursos acuaticos renovables",
    "magister gestion integrada medio ambiente riesgos laborales rse":
        "magister gestion integrada medio ambiente riesgos laborales responsabilidad social empresarial",
    "magister innovacion ensenanza aprendizaje evaluacion i": "magister innovacion ensenanza aprendizaje evaluacion ingles",
    "magister gestion arquitectura resiliente": "magister gestion arquitectura resiliente para reduccion riesgo desastre",
}


def clave(nombre: str) -> str:
    plano = "".join(c for c in unicodedata.normalize("NFD", nombre.lower()) if unicodedata.category(c) != "Mn")
    plano = re.sub(r"\s+-\s*(universidad de|u\. de|udec)\b.*$", "", plano.strip())
    return " ".join(p for p in re.findall(r"[a-z0-9]+", plano) if p not in ("con", "en", "de", "la", "las", "los", "el", "y", "e", "del"))


def materia(texto: str) -> str:
    texto = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", texto)).split()).rstrip(".")
    texto = ROMANO.sub(lambda m: m[0].upper(), texto)
    return texto[:1].upper() + texto[1:]


def leer_pagina(pagina: str) -> tuple[str, list[str]]:
    """(programme name, its compulsory subjects)."""
    titulo = re.search(r"<title>(.*?)</title>", pagina, re.S)
    nombre = " ".join(html.unescape(titulo[1]).split("–")[0].split()) if titulo else ""
    materias: list[str] = []
    desde = pagina.find("Listado de asignaturas")
    for bloque in re.split(r"<h3[^>]*>", pagina[desde:])[1:] if desde > 0 else []:
        if "malla-api" not in bloque[:1500] or materia(bloque[:bloque.find("</h3>")]) != "Básica":
            continue
        for crudo in re.findall(r'<p class="text-sm font-semibold leading-snug[^>]*>(.*?)</p>', bloque, re.S):
            m = materia(crudo)
            if m and not NO_ES_MATERIA.search(m) and m not in materias:
                materias.append(m)
    return nombre, materias


def main() -> None:
    carpeta, base, salida = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    programas = {}
    for linea in base.read_text().splitlines():
        _, programa, nivel = linea.split("|")[:3]
        if nivel in ("maestria", "doctorado"):
            programas[clave(programa)] = (programa, nivel)
    filas, usados = [], {}
    for url in (carpeta / "direcciones.txt").read_text().split():
        tipo, numero = re.search(r"/([a-z]+)/(\d+)/", url).groups()
        nombre, materias = leer_pagina((carpeta / f"{tipo}_{numero}.html").read_text(errors="ignore"))
        k = OTRO_NOMBRE.get(clave(nombre), clave(nombre))
        destino = programas.get(k)
        if len(materias) < 3 or not destino or destino in usados:
            print("afuera:", tipo, numero, nombre, "|", len(materias), "básicas |",
                  "sin nombre en la base" if not destino else f"repetida de {usados[destino]}" if destino in usados else "pocas")
            continue
        usados[destino] = numero
        filas += [("CHL", CODIGO, *destino, "", "Básica", m, url) for m in materias]
    with open(salida, "w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(len(filas), "filas", len(usados), "programas; sin página:", sorted(p for p, _ in set(programas.values()) - set(usados)))


if __name__ == "__main__":
    main()
