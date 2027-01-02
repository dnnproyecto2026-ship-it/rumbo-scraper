"""Plans of studies of Universidad Adolfo Ibáñez (Chile), from the grids its page admision/mallas-curriculares-y-folletos links.

    python -m rumbo_scraper.paises.mallas_uai SALIDA.tsv

writes the rows `planes cargar` reads. Each grid is a PDF with text: a heading "01 Semestre" over a column of subjects, no boxes
drawn; a subject is a block of lines close together (one that spreads over two columns lasts both semesters). The documents
sit in uai.cdn7pm.net, the host the university's own page links.

Engineering: "a partir del quinto semestre continúan en uno de los siete títulos" (the brochure of the common plan). The
registry has the specialties at 3.5 years, so they take semesters 5 on; INGENIERIA CIVIL, PLAN COMUN (2 years) takes what
semesters 1 to 4 of every specialty share; Ingeniería Civil Industrial (5.5 years) takes the whole grid.

Left out: what the student chooses (electives, optional courses, minors), the titulación options and the notes.
"""
from __future__ import annotations

import csv
from collections import Counter
import re
import sys
from pathlib import Path

from rumbo_scraper.paises import planes

CODIGO = "23"
DOCUMENTOS = "https://uai.cdn7pm.net/documentos/"
ANCHAS = ("Civilización Contemporánea", "Literatura y Humanidades")  # the Core courses over two columns
TITULACION = 9  # "Al término del noveno semestre ... pueden elegir entre tres mecanismos de titulación": the columns after it
COMPLETAS = {  # the grid -> the programme as the registry names it
    "malla-pregrado-derecho.pdf": ("DERECHO", "grado"),
    "malla-curricular-psicologia.pdf": ("PSICOLOGIA", "grado", 6),  # semesters 7 to 10 are a paragraph, not subjects
    "malla-curricular-doble-titulo-arquitectura-ingenieria.pdf": ("DOBLE TITULO ARQUITECTURA INGENIERIA CIVIL INDUSTRIAL", "grado"),
    "malla-ingenieria-en-computer-science.pdf": ("INGENIERIA EN COMPUTER SCIENCE", "grado", TITULACION),
    "malla-carrera-ingenieria-civil-industrial.pdf": ("INGENIERIA CIVIL INDUSTRIAL", "grado", TITULACION),
    "malla-bachillerato-ing-civil-uai.pdf": ("BACHILLERATO DE INGENIERIA CIVIL", "pregrado"),
    "malla-bachillerato-ing-comercial.pdf": ("BACHILLERATO DE INGENIERIA COMERCIAL", "pregrado"),
}
ESPECIALIDADES = {  # semesters 5 on
    "malla-pregrado-ing-civil-informatica.pdf": "INGENIERIA CIVIL INFORMATICA",
    "malla-pregrado-ingenieria-civil-en-bioingenieria.pdf": "INGENIERIA CIVIL EN BIOINGENIERIA",
    "malla-pregrado-ingenieria-civil-en-energia.pdf": "INGENIERIA CIVIL EN ENERGIA",
    "malla-pregrado-ingenieria-civil-en-mineria.pdf": "INGENIERIA CIVIL EN MINERIA",
    "malla-pregrado-ingenieria-civil-mecanica.pdf": "INGENIERIA CIVIL MECANICA",
    "malla-pregrado-ingenieria-civil-obras-civiles.pdf": "INGENIERIA CIVIL",
}
PLAN_COMUN = "INGENIERIA CIVIL, PLAN COMUN"
A_ELEGIR = re.compile(r"^(Electivo|Optativo|Minor|Curso Electivo|Electivos?\b)|\bElectivo\b|\bOptativ|^TITULACI|^»|^·", re.I)
FIN = re.compile(r"(?i)^ingl[eé]s|cursosqueseho|programadeartesliberales|corecurriculumartes|asignaturascomplementarias|^elexamendegrado")  # a line, spaces taken out


def _lineas(palabras: list[dict]) -> list[list[dict]]:
    filas: list[list[dict]] = []
    for p in sorted(palabras, key=lambda p: (round(p["top"]), p["x0"])):
        if filas and abs(filas[-1][0]["top"] - p["top"]) < 3:
            filas[-1].append(p)
        else:
            filas.append([p])
    return [sorted(f, key=lambda p: p["x0"]) for f in filas]


