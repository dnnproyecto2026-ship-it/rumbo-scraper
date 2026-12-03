"""Lectores de diseños curriculares de la Provincia de Buenos Aires (propuestos para planes_sitios.py)."""
import re
import unicodedata
from collections import Counter

_ANIO = re.compile(r"^(?:(P?RIMER|SEGUNDO|TERCERO?|CUARTO)A[ÑN]O|([1-4])(?:°|º|ER|DO|RO)A[ÑN]O):?$")
_PALABRA_ANIO = {"PRIMER": 1, "RIMER": 1, "SEGUNDO": 2, "TERCER": 3, "TERCERO": 3, "CUARTO": 4}


def _lineas(palabras):
    filas = []
    for p in sorted(palabras, key=lambda p: (p["top"], p["x0"])):
        if filas and abs(p["top"] - filas[-1][0]["top"]) < 3:
            filas[-1].append(p)
        else:
            filas.append([p])
    return [sorted(f, key=lambda p: p["x0"]) for f in filas]


def _horas_de_la_linea(fila):
    """Las cargas "96 hs." de una línea: (x0, x1, top, horas)."""
    if len(fila) >= 4 and all(re.match(r"^\d{2,3}$", p["text"]) for p in fila):
        # Un cuadro que escribe las cargas sin "hs": la línea es toda de números.
        return [(p["x0"], p["x1"], p["top"], int(p["text"])) for p in fila]
    res = []
    for i, p in enumerate(fila):
        m = re.match(r"(?i)^(\d{2,4})(hs?\.?|horas)?$", p["text"])
        if not m:
            continue
        if m.group(2):
            res.append((p["x0"], p["x1"], p["top"], int(m.group(1))))
        elif i + 1 < len(fila) and re.match(r"(?i)^(hs?\.?|horas)\.?$", fila[i + 1]["text"]):
            res.append((p["x0"], fila[i + 1]["x1"], p["top"], int(m.group(1))))
    sueltas = [(p["x0"], p["x1"], p["top"], int(p["text"])) for p in fila if re.match(r"^\d{2,3}$", p["text"])
               and not any(x0 <= p["x0"] <= x1 for x0, x1, _, _ in res)]
    # En una línea de cargas ("64 hs 64 hs 64 hs 64 96 64") las que perdieron su "hs" también lo son.
    if len(res) >= 3 and all(re.match(r"(?i)^(\d+(hs?\.?|horas)?|hs?\.?|horas\.?)$", p["text"]) for p in fila):
        res = sorted(res + sueltas)
    return res


def _unir(palabras):
    texto = " ".join(" ".join(p["text"] for p in f) for f in _lineas(palabras))
    texto = re.sub(r"(?<=[a-záéíóúñ])- (?=[a-záéíóúñ])", "- ", texto)
    return re.sub(r"\s*\*+", "", texto).strip(" .;")


def _negro(color):
    valores = color if isinstance(color, (list, tuple)) else (color,)
    return all(v == 0 for v in valores) if color is not None else False


def _bordes(pagina):
    """Los bordes dibujados de los cuadros: las rayas negras finas. Un sombreado por renglón no es un borde. Una página
    sin rayas negras usa los bordes que pdfplumber le encuentra."""
    finas = [r for r in pagina.rects if min(r["height"], r["width"]) <= 1.3 and _negro(r.get("non_stroking_color"))]
    bordes = [dict(r, orientation="h" if r["height"] <= 1.3 else "v") for r in finas]
    return bordes if len(bordes) >= 8 else pagina.edges


_NEXOS = {"de", "del", "y", "e", "en", "a", "la", "las", "los", "el", "para", "con", "al", "o", "ó", "u", "por", "su", "un"}


def _edi(nombre):
    """El Espacio de Definición Institucional escrito a lo largo de una columna angosta sale letra por letra."""
    if nombre and re.sub(r"[\s\d]", "", nombre).upper().startswith("ESPACIODEDEFINICIÓNINSTITUCIONAL"):
        return "Espacio de Definición Institucional"
    return nombre


def _palabras_enteras(nombre, vocabulario):
    """La celda parte palabras largas sin guion ("Diversidad es"): se unen si el documento escribe la palabra entera."""
    def junta(m):
        entera = m.group(1) + m.group(2)
        return entera if entera.lower() in vocabulario else f"{m.group(1)}-{m.group(2)}"

    nombre = re.sub(r"([^\W\d_]+)- ([a-záéíóúñ]+)", junta, nombre)
    partes = nombre.split()
    i = 1
    while i < len(partes):
        a, b = partes[i - 1], partes[i]
        suelta = b not in _NEXOS or vocabulario[a.lower()] <= 2
        if b.islower() and b.isalpha() and suelta and a.isalpha() and len(a) > 3 and (a + b).lower() in vocabulario:
            partes[i - 1:i + 1] = [a + b]
        else:
            i += 1
    return " ".join(partes)


