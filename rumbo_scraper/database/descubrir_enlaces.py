"""Find where a pending career's plan is, in its own university's site, with code only.

    python -m rumbo_scraper.database.descubrir_enlaces [SIGLA ...]

The survey took each offer's own page as the place of its plan, and most of those pages are a menu or another career's
(an AI reader said so for more than half). The plan is somewhere else in the site. Two things most sites give
away: the media library of a WordPress site (``/wp-json/wp/v2/media?search=...``, the PDFs uploaded with their file
names) and the sitemap (every page's address, which names its career). For each career of
``data/planes_ia_tareas.csv`` the documents and pages whose address names the career are listed, the likeliest first
(a PDF called a plan, the newest), and written to ``data/planes_ia_tareas_descubiertas.csv`` in the same shape
as the tasks, to be read by ``planes_ia``. Each site is asked politely (a pause between requests) and its sitemap once.
"""

from __future__ import annotations

import csv
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import unquote, urlparse

TAREAS = Path("data/planes_ia_tareas.csv")
SALIDA = Path("data/planes_ia_tareas_descubiertas.csv")
CAMPOS = ["universidad", "nombre_universidad", "carrera", "carrera_id", "duracion", "link"]
PAUSA = 1.5
POR_CARRERA = 3
_SIN_VALOR = {"licenciatura", "licenciado", "licenciada", "tecnicatura", "tecnico", "tecnica", "universitaria", "universitario",
              "profesorado", "profesor", "ciclo", "complementacion", "curricular", "en", "de", "del", "la", "las", "los", "el",
              "y", "e", "para", "con", "a", "al", "o", "u", "por", "grado", "carrera", "orientacion", "or", "plan", "estudio",
              "estudios"}


def _plano(texto: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()).strip()


def palabras_de(carrera: str) -> list[str]:
    """The words that tell a career from the others (not "Licenciatura en"), in plain letters."""
    return [p for p in _plano(carrera).split() if p not in _SIN_VALOR and len(p) > 2]


def nombra(direccion: str, carrera: str) -> bool:
    """Whether an address (a PDF's file name, a page's slug) names the career: every one of its words is in it."""
    palabras = palabras_de(carrera)
    if not palabras:
        return False
    texto = _plano(unquote(urlparse(direccion).path))
    return all(p in texto for p in palabras)


_TITULOS = {"licenciatura": r"lic(?:enciatura|enciado)?", "tecnicatura": r"tec(?:nicatura|nico)?", "profesorado": r"prof(?:esorado)?"}


def otro_titulo(direccion: str, carrera: str) -> bool:
    """Whether an address names a degree other than the career's: "Licenciatura en Turismo" for a Tecnicatura en Turismo.
    The words that tell careers apart leave the degree out, and such documents were the commonest wrong one."""
    texto, nombre = _plano(unquote(urlparse(direccion).path)), _plano(carrera)
    propio = next((t for t in _TITULOS if t in nombre), None)
    return any(t != propio and re.search(rf"\b{patron}\b", texto) for t, patron in _TITULOS.items())


def puntaje(direccion: str, carrera: str = "") -> tuple:
    """The likeliest first: not another degree's, a PDF over a page, one called a plan, the newest (the year in its path)."""
    ruta = unquote(urlparse(direccion).path).lower()
    anios = [int(a) for a in re.findall(r"(?<!\d)(20[12]\d)(?!\d)", ruta)]
    return (not otro_titulo(direccion, carrera), ruta.split("?")[0].endswith(".pdf"), bool(re.search(r"plan|curricul|malla", ruta)),
            max(anios, default=0))


def mejores(candidatas: list[str], carrera: str, cuantas: int = POR_CARRERA) -> list[str]:
    """Of the addresses a site gave, those that name the career, the likeliest first."""
    vistas, utiles = set(), []
    for c in candidatas:
        if c not in vistas and nombra(c, carrera):
            vistas.add(c)
            utiles.append(c)
    return sorted(utiles, key=lambda d: puntaje(d, carrera), reverse=True)[:cuantas]


