"""Planes de la Universidad ORT Uruguay, de la página «Materias y plan de estudios» de cada carrera.

La página repite «1.er semestre», «2.° semestre»… y debajo una ficha por materia (`content-title`).
Las materias en negrita de Diseño de Interiores son las del título intermedio, según aclara la propia página.
Las facultades de Ingeniería y de Diseño (fi. y fd.ort.edu.uy) rechazan la lectura automática: no se leen.
"""
import csv
import html
import re
import sys

from rumbo_scraper.paises import planes

INSTITUCION = "universidad-ort-uruguay"
_PIEZA = re.compile(
    r"<h2[^>]*>\s*(?P<sem>\d{1,2})\s*\.?\s*(?:<sup>)?\s*(?:er|do|to|°|º|\.)*\s*(?:</sup>)?\s*[°º]?\s*semestre\s*</h2>"
    r'|class="content-title\d+">\s*<h2[^>]*>(?P<mat>.*?)</h2>', re.S | re.I)
# Huecos que se llenan a elección y fichas que no son materias.
_NO_MATERIA = re.compile(r"(?i)^(materias?\s+)?(electivas?|optativas?)\b|\bo electiva\b|^semestre internacional|^doble titulaci|^semanas internacionales|^acuerdos de|^aclara|^t[ií]tulo |^requisitos|^materias? electiv")


def semestres_de(pagina: str) -> int:
    return max((int(m["sem"]) for m in _PIEZA.finditer(pagina) if m["sem"]), default=0)


def materias(pagina: str, solo_negrita: bool = False) -> list[tuple[int, str]]:
    """[(semestre, materia)] en el orden de la página."""
    pagina = re.sub(r"<(script|style)\b.*?</\1>|<!--.*?-->", "", pagina, flags=re.S)
    semestre, salida, vistas = 0, [], set()
    for m in _PIEZA.finditer(pagina):
        if m["sem"]:
            if int(m["sem"]) != semestre + 1:
                raise ValueError(f"después del semestre {semestre} viene el {m['sem']}")
            semestre = int(m["sem"])
            continue
        nombre = " ".join(html.unescape(re.sub(r"<[^>]+>", "", m["mat"])).split()).rstrip(" *").strip()
        if not semestre or not nombre or _NO_MATERIA.search(nombre) or nombre in vistas:
            continue
        if solo_negrita and not re.search(r"<(b|strong)\b", m["mat"]):
            continue
        vistas.add(nombre)
        salida.append((semestre, nombre))
    return salida


def filas(pagina: str, programa: str, nivel: str, url: str, semestres: int, solo_negrita: bool = False) -> list[tuple]:
    plan = materias(pagina, solo_negrita)
    ultimo = max((s for s, _ in plan), default=0)
    if ultimo != semestres or (not solo_negrita and semestres_de(pagina) != semestres):
        raise ValueError(f"{programa}: llega al semestre {ultimo}, se esperaban {semestres}")
    return [("URY", INSTITUCION, programa, nivel, (s + 1) // 2, f"semestre {s}", n, url) for s, n in plan]


_TITULO = re.compile(
    r'class="content-title\d+">\s*<h2[^>]*>(?P<mat>.*?)</h2>|<h(?P<nivel>[23])[^>]*>(?P<tit>.*?)</h(?P=nivel)>', re.S)


def materias_posgrado(pagina: str) -> list[tuple[int, str, str]]:
    """[(año, período, materia)] de un posgrado.

    Los de la escuela de negocios se dictan por trimestres («Abril-Junio»): de ellos se toma solo el año.
    Dos diplomas de Arquitectura no usan fichas: listan las materias como subtítulos de «Módulo 1», «Módulo 2»…
    Quedan afuera los cursos nivelatorios, las actividades opcionales y las electivas (sus listas no son fichas).
    """
    pagina = re.sub(r"<(script|style)\b.*?</\1>|<!--.*?-->", "", pagina, flags=re.S)
    anio, periodo, saltar, modulos, salida, vistas = 1, "", False, False, [], set()
    for m in _TITULO.finditer(pagina):
        es_ficha = m["mat"] is not None
        texto = " ".join(html.unescape(re.sub(r"<[^>]+>", "", m["mat"] if es_ficha else m["tit"])).split())
        if texto.startswith(("Título final", "Solicitá más", "Listado de electivas")):
            break
        if not es_ficha:
            if a := re.match(r"(\d)\s*\.\s*(?:er|do|to|°|º)\s+año", texto):
                anio, periodo, saltar = int(a[1]), "", False
            elif a := re.match(r"(?:(\d)\s*\.\s*(?:er|do|to|°|º)\s+semestre|semestre (\d))$", texto, re.I):
                n = int(a[1] or a[2])
                anio, periodo, saltar = (n + 1) // 2, f"semestre {n}", False
            elif a := re.match(r"Módulo (\d)$", texto):
                periodo, modulos = f"módulo {a[1]}", True
            elif modulos and m["nivel"] == "3":
                es_ficha, texto = True, re.sub(r"^\d+\.\s*", "", texto)
            elif re.search(r"(?i)nivelatorio|electivas sugeridas", texto):
                saltar = True
            elif re.match(r"(?i)(enero|febrero|marzo|abril|ma?yo|junio|julio|agosto|setiembre|octubre|diciembre)\b", texto):
                saltar = False
        if not es_ficha or saltar:
            continue
        nombre = re.sub(r"\s*\(materia intensiva\)$", "", texto)
        if not nombre or _NO_MATERIA.search(nombre) or "(opcional)" in nombre or nombre in vistas:
            continue
        vistas.add(nombre)
        salida.append((anio, periodo, nombre))
    return salida


def filas_posgrado(pagina: str, programa: str, nivel: str, url: str, anios: int) -> list[tuple]:
    plan = materias_posgrado(pagina)
    if sorted({a for a, _, _ in plan}) != list(range(1, anios + 1)):
        raise ValueError(f"{programa}: años {sorted({a for a, _, _ in plan})}, se esperaban {anios}")
    return [("URY", INSTITUCION, programa, nivel, a, p, n, url) for a, p, n in plan]


def main(lista: str, destino: str) -> None:
    """`lista`: programa, nivel, semestres (años en los posgrados), dirección y «negrita» (opcional), separados por tabulaciones."""
    with open(destino, "w", newline="", encoding="utf-8") as salida:
        escritor = csv.writer(salida, delimiter="\t")
        escritor.writerow(planes.COLUMNAS)
        for linea in open(lista, encoding="utf-8"):
            programa, nivel, semestres, url, *resto = linea.rstrip("\n").split("\t")
            pagina = open(planes.descargar(url), encoding="utf-8", errors="replace").read()
            if nivel in ("grado", "tecnicatura"):
                plan = filas(pagina, programa, nivel, url, int(semestres), "negrita" in resto)
            else:
                plan = filas_posgrado(pagina, programa, nivel, url, int(semestres))
            escritor.writerows(plan)
            print(f"{programa}: {len(plan)} materias", file=sys.stderr)


if __name__ == "__main__":
    main(*sys.argv[1:3])
