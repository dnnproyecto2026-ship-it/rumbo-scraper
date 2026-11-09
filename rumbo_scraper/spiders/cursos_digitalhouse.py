"""The certifications of Digital House, from its pages.

    python -m rumbo_scraper.spiders.cursos_digitalhouse

Its sitemap lists each one as ``/productos/<área>/<slug>``. A page names itself in a schema.org Course and states
"Horas de contenido 86 horas", "Tiempo estimado de cursada 6 meses", "Modalidad de cursada On Demand" and "Nivel:
Intermedio".
"""

from __future__ import annotations

import re
from typing import Any

from rumbo_scraper.spiders.cursos_comun import Sitio, leer_todo, nodo, semanas, texto, titulo


def ficha(html: str, url: str) -> dict[str, Any] | None:
    t = texto(html)
    curso = nodo(html, "Course", "WebPage")
    duracion = re.search(r"Tiempo estimado de cursada\s+(\d+\s*(?:meses|semanas))", t)
    horas = re.search(r"Horas de contenido\s+(\d+)\s*horas", t)
    if not (curso or duracion or horas):
        return None
    modalidad = re.search(r"Modalidad de cursada\s+([A-Za-zÁÉÍÓÚáéíóú ]+?)\s+(?:Acceso|Conexión|Horas|$)", t)
    nivel = re.search(r"Nivel:\s*([A-Za-zÁÉÍÓÚáéíóú]+)", t)
    return {
        "tipo": "certificación",
        "nombre": curso.get("name") or titulo(html),
        "descripcion": curso.get("description"),
        "area": url.rstrip("/").split("/")[-2],
        "nivel": nivel.group(1) if nivel else None,
        "duracion": duracion.group(1) if duracion else None,
        "duracion_semanas": semanas(duracion.group(1)) if duracion else None,
        "horas": int(horas.group(1)) if horas else None,
        "modalidad": modalidad.group(1).strip() if modalidad else None,
        "en_vivo": bool(modalidad and "vivo" in modalidad.group(1).lower()),
    }


def main() -> None:
    sitio = Sitio("https://www.digitalhouse.com")
    paginas = sorted({u for u in sitio.mapa() if re.search(r"/productos/[^/]+/[^/]+/?$", u)})
    leer_todo("Digital House", "ar", sitio, paginas, ficha)


if __name__ == "__main__":
    main()
