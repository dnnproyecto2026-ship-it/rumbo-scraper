"""What is missing, found by code from what the repository already has.

The registers (``data/paises/<country>/programas*.csv``) say which programmes exist; the files of pages and corrections
say which official page each one has and what was already read from it. A gap is a programme with an empty field that no
file fills. What another session corrected these days is left for later, so nobody does the same work twice.

An institution is tied to a site only where a file says both (``duraciones_sitios``, ``programas_publicas``, ``wp_<institution>``):
the same career exists in many universities, and a page tied to the wrong one would be a wrong datum with a good source.
"""

from __future__ import annotations

import csv
import re
import subprocess
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from rumbo_scraper.agentes.organigrama import PAISES, especialista
from rumbo_scraper.normalizers.text import comparison_key
from rumbo_scraper.verificacion import dominio

RAIZ = Path(__file__).resolve().parents[2]
CAMPOS = ("duracion_anios", "titulo", "modalidad")
# The registers of each State: they say that a programme exists, and they are the site of no institution.
REGISTROS = {"cones.gov.py", "mec.gov.py", "sunedu.gob.pe", "minedu.gob.pe", "minedu.gob.bo", "mec.gub.uy", "www.gub.uy", "gub.uy", "mifuturo.cl", "mineduc.cl",
             # (Shared hosts: whoever has an account there, and every force's school.)
             "google.com", "googleapis.com", "facebook.com", "blogspot.com", "wordpress.com", "wixsite.com", "b-cdn.net", "mil.py", "mil.pe", "mil.bo", "mil.cl", "mil.uy"}


@dataclass
class Programa:
    pais: str
    codigo: str
    universidad: str
    programa: str
    nivel: str
    agente: str
    archivo: str
    fila: dict[str, str]
    url: str = ""
    faltan: list[str] = field(default_factory=list)

    @property
    def clave(self) -> str:
        return ":".join((self.pais, _slug(self.codigo), self.nivel, _slug(self.programa)))


