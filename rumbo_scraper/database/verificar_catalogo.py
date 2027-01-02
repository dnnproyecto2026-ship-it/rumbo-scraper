"""Check every career, subject and teacher of the catalogue against its source.

Reads what the catalogue exports (``data/catalogo_depurado.json``) and goes
back to the university's site for each row, with the checks of
`rumbo_scraper.verificacion`:

- an offer or a postgraduate programme, against its official page: the page
  answers and names it;
- a subject, against the career's plan: its page, and the plan it links as a
  page or a document; the subject is verified when the plan names it;
- a teacher, against the profile the university publishes: it answers and
  names the person.

Each university is read by its own worker, so no site gets more than one
request at a time. What was fetched is kept in ``data/verificacion/``, and
the result goes to ``data/verificaciones.json``, which the application's
importer reads.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from rumbo_scraper import verificacion as v
from rumbo_scraper.database.terciarios import CABA_IFTS
from rumbo_scraper.normalizers.text import comparison_key
from rumbo_scraper.parsers import guias_nacionales as gn

CATALOGO = Path("data/catalogo_depurado.json")
CACHE = Path("data/verificacion")
RESULTADO = Path("data/verificaciones.json")
PAUSA = 0.5
# A source that failed is asked again once it failed this long ago, and only once each time: a site down one night
# answers later (UNSJ's Comunicación Política plan failed on 2026-12-22 and its 7 verified subjects were lost),
# and a gone one costs a single request a week.
REINTENTO = 7 * 24 * 3600
HILOS = 6


def _con_la_codificacion_de_la_pagina(respuesta: Any) -> str | None:
    """The page decoded as its own ``<meta charset>`` says, when the header names no encoding and it is not
    UTF-8 (Institución Cervantes' plans are ISO-8859-1: every accent was lost); None otherwise."""
    if respuesta.charset_encoding:
        return None
    contenido = respuesta.content
    declarada = re.search(rb"(?i)<meta[^>]+charset=[\"']?([\w-]+)", contenido[:4096])
    if not declarada:
        return None
    try:
        contenido.decode("utf-8")
        return None
    except UnicodeDecodeError:
        pass
    try:
        return contenido.decode(declarada[1].decode("ascii"))
    except (LookupError, UnicodeDecodeError):
        return None


class Fuentes:
    """The sources of one university, each fetched once and kept on disk."""

    def __init__(self, sitio_web: str) -> None:
        from rumbo_scraper.spiders.visitante import Visitante

        self.sitio_web = sitio_web
        self.visitante = Visitante(timeout=25)
        self.leidas: dict[str, dict[str, Any]] = {}

    def close(self) -> None:
        self.visitante.close()

    def registro(self, url: str, clave: str, valor: str) -> dict[str, Any]:
        """The records of an official JSON source whose ``clave`` is
        ``valor``, read as a source of their own: a catalogue lists every
        career, and only the record of this one says what this one is."""
        leida = self.leer(url)
        try:
            datos = json.loads(leida.get("crudo") or "[]")
        except ValueError:
            datos = []
        filas = [d for d in datos if isinstance(d, dict) and str(d.get(clave)) == valor] \
            if isinstance(datos, list) else []
        return {"ok": bool(filas), "html": "",
                "texto": v.plano(f" {v.CORTE} ".join(_textos_del_json(filas)))}

    def leer(self, url: str, avalada: bool = False) -> dict[str, Any]:
        """``{"ok": bool, "html": str, "texto": plain text}`` of an official
        source; one outside the university's domain is not fetched, unless
        an official page links it as its plan (``avalada``)."""
        # (A source turned away as not official is read when an official page
        # vouches for it later in the run: the refusal was not a reading.)
        if url in self.leidas and (self.leidas[url]["ok"] or not avalada or v.es_oficial(url, self.sitio_web)):
            return self.leidas[url]
        if url.endswith("#catalogo"):
            self.leidas[url] = self.leer(url.removesuffix("#catalogo"), avalada=True)
            return self.leidas[url]
        if "#registro:" in url:
            base, filtro = url.split("#registro:", 1)
            clave, valor = filtro.split("=", 1)
            self.leidas[url] = self.registro(base, clave, valor)
            return self.leidas[url]
        archivo = CACHE / (hashlib.md5(url.encode()).hexdigest() + ".json")
        leida = None
        if archivo.exists():
            try:
                leida = json.loads(archivo.read_text())
            except ValueError:
                pass  # half written by another run at the same time: read again
        vieja = leida is not None and not leida.get("ok") and time.time() - archivo.stat().st_mtime > REINTENTO
        if vieja:
            leida = None
        if leida is None and not avalada and not v.es_oficial(url, self.sitio_web):
            leida = {"ok": False, "html": "", "texto": ""}
        elif leida is None:
            leida = self._traer(url, esperas=(0,) if vieja else (0, 10, 30))
            archivo.write_text(json.dumps(leida, ensure_ascii=False))
            time.sleep(PAUSA)
        self.leidas[url] = leida
        return leida

    def _traer(self, url: str, esperas: tuple[int, ...] = (0, 10, 30)) -> dict[str, Any]:
        from rumbo_scraper.spiders.generico import _tiene_contenido

        # A site that asks to slow down (429) or stumbles (5xx, a timeout)
        # is asked again after a wait: San Andrés answered none of its 1,284
        # profiles in a row, and every one of them opens.
        respuesta = None
        for espera in esperas:
            time.sleep(espera)
            try:
                respuesta = self.visitante.client.get(url)
            except Exception:
                respuesta = None
                continue
            if respuesta.status_code != 429 and respuesta.status_code < 500:
                break
        if respuesta is None or respuesta.status_code >= 400:
            return {"ok": False, "html": "", "texto": ""}
        tipo = respuesta.headers.get("content-type", "")
        if "pdf" in tipo or url.lower().split("?")[0].endswith(".pdf") or respuesta.content[:5] == b"%PDF-":
            return {"ok": True, "html": "", "texto": v.plano(_texto_del_pdf(respuesta.content))}
        # A plan published as a picture (a brochure): its text, read by OCR.
        if tipo.startswith("image/") or re.search(r"(?i)\.(?:png|jpe?g|webp)$", url.split("?")[0]):
            from rumbo_scraper.parsers.ocr import texto_de_imagen

            leido = texto_de_imagen(respuesta.content)
            return {"ok": bool(leido.strip()), "html": "", "texto": v.plano(leido)}
        # A plan in Word (UNDAV's tecnicaturas): its paragraphs and the rows of its tables.
        if "wordprocessingml" in tipo or url.lower().split("?")[0].endswith(".docx"):
            try:
                leido = _texto_del_docx(respuesta.content)
            except Exception:
                return {"ok": False, "html": "", "texto": ""}
            return {"ok": bool(leido.strip()), "html": "", "texto": v.plano(leido)}
        # A catalogue's spreadsheet (INET's institutes per degree): its cells.
        if "spreadsheet" in tipo or url.lower().split("?")[0].endswith(".xlsx"):
            from rumbo_scraper.parsers.terciarios_inet import filas_de_la_planilla

            try:
                filas = filas_de_la_planilla(respuesta.content)
            except Exception:
                return {"ok": False, "html": "", "texto": ""}
            return {"ok": True, "html": "",
                    "texto": v.plano(f" {v.CORTE} ".join(" ".join(f.values()) for f in filas))}
        if "json" in tipo:
            try:
                datos = respuesta.json()
            except ValueError:
                return {"ok": False, "html": "", "texto": ""}
            # A text that is a piece of a page (ISALUD's plans come as HTML
            # in its JSON: "Anatom&iacute;a</li>") is read as the page.
            textos = [v.texto_de_html(t) if re.search(r"<[a-zA-Z/]|&#?\w+;", t) else t
                      for t in _textos_del_json(datos)]
            return {"ok": True, "html": "", "crudo": respuesta.text,
                    "texto": v.plano(f" {v.CORTE} ".join(textos))}
        try:
            html = _con_la_codificacion_de_la_pagina(respuesta) or respuesta.text
        except UnicodeDecodeError:
            # A page whose header names an encoding it is not in (IUSM's says UTF-32).
            html = respuesta.content.decode("utf-8", errors="replace")
        # A piece of a site's script says its texts with escapes ("P\xfablica").
        if url.split("?")[0].endswith(".js"):
            return {"ok": True, "html": html, "texto": v.plano(gn._texto_js(html))}
        # A page that carries its PDF as base64 (the UNPA's plans) says what
        # the PDF says.
        if "pdfAsDataUri" in html:
            from rumbo_scraper.database.planes_unpa import pdf_de_la_pagina

            contenido = pdf_de_la_pagina(html)
            if contenido:
                return {"ok": True, "html": "", "texto": v.plano(_texto_del_pdf(contenido))}
        if not _tiene_contenido(html):
            html = self.visitante.get(url) or html
        texto = v.texto_de_html(html)
        return {"ok": True, "html": html, "texto": v.plano(texto + _texto_de_las_imagenes(self, html, url, texto))}


# A picture that is not content: a logo, an icon, a social network's button.
_NO_ES_CONTENIDO = re.compile(r"(?i)logo|icon|facebook|twitter|instagram|youtube|whatsapp|banner|avatar|sprite|favicon")


def _texto_de_las_imagenes(fuentes: "Fuentes", html: str, url: str, texto: str) -> str:
    """The text of the pictures a short page carries in its body, read by OCR:
    a faculty that publishes its plan of studies as one screenshot per year
    (the Facultad de Medicina's Fonoaudiología) says it there and nowhere else.
    Only the pictures of the page's own site, and only a page with little text
    of its own."""
    if len(texto) > 6000:
        return ""
    from urllib.parse import urljoin, urlparse

    from rumbo_scraper.parsers.ocr import texto_de_imagen

    sitio = urlparse(url).netloc
    imagenes = []
    for ruta in re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', html, re.I):
        direccion = urljoin(url, ruta.strip())
        if (urlparse(direccion).netloc == sitio and re.search(r"(?i)\.(?:png|jpe?g|webp)(?:\?|$)", direccion)
                and not _NO_ES_CONTENIDO.search(direccion) and direccion not in imagenes):
            imagenes.append(direccion)
    leido = []
    for direccion in imagenes[:12]:
        try:
            respuesta = fuentes.visitante.client.get(direccion)
            if respuesta.status_code < 400:
                leido.append(texto_de_imagen(respuesta.content))
        except Exception:
            continue
    return " " + " ".join(leido) if leido else ""


def _textos_del_json(datos: Any) -> list[str]:
    """Every text a JSON document holds, each on its own."""
    if isinstance(datos, dict):
        return [t for valor in datos.values() for t in _textos_del_json(valor)]
    if isinstance(datos, list):
        return [t for valor in datos for t in _textos_del_json(valor)]
    return [str(datos)] if isinstance(datos, str) else []


def _sin_encabezados(texto: str) -> str:
    """The text of a document's pages (separated by form feeds) without the
    lines most pages repeat, compared with their digits made one: a running
    header and footer ("Pág. 4 de 5", "Reporte de Plan de Estudios - …")."""
    paginas = texto.split("\f")
    if len(paginas) < 3:
        return ""
    forma = lambda linea: re.sub(r"\d+", "#", " ".join(linea.split()))
    cuenta = Counter(forma(l) for pagina in paginas for l in set(pagina.splitlines()) if l.strip())
    repetidas = {f for f, n in cuenta.items() if n >= max(3, 0.6 * len(paginas))}
    return " ".join(l for pagina in paginas for l in pagina.splitlines()
                    if l.strip() and forma(l) not in repetidas)


# A scanned document takes minutes to read by OCR, and a province's design is the source of dozens of careers: each
# document is read once, and a scanned one is kept on disk for the next run.
_LEIDOS: dict[str, str] = {}
_CANDADOS: dict[str, threading.Lock] = {}
_CANDADO = threading.Lock()
LECTURAS_POR_OCR = Path("data/ocr_cache")


def _texto_del_docx(contenido: bytes) -> str:
    """The text of a Word document (UNDAV publishes its tecnicaturas' plans as ``.docx``): each
    paragraph, and each row of a table with its cells side by side, one after the other."""
    import io
    import zipfile
    from xml.etree import ElementTree as ET

    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    raiz = ET.fromstring(zipfile.ZipFile(io.BytesIO(contenido)).read("word/document.xml"))

    def texto(nodo: Any) -> str:
        return " ".join("".join(t.text or "" for t in nodo.iter(w + "t")).split())

    trozos: list[str] = []
    for nodo in raiz.iter():
        if nodo.tag == w + "tr":
            trozos.append(" ".join(c for c in (texto(tc) for tc in nodo.findall(w + "tc")) if c))
        elif nodo.tag == w + "p" and not any(a.tag == w + "tc" for a in _ancestros(raiz, nodo)):
            trozos.append(texto(nodo))
    return "\n".join(t for t in trozos if t)


def _ancestros(raiz: Any, nodo: Any) -> list[Any]:
    """The elements that contain ``nodo`` in the tree under ``raiz``."""
    camino: list[Any] = []

    def buscar(actual: Any) -> bool:
        if actual is nodo:
            return True
        for hijo in actual:
            camino.append(actual)
            if buscar(hijo):
                return True
            camino.pop()
        return False

    buscar(raiz)
    return camino


def _texto_del_pdf(contenido: bytes) -> str:
    clave = hashlib.md5(contenido).hexdigest()
    with _CANDADO:
        candado = _CANDADOS.setdefault(clave, threading.Lock())
    with candado:
        if clave not in _LEIDOS:
            guardado = LECTURAS_POR_OCR / f"{clave}.txt"
            if guardado.exists():
                _LEIDOS[clave] = guardado.read_text()
            else:
                texto, escaneado = _leer_pdf(contenido)
                if escaneado:
                    LECTURAS_POR_OCR.mkdir(parents=True, exist_ok=True)
                    guardado.write_text(texto)
                _LEIDOS[clave] = texto
        return _LEIDOS[clave]


# Scans whose faint tables the usual OCR passes read short of a name or two, and a pass of tesseract's own page layout
# (psm 3) at 300 dpi reads whole: Buenos Aires' Periodismo design (Res. 505/13).
_CON_OTRA_PASADA = frozenset({"6120cacb900e2c1bb86ee5db61b2d980"})


def _otra_pasada(documento: Path) -> str:
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as carpeta:
        subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", "-l", "60", str(documento), str(Path(carpeta) / "p")],
                       capture_output=True, timeout=600)
        return " ".join(subprocess.run(["tesseract", str(imagen), "-", "-l", "spa", "--psm", "3"], capture_output=True,
                                       text=True, timeout=300).stdout for imagen in sorted(Path(carpeta).glob("p-*.png")))


