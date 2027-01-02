"""Chile, Universidad de Santiago de Chile (USACH, code 71): the plan of each career, from the PDF its admission page links.

``admision.usach.cl/busca-tu-carreras`` lists the careers; each career page (``/carreras/<carrera>``) links one PDF under
``/sites/default/files/``, a two-page leaflet whose second page is the curriculum grid: ``SEMESTRE 1 ... SEMESTRE N`` (or
``AÑO``) headers across the top and each unit a coloured rounded box below its header. The text layer of those boxes comes
out interleaved when read line by line, so `materias_de_malla` reads the boxes themselves: the words whose centre falls inside
a box, in reading order, make the unit; the box's column says its semester. White boxes are the headers; boxes far wider than
a column (lines of the grid, legends) are left out, and so are placeholders (electivos, "Tópico", "Formación integral").

    python -m rumbo_scraper.paises.usach ARCHIVO.tsv     writes the rows for `planes cargar` (nothing is loaded here)
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from rumbo_scraper.paises import planes

PAIS, CODIGO = "CHL", "71"
BASE = "https://admision.usach.cl"
_ENCABEZADO = re.compile(r"(?i)^(semestre|nivel)\s*(\d+)$")
_RELLENO = re.compile(r"(?i)^(electivos?\b.*|optativos?\b.*|t[oó]picos?\b.*|formaci[oó]n (integral|general)\b.*"
                     r"|curso de formaci[oó]n.*|curso (de )?profundizaci[oó]n\b.*|minor\b.*|.*\bsello\b.*|práctica$"
                     r"|semestre \d+\b.*)$")


def _blanco(color) -> bool:
    if color is None:
        return True
    valores = color if isinstance(color, (tuple, list)) else (color,)
    if len(valores) == 1:
        return valores[0] >= 0.97
    if len(valores) == 4:  # CMYK
        return max(valores) <= 0.03
    return min(valores) >= 0.97


def _texto_en(caja, palabras) -> str:
    dentro = [p for p in palabras if caja["x0"] <= (p["x0"] + p["x1"]) / 2 <= caja["x1"]
              and caja["top"] <= (p["top"] + p["bottom"]) / 2 <= caja["bottom"]]
    texto = " ".join(p["text"] for p in sorted(dentro, key=lambda p: (round(p["top"]), p["x0"])))
    return re.sub(r"\s+", " ", texto).strip()


def _duplicado(texto: str) -> bool:
    """Every letter twice in a row, as a name drawn over itself reads."""
    letras = re.sub(r"\W", "", texto)
    return len(letras) >= 6 and all(letras[i] == letras[i + 1] for i in range(0, len(letras) - 1, 2))


def materias_de_malla(pdf: Path) -> list[tuple[int, str, str]]:
    """(year, semester as the grid names it, unit name), in the order of the grid, each name once."""
    import pdfplumber

    vistas: dict[str, tuple[int, str, str]] = {}
    with pdfplumber.open(pdf) as documento:
        for pagina in documento.pages[1:3]:
            palabras = pagina.extract_words(x_tolerance=1.5, y_tolerance=1)
            # a few names are drawn twice, one over the other ("FFuunnddaa..."): those boxes are read without the copy
            sin_copias = pagina.dedupe_chars().extract_words(x_tolerance=1.5, y_tolerance=1)
            cajas = [c for c in pagina.curves + pagina.rects if 25 < c["width"] < 90 and 8 < c["height"] < 60]
            # the headers: white boxes whose words read "SEMESTRE n"
            columnas: list[tuple[float, float, int]] = []
            unidades = []
            for caja in cajas:
                texto = _texto_en(caja, palabras)
                if _duplicado(texto):
                    texto = _texto_en(caja, sin_copias)
                encabezado = _ENCABEZADO.match(texto)
                if encabezado:
                    columnas.append((caja["x0"], caja["x1"], int(encabezado[2])))
                elif texto and not _blanco(caja.get("non_stroking_color")):
                    unidades.append((caja, texto))
            if not columnas:
                continue
            columnas = sorted(set(columnas))
            for caja, texto in sorted(unidades, key=lambda u: (u[0]["x0"], u[0]["top"])):
                centro = (caja["x0"] + caja["x1"]) / 2
                semestre = next((n for x0, x1, n in columnas if x0 - 3 <= centro <= x1 + 3), None)
                if semestre is None or _RELLENO.match(texto) or not re.search(r"[A-Za-zÁÉÍÓÚáéíóúñ]{3}", texto):
                    continue
                if not re.search(r"[a-záéíóúñ]", texto):  # a label in capitals (degree awarded, line of the grid)
                    continue
                texto = re.sub(r"(\w)- (\w)", r"\1\2", texto)  # a word broken at the end of a line
                texto = re.sub(r"^\*+|\s*(\(\*\)|\*+)$", "", texto).strip()  # the grid's footnote marks
                vistas.setdefault(texto, ((semestre + 1) // 2, f"semestre {semestre}", texto))
    return list(vistas.values())


def carreras() -> list[tuple[str, str]]:
    """(career page name, PDF address) for each career the admission site lists."""
    lista = planes.descargar(f"{BASE}/busca-tu-carreras").read_text(errors="ignore")
    salida = []
    for nombre in sorted(set(re.findall(r'/carreras/([a-z0-9-]+)', lista))):
        pagina = planes.descargar(f"{BASE}/carreras/{nombre}").read_text(errors="ignore")
        pdf = re.search(r'href="(/sites/default/files/[^"]+\.pdf)"', pagina)
        if pdf:
            salida.append((nombre, BASE + pdf[1]))
    return salida


# career page → (programa, nivel) as the base names it. Left out: Ingeniería Comercial (its PDF draws both mentions'
# grids at once, so a unit's semester cannot be told), Ingeniería Civil en Informática (the PDF is only the common
# cycle), and the careers whose PDF has no grid of boxes (Medicina, Terapia Ocupacional, Gestión de Personas, Ingeniería
# Estadística, Bachillerato, Contador vespertino and three pedagogies): those grids are pictures.
PROGRAMAS = {
    "administracion-publica": "ADMINISTRACION PUBLICA",
    "analisis-y-gestion-de-procesos-productivos": "ANALISIS Y GESTION DE PROCESOS PRODUCTIVOS",
    "analista-en-computacion-cientifica": "ANALISTA EN COMPUTACION CIENTIFICA / LICENCIATURA EN CIENCIA DE LA COMPUTACION",
    "arquitectura": "ARQUITECTURA",
    "astrofisica-con-mencion-en-ciencia-de-datos": "ASTROFISICA CON MENCION EN CIENCIA DE DATOS",
    "bioquimica-y-licenciatura-en-bioquimica": "BIOQUIMICA Y LICENCIATURA EN BIOQUIMICA",
    "contador-publico-y-auditor-diurno": "CONTADOR PUBLICO Y AUDITOR",
    "derecho": "DERECHO",
    "diseno-en-comunicacion-visual": "DISEÑO EN COMUNICACION VISUAL",
    "diseno-industrial": "DISEÑO INDUSTRIAL",
    "enfermeria": "ENFERMERIA",
    "ingenieria-civil-biomedica": "INGENIERIA CIVIL BIOMEDICA",
    "ingenieria-civil-en-ambiente": "INGENIERIA CIVIL EN AMBIENTE",
    "ingenieria-civil-en-biotecnologia": "INGENIERIA CIVIL EN BIOTECNOLOGIA",
    "ingenieria-civil-en-electricidad": "INGENIERIA CIVIL EN ELECTRICIDAD",
    "ingenieria-civil-en-geomensura-y-geomatica": "INGENIERIA CIVIL EN GEOMENSURA Y GEOMATICA",
    "ingenieria-civil-en-mecanica": "INGENIERIA CIVIL EN MECANICA",
    "ingenieria-civil-en-metalurgia": "INGENIERIA CIVIL EN METALURGIA",
    "ingenieria-civil-en-minas": "INGENIERIA CIVIL EN MINAS",
    "ingenieria-civil-en-obras-civiles": "INGENIERIA CIVIL EN OBRAS CIVILES",
    "ingenieria-civil-en-quimica": "INGENIERIA CIVIL EN QUIMICA",
    "ingenieria-civil-en-telematica": "INGENIERIA CIVIL EN TELEMATICA",
    "ingenieria-civil-en-territorio-y-medio-ambiente": "INGENIERIA CIVIL EN TERRITORIO Y MEDIOAMBIENTE",
    "ingenieria-civil-industrial": "INGENIERIA CIVIL INDUSTRIAL",
    "ingenieria-civil-mecatronica": "INGENIERIA CIVIL MECATRONICA",
    "ingenieria-de-alimentos": "INGENIERIA DE ALIMENTOS",
    "ingenieria-de-ejecucion-en-climatizacion":
        "INGENIERIA DE EJECUCION EN CLIMATIZACION (CALEFACCION, REFRIGERACION Y AIRE ACONDICIONADO)",
    "ingenieria-de-ejecucion-en-computacion-e-informatica": "INGENIERIA DE EJECUCION EN COMPUTACION E INFORMATICA",
    "ingenieria-de-ejecucion-en-electricidad": "INGENIERIA DE EJECUCION EN ELECTRICIDAD",
    "ingenieria-de-ejecucion-en-mecanica": "INGENIERIA DE EJECUCION EN MECANICA",
    "ingenieria-de-ejecucion-en-metalurgia": "INGENIERIA DE EJECUCION EN METALURGIA",
    "ingenieria-de-ejecucion-en-minas": "INGENIERIA DE EJECUCION EN MINAS",
    "ingenieria-de-ejecucion-en-quimica": "INGENIERIA DE EJECUCION EN QUIMICA",
    "ingenieria-de-ejecucion-industrial": "INGENIERIA DE EJECUCION INDUSTRIAL",
    "ingenieria-en-agronegocios": "INGENIERIA EN AGRONEGOCIOS",
    "ingenieria-fisica": "INGENIERIA FISICA",
    "ingenieria-matematica": "INGENIERIA MATEMATICA",
    "kinesiologia": "KINESIOLOGIA",
    "licenciatura-en-ciencias-de-la-actividad-fisica-entrenador-deportivo":
        "LICENCIATURA EN CIENCIAS DE LA ACTIVIDAD FISICA / ENTRENADOR DEPORTIVO",
    "licenciatura-en-ciencias-de-la-actividad-fisica-terapeuta-en-actividad-fisica-y-salud":
        "LICENCIATURA EN CIENCIAS DE LA ACTIVIDAD FISICA / TERAPEUTA EN ACTIVIDAD FISICA Y SALUD",
    "licenciatura-en-estudios-internacionales":
        "LICENCIATURA EN ESTUDIOS INTERNACIONALES / ANALISTA EN POLITICAS Y ASUNTOS INTERNACIONALES",
    "licenciatura-en-historia": "LICENCIATURA EN HISTORIA",
    "licenciatura-en-linguistica-aplicada-la-traduccion-ingles-japones-e-ingles-portugues":
        "LICENCIATURA EN LINGÜISTICA APLICADA A LA TRADUCCION MENCION INGLES-JAPONES O INGLES-PORTUGUES / "
        "TRADUCTOR INGLES-JAPONES O INGLES-PORTUGUES",
    "obstetricia-y-puericultura": "OBSTETRICIA Y PUERICULTURA",
    "pedagogia-en-castellano": "PEDAGOGIA EN CASTELLANO / LICENCIATURA EN EDUCACION EN CASTELLANO",
    "pedagogia-en-filosofia": "PEDAGOGIA EN FILOSOFIA",
    "pedagogia-en-fisica-y-matematica":
        "PEDAGOGIA EN FISICA Y MATEMATICA / LICENCIATURA EN EDUCACION DE FISICA Y MATEMATICA",
    "pedagogia-en-historia-y-ciencias-sociales":
        "PEDAGOGIA EN HISTORIA Y CIENCIAS SOCIALES / LICENCIATURA EN EDUCACION EN HISTORIA Y CIENCIAS SOCIALES",
    "pedagogia-en-ingles": "PEDAGOGIA EN INGLES",
    "pedagogia-en-matematica-y-computacion":
        "PEDAGOGIA EN MATEMATICA Y COMPUTACION / LICENCIATURA EN EDUCACION EN MATEMATICA Y COMPUTACION",
    "periodismo": "PERIODISMO / LICENCIATURA EN COMUNICACION SOCIAL",
    "psicologia": "PSICOLOGIA / LICENCIATURA EN PSICOLOGIA",
    "publicidad": "PUBLICIDAD",
    "quimica-y-farmacia": "QUIMICA Y FARMACIA",
    "quimica-y-licenciatura-en-quimica": "QUIMICA Y LICENCIATURA EN QUIMICA",
    "tecnico-universitario-en-analisis-quimico-y-fisico": "TECNICO UNIVERSITARIO EN ANALISIS QUIMICO Y FISICO",
    "tecnologia-en-alimentos": "TECNOLOGIA EN ALIMENTOS",
    "tecnologia-en-automatizacion-industrial": "TECNOLOGIA EN AUTOMATIZACION INDUSTRIAL",
    "tecnologia-en-construcciones": "TECNOLOGIA EN CONSTRUCCIONES",
    "tecnologia-en-mantenimiento-industrial": "TECNOLOGIA EN MANTENIMIENTO INDUSTRIAL",
    "tecnologia-en-telecomunicaciones": "TECNOLOGIA EN TELECOMUNICACIONES",
}


def escribir(destino: Path) -> None:
    filas = []
    for carrera, pdf in carreras():
        programa = PROGRAMAS.get(carrera)
        if not programa:
            continue
        nivel = "tecnicatura" if programa.startswith("TECNICO UNIVERSITARIO") else "grado"
        materias = materias_de_malla(planes.descargar(pdf))
        print(f"{len(materias):3d}  {carrera}", file=sys.stderr)
        filas += [[PAIS, CODIGO, programa, nivel, anio, periodo, nombre, pdf] for anio, periodo, nombre in materias]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow(planes.COLUMNAS)
        escritor.writerows(filas)
    print(f"{len(filas)} materias en {destino}", file=sys.stderr)


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
