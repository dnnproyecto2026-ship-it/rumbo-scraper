"""Plans of studies of the programs of other countries (Chile, Peru, Bolivia, Uruguay), kept in `paises_materias`.

Three commands::

    python -m rumbo_scraper.paises.planes cola [N]            institutions with the most programs still without a plan
    python -m rumbo_scraper.paises.planes programas PAIS COD  an institution's programs without a plan, as the base names them
    python -m rumbo_scraper.paises.planes cargar ARCHIVO.tsv [--aplicar] [--aceptados ARCHIVO.txt] [--espera ARCHIVO.tsv]

`cargar` reads a TSV (columns: pais, codigo_institucion, programa, nivel, anio, periodo, nombre_materia, fuente_url and,
for a plan that is only of one modality or campus, modalidad and sede: those go to `paises_materias_alcance`),
downloads each source document (only http/https, up to 50 MB, with the project's user agent; it is never run), reads it as
the verifier does and keeps a subject only if its name is in the document's text. What it cannot find goes to
`data/paises/planes_rechazadas.tsv` and is not loaded, unless its name is in the user's accepted-names file. Without
`--aplicar` it only reports. With `--espera` a career with any subject not found is not loaded at all: it goes whole to that file,
to wait for the user, so one reading of the documents is enough to load the rest. Loading is idempotent (a subject already there is left alone) and never deletes.
"""
from __future__ import annotations

import csv
import hashlib
import html
import io
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

RAIZ = Path(__file__).resolve().parents[2]
CACHE = RAIZ / "data" / "paises" / "planes_documentos"
RECHAZADAS = RAIZ / "data" / "paises" / "planes_rechazadas.tsv"
UA = "RumboScraper/0.4 (+catalogo educativo publico)"
MAX_BYTES = 50 * 1024 * 1024
COLUMNAS = ("pais", "codigo_institucion", "programa", "nivel", "anio", "periodo", "nombre_materia", "fuente_url")
MODALIDADES = ("", "presencial", "distancia", "semipresencial")
_PSQL = ["ssh", "-o", "BatchMode=yes", os.environ.get("RUMBO_SERVIDOR", "servidor-sin-configurar"), "docker", "exec", "-i", "base_scraper-db-1",
         "psql", "-U", "postgres", "-d", "scraper", "-v", "ON_ERROR_STOP=1"]


def _psql(sql: str, solo_lectura: bool = True) -> str:
    args = _PSQL + (["-At", "-F'\t'"] if solo_lectura else [])  # quoted: ssh hands the line to a remote shell
    hecho = subprocess.run(args, input=sql, capture_output=True, text=True, timeout=600)
    if hecho.returncode != 0:
        raise RuntimeError(hecho.stderr.strip()[:500])
    return hecho.stdout


def tipo_de(contenido: bytes) -> str:
    """The file's kind by its first bytes; some PDFs open with a blank line."""
    firmas = ((b"%PDF-", "pdf"), (b"\xff\xd8\xff", "jpg"), (b"\x89PNG", "png"), (b"RIFF", "webp"))
    if contenido.startswith(b"PK\x03\x04") and b"xl/" in contenido:
        return "xlsx"
    return next((t for firma, t in firmas if contenido.lstrip(b"\r\n \t").startswith(firma)), "html")


def texto_de_planilla(documento: Path) -> str:
    """Every written cell of a spreadsheet, one per line."""
    import openpyxl

    hojas = openpyxl.load_workbook(documento, read_only=True, data_only=True)
    return "\n".join(str(celda) for hoja in hojas for fila in hoja.iter_rows(values_only=True) for celda in fila if celda is not None)