# A page that is a picture with no text of its own (a plan's table pasted into a PDF that has a text layer on the other pages:
# the UBA's Psicología postgraduates'): its picture covers a quarter of the page and the page says under 100 letters.
_PAGINAS_DE_IMAGEN_MAX = 8


def _paginas_de_imagen(contenido: bytes) -> str:
    """The text of the pages that are mostly a picture, read by OCR (the pictures' words, laid out as ``ocr.texto_de_imagen``)."""
    import io
    import subprocess
    import tempfile

    import pdfplumber
    from rumbo_scraper.parsers.ocr import texto_de_imagen

    paginas = []
    try:
        with pdfplumber.open(io.BytesIO(contenido)) as pdf:
            for numero, pagina in enumerate(pdf.pages[:60], 1):
                tapada = sum((i["x1"] - i["x0"]) * (i["bottom"] - i["top"]) for i in pagina.images) / max(1, pagina.width * pagina.height)
                if tapada >= 0.25 and len(re.findall(r"[A-Za-z]", pagina.extract_text() or "")) < 100:
                    paginas.append(numero)
    except Exception:
        return ""
    texto = []
    with tempfile.TemporaryDirectory() as carpeta:
        documento = Path(carpeta) / "plan.pdf"
        documento.write_bytes(contenido)
        for numero in paginas[:_PAGINAS_DE_IMAGEN_MAX]:
            imagen = Path(carpeta) / f"i{numero}"
            hecho = subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", "-singlefile", "-f", str(numero), "-l", str(numero),
                                    str(documento), str(imagen)], capture_output=True, timeout=300)
            if hecho.returncode == 0 and imagen.with_suffix(".png").exists():
                texto.append(texto_de_imagen(imagen.with_suffix(".png").read_bytes()))
    return " ".join(texto)


