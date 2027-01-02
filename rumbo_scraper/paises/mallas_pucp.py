"""Planes de Ciencias e Ingeniería, Arte y Diseño, Artes Escénicas y Educación de la Pontificia Universidad Católica del Perú.

Cada carrera de Ciencias e Ingeniería se publica en dos PDF: los ciclos 1 a 4 en Estudios Generales
Ciencias y los ciclos 5 a 10 en la facultad. El Plan 2027 de Generales aún no
tiene su continuación publicada, así que se toma el 2026, cuyos códigos son los
que la facultad pide como requisito.

    python -m rumbo_scraper.paises.mallas_pucp SALIDA.tsv [CARRERA…]
"""
from __future__ import annotations

import csv
import html
import re
import sys
import unicodedata

import pdfplumber

from . import planes
from .mallas_transparencia_peru import es_materia

GENERALES = "https://estudios-generales-ciencias.pucp.edu.pe/wp-content/uploads/2026/07/PE_{}_26.pdf"
FACULTAD = "https://facultad-ciencias-ingenieria.pucp.edu.pe/wp-content/uploads/2026/07/{}.pdf"
# programme in the registry: (General Studies file, faculty file); Industrial's
# first file has its text drawn, so its web page is read
CARRERAS = {
    "Física": ("Fisica", "FISICA_ppee_FCI-2026-2-1"),
    "Ingeniería Ambiental y Sostenible": ("Ambiental", "AMBIENTAL_ppee_FCI-2026-2-1"),
    "Ingeniería Biomédica": ("Biomedica", "BIOMEDICA-2_ppee_FCI-2026-2"),  # those who entered from 2025-2
    "Ingeniería Civil": ("Civil", "CIVIL_ppee_FCI-2026-2"),
    "Ingeniería de Las Telecomunicaciones": ("Telecomunicaciones", "TELECOMUNICACIONES_ppee_FCI-2026-2"),
    "Ingeniería de Minas": ("Minas", "MINAS_ppee_FCI-2026-2"),
    "Ingeniería Electrónica": ("Electronica", "ELECTRONICA_ppee_FCI-2026-2-1"),
    "Ingeniería Geológica": ("Geologica", "GEOLOGICA_ppee_FCI-2026-2"),
    "Ingeniería Industrial": ("https://estudios-generales-ciencias.pucp.edu.pe/plan_estudio/ingenieria-industrial/", "INDUSTRIAL_ppee_FCI-2026-2"),
    "Ingeniería Informática": ("Informatica", "INFORMATICA_ppee_FCI-2026-2"),
    "Ingeniería Mecánica": ("Mecanica", "MECANICA_ppee_FCI-2026-2"),
    "Ingeniería Mecatrónica": ("Mecatronica", "MECATRONICA_ppee_FCI-2026-2"),
    "Ingeniería Química": ("IngQuimica", "INGENIERIA-QUIMICA_ppee_FCI-2026-2"),
    "Matemáticas": ("Matematicas", "MATEMATICAS_ppee_FCI-2026-2"),
    "Química": ("Quimica", "QUIMICA_ppee_FCI-2026-2"),
}
ARTE = "https://facultad.arteydiseno.pucp.edu.pe/especialidades/{}/plan-estudios/"
DE_ARTE = {
    "Arte, Moda y Diseño Textil": "arte-moda-y-diseno-textil",
    "Diseño Gráfico": "diseno-grafico",
    "Diseño Industrial": "diseno-industrial",
    "Educación Artística": "educacion-artistica",
    "Grabado": "grabado",
    # Escultura and Pintura publish ten semesters and the registry says six years
}
ESCENICAS = "https://facultad-artes-escenicas.pucp.edu.pe/carreras/{}/"
DE_ESCENICAS = {
    "Creación y Producción Escénica": "creacion-y-produccion-escenicas/plan-de-estudio-creacion-y-produccion-escenica",
    "Danza": "danza/plan-de-estudio-v2-danza",
    "Teatro": "teatro/plan-de-estudio-teatro",
    "Música con mención en Canto": "musica/plan-de-estudio/plan-de-estudio-canto",
    "Música con mención en Composición Musical": "musica/plan-de-estudio/plan-de-estudio-composicion-musical",
    "Música con mención en Ejecución Musical": "musica/plan-de-estudio/plan-de-estudio-ejecucion-musical",
    "Música con mención en Producción Musical": "musica/plan-de-estudio/plan-de-estudio-produccion-musical",
}
DRIVE = "https://drive.google.com/uc?export=download&id={}"
DE_EDUCACION = {  # linked from each career's page; the user authorized these three files. No grid for the English specialty
    "Educación Inicial": ("10iCRweehlCIyJ-7dbBADeDfr5wLAZBB_", 1),
    "Educación Primaria": ("1upAd51veJhDYMwLrJEHHSJ3uIVzfl8nt", 1),
    "Educación Secundaria con Especialidad en Ciencias Sociales": ("1PxDroCZr3J19nStyYJwKCfXBEaS27hR9", 1),
    "Educación Secundaria con Especialidad en Matemáticas": ("1PxDroCZr3J19nStyYJwKCfXBEaS27hR9", 2),
}
CENTROS = (101, 261, 421, 581, 741)
CLAVE = re.compile(r"^(?=.*\d)(?=.*[A-Z]{2})[A-Z0-9]{5,6}$")  # some are misprinted: 1BM28, IEE2A2
FIN = re.compile(r"^(?:ELECTIVOS|Leyenda|\(\*\*\)|CI Ciclo|CURSOS ELECTIVOS)")
AFUERA = re.compile(r"(?i)idioma extranjero|trabajo de investigaci[oó]n para|pr[aá]ctica (supervisada|pre)|\btesis\b|electivo|libre (de )?disponibilidad|^idiomas arte|pre.?profesional"
                    r"|^ciencias (sociales y jur[ií]dicas|ling[uü][ií]sticas y literarias|de la vida y de la tierra)")  # areas to choose from


