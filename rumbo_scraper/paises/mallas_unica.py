"""Plans of the Universidad Nacional San Luis Gonzaga (SUNEDU 9): the 2021 plan each faculty publishes per programme.

Section 4 of every plan is a ruled table: academic period, course, prerequisites, kind of studies, compulsory or elective, hours and credits.
In some plans that table is an image: there the headings of the course summaries ("1.2 Curso … 1.3 Código 1P35101") give the name,
the kind and, in the code, the cycle. Arquitectura is left out: its merged
cells cut the names. Not loaded: electives, thesis, internships.

    python -m rumbo_scraper.paises.mallas_unica SALIDA.tsv
"""
from __future__ import annotations

import csv
import logging
import re
import sys
from concurrent.futures import ProcessPoolExecutor

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON
from rumbo_scraper.verificacion import plano

BASE = "https://www.unica.edu.pe/{}/info/estudios/2021/{}%20-%20Plan%202021.pdf"
EDU = "Ciencias de la Educación en "
PLANES = {  # programme: (faculty folder, plan code)
    "Administración": ("administracion", "P01"), "Agronomía": ("agronomia", "P02"), 
    "Física": ("ciencias", "P04"), "Estadística": ("ciencias", "P05"), "Matemática e Informática": ("ciencias", "P06"),
    "Economía": ("economia", "P11"), "Negocios Internacionales": ("economia", "P12"),
    EDU + "Lengua y Literatura": ("educacion", "P13"), EDU + "Historia y Geografía": ("educacion", "P14"),
    EDU + "Filosofía, Psicología y Ciencias Sociales": ("educacion", "P15"), EDU + "Ciencias Biológicas y Química": ("educacion", "P16"),
    EDU + "Matemática e Informática": ("educacion", "P17"), EDU + "Educación Inicial": ("educacion", "P18"),
    EDU + "Educación Primaria": ("educacion", "P19"), EDU + "Educación Artística": ("educacion", "P20"), EDU + "Educación Física": ("educacion", "P21"),
    "Contabilidad": ("contabilidad", "P22"), "Derecho": ("derecho", "P23"), "Farmacia y Bioquímica": ("farmacia", "P25"),
    "Ingeniería Civil": ("civil", "P27"), "Ingeniería Química": ("quimica", "P34"), "Ingeniería de Sistemas": ("sistemas", "P35"),
    "Medicina Veterinaria y Zootecnia": ("veterinaria", "P37"), "Obstetricia": ("obstetricia", "P38"), "Odontología": ("odontologia", "P39"),
    "Psicología": ("psicologia", "P40"),
}

# Summaries whose heading is laid out differently: read in the document.
AGREGA = {
    "P05": [(2, "DEFENSA NACIONAL Y DESASTRES NATURALES"), (8, "ANÁLISIS ESTADÍSTICO PARA LA INVESTIGACIÓN")],
    "P06": [(1, "LENGUAJE Y COMUNICACIÓN"), (6, "ELABORACIÓN Y FORMULACIÓN DE PROYECTOS")],
    "P34": [(3, "Cálculo Aplicado a la Ingeniería Química I"), (5, "Economía de los Procesos Industriales"), (10, "Proyectos Industriales")],
    "P35": [(1, "Introducción a la Formación Profesional")],
}
ERRATAS = {"ACTO": "DERECHO CIVIL: PATOLOGIA DEL ACTO JURIDICO", "INGENIERÍA DE Ética y Sociedad": "Ética y Sociedad",
            "Introducción a la Agronomía I": "Introducción a la Agronomía", "Lenguaje y Comunicación I": "Lenguaje y Comunicación",
            "Introducción a la Formación Profesional I": "Introducción a la Formación Profesional"}