def _slug(texto: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", comparison_key(texto)).strip("-")


# The sessions write their lists with one set of names or another; here they have one.
_COLUMNAS = {"url oficial": "url_oficial", "pagina oficial": "url_oficial", "titulo cargado": "titulo_cargado", "titulo titulacion": "titulo", "duracion cargada": "duracion_cargada",
             "duracion corregida": "duracion_corregida", "duracion nueva": "duracion_corregida", "duracion anos": "duracion_anios", "duracion anios": "duracion_anios",
             "institucion": "universidad", "sitio web": "sitio_web"}


def _columna(nombre: str) -> str:
    corto = re.sub(r"[^a-z0-9]+", " ", comparison_key(nombre.split(";")[0])).strip()
    return _COLUMNAS.get(corto, corto.replace(" ", "_"))


def _tsv(ruta: Path) -> list[dict[str, str]]:
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        return [{_columna(k): v for k, v in f.items()} for f in csv.DictReader(archivo, delimiter="\t") if None not in f]


def padron(pais: str, raiz: Path = RAIZ) -> list[Programa]:
    """Every programme of the country's register that rumboi publishes; empty if the register is not here."""
    salida, vistos = [], set()
    for ruta in sorted((raiz / "data" / "paises" / PAISES[pais][0]).glob("programas*.csv")):
        with ruta.open(encoding="utf-8", newline="") as archivo:
            for f in csv.DictReader(archivo):
                agente = especialista(pais, f["nivel"], f.get("tipo_institucion"))
                if not agente:
                    continue
                p = Programa(pais, f["codigo_universidad"], f["universidad"], f["programa"], f["nivel"], agente, ruta.name, f,
                             url=u if (u := f.get("fuente_url") or "") and dominio(u) not in REGISTROS else "")
                # (A programme with two degrees has two rows: it is one page to read.)
                if p.clave in vistos:
                    continue
                vistos.add(p.clave)
                # (A register without the column has the datum elsewhere: SUNEDU gives Peru's degree as "grado_academico".)
                # Paraguay and Chile give it with each place: "presencial@Capital/Asunción".
                p.faltan = [c for c in CAMPOS if c in f and not (f[c] or "").strip() and not (c == "modalidad" and "@" in (f.get("ofertas") or ""))]
                salida.append(p)
    return salida


class Fuentes:
    """Which official page each programme has, and what the files already say of it."""

    def __init__(self, pais: str, programas: list[Programa], raiz: Path = RAIZ) -> None:
        self.pais = pais
        self.sitio: dict[str, str] = {}                        # institution -> its site's domain
        self.pagina: dict[tuple[str, str], str] = {}            # (domain, programme) -> url
        self.sabidos: dict[tuple[str, str], set[str]] = defaultdict(set)   # (domain, programme) -> fields some file fills
        codigos = {p.codigo for p in programas} | {_slug(p.universidad): p.codigo for p in programas}.keys()
        por_slug = {_slug(p.universidad): p.codigo for p in programas} | {p.codigo: p.codigo for p in programas}
        votos: dict[str, Counter] = defaultdict(Counter)
        for p in programas:
            if p.url:
                votos[p.codigo][dominio(p.url)] += 1
                self.pagina[(dominio(p.url), comparison_key(p.programa))] = p.url
        carpeta = raiz / "data" / "paises" / PAISES[pais][0]
        for ruta in sorted(carpeta.glob("*.tsv")):
            for f in _tsv(ruta):
                url, quien = f.get("url") or f.get("fuente") or "", f.get("codigo_universidad") or _slug(f.get("universidad") or "")
                if quien in por_slug and url.startswith("http"):
                    votos[por_slug[quien]][dominio(url)] += 1
                    self._anotar(f.get("programa") or "", url, {"duracion_anios": f.get("duracion_anios"), "titulo": f.get("titulo"),
                                                                 f.get("campo") or "_": f.get("valor")})
        for ruta in sorted((raiz / "data" / "correcciones").glob("*.tsv")):
            quien = ruta.name.removeprefix("wp_").split("_")[0] if ruta.name.startswith("wp_") else ""
            if not (quien in codigos or ruta.name.startswith(f"{PAISES[pais][0]}_") or ruta.name.startswith("duraciones_desde")):
                continue
            for f in _tsv(ruta):
                if f.get("sitio_web") and _slug(f.get("universidad") or "") in por_slug:
                    votos[por_slug[_slug(f["universidad"])]][dominio(f["sitio_web"])] += 1
                url = (f.get("url_oficial") or f.get("fuente") or "").split(" ")[0]
                if not url.startswith("http"):
                    continue
                if quien in por_slug:
                    votos[por_slug[quien]][dominio(url)] += 1
                self._anotar(f.get("carrera") or "", url,
                             {"duracion_anios": f.get("duracion_cargada") or f.get("duracion_corregida") or f.get("duracion_anios"),
                              "titulo": f.get("titulo_cargado") or f.get("titulo"), "modalidad": f.get("modalidad_segun_la_pagina")})
        self.sitio = {c: suyos[0] for c, v in votos.items() if (suyos := [d for d, _ in v.most_common() if d and d not in REGISTROS])}
        # A faculty may have a domain of its own (Udelar's are fmed.edu.uy, fder.edu.uy...): it is the institution's if the
        # repository's files tie it to this one and to no other.
        de_quien: dict[str, set[str]] = defaultdict(set)
        for c, v in votos.items():
            for d in v:
                de_quien[d].add(c)
        self.sitios = {c: [d for d, _ in v.most_common() if d and d not in REGISTROS and (d == self.sitio.get(c) or de_quien[d] == {c})] for c, v in votos.items()}

    def sitio_de(self, codigo: str, url: str = "") -> str:
        """The institution's domain a page is on; its main one with no page. Empty: the page is not known to be its own."""
        if not url:
            return self.sitio.get(codigo, "")
        return dominio(url) if dominio(url) in self.sitios.get(codigo, ()) else ""

    def _anotar(self, programa: str, url: str, datos: dict[str, str | None]) -> None:
        clave = (dominio(url), comparison_key(programa))
        self.pagina.setdefault(clave, url)
        self.sabidos[clave] |= {c for c, v in datos.items() if c in CAMPOS and (v or "").strip()}


def reservados(raiz: Path = RAIZ, dias: float = 2, ahora: float | None = None) -> dict[str, float]:
    """Domain -> until when it is left to whoever committed a correction of it these days."""
    ahora = ahora or time.time()
    try:
        salida = subprocess.run(["git", "log", "--all", f"--since={int(ahora - dias * 86400)}", "--format=@%ct", "--name-only", "--", "data"],
                                cwd=raiz, capture_output=True, text=True, check=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    cuando, hasta = 0.0, {}
    for linea in salida.splitlines():
        if linea.startswith("@"):
            cuando = float(linea[1:])
        elif linea.endswith(".tsv") and (raiz / linea).exists():
            for url in set(re.findall(r"https?://[^\s\"']+", (raiz / linea).read_text(encoding="utf-8", errors="replace"))):
                hasta[dominio(url)] = max(hasta.get(dominio(url), 0), cuando + dias * 86400)
    return hasta


def huecos(pais: str, raiz: Path = RAIZ) -> tuple[list[Programa], Fuentes]:
    """The country's programmes with something missing that no file of the repository fills, each with its page if known."""
    programas = padron(pais, raiz)
    fuentes = Fuentes(pais, programas, raiz)
    salida = []
    for p in programas:
        claves = [(d, comparison_key(p.programa)) for d in fuentes.sitios.get(p.codigo, ())]
        p.url = p.url or next((fuentes.pagina[x] for x in claves if x in fuentes.pagina), "")
        p.faltan = [c for c in p.faltan if not any(c in fuentes.sabidos.get(x, ()) for x in claves)]
        if p.faltan:
            salida.append(p)
    return salida, fuentes


def cobertura(pais: str, raiz: Path = RAIZ) -> list[dict[str, object]]:
    """Per specialist: programmes and how many have each field, for the board."""
    faltan = {p.clave: p for p in huecos(pais, raiz)[0]}
    cuenta: dict[str, Counter] = defaultdict(Counter)
    for p in padron(pais, raiz):
        c = cuenta[p.agente]
        c["programas"] += 1
        for campo in CAMPOS:
            c[campo] += not (p.clave in faltan and campo in faltan[p.clave].faltan)
    return [{"agente": a, **c} for a, c in sorted(cuenta.items())]