def renglones(pagina) -> list[list[dict]]:
    filas: list[list[dict]] = []
    for p in sorted(pagina.extract_words(keep_blank_chars=False, x_tolerance=1.5), key=lambda w: (w["bottom"], w["x0"])):
        if filas and abs(filas[-1][0]["bottom"] - p["bottom"]) < 2.5:
            filas[-1].append(p)
        else:
            filas.append([p])
    return [sorted(f, key=lambda w: w["x0"]) for f in filas]


def leer(ruta) -> list[tuple[int, str, str]]:
    """(cycle, code, name) of every course before the electives' lists."""
    salida: list[tuple[int, str, str]] = []
    ciclo = 0
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            filas = renglones(pagina)
            cabeza = next((f for f in filas if any(w["text"] in ("CT", "Clases") for w in f) and any(w["text"].upper() == "CLAVE" for w in f)), None)
            if cabeza is None:
                continue
            x_clave = next(w["x0"] for w in cabeza if w["text"].upper() == "CLAVE")
            x_ct = next(w["x0"] for w in cabeza if w["text"] == "CT") - 3
            x_ci = next((w["x0"] for w in cabeza if w["text"] == "CI"), None)
            if x_ci is None:
                return salida
            cursos: list[dict] = []
            sueltas: list[tuple[float, str]] = []
            for f in filas[filas.index(cabeza) + 1:]:
                texto = " ".join(w["text"] for w in f)
                if FIN.match(texto):
                    break
                y = f[0]["bottom"]
                if f[0]["text"].isdigit() and f[0]["x0"] < x_clave - 2 and 1 <= int(f[0]["text"]) <= 10:
                    ciclo = int(f[0]["text"])
                for a, b in zip(f, f[1:]):  # "1GEM 07"
                    if re.fullmatch(r"[1-9][A-Z]{3}", a["text"]) and re.fullmatch(r"\d{2}", b["text"]) and a["x0"] < x_clave + 25:
                        a["text"], a["x1"], b["text"] = a["text"] + b["text"], b["x1"], ""
                clave = next((w for w in f if CLAVE.match(w["text"]) and w["x0"] < x_clave + 25), None)
                desde = clave["x1"] if clave else x_clave + 20
                nombre = " ".join(w["text"] for w in f if w["text"] and w["x0"] > desde and w["x0"] < x_ct)
                if clave:
                    cursos.append({"y": y, "ciclo": ciclo, "clave": clave["text"], "nombre": nombre})
                elif nombre:
                    sueltas.append((y, nombre))
            usadas: set[str] = set()
            primero = next((c["ciclo"] for c in cursos if c["ciclo"]), 0)
            for c in cursos:
                c["ciclo"] = c["ciclo"] or primero  # Industrial prints its first number under the first course
                cerca = []
                if not c["nombre"]:  # the name takes two lines, one above the code and one below
                    cerca = [n for y, n in sueltas if abs(y - c["y"]) < 9]
                    c["nombre"] = " ".join(cerca)
                usadas.update(cerca)
                salida.append((c["ciclo"], c["clave"], " ".join(unicodedata.normalize("NFKC", c["nombre"]).split())))
            for _, n in sueltas:
                if n not in usadas and not AFUERA.search(n) and not re.match(r"(?i)cursos? |un \(1\)|dos \(2\)", n):
                    print("  renglón sin leer:", n)
    return salida


