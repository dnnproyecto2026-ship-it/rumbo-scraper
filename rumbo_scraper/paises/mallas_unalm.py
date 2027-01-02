"""Plans of the Universidad Nacional Agraria La Molina (SUNEDU 7): the one-page plan each career links on the admission site.

Two layouts: ten columns of bulleted names (two rows of five), or ten balloons around a circle, 01-05 down the left and 10-06 down the right.
Not loaded: electives, thesis and graduation seminars, internships, cultural and sport activities, and what only one speciality takes (Biología).

    python -m rumbo_scraper.paises.mallas_unalm SALIDA.tsv
"""
from __future__ import annotations

import csv
import re
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON
from rumbo_scraper.verificacion import plano

BASE = "https://cdn2.lamolina.edu.pe/lamolina-admision/website/"
COLUMNAS = {
    "Agronomía": "2019/MALLAS/Plan_Estudios_Agronomia_2019.pdf",
    "Biología": "20202/Mallas/plan_estudios_Biologia.pdf",
    "Economía": "20212/Plan_Estudios_Economia_2019.pdf",
    "Industrias Alimentarias": "20202/Mallas/plan_estudios_industrias_alimentarias.pdf",
    "Ingeniería Agrícola": "20202/Mallas/Plan_Estudios_Agricola.pdf",
    "Ingeniería Ambiental": "20202/Mallas/plan_estudios_ingenieria_ambiental.pdf",
    "Ingeniería Meteorológica y Gestión de Riesgos Climáticos": "2019/MALLAS/Ing_Meteorologica_Getion_del_Riesgo_Climatico.pdf",
    "Pesquería": "2019/MALLAS/plan_estudios_pesqueria_2019.pdf",
}
GLOBOS = {
    "Estadística Informática": "Actualizaciones_WEB_2020/Carreras/Estadistica/Plan_Estudios_Estadistica.pdf",
    "Ingeniería Forestal": "Actualizaciones_WEB_2020/Carreras/Forestales/Plan_estudios_Ingenieria_Forestal.pdf",
    "Ingeniería en Gestión Empresarial": "Actualizaciones_WEB_2020/Carreras/Gestion/Plan_estudios_Gestion.pdf",
    "Zootecnia": "Actualizaciones_WEB_2020/Carreras/Zootecnia/Plan_de_estudios_Zootecnia.pdf",
}
NO = re.compile(r"(?i)^electiv|^seminario|tesis|pr[aá]cticas? (pre|prof)|actividades? cultural|^acreditaci|^idioma extranjero|automat$")
ROMANO = re.compile(r"\b(i{1,3}|iv|vi{0,3}|ix|x)\b(?=$|[ :.,)-])", re.I)
# Slips of the document, and accents it leaves out; "Fundamentos de control automat." is cut and not loaded.
ARREGLOS = {"Sisemas": "Sistemas", "Aplciada": "Aplicada", "Gesión": "Gestión", "I ntroducción": "Introducción", "Atmosfera": "Atmósfera",
            "Ingles": "Inglés", "Calculo": "Cálculo", "Maquinas": "Máquinas", "perú": "Perú", "De": "de", "Y": "y"}
VINETA = "•\uf0b7\uf0a7\u25cf▪"


def lineas(palabras: list[dict]) -> list[list[dict]]:
    """Words grouped in printed lines, top to bottom."""
    salida: list[list[dict]] = []
    for p in sorted(palabras, key=lambda p: (p["top"], p["x0"])):
        if salida and abs(salida[-1][0]["top"] - p["top"]) < 2.5:
            salida[-1].append(p)
        else:
            salida.append([p])
    return [sorted(linea, key=lambda p: p["x0"]) for linea in salida]