def _leer_pdf(contenido: bytes) -> tuple[str, bool]:
    """(the document's text, whether it had to be read by OCR)."""
    import io

    import pdfplumber

    # The text, and each cell of its tables on its own: a name the cell
    # wraps comes out whole, where the page's text interleaves the columns.
    partes = []
    try:
        with pdfplumber.open(io.BytesIO(contenido)) as pdf:
            # (The UNGS's list of commissions runs to 78 pages.)
            for pagina in pdf.pages[:200]:
                partes.append(pagina.extract_text() or "")
                for tabla in pagina.extract_tables():
                    for fila in tabla:
                        partes.append(f" {v.CORTE} ".join(" ".join((c or "").split())
                                                          for c in fila))
                        partes.append(v.CORTE)
    except Exception:
        pass
    # A Calibri whose "ti" and "fí" have no Unicode ("Matemá\ufffdco", IUGNA's plans): the text
    # with them told apart by the glyphs' widths.
    if any("\ufffd" in parte for parte in partes):
        from rumbo_scraper.parsers.ligaduras import texto_reparado

        try:
            partes.append(texto_reparado(contenido) or "")
        except Exception:
            pass
    # And the text as laid out: a name pdfplumber glues to the next column
    # comes apart there.
    import html
    import subprocess
    import tempfile

    try:
        with tempfile.NamedTemporaryFile(suffix=".pdf") as archivo:
            archivo.write(contenido)
            archivo.flush()
            partes.append(subprocess.run(["pdftotext", "-layout", archivo.name, "-"], capture_output=True,
                                         text=True, timeout=120).stdout)
            # And in the order it was written: a table's centred name, whose
            # lines the layout puts above and below its row ("Introducción a
            # la" / "1 Cuatrimestral" / "Computación"), comes out whole there.
            partes.append(subprocess.run(["pdftotext", "-raw", archivo.name, "-"], capture_output=True,
                                         text=True, timeout=120).stdout)
            # And the pages joined with what every page repeats (its running
            # header and footer, numbers aside) left out: a name that breaks
            # at a page's end goes on after the table's header on the next.
            partes.append(_sin_encabezados(subprocess.run(["pdftotext", "-raw", archivo.name, "-"],
                                                          capture_output=True, text=True, timeout=120).stdout))
            # And each block of text on its own: a name wrapped within its
            # column, beside other columns (the YMCA's plans), is one block.
            cajas = subprocess.run(["pdftotext", "-bbox-layout", archivo.name, "-"], capture_output=True,
                                   text=True, timeout=120).stdout
            for bloque in re.findall(r"<block\b.*?</block>", cajas, re.S):
                partes.append(" ".join(html.unescape(p) for p in re.findall(r">([^<]+)</word>", bloque)))
                partes.append(v.CORTE)
    except Exception:
        pass
    texto = " ".join(partes)
    escaneado = len(re.findall(r"[A-Za-z]", texto)) < 200
    if not escaneado:
        imagenes = _paginas_de_imagen(contenido)
        if imagenes.strip():
            # (Kept next to the scanned ones: this reading takes a while too.)
            texto += " " + imagenes
            escaneado = True
    # A scanned plan (Edición's at the UBA: thirteen page pictures, no
    # text): its pages, read by OCR.
    if escaneado:
        from rumbo_scraper.parsers.ocr import texto as texto_escaneado

        with tempfile.TemporaryDirectory() as carpeta:
            documento = Path(carpeta) / "plan.pdf"
            documento.write_bytes(contenido)
            texto += " " + texto_escaneado(documento)
            # And each page as a picture, laid out column by column (a plan
            # in two columns: the page's lines alone interleave them).
            from rumbo_scraper.parsers.ocr import tamano, texto_de_imagen

            subprocess.run(["pdftoppm", *tamano(documento, 200), "-png", "-l", "12", str(documento), str(Path(carpeta) / "p")],
                           capture_output=True, timeout=300)
            for imagen in sorted(Path(carpeta).glob("p-*.png")):
                texto += " " + texto_de_imagen(imagen.read_bytes())
            if hashlib.md5(contenido).hexdigest() in _CON_OTRA_PASADA:
                texto += " " + _otra_pasada(documento)
    return texto, escaneado


