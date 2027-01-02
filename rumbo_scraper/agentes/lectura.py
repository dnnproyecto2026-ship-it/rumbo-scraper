"""What a specialist does, in code: read an official page with the repository's own readers, and keep the proof.

Every value comes with the literal line it was read from. The auditor reads the page again on its own and asks that
line to be there and to say that value, so nothing rests on the reader's word.
"""

from __future__ import annotations

import html as html_
import re
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup

from rumbo_scraper.agentes import lectores, segunda
from rumbo_scraper.agentes.descarga import Lector, NoEsta, NoEsLaSuya, Pagina
from rumbo_scraper.agentes.huecos import es_suyo
from rumbo_scraper.database.completar_titulos import es_de_la_carrera
from rumbo_scraper.database.exportar_catalogo import _UN_CICLO
from rumbo_scraper.normalizers.text import comparison_key
from rumbo_scraper.parsers import generico
from rumbo_scraper.parsers.datos_posgrado import _ROTULO_DE_MODALIDAD, _lineas, _primero, datos_de_posgrado
from rumbo_scraper.parsers.duracion import duracion_de_la_pagina
from rumbo_scraper.parsers.titulo import titulo_de_la_pagina
from rumbo_scraper.parsers.unidad import es_la_pagina_de
from rumbo_scraper.verificacion import _VACIAS, es_oficial, nombra_la_carrera, plano

POSGRADO = {"maestria", "doctorado", "especializacion", "posgrado"}
# The importer's own words: "Híbrida" there reads as presencial.
_MODALIDAD = {"Híbrida": "Semipresencial", "Presencial": "Presencial", "Virtual": "Virtual"}


# How the sites outside Argentina say it, turned into the words the repository's readers already know. Each came from a page of the first run.
_OTRAS_FORMAS = (
    # "Titulación" / "Doctor en Ciencias de la Educación" (Nihon Gakko); "Titulación: Magíster en Salud".
    (re.compile(r"(?im)^\s*titulaci[oó]n(?:\s+(?:otorgada|obtenida|final|a\s+obtener))?\s*(?::\s*|\n\s*)"), "Título otorgado: "),
    # "El título otorgado por la carrera es el de Ingeniero en Energía o Ingeniera en Energía." (Politécnica de la UNA)
    (re.compile(r"(?i)\b(?:el\s+)?t[íi]tulo\s+(?:que\s+)?otorga(?:do)?\b[^.:\n]{0,70}?\s(?:es|ser[áa])\s+(?:el\s+)?(?:de\s+|:\s*)"), "\nTítulo otorgado: "),
    # "La duración de la carrera de Doctorado en Ciencias Ambientales es de tres años." (Ciencias, Udelar)
    (re.compile(r"(?i)\bduraci[oó]n\s+(?:total\s+)?de(?:l|\s+la|\s+el)\s+(?:carrera|programa|plan|maestr[íi]a|doctorado|especializaci[oó]n|diploma)\b[^.:\n\d]{0,110}?\s+es\s+de\s+"), "Duración: "),
    # "Modalidad de cursado" / "La carrera se dicta de forma presencial." (ORT). Not "presencial o virtual", which is a choice, nor "no presencial".
    (re.compile(r"(?i)\b(?:la|el|esta|este)\s+(?:carrera|programa|licenciatura|tecnicatura|maestr[íi]a|doctorado|especializaci[oó]n|diplomado?|posgrado)\s+se\s+(?:dicta|cursa|imparte)\s+"
                r"(?:de\s+(?:forma|manera)|en\s+(?:forma|modalidad|formato)|bajo\s+(?:la\s+)?modalidad)\s+(?![^.;\n]*\b(?:o|u|no|opci[oó]n|opcional)\b)(?=[^.;\n]{5,60}(?:[.;]|$))", re.M), "\nModalidad: "),
)


def _una_forma(titulo: str) -> str:
    """"Ingeniero en Energía o Ingeniera en Energía" is one degree in its two forms: the first."""
    partes = re.split(r"\s+(?:o|u|/)\s+", titulo)
    raiz = lambda x: re.sub(r"[oa]\b", "", comparison_key(x))
    return partes[0] if len(partes) == 2 and raiz(partes[0]) == raiz(partes[1]) else titulo


def _los_de_siempre(html: str, programa: str, nivel: str) -> dict[str, object]:
    if nivel in POSGRADO:
        d = datos_de_posgrado(html, programa)
        meses = d["duracion_meses"]
        return {"duracion_anios": meses / 12 if meses and meses % 6 == 0 else None, "titulo": d["titulo_otorgado"],
                "modalidad": _MODALIDAD.get(d["modalidad"] or "")}
    titulo = titulo_de_la_pagina(html, programa)
    return {"duracion_anios": duracion_de_la_pagina(html), "titulo": titulo if titulo and es_de_la_carrera(titulo, programa) else None,
            "modalidad": _MODALIDAD.get(_primero(_lineas(html), _ROTULO_DE_MODALIDAD, generico.modalidad) or "")}


