"""What the course providers' readers share: the page as text, its structured data, the provider's sitemap and robots
rules, a course's duration in weeks, and the file each reader leaves.

A course is not a degree: it has a provider, no university, no campus and no plan of years. Each reader writes
``data/cursos/<proveedor>_<pais>.json`` with the same fields, so a catalogue of courses can be built from all of them:
proveedor, tipo (curso, carrera, bootcamp), nombre, descripcion, nivel, duracion_semanas (and the duration as the page
writes it), horas, modalidad, en_vivo, url.
"""

from __future__ import annotations

import json
import re
import time
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib import robotparser

AGENTE = "Mozilla/5.0 (RumboScraper)"
PAUSA = 1.5
SEMANAS_POR_MES = 4.33
_NUMEROS = {"un": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9,
            "diez": 10, "once": 11, "doce": 12}


def texto(html: str) -> str:
    sin_codigo = re.sub(r"(?is)<(script|style|svg|noscript)[^>]*>.*?</\1>", " ", html)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", sin_codigo)).strip()


def estructurados(html: str) -> list[dict[str, Any]]:
    """The page's schema.org nodes."""
    nodos: list[dict[str, Any]] = []
    for bloque in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            datos = json.loads(bloque)
        except ValueError:
            continue
        lista = datos.get("@graph", [datos]) if isinstance(datos, dict) else datos
        nodos += [n for n in (lista if isinstance(lista, list) else []) if isinstance(n, dict)]
    return nodos


def nodo(html: str, *tipos: str) -> dict[str, Any]:
    """The first structured node of these types, the order of the types giving the preference."""
    nodos = estructurados(html)
    for tipo in tipos:
        for n in nodos:
            if n.get("@type") == tipo and n.get("name"):
                return n
    return {}


def titulo(html: str) -> str:
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    return texto(h1.group(1)) if h1 else ""


def semanas(duracion: str | None) -> float | None:
    """A duration as weeks: "10 semanas", "6 meses", "5 meses y medio", "tres meses". Hours alone are not a duration."""
    if not duracion:
        return None
    d = duracion.lower()
    m = re.search(r"(\d+(?:[.,]\d+)?|\b(?:" + "|".join(_NUMEROS) + r")\b)\s*(semanas?|mes(?:es)?)( y medio)?", d)
    if not m:
        return None
    n = float(m.group(1).replace(",", ".")) if m.group(1)[0].isdigit() else float(_NUMEROS[m.group(1)])
    n += 0.5 if m.group(3) else 0
    return round(n if m.group(2).startswith("semana") else n * SEMANAS_POR_MES, 1)


class Sitio:
    """A provider's site: its robots rules, read once, and its pages read politely."""

    def __init__(self, base: str) -> None:
        import httpx

        self.base = base.rstrip("/")
        self.cliente = httpx.Client(timeout=40, follow_redirects=True, headers={"User-Agent": AGENTE})
        self.reglas = robotparser.RobotFileParser()
        try:
            self.reglas.parse(self.cliente.get(self.base + "/robots.txt").text.splitlines())
        except Exception:
            self.reglas.parse([])
        self._ultimo = 0.0

    def permitida(self, url: str) -> bool:
        return self.reglas.can_fetch(AGENTE, url)

    def get(self, url: str) -> str | None:
        """The page, or None when robots.txt forbids it or it does not answer."""
        if not self.permitida(url):
            return None
        espera = PAUSA - (time.time() - self._ultimo)
        if espera > 0:
            time.sleep(espera)
        self._ultimo = time.time()
        try:
            respuesta = self.cliente.get(url)
        except Exception:
            return None
        return respuesta.text if respuesta.status_code == 200 else None

    def mapa(self) -> list[str]:
        """Every address its sitemaps list (those robots.txt names, else /sitemap.xml; an index's sub-sitemaps too)."""
        por_ver = list(self.reglas.site_maps() or [self.base + "/sitemap.xml"])
        vistos, direcciones = set(), []
        while por_ver and len(vistos) < 40:
            url = por_ver.pop(0)
            if url in vistos:
                continue
            vistos.add(url)
            try:
                cuerpo = self.cliente.get(url).text
            except Exception:
                continue
            locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", cuerpo)
            (por_ver.extend if "<sitemapindex" in cuerpo[:3000] else direcciones.extend)(locs)
        return direcciones


def leer_todo(proveedor: str, pais: str, sitio: Sitio, paginas: list[str], ficha: Callable[[str, str], dict[str, Any] | None]) -> Path:
    """Reads each page with the provider's ``ficha`` and writes the provider's file."""
    import unicodedata

    plano = unicodedata.normalize("NFKD", proveedor).encode("ascii", "ignore").decode().lower()
    salida = Path(f"data/cursos/{re.sub(r'[^a-z0-9]+', '', plano)}_{pais}.json")
    salida.parent.mkdir(parents=True, exist_ok=True)
    cursos, sin_ficha, prohibidas = [], [], []
    for url in paginas:
        if not sitio.permitida(url):
            prohibidas.append(url)
            continue
        html = sitio.get(url)
        hallada = ficha(html, url) if html else None
        if hallada:
            cursos.append({"proveedor": proveedor, **hallada, "url": url})
        else:
            sin_ficha.append(url)
    if not cursos and salida.exists() and json.loads(salida.read_text()).get("cursos"):
        # A run that read nothing (the site did not answer) must not erase what an earlier one read.
        from rumbo_scraper.avisos import avisar
        avisar("cursos", proveedor, "no leyó ningún curso: se conserva el archivo anterior")
        print(f"{proveedor}: no leyó ningún curso; se conserva {salida}")
        return salida
    salida.write_text(json.dumps({"proveedor": proveedor, "pais": pais, "fecha": date.today().isoformat(), "fuente": sitio.base,
                                  "cursos": cursos, "sin_ficha": sin_ficha, "prohibidas_por_robots": prohibidas},
                                 ensure_ascii=False, indent=1))
    print(f"{proveedor}: {len(cursos)} cursos, {len(sin_ficha)} páginas sin ficha, {len(prohibidas)} que robots.txt no deja leer -> {salida}")
    return salida