def _dominios(url: str) -> tuple[str, ...]:
    host = urlparse(url).netloc.removeprefix("www.")
    return (host, host.split(".", 1)[-1]) if host.count(".") > 2 else (host,)


def _planes_enlazados(html: str, pagina: str) -> list[str]:
    """The documents an official page links as its plan, wherever they are
    kept: the ITBA keeps its plans on its own Amazon storage, and the page
    that links them is the university saying they are its plans (the
    YMCA's, on Drive)."""
    from urllib.parse import urljoin

    from bs4 import BeautifulSoup

    from rumbo_scraper.spiders.generico import _NO_ES_EL_PLAN, _PLAN

    halladas = []
    soup = BeautifulSoup(html or "", "html.parser")
    # A page that sets its own base (UNRN's <base href="/carrera.php">) links from there.
    base = soup.find("base", href=True)
    pagina = urljoin(pagina, base["href"]) if base else pagina
    for enlace in soup.find_all("a", href=True):
        url = urljoin(pagina, enlace["href"].strip())
        # A file on Drive (the YMCA's plans), read from its own address.
        en_drive = re.search(r"drive\.google\.com/file/d/([\w-]+)", url)
        if en_drive:
            url = f"https://drive.google.com/uc?export=download&id={en_drive.group(1)}"
        elif not urlparse(url).path.lower().endswith(".pdf"):
            continue
        junto = re.sub(r"[-_+]+|%20", " ", f"{enlace.get_text(' ', strip=True)} {url}")
        if _PLAN.search(junto) and not _NO_ES_EL_PLAN.search(junto) and url not in halladas:
            halladas.append(url)
    return halladas


