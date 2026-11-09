"""The careers and short courses of Henry, from its pages.

    python -m rumbo_scraper.spiders.cursos_henry

Its sitemap lists them at the site's top level (``/data-analytics``, ``/curso-python``) beside the blog, its guides and
its live sessions, which are not courses. A career states each way of taking it ("Full Time Duración 4 meses ...
Dedicación: +40 horas semanales Part Time Duración 8 meses ... +15 horas semanales"); a short course its hours
("una duración aproximada de 25 horas de estudio").
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

from rumbo_scraper.spiders.cursos_comun import Sitio, leer_todo, nodo, semanas, texto, titulo

_NO_ES_UN_CURSO = re.compile(r"^/(?:blog|guias|live-sessions|mx|co|cl|pe|uy|br|en|empresas|nosotros|faq|terminos|privacidad|"
                             r"cursos-introductorios|becas|contacto|ingresa|login)(?:/|$)|^/?$")


def ficha(html: str, url: str) -> dict[str, Any] | None:
    t = texto(html)
    modos = re.findall(r"(Full Time|Part Time)\s+Duración\s+(\d+\s*(?:meses|semanas))\s+.{0,120}?Dedicación:\s*\+?(\d+)\s*horas semanales", t)
    corto = re.search(r"duración aproximada de (\d+) horas", t)
    if not (modos or corto):
        return None
    nombre = titulo(html) or nodo(html, "Course", "WebPage").get("name") or ""
    descripcion = re.search(r'<meta name="description" content="([^"]+)"', html)
    if modos:
        # (The shortest way to take it names the duration; every way is kept.)
        formas = [{"forma": f, "duracion": d, "duracion_semanas": semanas(d), "horas_semanales": int(h)} for f, d, h in modos]
        principal = min(formas, key=lambda x: x["duracion_semanas"] or 999)
        return {"tipo": "carrera", "nombre": nombre, "descripcion": descripcion.group(1) if descripcion else None, "nivel": None,
                "duracion": principal["duracion"], "duracion_semanas": principal["duracion_semanas"], "horas": None,
                "formas_de_cursar": formas, "modalidad": "online", "en_vivo": "en vivo" in t.lower()}
    return {"tipo": "curso", "nombre": nombre, "descripcion": descripcion.group(1) if descripcion else None, "nivel": "Inicial",
            "duracion": None, "duracion_semanas": None, "horas": int(corto.group(1)), "modalidad": "online, a tu ritmo",
            "en_vivo": False, "gratuito": "gratuito" in t.lower()}


def main() -> None:
    sitio = Sitio("https://www.soyhenry.com")
    paginas = sorted({u for u in sitio.mapa() if urlparse(u).path.count("/") == 1 and not _NO_ES_UN_CURSO.match(urlparse(u).path)})
    leer_todo("Henry", "ar", sitio, paginas, ficha)


if __name__ == "__main__":
    main()
