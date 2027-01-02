"""One polite reader of pages for every agent.

It names itself, reads each site's robots.txt and obeys it, checks the site's certificate, and never looks for a way
around a "no": a 401, a 403 or a bot check is ``Bloqueado`` and the site is left alone. (``spiders.visitante`` accepts a broken
certificate and opens a browser; what is going to be published as evidence is read here instead.)
"""

from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass
from urllib import robotparser
from urllib.parse import urlsplit

import httpx

from rumbo_scraper.agentes import segunda

USER_AGENT = "RumboScraper/0.5 (+catalogo educativo publico)"
# (Only the check's own page: Cloudflare puts its "challenge-platform" script in ordinary pages too, and a contact form may carry a reCAPTCHA.)
_DESAFIO = re.compile(r"(?i)<title>\s*just a moment|making sure you(?:&#39;|')re not a bot|within\.website/x/cmd/anubis|<title>\s*attention required! \| cloudflare")
# These two also travel in ordinary pages, served whole: the check's own page has next to nothing to read.
_TAMBIEN_EN_PAGINAS = re.compile(r"(?i)cf-chl-|_Incapsula_Resource")


def es_un_desafio(html: str) -> bool:
    """Whether what came is the site's "are you a person?" and not the page. It is a no, and it is taken as one."""
    return bool(_DESAFIO.search(html[:20000]) or _TAMBIEN_EN_PAGINAS.search(html) and len(segunda.texto(html)) < 600)


class Bloqueado(Exception):
    """The site does not want this read by a program: the whole site, or (``sitio=False``) only this page."""

    def __init__(self, motivo: str, sitio: bool = True) -> None:
        super().__init__(motivo)
        self.sitio = sitio


class Pasajero(Exception):
    """It may answer later: a timeout, a 429, a 5xx."""


class NoEsta(Exception):
    """The page is gone (404, 410) or is not a page."""


class NoEsLaSuya(NoEsta):
    """It answers, and it is not this career's page: another one has to be looked for."""


@dataclass(frozen=True)
class Pagina:
    url: str          # where it ended up after redirects
    html: str
    huella: str       # sha256 of the body
    leida_en: float


class Lector:
    def __init__(self, timeout: float = 30, pausa: float = 2.0, transporte: httpx.BaseTransport | None = None) -> None:
        self.http = httpx.Client(headers={"User-Agent": USER_AGENT}, follow_redirects=True, timeout=timeout, transport=transporte)
        self.pausa = pausa
        self.reglas: dict[str, robotparser.RobotFileParser] = {}
        self.ultimo: dict[str, float] = {}

    def cerrar(self) -> None:
        self.http.close()

    def _esperar(self, host: str) -> None:
        falta = self.pausa - (time.monotonic() - self.ultimo.get(host, -1e9))
        if falta > 0:
            time.sleep(falta)
        self.ultimo[host] = time.monotonic()

    def robots(self, url: str) -> robotparser.RobotFileParser:
        partes = urlsplit(url)
        base = f"{partes.scheme}://{partes.netloc}"
        if base not in self.reglas:
            reglas = robotparser.RobotFileParser()
            self._esperar(partes.netloc)
            try:
                r = self.http.get(base + "/robots.txt")
            except httpx.HTTPError as error:
                raise Pasajero(f"robots.txt no contestó: {type(error).__name__}") from error
            if r.status_code in (401, 403):
                raise Bloqueado(f"robots.txt contesta {r.status_code}")
            if r.status_code == 429 or r.status_code >= 500:
                raise Pasajero(f"robots.txt contesta {r.status_code}")
            # (A one-page application answers its own HTML here: that is not a robots.txt.)
            reglas.parse(r.text.splitlines() if r.status_code == 200 and "<html" not in r.text[:500].lower() else [])
            self.reglas[base] = reglas
        return self.reglas[base]

    def leer(self, url: str) -> Pagina:
        reglas = self.robots(url)
        if not reglas.can_fetch(USER_AGENT, url):
            raise Bloqueado("robots.txt no deja leer la página", sitio=False)
        host = urlsplit(url).netloc
        self.pausa = max(self.pausa, float(reglas.crawl_delay(USER_AGENT) or 0))
        self._esperar(host)
        try:
            r = self.http.get(url)
        except httpx.HTTPError as error:
            raise Pasajero(f"no contestó: {type(error).__name__}") from error
        if r.status_code in (401, 403) or (r.status_code in (200, 503) and es_un_desafio(r.text)):
            raise Bloqueado(f"el sitio no deja leer la página ({r.status_code})")
        if r.status_code == 429 or r.status_code >= 500:
            raise Pasajero(f"contesta {r.status_code}")
        if r.status_code != 200:
            raise NoEsta(f"contesta {r.status_code}")
        if not re.search(r"html|xml|text/plain", r.headers.get("content-type", "html")):
            raise NoEsta(f"no es una página: {r.headers.get('content-type')}")
        return Pagina(str(r.url), r.text, hashlib.sha256(r.content).hexdigest(), time.time())
