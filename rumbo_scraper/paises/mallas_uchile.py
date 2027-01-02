"""Universidad de Chile: the plan each career's page (uchile.cl/carreras/<id>/<name>) prints in tables.

    python -m rumbo_scraper.paises.mallas_uchile SALIDA.tsv CARPETA

CARPETA holds <id>.html and urls.txt. The semester comes from a heading row, from the head of the table ("Curso - SEMESTRE II") or from a "Sem." column;
where the page only gives the year, the period stays empty. A semester that comes again is another mention or
way to graduate: of those semesters only what all of them share goes in. Left out: electives and slots to choose, totals, and the pages in SIN_LEER.
"""

import csv
import html
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

CODIGO = "70"
CARRERAS = {
    "4935": "ACTUACION TEATRAL", "5049": "ADMINISTRACION PUBLICA", "4990": "ANTROPOLOGIA-ARQUEOLOGIA", "4928": "ARQUITECTURA",
    "4956": "BIOLOGIA CON MENCION EN MEDIO AMBIENTE", "4986": "BIOQUIMICA", "145750": "CIENCIA POLITICA", "8784": "CINE Y TELEVISION", "86759": "CONTADOR AUDITOR",
    "4939": "DANZA", "4997": "DERECHO", "4929": "DISEÑO", "4940": "DISEÑO TEATRAL", "5010": "ENFERMERIA", "133747": "ESTUDIOS INTERNACIONALES",
    "5011": "FONOAUDIOLOGIA", "4982": "GEOFISICA", "4933": "GEOGRAFIA", "4979": "GEOLOGIA", "4964": "INGENIERIA AGRONOMICA", "4969": "INGENIERIA CIVIL",
    "4977": "INGENIERIA CIVIL DE MINAS", "4972": "INGENIERIA CIVIL ELECTRICA", "4970": "INGENIERIA CIVIL EN BIOTECNOLOGIA",
    "4971": "INGENIERIA CIVIL EN COMPUTACION", "4973": "INGENIERIA CIVIL INDUSTRIAL", "4974": "INGENIERIA CIVIL MATEMATICA", "4976": "INGENIERIA CIVIL MECANICA",
    "4978": "INGENIERIA CIVIL QUIMICA", "4966": "INGENIERIA COMERCIAL", "4987": "INGENIERIA EN ALIMENTOS", "4957": "INGENIERIA EN BIOTECNOLOGIA MOLECULAR",
    "4967": "INGENIERIA EN INFORMACION Y CONTROL DE GESTION", "187449": "INGENIERIA EN RECURSOS HIDRICOS", "4965": "INGENIERIA EN RECURSOS NATURALES RENOVABLES",
    "4948": "INGENIERIA EN SONIDO", "4984": "INGENIERIA FORESTAL", "5012": "KINESIOLOGIA", "4937": "LICENCIATURA EN ARTES CON MENCION EN ARTES VISUALES",
    "57017": "LICENCIATURA EN ARTES CON MENCION EN COMPOSICION", "4959": "LICENCIATURA EN CIENCIAS CON MENCION EN BIOLOGIA",
    "4981": "LICENCIATURA EN CIENCIAS CON MENCION EN FISICA", "4961": "LICENCIATURA EN CIENCIAS CON MENCION EN MATEMATICAS",
    "4962": "LICENCIATURA EN CIENCIAS CON MENCION EN QUIMICA", "4999": "LICENCIATURA EN FILOSOFIA", "5000": "LICENCIATURA EN HISTORIA",
    "5005": "LICENCIATURA EN LINGÜISTICA Y LITERATURA", "5006": "LICENCIATURA EN LINGÜISTICA Y LITERATURA INGLESAS", "5013": "MEDICINA",
    "4996": "MEDICINA VETERINARIA", "5014": "NUTRICION Y DIETETICA", "5015": "OBSTETRICIA Y PUERICULTURA", "5022": "ODONTOLOGIA",
    "105478": "PEDAGOGIA EN EDUCACION BASICA", "219218": "PEDAGOGIA EN EDUCACION ESPECIAL", "219507": "PEDAGOGIA EN EDUCACION FISICA",
    "105693": "PEDAGOGIA EN EDUCACION MEDIA EN BIOLOGIA Y QUIMICA", "4963": "PEDAGOGIA EN EDUCACION MEDIA EN MATEMATICAS Y FISICA",
    "105700": "PEDAGOGIA EN EDUCACION PARVULARIA", "5025": "PERIODISMO", "4992": "PSICOLOGIA", "4988": "QUIMICA", "4958": "QUIMICA AMBIENTAL",
    "4989": "QUIMICA Y FARMACIA", "4991": "SOCIOLOGIA", "5017": "TECNOLOGIA MEDICA", "4951": "TEORIA E HISTORIA DEL ARTE", "5020": "TERAPIA OCUPACIONAL",
    "105708": "TRABAJO SOCIAL",
}
SIN_LEER = {"5017": "Tecnología Médica: four mentions mixed in the same tables", "4969": "Ingeniería Civil: three mentions in the same tables",
            "4966": "Ingeniería Comercial: two degrees from the fifth semester, 28 subjects in common", "4990": "Antropología-Arqueología: three branches, 30 in common",
            "4947": "Interpretación Musical: closed, a plan per instrument", "5026": "Bachillerato: courses to choose", "5009": "for graduates: it is not a full plan",
            "4954": "Teoría de la Música: one of three subjects to choose each semester"}
