"""Plans of studies of Universidad Peruana Cayetano Heredia (Peru, SUNEDU 14), printed on each career's page.

    python -m rumbo_scraper.paises.mallas_upch SALIDA.tsv

writes the rows `planes cargar` reads. Each page of cayetano.edu.pe/pregrado/carreras/<carrera>/ has a "Malla Curricular"
with a card per cycle ("CICLO", the number, "Plan de estudios: Primer año", the courses in capitals with the way they are
taught in brackets: "(P)", "(SP)", "(NP)"). Left out: the elective slots ("ASIGNATURA ELECTIVA I"), the courses of a mention
("Cursos de la Mención en Salud", printed under the card of the common plan) and the pages "PGE" (the same career for people
with work experience, with a shorter plan: the registry has one programme for both). The number of courses is printed next
to the one SUNEDU registers, as a check.
"""
from __future__ import annotations

import csv
import html
import re
import sys
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_peru import _bajar
from rumbo_scraper.verificacion import plano

SITIO = "https://cayetano.edu.pe/pregrado/carreras/"
CODIGO = "14"
# page -> the programme as the registry names it.
PROGRAMAS = {
    "administracion": "Carrera Profesional de Administración",
    "administracion-en-salud": "Carrera Profesional de Administración en Salud",
    "biologia": "Carrera Profesional de Biología",
    "educacion": "Carrera Profesional de Educación",
    "educacion-inicial": "Carrera Profesional de Educación Inicial",
    "educacion-primaria": "Carrera Profesional de Educación Primaria",
    "enfermeria": "Carrera Profesional de Enfermería",
    "estomatologia": "Carrera Profesional de Estomatología",
    "farmacia-y-bioquimica": "Carrera Profesional de Farmacia y Bioquímica",
    "ingenieria-ambiental": "Carrera Profesional de Ingeniería Ambiental",
    "ingenieria-biomedica": "Carrera Profesional de Ingeniería Biomédica",
    "ingenieria-industrial": "Carrera Profesional de Ingeniería Industrial",
    "ingenieria-informatica": "Carrera de Ingeniería Informática",
    "laboratorio-clinico-y-anatomia-patologica":
        "Carrera Profesional de Tecnología Médica en la Especialidad de Laboratorio Clínico y Anatomía Patológica",
    "medicina-veterinaria-y-zootecnia": "Carrera Profesional de Medicina Veterinaria y Zootecnia",
    "nutricion": "Carrera Profesional de Nutrición",
    "psicologia": "Carrera Profesional de Psicología",
    "quimica": "Carrera Profesional de Química",
    "radiologia": "Carrera Profesional de Tecnología Médica en la Especialidad de Radiología",
    "salud-publica-y-salud-global": "Carrera Profesional de Salud Pública y Salud Global",
    "terapia-fisica-y-rehabilitacion": "Carrera Profesional de Tecnología Médica en la Especialidad de Terapia Física y Rehabilitación",
    "terapia-ocupacional": "Carrera Profesional de Tecnología Médica en la Especialidad de Terapia Ocupacional",
}
_ELECTIVA = re.compile(r"\bELECTIV[OA]S?\b|^ASIGNATURA DE ESPECIALIDAD\b", re.I)
# Printed alone where the page lost the first words of the name (Nutrición, cycle 6): not a course.
_SUELTAS = {"GENERAL"}
# Misprints of the page, written right: these wait for the user to accept the name (`planes cargar --aceptados`).
CORREGIDAS = {"Tecnología en diagnósticopor imágenes con radiaciones no ionizantes – resonancia magnética":
              "Tecnología en diagnóstico por imágenes con radiaciones no ionizantes – resonancia magnética"}