_PRACTICA_APARTE = re.compile(r"(?i)campo de (?:la )?formaci[oó]n de la pr[aá]ctica profesionalizante\s*:\s*"
                              r"(pr[aá]ctica[^:]+?)\s*:\s*(\d{2,3})\s*(?:hs|horas)")


def _totales(filas):
    """Los totales que un renglón declara con letras ("Total de Horas 576", "TOTAL 608 HORAS RELOJ")."""
    return [int(m.group(1)) for f in filas
            for m in [re.search(r"(?i)total\s*(?:de\s*)?(?:horas)?\s*:?\s*(\d{3,4})\b", " ".join(p["text"] for p in f))]
            if m]


def _celda(palabras, bordes, x0, x1, top):
    """El texto de la celda que está encima de la carga horaria: entre las reglas verticales que la encierran y hasta
    la primera regla horizontal que deja texto debajo."""
    cx, cy = (x0 + x1) / 2, top + 3
    verticales = [e["x0"] for e in bordes if e["orientation"] == "v" and e["top"] - 1 <= cy <= e["bottom"] + 1]
    izq = max((x for x in verticales if x < x0 + 1), default=None)
    der = min((x for x in verticales if x > x1 - 1), default=None)
    if izq is None or der is None:
        return None
    reglas = sorted({round(e["top"], 1) for e in bordes if e["orientation"] == "h"
                     and e["x0"] - 1 <= cx <= e["x1"] + 1 and e["top"] < top}, reverse=True)
    for regla in reglas:
        dentro = [p for p in palabras if izq - 1 < (p["x0"] + p["x1"]) / 2 < der + 1 and regla - 2 < p["top"] < top - 3]
        if dentro and not re.match(r"(?i)^\d+\s*(horas( reloj)?|hs\.?)$", _unir(dentro)):
            return _unir(dentro)
    return None


def plan_pba_celdas_sobre_horas(ruta):
    """La "Estructura curricular" con un cuadro por año ("PRIMER AÑO" encima), una celda por unidad y su carga horaria
    debajo. Se toma sólo si en cada año las cargas de las unidades suman el total que el cuadro declara y los años van
    1, 2, 3 sin saltos."""
    import pdfplumber

    with pdfplumber.open(ruta) as pdf:
        vocabulario = Counter(p.lower() for pagina in pdf.pages
                              for p in re.findall(r"[^\W\d_]+", pagina.extract_text(x_tolerance=1.5) or ""))
        paginas = [(pagina.extract_words(x_tolerance=1.5, keep_blank_chars=False), _bordes(pagina), pagina.height)
                   for pagina in pdf.pages]
    return unidades_sobre_horas(paginas, vocabulario)


