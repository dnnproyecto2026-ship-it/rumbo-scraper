"""Plans of the Universidad Columbia del Paraguay, from its career pages.

Under "Plan de Estudio" each page has a button per semester or year ("Primer Semestre") followed by its subjects,
one per item or paragraph.
The electives, internships and the final work are left out.

    python -m rumbo_scraper.paises.mallas_columbia_py FOLDER OUT.tsv

FOLDER holds the pages as <number>_<address of the career>.html.
"""

from __future__ import annotations

import csv
import html
import re
import sys
from pathlib import Path

INSTITUCION = "universidad-columbia-del-paraguay"
ORDEN = {p: n for n, p in enumerate("primer segundo tercer cuarto quinto sexto s[eé]ptimo octavo noveno d[eé]cimo".split(), 1)}
UNDECIMO = {r"und[eé]cimo|d[eé]cimo ?primer": 11, r"duod[eé]cimo|d[eé]cimo ?segundo": 12}
FUERA = re.compile(r"(?i)^(\*|optativ[ao]|electiv[ao]|pasant[ií]a|tesis|tesina|trabajo (final|de grado|de conclusi[oó]n)|tutor[ií]a|internado|total|defensa|gabinete de (tesis|trabajo)|obs:|c: |proyecto final de carrera|otros talleres|taller en el [aá]rea elegida|seminario$|[a-zé]+ semestre$)")
SIN_MATERIAS = re.compile(r"(?i)^(pasant[ií]as?|extensi[oó]n universitaria)\b")
# "Packaging / T": the kind of class, after each name in Diseño Gráfico.
CLASE = re.compile(r" / (?:TFG|[TLC])(?: |$)")
# Page → programmes of the registry. The distance version of a career has its own page and is not told apart in the registry.
CARRERAS = {
    1: ("Administración de Empresas",),
    2: ("Arquitectura",),
    4: ("Licenciatura en Cinematografía",),
    5: ("Marketing", "Licenciatura en Marketing"),
    8: ("Ciencias Veterinaria",),
    10: ("Ingeniería Agronómica",),
    11: ("Contaduría Publica",),
    13: ("Diseño Grafico",),
    14: ("Ingeniería Comercial",),
    18: ("Ingeniería en Informática",),
    19: ("Ingeniería en Marketing", "Ingeniería Marketing"),
    20: ("Turismo y Hotelería", "Licenciatura en Turismo y Hotelería"),
    21: ("Medicina",),
}


def anio(titulo: str) -> int:
    """Year a heading names ("Tercer Semestre", "Segundo Año"); 0 if it names none."""
    for formas in (UNDECIMO, ORDEN):
        for forma, numero in formas.items():
            if m := re.match(rf"(?i)(?:{forma})o? (semestre|año)$", titulo):
                return numero if m[1].lower() == "año" else (numero + 1) // 2
    return 0


def malla(pagina: str) -> list[tuple[int, str]]:
    """Year and name of each subject; ValueError if a heading of the plan is not understood."""
    plan = pagina.partition("Plan de Estudio</h2>")[2]
    plan = plan.split("<h2", 1)[0]
    salida: list[tuple[int, str]] = []
    for bloque in plan.split('class="container-button-tabs"')[1:]:
        titulo = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", bloque[1:].split("</div>", 1)[0])).split())
        if SIN_MATERIAS.match(titulo):
            continue
        numero = anio(titulo)
        if not numero:
            raise ValueError(titulo)
        cuerpo = re.sub(r"<(?:br|/?p|/?li|/?div|/?ul)\b[^>]*>", "\n", " ".join(bloque.partition("</div>")[2].split()))
        for punto in re.sub(r"<[^>]*>|<[^>]*$", "", cuerpo).split("\n"):
            if punto.strip().startswith("*"):  # the notes, and the electives listed after them
                break
            punto = CLASE.sub("", punto.rstrip())
            nombre = " ".join(html.unescape(punto).split()).strip(" .-–•·")
            if nombre and not FUERA.match(nombre):
                salida.append((numero, nombre))
    return list(dict.fromkeys(salida))


def main(argv: list[str]) -> int:
    carpeta, destino = argv
    filas = []
    for archivo in sorted(Path(carpeta).glob("*.html"), key=lambda a: int(a.stem.split("_")[0])):
        numero, direccion = archivo.stem.split("_", 1)
        try:
            plan = malla(archivo.read_text(encoding="utf-8", errors="ignore"))
        except ValueError as error:
            print(archivo.stem, "encabezado sin entender:", error)
            continue
        programas = CARRERAS.get(int(numero), ())
        print(archivo.stem, len(plan), [sum(s == n for s, _ in plan) for n in range(1, 7)], "" if programas else "afuera")
        for programa in programas:
            url = f"https://www.columbia.edu.py/carrera/{numero}/{direccion}"
            filas += [["PRY", INSTITUCION, programa, "grado", s, "", m, url] for s, m in plan]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        hoja = csv.writer(fh, delimiter="\t", lineterminator="\n")
        hoja.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        hoja.writerows(filas)
    print(len(filas), "filas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
