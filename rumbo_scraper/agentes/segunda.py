"""A second reading that shares nothing with the first: its own text of the page and its own, blunter, way of looking.

It answers two questions the readers cannot answer about themselves:

- ``confirma``: does the page, read in another way, say that value and no other? The auditor asks it of every value.
- ``que_pasa``: a field came back empty. Did the page not say it, or did it say it and the reader missed it? Only the second is a fault
  of ours, and the two were one and the same "no lo dice" in the first run.

It is for checking, not for reading: it finds the place where a page speaks of a field, and never gives a value to publish.
"""

from __future__ import annotations

import re
import unicodedata
from html.parser import HTMLParser

NO_DICE, NO_LEIDO, NO_PUBLICABLE, VARIOS = "no_dice", "no_leido", "no_publicable", "varios"
# The team's own rules (TRASPASO.md): no range, no maximum, nothing that adds something apart ("+ tesis", "5 años con 5 meses").
NO_ES_UNA_DURACION = re.compile(r"(?i)\+|m[áa]xim[oa]|\bhasta\b|\bentre\s+\d|\d\s*(?:a|o|-|–|u)\s*\d+\s*(?:años|meses|semestres|cuatrimestres)|"
                                r"(?:años?|semestres|cuatrimestres|meses)\s+(?:m[áa]s|con|y)\s+(?:\d|un\b|la\b|el\b|defensa|tesi|trabajo|tutor|pr[áa]ctica|presentaci)")
_BLOQUES = {"p", "div", "li", "ul", "ol", "tr", "td", "th", "table", "section", "article", "main", "h1", "h2", "h3", "h4", "h5", "h6", "br", "dt", "dd", "dl", "figure", "details", "summary"}
_FUERA = {"script", "style", "noscript", "template", "nav", "footer", "svg", "select"}