ORDINALES = ["primer", "segundo", "tercer", "cuarto", "quinto", "sexto", "septimo", "octavo", "noveno", "decimo", "undecimo", "duodecimo"]
ROMANOS = {r: n for n, r in enumerate("i ii iii iv v vi vii viii ix x xi xii xiii xiv".split(), 1)}
NUMERO = r"(\d{1,2}|" + "|".join(ORDINALES) + r"|[ivx]+)"
NO_SON = re.compile(r"\belectiv|\boptativ|cr[eé]ditos|^total|^minor\b|^requisito|^\(?\*|^nota\b|^menci[oó]n\b|^cfg\b|formaci[oó]n general\b|^[\d\s.,-]*$|^deportes?$|^libre|^curso (deportivo|art[ií]stico|menci[oó]n|transversal|libre|complementario|extradisciplinario|de formaci[oó]n complementaria)|transversal fau|^cfbt\b|^formaci[oó]n integral|^especializaci[oó]n$|^asignatura diplomado|suficiencia en ingl|^obligatorio$", re.I)


def plano(texto: str) -> str:
    return unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode().lower().strip()


def numero(texto: str) -> int | None:
    if texto.isdigit():
        return int(texto)
    return ORDINALES.index(texto) + 1 if texto in ORDINALES else ROMANOS.get(texto)


def semestres(texto: str) -> tuple[int, int] | None:
    """"SEMESTRE Nº2" -> (2, 2); "Semestre IX - X" -> (9, 10); "VIII Semestre" -> (8, 8)."""
    t = re.sub(r"\bn[o.]*\s*(?=\d)", "", plano(texto))
    m = re.search(rf"\bsemestres?\s+{NUMERO}\b(?:\s*(?:-|y)\s*{NUMERO}\b)?", t)
    if m and numero(m[1]):
        a, b = numero(m[1]), numero(m[2]) if m[2] else None
        return a, b if b and b == a + 1 else a
    m = re.search(rf"\b{NUMERO}\s+semestre\b", t)
    return (numero(m[1]),) * 2 if m and numero(m[1]) else None


def anio(texto: str) -> int | None:
    t = plano(texto)
    m = re.search(r"\b(" + "|".join(ORDINALES) + r")\s+ano\b|\b(\d)\s*o?\s+ano\b", t)
    return numero(m[1] or m[2]) if m else None


class Lineas(HTMLParser):
    """The page as a list of paragraphs (str) and rows (list of cells)."""

    def __init__(self) -> None:
        super().__init__()
        self.salida: list = []
        self.texto = ""
        self.fila: list[str] | None = None

    def _vaciar(self) -> None:
        t = " ".join(self.texto.split())
        self.texto = ""
        if not t:
            return
        if self.fila is None:
            self.salida.append(t)
        elif self.fila:
            self.fila[-1] = f"{self.fila[-1]} {t}".strip()
        else:
            self.fila.append(t)

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._vaciar()
            self.fila = []
        elif tag in ("td", "th"):
            self._vaciar()
            if self.fila is not None:
                self.fila.append("")
        elif tag in ("p", "li", "div", "table", "br", "h1", "h2", "h3", "h4", "h5"):
            self._vaciar()

    def handle_endtag(self, tag):
        if tag in ("td", "th", "p", "li", "div", "table", "h1", "h2", "h3", "h4", "h5"):
            self._vaciar()
        elif tag == "tr":
            self._vaciar()
            if self.fila and any(self.fila):
                self.salida.append(self.fila)
            self.fila = None

    def handle_data(self, data):
        self.texto += data


