"""Plans of studies that two Peruvian universities print as text on each career's page.

* Universidad Tecnológica del Perú (SUNEDU 65): "Ciclo", "1", its subjects, "Ciclo", "2"...
* Universidad Continental (SUNEDU 67), page "plan-de-estudios/": "01", then "•", subject, "C.3" for each one.

    python -m rumbo_scraper.paises.mallas_peru SALIDA.tsv

writes the rows `planes cargar` reads. A page joins a program only if the name in its address is the program's (`mallas_web.clave`); a grid
with a cycle missing, empty or printed twice (two grids on one page) is not taken.
"""
from __future__ import annotations

import csv
import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_web import clave

_FIN_UTP = re.compile(r"^(¿Por qué|Ver brochure|Descargar malla)", re.I)


def lineas(pagina: str) -> list[str]:
    pagina = re.sub(r"<(script|style)\b.*?</\1>", " ", pagina, flags=re.S | re.I)
    return [" ".join(x.split()) for x in html.unescape(re.sub(r"<[^>]+>", "\n", pagina)).split("\n") if x.strip()]


def _entera(ciclos: list[tuple[int, list[str]]]) -> dict[int, list[str]]:
    numeros = [n for n, _ in ciclos]
    return dict(ciclos) if numeros and numeros == list(range(1, len(numeros) + 1)) and all(ms for _, ms in ciclos) else {}


def malla_utp(renglones: list[str]) -> dict[int, list[str]]:
    ciclos: list[tuple[int, list[str]]] = []
    i = next((i for i, x in enumerate(renglones) if x == "Ciclo" and renglones[i + 1:i + 2] == ["1"]), len(renglones))
    while i < len(renglones) and not _FIN_UTP.match(renglones[i]):
        if renglones[i] == "Ciclo" and i + 1 < len(renglones) and renglones[i + 1].isdigit():
            ciclos.append((int(renglones[i + 1]), []))
            i += 1
        else:
            ciclos[-1][1].append(renglones[i])
        i += 1
    return _entera(ciclos)


def malla_continental(renglones: list[str]) -> dict[int, list[str]]:
    ciclos: list[tuple[int, list[str]]] = []
    i = next((i for i, x in enumerate(renglones) if x == "01"), len(renglones))
    while i < len(renglones):
        if re.fullmatch(r"\d\d", renglones[i]):
            ciclos.append((int(renglones[i]), []))
        elif renglones[i] == "•" and re.fullmatch(r"C\. ?\d*", (renglones[i + 2:i + 3] or [""])[0]):
            ciclos[-1][1].append(renglones[i + 1])
            i += 2
        elif not re.match(r"Total de$|créditos \d+$", renglones[i]):
            break
        i += 1
    return _entera(ciclos)


SITIOS = {
    "65": ("https://www.utp.edu.pe/pregrado", r'href="(/pregrado/facultad-[^"/#?]+/[^"/#?]+)"',
           "https://www.utp.edu.pe{}", malla_utp),
    "67": ("https://ucontinental.edu.pe/carrera/", r'href="(/carrera/[a-z0-9-]+/)"',
           "https://ucontinental.edu.pe{}plan-de-estudios/", malla_continental),
}

# The same career, with words its address leaves out.
MISMO_PROGRAMA = {
    ("65", "laboratorio-clinico-y-anatomia-patologica"): "Tecnología Médica en Laboratorio Clínico y Anatomía Patológica",
    ("65", "terapia-fisica-y-rehabilitacion"): "Tecnología Médica en Terapia Física y Rehabilitación",
    ("67", "contabilidad"): "Contabilidad y Finanzas",
    ("67", "educacion-innovacion-aprendizaje-digital"): "Educación con Especialidad en Innovación y Aprendizaje Digital",
    ("67", "tecnologia-medica-laboratorio-clinico-y-anatomia-patologica"):
        "Tecnología Médica-Especialidad en Laboratorio Clínico y Anatomía Patológica",
    ("67", "tecnologia-medica-radiologia"): "Tecnología Médica con especialidad en Radiología",
}


def _bajar(url: str) -> str:
    try:
        return planes.descargar(url).read_text(errors="ignore")
    except Exception as error:  # one page that fails does not stop the others: it is reported as having no grid
        print(f"no se pudo leer {url}: {str(error)[:80]}", file=sys.stderr)
        return ""


def escribir(destino: Path) -> None:
    filas = []
    for codigo, (indice, patron, plantilla, leer) in SITIOS.items():
        base: dict[str, list[list[str]]] = {}
        for renglon in planes._psql(f"select distinct programa, nivel from paises_programas where pais='PER' and "
                                    f"codigo_institucion='{codigo}' and nivel='grado' and not tiene_plan;").splitlines():
            if renglon:
                programa, nivel = renglon.split("\t")
                base.setdefault(clave(programa), []).append([programa, nivel])
        urls = [plantilla.format(x) for x in sorted(set(re.findall(patron, _bajar(indice))))]
        with ThreadPoolExecutor(4) as hilos:
            paginas = list(hilos.map(_bajar, urls))
        for url, pagina in zip(urls, paginas):
            tramo = re.sub(r"/plan-de-estudios/$", "", url).rstrip("/").rsplit("/", 1)[-1]
            nombre = MISMO_PROGRAMA.get((codigo, tramo), tramo.replace("-", " "))
            ciclos = leer(lineas(pagina))
            destinos = base.pop(clave(nombre), []) if ciclos else []
            print(f"{codigo} {nombre[-60:]:60} {len(ciclos):2} ciclos {sum(map(len, ciclos.values())):3} mat"
                  f" -> {len(destinos)} prog")
            filas += [["PER", codigo, programa, nivel, (n + 1) // 2, f"ciclo {n}", m, url]
                      for programa, nivel in destinos for n, ms in ciclos.items() for m in ms]
        print(f"{codigo} sin página: " + "; ".join(sorted(p for ps in base.values() for p, _ in ps)))
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