def _enlaza_en_drive(html: str | None, documento: str) -> bool:
    """Whether the page links the Drive file or Google document ``documento`` downloads."""
    archivo = re.search(r"[?&]id=([\w-]+)|/d/([\w-]+)", documento)
    return bool(archivo) and (archivo.group(1) or archivo.group(2)) in (html or "")


# {university: {"pagina", "carpeta", "archivos"}}: the files listed in a Drive folder of plans that the university's own
# page links (UNLaR's home links the folder, not each file).
CARPETAS_OFICIALES = Path("data/carpetas_oficiales.json")


def _en_carpeta_enlazada(fuentes: "Fuentes", corto: str, documento: str, ruta: Path | None = None) -> bool:
    """Whether ``documento`` is a listed file of a folder the university's page still links."""
    ruta = ruta or CARPETAS_OFICIALES
    dato = (json.loads(ruta.read_text()) if ruta.exists() else {}).get(corto)
    archivo = re.search(r"[?&]id=([\w-]+)|/d/([\w-]+)", documento)
    if not dato or not archivo or (archivo.group(1) or archivo.group(2)) not in dato["archivos"]:
        return False
    return v.es_oficial(dato["pagina"], fuentes.sitio_web) and dato["carpeta"] in (fuentes.leer(dato["pagina"])["html"] or "")


def _planes_del_registro(leida: dict[str, Any], carrera: str, lugar: str | None = None) -> list[str]:
    """The documents the records of an official JSON source link as the
    career's plan: the records that name the career (and, given ``lugar``,
    are of that place: the Agencia's "lugar": "10" or "90 - GRIERSON Sede
    Caballito" is the IFTS N° 10 or 90, as ``terciarios`` reads it), their
    values that are a PDF's or a Drive file's address (read from its own
    address)."""
    try:
        datos = json.loads(leida.get("crudo") or "[]")
    except ValueError:
        return []
    clave = comparison_key(carrera)
    documentos = []
    for registro in datos if isinstance(datos, list) else []:
        if not isinstance(registro, dict) or not any(
                isinstance(valor, str) and comparison_key(valor) == clave for valor in registro.values()):
            continue
        numero = re.search(r"\d+", str(registro.get("lugar") or ""))
        if lugar is not None and not (numero and numero.group() == lugar):
            continue
        for campo, valor in registro.items():
            if not (isinstance(valor, str) and re.search(r"(?i)plan", campo)):
                continue
            en_drive = re.search(r"drive\.google\.com/file/d/([\w-]+)", valor)
            documento = (f"https://drive.google.com/uc?export=download&id={en_drive.group(1)}" if en_drive
                         else valor if re.match(r"https?://\S+\.pdf$", valor, re.I) else None)
            if documento and documento not in documentos:
                documentos.append(documento)
    return documentos


def _plan_uai(fuentes: "Fuentes", url: str, html: str, carrera: str) -> list[str]:
    """The UAI serves each plan from its plan service, by the code the
    career's page declares: the index of plans, then the newest."""
    from rumbo_scraper.parsers import uai

    codigo = uai.parse_plan_reference(html)["codigo"]
    if not codigo:
        return []
    planes = uai.read_plan_codes(fuentes.leer(uai.plan_index_url(codigo))["html"])
    return [uai.plan_detail_url(codigo, planes[0])] if planes else []


def _fuentes_utn(fuentes: "Fuentes", url: str, html: str, carrera: str) -> list[str]:
    """The UTN's career page is a search its browser fills in from the
    catalogue's public service: the career's record there, and the plan the
    service files for it."""
    from urllib.parse import parse_qs

    from rumbo_scraper.parsers import utn

    carrera = (parse_qs(urlparse(url).query).get("idSeleccion") or [None])[0]
    if not carrera:
        return []
    documentos = fuentes.leer(utn.documents_url(carrera))
    try:
        plan = utn.plan_document_url(json.loads(documentos.get("crudo") or "[]"))
    except ValueError:
        plan = None
    # The career's record in each of the catalogue's listings, as a source
    # of its own (`Fuentes.registro`): "#registro:id_carreras=801".
    registros = [f"{utn.catalogue_url(consulta)}#registro:id_carreras={carrera}"
                 for consulta, _ in utn.CAREER_KINDS]
    return registros + ([plan] if plan else [])


def _fuentes_uba(fuentes: "Fuentes", url: str, html: str, carrera: str) -> list[str]:
    """Each UBA faculty links the plan from the career's page with its own
    label; Engineering files every plan in one index of resolutions, and
    Political Science lists its cycles on the students' page."""
    from rumbo_scraper.database import planes_uba
    from rumbo_scraper.parsers import uba

    halladas = [uba.plan_document_url(html, url)] if html else []
    if carrera in planes_uba.POR_CICLOS:
        halladas.append(planes_uba.POR_CICLOS[carrera])
    indice = planes_uba.documentos_de_ingenieria(fuentes.leer(planes_uba.INGENIERIA)["html"])
    carreras = {comparison_key(carrera): {"nombre_carrera": carrera}}
    halladas += [documento for nombre, documento in indice.items()
                 if planes_uba._emparejar(nombre, carreras)]
    return [h for h in halladas if h]


# Where a university keeps a career's data apart from its page, the way its
# own reader found it: a plan service, a catalogue's public API.
def _del_catalogo(guia: str):
    """A university whose pages are built in the browser from its own
    public catalogue: the catalogue says the career ("#catalogo": the whole
    list, read as one source; the seal links the career's page)."""
    return lambda fuentes, url, html, carrera: [guia + "#catalogo"]