def leer_pagina(ruta) -> list[tuple[int, str, str]]:
    """The 2026 plan's tables of a specialty's web page (the 2027 ones start with «Área»)."""
    crudo = ruta.read_text(encoding="utf-8", errors="ignore")
    tablas = [[[" ".join(html.unescape(re.sub("<[^>]+>", " ", c)).split()) for c in re.findall(r"<t[dh].*?</t[dh]>", f, re.S)]
               for f in re.findall(r"<tr.*?</tr>", t, re.S)] for t in re.findall(r"<table.*?</table>", crudo, re.S)]
    viejas = [t for t in tablas if t and t[0][0] == "Código"]
    if len(viejas) != 4:
        raise ValueError(f"se esperaban 4 semestres y hay {len(viejas)}")
    return [(n, f[0], f[-1]) for n, t in enumerate(viejas, 1) for f in t[1:] if CLAVE.match(f[0])]


def de_arte(programa: str) -> list[list]:
    """Tables of two columns, one semester each: «Nivel 1 | Nivel 2», «Ilustración 1 (2 cr.)»."""
    url = ARTE.format(DE_ARTE[programa])
    crudo = planes.descargar(url).read_text(encoding="utf-8", errors="ignore")
    por_nivel: dict[int, list[str]] = {}
    for tabla in re.findall(r"<table.*?</table>", crudo, re.S):
        niveles: list[int] = []
        for fila in re.findall(r"<tr.*?</tr>", tabla, re.S):
            celdas = [" ".join(html.unescape(re.sub("<[^>]+>", " ", c)).split()) for c in re.findall(r"<t[dh].*?</t[dh]>", fila, re.S)]
            if all(re.fullmatch(r"Nivel \d+", c) for c in celdas):
                niveles = [int(c.split()[1]) for c in celdas]
                continue
            for nivel, celda in zip(niveles, celdas):
                nombre = re.sub(r"\s*\(\s*[\d.,]+ ?cr\.?\s*\)$", "", celda).replace("DIbujo", "Dibujo")
                if nombre != "-" and not AFUERA.search(nombre) and es_materia(nombre):
                    por_nivel.setdefault(nivel, []).append(nombre)
    return [["PER", CODIGO, programa, "grado", (n + 1) // 2, f"ciclo {n}", m, url] for n in sorted(por_nivel) for m in dict.fromkeys(por_nivel[n])]


def de_escenicas(programa: str) -> list[list]:
    """«Ciclo 1», then a course's name followed by its credits, up to the last cycle."""
    url = ESCENICAS.format(DE_ESCENICAS[programa])
    crudo = re.sub(r"<(script|style)\b.*?</\1>", " ", planes.descargar(url).read_text(encoding="utf-8", errors="ignore"), flags=re.S)
    lineas = [t for t in (" ".join(x.split()) for x in html.unescape(re.sub(r"<[^>]+>", "\n", crudo)).split("\n")) if t]
    ciclo, filas = 0, []
    for nombre, sigue in zip(lineas, lineas[1:]):
        if m := re.fullmatch(r"(?i)ciclo (\d+)", nombre):
            ciclo = int(m[1])
        elif ciclo and re.fullmatch(r"(?i)[\d.,]+ cr[eé]ditos?", sigue) and not AFUERA.search(nombre) and es_materia(nombre):
            fila = ["PER", CODIGO, programa, "grado", (ciclo + 1) // 2, f"ciclo {ciclo}", nombre[0].upper() + nombre[1:], url]
            if fila not in filas:
                filas.append(fila)
    return filas


def cajas(palabras: list[dict]) -> dict[int, list[str]]:
    """Ten boxes in two rows of five; inside a box the lines of one name are at most 13 points apart."""
    cabezas = [w["bottom"] for w in palabras if w["text"] in ("Nivel", "Ciclo")]
    arriba, abajo = min(cabezas), max(cabezas)
    salida: dict[int, list[str]] = {}
    for i, (desde, hasta) in enumerate(((arriba + 2, abajo - 30), (abajo + 2, 590))):
        for j, centro in enumerate(CENTROS, 1):
            lineas: dict[int, list[dict]] = {}
            for w in palabras:
                if desde < w["top"] < hasta and abs((w["x0"] + w["x1"]) / 2 - centro) < 80:
                    lineas.setdefault(round(w["top"]), []).append(w)
            nombres: list[str] = []
            antes = None
            for y in sorted(lineas):
                texto = " ".join(w["text"] for w in sorted(lineas[y], key=lambda w: w["x0"]))
                if antes is not None and y - antes <= 13:
                    nombres[-1] += " " + texto
                else:
                    nombres.append(texto)
                antes = y
            salida[j + 5 * i] = nombres
    return salida


def de_educacion(programa: str) -> list[list]:
    clave, pagina = DE_EDUCACION[programa]
    url = DRIVE.format(clave)
    with pdfplumber.open(planes.descargar(url)) as pdf:
        por_ciclo = cajas(pdf.pages[pagina].extract_words(x_tolerance=1.5))
    return [["PER", CODIGO, programa, "grado", (c + 1) // 2, f"ciclo {c}", n, url] for c, nombres in sorted(por_ciclo.items())
            for n in nombres if not AFUERA.search(n) and es_materia(n)]


def carrera(programa: str) -> list[list]:
    generales, facultad = CARRERAS[programa]
    filas, vistos = [], set()
    primera = generales if generales.startswith("http") else GENERALES.format(generales)
    for url, ciclos in ((primera, range(1, 5)), (FACULTAD.format(facultad), range(5, 11))):
        for ciclo, _, nombre in (leer if url.endswith(".pdf") else leer_pagina)(planes.descargar(url)):
            if ciclo not in ciclos:
                print(f"  {programa}: ciclo {ciclo} «{nombre}» en {url}")
                return []
            if AFUERA.search(nombre) or not es_materia(nombre) or nombre.lower() in vistos:
                continue
            vistos.add(nombre.lower())
            filas.append(["PER", CODIGO, programa, "grado", (ciclo + 1) // 2, f"ciclo {ciclo}", nombre, url])
    return filas


CODIGO = ""


def main(destino: str, cuales: list[str]) -> None:
    global CODIGO
    CODIGO = planes._psql("select codigo from paises_instituciones where pais='PER' and nombre ~* 'pontificia universidad cat.lica del per'").strip()
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for programa in cuales or [*CARRERAS, *DE_ARTE, *DE_ESCENICAS, *DE_EDUCACION]:
            filas = (de_arte if programa in DE_ARTE else de_escenicas if programa in DE_ESCENICAS else de_educacion if programa in DE_EDUCACION else carrera)(programa)
            ciclos = sorted({int(f[5].split()[1]) for f in filas}) or [0]
            print(programa, len(filas), "materias, ciclos", ciclos)
            # the tenth may hold only the thesis and electives, which are not loaded
            if ciclos[:9] == list(range(1, 10)):
                w.writerows(filas)
            else:
                print("  no se carga: faltan ciclos")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