def en_columnas(palabras: list[dict]) -> list[tuple[int, str, object]]:
    """(cycle, name, colour) of the ten bulleted lists."""
    vinetas = [p for p in palabras if p["text"][0] in VINETA]
    xs: list[float] = []
    for x in sorted(p["x0"] for p in vinetas):
        if not xs or x - xs[-1] > 25:
            xs.append(x)
    xs = xs[:5]
    tops = sorted({p["top"] for p in vinetas})
    corte = max(zip(tops, tops[1:]), key=lambda par: par[1] - par[0])[0] + 14
    salida = []
    for fila in (0, 1):
        for k, x in enumerate(xs):
            derecha = xs[k + 1] - 3 if k + 1 < len(xs) else 1e9
            suyas = [p for p in palabras if x - 3 <= p["x0"] < derecha and (p["top"] > corte) == bool(fila) and p["top"] >= tops[0] - 2]
            nombres: list[list] = []
            abajo = None
            for linea in lineas(suyas):
                texto = " ".join(p["text"] for p in linea)
                if texto[0] in VINETA:
                    nombres.append([texto.strip(VINETA + " "), linea[-1].get("non_stroking_color")])
                elif nombres and linea[0]["top"] - abajo < 14:
                    nombres[-1][0] += " " + texto
                elif nombres:
                    break
                else:  # the row's headings, when they are text
                    continue
                abajo = linea[0]["top"]
            salida += [(5 * fila + k + 1, n, c) for n, c in nombres]
    return salida


def en_globos(palabras: list[dict], ancho: float) -> list[tuple[int, str, object]]:
    """(cycle, name, None) of the numbered lists: on each side, a "1." after a higher number opens the next balloon."""
    salida = []
    for izquierda in (True, False):
        borde = [p["x0"] for p in palabras if p["text"] == "CICLO" and (p["x0"] < ancho / 2) == izquierda]
        tope = min(p["top"] for p in palabras if re.fullmatch(r"\d\s*[.•].*", p["text"])) - 2
        fin = min([p["top"] for p in palabras if p["text"] == "Según"] or [1e9]) - 2
        suyas = [p for p in palabras if tope <= p["top"] < fin and (p["x1"] < max(borde) + 5 if izquierda else p["x0"] > min(borde))]
        campo = {id(q) for p in palabras if p["text"] == "CAMPO" for q in palabras if abs(q["top"] - p["top"]) < 2 and abs(q["x0"] - p["x0"]) < 90}
        suyas = [p for p in suyas if id(p) not in campo and p["text"] != "CICLO" and not re.fullmatch(r"0[1-9]|10", p["text"])]
        globos: list[list[str]] = []
        previo = 9
        for linea in lineas(suyas):
            texto = " ".join(p["text"] for p in linea)
            if m := re.match(r"(\d)\s*[.•]\s*(\S.*)", texto):
                if m[1] == "1" and previo > 1:
                    globos.append([])
                previo = int(m[1])
                globos[-1].append(m[2])
            elif globos:
                globos[-1][-1] += " " + texto
        if len(globos) != 5:
            raise ValueError(f"{len(globos)} globos de un lado")
        salida += [(k + 1 if izquierda else 10 - k, n, None) for k, g in enumerate(globos) for n in g]
    return sorted(salida, key=lambda f: f[0])


def materias(filas: list[tuple[int, str, object]], comun: bool = False) -> list[tuple[int, str]]:
    """Clean names; with `comun`, only those in the ink of the first one (the other inks are specialities)."""
    salida, vistas = [], set()
    for ciclo, nombre, color in filas:
        nombre = " ".join(nombre.split()).rstrip(". ")
        if NO.search(nombre) or NO_SON.search(nombre) or plano(nombre) in vistas or (comun and color != filas[0][2]):
            continue
        vistas.add(plano(nombre))
        nombre = con_acentos(nombre) if nombre.isupper() else nombre
        for mal, bien in ARREGLOS.items():
            nombre = re.sub(rf"\b{mal}\b", bien, nombre)
        salida.append((ciclo, ROMANO.sub(lambda r: r[0].upper(), nombre)))
    return salida


def filas() -> list[list]:
    import pdfplumber
    salida = []
    for programa, ruta in {**COLUMNAS, **GLOBOS}.items():
        with pdfplumber.open(planes.descargar(BASE + ruta)) as pdf:
            pagina = pdf.pages[0]
            palabras = pagina.extract_words(extra_attrs=["non_stroking_color"], x_tolerance=1.5)
            crudas = en_columnas(palabras) if programa in COLUMNAS else en_globos(palabras, pagina.width)
        suyas = materias(crudas, comun=programa == "Biología")
        print(f"{programa:40} leídas {len(crudas):3} materias {len(suyas):3} ciclos {sorted({n for n, _ in suyas})}")
        salida += [["PER", "7", programa, "grado", (n + 1) // 2, f"ciclo {n}", m, BASE + ruta] for n, m in suyas]
    return salida


if __name__ == "__main__":
    todas = filas()
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(todas)
    print(len(todas), "materias,", len({f[2] for f in todas}), "carreras")