# Words the PDFs split, join or misspell, and names con_acentos leaves in lowercase.
PALABRAS = [("Responsab ilidad", "Responsabilidad"), ("Expor tacion", "Exportacion"), ("deMercado", "de Mercado"), ("Mercadosde", "Mercados de"),
            ("Poductivas", "Productivas"), ("NATEMÁTICO", "MATEMÁTICO"), ("Pofesional", "Profesional"), ("Internacionles", "Internacionales"),
            ("Desiciones", "Decisiones"), ("Apendizaje", "Aprendizaje"), (r"(?<=[a-z]) 1 (?=[A-Zd])", " ")]
PROPIOS = [("perú", "Perú"), ("ica", "Ica"), ("java", "Java"), ("newton", "Newton"), ("lagrange", "Lagrange"), ("laplace", "Laplace"), ("fourier", "Fourier"),
           ("tic", "TIC"), ("ti", "TI"), ("indecopi", "INDECOPI"), ("marcs", "MARCs"), ("niif", "NIIF"), ("ihm", "IHM"), ("rn", "Rn"), ("de r a", "de R a"),
           ("américa", "América"), ("data center", "Data Center"), ("cloud computing", "Cloud Computing"), ("mypes", "MyPEs"), ("pymes", "PyMEs")]


def fila(celdas: list) -> tuple[int, str, str] | None:
    """(cycle, name, kind) of a table row; None for headings and totals. Merged columns leave empty cells anywhere."""
    c = [x for x in (" ".join((x or "").split()) for x in celdas) if x]
    if len(c) < 5 or not re.fullmatch(r"\d{1,2}|[IVX]{1,4}", c[0]):
        return None
    tipo = next((x for x in c[2:6] if re.match(r"(?i)obligatori|electiv", x)), "")
    ciclo = int(c[0]) if c[0].isdigit() else ("I II III IV V VI VII VIII IX X XI XII".split().index(c[0]) + 1)
    return (ciclo, c[1], tipo) if tipo and 1 <= ciclo <= 12 else None


def materias(filas: list[tuple[int, str, str]]) -> list[tuple[int, str]]:
    salida, vistas = [], set()
    for ciclo, nombre, tipo in filas:
        if re.match(r"(?i)electiv", tipo) or NO_SON.search(plano(nombre)) or re.search(r"\b(electiv[oa]s?|tesis|internado)\b|practicas? pre", plano(nombre)):
            continue
        nombre = ERRATAS.get(nombre, nombre)
        nombre = re.sub(r"\s*-\s*$", "", re.sub(r"(?<=[A-ZÁÉÍÓÚÑ])- (?=[A-ZÁÉÍÓÚÑ])", "-", nombre)).strip(" .*")
        for mal, bien in PALABRAS:
            nombre = re.sub(mal, bien, nombre)
        nombre = con_acentos(nombre.upper())
        for minuscula, propio in PROPIOS:
            nombre = re.sub(rf"(?<=\W){minuscula}\b", propio, nombre)
        if plano(nombre) not in vistas:
            vistas.add(plano(nombre))
            salida.append((ciclo, nombre))
    return sorted(salida, key=lambda x: x[0])


def filas_de(ruta) -> list[tuple[int, str, str]]:
    import pdfplumber
    logging.disable(logging.CRITICAL)
    salida = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages[9:45]:
            if re.search(r"(?i)obligatorio|electivo", pagina.extract_text() or ""):
                salida += [f for t in pagina.find_tables() for f in map(fila, t.extract()) if f]
    return salida