def valores(html: str, programa: str, nivel: str, sitio: str = "") -> dict[str, object]:
    """What the page says of the programme, only if it says it once and clearly: by the reader of its level, by the same one over the other ways
    of saying it, and by the site's own reader if a round adopted one."""
    dicho = _los_de_siempre(html, programa, nivel)
    if any(v is None for v in dicho.values()):
        texto = otro = "\n".join(_lineas(html))
        for patron, asi in _OTRAS_FORMAS:
            otro = patron.sub(asi, otro)
        if otro != texto:
            mas = _los_de_siempre(_pagina_de(otro), programa, nivel)
            dicho = {c: mas.get(c) if v is None else v for c, v in dicho.items()}
    dicho |= lectores.leer(sitio, html, programa, nivel)
    return {**dicho, "titulo": _una_forma(dicho["titulo"]) if dicho["titulo"] else None}


def _pagina_de(texto: str) -> str:
    return "<html><body><main>" + "".join(f"<p>{html_.escape(l)}</p>" for l in texto.split("\n")) + "</main></body></html>"


def relee(evidencia: str, programa: str, nivel: str, campo: str, sitio: str = "") -> object:
    """What the proof alone says: the same reader over that line and nothing else."""
    return valores(_pagina_de(evidencia), programa, nivel, sitio).get(campo)


def evidencia(html: str, programa: str, nivel: str, campo: str, valor: object, sitio: str = "") -> str | None:
    """The shortest run of the page's own lines that says the value by itself."""
    lineas = _lineas(html)
    for largo in (1, 2, 3):
        for i in range(len(lineas) - largo + 1):
            texto = "\n".join(lineas[i:i + largo])
            if len(texto) <= 400 and relee(texto, programa, nivel, campo, sitio) == valor:
                return texto
    return None


def dice_literal(html: str, texto: str) -> bool:
    return plano(texto) in plano("\n".join(_lineas(html)))


def no_es_la_suya(html: str, datos: dict) -> str | None:
    """Why the page is not this career's. In Argentina its title or heading has to name it, as the scraper's own readers ask, and a cycle
    for who already has a degree is not the career: rumboi does not publish it."""
    if not nombra_la_carrera(html, datos["programa"]):
        return "la página no nombra la carrera"
    if datos["clave"].startswith("AR:"):
        if not es_la_pagina_de(html, datos["programa"]):
            return "la página no es la propia de la carrera"
        if datos["nivel"] not in POSGRADO and _UN_CICLO.search(comparison_key(" ".join(x.get_text(" ") for x in BeautifulSoup(html, "html.parser").select("title, h1")))):
            return "la página es de un ciclo para quien ya tiene un título"
    return None


_MEDIO = re.compile(r"(?i)plan(?:es)?[-_ ]de[-_ ]estudio|perfil|t[íi]tul|duraci|modalidad|malla|informaci[oó]n[-_ ]general|presentaci|acerca|ficha|sobre[-_ ]la[-_ ]carrera")


def relacionadas(pagina: Pagina, datos: dict, tope: int) -> list[str]:
    """The career's other pages, as its own page links them: those under its address first, then those that promise what is missing and name it."""
    propia, tema = urlsplit(pagina.url), _palabras(datos["programa"]) - _DE_OTRO_TIPO
    dentro, cerca = [], []
    for a in BeautifulSoup(pagina.html, "html.parser").find_all("a", href=True):
        try:
            url = urljoin(pagina.url, a["href"].strip()).split("#")[0]
            ruta = urlsplit(url).path
        except ValueError:
            continue
        if not _es_web(url) or re.search(r"(?i)\.(?:pdf|docx?|xlsx?|pptx?|jpe?g|png|gif|webp|zip|mp4)$", ruta) or urlsplit(url).netloc != propia.netloc or ruta.rstrip("/") == propia.path.rstrip("/"):
            continue
        if not _MEDIO.search(ruta.rsplit("/", 2)[-1] + ruta.rstrip("/").rsplit("/", 1)[-1] + " " + a.get_text(" ")):
            continue
        if len(propia.path) > 3 and ruta.startswith(propia.path.rstrip("/") + "/"):
            dentro.append(url)
        elif tema and tema <= _palabras(ruta):
            cerca.append(url)
    return list(dict.fromkeys(dentro + cerca))[:tope]


def leer_oferta(datos: dict, lector: Lector, otras: int = 2) -> dict:
    """The task's fields read from its page, and what it does not say from the career's other pages:
    ``{"observaciones": [...], "sin_dato": {field: reason}, "clases": {field: why, by segunda}, "pistas": {field: the page's words}, "paginas": {url: html}}``."""
    pagina: Pagina = lector.leer(datos["url"])
    if not es_suyo(pagina.url, datos["sitio"]):
        raise NoEsLaSuya(f"la página lleva a otro sitio: {urlsplit(pagina.url).netloc}")
    if motivo := no_es_la_suya(pagina.html, datos):
        raise NoEsLaSuya(motivo)
    r = {"observaciones": [], "sin_dato": {}, "clases": {}, "pistas": {}, "paginas": {}}
    _leer_pagina(pagina, datos["url"], datos["campos"], datos, r)
    faltan = lambda: [c for c, clase in r["clases"].items() if clase == segunda.NO_DICE]
    for url in relacionadas(pagina, datos, otras) if faltan() else []:
        if not faltan():
            break
        try:
            otra = lector.leer(url)
        except Exception:   # (a second page that does not answer takes nothing from what the first one said)
            continue
        if es_suyo(otra.url, datos["sitio"]) and not no_es_la_suya(otra.html, datos):
            _leer_pagina(otra, url, faltan(), datos, r)
    return r


