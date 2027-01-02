"""Bolivia: three universities whose career pages have the plan as text, semester by semester: Bethesda ("Semestre 1", then each subject
after its code), Cumbre ("1ER SEMESTRE", then a paragraph per subject with a dash) and Los Andes ("1° SEMESTRE", then a list). Electives
("Electiva 1") are left out, and names printed in capitals are put in small letters.

    python -m rumbo_scraper.paises.mallas_bo_paginas SALIDA.tsv
"""
import csv
import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from rumbo_scraper.database.exportar_catalogo import _materia_sin_mayusculas
from rumbo_scraper.paises import planes

BETHESDA, CUMBRE, ANDES = "universidad-bethesda", "universidad-privada-cumbre", "universidad-de-los-andes"

# (institution, programme in the registry, page); all of them "grado"
CARRERAS = [
    (BETHESDA, "Ingeniería Informática", "https://unibeth.edu.bo/carreras/ingenieria-informatica"),
    (BETHESDA, "Teología", "https://unibeth.edu.bo/carreras/teologia"),
    (BETHESDA, "Trabajo Social", "https://unibeth.edu.bo/carreras/trabajo-social"),
    (CUMBRE, "Administración de Empresas", "https://cumbre.edu.bo/administracion-de-empresas"),
    (CUMBRE, "Contaduría Pública", "https://cumbre.edu.bo/contaduria-publica"),
    (CUMBRE, "Derecho", "https://cumbre.edu.bo/derecho"),
    (CUMBRE, "Ingeniería Comercial", "https://cumbre.edu.bo/ingenieria-comercial"),
    (CUMBRE, "Ingeniería de Sistemas", "https://cumbre.edu.bo/ingenieria-de-sistemas"),
    (ANDES, "Administración de Empresas", "https://udelosandes.edu.bo/pregrado/la-paz/licenciatura/administracion-de-empresas"),
    (ANDES, "Derecho", "https://udelosandes.edu.bo/pregrado/la-paz/licenciatura/derecho"),
    (ANDES, "Gastronomía y Hotelería", "https://udelosandes.edu.bo/pregrado/la-paz/licenciatura/gastronomia-y-hoteleria"),
    (ANDES, "Ingeniería Comercial", "https://udelosandes.edu.bo/pregrado/la-paz/licenciatura/ingenieria-comercial"),
    (ANDES, "Ingeniería de Sistemas", "https://udelosandes.edu.bo/pregrado/la-paz/licenciatura/ingenieria-de-sistemas"),
    (ANDES, "Ingeniería en Mecánica Automotriz", "https://udelosandes.edu.bo/pregrado/la-paz/licenciatura/ingenieria-en-mecanica-automotriz"),
]
SEMESTRE = {
    BETHESDA: re.compile(r"<span[^>]*>Semestre (?:<!-- -->)?(\d+)</span>"),
    CUMBRE: re.compile(r"(?i)\b(\d)(?:er|do|to|mo|vo|no) semestre\s*</button>"),
    ANDES: re.compile(r"d_semestre\">\s*(\d+)° SEMESTRE\s*</div>"),
}
MATERIA = {
    BETHESDA: re.compile(r"<span[^>]*>[A-Z]{2,4}\s*\d{3}</span>(.*?)<span"),
    CUMBRE: re.compile(r"<p\b[^>]*>(.*?)</p>", re.S),
    ANDES: re.compile(r"<li>(.*?)</li>", re.S),
}
FIN = {BETHESDA: re.compile(r"</main>|<footer"), CUMBRE: re.compile(r"¿Quieres más información"), ANDES: re.compile(r"REGISTRO|<footer")}
ELECTIVA = re.compile(r"(?i)(materia )?(electiva|optativa)\b")


def limpio(celda: str) -> str:
    texto = html.unescape(re.sub(r"<[^>]+>", "", celda)).replace("\ufeff", "").replace("\u200b", "")
    texto = re.sub(r"(?<=\s)-(?=\w)", "", " ".join(texto.split()))  # "Elaboración y -Evaluación": a dash left inside
    return _materia_sin_mayusculas(texto.strip(" -–"))


def leer(codigo: str, programa: str, url: str, pagina: str) -> list[tuple]:
    pagina = re.sub(r"<(script|style|svg)\b.*?</\1>", "", pagina, flags=re.S)
    titulos = list(SEMESTRE[codigo].finditer(pagina))
    if [int(t[1]) for t in titulos] != list(range(1, len(titulos) + 1)) or not titulos:
        raise ValueError(f"{programa}: semestres {[t[1] for t in titulos]}")
    salida, vistos = [], set()
    for titulo, sigue in zip(titulos, titulos[1:] + [None]):
        final = FIN[codigo].search(pagina, titulo.end())
        tramo = pagina[titulo.end():sigue.start() if sigue else final.start() if final else len(pagina)]
        nombres = [n for n in map(limpio, MATERIA[codigo].findall(tramo)) if n and not SEMESTRE[codigo].search(n)]
        if not nombres:
            raise ValueError(f"{programa}: semestre {titulo[1]} vacío")
        for nombre in nombres:
            if ELECTIVA.match(nombre):
                continue
            if nombre.lower() in vistos:
                raise ValueError(f"{programa}: repetida {nombre}")
            vistos.add(nombre.lower())
            salida.append(("BOL", codigo, programa, "grado", (int(titulo[1]) + 1) // 2, f"semestre {titulo[1]}", nombre, url))
    return salida


def filas() -> list[tuple]:
    def una(carrera):
        try:
            return leer(*carrera, planes.descargar(carrera[2]).read_text(encoding="utf-8", errors="replace"))
        except ValueError as error:
            print("afuera:", carrera[0], error, file=sys.stderr)
            return []
    with ThreadPoolExecutor(3) as hilos:
        return [fila for plan in hilos.map(una, CARRERAS) for fila in plan]


def main() -> None:
    todas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(todas)
    print(len(todas), "filas,", len({f[1:4] for f in todas}), "programas")


if __name__ == "__main__":
    main()
