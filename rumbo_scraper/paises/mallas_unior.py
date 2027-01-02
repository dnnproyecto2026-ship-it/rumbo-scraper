"""Bolivia: Universidad Privada de Oruro, whose career pages list the plan as text: "Primer Semestre" (in Derecho, "Primer Año") and its subjects.

Optional subjects and the closing "Taller de Grado" are left out. A misprint is corrected (`ERRATAS`). The internship that follows the last semester of Medicina and Odontología
goes in the year after it. Enfermería is not taken: the page has the licenciatura and the registry holds only the técnico superior.

    python -m rumbo_scraper.paises.mallas_unior SALIDA.tsv
"""
import csv
import html
import re
import sys

from rumbo_scraper.paises import planes

CODIGO = "universidad-privada-de-oruro"
SITIO = "https://www.unior.edu.bo/carreras/"
CARRERAS = {"Administración de Empresas": "administracion-empresas", "Auditoría": "auditoria", "Derecho": "derecho",
            "Ingeniería de Sistemas": "ingenieria-de-sistemas", "Medicina": "medicina", "Odontología": "odontologia"}
ORDINALES = ["primer", "segundo", "tercer", "cuarto", "quinto", "sexto", "séptimo", "octavo", "noveno", "décimo"]
ETAPA = re.compile(r"<h3[^>]*>\s*([^<]+?)\s*</h3>\s*<ul[^>]*>(.*?)</ul>", re.S)
ERRATAS = {"Derecho del Trabajo y Segurida Social": "Derecho del Trabajo y Seguridad Social"}
FUERA = re.compile(r"(?i)(materia )?(optativas?|electivas?)\b|taller de grado$")


def leer(programa: str, url: str, pagina: str) -> list[tuple]:
    inicio = pagina.find("Plan de Estudios")
    salida, vistos, numero, anio = [], set(), 0, 0
    for titulo, lista in ETAPA.findall(html.unescape(pagina[inicio:])) if inicio >= 0 else []:
        ordinal, _, unidad = titulo.lower().partition(" ")
        if ordinal in ORDINALES and unidad in ("semestre", "año"):
            numero += 1
            if ORDINALES.index(ordinal) + 1 != numero:
                raise ValueError(f"{programa}: {titulo} en el lugar {numero}")
            anio, periodo = (numero, "") if unidad == "año" else ((numero + 1) // 2, f"semestre {numero}")
        elif titulo.lower().startswith("internado"):
            anio, periodo = anio + 1 if numero % 2 == 0 else anio, "internado"
        elif titulo.lower() == "taller de grado":
            continue
        else:
            break
        for nombre in (" ".join(re.sub(r"<[^>]+>", "", n).split()) for n in re.findall(r"<li[^>]*>(.*?)</li>", lista, re.S)):
            if FUERA.match(nombre):
                continue
            nombre = ERRATAS.get(nombre, nombre)
            if nombre.lower() in vistos:
                raise ValueError(f"{programa}: repetida {nombre}")
            vistos.add(nombre.lower())
            salida.append(("BOL", CODIGO, programa, "grado", anio, periodo, nombre, url))
    if not salida:
        raise ValueError(f"{programa}: sin plan")
    return salida


def filas() -> list[tuple]:
    todas = []
    for programa, pagina in CARRERAS.items():
        url = SITIO + pagina
        try:
            todas += leer(programa, url, planes.descargar(url).read_text(encoding="utf-8", errors="replace"))
        except ValueError as error:
            print("afuera:", error, file=sys.stderr)
    return todas


def main() -> None:
    hechas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(hechas)
    print(len(hechas), "filas,", len({f[1:4] for f in hechas}), "programas")


if __name__ == "__main__":
    main()