_MOTIVO = {segunda.NO_DICE: "la página no lo dice", segunda.NO_LEIDO: "la página lo dice y el lector no lo entendió",
           segunda.NO_PUBLICABLE: "la página lo da con un rango, un máximo o algo aparte: no se publica", segunda.VARIOS: "la página da más de un valor"}


def _leer_pagina(pagina: Pagina, pedida: str, campos: list[str], datos: dict, r: dict) -> None:
    programa, nivel, sitio = datos["programa"], datos["nivel"], datos["sitio"]
    leidos = valores(pagina.html, programa, nivel, sitio)
    r["paginas"][pagina.url] = pagina.html
    for campo in campos:
        valor = leidos.get(campo)
        prueba = evidencia(pagina.html, programa, nivel, campo, valor, sitio) if valor is not None else None
        if prueba is None or (campo == "duracion_anios" and segunda.NO_ES_UNA_DURACION.search(prueba)):
            clase, pista = segunda.que_pasa(pagina.html, campo, programa, nivel)
            if prueba is not None:
                clase, pista = segunda.NO_PUBLICABLE, prueba
            elif valor is not None:
                clase, pista = segunda.NO_LEIDO, pista or f"leído {valor}, sin una línea que lo pruebe sola"
            if clase != segunda.NO_DICE or campo not in r["clases"]:
                r["sin_dato"][campo], r["clases"][campo] = _MOTIVO[clase], clase
                r["pistas"][campo] = pista[:200]
            continue
        for x in ("sin_dato", "clases", "pistas"):
            r[x].pop(campo, None)
        r["observaciones"].append({"campo": campo, "valor": valor, "url_oficial": pagina.url, "pedida": pedida, "evidencia": prueba, "huella": pagina.huella,
                                   "verificado_en": pagina.leida_en, "estado": "sin_auditar"})


# ------------------------------------------------------------------------------------------------ finding each page
_LOC = re.compile(r"<loc>\s*(?:<!\[CDATA\[)?\s*([^<\]\s]+)", re.I)


def _palabras(texto: str) -> set[str]:
    return {p for p in re.split(r"[^a-z0-9]+", comparison_key(unquote(texto))) if len(p) > 1 and p not in _VACIAS}


def direcciones(sitio: str, lector: Lector, tope: int = 40) -> list[str]:
    """Every address the site's own sitemaps give (at most ``tope`` files)."""
    base = f"https://{sitio}"
    pendientes = list(lector.robots(base + "/").site_maps() or []) or [base + "/sitemap.xml"]
    vistos, salida = set(), []
    while pendientes and len(vistos) < tope:
        mapa = pendientes.pop(0)
        if mapa in vistos or not es_oficial(mapa, base):
            continue
        vistos.add(mapa)
        try:
            texto = lector.leer(mapa).html
        except NoEsta:
            continue
        urls = [urljoin(mapa, html_.unescape(u)) for u in _LOC.findall(texto)]
        if "<sitemapindex" in texto[:3000].lower():
            pendientes += urls
        else:
            salida += urls
    return salida


_TIPOS = {"grado": set(), "pregrado": set(), "tecnicatura": {"tecnicatura", "tecnico", "tecnica"}, "maestria": {"maestria", "maestrias", "magister", "master"},
          "doctorado": {"doctorado", "doctorados"}, "especializacion": {"especializacion", "especialidad", "segunda"}}
_DE_OTRO_TIPO = set().union(*_TIPOS.values()) | {"diplomado", "diplomatura", "curso", "noticia", "noticias", "evento", "eventos", "blog"}


def ubicar(programas: list[dict], urls: list[str]) -> dict[str, str]:
    """Programme key -> its page, where exactly one address of the site has its name: all its words, and none of another kind."""
    ultimas = [(u, _palabras(urlsplit(u).path.rstrip("/").split("/")[-1]), _palabras(urlsplit(u).path)) for u in dict.fromkeys(urls) if _es_web(u)]
    salida = {}
    for p in programas:
        propias = _palabras(p["programa"])
        tipo = _TIPOS.get(p["nivel"], set())
        tema = propias - _DE_OTRO_TIPO
        if not tema:
            continue
        sirven = [u for u, final, ruta in ultimas if tema <= final and len(final - propias - tipo) <= 1
                  and not (ruta & _DE_OTRO_TIPO) - tipo and (not tipo or ruta & tipo)]
        if len(sirven) == 1:
            salida[p["clave"]] = sirven[0]
    return salida


def _es_web(url: str) -> bool:
    return urlsplit(url).scheme in ("http", "https")