_MODO = re.compile(r"\s*\((P|SP|NP|AD|virtual|semi ?presencial)\)\s*$", re.I)
_UNION = re.compile(r"\b(Y|E|DE|DEL|LA|LAS|LOS|EL|A|EN|PARA|CON|AL)$", re.I)
# A cycle's heading ("CICLO<br><strong>3</strong>", "CICLO 2", "3.° CICLO:"), a list item, the heading of a mention's
# courses and the end of the grid, in the order the page prints them.
_PIEZA = re.compile(r"CICLO\s*(?:<[^>]+>\s*)*(\d+)\s*<|>\s*(\d+)\.?\s*°\s*CICLO\b|<li[^>]*>(.*?)</li>|(Cursos de (?:la )?Menci|Ver asignaturas por área|Especialidad:)|"
                    r"(Malla curricular sujeta|Campo laboral)", re.S | re.I)


def _texto(trozo: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", trozo)).split())


def ciclos_de(pagina: str) -> dict[int, list[str]]:
    """{cycle: courses} of the page's grid, or {} when the cycles are not 1, 2, 3... in a row. A course the page splits in two
    list items ("BIOQUÍMICA Y BIOLOGÍA", "MOLECULAR (P)") is put together: the first part has no "(P)" and ends in a word
    that cannot end a name, or nearly every other course of the page has its "(P)"."""
    ciclos: list[tuple[int, list[str]]] = []
    mencion = False
    for m in _PIEZA.finditer(pagina):
        numero = m[1] or m[2]
        if numero:
            ciclos.append((int(numero), []))
            mencion = False
        elif not ciclos:
            continue
        elif m[5]:
            break
        elif m[4]:
            mencion = True
        elif not mencion:
            ciclos[-1][1].append(_texto(m[3]))
    todos = [x for _, items in ciclos for x in items]
    # A page that marks nearly every course with "(P)": an item without it is the first half of a name.
    marcada = bool(todos) and sum(bool(_MODO.search(x)) for x in todos) >= 0.9 * len(todos)
    juntos = []
    for n, items in ciclos:
        cursos: list[str] = []
        for item in items:
            previo = cursos[-1] if cursos else ""
            if previo and not _MODO.search(previo) and (marcada or _UNION.search(previo)):
                cursos[-1] = previo + " " + item
            elif item:
                cursos.append(item)
        juntos.append((n, cursos))
    numeros = [n for n, _ in juntos]
    return dict(juntos) if numeros and numeros == list(range(1, len(numeros) + 1)) and all(ms for _, ms in juntos) else {}


def escribir(destino: Path) -> None:
    base = {}
    for renglon in planes._psql("select programa, nivel, coalesce(substring(observaciones from '([0-9]+) cursos'), ''), tiene_plan "
                                f"from paises_programas where pais = 'PER' and codigo_institucion = '{CODIGO}';").splitlines():
        programa, nivel, cursos, tiene = renglon.split("\t")
        base[programa] = (nivel, cursos, tiene == "t")
    filas = []
    for tramo, programa in PROGRAMAS.items():
        url = SITIO + tramo + "/"
        ciclos = ciclos_de(_bajar(url))
        nivel, cursos, tiene = base.get(programa, ("", "", False))
        vistas: list[str] = []
        for n, materias in ciclos.items():
            for materia in materias:
                limpia = _MODO.sub("", materia).strip()
                if _ELECTIVA.search(limpia) or limpia.upper() in _SUELTAS or plano(limpia) in map(plano, vistas):
                    continue
                vistas.append(limpia)
                filas_programa = ["PER", CODIGO, programa, nivel, (n + 1) // 2, f"ciclo {n}", CORREGIDAS.get(limpia, con_acentos(limpia) if limpia.isupper() else limpia), url]
                if nivel and not tiene:
                    filas.append(filas_programa)
        aviso = "NO ESTÁ EN LA BASE" if not nivel else ("ya tiene plan" if tiene else "")
        print(f"{tramo[:45]:45} {len(ciclos):2} ciclos {len(vistas):3} cursos (SUNEDU {cursos or '?':>3}) {aviso}")
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