def _fuentes_uncaus(fuentes: "Fuentes", url: str, html: str, carrera: str) -> list[str]:
    """The Chaco Austral's careers are data in a piece of its site's script."""
    catalogo = gn.catalogo_uncaus(lambda u: fuentes.leer(u, avalada=True)["html"])
    return [catalogo + "#catalogo"] if catalogo else []


def _fuentes_iugna(fuentes: "Fuentes", url: str, html: str, carrera: str) -> list[str]:
    """Gendarmería's careers are components of a piece of its site's script."""
    catalogo = gn.catalogo_iugna(lambda u: fuentes.leer(u, avalada=True)["html"])
    return [catalogo + "#catalogo"] if catalogo else []


def _fuentes_isalud(fuentes: "Fuentes", url: str, html: str, carrera: str) -> list[str]:
    """ISALUD's pages are an app filled from its own service, which answers
    with a session's ticket: asked afresh each time (a kept one expires)."""
    try:
        sesion = fuentes.visitante.client.get(gn.ISALUD).text
    except Exception:
        return []
    listado = gn.listado_isalud(sesion)
    return [listado + "#catalogo"] if listado else []


_FUENTES_PROPIAS = {"UAI": _plan_uai, "UTN": _fuentes_utn, "UBA": _fuentes_uba,
                    "UNSO": _del_catalogo(gn.UNSO), "UNCAUS": _fuentes_uncaus,
                    "IUGNA": _fuentes_iugna, "ISALUD": _fuentes_isalud}


REVISADOS_A_MANO = Path("data/planes_revisados_a_mano.json")
# A subject the official plan misspells, accepted by the user one by one: (short name, career, subject) and the page with
# the misspelling it must still say. Any other name the plan does not say stays contradicted.
ERRATAS_ACEPTADAS: dict[tuple[str, str, str], tuple[str, str]] = {
    # "Auditoría de getión" in the plan's own page. 2026-12-27.
    ("unt", "Contador Público", "Auditoría de gestión"):
        ("https://face.unt.edu.ar/web/programas/app/contador-publico-2018.html", "Auditoría de getión"),
}


# {university's short name: {programme's comparison key: page or document}}, for plans read once by hand-run readers.
FUENTES_LEIDAS = Path("data/planes_fuentes_leidas.json")


def _planes_publicados() -> dict[tuple[str, str], str]:
    """The page each plan was read from, by (university, career), from the
    readers that kept it."""
    urls = {}
    for archivo in Path("data").glob("*_planes.json"):
        corto = archivo.name.removesuffix("_planes.json")
        for plan in json.loads(archivo.read_text()).get("planes") or []:
            if plan.get("url"):
                urls[(corto, comparison_key(plan.get("nombre")))] = plan["url"]
    if FUENTES_LEIDAS.exists():
        for corto, programas in json.loads(FUENTES_LEIDAS.read_text()).items():
            urls.update({(corto, clave): url for clave, url in programas.items()})
    return urls