def de_sumilla(palabras: list[dict], i: int) -> tuple[int, str, str] | None:
    """(cycle, name, kind) of the course whose "1.2" label is word i of the page."""
    a = palabras[i]
    codigo_rotulo = next((x for x in palabras if re.fullmatch(r"1?\.3\.?", x["text"]) and abs(x["top"] - a["top"]) < 14 and x["x0"] > a["x0"] + 80), None)
    if codigo_rotulo is None:
        return None
    zona = [x for x in palabras if a["top"] - 12 <= x["top"] <= a["top"] + 130]
    codigo = re.search(r"\d?P\s?[0-9O]{2}\s?(\d{2})\s?\d\b", " ".join(x["text"] for x in zona))
    tipo = re.search(r"(?i)curso:?\s+(obligatorio|electivo)|(electivo)", " ".join(x["text"] for x in zona if x["x0"] > codigo_rotulo["x0"] - 5))
    debajo = [x["top"] for x in palabras if re.fullmatch(r"1\.4\.?", x["text"]) and 0 < x["top"] - a["top"] < 90]
    arriba = [x["bottom"] for x in palabras if re.fullmatch(r"1\.1\.?", x["text"]) and 0 < a["top"] - x["top"] < 60]
    desde, hasta = (max(arriba) + 1 if arriba else a["top"] - 10), (min(debajo) - 4 if debajo else a["top"] + 16)
    rotulo = [x["x1"] for x in palabras[i + 1:i + 7] if abs(x["top"] - a["top"]) < 5 and re.fullmatch(r"(?i)(del|curso:?|nombre|asignatura:?|:)", x["text"])]
    if not codigo or not rotulo:
        return None
    nombre = sorted((x for x in palabras if max(rotulo) < x["x0"] and x["x1"] < codigo_rotulo["x0"] and desde <= x["top"] < hasta and x["text"] != ":"),
                    key=lambda x: x["top"])
    renglones: list[list[dict]] = []
    for x in nombre:  # words of one line may sit a couple of points apart
        if renglones and x["top"] - renglones[-1][0]["top"] < 5:
            renglones[-1].append(x)
        else:
            renglones.append([x])
    nombre = [x for r in renglones for x in sorted(r, key=lambda y: y["x0"])]
    texto = re.sub(r"\s+(I+|IV|V|VI+|IX|X) semestre$", "", re.sub(r"\s1$", "", " ".join(x["text"] for x in nombre)), flags=re.I)
    return int(codigo[1]), texto, "Electivo" if tipo and "electivo" in tipo[0].lower() else "Obligatorio"


def sumillas_de(ruta) -> list[tuple[int, str, str]]:
    import pdfplumber
    logging.disable(logging.CRITICAL)
    salida = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages[9:120]:
            palabras = pagina.extract_words(x_tolerance=1.5)
            salida += [f for i, x in enumerate(palabras) if re.fullmatch(r"1\.2\.?", x["text"]) for f in [de_sumilla(palabras, i)] if f and f[1]]
    return salida


def plan(ruta, ciclos: int = 10, cortados: tuple[int, ...] = ()) -> list[tuple[int, str, str]]:
    """The table's rows; the cycles it lacks (drawn as an image) or has cut short come from the summaries."""
    filas = [f for f in filas_de(ruta) if f[0] not in cortados]
    faltan = set(range(1, ciclos + 1)) - {f[0] for f in filas}
    return filas + [f for f in sumillas_de(ruta) if f[0] in faltan] if faltan else filas


def de_programa(programa: str) -> list[tuple[int, str]]:
    facultad, codigo = PLANES[programa]
    filas = plan(planes.descargar(BASE.format(facultad, codigo)), *((12, (4, 5)) if programa == "Derecho" else ()))
    return materias(filas + [(c, n, "Obligatorio") for c, n in AGREGA.get(codigo, [])])


def main(destino: str) -> None:
    with ProcessPoolExecutor(3) as grupo, open(destino, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        for (programa, (facultad, codigo)), lista in zip(PLANES.items(), grupo.map(de_programa, PLANES)):
            for ciclo, nombre in lista:
                w.writerow(["PER", "9", programa, "grado", (ciclo + 1) // 2, f"ciclo {ciclo}", nombre, BASE.format(facultad, codigo)]
                           + [""] * (len(planes.COLUMNAS) - 8))


if __name__ == "__main__":
    main(sys.argv[1])
