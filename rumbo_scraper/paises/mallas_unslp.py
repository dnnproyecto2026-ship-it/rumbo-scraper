"""Bolivia: Universidad Nuestra Señora de La Paz. Each career's page has its plan as tables with a column per semester
("1° Semestre" ... "5° Semestre", then "6° Semestre" ...). Electives are left out; Ciencias Políticas has a plan per mention, and only the
subjects both have in the same semester are kept.

    python -m rumbo_scraper.paises.mallas_unslp SALIDA.tsv
"""
import csv
import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from rumbo_scraper.paises import planes

UNSLP = "universidad-nuestra-senora-de-la-paz"
SITIO = "https://unslp.edu.bo/facultades/"
SOCIALES, SALUD, INGENIERIA, DISENO = "ciencias-sociales-y-administrativas/", "medicina/", "ingenieria/", "arquitectura-y-diseno/"

# page: (programme, level) in the registry
CARRERAS = {
    SOCIALES + "derecho": ("Derecho", "grado"),
    SOCIALES + "economia": ("Economía", "grado"),
    SOCIALES + "ciencias-politicas": ("Ciencias Políticas", "grado"),
    SOCIALES + "ingenieria-comercial": ("Ingeniería Comercial", "grado"),
    SOCIALES + "administracion-de-empresas": ("Administración", "grado"),
    SOCIALES + "comunicacion-publicitaria": ("Comunicación Publicitaria", "grado"),
    SOCIALES + "tecnico-superior-en-publicidad": ("Publicidad", "tecnicatura"),
    SOCIALES + "comercio-exterior": ("Comercio Exterior, Política y Administración Aduanera", "grado"),
    SALUD + "medicina": ("Medicina", "grado"),
    SALUD + "enfermeria": ("Enfermería", "grado"),
    SALUD + "fonoaudiologia": ("Fonoaudiología", "grado"),
    SALUD + "instrumentacion-quirurgica": ("Instrumentación Quirúrgica", "tecnicatura"),
    "odontologia/odontologia": ("Odontología", "grado"),
    INGENIERIA + "ingenieria-en-sistemas": ("Ingeniería de Sistemas", "grado"),
    INGENIERIA + "ingenieria-industrial-en-tecnologia-de-procesos": ("Ingeniería Industrial en Tecnología de Procesos", "grado"),
    INGENIERIA + "ingenieria-de-alimentos": ("Ingeniería de Alimentos", "grado"),
    INGENIERIA + "ingenieria-medio-ambiental": ("Ingeniería Medio Ambiental", "grado"),
    DISENO + "arquitectura-y-construcciones": ("Arquitectura y Construcciones", "grado"),
    DISENO + "diseno-y-decoracion-de-interiores": ("Diseño y Decoración de Interiores", "grado"),
}
SEMESTRE = re.compile(r"(\d+)\s*[°º]?\s*semestre", re.I)
PRACTICAS = re.compile(r"(\d+)\s*[°º]?\s*y\s*\d+\s*[°º]?\s*semestre\b.*", re.I)  # "9° y 10° Semestre – Internado Rotatorio"
RESIDENCIA = {"Enfermería Pediátrica"}  # a rotation of Enfermería's last year named as the subject of the seventh semester
ELECTIVA = re.compile(r"(materia )?(electiva|optativa)\b", re.I)


def tablas(pagina: str) -> list[dict[int, list[str]]]:
    """The plans of a page: {semester: subjects}. A new plan starts where a semester comes again."""
    pagina = re.sub(r"<(script|style)\b.*?</\1>", "", pagina, flags=re.S)
    hallados: list[dict[int, list[str]]] = []
    for tabla in re.findall(r"<table\b.*?</table>", pagina, re.S):
        columnas: dict[int, int] = {}
        for fila in re.findall(r"<tr\b.*?</tr>", tabla, re.S):
            celdas = [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", fila, re.S)]
            titulos = {i: int(m[1]) for i, c in enumerate(celdas) if (m := SEMESTRE.fullmatch(c) or PRACTICAS.fullmatch(c))}
            if titulos:
                columnas = titulos
                if not hallados or any(n in hallados[-1] for n in titulos.values()):
                    hallados.append({})
                hallados[-1].update({n: [] for n in titulos.values()})
                continue
            for i, celda in enumerate(celdas):
                if celda and i in columnas:
                    hallados[-1][columnas[i]].append(celda)
                elif celda and columnas:
                    raise ValueError(f"{celda!r} no está bajo ningún semestre")
    return hallados


def leer(programa: str, nivel: str, url: str, pagina: str) -> list[tuple]:
    planes_hallados = tablas(pagina)
    if not planes_hallados:
        raise ValueError(f"{programa}: sin plan")
    primero, *otros = planes_hallados
    if sorted(primero) != list(range(1, len(primero) + 1)):
        raise ValueError(f"{programa}: semestres {sorted(primero)}")
    salida, vistos = [], set()
    for numero in sorted(primero):
        for nombre in primero[numero]:
            if ELECTIVA.match(nombre) or not all(nombre in otro.get(numero, []) for otro in otros):
                continue
            if len(nombre) > 100:  # "Clínica de Especialidades I (Cirugía Bucal I, ...)": the name, without the list of what it covers
                nombre = nombre.split(" (")[0]
            if nombre.lower() in vistos:
                if numero == max(primero) and nombre in RESIDENCIA:
                    continue
                raise ValueError(f"{programa}: repetida {nombre}")
            vistos.add(nombre.lower())
            salida.append(("BOL", UNSLP, programa, nivel, (numero + 1) // 2, f"semestre {numero}", nombre, url))
    return salida


def filas() -> list[tuple]:
    def una(ruta):
        url = f"{SITIO}{ruta}/"
        try:
            return leer(*CARRERAS[ruta], url, planes.descargar(url).read_text(encoding="utf-8", errors="replace"))
        except ValueError as error:
            print("afuera:", error, file=sys.stderr)
            return []
    with ThreadPoolExecutor(3) as hilos:
        return [fila for plan in hilos.map(una, CARRERAS) for fila in plan]


def main() -> None:
    todas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(todas)
    print(len(todas), "filas,", len({f[2:4] for f in todas}), "programas")


if __name__ == "__main__":
    main()