def verificar_universidad(datos: dict[str, Any], planes: dict[tuple[str, str], str]) -> dict[str, Any]:
    from rumbo_scraper.spiders.generico import _documento_del_plan, _enlace_al_plan
    from rumbo_scraper.database.planes_documentos import _documento_con_su_nombre
    from rumbo_scraper.parsers.unc import plan_mas_nuevo
    from rumbo_scraper.parsers.planes_posgrado_sitios import fuentes_del_plan

    ficha = datos["universidades"][0]
    sitio_web = ficha.get("sitio_web")
    corto = (ficha.get("nombre_corto") or "").lower()
    fuentes = Fuentes(sitio_web)
    resultado: dict[str, list[dict[str, Any]]] = {"ofertas": [], "materias": [], "docentes": []}
    try:
        # --- offers: the page names the career ---------------------------
        paginas_de: dict[str, list[str]] = defaultdict(list)
        programas = [(o.get("url_oficial"), o.get("carrera_nombre")) for o in datos.get("ofertas") or []]
        programas += [(p.get("url_oficial"), p.get("nombre_programa"))
                      for p in datos.get("posgrados") or []]
        for url, carrera in programas:
            if url and carrera and url not in paginas_de[carrera]:
                paginas_de[carrera].append(url)
        propias = _FUENTES_PROPIAS.get(ficha.get("nombre_corto") or "")
        for carrera, urls in paginas_de.items():
            for url in urls:
                leida = fuentes.leer(url) if v.es_oficial(url, sitio_web) else {"ok": False}
                estado = v.estado_de_la_fuente(url, sitio_web, leida["ok"])
                fuente = url
                if estado is None:
                    dice = (v.nombra_la_carrera(leida["html"] or "", carrera)
                            or v.dice(leida["texto"], carrera))
                    # The page a browser fills in says it through the source
                    # it is filled from.
                    for otra in (propias(fuentes, url, leida["html"], carrera)
                                 if propias and not dice else []):
                        propia = fuentes.leer(otra, avalada=True)
                        if propia["ok"] and v.dice(propia["texto"], carrera):
                            # A catalogue's record is data, not a page: the
                            # seal links the career's page it fills.
                            dice, fuente = True, url if "#registro:" in otra or otra.endswith("#catalogo") else otra
                            break
                    estado = v.VERIFICADO if dice else v.NO_LO_DICE
                resultado["ofertas"].append({"carrera": carrera, "url": url, "estado": estado,
                                             "fuente": fuente})

        # --- subjects: the plan names the subject ------------------------
        por_carrera: dict[str, list[str]] = defaultdict(list)
        for materia in datos.get("materias") or []:
            nombre, carrera = materia.get("nombre_materia"), materia.get("carrera_o_programa")
            if nombre and carrera and nombre not in por_carrera[carrera]:
                por_carrera[carrera].append(nombre)
        # A CABA IFTS's careers are recorded at the Agencia de Aprendizaje,
        # its own site, whatever page the career was found on (INET's).
        ifts = re.fullmatch(r"ifts (\d+)", corto)
        # A plan published only as an image, copied by one person of the team
        # and checked by another (``planes_manuales``): taken on their word,
        # its source the image on the university's site.
        revisados = (json.loads(REVISADOS_A_MANO.read_text()) if REVISADOS_A_MANO.exists() else {}).get(corto, {})
        for carrera, revision in revisados.items():
            if carrera in por_carrera and v.es_oficial(revision["url"], sitio_web):
                resultado["materias"] += [{"carrera": carrera, "materia": materia, "estado": v.VERIFICADO,
                                           "fuente": revision["url"]} for materia in por_carrera.pop(carrera)]
        for carrera, materias in por_carrera.items():
            candidatas = list(paginas_de.get(carrera, []))
            if ifts and CABA_IFTS not in candidatas:
                candidatas.append(CABA_IFTS)
            publicada = planes.get((corto, comparison_key(carrera)))
            # A Drive file kept by its viewer address (".../file/d/<id>/view") is read from its download address:
            # the viewer serves a preview page with part of the text, and the plan's later years went unread.
            en_drive = re.search(r"drive\.google\.com/file/d/([\w-]+)", publicada or "")
            if en_drive:
                publicada = f"https://drive.google.com/uc?export=download&id={en_drive.group(1)}"
            if publicada and publicada not in candidatas:
                candidatas.append(publicada)
            # A page that shows its plan in a frame (UNJu's Humanidades):
            # the frame's page is the plan's source.
            for url in list(candidatas):
                marco = BeautifulSoup(fuentes.leer(url)["html"] or "", "html.parser").find("iframe", src=True)
                if marco and v.es_oficial(urljoin(url, marco["src"]), sitio_web):
                    candidatas.append(urljoin(url, marco["src"]))
            textos = {}
            # A document kept on Drive is the university's when its own page of the programme links it.
            if publicada and urlparse(publicada).netloc in ("drive.google.com", "docs.google.com") and (any(
                    v.es_oficial(url, sitio_web) and _enlaza_en_drive(fuentes.leer(url)["html"], publicada)
                    for url in paginas_de.get(carrera, [])) or _en_carpeta_enlazada(fuentes, corto, publicada)):
                leida = fuentes.leer(publicada, avalada=True)
                if leida["ok"]:
                    textos[publicada] = leida["texto"]
            for url in candidatas:
                leida = fuentes.leer(url)
                if leida["ok"]:
                    textos[url] = leida["texto"]
                # An official service's record of the career that links its
                # plan (the Agencia de Aprendizaje's "planEstudio", on Drive).
                for documento in _planes_del_registro(leida, carrera, ifts.group(1) if ifts else None):
                    if documento not in textos and fuentes.leer(documento, avalada=True)["ok"]:
                        textos[documento] = fuentes.leer(documento, avalada=True)["texto"]
            if sum(1 for m in materias if any(v.dice(t, m) for t in textos.values())) \
                    < v.PLAN_HALLADO * len(materias):
                # The page does not have the plan: the plan is the page or
                # the document it links.
                for url in candidatas:
                    html = fuentes.leer(url)["html"]
                    if not html:
                        continue
                    dominios = _dominios(url)
                    enlace = _enlace_al_plan(html, url, dominios)
                    # The newest of the plans a page links by year ("Plan de
                    # estudios 2025" beside "2005"): the one the plan was read from.
                    otras = [plan_mas_nuevo(html, url), _documento_del_plan(html, url, dominios),
                             _documento_con_su_nombre(html, url, carrera), enlace]
                    if enlace and fuentes.leer(enlace)["html"]:
                        otras.append(_documento_del_plan(fuentes.leer(enlace)["html"], enlace,
                                                         _dominios(enlace)))
                    for otra in otras:
                        if otra and otra not in textos and v.es_oficial(otra, sitio_web):
                            leida = fuentes.leer(otra)
                            if leida["ok"]:
                                textos[otra] = leida["texto"]
                    for propia in propias(fuentes, url, html, carrera) if propias else []:
                        # Declared here as the university's own: its reader
                        # found the data there.
                        leida = fuentes.leer(propia, avalada=True)
                        if leida["ok"] and propia not in textos:
                            textos[propia] = leida["texto"]
                    # The postgraduate hosts with readers of their own: the same links the plan was read through.
                    for otra in fuentes_del_plan(html, url, lambda u: fuentes.leer(u)["html"]):
                        if otra not in textos and v.es_oficial(otra, sitio_web):
                            leida = fuentes.leer(otra)
                            if leida["ok"]:
                                textos[otra] = leida["texto"]
                    if v.es_oficial(url, sitio_web):
                        for documento in _planes_enlazados(html, url):
                            if documento not in textos:
                                leida = fuentes.leer(documento, avalada=True)
                                if leida["ok"]:
                                    textos[documento] = leida["texto"]
            for materia, (estado, fuente, corregida) in v.materias_del_plan(materias, textos).items():
                if estado == v.NO_LO_DICE:
                    estado, fuente = _errata_aceptada(corto, carrera, materia, textos) or (estado, fuente)
                fila = {"carrera": carrera, "materia": materia, "estado": estado, "fuente": fuente}
                if corregida:
                    fila["como_la_dice_la_fuente"] = corregida
                resultado["materias"].append(fila)

        # --- teachers: the profile names the person ----------------------
        for docente in datos.get("docentes") or []:
            nombre, url = docente.get("nombre"), docente.get("perfil_url")
            leida = fuentes.leer(url) if v.es_oficial(url, sitio_web) else {"ok": False}
            estado = v.estado_de_la_fuente(url, sitio_web, leida["ok"])
            if estado is None:
                estado = (v.VERIFICADO if v.nombra_a_la_persona(leida["texto"], nombre)
                          else v.NO_LO_DICE)
            resultado["docentes"].append({"nombre": nombre, "perfil_url": url, "estado": estado})
    finally:
        fuentes.close()
    return resultado


