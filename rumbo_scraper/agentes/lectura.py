"""What a specialist does, in code: read an official page with the repository's own readers, and keep the proof.

Every value comes with the literal line it was read from. The auditor reads the page again on its own and asks that
line to be there and to say that value, so nothing rests on the reader's word.
"""

from __future__ import annotations

import html as html_
import re
from urllib.parse import unquote, urljoin, urlsplit

from rumbo_scraper.agentes.descarga import Lector, NoEsta, Pagina
from rumbo_scraper.normalizers.text import comparison_key
from rumbo_scraper.parsers import generico
from rumbo_scraper.parsers.datos_posgrado import _ROTULO_DE_MODALIDAD, _lineas, _primero, datos_de_posgrado
from rumbo_scraper.parsers.duracion import duracion_de_la_pagina
from rumbo_scraper.parsers.titulo import titulo_de_la_pagina
from rumbo_scraper.verificacion import _VACIAS, es_oficial, nombra_la_carrera, plano

POSGRADO = {"maestria", "doctorado", "especializacion", "posgrado"}
# The importer's own words: "Híbrida" there reads as presencial.
_MODALIDAD = {"Híbrida": "Semipresencial", "Presencial": "Presencial", "Virtual": "Virtual"}


def valores(html: str, programa: str, nivel: str) -> dict[str, object]:
    """What the page says of the programme, by the reader of its level; only what it says once and clearly."""
    if nivel in POSGRADO:
        d = datos_de_posgrado(html, programa)
        meses = d["duracion_meses"]
        return {"duracion_anios": meses / 12 if meses and meses % 6 == 0 else None, "titulo": d["titulo_otorgado"],
                "modalidad": _MODALIDAD.get(d["modalidad"] or "")}
    return {"duracion_anios": duracion_de_la_pagina(html), "titulo": titulo_de_la_pagina(html, programa),
            "modalidad": _MODALIDAD.get(_primero(_lineas(html), _ROTULO_DE_MODALIDAD, generico.modalidad) or "")}


def _pagina_de(texto: str) -> str:
    return "<html><body><main>" + "".join(f"<p>{html_.escape(l)}</p>" for l in texto.split("\n")) + "</main></body></html>"


def relee(evidencia: str, programa: str, nivel: str, campo: str) -> object:
    """What the proof alone says: the same reader over that line and nothing else."""
    return valores(_pagina_de(evidencia), programa, nivel).get(campo)


def evidencia(html: str, programa: str, nivel: str, campo: str, valor: object) -> str | None:
    """The shortest run of the page's own lines that says the value by itself."""
    lineas = _lineas(html)
    for largo in (1, 2, 3):
        for i in range(len(lineas) - largo + 1):
            texto = "\n".join(lineas[i:i + largo])
            if len(texto) <= 400 and relee(texto, programa, nivel, campo) == valor:
                return texto
    return None


def dice_literal(html: str, texto: str) -> bool:
    return plano(texto) in plano("\n".join(_lineas(html)))


def leer_oferta(datos: dict, lector: Lector) -> dict:
    """The task's fields read from its page: ``{"observaciones": [...], "sin_dato": {field: reason}}``."""
    pagina: Pagina = lector.leer(datos["url"])
    if not es_oficial(pagina.url, "https://" + datos["sitio"]):
        raise NoEsta(f"la página lleva a otro sitio: {urlsplit(pagina.url).netloc}")
    if not nombra_la_carrera(pagina.html, datos["programa"]):
        raise NoEsta("la página no nombra la carrera")
    leidos = valores(pagina.html, datos["programa"], datos["nivel"])
    observaciones, sin_dato = [], {}
    for campo in datos["campos"]:
        valor = leidos.get(campo)
        prueba = evidencia(pagina.html, datos["programa"], datos["nivel"], campo, valor) if valor is not None else None
        if prueba is None:
            sin_dato[campo] = "la página no lo dice de forma que se pueda leer" if valor is None else "leído, pero ninguna línea sola lo prueba"
            continue
        observaciones.append({"campo": campo, "valor": valor, "url_oficial": pagina.url, "evidencia": prueba, "huella": pagina.huella,
                              "verificado_en": pagina.leida_en, "estado": "sin_auditar"})
    return {"observaciones": observaciones, "sin_dato": sin_dato}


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
