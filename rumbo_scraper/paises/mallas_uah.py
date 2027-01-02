"""Plans of studies of Universidad Alberto Hurtado (Chile), from the grid PDF each career's admission page links.

    python -m rumbo_scraper.paises.mallas_uah SALIDA.tsv

writes the rows `planes cargar` reads. A career's page is admision.uahurtado.cl/carreras/<career>/ and links a one-page
PDF made by the university's "Generador de mallas curriculares": a box "Nº Sem" heads each column and a box below it holds
each subject. A grid is taken only if its headings run 1..N, every column has subjects, every box sits in one column and
no upright word inside the grid lies outside a box, except the band "Perfil Intermedio / Evaluación de Perfil Intermedio".
Subjects marked with asterisks belong to one specialization of the career (the legend says which): the registry has one
programme for all of them, so only the common subjects are loaded, as was decided for the menciones of the UTO (27/12).
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar

SITIO = "https://admision.uahurtado.cl"
CODIGO = "69"
SUBIDAS = f"{SITIO}/wp-content/uploads/2023/03/"
# The grid PDF -> the programme as the registry names it (all of level "grado"). The page of each career links its PDF.
MALLAS = {
    "01-licenciatura-en-teoria-e-historia-del-arte.pdf": "LICENCIATURA EN TEORIA E HISTORIA DEL ARTE",
    "02-licenciatura-en-filosofia.pdf": "LICENCIATURA EN FILOSOFIA",
    "03-licenciatura-en-historia.pdf": "LICENCIATURA EN HISTORIA",
    "04-licenciatura-en-lengua-y-literatura.pdf": "LICENCIATURA EN LENGUA Y LITERATURA",
    "05-administracion-publica.pdf": "ADMINISTRACION PUBLICA",
    "06-antropologia.pdf": "ANTROPOLOGIA",
    "07-arqueologia.pdf": "ARQUEOLOGIA",
    "08-geografia.pdf": "GEOGRAFIA",
    "09-ciencia-politica-y-relaciones-internacionales.pdf": "CIENCIA POLITICA Y RELACIONES INTERNACIONALES",
    "10-periodismo.pdf": "PERIODISMO",
    "11-sociologia.pdf": "SOCIOLOGIA",
    "12-trabajo-social.pdf": "TRABAJO SOCIAL",
    "14-educacion-parvularia.pdf": "EDUCACION PARVULARIA",
    # ten semesters: the five-year programme, not the 4.5-year one of the same name without "EN EDUCACION MEDIA"
    "16-pedagogia-en-biologia-y-ciencias-naturales-en-educacion-media.pdf": "PEDAGOGIA EN BIOLOGIA Y CIENCIAS NATURALES EN EDUCACION MEDIA",
    "17-pedagogia-en-educacion-diferencial-mencion-dificultades-del-aprendizaje-escolar.pdf":
        "PEDAGOGIA EN EDUCACION DIFERENCIAL MENCION DIFICULTADES DEL APRENDIZAJE ESCOLAR",
    "18-pedagogia-en-ingles.pdf": "PEDAGOGIA EN INGLES",
    "19-pedagogia-en-matematica.pdf": "PEDAGOGIA EN MATEMATICA",
    "20-pedagogia-en-lengua-castellana-y-comunicacion.pdf": "PEDAGOGIA EN LENGUA CASTELLANA Y COMUNICACION",
    "21-pedagogia-en-filosofia.pdf": "PEDAGOGIA EN FILOSOFIA",
    "22-pedagogia-en-historia-y-ciencias-sociales.pdf": "PEDAGOGIA EN HISTORIA Y CIENCIAS SOCIALES",
    "23-pedagogia-en-musica.pdf": "PEDAGOGIA EN MUSICA",
    "24-pedagogia-en-artes-visuales.pdf": "PEDAGOGIA EN ARTES VISUALES",
}
# Left out: Pedagogía en Educación Básica (one grid for four menciones, the boxes of each outside the columns), and the
# careers whose PDF is not made by the generator (Derecho, Psicología, the engineerings, Contador, the Interpretaciones,
# the Bachilleratos, the online and continuity programmes): another layout, for another reader.
ENCABEZADO = re.compile(r"(\d+)º Sem")
BANDAS = ("Perfil Intermedio / Evaluación de Perfil Intermedio", "Evaluación de Perfil Intermedio", "Perfil Intermedio")


def _cajas(pagina) -> list[tuple[float, float, float, float]]:
    vistas: list[tuple[float, float, float, float]] = []
    for f in pagina.rects + pagina.curves:
        caja = (f["x0"], f["top"], f["x1"], f["bottom"])
        if 60 < caja[2] - caja[0] < 200 and 12 < caja[3] - caja[1] < 140 \
                and not any(all(abs(a - b) < 2 for a, b in zip(caja, v)) for v in vistas):
            vistas.append(caja)
    return [c for c in vistas if not any(o != c and c[0] - 1 <= o[0] and o[2] <= c[2] + 1 and c[1] - 1 <= o[1]
                                         and o[3] <= c[3] + 1 for o in vistas)]


def _dentro(palabra, caja, margen: float = 1) -> bool:
    return caja[0] - margen <= palabra["x0"] and palabra["x1"] <= caja[2] + margen \
        and caja[1] - margen <= palabra["top"] and palabra["bottom"] <= caja[3] + margen


def malla(pagina) -> tuple[dict[int, list[str]], str]:
    """The grid's subjects by semester, or ({}, why it was not taken)."""
    cajas = _cajas(pagina)
    textos = {c: " ".join((pagina.crop(c).extract_text() or "").split()) for c in cajas}
    encabezados = sorted(((c[0] + c[2]) / 2, int(m[1]), c[3]) for c, t in textos.items() if (m := ENCABEZADO.fullmatch(t)))
    if len(encabezados) < 2 or [n for _, n, _ in encabezados] != list(range(1, len(encabezados) + 1)):
        return {}, "sin encabezados N° Sem"
    centros = [x for x, _, _ in encabezados]
    arriba = max(b for _, _, b in encabezados)
    paso = min(b - a for a, b in zip(centros, centros[1:]))
    materias = [c for c in cajas if c[1] > arriba - 1 and not ENCABEZADO.fullmatch(textos[c])]
    if not materias:
        return {}, "sin cajas"
    abajo = max(c[3] for c in materias)
    izquierda, derecha = centros[0] - paso / 2, centros[-1] + paso / 2
    sueltas = " ".join(p["text"] for p in pagina.extract_words() if p["upright"] and arriba < p["top"] < abajo
                       and izquierda < (p["x0"] + p["x1"]) / 2 < derecha and not any(_dentro(p, c) for c in cajas))
    for banda in BANDAS:
        sueltas = sueltas.replace(banda, "")
    if sueltas.strip():
        return {}, f"texto fuera de las cajas: {sueltas.strip()[:80]}"
    ciclos: dict[int, list[tuple[float, str]]] = {n: [] for n in range(1, len(centros) + 1)}
    for caja in materias:
        medio = (caja[0] + caja[2]) / 2
        i = min(range(len(centros)), key=lambda k: abs(centros[k] - medio))
        if abs(centros[i] - medio) > paso * 0.3 or caja[2] - caja[0] > paso * 1.3 or not textos[caja]:
            return {}, f"caja fuera de columna: {textos[caja][:60]}"
        ciclos[i + 1].append((caja[1], textos[caja]))
    if any(not ms for ms in ciclos.values()):
        return {}, "semestre vacío"
    return {n: [t for _, t in sorted(ms)] for n, ms in ciclos.items()}, ""


def _leer(url: str) -> tuple[dict[int, list[str]], str]:
    import pdfplumber

    documento = _bajar(url)
    if documento is None or documento.suffix != ".pdf":
        return {}, "sin PDF"
    with pdfplumber.open(documento) as pdf:
        if len(pdf.pages) != 1:
            return {}, "más de una página"
        return malla(pdf.pages[0])


def escribir(destino: Path) -> None:
    filas = []
    for archivo, programa in MALLAS.items():
        url = SUBIDAS + archivo
        ciclos, motivo = _leer(url)
        if not ciclos:
            print(f"{programa[:50]:50} afuera: {motivo}")
            continue
        comunes = {n: [m for m in ms if not m.endswith("*")] for n, ms in ciclos.items()}
        quitadas = sum(map(len, ciclos.values())) - sum(map(len, comunes.values()))
        print(f"{programa[:50]:50} {len(ciclos):2} sem {sum(map(len, comunes.values())):3} mat"
              + (f" ({quitadas} de especialización afuera)" if quitadas else ""))
        filas += [["CHL", CODIGO, programa, "grado", (n + 1) // 2, f"semestre {n}", m, url]
                  for n, ms in sorted(comunes.items()) for m in ms]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