def limpiar(nombre: str) -> str:
    nombre = re.sub(r"\s*\(?\*+\)?|\s*\(\d\)$|\s*\((?:anual|semestral|obligatorio[^)]*|finalizado[^)]*)\)|^U\d+:\s*", "", nombre, flags=re.I)
    return " ".join(nombre.replace("\u200b", "").split()).strip(" .:-")


def leer(pagina: str) -> list[tuple[int, str, str]]:
    """(year, period, subject)."""
    p = Lineas()
    p.feed(re.sub(r"<(script|style|nav|footer).*?</\1>", "", pagina, flags=re.S))
    year = sem = None
    col_nombre = col_sem = col_caracter = None
    materias, vuelta, leidas = [], 0, 0
    for linea in p.salida:
        celdas = [linea] if isinstance(linea, str) else linea
        llenas = [c for c in celdas if c]
        cabeza = plano(" | ".join(celdas))
        es_cabeza = len(llenas) > 1 and re.search(r"\bcred|\bsct\b|\buc\b", cabeza) and re.search(r"curso|asignatura|actividad curricular|semestre|unidades de trabajo", cabeza)
        if es_cabeza or len(llenas) == 1 and len(llenas[0]) < 90:
            s = semestres(" ".join(llenas))
            a = anio(" ".join(llenas))
            if s and sem and s[0] <= sem[0] and len(materias) > leidas:
                vuelta += 1
            if s:
                leidas = len(materias)
                sem = s
                year = (s[0] + 1) // 2
            elif a:
                year, sem = a, None
        if es_cabeza:
            nombres = [plano(c) for c in celdas]
            col_nombre = next(i for i, c in enumerate(nombres) if re.search(r"curso|asignatura|actividad|semestre|unidades de trabajo", c))
            col_sem = next((i for i, c in enumerate(nombres) if i != col_nombre and re.match(r"sem|ano o sem", c)), None)
            col_caracter = next((i for i, c in enumerate(nombres) if re.match(r"caracter|tipo|regimen", c)), None)
            continue
        if isinstance(linea, str) or len(llenas) < 2 or col_nombre is None or year is None or len(celdas) <= col_nombre:
            continue
        nombre = limpiar(celdas[col_nombre])
        caracter = plano(celdas[col_caracter]) if col_caracter is not None and col_caracter < len(celdas) else ""
        if len(nombre) < 3 or NO_SON.search(nombre) or re.match(r"elect|optat|libre", caracter) and not re.match(r"seminario de (grado|t[ií]tulo)", nombre, re.I):
            continue
        periodo = ""
        if sem:
            periodo = f"semestre {sem[0]}" if sem[0] == sem[1] else "anual"
        elif col_sem is not None and col_sem < len(celdas):
            t = plano(celdas[col_sem])
            n = numero(t) if t else None
            if n and (n + 1) // 2 == year:
                periodo = f"semestre {n}"
            elif n in (1, 2):
                periodo = f"semestre {2 * year - 2 + n}"
            elif re.search(r"anual|1\D+2|\bi\D+ii\b", t):
                periodo = "anual"
        materias.append((vuelta, year, periodo, nombre))
    if not vuelta:
        return [m[1:] for m in materias]
    pasan: dict[tuple, set[int]] = {}
    for v, y, periodo, _ in materias:
        pasan.setdefault((y, periodo), set()).add(v)
    suyas = {v: {plano(n) for w, _, _, n in materias if w == v} for v in range(vuelta + 1)}
    return [(y, periodo, n) for v, y, periodo, n in materias if v == min(pasan[y, periodo]) and all(plano(n) in suyas[w] for w in pasan[y, periodo])]


def main(destino: str, carpeta: Path) -> None:
    urls = {u.split("/")[4]: u for u in (carpeta / "urls.txt").read_text().split()}
    filas = []
    for id_, url in sorted(urls.items()):
        if id_ in SIN_LEER or id_ not in CARRERAS:
            continue
        vistas = set()
        for year, periodo, nombre in leer((carpeta / f"{id_}.html").read_text(encoding="utf-8", errors="ignore")):
            if (nombre, year, periodo) not in vistas:
                vistas.add((nombre, year, periodo))
                filas.append(["CHL", CODIGO, CARRERAS[id_], "grado", year, periodo, nombre, url])
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        escritor.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