def unidades_sobre_horas(paginas, vocabulario):
    """El plan de los cuadros de unas páginas, cada una como (palabras, bordes, alto)."""
    materias, vistos, rotulados = [], [], set()
    for pos, (palabras, bordes, alto) in enumerate(paginas):
        filas = _lineas(palabras)
        titulos = []
        for f in filas:
            junto = "".join(p["text"] for p in f).upper()
            m = _ANIO.match(re.split(r"[-–—]|TECNICATURA", junto)[0])
            if m:
                titulos.append((f[0]["top"], _PALABRA_ANIO.get(m.group(1)) or int(m.group(2))))
        rotulados.update(n for _, n in titulos)
        if not titulos:
            continue
        for k, (arriba, numero) in enumerate(titulos):
            if numero != len(vistos) + 1:
                continue
            abajo = titulos[k + 1][0] if k + 1 < len(titulos) else alto
            tramo = [f for f in filas if arriba + 3 < f[0]["top"] < abajo]
            con_horas = [(f, _horas_de_la_linea(f)) for f in tramo]
            con_horas = [(f, h) for f, h in con_horas if h]
            if not con_horas:
                continue
            # La fila de las unidades es la que más cargas trae; las celdas pueden quedar a distinta altura.
            unidades = max((h for _, h in con_horas), key=len)
            if len(unidades) < 4:
                continue
            total = sum(h[3] for h in unidades)
            declarados = [h[3] for _, hs in con_horas if len(hs) == 1 for h in hs]
            declarados += _totales(tramo)
            # Una práctica profesionalizante escrita bajo el cuadro, en su renglón, es una unidad más del año.
            aparte = [m for f in tramo for m in [_PRACTICA_APARTE.search(" ".join(p["text"] for p in f))] if m]
            total += sum(int(m.group(2)) for m in aparte)
            if total not in declarados and k + 1 == len(titulos) and pos + 1 < len(paginas):
                # El total del último cuadro puede caer al comienzo de la página siguiente.
                siguiente = _lineas(paginas[pos + 1][0])[:3]
                declarados += [h[3] for f in siguiente for hs in [_horas_de_la_linea(f)] if len(hs) == 1 for h in hs]
                declarados += _totales(siguiente)
            if total not in declarados:
                return []
            dentro = [p for p in palabras if arriba + 3 < p["top"] < abajo]
            nombres = [_celda(dentro, bordes, h[0], h[1], h[2]) for h in unidades]
            nombres = [_edi(n) for n in nombres]
            if any(not n or len(n) < 4 or re.search(r"(?i)\bcampo\b.*\bforma|\bhs\b|\d{2,}", n) for n in nombres):
                return []
            nombres += [m.group(1) for m in aparte]
            materias += [(_palabras_enteras(n, vocabulario), numero) for n in nombres]
            vistos.append(numero)
    # Todos los años que el documento rotula tienen que haber salido de un cuadro.
    return materias if len(vistos) >= 2 and max(rotulados) == len(vistos) else []


plan_pba_celdas_sobre_horas.ruta = True


_ANIO_DE_MODULOS = re.compile(r"(?i)^(primer|segundo|tercer|cuarto|[1-4]\s?(?:er|do|ro|to|°|º))\.?\s*a\s?ñ\s?o\s*:?$")
_UNIDAD_DE_MODULOS = re.compile(r"^(\d{1,2})\s?\.\s?(?=\D)(.*)$")
_CARGA = re.compile(r"(?i)\bcarga\s+horaria\b")


def _sin_mayusculas(nombre, texto):
    """Un título en mayúsculas, escrito como el mismo documento lo escribe en minúsculas; si en ningún lado lo hace,
    con mayúscula inicial y sus números romanos."""
    rotulo, dos_puntos, resto = nombre.partition(":")
    if dos_puntos and rotulo == rotulo.upper() and resto != resto.upper():
        return _sin_mayusculas(rotulo, texto) + ":" + resto
    if nombre != nombre.upper():
        return nombre
    patron = r"\s+".join(re.escape(p) for p in nombre.split())
    otras = [" ".join(m.group(0).split()) for m in re.finditer(patron, texto, re.I)]
    otras = [o for o in otras if o != o.upper()]
    if otras:
        # La forma más repetida; entre iguales, la que escribe más mayúsculas (la de un título).
        veces = Counter(otras)
        mejor = max(veces, key=lambda o: (veces[o], sum(c.isupper() for c in o)))
        return mejor[0].upper() + mejor[1:]
    return re.sub(r"\b[ivx]+\b", lambda m: m.group(0).upper(), nombre.capitalize())


def unidades_de_modulos_numerados(texto):
    """El desarrollo de las unidades de un diseño: bajo "PRIMER AÑO", cada una titulada "7. Nombre - Carga horaria:".
    Sólo se toma la serie 1, 2, 3... entera: un título con número fuera de turno deja el plan sin leer."""
    lineas = [" ".join(l.split()) for l in texto.splitlines()]
    materias, anio, anios, i = [], 0, [], 0
    for i, linea in enumerate(lineas):
        marca = _ANIO_DE_MODULOS.match(linea)
        if marca:
            palabra = marca.group(1).lower()
            numero = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4}.get(palabra) or int(palabra[0])
            if numero == anio + 1:
                anio = numero
            continue
        unidad = _UNIDAD_DE_MODULOS.match(linea)
        if not (unidad and anio):
            continue
        junto, usadas = unidad.group(2), 0
        while not _CARGA.search(junto) and usadas < 2 and i + usadas + 1 < len(lineas):
            usadas += 1
            junto += " " + lineas[i + usadas]
        corte = _CARGA.search(junto)
        if not corte:
            continue
        numero = int(unidad.group(1))
        if numero != len(materias) + 1:
            if numero > len(materias) + 1:
                return []
            continue
        nombre = junto[:corte.start()].strip(" -–—.:;\"“”")
        if not 3 <= len(nombre) <= 160:
            return []
        materias.append((_sin_mayusculas(nombre, " ".join(lineas)), anio))
        anios.append(anio)
    return materias if len(materias) >= 12 and anios and sorted(set(anios)) == list(range(1, max(anios) + 1)) \
        and max(anios) >= 2 else []


