"""Study plans of UNIDA (Universidad de la Integración de las Américas), from its career guide.

    python -m rumbo_scraper.paises.mallas_unida GUIA.pdf URL SALIDA.tsv

Each career has a page with its title and one with its plan: two columns of blocks, one per semester, each hanging from a white rule
beside a numeral that is drawn, not text. The blocks go left, right, left… from top to bottom, so a rule's place gives its semester.
The guide of the distance courses prints "Primer Semestre" over each block and a bullet before each subject. For a career in both, the
plan of the first one is kept."""

from __future__ import annotations

import csv
import re
import sys

import pdfplumber

INSTITUCION = "universidad-de-la-integracion-de-las-americas"
CARRERAS = {
    "DERECHO": "Derecho", "CIENCIAS POLÍTICAS": "Licenciatura en Ciencias Políticas", "ADMINISTRACIÓN DE EMPRESAS": "Administración de Empresas",
    "COMERCIO INTERNACIONAL": "Comercio Internacional", "CONTADURÍA PÚBLICA": "Contaduría Publica", "INGENIERÍA COMERCIAL": "Ingeniería Comercial",
    "PSICOLOGÍA ORGANIZACIONAL": "Licenciatura en Psicología Organizacional", "MEDICINA": "Medicina", "NUTRICIÓN": "Licenciatura en Nutrición",
    "RELACIONES INTERNACIONALES Y NEGOCIOS GLOBALES": "Licenciatura en Relaciones Internacionales y Negocios Globales",
    "INGENIERÍA INFORMÁTICA": "Ingeniería Informática", "INGENIERÍA EN SISTEMAS": "Ingeniería en Sistemas", "INGENIERÍA INDUSTRIAL": "Ingeniería Industrial",
    "INGENIERÍA ELECTRÓNICA": "Ingeniería Electrónica", "ENFERMERÍA": "Licenciatura en Enfermería",
    "KINESIOLOGÍA Y FISIOTERAPIA": "Licenciatura en Kinesiología y Fisioterapia",
}
A_DISTANCIA = {
    "ADMINISTRACIÓN PÚBLICA": "Licenciatura en Administración Pública", "BANCA Y FINANZAS": "Licenciatura en Banca y Finanzas",
    "ADMINISTRACIÓN Y GESTIÓN EMPRENDEDORA": "Licenciatura en Administración y Gestión Emprendedora",
    "ADMINISTRACIÓN Y GESTIÓN DEL TALENTO HUMANO": "Licenciatura en Administración y Gestión del Talento Humano",
    "CIENCIAS DE LA EDUCACIÓN": "Licenciatura en Ciencias de la Educación", "COMUNICACIÓN Y PUBLICIDAD": "Licenciatura en Comunicación y Publicidad",
    "ECONOMÍA Y FINANZAS": "Economía y Finanzas", "INGENIERÍA COMERCIAL Y MARKETING": "Ingeniería Comercial y Marketing",
    "INTELIGENCIA ARTIFICIAL Y ROBÓTICA": "Licenciatura en Inteligencia Artificial y Robótica", "MARKETING": "Marketing",
    "MARKETING DIGITAL": "Licenciatura en Marketing Digital", "RELACIONES INTERNACIONALES": "Relaciones Internacionales",
    "LICENCIATURA EN SISTEMAS": "Licenciatura en Sistemas",
}
ORDINALES = ("primer", "segundo", "tercer", "cuarto", "quinto", "sexto", "septimo", "octavo", "noveno", "decimo", "undecimo", "duodecimo")
FUERA = re.compile(r"(?i)^(optativa|electiva|pasant[ií]a|seminarios$|trabajo (final|de grado|de investigación)|elaboración de t[eé]sis|defensa de tesis|proyecto final"
                   r"|práctica y pasantía)")