class _Texto(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.partes: list[str] = []
        self.fuera: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in _FUERA:
            self.fuera.append(tag)
        elif tag in _BLOQUES:
            self.partes.append("\n")

    def handle_endtag(self, tag):
        if tag in self.fuera:
            self.fuera.reverse()
            self.fuera.remove(tag)
            self.fuera.reverse()
        elif tag in _BLOQUES:
            self.partes.append("\n")

    def handle_data(self, data):
        if not self.fuera:
            self.partes.append(data)


def texto(html: str) -> str:
    lector = _Texto()
    lector.feed(html or "")
    lector.close()
    lineas = (" ".join(l.split()) for l in "".join(lector.partes).split("\n"))
    return "\n".join(l for l in lineas if l)


def _liso(t: str) -> str:
    """Lower case and no accents, letter by letter: a place in it is the same place in the page's text."""
    return "".join((unicodedata.normalize("NFD", x)[0].lower() or x)[0] for x in t)


_EN_LETRAS = dict(zip("un uno una dos tres cuatro cinco seis siete ocho nueve diez once doce".split(), (1, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)))
_CANTIDAD = re.compile(r"\b(\d{1,2}(?:[.,]\d)?|" + "|".join(_EN_LETRAS) + r")\s*(?:\([^)\n]{1,14}\)\s*)?(y medio\s+|½\s*|1/2\s*)?"
                       r"(anos?|semestres?|cuatrimestres?|cuatrim|trimestres?|meses)\b(\s+y\s+medio)?")
_POR_ANIO = {"ano": 1, "sem": 2, "cua": 2, "tri": 4, "mes": 12}
_ROTULO_TITULO = re.compile(r"\btitul(?:o|os|acion)\b|\bgrado academico\b|\begresa\w* (?:como|con)\b|\brecib\w+ de\b|\bdiploma de\b")
_UN_GRADO = re.compile(r"\b(?:licenciad|ingenier[oa]|profesor|tecnic[oa]|contador|abogad|arquitect[oa]|medic[oa]|odontolog[oa]|psicolog[oa]|farmaceutic|bioquimic[oa]|enfermer[oa]|"
                       r"veterinari[oa]|notari[oa]|escriban|traductor|analista|disenador|nutricionista|kinesiolog[oa]|fisioterapeuta|obstetr|economista|administrador)")
_UN_POSGRADO = re.compile(r"\b(?:magister|master|maestr[oa]\b|doctor|especialista|diplomad)")
_ROTULO_MODALIDAD = re.compile(r"\bmodalidad(?:es)?\b|\bcursad[ao]\b|\bdictado\b|\bse (?:dicta|cursa|imparte)\b")


def _duraciones(t: str) -> list[tuple[float, str]]:
    liso, salida = _liso(t), []
    for m in _CANTIDAD.finditer(liso):
        antes, despues = liso[max(0, m.start() - 45):m.start()], liso[m.end():m.end() + 20]
        if not (re.search(r"\bdura(?:cion)?\b", antes) or re.match(r"\s*(?:de\s+)?duracion\b", despues)):
            continue
        n = float(m[1].replace(",", ".")) if m[1][0].isdigit() else float(_EN_LETRAS[m[1]])
        anios = (n + (0.5 if m[2] or m[4] else 0)) / _POR_ANIO[m[3][:3]]
        if anios:
            salida.append((round(anios, 3), t[max(0, m.start() - 45):m.end() + 40].replace("\n", " / ")))
    return salida


def _modalidades(t: str) -> list[tuple[str, str]]:
    liso, salida = _liso(t), []
    for m in _ROTULO_MODALIDAD.finditer(liso):
        ventana = liso[m.end():m.end() + 60]
        for patron, valor in ((r"semi\s?-?presencial|hibrid|mixt[ao]|bimodal|combinad", "Semipresencial"), (r"a distancia|virtual|on\s?-?line|en linea", "Virtual"),
                              (r"(?<!semi)(?<!semi )(?<!semi-)(?<!no )\bpresencial", "Presencial")):
            if re.search(patron, ventana):
                salida.append((valor, t[m.start():m.end() + 60].replace("\n", " / ")))
    return salida


def _titulos(t: str, posgrado: bool) -> list[str]:
    liso, salida = _liso(t), []
    for m in _ROTULO_TITULO.finditer(liso):
        if g := (_UN_POSGRADO if posgrado else _UN_GRADO).search(liso, m.end(), m.end() + 110):
            salida.append(re.split(r"[\n.;]", t[g.start():g.start() + 130])[0].strip())
    return salida


def _junto(t: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9/]+", " ", _liso(t)).split())


def confirma(html: str, campo: str, valor: object) -> bool:
    """Whether the page says that value where it speaks of the field, and nothing else there."""
    t = texto(html)
    if campo == "duracion_anios":
        return {v for v, _ in _duraciones(t)} == {round(float(valor), 3)}
    if campo == "modalidad":
        return {v for v, _ in _modalidades(t)} == {valor}
    liso = _liso(t)
    return any(_junto(str(valor)) in _junto(t[m.end():m.end() + 260]) for m in _ROTULO_TITULO.finditer(liso))


def _de_la_carrera(titulo: str, programa: str) -> bool:
    from rumbo_scraper.database.completar_titulos import es_de_la_carrera

    raiz = lambda x: {p[:5] for p in _junto(x).split() if len(p) > 4} - {"licen", "ingen", "profe", "tecni", "maest", "magis", "docto", "espec", "super", "unive", "carre"}
    return es_de_la_carrera(titulo, programa) or bool(raiz(titulo) & raiz(programa))


def que_pasa(html: str, campo: str, programa: str, nivel: str) -> tuple[str, str]:
    """(why the field is empty, the page's own words if it does speak of it)."""
    t = texto(html)
    if campo == "titulo":
        suyos = [x for x in _titulos(t, nivel in ("maestria", "doctorado", "especializacion", "posgrado")) if _de_la_carrera(x, programa)]
        if not suyos:
            return NO_DICE, ""
        return (VARIOS if len({_junto(x) for x in suyos}) > 1 else NO_LEIDO), suyos[0]
    dichos = _duraciones(t) if campo == "duracion_anios" else _modalidades(t)
    if not dichos:
        return NO_DICE, ""
    if campo == "duracion_anios" and any(NO_ES_UNA_DURACION.search(x) or re.search(r"(?i)m[íi]nim[oa]", x) or v * 2 % 1 for v, x in dichos):
        return NO_PUBLICABLE, dichos[0][1]
    return (VARIOS if len({v for v, _ in dichos}) > 1 else NO_LEIDO), dichos[0][1]