def malla(documento: Path, hasta: int = 99) -> tuple[list[tuple[tuple[int, ...], str]], str]:
    """([(semesters, subject)] up to semester `hasta`, why the grid was not taken)."""
    import pdfplumber

    with pdfplumber.open(documento) as pdf:
        pagina = max(pdf.pages, key=lambda pg: sum(1 for w in pg.extract_words() if w["text"] == "Semestre"))
        palabras = pagina.extract_words(keep_blank_chars=False, x_tolerance=1.5)
    cabezas = [p for p in palabras if p["text"] == "Semestre"]
    numeros = []
    for c in cabezas:
        arriba = [q for q in palabras if re.fullmatch(r"\d\d", q["text"]) and 0 < c["top"] - q["top"] < 40 and abs((q["x0"] + q["x1"]) / 2 - (c["x0"] + c["x1"]) / 2) < 25]
        if not arriba:
            return [], "semestre sin numero"
        numeros.append((int(min(arriba, key=lambda q: c["top"] - q["top"])["text"]), c, c["bottom"]))
    numeros.sort(key=lambda t: t[1]["x0"])
    if [n for n, _, _ in numeros] != list(range(1, len(numeros) + 1)) or len(numeros) < 2:
        return [], f"encabezados {[n for n, _, _ in numeros]}"
    if hasta < len(numeros):
        numeros = numeros[:hasta]
    techo = max(b for _, _, b in numeros)
    fondo = min([f[0]["top"] for f in _lineas(palabras) if f[0]["top"] > techo and FIN.search("".join(p["text"] for p in f))]
                + [10_000])
    # the names lean on the right edge of their box, a little right of the heading: the edge is where most lines end
    debajo = [p for p in palabras if techo < p["top"] and p["bottom"] < fondo]
    derechas = []
    for _, c, _ in numeros:
        finales = Counter(round(p["x1"]) for p in debajo if c["x0"] + 10 < p["x1"] < c["x1"] + 30)
        derechas.append(max(finales.items(), key=lambda kv: (kv[1], kv[0]))[0] + 1 if finales else c["x1"] + 15)
    paso = (derechas[-1] - derechas[0]) / (len(derechas) - 1)
    bordes = [derechas[0] - paso] + derechas
    dentro = [p for p in debajo if bordes[0] < (p["x0"] + p["x1"]) / 2 < bordes[-1]]
    # blocks: words on a line within a few points, lines one under the other that overlap
    bloques: list[list[dict]] = []
    for linea in _lineas(dentro):
        trozos: list[list[dict]] = []
        for p in linea:
            juntas = " ".join(q["text"] for q in trozos[-1]) + " " + p["text"] if trozos else ""
            pegada = trozos and (not any(abs(trozos[-1][-1]["x1"] - d) < 2.5 for d in derechas)  # the last one did not end a box
                                 or any(n.startswith(juntas) for n in ANCHAS))
            if pegada and p["x0"] - trozos[-1][-1]["x1"] < 6:
                trozos[-1].append(p)
            else:
                trozos.append([p])
        for t in trozos:
            x0, x1, arriba = t[0]["x0"], t[-1]["x1"], t[0]["top"]
            dueños = [b for b in bloques if 0 < arriba - b[-1][0]["top"] < 15 and min(x1, max(q["x1"] for q in b[-1])) - max(x0, min(q["x0"] for q in b[-1])) > 0]
            if len(dueños) == 1:
                dueños[0].append(t)
            else:
                bloques.append([t])
    materias = []
    for b in bloques:
        nombre = " ".join(p["text"] for t in b for p in t)
        nombre = re.sub(r"\s+Core$", "", nombre).strip()
        x0, x1 = min(p["x0"] for t in b for p in t), max(p["x1"] for t in b for p in t)
        ancho = x1 - x0
        semestres = tuple(n for (n, _, _), a, z in zip(numeros, bordes, bordes[1:]) if min(x1, z) - max(x0, a) > 0.4 * min(ancho, z - a))
        letras = [c for c in nombre if c.isalpha()]
        if A_ELEGIR.search(nombre) or sum(c.isupper() for c in letras) > 0.6 * len(letras) or len(nombre.split()) > 14:
            print(f"      afuera {semestres}: {nombre}")  # chosen, a label in capitals, or a note
        elif not semestres:
            return [], f"bloque sin semestre: {nombre}"
        elif len(semestres) > 2 or ancho > 2.6 * paso:
            return [], f"bloque demasiado ancho: {nombre}"
        else:
            materias.append((semestres, nombre))
    return materias, ""


def escribir(destino: Path) -> None:
    filas = []

    def sumar(archivo: str, programa: str, nivel: str, materias: list[tuple[tuple[int, ...], str]], motivo: str) -> None:
        print(f"{programa[:60]:60} {len({s for ss, _ in materias for s in ss}):2} semestres {len(materias):3} mat {motivo}")
        for semestres, nombre in sorted(materias, key=lambda m: m[0]):
            periodo = f"semestre {semestres[0]}" if len(semestres) == 1 else f"semestres {semestres[0]} y {semestres[-1]}"
            filas.append(["CHL", CODIGO, programa, nivel, (semestres[0] + 1) // 2, periodo, nombre, DOCUMENTOS + archivo])

    for archivo, (programa, nivel, *hasta) in COMPLETAS.items():
        sumar(archivo, programa, nivel, *malla(planes.descargar(DOCUMENTOS + archivo), *hasta))
    comunes: dict[str, tuple[tuple[int, ...], str]] | None = None
    industrial = malla(planes.descargar(DOCUMENTOS + "malla-carrera-ingenieria-civil-industrial.pdf"), TITULACION)[0]
    for archivo, programa in ESPECIALIDADES.items():
        materias, motivo = malla(planes.descargar(DOCUMENTOS + archivo), TITULACION)
        if motivo:
            sumar(archivo, programa, "grado", [], motivo)
            continue
        sumar(archivo, programa, "grado", [m for m in materias if m[0][0] >= 5], motivo)
        primeras = {n: m for m in materias if m[0][-1] <= 4 for n in [m[1]]}
        comunes = primeras if comunes is None else {n: m for n, m in comunes.items() if n in primeras and primeras[n][0] == m[0]}
    if comunes:
        de_industrial = {m[1]: m for m in industrial if m[0][-1] <= 4}
        comunes = {n: m for n, m in comunes.items() if de_industrial.get(n, (None,))[0] == m[0]}
        sumar("malla-carrera-ingenieria-civil-industrial.pdf", PLAN_COMUN, "pregrado", list(comunes.values()), "(lo que comparten)")
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