class Sitio:
    """One site: its sitemap read once, its media library asked by career."""

    def __init__(self, base: str) -> None:
        import httpx

        self.base = base.rstrip("/")
        self.cliente = httpx.Client(timeout=30, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0 (RumboScraper)"})
        self._mapa: list[str] | None = None
        self._ultimo = 0.0

    def _get(self, ruta: str):
        espera = PAUSA - (time.time() - self._ultimo)
        if espera > 0:
            time.sleep(espera)
        self._ultimo = time.time()
        try:
            return self.cliente.get(ruta if ruta.startswith("http") else self.base + ruta)
        except Exception:
            return None

    def mapa(self) -> list[str]:
        """Every address the sitemaps list (up to 40 files, the sub-sitemaps of an index too)."""
        if self._mapa is not None:
            return self._mapa
        direcciones: list[str] = []
        por_ver = [self.base + r for r in ("/sitemap.xml", "/wp-sitemap.xml", "/sitemap_index.xml")]
        vistos: set[str] = set()
        while por_ver and len(vistos) < 40:
            url = por_ver.pop(0)
            if url in vistos:
                continue
            vistos.add(url)
            r = self._get(url)
            if r is None or r.status_code != 200 or "<" not in r.text[:200]:
                continue
            locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", r.text)
            if "<sitemapindex" in r.text[:2000]:
                por_ver += [l for l in locs if "post" not in l.lower() or "page" in l.lower()]
            else:
                direcciones += locs
        self._mapa = direcciones
        return direcciones

    def biblioteca(self, paginas: int = 40) -> list[str]:
        """Every PDF of a WordPress media library, read once a hundred at a time (a request per career became one
        pass per site, matched here afterwards)."""
        if getattr(self, "_biblioteca", None) is not None:
            return self._biblioteca
        direcciones: list[str] = []
        for pagina in range(1, paginas + 1):
            r = self._get(f"/wp-json/wp/v2/media?per_page=100&page={pagina}&mime_type=application/pdf&_fields=source_url")
            if r is None or r.status_code != 200:
                break
            try:
                lote = [m["source_url"] for m in r.json() if isinstance(m, dict) and m.get("source_url")]
            except ValueError:
                break
            direcciones += lote
            if len(lote) < 100:
                break
        self._biblioteca = direcciones
        return direcciones

    def medios(self, carrera: str) -> list[str]:
        """The PDFs of a WordPress media library whose title or name has the career's words."""
        palabras = palabras_de(carrera)[:3]
        if not palabras:
            return []
        r = self._get(f"/wp-json/wp/v2/media?per_page=50&mime_type=application/pdf&search={'+'.join(palabras)}")
        if r is None or r.status_code != 200:
            return []
        try:
            return [m["source_url"] for m in r.json() if isinstance(m, dict) and m.get("source_url")]
        except ValueError:
            return []


def descubrir_de(sitio_web: str, carreras: list[str]) -> dict[str, list[str]]:
    sitio = Sitio(sitio_web)
    resultado = {}
    for carrera in carreras:
        encontradas = mejores(sitio.biblioteca() + sitio.mapa(), carrera)
        if not encontradas:   # (a library of more than 4,000 PDFs is read in part: ask the site for this career's own)
            encontradas = mejores(sitio.medios(carrera), carrera)
        if encontradas:
            resultado[carrera] = encontradas
    return resultado


def main() -> None:
    siglas = [a for a in sys.argv[1:] if not a.startswith("--")]
    with TAREAS.open(encoding="utf-8-sig") as archivo:
        tareas = [t for t in csv.DictReader(archivo, delimiter=";") if not siglas or t["universidad"] in siglas]
    from rumbo_scraper.database.supabase import get_supabase_client, select_all

    sitios = {u["nombre_corto"]: u["sitio_web"] for u in select_all(get_supabase_client().table("universidades").select("nombre_corto,sitio_web"))
              if u.get("sitio_web")}
    por_universidad: dict[str, list[dict[str, str]]] = {}
    for t in tareas:
        por_universidad.setdefault(t["universidad"], []).append(t)

    def trabajar(item):
        sigla, lista = item
        if sigla not in sitios:
            return sigla, lista, {}
        return sigla, lista, descubrir_de(sitios[sigla], [t["carrera"] for t in lista])

    filas = []
    with ThreadPoolExecutor(max_workers=24) as pool:
        for sigla, lista, hallado in pool.map(trabajar, sorted(por_universidad.items())):
            n = 0
            for t in lista:
                for link in hallado.get(t["carrera"], []):
                    if link != t["link"]:
                        filas.append({**{c: t[c] for c in CAMPOS if c != "link"}, "link": link})
                        n += 1
            print(f"{sigla:10} {len(lista):3} carreras, {len(hallado)} con documentos o páginas que las nombran ({n} enlaces)", flush=True)
    # A run of some universities keeps what an earlier run found for the others.
    conservadas = []
    if siglas and SALIDA.exists():
        with SALIDA.open(encoding="utf-8-sig") as archivo:
            conservadas = [f for f in csv.DictReader(archivo, delimiter=";") if f["universidad"] not in siglas]
    with SALIDA.open("w", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=CAMPOS, delimiter=";")
        escritor.writeheader()
        escritor.writerows(conservadas + filas)
    print(f"{len(filas)} enlaces nuevos -> {SALIDA}")


if __name__ == "__main__":
    main()
