"""Plans of the Universidad Nacional de Ucayali (SUNEDU 35): the 2024 plan its registry office publishes for each career.

In the PDF's own text order every course is one line: [cycle] [requisites -] name, credits, five hour columns, code, two letters.
Only the "OBLIGATORIO" part is read. Not loaded: electives, internships, thesis, extracurricular activities.

    python -m rumbo_scraper.paises.mallas_unu SALIDA.tsv
"""
from __future__ import annotations

import csv
import re
import subprocess
import sys
from urllib.parse import quote

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON
from rumbo_scraper.verificacion import plano

BASE = "https://unu.edu.pe/portal/images/pdf/2026/PLAN%20DE%20ESTUDIOS%202024-"
SEC = "Educación Secundaria Especialidad "
PLANES = {
    "Administración": "ADMINISTRACION", "Agronomía": "AGRONOMIA", "Ciencias de la Comunicación": " CIENCIAS DE LA COMUNICACION", "Contabilidad": "CONTABILIDAD",
    "Derecho": "DERECHO", "Economía y Negocios Internacionales": " ECONOMIA", "Educación Inicial": " EDUCACION INICIAL", "Educación Primaria": " EDUCACION PRIMARIA",
    SEC + "Ciencias Naturales y Medio Ambiente": " ESPECIALIDAD CIENCIAS NATURALES", SEC + "Ciencias Sociales y Educación Intercultural": " ESPECIALIDAD CIENCIAS SOCIALES",
    SEC + "Idioma Inglés": " ESPECIALIDAD IDIOMA INGLS", SEC + "Lengua y Literatura": " ESPECIALIADAD LENGUA Y LITERATURA",
    SEC + "Matemática, Física e Informática": " ESPECIALIDAD MATEMTICAS E INFORMTICA", "Enfermería": "ENFERMERIA", "Ingeniería Agroindustrial": "INGENIERIA AGROINDUSTRIAL",
    "Ingeniería Ambiental": " INGENIERIA AMBIENTAL", "Ingeniería Civil": " INGENIERIA CIVIL", "Ingeniería de Sistemas": " INGENIERIA DE SISTEMAS",
    "Ingeniería Forestal": "INGENIERIA FORESTAL", "Medicina Humana": " MEDICINA HUMANA", "Psicología": "PSICOLOGIA",
}
CICLOS = "I II III IV V VI VII VIII IX X XI XII XIII XIV".split()
CURSO = re.compile(r"^(?:([IVX]+) )?(.*?) ?\b(\d+)((?: (?:\d+|-)){5}) ?(\S*) [A-Z]{1,2}(?: [A-Z]{1,2})?$")
REQUISITO = re.compile(r"^(?:(?:[A-Z][A-Z-]*\d[\w-]*|\d+ Cred\.(?: OBLIGATORIO)?|TODO CURSO(?: ANTERIOR)?)[ ,]*(?:- ?)?)+(?=\S)")
FUERA = re.compile(r"\belectiv[oa]s?\b|\bpract(icas?|\.)? ?(pre|profes)|^ppp|\btesis\b|trabajo de investigacion|internado|extracurricular|^(arte|deporte)( [iv]+)?$")


def materias(texto: str) -> tuple[list[tuple[int, str]], list[str]]:
    """([(cycle, name as printed)], lines with a name that are not courses) of the compulsory part."""
    ciclo, dentro, salida, raras = 0, False, [], []
    for linea in (" ".join(x.split()) for x in texto.split("\n")):
        if re.match(r"(CURSOS )?ELECTIVOS?( ESPEC.*)?$|ACTIVIDAD EXTRA|EXTRACURRICULAR", linea):
            dentro = False
        elif linea == "OBLIGATORIO":
            dentro = True
        elif linea.startswith(("Impreso", "Nro.")):
            dentro = False
        elif dentro and (m := CURSO.match(linea)):
            if m[1]:
                ciclo = CICLOS.index(m[1]) + 1 if m[1] in CICLOS else 0
            nombre = REQUISITO.sub("", m[2]).strip()
            if ciclo and nombre:
                salida.append((ciclo, nombre))
        elif dentro and re.search(r"[A-Z]{3}", linea):
            raras.append(linea)
    return salida, raras


def con_espacios(nombre: str, dibujado: str) -> str:
    """The name with the spaces of the page's layout: the raw order loses some ("FISIOLOGIAANIMAL")."""
    letras = nombre.replace(" ", "")
    m = re.search(r"(?<!\S)" + " ?".join(map(re.escape, letras)), dibujado)
    return m[0] if m and m[0].count(" ") > nombre.count(" ") else nombre


def texto(ruta, modo: str) -> str:
    return subprocess.run(["pdftotext", modo, str(ruta), "-"], stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True).stdout


def leer(programa: str) -> tuple[list[tuple[int, str]], list[str]]:
    ruta = planes.descargar(direccion(programa))
    lista, raras = materias(texto(ruta, "-raw"))
    dibujado = texto(ruta, "-layout")
    return [(c, con_espacios(n, dibujado)) for c, n in lista], raras


def direccion(programa: str) -> str:
    return BASE + quote(PLANES[programa]) + ".pdf"


# Letters the PDF sets so close that the space is lost. Its abbreviations stay as printed.
PEGADAS = [(r"(?<=[A-ZÁÉÍÓÚÑ]{3}IA)(?=ASISTIDA)", " "), (r"\bYALCANT", "Y ALCANT"), (r"\bLAADMIN", "LA ADMIN"), (r"\s*\(\*\)", "")]


# Accents the capitals leave out, and evident typing errors of the source (these need the user's acceptance).
PALABRAS = {
    "amazonica": "amazónica", "amazonicos": "amazónicos", "andragogia": "andragogía", "aserrio": "aserrío", "romanisticas": "romanísticas", "atmosferico": "atmosférico",
    "albañileria": "albañilería", "peru": "Perú", "perú": "Perú", "sismica": "sísmica", "psicoterapeutica": "psicoterapéutica", "vernacula": "vernácula",
    "toxicológica": "toxicológica", "siquiatria": "siquiatría", "carnicas": "cárnicas", "fisicay": "física y", "semiologiay": "semiología y",
    "cientfiica": "científica", "pegagogica": "pedagógica", "etca": "ética", "agroindrustrial": "agroindustrial", "tecnológia": "tecnología",
}


def limpio(nombre: str) -> str:
    for mal, bien in PEGADAS:
        nombre = re.sub(mal, bien, nombre)
    nombre = re.sub(r"[a-záéíóúñ]+", lambda m: PALABRAS.get(m[0], m[0]), con_acentos(nombre.upper()).replace("Etca ", "Ética "))
    nombre = re.sub(r"\.(?=[a-záéíóú]{2})", ". ", nombre).replace(",familia", ", familia").replace("tic's", "TIC's").replace("Tic's", "TIC's")
    return nombre[0].upper() + nombre[1:]


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        for programa in PLANES:
            lista, raras = leer(programa)
            print(programa, len(lista), [sum(c == i for c, _ in lista) for i in range(1, max(c for c, _ in lista) + 1)], raras)
            vistas = set()
            for ciclo, nombre in lista:
                p = plano(nombre)
                if NO_SON.search(p) or FUERA.search(p) or p in vistas:
                    continue
                vistas.add(p)
                w.writerow(["PER", "35", programa, "grado", (ciclo + 1) // 2, f"ciclo {ciclo}", limpio(nombre), direccion(programa)] + [""] * (len(planes.COLUMNAS) - 8))


if __name__ == "__main__":
    main(sys.argv[1])