def descargar(url: str) -> Path:
    """The document at `url`, kept by the hash of its address (``.pdf``, ``.jpg``, ``.png``, ``.webp``, ``.xlsx`` or ``.html`` by what it is)."""
    if urlparse(url).scheme not in ("http", "https"):
        raise ValueError(f"solo http/https: {url}")
    CACHE.mkdir(parents=True, exist_ok=True)
    clave = hashlib.md5(url.encode()).hexdigest()
    for existente in CACHE.glob(f"{clave}.*"):
        return existente
    # curl, not urllib: this machine's Python has no certificate chain for some official hosts, and curl's check stays on.
    hecho = subprocess.run(["curl", "-sL", "--compressed", "--max-time", "90", "--max-filesize", str(MAX_BYTES), "-A", UA,
                            "-w", "%{http_code}", "-o", "-", url], capture_output=True, timeout=120)
    contenido, codigo = hecho.stdout[:-3], hecho.stdout[-3:].decode(errors="ignore")
    if hecho.returncode != 0 or codigo != "200":
        raise ValueError(f"sin respuesta ({'curl ' + str(hecho.returncode) if hecho.returncode else 'HTTP ' + codigo}): {url}")
    destino = CACHE / f"{clave}.{tipo_de(contenido)}"
    destino.write_bytes(contenido)
    return destino


def texto_escrito(documento: Path) -> str:
    """A PDF's own text layer, in seconds; "" for any other document."""
    if documento.suffix != ".pdf":
        return ""
    hechos = [subprocess.run(["pdftotext", *modo, str(documento), "-"], capture_output=True, text=True, errors="ignore",
                             timeout=60).stdout for modo in ([], ["-layout"])]
    return "\n".join(hechos)


def _renglones_y_cajas(tsv: str) -> list[str]:
    """tesseract's words as two texts: the pieces of line, and the boxes: pieces one right under the other (less than a line's
    height apart) that share their centre or their left edge."""
    palabras = []
    for campos in (fila.split("\t") for fila in tsv.splitlines()[1:]):
        if len(campos) == 12 and campos[11].strip() and campos[10] != "-1":
            x, y, ancho, alto = map(int, campos[6:10])
            palabras.append((y + alto / 2, x, x + ancho, alto, campos[11]))
    piezas: list[dict] = []
    for centro, x, fin, alto, texto in sorted(palabras, key=lambda p: p[1]):
        pieza = next((p for p in piezas if abs(p["y"] - centro) < 0.5 * max(p["alto"], alto)
                      and -5 <= x - p["fin"] < 0.9 * max(p["alto"], alto)), None)
        if pieza:
            pieza.update(fin=max(fin, pieza["fin"]), alto=max(alto, pieza["alto"]), texto=f"{pieza['texto']} {texto}")
        else:
            piezas.append({"y": centro, "x": x, "fin": fin, "alto": alto, "texto": texto})
    cajas: list[list[dict]] = []
    for pieza in sorted(piezas, key=lambda p: p["y"]):
        for caja in cajas:
            ultima = caja[-1]
            alto = max(ultima["alto"], pieza["alto"])
            if 0 < pieza["y"] - ultima["y"] < 1.9 * alto and (
                    abs((pieza["x"] + pieza["fin"]) - (ultima["x"] + ultima["fin"])) < 2 * alto or abs(pieza["x"] - ultima["x"]) < 0.5 * alto):
                caja.append(pieza)
                break
        else:
            cajas.append([pieza])
    return ["\n".join(p["texto"] for p in piezas), "\n".join(" ".join(p["texto"] for p in caja) for caja in cajas)]


def _leer_suelto(dibujo) -> list[str]:
    salida = io.BytesIO()
    dibujo.save(salida, "PNG")
    return _renglones_y_cajas(subprocess.run(["tesseract", "-", "-", "-l", "spa", "--psm", "11", "tsv"], input=salida.getvalue(),
                                             capture_output=True, timeout=120).stdout.decode(errors="ignore"))


