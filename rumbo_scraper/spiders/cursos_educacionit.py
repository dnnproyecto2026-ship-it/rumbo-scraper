"""The careers, bootcamps and courses of EducaciónIT, from its pages.

    python -m rumbo_scraper.spiders.cursos_educacionit

Its sitemap lists them at the site's top level (``/carrera-analisis-de-datos-bi``, ``/bootcamp-full-stack``,
``/curso-de-...``). A page names itself in a schema.org Product and states "Duración: 5 meses y medio" and its classes
("clases en vivo"). Its robots.txt keeps its free introductory courses out: those are skipped.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

from rumbo_scraper.spiders.cursos_comun import Sitio, leer_todo, nodo, semanas, texto, titulo

_DE_CURSO = re.compile(r"^/(carrera|bootcamp|curso|programa|diplomatura)-[^/]+/?$")


def ficha(html: str, url: str) -> dict[str, Any] | None:
    t = texto(html)
    duracion = re.search(r"Duración:\s*((?:\d+|un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce)\s*(?:meses|mes|semanas)(?: y medio)?)", t, re.I)
    horas = re.search(r"(\d+)\s*horas (?:cronológicas|de cursada|totales)", t)
    producto = nodo(html, "Course", "Product", "WebPage")
    if not (duracion or producto):
        return None
    tipo = _DE_CURSO.match(urlparse(url).path).group(1)
    return {
        "tipo": tipo,
        "nombre": producto.get("name") or titulo(html),
        "descripcion": producto.get("description"),
        "nivel": "Inicial" if re.search(r"De cero a experto|desde cero", t, re.I) else None,
        "duracion": duracion.group(1) if duracion else None,
        "duracion_semanas": semanas(duracion.group(1)) if duracion else None,
        "horas": int(horas.group(1)) if horas else None,
        "modalidad": "online",
        "en_vivo": "clases en vivo" in t.lower(),
    }


def main() -> None:
    sitio = Sitio("https://www.educacionit.com")
    paginas = sorted({u for u in sitio.mapa() if _DE_CURSO.match(urlparse(u).path)})
    leer_todo("EducaciónIT", "ar", sitio, paginas, ficha)


if __name__ == "__main__":
    main()
