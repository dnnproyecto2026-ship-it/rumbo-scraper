"""Plans of the Universidad Femenina del Sagrado Corazón (SUNEDU 20): one-page grids, a column per cycle and a box per course.

Left out: Educación Especial (the grid's mention is not one of the registry's two) and Educación Primaria con Mención en Idioma Inglés (no grid).
Not loaded: electives, specialities chosen by the student, internships, thesis, the legend.

    python -m rumbo_scraper.paises.mallas_unife SALIDA.tsv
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

BASE = "https://unife.edu.pe/wp-content/uploads/"
PLANES = {
    "Administración de Negocios Internacionales": "Malla_2026_Negocios", "Arquitectura": "Malla_2026_Arquitectura",
    "Ciencias de la Comunicación": "Malla_2026_Comunicaciones", "Contabilidad y Finanzas": "Malla_2026_Contabilidad", "Derecho": "Malla_2026_Derecho",
    "Derecho (Horario diferenciado)": "Malla_2026_Derecho_HD", "Educación Inicial": "Malla_2026_EDU_Inicial", "Educación Primaria": "Malla_2026_EDU_Primaria",
    "Ingeniería de Sistemas y Gestión de Tecnologías de Información": "Malla_2020_Ingenieria", "Nutrición y Dietética": "Malla_2026_Nutricion",
    "Nutrición y Dietética (Horario diferenciado)": "Malla_2026_Nutricion_HD", "Psicología (Horario Diferenciado)": "Malla_2026_Psicologia_HD",
    "Psicología (Horario Normal)": "Malla_2026_Psicologia", "Traducción e Interpretación": "Malla_2026_Traduccion",
    "Traducción e Interpretación con Mención en Inglés y Portugués": "Malla_2026_Traduccion_HD",
}
CICLOS = "I II III IV V VI VII VIII IX X XI XII".split()
FUERA = re.compile(r"electiv|practicas? pre|^profesional ii?:|\btesis\b|trabajo de investigacion|^seminario (de|proyecto de) investigacion|^ ?area|malla vigente|especiali[dz]a"
                   r"|^ix y x|^actividades de desarrollo|supervision interna|^aaaaa|^\d+$|^investigacion$|^axiologica$|^generales$")
# In Derecho and Comunicación the boxes below these belong to the speciality each student chooses.
CORTE = {"Malla_2026_Comunicaciones": re.compile(r"^electivo"), "Malla_2026_Derecho": re.compile(r"^especialidades|^c(ef|ea|ec)\b")}
# Names whose letters the PDF sets apart or in several boxes, and evident typing errors of the source (these need the user's acceptance).
NOMBRES = """Biología molecular|Genética, crecimiento y desarrollo|Bases y estándares nutricionales|Anatomía e histología humana|Análisis de alimentos|Microbiología y parasitología
Nutrición de carbohidratos|Nutrición de lípidos|Nutrición de proteínas|Nutrición de micronutrientes|Fundamentos de la dietética|Fisiopatología de la nutrición
Métodos de valoración antropométrica|Educación alimentaria e innovación|Nutrición animal comparada|Evaluación y diagnóstico nutricional|Innovación tecnología y producción de alimentos
Dietoterapia y soporte nutricional|Nutrición y suplementación en el deporte|Historia de la cultura peruana|Multimedia y diseño gráfico|Sistemas electrónicos digitales
Modelamiento de sistemas|Redes y transmisiones de datos|Sistemas integrados de gestión E.R.P. y S.C.M.|Administración del data center|Taller de emprendimiento y disrupción tecnológica
Inteligencia artificial y sistemas expertos|Sistemas de gestión de calidad en la informática|Traducción general inglés|Crónicas y entrevistas|Periodismo multiplataforma|Marketing digital
Administración y operación de base de datos|Metrados, costos y presupuesto|Administración logística|Derecho de comercio internacional|Comportamiento y audiencias|Teología y compromiso social""".replace("\n", "|").split("|")
ERRATAS = {"Cultura e indentidad nacional": "Cultura e identidad nacional", "Macroecnomía": "Macroeconomía", "Correción, edición y maquetación": "Corrección, edición y maquetación",
           "Taller de tópicos en ingenería de sistemas": "Taller de tópicos en ingeniería de sistemas", "Planemiento estratégico": "Planeamiento estratégico",
           "A axiología": "Axiología", "Ética profesional y y bioética": "Ética profesional y bioética", "Teología c ompromiso social": "Teología y compromiso social",
           "Metodos de estudios": "Métodos de estudios"}


def letras(t: str) -> str:
    return re.sub(r"[^a-zñ0-9]", "", plano(t))


CLAVES = {letras(n): n for n in NOMBRES}


def unir(cajas: list[str]) -> list[str]:
    """Consecutive boxes of a column whose letters add up to one of the known names become that name."""
    salida, i = [], 0
    while i < len(cajas):
        for n in range(4, 0, -1):
            if (nombre := CLAVES.get(letras(" ".join(cajas[i:i + n])))) and i + n <= len(cajas):
                break
        else:
            n, nombre = 1, cajas[i]
        salida.append(nombre)
        i += n
    return salida


def cajas_de(pagina) -> list[tuple[int, str]]:
    """[(cycle, text of the box)] from the drawn boxes, each in the column of the nearest heading."""
    palabras, cab = pagina.extract_words(x_tolerance=1.5), {}
    for a in palabras:
        for b in palabras:
            romano = a["text"].strip("°.")
            if romano in CICLOS and b["text"].upper().startswith("CICLO") and abs(a["top"] - b["top"]) < 4 and (0 < b["x0"] - a["x1"] < 12 or 0 < a["x0"] - b["x1"] < 12):
                cab[CICLOS.index(romano) + 1] = ((min(a["x0"], b["x0"]) + max(a["x1"], b["x1"])) / 2, b["bottom"])
    cajas = {tuple(round(v, 1) for v in c) for t in pagina.find_tables() for c in t.cells}
    cajas |= {tuple(round(r[k], 1) for k in ("x0", "top", "x1", "bottom")) for r in pagina.rects if r["width"] > 30 and r["height"] > 10}
    inicio, grupos = min(y for _, y in cab.values()), {}
    for a in palabras:
        x, y = (a["x0"] + a["x1"]) / 2, (a["top"] + a["bottom"]) / 2
        dentro = [c for c in cajas if c[0] - 1 <= x <= c[2] + 1 and c[1] - 1 <= y <= c[3] + 1 and c[2] - c[0] < pagina.width / 3]
        if y >= inicio and dentro:
            grupos.setdefault(min(dentro, key=lambda c: (c[2] - c[0]) * (c[3] - c[1])), []).append(a)
    filas = []
    for caja, ps in grupos.items():
        ps.sort(key=lambda a: (round(a["top"] / 3), a["x0"]))
        medio = (caja[0] + caja[2]) / 2
        ciclo = min(cab, key=lambda k: abs(cab[k][0] - medio))
        filas.append([ciclo, abs(cab[ciclo][0] - medio), min(a["top"] for a in ps), max(a["bottom"] for a in ps), " ".join(a["text"] for a in ps)])
    salida = []
    for f in sorted(filas, key=lambda f: (f[0], f[2])):
        if salida and salida[-1][0] == f[0] and f[2] - salida[-1][3] < 3.2 and abs(salida[-1][1] - f[1]) < 12:
            salida[-1][3], salida[-1][4] = f[3], salida[-1][4] + " " + f[4]
        else:
            salida.append(f)
    return [(f[0], f[4]) for f in salida]


def limpio(t: str) -> str:
    if t in NOMBRES:
        return t
    t = re.sub(r"(?<=\w)- (?=\w)", "-", t)
    n = con_acentos(t.upper()).rstrip(" .")
    n = re.sub(r"^Ia para\b", "IA para", re.sub(r"(?<=\d)o\b", "°", n))
    return ERRATAS.get(n, n)


def leer(archivo: str) -> list[tuple[int, str]]:
    import pdfplumber
    logging.disable(logging.CRITICAL)
    with pdfplumber.open(planes.descargar(BASE + archivo + ".pdf")) as pdf:
        cajas = cajas_de(pdf.pages[0])
    salida, vistas = [], set()
    for ciclo in sorted({c for c, _ in cajas}):
        for texto in unir([t for c, t in cajas if c == ciclo]):
            p = plano(texto)
            if archivo in CORTE and CORTE[archivo].search(p):
                break
            if NO_SON.search(p) or FUERA.search(p) or "(E)" in texto or letras(texto).startswith("trabajodeinv") or p in vistas:
                continue
            vistas.add(p)
            salida.append((ciclo, limpio(texto)))
    return salida


def main(destino: str) -> None:
    with ProcessPoolExecutor(3) as grupo, open(destino, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        for (programa, archivo), lista in zip(PLANES.items(), grupo.map(leer, PLANES.values())):
            for ciclo, nombre in lista:
                w.writerow(["PER", "20", programa, "grado", (ciclo + 1) // 2, f"ciclo {ciclo}", nombre, BASE + archivo + ".pdf"] + [""] * (len(planes.COLUMNAS) - 8))


if __name__ == "__main__":
    main(sys.argv[1])