def _manchas(mascara, ancho_hueco: int, alto_hueco: int) -> list[tuple[int, int, int, int]]:
    """The boxes of text of a black on white drawing: the letters less than those gaps apart, as (left, top, right, bottom)."""
    paso = 6
    ancho, alto = mascara.width // paso, mascara.height // paso
    datos = mascara.crop((0, 0, ancho * paso, alto * paso)).reduce(paso).tobytes()
    pendientes = {i for i, gris in enumerate(datos) if gris < 235}
    vecinos = [(dx, dy) for dx in range(-(ancho_hueco // paso), ancho_hueco // paso + 1) for dy in range(-(alto_hueco // paso), alto_hueco // paso + 1)]
    salida = []
    while pendientes:
        pila = [pendientes.pop()]
        xs, ys = [], []
        while pila:
            y, x = divmod(pila.pop(), ancho)
            xs.append(x)
            ys.append(y)
            for dx, dy in vecinos:
                vecino = (y + dy) * ancho + x + dx
                if 0 <= x + dx < ancho and vecino in pendientes:
                    pendientes.remove(vecino)
                    pila.append(vecino)
        salida.append((min(xs) * paso, min(ys) * paso, (max(xs) + 1) * paso, (max(ys) + 1) * paso))
    return salida


def _leer_recortes(letras) -> list[str]:
    """Each box of text of a drawing (dark letters, 3000 wide) read on its own, at two sizes: the lines of a tight grid do not mix."""
    from PIL import Image, ImageOps

    recortes = []
    for caja in _manchas(letras.point(lambda p: 0 if p < 60 else 255), 18, 12):
        ancho, alto = caja[2] - caja[0], caja[3] - caja[1]
        if 60 < ancho < 900 and 25 < alto < 400:
            recorte = letras.crop((caja[0] - 8, caja[1] - 8, caja[2] + 8, caja[3] + 8)).point(lambda p: min(255, int(p * 1.6)))
            recorte = ImageOps.expand(recorte, 20, 255)
            recortes += [recorte.resize((int(recorte.width * k), int(recorte.height * k)), Image.LANCZOS) for k in (1.5, 0.8)]
    if len(recortes) > 600:  # not a grid but a photograph
        return []

    def leer(recorte) -> str:
        salida = io.BytesIO()
        recorte.save(salida, "PNG")
        return subprocess.run(["tesseract", "-", "-", "-l", "spa", "--psm", "6"], input=salida.getvalue(),
                              capture_output=True, timeout=60).stdout.decode(errors="ignore")

    with ThreadPoolExecutor(3) as hilos:
        return list(hilos.map(leer, recortes))


def _columnas(gris) -> list[tuple[int, int]]:
    """The columns of a ruled table: the strips between vertical lines that run down at least half of the picture."""
    from PIL import Image

    oscuro = gris.point(lambda p: 255 if p < 90 else 0).resize((gris.width, 1), Image.BOX)
    lineas = [x for x in range(gris.width) if oscuro.getpixel((x, 0)) > 127]
    return [(a + 1, b) for a, b in zip(lineas, lineas[1:]) if b - a > gris.width // 6]


def _leer_columnas(gris) -> list[str]:
    """Each wide column of a ruled table read on its own: beside its neighbours, tesseract drops whole rows of small capitals."""
    from PIL import Image

    from rumbo_scraper.parsers.ocr import texto_de_imagen

    lecturas = []
    for a, b in _columnas(gris):
        tira = gris.crop((a, 0, b, gris.height))
        for aumento in (2, 3):
            if tira.width * aumento > 3000:
                continue
            salida = io.BytesIO()
            tira.resize((tira.width * aumento, tira.height * aumento), Image.LANCZOS).save(salida, "PNG")
            lecturas.append(texto_de_imagen(salida.getvalue()))
    return lecturas


def texto_de_foto(contenido: bytes) -> str:
    """A plan published as a picture, read by the same OCR as the scans: as it is and enlarged, each reading keeps lines the other loses."""
    from PIL import Image, ImageChops, ImageOps

    from rumbo_scraper.parsers.ocr import texto_de_imagen

    foto = Image.open(io.BytesIO(contenido)).convert("RGB")

    def a_lo_ancho(ancho: int, modo: str = "RGB") -> bytes:
        salida = io.BytesIO()
        foto.resize((ancho, round(foto.height * ancho / foto.width)), Image.LANCZOS).convert(modo).save(salida, "PNG")
        return salida.getvalue()

    if not contenido.startswith((b"\xff\xd8\xff", b"\x89PNG")):  # tesseract may not read a .webp
        contenido = a_lo_ancho(foto.width)
    lecturas = [texto_de_imagen(contenido)] + [texto_de_imagen(a_lo_ancho(ancho)) for ancho in (3000, 4000) if foto.width < ancho]
    # tesseract's reading for loose text, once in greys and four times with the white or the black letters parted from the colour
    # behind them. The words are also put together box by box, for the grids whose names take two or three lines
    grande = foto.resize((3000, round(foto.height * 3000 / foto.width)), Image.LANCZOS)
    rojo, verde, azul = grande.split()
    menor = ImageChops.darker(ImageChops.darker(rojo, verde), azul)
    mayor = ImageChops.lighter(ImageChops.lighter(rojo, verde), azul)
    dibujos = [grande.convert("L"), ImageOps.invert(menor), mayor,
               menor.point(lambda p: 0 if p > 170 else 255), mayor.point(lambda p: 0 if p < 110 else 255)]
    with ThreadPoolExecutor(2) as hilos:
        for textos in hilos.map(_leer_suelto, dibujos):
            lecturas += textos
    lecturas += _leer_recortes(ImageOps.invert(menor)) + _leer_recortes(mayor)
    lecturas += _leer_columnas(foto.convert("L"))
    return "\n".join(lecturas)


def _paginas_escritas(documento: Path) -> list[str]:
    return subprocess.run(["pdftotext", "-layout", str(documento), "-"], capture_output=True, text=True, errors="ignore",
                          timeout=60).stdout.split("\f")[:-1]


def legible(texto: str) -> bool:
    """Whether a page's text is Spanish and not the codes of a font ("1MBOJöDBDJØO" for "Planificación"): a real page of this many
    words has some "de", "la", "y"... A page with few words is taken as it is."""
    palabras = re.findall(r"[^\W\d_]{3,}", texto)
    comunes = re.findall(r"(?<!\S)(?:de|del|la|las|el|los|en|y|a|para|con|e|the|of|and)(?!\S)", texto, re.I)
    return bool(palabras) and (len(palabras) < 40 or len(comunes) >= len(palabras) * 0.02)


def _paginas_dibujadas(documento: Path) -> list[bytes]:
    """As pictures, the pages of a short PDF whose text cannot be read: the ones with no words of their own (a grid drawn as one
    picture, even beside a page with text) and the ones whose letters are the codes of a font. They are read as the pictures are."""
    paginas = _paginas_escritas(documento)
    if len(paginas) > 6:
        return []
    leidas = []
    with tempfile.TemporaryDirectory() as carpeta:
        for n, pagina in enumerate(paginas, 1):
            if not legible(pagina):
                subprocess.run(["pdftoppm", "-png", "-singlefile", "-scale-to-x", "2600", "-scale-to-y", "-1", "-f", str(n), "-l", str(n),
                                str(documento), f"{carpeta}/{n}"], capture_output=True, timeout=400)
                leidas.append(Path(f"{carpeta}/{n}.png").read_bytes())
    return leidas


def texto_de(documento: Path) -> str:
    """The document's text as the verifier reads it (a PDF: its text layer, each table cell and OCR of scans; a picture: OCR)."""
    contenido = documento.read_bytes()
    if documento.suffix in (".jpg", ".png", ".webp"):
        return texto_de_foto(contenido)
    if documento.suffix == ".xlsx":
        return texto_de_planilla(documento)
    if documento.suffix == ".pdf":
        from rumbo_scraper.database.verificar_catalogo import _texto_del_pdf

        return "\n".join([_texto_del_pdf(contenido), *map(texto_de_foto, _paginas_dibujadas(documento))])
    try:
        crudo = contenido.decode("utf-8")
    except UnicodeDecodeError:  # an older page: read as UTF-8 it would lose every "Ñ"
        crudo = contenido.decode("latin-1") if b"\xc3" not in contenido else contenido.decode("utf-8", errors="ignore")
    # a grid the page draws from its own data (`{ id: "IC1", name: "Cálculo I", ...}`) is text the reader sees too
    crudo += " ".join(f" | {n} | " for n in re.findall(r'\{\s*id:\s*"[^"]*",\s*name:\s*"([^"]+)"', crudo))
    crudo = re.sub(r"<(script|style)\b.*?</\1>", " ", crudo, flags=re.S | re.I)
    return html.unescape(re.sub(r"<[^>]+>", " ", crudo))


def leer_tsv(ruta: Path) -> list[dict]:
    with open(ruta, encoding="utf-8", newline="") as fh:
        filas = list(csv.DictReader(fh, delimiter="\t"))
    faltan = [c for c in COLUMNAS if filas and c not in filas[0]]
    if faltan:
        raise SystemExit(f"faltan columnas: {faltan}")
    raras = {f.get("modalidad") or "" for f in filas} - set(MODALIDADES)
    if raras:
        raise SystemExit(f"modalidades que la app no tiene: {sorted(raras)}")
    return filas


def parece_materia(nombre: str) -> bool:
    """A name with its description glued to it, or half a name, is in the source letter by letter and still is not a subject."""
    cortado = nombre[:1].islower() or re.search(r"(,|\s(de|del|la|las|los|el|y|en|para|con|al|por))$", nombre)
    return not cortado and len(nombre) <= 150 and not re.search(r"\b(Descripción|Objetivos?|Créditos|Req):|https?:|@", nombre)


def verificar(filas: list[dict], aceptados: set[str]) -> tuple[list[dict], list[dict]]:
    """(rows whose subject name is in its source's text, rows that are not). A programme with a document that could not be opened (network,
    full disk) is left out whole: half a plan would look like a plan."""
    from rumbo_scraper import verificacion as v

    por_url: dict[str, set[str]] = defaultdict(set)
    for fila in filas:
        por_url[fila["fuente_url"]].add(fila["nombre_materia"].strip())
    estan: set[tuple[str, str]] = set()
    sin_abrir: set[str] = set()
    for url, nombres in por_url.items():
        # The slow reading (tables and OCR) is only for the names the PDF's own text does not have: the test is the same.
        for leer in (texto_escrito, texto_de):
            faltan = {n for n in nombres if (url, n) not in estan}
            if not faltan:
                break
            try:
                texto = v.plano(leer(descargar(url)))
            except Exception as error:  # an address that does not answer: its rows are not taken
                print(f"  sin documento: {url} ({str(error)[:80]})", file=sys.stderr)
                sin_abrir.add(url)
                continue
            estan |= {(url, n) for n in faltan if texto and v.dice(texto, n)}
    programa = lambda f: (f["pais"], f["codigo_institucion"], f["programa"], f["nivel"])  # noqa: E731
    a_medias = {programa(f) for f in filas if f["fuente_url"] in sin_abrir}
    buenas, malas = [], []
    for fila in filas:
        nombre = fila["nombre_materia"].strip()
        (buenas if programa(fila) not in a_medias and parece_materia(nombre) and ((fila["fuente_url"], nombre) in estan or nombre in aceptados) else malas).append(fila)
    return buenas, malas


def _csv(filas: list[list]) -> str:
    salida = io.StringIO()
    csv.writer(salida, lineterminator="\n").writerows(filas)
    return salida.getvalue()


# A programme for people who already hold a technical degree ("Plan Especial", "Plan Regular de Continuidad") does not take the plan
# of the regular career that the registry lists under the same name; nor does one closed to new students take the plan in force.
ES_EL_REGULAR = (
    "not (coalesce(p.observaciones, '') ~* 'plan (especial|regular de continuidad)|sin estudiantes nuevos' and exists (select 1 from paises_programas r "
    "where r.pais = p.pais and r.codigo_institucion = p.codigo_institucion and r.programa = p.programa and r.nivel = p.nivel "
    "and coalesce(r.observaciones, '') !~* 'plan (especial|regular de continuidad)|sin estudiantes nuevos'))")


def sql_de_carga(filas: list[dict]) -> str:
    datos = [[f["pais"], f["codigo_institucion"], f["programa"], f["nivel"], f["anio"], f["periodo"],
              f["nombre_materia"].strip(), f["fuente_url"]] for f in filas]
    return "\n".join([
        "begin;",
        "create temp table m_stg (pais text, codigo text, programa text, nivel text, anio text, periodo text, nombre text, "
        "fuente_url text) on commit drop;",
        "copy m_stg from stdin with (format csv);", _csv(datos) + "\\.",
        "create temp table sin_programa on commit drop as select distinct s.pais, s.codigo, s.programa, s.nivel from m_stg s "
        "where not exists (select 1 from paises_programas p where p.pais = s.pais and p.codigo_institucion = s.codigo "
        "and p.programa = s.programa and p.nivel = s.nivel);",
        "insert into paises_materias (programa_id, nombre_materia, anio, periodo, fuente_url) "
        "select p.id, s.nombre, nullif(s.anio, '')::integer, nullif(s.periodo, ''), s.fuente_url from m_stg s "
        "join paises_programas p on p.pais = s.pais and p.codigo_institucion = s.codigo and p.programa = s.programa "
        f"and p.nivel = s.nivel where {ES_EL_REGULAR} on conflict (programa_id, nombre_materia) do nothing;",
        "update paises_programas p set tiene_plan = true, updated_at = now() "
        "where not p.tiene_plan and exists (select 1 from paises_materias m where m.programa_id = p.id);",
        "select 'programas que no existen en la base: ' || count(*) from sin_programa;",
        "commit;"]) + "\n"


def sql_de_alcance(filas: list[dict]) -> str:
    """The plans of one modality or campus. `tiene_plan` stays as it is: the rest of the career may still lack its own."""
    datos = [[f["pais"], f["codigo_institucion"], f["programa"], f["nivel"], f["anio"], f["periodo"], f["nombre_materia"].strip(),
              f["fuente_url"], f.get("modalidad") or "", f.get("sede") or ""] for f in filas]
    return "\n".join([
        "begin;",
        "create temp table a_stg (pais text, codigo text, programa text, nivel text, anio text, periodo text, nombre text, "
        "fuente_url text, modalidad text, sede text) on commit drop;",
        "copy a_stg from stdin with (format csv);", _csv(datos) + "\\.",
        "insert into paises_materias_alcance (programa_id, modalidad, sede, nombre_materia, anio, periodo, fuente_url) "
        "select p.id, coalesce(s.modalidad, ''), coalesce(s.sede, ''), s.nombre, nullif(s.anio, '')::integer, "
        "nullif(s.periodo, ''), s.fuente_url from a_stg s "
        "join paises_programas p on p.pais = s.pais and p.codigo_institucion = s.codigo and p.programa = s.programa "
        f"and p.nivel = s.nivel where {ES_EL_REGULAR} on conflict (programa_id, modalidad, sede, nombre_materia) do nothing;",
        "select 'con modalidad o sede: ' || count(*) || ' materias, ' || count(distinct (programa_id, modalidad, sede)) "
        "|| ' planes' from paises_materias_alcance;",
        "commit;"]) + "\n"


def separar(filas: list[dict], malas: list[dict]) -> tuple[list[dict], list[dict]]:
    """The rows of the careers with every subject confirmed, and those of the careers with some that is not."""
    de = lambda f: (f["pais"], f["codigo_institucion"], f["programa"], f["nivel"])  # noqa: E731
    con_malas = {de(f) for f in malas}
    return [f for f in filas if de(f) not in con_malas], [f for f in filas if de(f) in con_malas]


def cargar(ruta: Path, aplicar: bool, aceptados: set[str], espera: Path | None = None) -> None:
    filas = leer_tsv(ruta)
    buenas, malas = verificar(filas, aceptados)
    programas = {(f["pais"], f["codigo_institucion"], f["programa"], f["nivel"]) for f in buenas}
    print(f"{len(filas)} materias leídas: {len(buenas)} confirmadas por su fuente, {len(malas)} no ({len(programas)} programas)")
    if malas:
        RECHAZADAS.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not RECHAZADAS.exists()
        with open(RECHAZADAS, "a", encoding="utf-8", newline="") as fh:
            escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
            if nuevo:
                escritor.writerow(COLUMNAS)
            escritor.writerows([[f[c] for c in COLUMNAS] for f in malas])
        for nombre, n in Counter(f["nombre_materia"] for f in malas).most_common(8):
            print(f"  no está en la fuente: {nombre}")
        print(f"  (guardadas en {RECHAZADAS.relative_to(RAIZ)})")
    if espera and malas:
        buenas, en_espera = separar(filas, malas)
        with open(espera, "w", encoding="utf-8", newline="") as fh:
            escritor = csv.DictWriter(fh, list(filas[0]), delimiter="\t", lineterminator="\n")
            escritor.writeheader()
            escritor.writerows(en_espera)
        print(f"  en espera, sin cargar: {len({f['programa'] for f in en_espera})} carreras; a cargar: {len({f['programa'] for f in buenas})}")
    if not buenas:
        return
    if not aplicar:
        print("prueba en seco: no se escribió nada (agregá --aplicar)")
        return
    de_alcance = [f for f in buenas if f.get("modalidad") or f.get("sede")]
    generales = [f for f in buenas if not (f.get("modalidad") or f.get("sede"))]
    if generales:
        print(_psql(sql_de_carga(generales), solo_lectura=False).strip().splitlines()[-1])
    if de_alcance:
        print(_psql(sql_de_alcance(de_alcance), solo_lectura=False).strip())
    print(_psql("select count(*) || ' materias, ' || count(distinct programa_id) || ' programas con plan' from paises_materias;").strip())


def cola(n: int = 25) -> None:
    sql = (
        "select p.pais, p.codigo_institucion, i.nombre, count(*) as sin_plan, count(distinct p.programa) as nombres, "
        "coalesce(max(i.fuente_url), '') from paises_programas p "
        "join paises_instituciones i on i.pais = p.pais and i.codigo = p.codigo_institucion "
        f"where not p.tiene_plan group by 1, 2, 3 order by 4 desc limit {int(n)};")
    print("pais\tcodigo\tinstitucion\tprogramas_sin_plan\tnombres_distintos\tfuente")
    print(_psql(sql).strip())


def programas(pais: str, codigo: str) -> None:
    seguro = lambda s: s.replace("'", "''")  # noqa: E731
    print("programa\tnivel\ttitulo\tduracion_anios\tfuente_url")
    print(_psql("select programa, nivel, coalesce(titulo, ''), coalesce(duracion_anios::text, ''), coalesce(fuente_url, '') "
                f"from paises_programas where pais = '{seguro(pais)}' and codigo_institucion = '{seguro(codigo)}' "
                "and not tiene_plan order by nivel, programa;").strip())


def main(argv: list[str]) -> None:
    if len(argv) >= 1 and argv[0] == "cola":
        cola(int(argv[1]) if len(argv) > 1 else 25)
    elif len(argv) == 3 and argv[0] == "programas":
        programas(argv[1], argv[2])
    elif len(argv) >= 2 and argv[0] == "cargar":
        aceptados: set[str] = set()
        if "--aceptados" in argv:
            aceptados = {l.strip() for l in Path(argv[argv.index("--aceptados") + 1]).read_text().splitlines() if l.strip()}
        espera = Path(argv[argv.index("--espera") + 1]) if "--espera" in argv else None
        cargar(Path(argv[1]), "--aplicar" in argv, aceptados, espera)
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
