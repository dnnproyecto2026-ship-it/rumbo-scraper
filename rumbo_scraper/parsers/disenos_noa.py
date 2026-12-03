"""Readers of provincial curricular designs (Catamarca, Santiago del Estero, Tucumán, Neuquén, Chaco, Santa Fe, Salta)."""
from __future__ import annotations

import re
import unicodedata

import pdfplumber


def _k(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", (texto or "").lower()) if unicodedata.category(c) != "Mn")


def _celda(texto: str | None) -> str:
    texto = re.sub(r"(?<=[a-záéíóúñ])-\n(?=[a-záéíóúñ])", "", texto or "")
    return " ".join(texto.split()).strip(" *.")


_ORDINAL = {"primer": 1, "primero": 1, "1": 1, "segundo": 2, "2": 2, "tercer": 3, "tercero": 3, "3": 3,
            "cuarto": 4, "4": 4, "quinto": 5, "5": 5}
_TITULO_ANIO = re.compile(r"^\s*curso\s*:?\s*(primer|segundo|tercer|cuarto|quinto)o?\s+ano\b")
_FORMATO = re.compile(r"asignatura|materia|taller|seminario|practica|residencia|modulo|laboratorio|ateneo|trabajo de campo")


def plan_catamarca_por_curso(ruta: str) -> list[tuple[str, int]]:
    """Catamarca's designs (2014-2018): after the structure by field, one table per year headed
    "CURSO: PRIMER AÑO", each row a unit, its "Modalidad de dictado" and its "Régimen de cursado"."""
    materias: list[tuple[str, int]] = []
    anio, vistos = 0, []

    def titulo(texto: str) -> None:
        nonlocal anio
        cabeza = _TITULO_ANIO.match(_k(texto))
        if cabeza and (not vistos or vistos[-1] != _ORDINAL[cabeza[1]]):
            anio = _ORDINAL[cabeza[1]]
            vistos.append(anio)

    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            if not anio and "CURSO" not in (pagina.extract_text() or ""):
                continue
            tablas = pagina.find_tables()
            antes, en_cuarto = len(materias), bool(vistos) and vistos[-1] == 4
            hechos = [(linea["top"], 0, linea["text"]) for linea in pagina.extract_text_lines()
                      if not any(t.bbox[1] - 1 <= linea["top"] <= t.bbox[3] for t in tablas)]
            hechos += [(t.bbox[1], 1, t) for t in tablas]
            for _, tipo, cosa in sorted(hechos, key=lambda h: (h[0], h[1])):
                if tipo == 0:
                    if vistos and vistos[-1] == 4 and re.match(r"\s*(unidades curriculares\s*$|formato:)", _k(cosa)):
                        return materias if vistos == [1, 2, 3, 4] else []
                    titulo(cosa)
                    continue
                for fila in cosa.extract():
                    celdas = [c for c in (_celda(c) for c in fila) if c]
                    if celdas:
                        titulo(celdas[0])
                    if not anio or len(celdas) < 3 \
                            or _k(celdas[0]).startswith(("unidad curricular", "total", "curso", "campo")):
                        continue
                    resto = [_k(c) for c in celdas[1:]]
                    if not any(_FORMATO.search(c) for c in resto) or not any(re.search(r"anual|cuatr", c) for c in resto):
                        continue
                    if re.fullmatch(r"[1-4].?", celdas[1]):
                        continue
                    materias.append((celdas[0], anio))
            if en_cuarto and len(materias) == antes:
                break
    # The four years, each headed once and in order.
    return materias if vistos == [1, 2, 3, 4] else []


plan_catamarca_por_curso.ruta = True


_CURSO = re.compile(r"([1-4])\s*(?:[º°]|ro|do|er|to)?\.?")


def plan_catamarca_por_campo(ruta: str) -> list[tuple[str, int]]:
    """Catamarca's designs (2014-2018): the structure by field of training, one table per field with a "Curso"
    column. (Read instead of the per-year tables that follow, which in Química run years three and four together.)"""
    materias: list[list] = []
    with pdfplumber.open(ruta) as pdf:
        empezo = False
        for pagina in pdf.pages:
            texto = _k(pagina.extract_text() or "")
            if not empezo and not ("unidad curricular" in texto and re.search(r"campo de (la )?formacion", texto)):
                continue
            fin = False
            for tabla in pagina.extract_tables():
                primera = True
                for fila in tabla:
                    celdas = [_celda(c) for c in fila]
                    llenas = [c for c in celdas if c]
                    if not llenas:
                        continue
                    if _TITULO_ANIO.match(_k(llenas[0])):
                        fin = True
                        break
                    resto = [_k(c) for c in llenas[1:]]
                    if len(llenas) >= 3 and _CURSO.fullmatch(llenas[0]) and len(llenas[1]) > 3 \
                            and any(_FORMATO.search(c) for c in resto[1:]):
                        materias.append([llenas[1], int(llenas[0][0])])
                        empezo = True
                    elif len(llenas) >= 3 and _CURSO.fullmatch(llenas[1]) and celdas[0] == llenas[0] \
                            and any(_FORMATO.search(c) for c in resto[1:]):
                        materias.append([llenas[0], int(llenas[1][0])])
                        empezo = True
                    elif primera and empezo and len(llenas) == 1 and celdas[0] and len(celdas) >= 6 \
                            and materias and not _k(celdas[0]).startswith(("unidad", "campo", "carga")):
                        # A name cut by the page's end.
                        materias[-1][0] += " " + celdas[0]
                    primera = False
                if fin:
                    break
            if fin or (empezo and re.search(r"(?m)^\s*curso:? *(primer|1)", texto)):
                break
    return [(n, a) for n, a in sorted(materias, key=lambda m: m[1])]


plan_catamarca_por_campo.ruta = True


_ENCABEZADO_ANIO = (
    re.compile(r"^\W*(?:curso\s*:?\s*)?(primer|segundo|tercer|cuarto|quinto)o?\s+ano\b(?!\s+de\b)(?:\s*[(\-–:].*)?\W*$"),
    re.compile(r"^\W*ano\s*:\s*(primer|segundo|tercer|cuarto|quinto)o?\W*$"),
)
_COMPACTO = re.compile(
    r"(asignatura|materia|taller|seminario?|modulo|laboratorio|ateneo|trabajodecampo|practica|residencia)"
    r"([/-]?(taller|seminario|materia))?(docente|profesional|pedagogica)?[./-]*")
_RELLENO = re.compile(r"[./ ]*(?:[12] ?[°º]?|cuat\.?|[12] ?[°º]? ?cuat\.?|anual|[\d.,]+(?: [\d.,]+)*)?[./ ]*")


def _es_formato(celda: str) -> bool:
    # (A narrow column breaks the word anywhere: "Residenci/a Docente".)
    return bool(_COMPACTO.fullmatch(_k(celda).replace(" ", "").replace("\u2013", "-").replace("tallerdeaccion-reflexion", "taller")))


def _anio_de(texto: str) -> int | None:
    plano = " ".join(_k(texto).split())
    for patron in _ENCABEZADO_ANIO:
        m = patron.match(plano)
        if m:
            return _ORDINAL[m[1]]
    return None


def _sin_parentesis_suelto(nombre: str) -> str:
    return nombre[:-1].strip() if nombre.endswith(")") and "(" not in nombre else nombre


def plan_tablas_por_anio_y_formato(ruta: str) -> list[tuple[str, int]]:
    """A table per year, headed "Primer Año" (or "Año: Primero"), each row a unit followed by its format
    (Asignatura, Materia, Taller...). The name is the cell right before the format's."""
    materias: list[tuple[str, int]] = []
    vistos: list[int] = []

    def titulo(texto: str) -> bool:
        n = _anio_de(texto)
        if n is None:
            return False
        if n == 1 and vistos != [1]:
            if sorted(vistos) == [1, 2, 3, 4] and len(materias) >= 20:
                return True
            vistos.clear()
            materias.clear()
            vistos.append(1)
        elif vistos and n == vistos[-1] + 1:
            vistos.append(n)
        return True

    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            # (The fields' names run up the margin of Tucumán's tables.)
            pagina = pagina.filter(lambda o: o.get("object_type") != "char"
                                   or (o.get("upright", True) and abs(o["matrix"][1]) < 0.1))
            if not vistos and not any(_anio_de(l) == 1 for l in (pagina.extract_text() or "").split("\n")):
                continue
            tablas = pagina.find_tables()
            antes, en_cuarto = len(materias), bool(vistos) and vistos[-1] == 4
            hechos = [(linea["top"], 0, linea["text"]) for linea in pagina.extract_text_lines()
                      if not any(t.bbox[1] - 1 <= linea["top"] <= t.bbox[3] for t in tablas)]
            hechos += [(t.bbox[1], 1, t) for t in tablas]
            for _, tipo, cosa in sorted(hechos, key=lambda h: (h[0], h[1])):
                if tipo == 0:
                    titulo(cosa)
                    continue
                suelto: list[str] | None = None  # the name of a row with a format and none, in the rows below
                huerfano: str | None = None  # a name above the row with its format
                abierta = None  # the column of the last unit's name, while the rows below may go on with it
                for fila in cosa.extract():
                    llenas = [(j, c) for j, c in enumerate(_celda(c) for c in fila) if c]
                    celdas = [c for _, c in llenas]
                    if suelto is not None:
                        formato = any(_es_formato(c) for c in celdas)
                        if celdas and not formato and not _k(celdas[0]).startswith("total"):
                            suelto.append(celdas[0])
                            continue
                        nombre = " ".join(suelto).strip(" *.")
                        if nombre:
                            materias.append((nombre, vistos[-1]))
                        suelto = None
                    if huerfano and celdas and _es_formato(celdas[0]) and len(celdas) > 1:
                        materias.append((huerfano, vistos[-1]))
                        huerfano, abierta = None, None
                        continue
                    if celdas and vistos and _es_formato(celdas[0]) and len(celdas) > 2 \
                            and re.match(r"[\d.,]+$|[12] ?[°º]? ?cuat|anual", _k(celdas[1])):
                        suelto, abierta = [], None
                        continue
                    if not celdas or titulo(celdas[0]) or not vistos:
                        abierta = None
                        continue
                    if len(vistos) == 4 and _k(celdas[0]).strip(" :") == "total" and len(materias) >= 20:
                        return [(_sin_parentesis_suelto(n), a) for n, a in materias]
                    texto = [k for k, c in enumerate(celdas) if not _RELLENO.fullmatch(_k(c))]
                    if len(texto) == 1 and not any(_es_formato(c) for c in celdas):
                        llenas, celdas = [llenas[texto[0]]], [celdas[texto[0]]]
                    if not texto and not any(_es_formato(c) for c in celdas):
                        continue
                    if len(celdas) == 1:
                        huerfano = None
                        if abierta is None and len(llenas) == 1 and not re.match(r"(total|\*|campo|unidad|cuat|1)", _k(celdas[0])):
                            huerfano = celdas[0].strip(" *.")
                        if abierta is not None and abs(llenas[0][0] - abierta) <= 2 and len(celdas[0]) < 45 \
                                and not re.match(r"total\b|\*", _k(celdas[0])):
                            if not _k(materias[-1][0]).endswith(_k(celdas[0])):
                                materias[-1] = (materias[-1][0] + " " + celdas[0], materias[-1][1])
                        else:
                            abierta = None
                        continue
                    abierta, huerfano = None, None
                    for i in range(1, len(celdas)):
                        if _es_formato(celdas[i]):
                            nombre = celdas[i - 1].strip(" *.")
                            if i > 1 and re.fullmatch(r"[a-záéíóú]{1,2}", celdas[i - 1]):
                                # (A last letter a rule parts from its word.)
                                nombre = (celdas[i - 2] + celdas[i - 1]).strip(" *.")
                            if len(nombre) > 2 and not re.match(r"(unidad|unidades|total|tipo|formato|campo)\b", _k(nombre)):
                                materias.append((nombre, vistos[-1]))
                                abierta = llenas[i - 1][0]
                            break
            if len(vistos) == 4 and en_cuarto and len(materias) == antes:
                break
    return [(_sin_parentesis_suelto(n), a) for n, a in materias] if vistos == [1, 2, 3, 4] else []


plan_tablas_por_anio_y_formato.ruta = True


def plan_salta_tablas(ruta: str) -> list[tuple[str, int]]:
    """Salta's designs: "Estructura curricular", a table per year whose rows carry a code "year.number"
    (the numbers running through the whole plan), the type of unit and its name. Read only when no
    number of the run is missing and all its years are there."""
    filas: dict[int, tuple[int, str]] = {}
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            if filas and filas[max(filas)][0] >= 4 and not re.search(r"(?m)^\s*4[. ]\d\d\s", pagina.extract_text() or ""):
                break
            if not re.search(r"(?m)^\s*[1-5][. ]\d\d\b", pagina.extract_text() or ""):
                continue
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [c for c in (_celda(c) for c in fila) if c]
                    if len(celdas) < 3:
                        continue
                    codigo = re.fullmatch(r"([1-5])[. ](\d\d)", celdas[0])
                    if not codigo or not re.match(r"(materia|taller|semin|trabajo|practica|residencia|modulo|ateneo)", _k(celdas[1])):
                        continue
                    nombre = re.sub(r"(\s*\(\*+\))+|\*+", "", celdas[2]).strip()
                    numero = int(codigo[2])
                    if numero not in filas and (numero == 1 if not filas else numero > max(filas)):
                        filas[numero] = (int(codigo[1]), nombre)
    if not filas or sorted(filas) != list(range(1, len(filas) + 1)):
        return []
    materias = [(filas[n][1], filas[n][0]) for n in sorted(filas)]
    return materias if sorted({a for _, a in materias}) == [1, 2, 3, 4] else []


plan_salta_tablas.ruta = True


def plan_salta_estructura(texto: str) -> list[tuple[str, int]]:
    """Salta's "Estructura curricular" of Res. 798/14 (Historia) as text: under each year's heading a row per
    unit, "number  type  name  hours"; the type of a "Práctica / Docente" runs over two lines around its row.
    Read only when the numbers run whole through the four years."""
    filas: dict[int, tuple[int, str]] = {}
    anio = 0
    for linea in texto.replace("\f", "\n").splitlines():
        titulo = re.fullmatch(r"\s*(PRIMER|SEGUNDO|TERCER|CUARTO) AÑO\s*", linea)
        if titulo:
            anio = _ORDINAL[titulo[1].lower()]
            continue
        fila = re.match(r"^(\d{1,2})\s+(?:(?:Materia|Taller|Seminario|Residencia)\s+)?(\S.*?)(?:\s{3,}\d{1,2})+\s*$", linea)
        if anio and fila and int(fila[1]) == len(filas) + 1:
            filas[int(fila[1])] = (anio, fila[2].strip(" *."))
    materias = [(filas[n][1], filas[n][0]) for n in sorted(filas)]
    return materias if len(materias) >= 28 and sorted({a for _, a in materias}) == [1, 2, 3, 4] else []


def _tramos(imagen, largo):
    """The dark horizontal runs of at least ``largo`` pixels of a grey image: (x0, x1, y)."""
    ancho, alto = imagen.size
    datos = imagen.point(lambda v: 1 if v < 175 else 0).tobytes()
    patron = re.compile(b"\x01{%d,}" % largo)
    return [(m.start(), m.end(), y) for y in range(alto) for m in patron.finditer(datos[y * ancho:(y + 1) * ancho])]


def _derecha(imagen):
    """The page turned so that its rules run level (a scan comes slightly tilted)."""
    chica = imagen.resize((imagen.width // 2, imagen.height // 2))
    mejor = max((a / 10 for a in range(-15, 16)),
                key=lambda a: (sum((x1 - x0) for x0, x1, _ in _tramos(chica.rotate(a, fillcolor=255), 200)), -abs(a)))
    return imagen.rotate(mejor, fillcolor=255) if mejor else imagen


def _tesseract(imagen, carpeta, psm, *extra):
    import subprocess

    ruta = f"{carpeta}/recorte.png"
    imagen.save(ruta)
    return subprocess.run(["tesseract", ruta, "-", "-l", "spa", "--psm", str(psm), *extra], capture_output=True,
                          text=True, timeout=300).stdout


def _cubre(tramos, y, x0, x1):
    """Whether the rules around height ``y`` cover the column from ``x0`` to ``x1``."""
    cubierto = set()
    for a, b, t in tramos:
        if abs(t - y) <= 3:
            cubierto.update(range(max(a, x0), min(b, x1)))
    return len(cubierto) >= 0.72 * (x1 - x0)


_PARECE_ROMANO = re.compile(r"(?:[Il1|!]|TI|IU|UI|Jl|JI|Y){1,3}")


def _palos(imagen, caja) -> int:
    """How many upright strokes a word's box holds: a Roman numeral of ones, counted on the picture, where the
    OCR drops or merges them ("III" read as "II", "TI" or "Jl")."""
    x0, y0, x1, y1 = caja
    recorte = imagen.crop((x0, y0, x1, y1)).point(lambda v: 1 if v < 140 else 0)
    ancho, alto = recorte.size
    puntos = recorte.tobytes()
    llenas = [sum(puntos[x::ancho]) >= 0.7 * alto for x in range(ancho)]
    return sum(1 for x in range(ancho) if llenas[x] and (x == 0 or not llenas[x - 1]))


def _lectura(imagen, carpeta, escala: float, psm: int) -> str:
    from PIL import Image

    vista = imagen if escala == 1 else imagen.resize((int(imagen.width * escala), int(imagen.height * escala)),
                                                     Image.Resampling.LANCZOS)
    palabras = []
    for fila in _tesseract(vista, carpeta, psm, "tsv").splitlines()[1:]:
        c = fila.split("\t")
        if len(c) != 12 or not c[11].strip():
            continue
        palabra = c[11].strip().strip('"“”')
        # (Marks the reading itself doubts, short ones, are the rules' and the stamp's.)
        if not palabra or (float(c[10]) < 40 and len(palabra) < 3 and not _PARECE_ROMANO.fullmatch(palabra)
                           and _k(palabra) not in ("a", "y", "e", "o", "la", "de", "el", "en")):
            continue
        dos_puntos = ":" if palabra.endswith(":") else ""
        palabra = palabra[:-1] if dos_puntos else palabra
        cuerpo = palabra.strip("|!")
        if palabras and cuerpo and _PARECE_ROMANO.fullmatch(cuerpo):
            x, y, w, h = (int(v) for v in c[6:10])
            palos = _palos(vista, (x, y, x + w, y + h))
            # (A stray mark of the rule beside it is not a stroke of the numeral.)
            if palabra != cuerpo:
                palos -= len(palabra) - len(cuerpo)
            palabra = "I" * palos if 1 <= palos <= 3 else "?"
        elif palabra in ("|", "!", "/", "]", "-", "\"", "'", ",", ".", "y", "_"):
            if palabra != "y":
                continue
        palabras.append(palabra + dos_puntos)
    nombre = " ".join(palabras)
    nombre = re.sub(r"^[^\wÁÉÍÓÚÑ(]+|[^\wÁÉÍÓÚÑ)?]+$", "", nombre)
    nombre = re.sub(r"\bS (?=la )|\ba (?=a[a-z])", "", nombre)
    nombre = re.sub(r"\b(la)\.+(?= [a-z])", r"\1", nombre)
    nombre = nombre.replace(" ) del ", " del ").replace(" y o ", " y ")
    nombre = re.sub(r"(?<=[a-z])\.(?=[a-z])", " ", nombre)
    nombre = re.sub(r":(?=\w)", ": ", " ".join(nombre.split()))
    # A closing bracket with none open is a mark of the rule.
    sueltos, abiertos = [], 0
    for letra in nombre:
        abiertos += (letra == "(") - (letra == ")")
        if abiertos < 0:
            abiertos = 0
            continue
        sueltos.append(letra)
    nombre = " ".join("".join(sueltos).split())
    return re.sub(r"\s+(?:y|e|o|a)$", "", nombre)


def _leer_celda(imagen, carpeta) -> str:
    """A cell read five ways; the reading most of them give."""
    lecturas = [_lectura(imagen, carpeta, e, p) for e, p in ((1, 6), (0.67, 6), (1, 4), (0.5, 6), (0.8, 6))]
    return max(lecturas, key=lambda n: (lecturas.count(n), "?" not in n))


def plan_santiago_cuadros_ocr(ruta: str) -> list[tuple[str, int]]:
    """Santiago del Estero's resolutions of 2013 (Res. 1262 to 1265), scanned annexes of two pages: a ruled table
    per year, "PRIMER AÑO (... horas cátedra)", each unit in a cell of the column "Unidades curriculares". Each cell
    is read by OCR on its own; the unnamed slots of "Definición institucional" are not units."""
    import subprocess
    import tempfile
    from pathlib import Path

    from PIL import Image, ImageDraw

    materias: list[tuple[str, int]] = []
    anios: list[int] = []
    with tempfile.TemporaryDirectory() as carpeta:
        subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", "-l", "4", ruta, f"{carpeta}/p"], check=True,
                       capture_output=True)
        for png in sorted(Path(carpeta).glob("p-*.png")):
            imagen = _derecha(Image.open(png).convert("L"))
            horizontales = _tramos(imagen, 60)
            verticales = [(a, b, x) for a, b, x in _tramos(imagen.transpose(Image.Transpose.TRANSPOSE), 60)]
            limpia = imagen.copy()
            dibujo = ImageDraw.Draw(limpia)
            for a, b, y in horizontales:
                if b - a >= 120:
                    dibujo.line([(a, y), (b, y)], fill=255, width=3)
            for a, b, x in verticales:
                if b - a >= 90:
                    dibujo.line([(x, a), (x, b)], fill=255, width=3)
            filas = _tesseract(imagen, carpeta, 3, "tsv").splitlines()[1:]
            palabras = []
            for fila in filas:
                c = fila.split("\t")
                if len(c) == 12 and c[11].strip():
                    palabras.append((int(c[7]), int(c[6]), int(c[6]) + int(c[8]), int(c[9]), c[11]))
            titulos = []
            for top, x0, x1, alto, texto in palabras:
                m = re.fullmatch(r"(primer|segundo|tercer|cuarto)o?", _k(texto).strip(" .|"))
                if m and any(abs(t - top) < 25 and 0 < a - x0 < 450 and _k(p).startswith(("ano", "afo"))
                             for t, a, _, _, p in palabras):
                    titulos.append((top, _ORDINAL[m[1]], x0))
            titulos.sort()
            for i, (arriba, anio, _) in enumerate(titulos):
                abajo = titulos[i + 1][0] if i + 1 < len(titulos) else imagen.height
                cabezas = [(t, a, b) for t, a, b, _, p in palabras
                           if arriba < t < arriba + 350 and _k(p).startswith(("unidades", "curriculares"))]
                if not cabezas:
                    return []
                izquierda, derecha = min(a for _, a, _ in cabezas), max(b for _, _, b in cabezas)
                alto_cabeza = min(t for t, _, _ in cabezas)
                # The column's rules: those running down the table by the heading's words.
                # (A rule slightly tilted spreads over a few columns of pixels: those are gathered.)
                grupos: list[list[int]] = []
                for x, a, b in sorted((x, a, b) for a, b, x in verticales if min(b, abajo) - max(a, alto_cabeza) > 0):
                    if not grupos or x - grupos[-1][1] > 3:
                        grupos.append([x, x, 0])
                    grupos[-1][1] = x
                    grupos[-1][2] = max(grupos[-1][2], min(b, abajo) - max(a, alto_cabeza))
                rayas = [(a, b) for a, b, n in grupos if n > 280]
                centro = (izquierda + derecha) / 2
                antes = [a for a, b in rayas if b < centro - 100]
                despues = [b for a, b in rayas if a > centro + 100]
                if not antes or not despues:
                    return []
                x0, x1 = max(antes), min(despues)
                cortes = []
                for y in sorted({t for _, _, t in horizontales if alto_cabeza < t < abajo}):
                    if _cubre(horizontales, y, x0 + 8, x1 - 8):
                        if cortes and y - cortes[-1][1] <= 6:
                            cortes[-1][1] = y
                        else:
                            cortes.append([y, y])
                leidas = 0
                for (_, a), (b, _) in zip(cortes, cortes[1:]):
                    if b - a < 25 or b - a > 460:
                        continue
                    recorte = limpia.crop((x0 - 2, a + 2, x1 + 2, b - 1))
                    recorte = recorte.resize((recorte.width * 3, recorte.height * 3), Image.Resampling.BICUBIC)
                    margen = Image.new("L", (recorte.width + 60, recorte.height + 60), 255)
                    margen.paste(recorte, (30, 30))
                    nombre = _leer_celda(margen, carpeta)
                    nombre = re.sub(r"(?<=\w) :", ":", nombre)
                    if len(re.sub(r"[^a-z]", "", _k(nombre))) < 6 \
                            or re.search(r"unidades|curriculares|\bano\b|catedra|reloj", _k(nombre)) \
                            or not re.search(r"[a-záéíóúñ]{3}", nombre):
                        continue
                    if nombre.startswith("(") and leidas:
                        materias[-1] = (materias[-1][0] + " " + nombre, anio)
                        continue
                    materias.append((nombre, anio))
                    leidas += 1
                if leidas < 4:
                    return []
                anios.append(anio)
    return materias if anios == [1, 2, 3, 4] else []


plan_santiago_cuadros_ocr.ruta = True
plan_santiago_cuadros_ocr.lento = True


def plan_santa_fe_horas(ruta: str) -> list[tuple[str, int]]:
    """Santa Fe's "Plan de estudios" of an institute: a table per year headed "PRIMER AÑO", each row an
    "Asignatura" and its weekly and yearly hours; the year's rows end in its "TOTAL DE HORAS"."""
    materias: list[tuple[str, int]] = []
    anio, cerrados = 0, []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [c for c in (_celda(c) for c in fila) if c]
                    if not celdas:
                        continue
                    if _anio_de(celdas[0]):
                        anio = _anio_de(celdas[0])
                    elif _k(celdas[0]).startswith("total de horas"):
                        if anio and "plan" not in _k(celdas[0]):
                            cerrados.append(anio)
                        anio = 0
                    elif anio and len(celdas) >= 3 and all(re.fullmatch(r"\d+", c) for c in celdas[1:]):
                        nombre = re.sub(r"\s*\([12]\s*[º°]\s*[Cc]uatrimestre\)", "", celdas[0]).strip()
                        materias.append((nombre.removeprefix("Trayecto de Práctica: "), anio))
    return materias if cerrados == [1, 2, 3, 4] else []


plan_santa_fe_horas.ruta = True


def plan_tucuman_numerado(ruta: str) -> list[tuple[str, int]]:
    """Tucumán's Profesorado de Inglés (Res. 1424/5): a table per year headed "N°  1° año", its units numbered
    from 1 and closed by "TOTAL 1° AÑO". A year is whole when its numbers run without a gap."""
    materias: list[tuple[str, int]] = []
    cerrados: list[int] = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            if not re.search(r"(?i)total\s+[1-4]\s*°\s*año", pagina.extract_text() or ""):
                continue
            pagina = pagina.filter(lambda o: o.get("object_type") != "char"
                                   or (o.get("upright", True) and abs(o["matrix"][1]) < 0.1))
            for tabla in pagina.extract_tables():
                anio, filas, abierta = 0, [], False
                for fila in tabla:
                    celdas = [c for c in (_celda(c) for c in fila) if c]
                    if not celdas:
                        continue
                    cabeza = len(celdas) > 1 and re.fullmatch(r"([1-4]) ?° ?año", celdas[1].lower())
                    if celdas[0].startswith("N") and cabeza:
                        anio = int(cabeza[1])
                    elif celdas[0].upper().startswith("TOTAL"):
                        if anio and filas and anio not in cerrados:
                            cerrados.append(anio)
                            materias += [(n, anio) for n in filas]
                        anio = 0
                    elif anio and len(celdas) > 2 and celdas[0] == str(len(filas) + 1) and _es_formato(celdas[2]):
                        filas.append(celdas[1].strip(" *."))
                        abierta = True
                    elif anio and abierta:
                        texto = [c for c in celdas if not _RELLENO.fullmatch(_k(c))]
                        if len(texto) == 1:
                            filas[-1] = f"{filas[-1]} {texto[0]}"
                        elif texto:
                            abierta = False
    materias = [(re.sub(r"\b(II|III|IV)(?=en\b)", r"\1 ", re.sub(r"- (?=[A-ZÁÉÍÓÚ])", "-", n)), a) for n, a in materias]
    return materias if cerrados == [1, 2, 3, 4] else []


plan_tucuman_numerado.ruta = True