SEGUNDOS = {"Infecciosas y Transmisibles", "Intensivos"}  # second lines that nothing in the first one announces
ERRATAS = {
    "Derecho Humanos": "Derechos Humanos", "Introduccíon a las TIC´s": "Introducción a las TIC´s", "Contablidad Avanzada": "Contabilidad Avanzada",
    "Auditoria Informática": "Auditoría Informática", "Auditoria en Informática": "Auditoría en Informática", "Auditoria de Procesos": "Auditoría de Procesos",
    "Gerencia Estatégica": "Gerencia Estratégica", "Política, Estategia y Negociación": "Política, Estrategia y Negociación",
    "Comportamiento Organizacinal": "Comportamiento Organizacional", "E-bussines": "E-Business", "Historia Diplómatica del Paraguay": "Historia Diplomática del Paraguay",
    "Estrategía y Toma de Desiciones": "Estrategia y Toma de Decisiones", "Logíca de Programación": "Lógica de Programación", "Algebra Vectorial": "Álgebra Vectorial",
    "Metodología de la Investigación Cientifíca": "Metodología de la Investigación Científica", "Termotécnia": "Termotecnia", "Calculo Diferencial": "Cálculo Diferencial",
    "Instalaciones Electricas Industriales": "Instalaciones Eléctricas Industriales", "Historia y Funadamentos de la Enfermería": "Historia y Fundamentos de la Enfermería",
    "Enfermería en Enfermerdades Infecciosas y Transmisibles": "Enfermería en Enfermedades Infecciosas y Transmisibles", "Ingles Técnico": "Inglés Técnico",
    "Administración en la Gestión de la Salud Publica": "Administración en la Gestión de la Salud Pública", "Neuronatomía": "Neuroanatomía",
    "Guarani": "Guaraní", "Guraní": "Guaraní", "Estadistica Aplicada a los Negocios": "Estadística Aplicada a los Negocios", "Fisica I": "Física I",
    "Estadistica de Marketing": "Estadística de Marketing", "Estategias de Toma de Deciones": "Estrategias de Toma de Decisiones", "E-Bussines": "E-Business",
    "E-Bussiness": "E-Business", "E- Business": "E-Business", "Mátemática II": "Matemática II", "Teoría de Automatas": "Teoría de Autómatas",
    "Sitemas Orientados a Objetos I": "Sistemas Orientados a Objetos I", "Derecho Empresaraial": "Derecho Empresarial", "Marketing Relacionl": "Marketing Relacional",
    "Metolodogía de la Investigación": "Metodología de la Investigación", "Adminsitración General": "Administración General",
    "Adminstración General": "Administración General", "Auditoria Gubernamental II": "Auditoría Gubernamental II", "Curriculum I": "Currículum I",
    "Curriculum II": "Currículum II", "Otorrinonaringología": "Otorrinolaringología", "Dietoterapia del Adulta I": "Dietoterapia del Adulto I",
}
SIGUE = re.compile(r"(?i)(\b(de|del|la|las|los|el|en|y|e|a|al|con|para|por|su|sus)|,)$")


def unir(renglones: list[str]) -> list[str]:
    """Joins the names that take two lines: the second starts in lower case, or the first ends in a preposition or a comma."""
    salida: list[str] = []
    for texto in renglones:
        if salida and (SIGUE.search(salida[-1]) or re.match(r"[a-záéíóúñ(]", texto) or texto in SEGUNDOS):
            salida[-1] += " " + texto
        else:
            salida.append(texto)
    return salida


def romanos(nombre: str) -> str:
    """The guide prints the numeral I as a lower-case L: "Derecho Romano l", "Derecho Civil lV, Contratos"."""
    return re.sub(r"\b[lVX]+\b(?=$|[,: ])", lambda m: m[0].replace("l", "I"), nombre)


def bloques(reglas: list[tuple[float, float]], renglones: list[tuple[float, float, str]]) -> list[tuple[int, str]]:
    """(semester, subject). `reglas`: (x, y) of the rules; `renglones`: (x, y, text), top to bottom."""
    filas: list[list[tuple[float, float]]] = []
    for x, y in sorted(reglas, key=lambda r: r[1]):
        if filas and y - filas[-1][0][1] < 8:
            filas[-1].append((x, y))
        else:
            filas.append([(x, y)])
    orden = [regla for fila in filas for regla in sorted(fila)]
    salida = []
    for semestre, (x, y) in enumerate(orden, 1):
        fondo = min([otro for ox, otro in orden if abs(ox - x) < 40 and otro > y + 8], default=y + 160)
        textos = [t for tx, ty, t in renglones if abs(tx - x) < 40 and y - 4 < ty < fondo - 4]
        salida += [(semestre, romanos(nombre)) for nombre in unir(textos)]
    return salida


def renglones_de(palabras: list[dict]) -> list[list[dict]]:
    """The words by printed line: two sizes of letter in one heading differ in a few points of height."""
    renglones: list[list[dict]] = []
    for w in sorted(palabras, key=lambda w: w["top"]):
        if renglones and w["top"] - renglones[-1][0]["top"] < 6:
            renglones[-1].append(w)
        else:
            renglones.append([w])
    return [sorted(r, key=lambda w: w["x0"]) for r in renglones]


