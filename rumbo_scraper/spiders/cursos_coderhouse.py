"""The courses and career tracks of Coderhouse, from its own pages.

    python -m rumbo_scraper.spiders.cursos_coderhouse [--pais ar]

Coderhouse lists every course and career of a country in its sitemap (``sitemap_es-AR.xml``: ``/ar/cursos/<slug>`` and
``/ar/carreras/<slug>``), and each page says the same facts the same way: "Nivel: Avanzado Duración: 10 semanas
Módulos: 10 EN VIVO | 1 clase semanal de 2 hs", its director and what a student can do at the end ("AL FINALIZAR,
PODRÁS:"). Its name and description are in the page's structured data. The syllabus is not on the page: it is a
download behind a form that asks for personal data, so it is not taken. Its robots.txt allows everything but its
search page. Pages are read one at a time, politely. The result goes to ``data/cursos/coderhouse_<pais>.json``.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from datetime import date
from pathlib import Path
from typing import Any

BASE = "https://www.coderhouse.com"
PAUSA = 1.5
_ENTRE_TAGS = re.compile(r"<[^>]+>")
_SIN_CODIGO = re.compile(r"(?is)<(script|style|svg|noscript)[^>]*>.*?</\1>")


def texto(html: str) -> str:
    return re.sub(r"\s+", " ", _ENTRE_TAGS.sub(" ", _SIN_CODIGO.sub(" ", html))).strip()


def datos_estructurados(html: str) -> dict[str, Any]:
    """The page's own name and description (schema.org's WebPage, or a Course where there is one)."""
    hallado: dict[str, Any] = {}
    for bloque in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            datos = json.loads(bloque)
        except ValueError:
            continue
        nodos = datos.get("@graph", [datos]) if isinstance(datos, dict) else datos
        for nodo in nodos if isinstance(nodos, list) else []:
            if isinstance(nodo, dict) and nodo.get("@type") in ("Course", "WebPage") and nodo.get("name"):
                if nodo.get("@type") == "Course" or not hallado:
                    hallado = {"nombre": nodo["name"], "descripcion": nodo.get("description")}
    return hallado


def ficha(html: str, url: str) -> dict[str, Any] | None:
    """What a course or career page says of itself, or None when it is not one (no "DETALLES DE ...")."""
    t = texto(html)
    detalle = re.search(r"DETALLES DE(?:L CURSO| LA CARRERA):(.{0,400}?)(?:Ver requisitos|DIRECTOR|AL FINALIZAR)", t)
    if not detalle:
        return None
    d = detalle.group(1)
    numero = lambda patron: int(m.group(1)) if (m := re.search(patron, d)) else None
    nivel = re.search(r"Nivel:\s*([A-Za-zÁÉÍÓÚáéíóú]+)", d)
    frecuencia = re.search(r"(\d+\s+clases?\s+semanal(?:es)?\s+de\s+\d+(?:[.,]\d+)?\s*hs?)", d)
    director = re.search(r"DIRECTOR/A DE CARRERA:\s*(.+?)\s+AL FINALIZAR", t)
    objetivos = re.search(r"AL FINALIZAR, PODRÁS:\s*(?:AL FINALIZAR, PODRÁS:\s*)?(.+?)\s+(?:Inicio\s|MODALIDAD|Información\s)", t)
    estructurados = datos_estructurados(html)
    nombre = estructurados.get("nombre") or (re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S) or [None, ""])[1]
    return {
        "proveedor": "Coderhouse",
        "tipo": "carrera" if "/carreras/" in url else "curso",
        "nombre": texto(nombre or ""),
        "descripcion": estructurados.get("descripcion"),
        "nivel": nivel.group(1) if nivel else None,
        "duracion_semanas": numero(r"Duración:\s*(\d+)\s*semanas"),
        "modulos": numero(r"Módulos:\s*(\d+)"),
        "cursos_incluidos": numero(r"(\d+)\s+cursos\b"),
        "frecuencia": frecuencia.group(1) if frecuencia else None,
        "en_vivo": "EN VIVO" in d,
        "modalidad": "online",
        "director": director.group(1).strip() if director else None,
        "al_finalizar": [o.strip().rstrip(".") + "." for o in re.split(r"(?<=\.)\s+", objetivos.group(1)) if len(o.strip()) > 12]
        if objetivos else [],
        "url": url,
    }


def direcciones(cliente: Any, pais: str) -> list[str]:
    """The country's course and career pages its sitemap lists."""
    mapa = cliente.get(f"{BASE}/sitemap_es-{pais.upper()}.xml").text
    return sorted({u for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", mapa)
                   if re.search(rf"/{pais}/(cursos|carreras)/[^/]+/?$", u)})


def main() -> None:
    import httpx

    parser = argparse.ArgumentParser(description="Cursos y carreras de Coderhouse")
    parser.add_argument("--pais", default="ar")
    args = parser.parse_args()
    salida = Path(f"data/cursos/coderhouse_{args.pais}.json")
    salida.parent.mkdir(parents=True, exist_ok=True)
    fichas, sin_ficha = [], []
    with httpx.Client(timeout=40, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0 (RumboScraper)"}) as cliente:
        for url in direcciones(cliente, args.pais):
            try:
                respuesta = cliente.get(url)
                hallada = ficha(respuesta.text, url) if respuesta.status_code == 200 else None
            except Exception:
                hallada = None
            (fichas.append(hallada) if hallada else sin_ficha.append(url))
            time.sleep(PAUSA)
    salida.write_text(json.dumps({"proveedor": "Coderhouse", "pais": args.pais, "fecha": date.today().isoformat(),
                                  "fuente": f"{BASE}/sitemap_es-{args.pais.upper()}.xml", "cursos": fichas,
                                  "sin_ficha": sin_ficha}, ensure_ascii=False, indent=1))
    print(f"{len(fichas)} cursos y carreras ({sum(f['tipo'] == 'carrera' for f in fichas)} carreras), "
          f"{len(sin_ficha)} páginas sin ficha -> {salida}")


if __name__ == "__main__":
    main()