def _veredictos_que_siguen(anterior: dict[str, Any] | None,
                           hallado: dict[str, Any]) -> list[dict[str, Any]]:
    """The earlier verdicts the export acted on, which this run cannot see.

    The export leaves out a subject its plan contradicts and renames one the
    plan writes without a glued code. The next run reads that export, so it
    no longer sees either, and forgetting them would bring both back on the
    export after it.
    """
    vistas = {(fila["carrera"], fila["materia"]) for fila in hallado["materias"]}
    return [fila for fila in (anterior or {}).get("materias") or []
            if (fila["carrera"], fila["materia"]) not in vistas
            and (fila["estado"] == v.NO_LO_DICE or fila.get("como_la_dice_la_fuente"))]


def _errata_aceptada(corto: str, carrera: str, materia: str, textos: dict[str, str]) -> tuple[str, str] | None:
    """The verdict of a subject whose misspelling in its plan the user accepted, while the page still has it."""
    url, errata = ERRATAS_ACEPTADAS.get((corto, carrera, materia), ("", ""))
    return (v.VERIFICADO, url) if url in textos and v.dice(textos[url], errata) else None


def _contradichas_antes(anterior: dict[str, Any] | None) -> list[dict[str, Any]]:
    """The subjects an earlier run found their plan did not say, as the
    export's subjects, to be checked again."""
    return [{"nombre_materia": fila["materia"], "carrera_o_programa": fila["carrera"]}
            for fila in (anterior or {}).get("materias") or [] if fila["estado"] == v.NO_LO_DICE]


def resumen(universidad: dict[str, Any]) -> str:
    partes = []
    for tipo in ("ofertas", "materias", "docentes"):
        cuenta = Counter(fila["estado"] for fila in universidad[tipo])
        if cuenta:
            partes.append(f"{tipo} {cuenta[v.VERIFICADO]}/{sum(cuenta.values())}"
                          + "".join(f" {k}={n}" for k, n in cuenta.items() if k != v.VERIFICADO))
    return " · ".join(partes)


def main() -> None:
    parser = argparse.ArgumentParser(description="Verificar el catálogo contra las fuentes oficiales")
    parser.add_argument("universidades", nargs="*", help="Nombres cortos; todas si se omite")
    args = parser.parse_args()

    CACHE.mkdir(parents=True, exist_ok=True)
    planes = _planes_publicados()
    entradas = [e["datos"] for e in json.loads(CATALOGO.read_text())["universidades"]
                if not args.universidades
                or e["datos"]["universidades"][0].get("nombre_corto") in args.universidades]
    anterior = json.loads(RESULTADO.read_text()) if RESULTADO.exists() else {}
    universidades = dict(anterior.get("universidades") or {})
    escritura = threading.Lock()

    def una(datos: dict[str, Any]) -> None:
        ficha = datos["universidades"][0]
        inicio = time.monotonic()
        # A subject the export left out because its plan did not say it is
        # checked again: the plan read anew (its copy in the cache renewed)
        # may say it now, and the verdict would otherwise stand for good.
        # Only the plan saying it clears it: a plan not found this time
        # leaves it out still.
        antes = _contradichas_antes((anterior.get("universidades") or {}).get(ficha["nombre_oficial"]))
        datos = {**datos, "materias": list(datos.get("materias") or []) + antes}
        try:
            hallado = verificar_universidad(datos, planes)
        except Exception as error:  # a university that fails leaves the rest
            print(f"{ficha.get('nombre_corto'):9} | error: {error!r}", flush=True)
            return
        de_antes = {(m["carrera_o_programa"], m["nombre_materia"]) for m in antes}
        for fila in hallado["materias"]:
            if (fila["carrera"], fila["materia"]) in de_antes and fila["estado"] != v.VERIFICADO:
                fila["estado"] = v.NO_LO_DICE
        print(f"{ficha.get('nombre_corto'):9} | {time.monotonic() - inicio:5.0f}s | "
              f"{resumen(hallado)}", flush=True)
        with escritura:
            hallado["materias"] += _veredictos_que_siguen(
                (anterior.get("universidades") or {}).get(ficha["nombre_oficial"]), hallado)
            universidades[ficha["nombre_oficial"]] = hallado
            RESULTADO.write_text(json.dumps({"fecha": date.today().isoformat(),
                                             "universidades": universidades},
                                            ensure_ascii=False, indent=1) + "\n")

    with ThreadPoolExecutor(HILOS) as grupo:
        list(grupo.map(una, entradas))

    total = defaultdict(Counter)
    for universidad in universidades.values():
        for tipo, filas in universidad.items():
            total[tipo].update(fila["estado"] for fila in filas)
    for tipo, cuenta in total.items():
        print(f"{tipo}: {dict(cuenta)}", flush=True)


if __name__ == "__main__":
    main()