def vinietas(palabras: list[dict], medio: float) -> list[tuple[int, str]]:
    """(semester, subject) of a page with written headings and bullets, read one column after the other."""
    salida = []
    for columna in (0, 1):
        semestre, nombre = 0, None
        textos = [w for w in palabras if (w["x0"] >= medio) == bool(columna)]
        textos = [w["text"] for renglon in renglones_de(textos) for w in renglon]
        for i, texto in enumerate(textos + ["Créditos"]):
            plano = texto.lower().translate(str.maketrans("áéíóú", "aeiou"))
            titulo = plano in ORDINALES and textos[i + 1:i + 2] == ["Semestre"]
            if texto.startswith("•") or titulo or texto in ("Créditos", "Horas"):
                if semestre and nombre:
                    salida.append((semestre, " ".join(nombre)))
                nombre = None
            if titulo:
                semestre = ORDINALES.index(plano) + 1
            elif texto.startswith("•"):
                nombre = [texto[1:]] if texto[1:] else []
            elif texto in ("Créditos", "Horas"):
                break
            elif nombre is not None:
                nombre.append(texto)
    return sorted(salida, key=lambda fila: fila[0])


def partir(palabras: list[dict]) -> list[tuple[float, float, str]]:
    """(x, y, text) of the printed lines, cut where a gap separates the two columns."""
    lineas: list[list[dict]] = []
    for w in sorted(palabras, key=lambda w: (round(w["top"]), w["x0"])):
        fila = next((f for f in lineas if abs(f[-1]["top"] - w["top"]) < 3 and 0 <= w["x0"] - f[-1]["x1"] < 9), None)
        if fila:
            fila.append(w)
        else:
            lineas.append([w])
    return [(f[0]["x0"], f[0]["top"], " ".join(w["text"] for w in f).replace("ﬁ", "fi").replace("ﬂ", "fl")) for f in lineas]


def paginas(ruta: str):
    """(title of the career, its blocks) of every page with a plan."""
    with pdfplumber.open(ruta) as documento:
        for pagina in documento.pages:
            reglas = [(linea["x0"], linea["top"]) for linea in pagina.lines if 150 < linea["x1"] - linea["x0"] < 260]
            if len(reglas) < 6:
                continue
            primera = min(y for _, y in reglas)
            cuerpo = pagina.filter(lambda o: o["object_type"] != "char" or o["fontname"].endswith("HelveticaNeueLTPro-Md"))
            renglones = partir(cuerpo.crop((0, primera - 4, pagina.width, pagina.height - 90)).extract_words(x_tolerance=2))
            cabeza = pagina.crop((0, 0, pagina.width, primera - 16)).extract_text_lines(return_chars=False)
            nombre = " ".join(r["text"] for r in cabeza if not re.fullmatch(r"\d+", r["text"]))
            yield pagina.page_number, nombre, bloques(reglas, renglones)


def paginas_a_distancia(ruta: str):
    with pdfplumber.open(ruta) as documento:
        for pagina in documento.pages:
            palabras = pagina.extract_words(x_tolerance=2)
            if sum(w["text"].startswith("•") for w in palabras) > 25:
                inicio = min(w["top"] for w in palabras if w["text"] == "Semestre") - 6
                renglones = [r["text"] for r in pagina.crop((0, 0, pagina.width, inicio)).extract_text_lines(return_chars=False)]
                desde = next(i for i, r in enumerate(renglones) if r.startswith("MALLA CURRICULAR"))
                yield pagina.page_number, " ".join(renglones[desde + 1:]), vinietas([w for w in palabras if inicio < w["top"] < pagina.height - 40], pagina.width / 2 - 2)


def main(argv: list[str]) -> int:
    guia, url, destino = argv
    salida = []
    hojas = list(paginas_a_distancia(guia))
    distancia = bool(hojas)
    for numero, titulo, plan in hojas or paginas(guia):
        programa = (A_DISTANCIA if distancia else CARRERAS).get(titulo)
        print(f"{numero} {titulo} -> {programa}: {len(plan)}", [sum(s == n for s, _ in plan) for n in range(1, max(s for s, _ in plan) + 1)])
        if programa:
            unicas = dict.fromkeys(((semestre + 1) // 2, ERRATAS.get(nombre, nombre)) for semestre, nombre in plan if not FUERA.match(nombre))
            salida += [["PRY", INSTITUCION, programa, "grado", str(a), "", m, url] for a, m in unicas]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        hoja = csv.writer(fh, delimiter="\t", lineterminator="\n")
        hoja.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        hoja.writerows(salida)
    print(len(salida), "filas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