def plan_pba_modulos_numerados(ruta):
    import pdfplumber

    with pdfplumber.open(ruta) as pdf:
        texto = "\n".join(pagina.extract_text(x_tolerance=1.5) or "" for pagina in pdf.pages)
    return unidades_de_modulos_numerados(texto)


plan_pba_modulos_numerados.ruta = True


_ROTULO_DE_MODULO = re.compile(r"^\W{0,3}(?:M[óo]dulo|Seminario|Taller)\s*:\s*(.+?)\s*$")
_TITULO_DE_ANIO_OCR = re.compile(r"^\W{0,3}(PRIMER|SEGUNDO|TERCER|CUARTO)\s*A[ÑN]O\s*:?\W{0,3}$")


def _numeral_ocr(nombre):
    """Los palos que el OCR da por un número romano al final del nombre ("Inglés |l" es "Inglés II")."""
    return re.sub(r"(?<=\s)([|lI!1]{1,3})$", lambda m: "I" * len(m.group(1)), nombre.strip(" .;,"))


def unidades_de_modulos_rotulados(texto):
    """Un diseño escaneado que desarrolla cada unidad bajo "PRIMER AÑO" como "Módulo: Nombre" y su "Carga Horaria:".
    Sólo se toma si, desde el primer año, hay tantas cargas horarias como unidades rotuladas (ninguna perdió su
    rótulo) y los años van 1, 2, 3."""
    lineas = [l.strip() for l in texto.replace("\f", "\n").splitlines() if l.strip()]
    materias, anio, cargas = [], 0, 0
    for i, linea in enumerate(lineas):
        marca = _TITULO_DE_ANIO_OCR.match(linea)
        if marca:
            numero = {"PRIMER": 1, "RIMER": 1, "SEGUNDO": 2, "TERCER": 3, "CUARTO": 4}[marca.group(1)]
            if numero == anio + 1:
                anio = numero
            continue
        if not anio:
            continue
        if re.match(r"(?i)^\W{0,3}carga\s+horaria\s*:", linea):
            cargas += 1
        rotulo = _ROTULO_DE_MODULO.match(linea)
        if rotulo and any(re.match(r"(?i)^\W{0,3}carga\s+horaria", l) for l in lineas[i + 1:i + 4]):
            materias.append((_numeral_ocr(rotulo.group(1)), anio))
    anios = sorted({a for _, a in materias})
    if len(materias) < 12 or cargas != len(materias) or anio < 2 or anios != list(range(1, anio + 1)):
        return []
    return materias


def plan_pba_modulos_rotulados_ocr(ruta):
    from pathlib import Path

    from rumbo_scraper.parsers.ocr import texto

    return unidades_de_modulos_rotulados(texto(Path(ruta), paginas=60))


plan_pba_modulos_rotulados_ocr.ruta = True


# --- Cuadros de un diseño escaneado -------------------------------------------------------------------------------

_PPP = 200  # puntos por pulgada de la imagen que se lee


def _rayas(imagen, largo):
    """Los tramos oscuros horizontales de al menos `largo` píxeles de una imagen en grises: (x0, x1, y)."""
    ancho, alto = imagen.size
    datos = imagen.point(lambda v: 1 if v < 175 else 0).tobytes()
    patron = re.compile(b"\x01{%d,}" % largo)
    return [(m.start(), m.end(), y) for y in range(alto) for m in patron.finditer(datos[y * ancho:(y + 1) * ancho])]


def _pagina_escaneada(png):
    """(palabras, bordes, alto) de la imagen de una página, en puntos: las palabras que tesseract lee una vez borradas
    las rayas de los cuadros, y esas rayas como bordes."""
    import subprocess

    from PIL import Image, ImageDraw, ImageOps

    imagen = Image.open(png).convert("L")
    horizontales = _rayas(imagen, 70)
    traspuesta = imagen.transpose(Image.Transpose.TRANSPOSE)
    verticales = _rayas(traspuesta, 45)
    limpia = imagen.copy()
    dibujo = ImageDraw.Draw(limpia)
    for x0, x1, y in horizontales:
        dibujo.line([(x0, y), (x1, y)], fill=255, width=3)
    for y0, y1, x in verticales:
        dibujo.line([(x, y0), (x, y1)], fill=255, width=3)
    sin_rayas = png + ".limpia.png"
    limpia.save(sin_rayas)
    tsv = subprocess.run(["tesseract", sin_rayas, "-", "-l", "spa", "--psm", "11", "tsv"], capture_output=True,
                         text=True, timeout=300).stdout
    k = 72 / _PPP
    palabras = []
    for fila in tsv.splitlines()[1:]:
        c = fila.split("\t")
        if len(c) == 12 and c[11].strip() and c[10] != "-1" and re.search(r"[^\W_]", c[11]):
            x, y, w, h = (int(v) for v in c[6:10])
            palabras.append({"x0": x * k, "x1": (x + w) * k, "top": y * k, "text": c[11].strip("|[]()‘’'_")})
    # La página escaneada puede venir apenas torcida: las palabras de un renglón se llevan a una misma altura.
    renglon = None
    for palabra in sorted(palabras, key=lambda p: p["top"]):
        if renglon is None or palabra["top"] - renglon[1] > 4:
            renglon = [palabra["top"], palabra["top"]]
        else:
            renglon[1] = palabra["top"]
        palabra["leida"], palabra["top"] = palabra["top"], renglon[0]
    for palabra in palabras:
        palabra["top"] = palabra["leida"] if not re.match(r"(?i)^(\d{2,3}|hs\.?|horas\.?)$", palabra["text"]) else palabra["top"]
    bordes = [{"orientation": "h", "x0": a * k, "x1": b * k, "top": y * k, "bottom": y * k} for a, b, y in horizontales]
    bordes += [{"orientation": "v", "x0": x * k, "x1": x * k, "top": a * k, "bottom": b * k} for a, b, x in verticales]
    return palabras, bordes, imagen.size[1] * k


def paginas_de_cuadros(ruta):
    """Las páginas de un PDF escaneado que traen un cuadro con cargas horarias, puestas derechas."""
    import subprocess
    import tempfile
    from pathlib import Path

    from PIL import Image

    paginas = []
    with tempfile.TemporaryDirectory() as carpeta:
        subprocess.run(["pdftoppm", "-r", str(_PPP), "-gray", "-png", "-l", "30", ruta, f"{carpeta}/p"], check=True)
        for png in sorted(Path(carpeta).glob("p-*.png")):
            osd = subprocess.run(["tesseract", str(png), "-", "--psm", "0"], capture_output=True, text=True).stdout
            giro = re.search(r"Rotate: (\d+)", osd)
            if giro and int(giro.group(1)):
                Image.open(png).rotate(-int(giro.group(1)), expand=True).save(png)
            rapido = subprocess.run(["tesseract", str(png), "-", "-l", "spa", "--psm", "11"], capture_output=True,
                                    text=True).stdout
            if len(re.findall(r"(?i)\b\d{2,3}\s*h(?:s\b|oras\b)", rapido)) >= 4:
                paginas.append(_pagina_escaneada(str(png)))
            else:
                paginas.append(([], [], 842))
    return paginas


def plan_pba_cuadros_ocr(ruta):
    """``unidades_sobre_horas`` sobre los cuadros de un diseño escaneado. Cada palabra de un nombre que el resto del
    documento (su OCR corrido) nunca escribe deja el plan sin leer: sería una palabra mal leída."""
    from pathlib import Path

    from rumbo_scraper.parsers.ocr import texto

    corrido = texto(Path(ruta), paginas=60)
    vocabulario = Counter(p.lower() for p in re.findall(r"[^\W\d_]+", corrido))
    return palabras_ya_escritas(unidades_sobre_horas(paginas_de_cuadros(ruta), vocabulario), vocabulario)


def palabras_ya_escritas(materias, vocabulario):
    """Las materias, o ninguna si alguna trae una palabra que el documento no escribe en su texto corrido."""
    plegado = {_sin_tildes(p) for p in vocabulario}
    sueltas = [p for nombre, _ in materias for p in re.findall(r"[^\W\d_]+", nombre)
               if len(p) > 3 and _sin_tildes(p.lower()) not in plegado]
    return [] if sueltas else materias


def _sin_tildes(palabra):
    return "".join(c for c in unicodedata.normalize("NFD", palabra.lower()) if not unicodedata.combining(c))


plan_pba_cuadros_ocr.ruta = True


# Read by OCR, minutes each: the reading is kept beside the design (`planes_disenos.leer_diseno`).
for _f in (plan_pba_modulos_rotulados_ocr, plan_pba_cuadros_ocr):
    _f.lento = True
