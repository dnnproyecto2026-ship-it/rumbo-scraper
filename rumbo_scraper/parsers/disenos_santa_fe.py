"""Lectores de diseños de PBA, CABA y Santa Fe (propuestos para parsers/disenos_centro.py).

Dos clases:
- lectores que sacan el plan del texto del documento (``plan_ciencias_de_la_educacion_sfe``);
- transcripciones (``_transcripto``): el cuadro del documento leído a la vista sobre la imagen de la página, para
  escaneos cuyo cuadro ningún lector reconstruye. Sólo devuelven el plan si el archivo es exactamente el leído (md5)
  y el verificador encuentra literalmente cada nombre en el texto que él mismo lee del documento.
"""
import hashlib
import re
import subprocess
from pathlib import Path


def _dichas(ruta, nombres):
    from rumbo_scraper import verificacion as v
    from rumbo_scraper.database.verificar_catalogo import _texto_del_pdf

    contenido = Path(ruta).read_bytes()
    if contenido[:5] == b"%PDF-":
        leido = _texto_del_pdf(contenido)
    else:  # el plan publicado como imagen: el verificador la lee por OCR
        from rumbo_scraper.parsers.ocr import texto_de_imagen

        leido = texto_de_imagen(contenido)
    texto = v.plano(leido)
    return [n for n in nombres if not v.dice(texto, n)]


def _transcripto(huella, por_anio, sin_leer=()):
    """``sin_leer``: the names the user accepted that the verifier's reading does not say; any other one missing, and
    the plan is not taken."""
    filas = [(n.strip(), a) for a, bloque in enumerate(por_anio, 1) for n in bloque.split(";")]

    def lector(ruta):
        if hashlib.md5(Path(ruta).read_bytes()).hexdigest() != huella:
            return []
        return [] if set(_dichas(ruta, [n for n, _ in filas])) - set(sin_leer) else filas

    lector.ruta = lector.lento = True
    lector.filas, lector.huella = filas, huella
    return lector


def _transcripto_de_pagina(por_anio):
    """A plan transcribed by year, taken from a web page only while that page names every one of its spaces."""
    filas = [(n.strip(), a) for a, bloque in enumerate(por_anio, 1) for n in bloque.split(";")]

    def lector(ruta):
        import html

        from rumbo_scraper import verificacion as v

        texto = re.sub(r"<(script|style)\b.*?</\1>|<[^>]+>", " ", Path(ruta).read_text(errors="ignore"), flags=re.S)
        texto = v.plano(html.unescape(texto))
        return [] if [n for n, _ in filas if not v.dice(texto, n)] else filas

    lector.ruta = True
    lector.filas = filas
    return lector


# Entre Ríos, Profesorado de Educación Especial, Discapacidad Intelectual: the only orientation the province has a design
# for (Res. 0976/17 CGE, with the table of years Res. 5733/17 replaced). Both resolutions are scans; the page of
# Chajarí's institute gives the same spaces as text. The "Unidad de Definición Institucional" is each institute's own.
plan_ers_especial = _transcripto_de_pagina([
    "Pedagogía;Oralidad, lectura, escritura y TIC;Psicología educacional;Didáctica general;"
    "Problemáticas contemporáneas de la educación especial;Alfabetización inicial;Lengua y su didáctica;"
    "Matemática y su didáctica I;Bases neurobiopsicológicas del desarrollo;Prácticas Docentes I",
    "Filosofía;Historia social y política de Argentina y Latinoamericana;Educación sexual integral;"
    "Corporeidad, juego y lenguajes artísticos;Educación temprana;Sujetos de la Educación Especial I;"
    "Ciencias Naturales y su didáctica I;Ciencias Sociales y su didáctica I;Literatura y su didáctica;Prácticas Docentes II",
    "Historia y política de la educación argentina;Sociología de la educación;Taller de expresión y movimiento;"
    "Ciencias Naturales y su didáctica II;Ciencias Sociales y su didáctica II;Matemática y su didáctica II;"
    "Sujetos de la Educación Especial II;Práctica psicomotriz educativa;Prácticas Docentes III",
    "Derechos humanos: ética y ciudadanía;Análisis y organización de las instituciones educativas;Multidiscapacidad;"
    "Problemáticas del Lenguaje;Educación integral de adolescentes, jóvenes y adultos con discapacidad;"
    "Sujetos de la Educación Especial III;Práctica Docente IV",
])
plan_ers_especial.__name__ = "plan_ers_especial"


def _transcripto_de_imagenes_de_pagina(imagenes, por_anio, minimo=0.6):
    """A plan whose year tables a page publishes as pictures (one per year), transcribed from those exact files.

    The reader gets the page; it takes from it the pictures named in ``imagenes`` (their file name's ending, each with the md5
    of the file the transcription was read from), asks for them as the loader does, and gives the plan only if every
    picture is that exact file (the md5 is the guarantee: the transcription was read by eye from it) and the verifier's own
    reading of it finds at least ``minimo`` of that year's names (a sanity check: long names and those with punctuation
    come out of the OCR split, so it cannot ask for all of them).
    """
    filas = [(n.strip(), a) for a, bloque in enumerate(por_anio, 1) for n in bloque.split(";")]

    def lector(ruta):
        import html
        import time
        from urllib.parse import urljoin

        import httpx

        from rumbo_scraper.database.planes_documentos import CACHE

        pagina = html.unescape(Path(ruta).read_text(errors="ignore"))
        for anio, (final, huella) in enumerate(imagenes, 1):
            enlace = re.search(r'src="([^"]*' + re.escape(final) + r')"', pagina)
            if not enlace:
                return []
            url = urljoin(lector.base, enlace.group(1))
            archivo = CACHE / (hashlib.md5(url.encode()).hexdigest() + ".img")
            if not archivo.exists() or archivo.stat().st_size < 1000:
                respuesta = httpx.get(url, headers={"User-Agent": "RumboScraper/0.4 (+catalogo educativo publico)"},
                                      timeout=60, follow_redirects=True)
                archivo.write_bytes(respuesta.content if respuesta.status_code == 200 else b"")
                time.sleep(2)
            if hashlib.md5(archivo.read_bytes()).hexdigest() != huella:
                return []
            nombres = [n for n, a in filas if a == anio]
            if len(_dichas(str(archivo), nombres)) > len(nombres) * (1 - minimo):
                return []
        return filas

    lector.ruta = True
    lector.filas = filas
    lector.base = ""
    return lector


# Santiago del Estero, Profesorado de Educación Primaria con orientación en Educación Rural: the jurisdictional design,
# as ISFD 1's page of the plan gives it (four pictures, one per year). The two units of the "Definición Institucional:
# Orientación en Educación Rural" of each of years 2 and 3 are the orientation's own and are part of the plan.
plan_sgo_primaria_rural = _transcripto_de_imagenes_de_pagina(
    [("1_de_rural.jpg", "b287f4b579a8d47509676ff885a1792d"), ("2_de_rural.jpg", "9f29971d0c1879d5025c596f24872ebb"),
     ("3_de_rural.jpg", "75404c0acda284b08d107678e912bdee"), ("4_de_rural.jpg", "0185d2d61b83811836ed7c307d1e2757")],
    [
        "Pedagogía;Psicología Educacional;Didáctica General;Alfabetización Académica;Práctica I. La Institución Educativa;"
        "Problemática Contemporánea del Nivel Primario;Expresión Artística: Expresión corporal o Teatro;"
        "Lengua y Literatura;Matemática;Ciencias Naturales;Ciencias Sociales",
        "Historia Argentina y Latinoamericana;Historia de la Educación y Política Educacional Argentina;"
        "Sociología de la Educación;Filosofía de la Educación;Práctica II. Curriculum, sujetos y contextos;"
        "Sujeto del Nivel Primario;Didáctica de la Lengua y la Literatura;Didáctica de la Matemática;"
        "Educación Tecnológica y su Didáctica;Contexto socio histórico de la Educación Rural;"
        "Las instituciones rurales y el rol docente",
        "Formación Ética y Ciudadana;Tecnología de la Información y la Comunicación;Educación Sexual Integral;"
        "Práctica III. Programación Didáctica y Gestión de Micro-experiencias de enseñanza;"
        "Didáctica de las Ciencias Naturales;Alfabetización Inicial;Didáctica de las Ciencias Sociales;"
        "Expresión Artística: Plástica;Expresión Artística: Música;Literatura Infantil y Juvenil;"
        "Sujeto de la Educación Rural;La enseñanza en el medio rural",
        "Integración e Inclusión Educativa;Residencia y Sistematización de experiencia;Ética y Deontología Profesional;"
        "Condiciones del Trabajo Docente;Legislación Escolar",
    ])
plan_sgo_primaria_rural.__name__ = "plan_sgo_primaria_rural"
plan_sgo_primaria_rural.base = "https://isfd1-sgo.infd.edu.ar/sitio/plan-de-est-orient-ruralidad/"


# --- Santa Fe: Profesorado de Educación Superior en Ciencias de la Educación (Res. 2462/22) ------------------------

_ANIOS = {"PRIMER": 1, "SEGUNDO": 2, "TERCER": 3, "CUARTO": 4, "QUINTO": 5}
_MENORES = {"de", "del", "la", "las", "el", "los", "y", "e", "en", "a", "al", "su", "sobre"}


def _titulo(nombre):
    partes = nombre.lower().split()
    salida = [p if i and p in _MENORES else p[:1].upper() + p[1:] for i, p in enumerate(partes)]
    return " ".join(p.upper() if re.fullmatch(r"(?i)(i{1,3}|iv|v|edi|esi)", p.strip(":,()")) else p for p in salida)


def _mayusculas(linea):
    return bool(linea) and linea == linea.upper() and re.search(r"[A-ZÁÉÍÓÚÑ]{2}|^I+V?$", linea) is not None


def unidades_ciencias_de_la_educacion_sfe(texto):
    """Cada unidad se desarrolla bajo su nombre en mayúsculas, seguido de "Formato Curricular", dentro de la sección
    de su año ("PRIMER AÑO"). Un subtítulo tras los dos puntos no es parte del nombre."""
    lineas = [" ".join(l.split()) for l in texto.splitlines() if l.strip()]
    materias, anio = [], 0
    for i, linea in enumerate(lineas):
        marca = re.fullmatch(r"(PRIMER|SEGUNDO|TERCER|CUARTO|QUINTO) AÑO", linea)
        if marca and any(l.startswith("CAMPO DE LA FORMACIÓN") for l in lineas[i + 1:i + 3]):
            anio = _ANIOS[marca.group(1)]
        if not anio or not re.match(r"(?i)^formato curricular", linea):
            continue
        antes = lineas[max(0, i - 4):i]
        inicio = next((k for k in range(len(antes) - 1, -1, -1)
                       if ":" in antes[k] and _mayusculas(antes[k].split(":")[0])), None)
        nombre = []
        if inicio is None:
            inicio = len(antes)
        else:
            nombre = [antes[inicio].split(":")[0]]
        for previa in reversed(antes[:inicio]):
            if not _mayusculas(previa) or re.match(r"CAMPO |.*\bAÑO$", previa):
                break
            nombre.insert(0, previa)
        if not nombre:
            return []
        materias.append((_titulo(" ".join(nombre)), anio))
    anios = sorted({a for _, a in materias})
    return materias if anios == [1, 2, 3, 4, 5] else []


def plan_ciencias_de_la_educacion_sfe(ruta):
    return unidades_ciencias_de_la_educacion_sfe(
        subprocess.run(["pdftotext", "-raw", ruta, "-"], capture_output=True, text=True, timeout=300).stdout)


plan_ciencias_de_la_educacion_sfe.ruta = True


# --- Santa Fe: ISFDA N° 5074, el plan de cada carrera en tablas de su sitio -----------------------------------------

_ANIO_ESCRITO = re.compile(r"(?i)^(primer|segundo|tercer|cuarto|quinto)\s+año$")
_ORD = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5}
# Un espacio genérico, sin nombre propio, y el detalle de los talleres que una celda escribe tras el nombre.
_GENERICAS = re.compile(r"(?i)^(udi|seminario|unidad curricular|campo\b.*)$")
_DETALLE = re.compile(r"\s+(Dibujo\s*/\s*Pintura|Cer[áa]mica\s*/\s*Escultura|:?\s*Pr[áa]ctica de conjunto\b.*"
                      r"|:?\s*Canto colectivo\b.*)$", re.I)


def _capitalizar(nombre):
    # (El sitio pegó el numeral: "CONTEXTO SOCIALIII".)
    nombre = re.sub(r"(SOCIAL)(III)\b", r"\1 \2", nombre)
    nombre = re.sub(r"^EDI\b", "EDI", nombre)
    antes, dos, despues = nombre.partition(":")
    seguido = re.match(r"((?:[A-ZÁÉÍÓÚÑ]{2,} )+(?:I{1,3}|IV))( [A-ZÁÉÍÓÚ][a-záéíóú].*)$", antes)
    if seguido:
        return _titulo(seguido.group(1)) + seguido.group(2) + dos + despues
    if antes != antes.upper():
        return nombre
    despues = despues.strip()
    if despues and despues == despues.upper():
        despues = despues.capitalize()
    return _titulo(antes) + (dos + " " + despues if dos else "")


def unidades_en_tablas_por_anio(html):
    from bs4 import BeautifulSoup

    sopa = BeautifulSoup(html, "html.parser")
    cuerpo = sopa.select_one(".entry-content") or sopa.body or sopa
    materias, anio = [], 0
    for nodo in cuerpo.find_all(["h2", "h3", "h4", "p", "tr"]):
        if nodo.name != "tr":
            marca = _ANIO_ESCRITO.match(" ".join(nodo.get_text(" ").split()))
            if marca:
                anio = _ORD[marca.group(1).lower()]
            continue
        celdas = [" ".join(c.get_text(" ").split()) for c in nodo.find_all(["td", "th"])]
        if not celdas or not celdas[0]:
            continue
        marca = _ANIO_ESCRITO.match(celdas[0])
        if marca:
            anio = _ORD[marca.group(1).lower()]
            continue
        if not anio or len(celdas) < 2:
            continue
        nombre = _DETALLE.sub("", celdas[0]).strip(" :")
        if not _GENERICAS.match(nombre):
            materias.append((_capitalizar(nombre), anio))
    return materias if sorted({a for _, a in materias}) == [1, 2, 3, 4] else []


def plan_tablas_html_por_anio(ruta):
    return unidades_en_tablas_por_anio(Path(ruta).read_bytes())


plan_tablas_html_por_anio.ruta = True


# --- Santa Fe: diseños jurisdiccionales de tecnicaturas con la tabla "Unidades Curriculares / Año / Régimen" --------

def _layout(ruta):
    return subprocess.run(["pdftotext", "-layout", str(ruta), "-"], capture_output=True, text=True, timeout=300).stdout


def unidades_en_tabla_anio_regimen(texto):
    """Los cuadros "Primer Año" ... de 5.3: una unidad por renglón, con su año (1-3) y su régimen. Cada cuadro debe
    cerrar con su total y sus unidades ser las de ese año."""
    materias, anio = [], 0
    for linea in texto.splitlines():
        marca = re.match(r"^\s*(Primer|Segundo|Tercer) Año\s*$", linea)
        if marca:
            anio = {"Primer": 1, "Segundo": 2, "Tercer": 3}[marca.group(1)]
            continue
        if not anio:
            continue
        if "PROPUESTA DE CONTENIDOS" in linea:
            break
        fila = re.match(r"^\s*(?:(?:FG|FF|FE|FPP)\s+)?(\S.*?)\s{2,}([1-3])\s+(?:Cuatr\.\s*[12]|Anual)\s", linea)
        if fila:
            if int(fila.group(2)) != anio:
                return []
            materias.append((fila.group(1), anio))
    return materias if sorted({a for _, a in materias}) == [1, 2, 3] else []


def plan_tabla_anio_regimen_sfe(ruta):
    return unidades_en_tabla_anio_regimen(_layout(ruta))


plan_tabla_anio_regimen_sfe.ruta = True


# --- Santa Fe: Instituto Politécnico Superior (ips.edu.ar), "n.nn.n  Materia   Correlativas" -----------------------

def unidades_codificadas_ips(texto):
    materias, anio = [], 0
    for linea in texto.splitlines():
        marca = re.match(r"^\s*([1-4])º AÑO\b", linea)
        if marca:
            anio = int(marca.group(1))
            continue
        fila = re.match(r"^\s*([1-4])\.\d+(?:\.\d)?\s+(\S.*?)(?:\s{2,}.*)?$", linea)
        if fila and anio:
            if int(fila.group(1)) != anio:
                return []
            nombre = re.sub(r"\s*\((?:Anual|[12]º Cuat\.)\)$", "", fila.group(2))
            materias.append((nombre, anio))
    anios = sorted({a for _, a in materias})
    return materias if anios == list(range(1, len(anios) + 1)) else []


def plan_ips_codificado(ruta):
    return unidades_codificadas_ips(_layout(ruta))


plan_ips_codificado.ruta = True


# --- Santa Fe: I.S.P.I. San Pablo N° 9112 (issp.edu.ar), "* Primer Año:" y una asignatura por renglón con sus horas --

def unidades_issp(texto):
    materias, anio = [], 0
    for linea in texto.splitlines():
        marca = re.match(r"^\s*\*\s*(Primer|Segundo|Tercer) Año:", linea)
        if marca:
            anio = {"Primer": 1, "Segundo": 2, "Tercer": 3}[marca.group(1)]
            continue
        fila = re.match(r"^\s*(?:\*\s*)?([A-ZÁÉÍÓÚ].*?)\s{2,}\d{1,2}\s*$", linea)
        if fila and anio and not fila.group(1).startswith(("TOTAL", "Asignaturas")):
            materias.append((fila.group(1).strip(), anio))
    return materias if sorted({a for _, a in materias}) == [1, 2, 3] else []


def plan_issp(ruta):
    return unidades_issp(_layout(ruta))


plan_issp.ruta = True

# --- Santa Fe: planes publicados como páginas por los institutos ------------------------------------------------------

def _renglones_html(ruta):
    from bs4 import BeautifulSoup

    sopa = BeautifulSoup(Path(ruta).read_bytes(), "html.parser")
    for nodo in sopa(["script", "style"]):
        nodo.decompose()
    return [" ".join(l.split()) for l in sopa.get_text("\n").splitlines() if l.strip()]


def plan_ispbrown_numerado(ruta):
    """ISP N° 8: "1er año" ... "4to Año" y las unidades numeradas de corrido; el EDI no es una materia."""
    materias, anio, numero = [], 0, 0
    for linea in _renglones_html(ruta):
        marca = re.match(r"(?i)^([1-4])\s*(?:er|do|ro|to)\.? año$", linea)
        if marca:
            anio = int(marca.group(1))
            continue
        fila = re.match(r"^(\d{1,2})\.\s*(\S.*)$", linea)
        if fila and anio:
            if int(fila.group(1)) != numero + 1:
                return []
            numero += 1
            if not re.fullmatch(r"E\.?D\.?I\.?", fila.group(2)):
                materias.append((re.sub(r"\s*\((?:[12]º )?[Cc]uat[a-z]*\)$", "", fila.group(2)), anio))
    return materias if numero >= 30 and sorted({a for _, a in materias}) == [1, 2, 3, 4] else []


plan_ispbrown_numerado.ruta = True


def plan_isp19_columnas(ruta):
    """ISP N° 19: una tabla con una columna por año."""
    from bs4 import BeautifulSoup

    for tabla in BeautifulSoup(Path(ruta).read_bytes(), "html.parser").find_all("table"):
        filas = [[" ".join(c.get_text(" ").split()) for c in f.find_all(["td", "th"])] for f in tabla.find_all("tr")]
        if filas and [c.upper() for c in filas[0]] == ["PRIMER AÑO", "SEGUNDO AÑO", "TERCER AÑO"]:
            return [(f[a], a + 1) for a in range(3) for f in filas[1:] if len(f) == 3 and f[a]]
    return []


plan_isp19_columnas.ruta = True


# --- Ciudad de Buenos Aires: Instituto IEA, el plan de la Ciudad de su página -----------------------------------------

def plan_iea_ciudad(ruta):
    """El tramo "de la Ciudad Autónoma de Buenos Aires" de la página: "Primer año" ... y una materia con su código
    por renglón; los EDI no tienen nombre."""
    lineas = _renglones_html(ruta)
    texto = "\n".join(lineas)
    tramo = re.search(r"de la Ciudad Autónoma de Buenos Aires\nTítulo:(.*?)\nPlan de estudios de\n", texto, re.S)
    if not tramo:
        return []
    materias, anio = [], 0
    for linea in tramo.group(1).split("\n"):
        marca = re.fullmatch(r"(Primer|Segundo|Tercer) año", linea)
        if marca:
            anio = {"Primer": 1, "Segundo": 2, "Tercer": 3}[marca.group(1)]
            continue
        fila = re.match(r"^c\.\d+ (.+)$", linea)
        if fila and anio:
            materias.append((fila.group(1), anio))
    return materias if sorted({a for _, a in materias}) == [1, 2, 3] else []


plan_iea_ciudad.ruta = True


# --- Transcripciones: cuadros leídos sobre la imagen de la página ------------------------------------------

plan_pba_mecanica_liviana = _transcripto("e8ee5756d2d1f2ce6e6d741c87dd5779", [
    'Organización de la Producción;Calidad Total;Computación I;Derecho y Legislación;Matemática I;Estadística I;Seguridad e Higiene del Trabajo;Emprendimientos Laborales;Química;Física;Sistemas Eléctricos;Estudio y Ensayo de Materiales;Estática y Resistencia de Materiales',
    'Sistemas Mecánicos;Sistemas Electrónicos;Sistemas Hidráulicos y Neumáticos;Sistemas Térmicos;Inglés I;Sistemas de Representación y CAD;Taller de Máquinas, Herramientas y Soldaduras;Motores de Combustión Interna;Transmisión;Dirección, Suspensión y Frenos;Laboratorio de Mediciones;Práctica Profesional I',
    'Inglés II;Automotores y Motos;Unidades de Alta Tecnología;Práctica Profesional II',
])
plan_pba_mecanica_liviana.__name__ = "plan_pba_mecanica_liviana"
plan_pba_gestion_ambiental_y_salud = _transcripto("29b18e5e348aa25727d077557847aac1", [
    'Biología;Química;Física;Matemática y Estadística;Metodología de la Investigación;Derecho Ambiental;Salud y problemática Ambiental I;Práctica Profesional I',
    'Ecología;Inglés Técnico;Geología e Hidrología;Química del Ambiente;Epidemiología;Salud y Problemática Ambiental II;Práctica Profesional II',
    'Sociología de las Organizaciones;Control Ambiental;Seguridad e Higiene en el Trabajo;Gestión Medio Ambiental;Salud y Problemática Ambiental III;Práctica Profesional III',
])
plan_pba_gestion_ambiental_y_salud.__name__ = "plan_pba_gestion_ambiental_y_salud"
plan_pba_periodismo = _transcripto("6120cacb900e2c1bb86ee5db61b2d980", [
    'Historia Social General;Economía Política;Problemas Sociales Contemporáneos;Teoría y práctica de la Comunicación 1;Legislación Periodística y Derecho a la Información;Lenguaje Periodístico 1;Periodismo y Nuevas Tecnologías;Periodismo Gráfico 1;Periodismo Radial 1',
    'Metodología de la Investigación Social;Deontología Periodística;Teoría y práctica de la Comunicación 2;Lenguaje Periodístico 2;Periodismo Gráfico 2;Periodismo Radial 2;Periodismo Televisivo 1;Práctica Profesional 1',
    'Inglés;Análisis de la actualidad;Investigación Periodística;Planificación de Emprendimientos Periodísticos;Periodismo Gráfico 3;Periodismo Televisivo 2;Práctica Profesional 2',
])
plan_pba_periodismo.__name__ = "plan_pba_periodismo"
plan_pba_mantenimiento_industrial = _transcripto("58a97e560621a06c6ef04bb5c91be64f", [
    'Problemática Tecnológica;Elementos de Máquinas;Metrología (Elect/Mec);Conocimiento de Materiales;Aplicaciones Computacionales;Inglés I;Electricidad Básica;Física Aplicada;Matemática y Estadística Aplicadas;Seguridad y Medio Ambiente',
    'Máquinas y Equipos Industriales;Instalaciones y Máquinas Eléctricas;Control Automático;Electrónica;Hidráulica y Neumática;Mecanizado;Inglés II',
    'Soldadura;Entrenamiento en Habilidades Comunicacionales;Filosofía y Gestión de Mantenimiento;Gestión de las Organizaciones;Técnicas de Mantenimiento Preventivo y Predictivo;Organización del Mantenimiento;Garantía de Calidad;Seminario de Temática Optativa;Proyecto para la Industria',
], sin_leer=("Filosofía y Gestión de Mantenimiento", "Proyecto para la Industria"))  # the user's yes, 2026-12-23
plan_pba_mantenimiento_industrial.__name__ = "plan_pba_mantenimiento_industrial"
plan_pba_comunicacion_social_desarrollo = _transcripto("c56f8113aceda8b071117232a1f8aeea", [
    'Estado y Sociedad;Producción oral y escrita;Problemas Filosóficos Contemporáneos;Metodología de la investigación social;Tecnologías de la Información y Comunicación;Semiótica;Teorías y procesos de la Comunicación Social I;Práctica Profesional I. Periodismo Gráfico',
    'Procesos Políticos y Mundo del Trabajo;Medios y ciudadanía;Introducción al Análisis del Discurso;Corrientes Artísticas Modernas y Contemporáneas;Teorías y procesos de la Comunicación Social II;Lenguaje Audiovisual;Práctica Profesional II. Periodismo Radial',
    'Problemáticas Socioculturales Contemporáneas;Derecho a la información;Deontología y Ética Profesional;Investigación Periodística;Gestión de Proyectos de Comunicación;Comunicación Publicitaria;Periodismo Multimedial;Práctica Profesional III. Periodismo Televisivo',
])
plan_pba_comunicacion_social_desarrollo.__name__ = "plan_pba_comunicacion_social_desarrollo"
plan_pba_economia_social = _transcripto("75a0659bb3d8965b49fca275afd627b1", [
    'Estado y sociedad;Problemáticas Socioculturales Contemporáneas;Procesos Políticos Económicos y el Mundo del Trabajo actual;Economía;Antropología y Sociología de la cultura;Desarrollo local 1;Comunidades de aprendizajes y educación de adultos;Economía Social 1;Contexto Socio Económico Local 1;Práctica Profesionalizante 1',
    'Grupos, organizaciones y redes;Desarrollo local 2;Metodología de la Investigación social;Políticas Públicas y Economía Social;Economía Social 2;Gestión Integral de los Procesos Productivos;Contexto Socio Económico Local 2;Práctica Profesionalizante 2',
    'Comunicación Social;Tecnología y procesos productivos;Gestión Administrativa de Emprendimientos de la Economía Social;Sistemas de Comercialización de la Economía Social;Marco legal y normativo de la Economía Social;Contexto socioeconómico local 3;Práctica Profesionalizante 3',
])
plan_pba_economia_social.__name__ = "plan_pba_economia_social"
plan_pba_material_rodante = _transcripto("5a961a8d7157c9dd1a1c02be910db95e", [
    'Sistemas Eléctricos y Electrónicos;Máquinas Térmicas;Estructura del Material Rodante;Tracción y Frenos;Automatización y Control;Instalaciones Fijas',
    'Sistemas Ferroviarios;Gestión Industrial;Sistemas Auxiliares;Tráfico;Práctica Profesionalizante',
])
plan_pba_material_rodante.__name__ = "plan_pba_material_rodante"
plan_pba_fonoaudiologia = _transcripto("eb7b85aa36403093265f8d6f7723767a", [
    'Teorías de la Comunicación;Salud Pública;Psicología 1;Lingüística;Acústica;Anatomofisiología Fonoaudiológica;Anatomofisiología Neurológica;Fundamentos de la Fonoaudiología;Desarrollo y Organización del Lenguaje',
    'Psicología 2;El Sujeto con Discapacidad;Salud Mental e Intervención Fonoaudiológica;Patología Fonatoria (voz-habla);Patología Fono Estomatológica;Patología Audiológica;Patología del Lenguaje Infantil y del Adulto;Trastornos Lingüísticos y Aprendizaje Escolar;Práctica Profesionalizante en Trastornos Lingüísticos y Aprendizaje Escolar',
    'Fonética y Fonología;Intervención y Terapéutica Fonatoria (voz-habla);Intervención y Terapéutica Fonoestomatológica;Intervención y Terapéutica en el Lenguaje Infantil;Intervención y Terapéutica del Lenguaje en Adultos;Evaluación y Terapéutica Audiológica;Práctica Profesionalizante Intervención y Terapéutica Fonatoria;Práctica Profesionalizante en Intervención y Terapéutica Fonoestomatológica;Práctica Profesionalizante Intervención y Terapéutica en Lenguaje Infantil;Práctica Profesionalizante Evaluación y Terapéutica Audiológica',
    'Metodología de la Investigación Aplicada a la Fonoaudiología;Filosofía, Ética y Deontología Profesional;Práctica Profesionalizante Intervención Fonoaudiológica en el Sujeto con Discapacidad;Práctica Profesionalizante Integral Fonatoria;Práctica Profesionalizante Integral Fonoestomatológica;Práctica Profesionalizante Integral Audiológica;Práctica Profesionalizante Integral del Lenguaje Infantil;Práctica Profesionalizante Integral del Lenguaje Adulto',
])
plan_pba_fonoaudiologia.__name__ = "plan_pba_fonoaudiologia"
plan_molino_gestion_industrial = _transcripto("faf09a2cbd3a55573be57010c42bec07", [
    'Comunicación;Unidad de Definición Institucional I;Economía;Matemática y Estadística;Contabilidad y Finanzas;Informática;Administración;Estrategia Empresarial;Planificación y Control de la Producción;Gestión del Talento Humano;Gestión de costos',
    'Problemáticas Socio Contemporáneas;Unidad de Definición Institucional II;Innovación y Desarrollo Emprendedor;Gestión de la Calidad;Logística y Gestión de la Cadena de Abastecimiento;Gestión de Comercialización e Investigación;Inglés Técnico;Gestión Contable;Práctica Profesionalizante I',
    'Gestión de Seguridad, Salud Ocupacional y Medio Ambiente;Ética y Responsabilidad Social;Legislación Laboral;Gestión del Mantenimiento Industrial;Sistemas de Información para la Gestión de Empresas (SIGE);Gestión Financiera;Evaluación y Gestión de Proyectos de Inversión;Control de Gestión;Práctica Profesionalizante II',
])
plan_molino_gestion_industrial.__name__ = "plan_molino_gestion_industrial"
plan_molino_mantenimiento_industrial = _transcripto("1cadf8848f05a2aab725ed7de00d8e6b", [
    'Comunicación;Unidad de Definición Institucional I;Física;Matemática y Estadística;Química General e Industrial;Informática;Gestión de las Organizaciones y de la Calidad;Sistemas de Representación;Mecánica;Mantenimiento Industrial I;Electrotecnia',
    'Problemáticas Socio Contemporáneas;Unidad de Definición Institucional II;Innovación y Desarrollo Emprendedor;Elementos de Máquinas y Mecanismos;Tecnologías de los Materiales;Mantenimiento Industrial II;Instalaciones y Máquinas Eléctricas;Inglés Técnico;Práctica Profesionalizante I',
    'Gestión de Seguridad, Salud Ocupacional y Medio Ambiente;Ética y Responsabilidad Social;Legislación Laboral;Tecnología del Frío y Calor;Mantenimiento Industrial III;Automatización y Control;Abastecimiento, Costos y Control de Gestión del Mantenimiento;Neumática e Hidráulica;Práctica Profesionalizante II',
])
plan_molino_mantenimiento_industrial.__name__ = "plan_molino_mantenimiento_industrial"
plan_ias_higiene_y_seguridad = _transcripto("266765541ad1676d90990a0415215364", [
    'Organización Industrial;Psicología Laboral;Medicina Industrial;Organización interna de la Seguridad;Inglés;Química Inorganica;Sociología;Química Organica;Relaciones Humanas;Seguridad en Instalaciones eléctricas y Construcción;Informática;Inglés Tecnico;Práct Profesionalizante Sistema de Gestión',
    'Recursos Humanos;Toxicología Industrial;Seminario Seguridad Total;Fisica General;Enfermedades Profesionales;Seguridad en Maquinas y herramientas;Ambientes de Trabajo I: Ruidos;Ambientes de Trabajo II: Iluminación y Color;Ambientes de Trabajo: III: Ventilación;Física Aplicada;Práctica Profesionalizante Evaluación de Condiciones de Higiene Ambiental',
    'Estudio del Trabajo;Ergonomía;Pedagogía y Didáctica General;Seguridad contra incendios;Investigación de Campo;Práctica Profesionalizante Sistemas de Alarma, Evacuación y Protección contra incendios;Capacitación del Personal;Derecho del Trabajo;Estadísticas y Costos;Elementos de Protección Personal;Ética y Deontología Profesional;Práctica Profesionalizante Proyecto Integrador',
])
plan_ias_higiene_y_seguridad.__name__ = "plan_ias_higiene_y_seguridad"
plan_ias_recursos_humanos = _transcripto("ce31303848f9c5a4a55af621031b8efa", [
    'Relaciones Humanas;Matemática Aplicada a la Administración de RR.HH.;Organización y Administración de Empresas;Métodos y Técnicas de Investigación;Filosofía y Lógica;Instituciones del Derecho Privado;Estadística Social;Psicología Laboral;Inglés I;Práctica Profesionalizante I (Comunicación Organizacional)',
    'Introducción a la Administración de RR.HH.;Derecho del Trabajo;Contabilidad;Control de Gestión de las Organizaciones;Inglés II;Condición y Medio ambiente de Trabajo;Derecho de la Seguridad Social;Portugués I;Práctica Profesionalizante II (Búsqueda y Selección del Personal)',
    'Administración y Liquidación de Remuneraciones;Informática Aplicada;Sociología de la Organización y el Trabajo;Economia General y Aplicada al Trabajo;Portugués II;Etica y Deontología Profesional;Teoría de la Decisión;Práctica Profesionalizante III (Organización del Departamento de RR.HH.)',
])
plan_ias_recursos_humanos.__name__ = "plan_ias_recursos_humanos"
plan_ias_gestion_ambiental = _transcripto("7fcac4f7bf07fc97ea18b3d23d3b87f3", [
    'Derecho Ambiental;Introducción a la Ecología I;Recursos Naturales;Higiene y Seguridad I;Ética y Deontologia Profesional;Matemática;Química Ambiental I;Geología Ambiental;Climatología y Meteorología;Física Ambiental;Higiene y Seguridad II;Practica Profesional en Recursos Naturales I',
    'Introducción a la Ecología II;Economía Ambiental;Química Ambiental II;Industria y Ambiente I;Saneamiento Ambiental;Practica Profesional en Planeamiento Ambiental;Sociología y Política Ambiental;Sistemas de Gestión I;Ecotoxicologia;Evaluación de Impacto Ambiental I;Prevención y Control de la Contaminación I;Practica Profesional en Industria y Ambiente',
    'Energías Alternativas;Evaluación de Impacto Ambiental II;Sistemas de Gestión II;Prevención y Control de la Contaminación II;Auditoria Ambiental y Auditoria SYSO;Impacto Ambiental e Higiene y Seguridad (EDI)',
])
plan_ias_gestion_ambiental.__name__ = "plan_ias_gestion_ambiental"
plan_ispbrown_frances = _transcripto("ca779756500f64b453e48e842cf611c9", [
    'Pedagogía;Teoría del currículo y didáctica;Psicología Educativa;Psicología y cultura del alumno de EGB 3 y Polimodal;Lengua Francesa I;Gramática Francesa I;Fonética y Fonología Francesa I;Estudios Sociales I;Trayecto de Práctica: Taller de docencia I',
    'Política e Historia educativa argentina;Organización y gestión institucional;Psicolingüística;Lengua Francesa II;Gramática francesa II;Fonética y Fonología francesa II;Estudios Sociales II;Literatura en lengua francesa I;Trayecto de Práctica: Taller de docencia II',
    'Filosofía;Ética profesional;Lengua francesa III;Literatura en lengua francesa II;Dicción francesa y Didáctica de la pronunciación I;Lingüística General;Didáctica específica I (de la lengua francesa);Didáctica específica II (para EGB 3 y Polimodal);Trayecto de Práctica: Taller de docencia III',
    'Lengua francesa IV;Literatura en lengua francesa III;Dicción francesa y didáctica de la pronunciación II;Análisis del discurso;Trayecto de práctica: Seminario de integración y síntesis;Trayecto de práctica: Taller de docencia IV',
])
plan_ispbrown_frances.__name__ = "plan_ispbrown_frances"
plan_ips_construcciones = _transcripto("96e36413036c5e2a63ac14037543f184", [
    'Instalaciones de los Edificios I;Estática y Resistencia de Materiales;Sistemas de Representación I;Física y Química de los Materiales de Construcción I;Técnicas Constructivas I;Elementos Auxiliares;Instalaciones de los Edificios II;Estructuras;Sistemas de Representación II;Física y Química de los Mat. de Construcción II;Técnicas Constructivas II;Máquinas Auxiliares',
    'Instalaciones de los Edificios III;Construcciones de Hormigón Armado I;Construcciones de Madera;Dibujo de Construcciones I;Ensayo de Materiales;Técnicas Constructivas III;Práctica de Construcciones I;Topografía I;Construcciones de Hormigón Armado II;Construcciones de Hierro;Dibujo de Construcciones II;Control de Calidad y Gestión;Técnicas Constructivas IV;Práctica de Construcciones II;Topografía II;Administración y Gestión',
    'Construcciones de Hormigón Armado III;Obras Viales;Obras Hidráulicas;Cómputos y Presupuestos;Legislación Aplicada a la Construcción;Organización y Seguridad de Obras;Programación y Control de la Producción;Proyectos',
])
plan_ips_construcciones.__name__ = "plan_ips_construcciones"

# Corrientes' Profesorado de Educación Secundaria en Biología (its design, as INFoD's document centre publishes it): the
# structure table breaks its year headings across the rows, so its 36 numbered units are transcribed by year (1-9, 10-19,
# 20-30 and 31-36) and every name must be said by the PDF.
plan_corrientes_biologia = _transcripto("ffccc3107663c7a9e594c007fcff40d5", [
    'Pedagogía;Psicología Educacional;Didáctica General;Lectura y Escritura Académica;Biología General;Diversidad Vegetal;Química General;Química Biológica y Biofísica;Práctica I: Métodos y Técnicas de Recolección / Instituciones Educativas',
    'Tecnologías de la Información y la Comunicación;Historia Argentina y Latinoamericana;Didáctica de la Biología 1;Filosofía;Sujeto de la Educación Secundaria;Diversidad Animal;Matemática y Bioestadística;Biología del Organismo Humano;Microbiología y Micología;Práctica II: Programación de la Enseñanza / Curriculum y Organizaciones Escolares',
    'Propuesta variable o complementaria 1;Historia y Política de la Educación Argentina;Lengua Extranjera-Inglés;Sociología de la Educación;Ética y Ciudadanía;Tecnologías de la Información y la Comunicación en la Enseñanza;Didáctica de la Biología 2;Biología Celular y Molecular;Metodología de investigación;Salud y Medio Ambiente;Práctica III: Coordinación de grupos de Aprendizaje / Evaluación de los Aprendizajes',
    'Educación Sexual Integral;Propuesta variable o complementaria 2;Ecología y Etología;Genética;Evolución;Residencia Pedagógica: Sistematización de experiencias',
], sin_leer=("Tecnologías de la Información y la Comunicación en la Enseñanza",))  # split across two pages in the PDF; accepted by the user
plan_corrientes_biologia.__name__ = "plan_corrientes_biologia"


# Santiago del Estero, Profesorado de Educación Secundaria en Historia: the jurisdictional design (DCJ, 137 pages) that
# the province's institutes publish. Its structure tables break every row across columns, so the 33 named units are
# transcribed by year and every name must be said by the PDF. The "Definición Institucional" slots have no name (each
# institute fills them), so they are left out.
plan_santiago_historia = _transcripto("ba8fca46c79c635302e019562f2a78ae", [
    "Pedagogía;Psicología Educacional;Alfabetización Académica;Filosofía;Historia de la educación y política educacional argentina;"
    "Práctica I;Introducción a la Historia;Culturas originarias americanas y argentinas;"
    "Historia de América I;Historia Antigua (Oriente y Clásica)",
    "Epistemología de las Ciencias;Problemática Socioantropológica Educativa;Didáctica General;Práctica II;"
    "Sujeto de la Educación;Historia medieval;Historia Moderna;Historia de América II;Historia de la Argentina I",
    "Sociología de la Educación;Tecnología de la Información y la Comunicación;Práctica III;Didáctica de la Historia;"
    "Historia de América III;Historia de la Argentina II;Historia de Santiago del Estero y del NOA I;"
    "Corrientes historiográficas contemporáneas",
    "Educación Sexual Integral;Formación Ética y Ciudadana;Residencia y Sistematización de Experiencias;"
    "Historia Argentina reciente;Historia de Santiago del Estero y del NOA II;Historia Contemporánea",
])
plan_santiago_historia.__name__ = "plan_santiago_historia"


# Santiago del Estero, Profesorado de Educación Secundaria en Geografía: the structure of Res. Ministerial 1265/13 (Anexo,
# a two-page scan on des-sgo.infd.edu.ar), as ISFD N° 3 of Fernández gives it as text in its 2020 propaedeutic booklet
# ("Plan de Estudios 2014"). The 34 named units, read by eye against the resolution's scan, match it; the booklet says
# "Sujetos de la Educación" where the resolution says "Sujeto", and its spelling is kept because it is the source the
# verifier reads. The "Definición Institucional" slots have no name (each institute fills them), so they are left out.
plan_santiago_geografia = _transcripto("4d0b863861ff8d16decb81067da2bd09", [
    "Pedagogía;Psicología Educacional;Alfabetización Académica;Historia Argentina y Latinoamericana;"
    "Historia de la Educación y Política Educacional Argentina;"
    "Práctica I: La Institución Educativa: aproximaciones desde un enfoque investigativo;"
    "Fundamentos y Evolución de la Ciencia Geográfica;Geografía Ambiental I;Estadística;Espacio y Sociedad;"
    "Perspectivas Emergentes en la Geografía",
    "Sociología de la Educación;Tecnología de la Información y la Comunicación;Didáctica General;"
    "Práctica II: Curriculum, sujetos y contextos: aproximaciones desde un enfoque investigativo;Sujetos de la Educación;"
    "Geografía de la Población;Geografía Ambiental II;Cartografía;Geografía Urbana y Rural",
    "Filosofía;Integración e Inclusión Educativa;"
    "Práctica III: Programación Didáctica y Gestión de Micro-Experiencias de Enseñanza;Organización del Espacio Mundial;"
    "Geografía Económica;Didáctica Especial de la Geografía;Geoinformática;Geografía Política;"
    "Geografía del Espacio Latinoamericano",
    "Educación Sexual Integral;Formación Ética y Ciudadana;"
    "Residencia y Sistematización de Experiencias: diseño, enseñanza y evaluación;Organización del Espacio Argentino;"
    "Geografía de Santiago del Estero",
])
plan_santiago_geografia.__name__ = "plan_santiago_geografia"


# Santiago del Estero, Profesorado de Educación Secundaria en Economía: the jurisdictional design (2014, "documento en
# proceso de aprobación", 129 pages, des-sgo.infd.edu.ar), whose structure table is a picture. The 38 named units are
# taken from the unit sheets, each with its own "Ubicación en el plan de estudios", and agree with the index and with
# the design's count of 41 spaces (11, 10, 11 and 9 by year, three of them "Definición Institucional" slots without a
# name, left out as in the other designs).
plan_santiago_economia = _transcripto("b48dcfa5ab641d7415cb713fccd4a1bc", [
    "Pedagogía;Psicología Educacional;Alfabetización Académica;Historia Argentina y Latinoamericana;"
    "Historia de la Educación y Política Educacional Argentina;Práctica I: La Institución Educativa;"
    "Principios de Economía;Matemática I;Contabilidad I;Introducción al Derecho;Matemática II",
    "Sociología de la Educación;Tecnología de la Información y la Comunicación;Didáctica General;"
    "Práctica II: Curriculum, Sujetos y Contextos;Administración I;Microeconomía;Derecho Empresario;"
    "Estadística Descriptiva e Inferencial;Contabilidad II;Sujeto de la Educación",
    "Filosofía de la Educación;Integración e Inclusión Educativa;Epistemología de las Ciencias;"
    "Práctica III: Programación Didáctica y Gestión de Micro-Experiencias de Enseñanza para el Nivel Secundario;"
    "Macroeconomía;Cálculo Financiero;Administración II;Economía Financiera;TIC Aplicada;Didáctica de la Economía",
    "Educación Sexual Integral;Formación Ética y Ciudadana;"
    "Práctica IV: Residencias y Sistematización de Experiencias;Economía y Desarrollo;Economía del Sector Público;"
    "Formulación y Evaluación de Proyectos;Historia Económica y Social",
])
plan_santiago_economia.__name__ = "plan_santiago_economia"


# Chaco, Profesorado de Educación Superior en Educación Física (Res. 0277/17, five years): the structure table is a
# grid the text layer scrambles, so the units are transcribed by year from the table and the unit cards (each card
# says its own year). The two "Propuesta Variable" units of fifth year are each institute's own pick among four
# options and are left out, as the institutional-definition slots are in the other designs.
plan_chaco_educacion_fisica = _transcripto("56ab6bf7738cb323db377c27e630704b", [
    "Pedagogía;Psicología Educacional;Alfabetización Académica;La Gimnasia y su Enseñanza I;Los Juegos y su Enseñanza I;"
    "Los Deportes y su Enseñanza;Anatomía Funcional;Handball;"
    "El sujeto de la educación del nivel inicial y primario en contextos diversos;Práctica Docente I",
    "Didáctica General;Filosofía;Teoría y Epistemología de la Educación Física;Biomotricidad y Fisiología del Ejercicio;"
    "Fútbol;Atletismo I;La Gimnasia y su Enseñanza II;Los Juegos y su Enseñanza II;"
    "El sujeto de la educación del nivel secundario y superior en contextos diversos;Prácticas Docentes II",
    "Tecnología de la Información y de la Comunicación en Educación;Sociología de la Educación;"
    "Historia y Política de la Educación Latinoamericana, Argentina y Chaqueña;La Gimnasia y sus Prácticas;Atletismo II;"
    "Basquetbol;Didáctica de la Educación Física Nivel Inicial y Primario;"
    "Didáctica de la Educación Física Nivel Secundario y Superior;Natación I;Prácticas Docentes III",
    "Formación en Derechos Humanos, Ética y Ciudadanía;Cultura y Lengua Originaria;Natación II;Voleibol;"
    "Teoría y Práctica del Entrenamiento;Prácticas Corporales en el Medioambiente II;Educación Física y Diversidad;"
    "Residencia Pedagógica I",
    "Psicosociología de la Formación;Prácticas corporales en el medio acuático;"
    "Gestión y Legislación en el Campo de la Educación Física;Investigación en Educación Física;Residencia Pedagógica II",
])
plan_chaco_educacion_fisica.__name__ = "plan_chaco_educacion_fisica"


# Chaco, Profesorado de Educación Superior en Artes Visuales con Orientación en Pintura (Res. 7603/14 M.E.C.C. y T.,
# Annex I: the plan of the design approved by Res. 7498/14), as Castelli's IES "Dr. René Favaloro" publishes it. The
# resolution is a photographed scan: transcribed by eye, year by year, from its table; Pintura's own unit is taken from
# the rows that offer the three orientations ("Pintura II o Escultura II o Grabado II"). Taken only while the verifier's
# OCR of the scan says every name or the user has accepted the ones it does not (see below).
_CHACO_PINTURA_POR_ANIO = [
    "Didáctica General;Alfabetización Académica;Pedagogía;Dibujo I;Pintura I;Escultura I;Grabado I;"
    "Sujeto de la Educación en Artes;Práctica Docente I",
    "Tecnología de la Información y de la Comunicación en Educación;Psicología Educacional;Filosofía y Estética;"
    "Historia del Arte Visual I;Dibujo II;Fundamentos Visuales del Arte I;"
    "Didáctica Especial para la Educación Inicial y Primaria;Pintura II;Práctica Docente II",
    "Sociología de la Educación;Historia y Política de la Educación Latinoamericana. Argentina. Chaqueña;"
    "Cultura y Lengua Originarias;Didáctica Especial para la Educación Secundaria y Superior;Dibujo III;"
    "Fundamentos Visuales del Arte II;Pintura III;Historia del Arte Visual II;Práctica Docente III",
    "Formación en Derechos Humanos, Ética y Ciudadanía;Metodología de la Investigación;Fundamentos Visuales del Arte III;"
    "Dibujo IV;Pintura IV;Historia del Arte Visual III;"
    "Tecnología de la Información y de la Comunicación y la Enseñanza del Arte Visual;Residencia Pedagógica I",
    "Semiótica;Producción Artística en Pintura;Mural y Arte Público;Residencia Pedagógica II",
]
# The photographed table is read by the verifier's OCR for 7 of its 39 names (the page's grey border throws the
# layout off). The user accepted the transcription on 2026-12-26, after it was compared by eye with each page of
# the scan: all 39 names stand as "sin_leer".
plan_chaco_artes_visuales_pintura = _transcripto(
    "9817b7680682cdb5451e80d654c4eae2", _CHACO_PINTURA_POR_ANIO,
    sin_leer=tuple(n.strip() for bloque in _CHACO_PINTURA_POR_ANIO for n in bloque.split(";")))
plan_chaco_artes_visuales_pintura.__name__ = "plan_chaco_artes_visuales_pintura"


# Misiones, Profesorado de Educación Inicial (Res. 043/23, corrected by 183/24, for the cohorts from 2025 on): its tables
# by year run the units side by side, so they are transcribed; the "Unidad Curricular de Definición Institucional" of
# each year is each institute's own and is left out.
plan_misiones_inicial = _transcripto("c7413ff1c90f0420bde882ad77ffe000", [
    "Taller de Oralidad, Lectura y Escritura;Pedagogía;Didáctica General;"
    "Lenguajes Expresivos: Corporal, Musical y Plástico visuales;Taller de Literatura Infantil;Educación Física;"
    "Práctica I",
    "Psicología Educacional;Historia y Política de la Educación Argentina;Cultura Digital;Filosofía;"
    "Sujetos de la Educación Inicial: infancias, construcción histórica, contextos y subjetividades;"
    "Didáctica de la Educación Inicial I;Lengua y Literatura y su Enseñanza I;Matemática y su Enseñanza I;"
    "Ciencias Naturales y su Enseñanza I;Ciencias Sociales y su Enseñanza I;Práctica II",
    "Educación Sexual Integral;Sociología de la Educación;Alfabetización Inicial;Matemática y su Enseñanza II;"
    "Ciencias Naturales y su Enseñanza II;Ciencias Sociales y su Enseñanza II;"
    "Área Estético Expresiva: sus Lenguajes y Enseñanza;Didáctica de la Educación Inicial II;"
    "Educación con perspectiva de Discapacidad;Práctica III",
    "Deontología Profesional;Sistematización de Experiencias;"
    "Taller de reflexión acción: Lengua y Literatura, Matemática, Ciencias Naturales, Ciencias Sociales y Área Estético "
    "Expresiva: sus Lenguajes y Enseñanza;Residencia",
])
plan_misiones_inicial.__name__ = "plan_misiones_inicial"


# Corrientes, Profesorado de Educación Secundaria en Historia (Res. 4657/15, the province's design as the national
# ministry publishes it): its table of 37 units by year (rows wrap and the 21st sits under fourth year), transcribed by
# year; the "Propuesta Variable Complementaria" seminars are each institute's own pick and are left out.
plan_corrientes_historia = _transcripto("9033f4d23999be29b9cc78ab0597068e", [
    "Pedagogía;Psicología Educacional;Didáctica General;Lectura y Escritura Académica;Introducción a la Historia;"
    "Historia Antigua;Antropología, Prehistoria y Arqueología;Práctica Docente I",
    "Historia y Política de la Educación Argentina;Tecnología de la Información y la comunicación;Historia Medieval;"
    "Sociedad y Espacios Geográficos;Historia de la Modernidad;Análisis de las Teorías Económicas;"
    "Historia Colonial Americana y Argentina;Didáctica Especial de la Historia;Sujeto de la Educación Secundaria;"
    "Práctica Docente II",
    "Filosofía de la Educación;Sociología de la Educación;Historia de la Provincia de Corrientes;"
    "Historia Mundial del Siglo XIX;Historia Argentina del S. XIX;Historia Americana del S. XIX;"
    "Historia de las Ideas Políticas;Historia Americana S. XX;TIC en la enseñanza de la Historia;Práctica Docente III",
    "Ética y Ciudadanía;Educación Sexual Integral;Metodología de la Investigación y Seminario;Historia Mundial del Siglo XX;"
    "Historia Argentina del Siglo XX;Lengua Extranjera;Residencia Pedagógica: Sistematización de experiencias",
])
plan_corrientes_historia.__name__ = "plan_corrientes_historia"


# Corrientes, Profesorado de Educación Secundaria en Economía and Profesorado en Ciencias de la Administración (the
# province's 2013 jurisdictional designs, as its ministry publishes them next to Historia's): their tables of 38 units
# by year (rows wrap and the numbers slip a line), transcribed by year; the "Propuesta Variable o Complementaria"
# seminars are each institute's own pick and are left out. "Didáctica de la Ciencias Económicas" is the table's own
# wording.
plan_corrientes_economia = _transcripto("09ce567e219414372d6497366aa0befc", [
    "Pedagogía;Psicología Educacional;Didáctica General;Lectura y Escritura Académica;Matemática;Principios de Economía;"
    "Contabilidad Básica;Geografía Económica;Práctica Docente I",
    "Tecnologías de la Información y la Comunicación;Historia Argentina y Latinoamericana;Filosofía de la Educación;"
    "Estadística;Sistema de Información Contable I;Administración General;Microeconomía;"
    "Didáctica de la Ciencias Económicas I;Sujeto de la Educación;Derecho Privado;Práctica Docente II",
    "Sociología de la Educación;Historia y Política de la Educación Argentina;Lengua Extranjera;"
    "Didáctica de la Ciencias Económicas II;Macroeconomía;Derecho Público;Sistema de Información Contable II;"
    "Teoría y Gestión de las Organizaciones;Tecnología de la Información y Comunicación en la Enseñanza;"
    "Práctica Docente III",
    "Educación Sexual Integral;Ética Docencia y Ciudadanía;Finanzas Públicas;Historia Económica;"
    "Diseño y Gestión de Emprendimientos;Economía Política;Residencia Pedagógica: Sistematización de experiencias",
])
plan_corrientes_economia.__name__ = "plan_corrientes_economia"

plan_corrientes_administracion = _transcripto("3a90c1f5e2021181f36c354c57fbf3a1", [
    "Pedagogía;Psicología Educacional;Filosofía de la Educación;Lectura y Escritura Académica;Administración General;"
    "Matemática Orientada;Introducción a la Economía;Sujeto de la Educación Secundaria;Práctica Docente I",
    "Tecnologías de la Información y la Comunicación;Historia Argentina y Latinoamericana;Didáctica General;Estadística;"
    "Geografía Económica para la Administración;Sistema de Información Contable;Microeconomía;"
    "Administración Comercial y Marketing;Derecho Privado;Práctica Docente II",
    "Sociología de la Educación;Historia y Política de la Educación Argentina;Lengua Extranjera;Didáctica Específica;"
    "Macroeconomía;Derecho Público;Administración de Recursos Humanos;Contabilidad de Gestión y de Costos;"
    "Tecnología de la Información y Comunicación en la Enseñanza;Práctica Docente III",
    "Educación Sexual Integral;Ética Docencia y Ciudadanía;Administración Financiera;Diseño y Gestión de Emprendimientos;"
    "Tributos;Administración y Gestión de la Producción;Residencia Pedagógica: Sistematización de experiencias",
])
plan_corrientes_administracion.__name__ = "plan_corrientes_administracion"


# Corrientes, Profesorado de Educación Secundaria en Geografía (the province's 2012 jurisdictional design, from the same
# ministry directory): the 4.2 table of units by year (numbered 1 to 36, with no 24), transcribed by year. Its fourth
# year ends in "Residencia", which the table of the practice field calls "Práctica Docente IV"; the year table's name
# is kept. The parenthetical descriptions of the two Geografía Ambiental units are left out.
plan_corrientes_geografia = _transcripto("fe95b88a946fc35c5aa2935c40bb37d7", [
    "Lectura y Escritura Académica;Introducción a las Ciencias Sociales;Historia de la Educación Argentina;"
    "Cartografía y Sensores Remotos;Geografía Ambiental I;Teoría y Epistemología de Geografía;"
    "Filosofía de la Educación;Práctica Docente I",
    "Didáctica General;Pedagogía;Estadística y Geo-informática;Sujetos del Aprendizaje;Geografía Ambiental II;"
    "Geografía Argentina I;Geografía de los Espacios Rurales y Urbanos;Geografía Social y de la Población;"
    "Idioma Extranjero (Inglés);Práctica Docente II;Tecnología de la Información y la Comunicación",
    "Tecnología de la Información y la Comunicación en la Enseñanza;Sociología de la Educación;"
    "Didáctica de la Geografía;Geografía Económica;Historia Social y Política Latinoamericana y Argentina;"
    "Geografía Argentina II;Geografía del NEA;Práctica Docente III;"
    "Nuevos temas y Nuevos Problemas en la Enseñanza de la Geografía;Espacios Geográficos Latinoamericanos",
    "Educación Sexual Integral;Geografía de los Espacios Mundiales Contemporáneos;Seminario de Geografía;"
    "Educación Ambiental;Nuevas Configuraciones Político-Territoriales;Residencia",
])
plan_corrientes_geografia.__name__ = "plan_corrientes_geografia"


# Corrientes, Tecnicatura Superior en Bibliotecología (the province's design, as its Dirección General de Nivel Superior
# publishes it): the table of 28 units by year, transcribed (its regimes read "Cuat 1º", which the generic reader of
# the province's tables does not take); every name must be said by the PDF.
plan_corrientes_bibliotecologia = _transcripto("2a1f490de768761b89c0c910c9d5fdbe", [
    "Ciudadanía y Espacio Publico;Fundamentos de la Bibliotecología y las Ciencias de la Información;Alfabetización Digital;"
    "Análisis y Producción de Textos;Fuentes y Unidades de Información;Inglés;Promoción y Animación de la Lectura;"
    "Servicios y Productos de Información;Práctica Profesional 1, en Bibliotecas Públicas y Populares",
    "Conservación de Recursos de Información;Identidad Diversidad y Desigualdades Socioculturales;Desarrollo de Colecciones;"
    "Organización de la Información;Organización del Conocimiento;"
    "Educación Social y la Dimensión Pedagógica de la Biblioteca Escolar;Economía y Trabajo;"
    "TIC en la Gestión de Sistemas y Servicios de Información;Práctica Profesional 2, en Bibliotecas Escolares",
    "Bases de Datos y Redes de Información;Metodología de la Investigación Social;"
    "Gestión de Bibliotecas y Unidades de Información;Análisis Documental y Resúmenes;Portugués;"
    "Estudios y Alfabetización de Usuarios de Información;Políticas y Legislación de Información para el Desarrollo Local;"
    "Recuperación de la Información;Sociedad de la Información y del Conocimiento;"
    "Práctica Profesional 3, en Bibliotecas Especiales y Especializadas",
])
plan_corrientes_bibliotecologia.__name__ = "plan_corrientes_bibliotecologia"


# Chaco, Profesorado Intercultural Bilingüe para la Educación Primaria (Res. 7628/14 M.E.C.C. y T., Annex I: the plan of
# the design approved by Res. 7590/14; title "Profesor/a Intercultural Bilingüe", four years), as Pampa del Indio's IES
# publishes it. A photographed scan: transcribed by eye, year by year, from its table ("Trabajo de Campo" runs in each
# of the first three years under the same name). The verifier's OCR says 32 of the 41 names; the nine whose rows wrap
# it reads interleaved with the next cells, so the plan stays DORMANT until the user accepts them (``sin_leer``).
_CHACO_EIB_SIN_LEER = (
    "Taller: Método y Técnicas de Recolección y Análisis de Información en Contextos Escolares de Educación "
    "Intercultural Bilingüe",
    "Taller: Las Instituciones Educativas en Contextos de Educación Intercultural Bilingüe",
    "Historia Argentina Latinoamericana y del Gran Chaco",
    "Didáctica de la Lengua QOM, WICHI, MOCOVI",
    "Taller: Programación de la Enseñanza y Gestión de la Clase en Instituciones Interculturales Bilingües",
    "Identidad e Interculturalidad en Contextos de Educación Intercultural Bilingüe",
    "Historia y Política de la Educación Latinoamericana, Argentina y Chaqueña",
    "Etnomatemática QOM o WICHI o MOCOVI",
    "Taller: Sistematización de Experiencias en Educación Intercultural Bilingüe",
)
plan_chaco_intercultural_bilingue = _transcripto("2c8aec21aee3ee543142c82c89185649", [
    "Pedagogía Intercultural Bilingüe;Alfabetización Académica;Didáctica General;Psicología Educacional;Matemática;"
    "Lengua QOM o WICHI o MOCOVI;Lengua y Literatura Española;Sujetos de la Educación Primaria;Ciencias Sociales;"
    "Taller: Método y Técnicas de Recolección y Análisis de Información en Contextos Escolares de Educación "
    "Intercultural Bilingüe;Taller: Las Instituciones Educativas en Contextos de Educación Intercultural Bilingüe;"
    "Trabajo de Campo",
    "Sociología de la Educación;Educación Tecnológica y TIC;Historia Argentina Latinoamericana y del Gran Chaco;"
    "Didáctica de la Lengua QOM, WICHI, MOCOVI;Didáctica de las Ciencias Sociales;Ciencias Naturales;"
    "Didáctica de la Lengua Española;Didáctica de la Matemática;Taller: Currículo y Organización Escolar;"
    "Taller: Programación de la Enseñanza y Gestión de la Clase en Instituciones Interculturales Bilingües;"
    "Trabajo de Campo",
    "Identidad e Interculturalidad en Contextos de Educación Intercultural Bilingüe;"
    "Historia y Política de la Educación Latinoamericana, Argentina y Chaqueña;"
    "Literatura y Literatura QOM o WICHI o Mocoví;Alfabetización Inicial;Didáctica de las Ciencias Naturales;"
    "Educación Física y su Didáctica;Etnomatemática QOM o WICHI o MOCOVI;"
    "Taller: Elaboración de Material Didáctico para la Educación Intercultural Bilingüe;"
    "Taller: Evaluación de los Aprendizajes;Trabajo de Campo",
    "Cultura y Cosmovisión;Formación Ética y Ciudadana;Sistema Educativo y Legislación Indígena;"
    "Educación Sexual Integral;Arte Indígena;Elaboración de Material;"
    "Taller: Sistematización de Experiencias en Educación Intercultural Bilingüe;Residencia",
])
plan_chaco_intercultural_bilingue.__name__ = "plan_chaco_intercultural_bilingue"


# Santa Fe, Profesorado de Educación Secundaria en Filosofía (Res. Ministerial 425/17, from the 2017 cohort). The
# resolution its normal school publishes leaves out its Annex (kept on a Drive folder); the same school's form for the
# plan "425/2017" names every unit under its year, as text, and the correlatives of Res. 893/17 agree. "UCCV:" heads
# a unit of variable content (its name follows); the optional unit and the institution's own unit are not named.
plan_santa_fe_filosofia = _transcripto("0d0c1022ba8c33c05105ca2f5168d571", [
    "Pedagogía;Sociología;Iniciación a la Lectura y Escritura Filosófica;Psicología y Educación;"
    "Introducción a la Filosofía;Lógica;Historia de la Filosofía Antigua;Griego;Práctica Docente I: Escenarios Educativos",
    "Didáctica y Currículum;Instituciones Educativas;Didáctica de la Filosofía I;Sujetos de la Educación Secundaria;"
    "Historia de la Filosofía Medieval;Latín;Antropología Filosófica;Teoría del Conocimiento;"
    "Práctica Docente II: La Institución Escolar",
    "Historia y Política de la Educación Argentina;Didáctica de la Filosofía II;Filosofía de la Educación;"
    "Historia de la Filosofía Moderna;Metafísica;Filosofía Política;Ética;"
    "Práctica Docente III: La Clase, los Procesos del Aprender y del Enseñar",
    "Metodología y Práctica de la Investigación;Filosofía de la Cultura;Educación Sexual Integral;"
    "Filosofía del Lenguaje;Historia del Pensamiento Argentino y Latinoamericano;"
    "Historia de la Filosofía Contemporánea;Epistemología;Estética;"
    "Práctica Docente IV: Residencia: El Rol Docente y su Práctica",
])


# A kept reading is filed under the reader's name: each transcription its own.
for _nombre, _lector in list(globals().items()):
    if callable(_lector) and hasattr(_lector, "huella"):
        _lector.__name__ = _nombre


# Santa Fe, ISP N° 16 "Dr. Bernardo A. Houssay": its own pages for the two orientations (Plan Decreto N° 260/03). The
# "Unidad de Definición Institucional" (E.D.I.) and the optional seminars are each institute's choice, so they are not
# here. Sordos names the studios of each workshop one by one; Ciegos is kept with the abbreviations the page uses.
plan_isp16_sordos = _transcripto_de_pagina([
    "Pedagogía;Teoría del Currículo y Didáctica;Psicología y Cultura del Alumno I;Introducción a la Educación Especial;"
    "Etiopatogenia de los Síndromes Auditivos;Audiología I;Lengua y Literatura I y su Didáctica;Expresión Corporal;"
    "Lengua de Señas Argentina I;Plástica;Taller de Docencia I",
    "Política e Historia Educativa Argentina;Organización y Gestión Institucional;Psicología y Cultura del Alumno II;"
    "Fonoarticulación I;Audiología II;Psicolingüística;Matemática I y su Didáctica;Lengua y Literatura II y su Didáctica;"
    "Didáctica de la Educ. Especial e Integración I;Gramática I y su Didáctica;Lengua de Señas Argentina II;"
    "Taller de Docencia II",
    "Filosofía;Ética Profesional;Fonoarticulación II;Música;Educación Física;Ciencias Sociales y su Didáctica;"
    "Ciencias Naturales y su Didáctica;Matemática II y su Didáctica;Didáctica de la Educ. Especial e Integración II;"
    "Gramática II y su Didáctica;Lengua de Señas Argentina III;Taller de Docencia III",
    "Metodología de la Investigación Educativa;Problemática del Mundo Contemporáneo;"
    "Formación Ética y Ciudadana y su Didáctica;Tecnología y su Didáctica;Seminario de Integración y Síntesis;"
    "Taller de Docencia IV",
])
plan_isp16_ciegos = _transcripto_de_pagina([
    "Pedagogía;Teoría del Currículo y Didáctica;Psicología y Cultura del Alumno I;Educación Especial;"
    "Neuroanatomía y Fisiología;Adapt. Curric I: Lengua – Braile I;Adapt. Curric II: Abaco – Matemática;"
    "Taller de Docencia I",
    "Política e Historia Educativa Argentina;Organización y Gestión Institucional;Psicología y Cultura del Alumno II;"
    "Problemática Psic. del Discapacitado Visual;Etiopat. de los Síndromes Visuales;"
    "T.C.E. I: Did. Esp, Braile II, Abaco II y R. Tifotecnología;Matemática II y su Didáctica;"
    "Lengua y Literatura II y su Didáctica;Taller de Expresión I: Música, Educ. Plástica y Educ. Física;"
    "Taller de Docencia II",
    "Filosofía;Ética Profesional;Psicomotricidad;Psicopatología;"
    "T.C.E. II: Est. Visual, Rehabilitación, Orientación y Movilidad;"
    "Taller de Expresión II: Música, Educ. Plástica y Educ. Física;"
    "M. Nat., Soc y Tec: Sociales, Naturales, Tecnológica y sus Didácticas;Taller de Docencia III",
    "Metodología de la Investigación Educativa;Problemática del Mundo Contemporáneo;Estimulación Temprana;"
    "Cs. Sociales II y su Didáctica;Cs. Naturales II y su Didáctica;Integración de Alumnos con N.E.E.;"
    "Formación Ética y Ciudadana y su Didáctica;Alumnos Discapacitados Visuales con Patologías Asociadas;"
    "Seminario de Integración y Síntesis;Taller de Docencia IV",
])


# Santa Fe, Profesorado de Arte en Artes Visuales con orientación en Producción (Res. 528/09): the plan its Instituto
# Superior de Formación Docente en Artes N° 5074 publishes by year on its INFoD site (the school's own "Unidad de
# Definición Institucional" is each one's, so it is not here). The Plano and Espacio spaces are one each: Dibujo/Pintura
# and Cerámica/Escultura are the studio the student takes within them.
plan_sfe_artes_visuales = _transcripto_de_pagina([
    "Pedagogía;Didáctica y Currículum;Psicología y Educación;Problemática de la Cultura Argentina y Latinoamericana;"
    "Forma y Color I;Lenguaje Visual I;Producción en el Plano I;Producción en el Espacio I;"
    "Problemática Histórica del Arte I;Práctica Docente I",
    "Historia Social y Política de la Educación Argentina;Antropología Sociocultural;Didáctica de las Artes Visuales I;"
    "Sujetos de la Educación I;Forma y Color II;Lenguaje Visual II;Producción en el Plano II;Producción en el Espacio II;"
    "Gráfica y Técnicas de Impresión I;Problemática Histórica del Arte II;Práctica Docente II",
    "Problemática Filosófica;Educación Sexual Integral;Didáctica de las Artes Visuales II;Sujetos de la Educación II;"
    "Lenguaje Visual III;Producción en el Plano III;Producción en el Espacio III;Gráfica y Técnicas de Impresión II;"
    "Problemática del Arte Argentino y Latinoamericano;Práctica Docente III",
    "Ética y Trabajo Docente;Prácticas Investigativas;Estética;Proyecto de Producción en el Plano;"
    "Proyecto de Producción en el Espacio;Gráfica y Técnicas de Impresión III;Tecnologías de la Imagen;"
    "Estéticas Contemporáneas;Práctica Docente IV",
])


# Buenos Aires, Profesorado (y Tecnicatura Superior) en Tecnologías de Equipos e Instalaciones Electromecánicas
# (Res. 4435/00, Annex I, as abc.gob.ar publishes it): the first year common to the four technology specialties and the
# specialty's second to fourth years, transcribed from the structure tables (their names are split by hyphens across the
# cells); the E.D.I. slots have no name and are left out. Every name must be said by the PDF.
plan_pba_tecnologias_electromecanicas = _transcripto("38cd7a93f59977ecc7b36a6c08e9e86c", [
    "Perspectiva Filosófico-Pedagógica I;Perspectiva Pedagógico-Didáctica I;Perspectiva Socio-Política;"
    "Psicología y Cultura en la Educación;Aplicaciones de la Matemática a la Tecnología I;"
    "Fundamentos Físicos de la Tecnología;Fundamentos Químicos de la Tecnología;Lenguaje Tecnológico I;"
    "Teoría e Historia Social de la Tecnología;Práctica Docente I",
    "Perspectiva Filosófico-Pedagógica II;Perspectiva Pedagógico-Didáctica II;"
    "Psicología y Cultura del Alumno de Educación Polimodal;Aplicaciones de la Matemática a la Tecnología II;"
    "Lenguaje Tecnológico II;Proyecto Tecnológico I;Electrotecnia y Electrónica;"
    "Tecnología de los Materiales Mecánicos, Ensayos y Procesamientos Mecánicos;Práctica Docente II",
    "Perspectiva Filosófico-Pedagógico-Didáctica;Perspectiva Político-Institucional;"
    "Economía y Gestión de la Producción;Proyecto Tecnológico II;"
    "Operación, Mantenimiento y Ensayo de Máquinas Térmicas;"
    "Tecnología de los Materiales Eléctricos, Máquinas Eléctricas y Ensayos;Sistemas Neumáticos y Oleohidráulicos;"
    "Resistencia y Cálculo de Elementos de Máquinas;Práctica Docente III",
    "Emprendimientos Productivos;Dispositivos de Accionamiento y Control;"
    "Ensayo y Mantenimiento de Equipos e Instalaciones de Servicios Auxiliares;Procesamiento Mecánico;"
    "Proyecto Tecnológico III;Centrales Eléctricas y Canalizaciones;Práctica Docente IV",
])
plan_pba_tecnologias_electromecanicas.__name__ = "plan_pba_tecnologias_electromecanicas"


# Misiones, technical degrees: designs the ministry's repository links, transcribed from their scanned tables by year.
# Higiene y Seguridad is Res. 448/17; Economía Social, 105/15; Bromatología, 362/22 (cohorts 2023 to 2026); Gestión
# Ambiental, 447/17; Seguridad Vial, 484/16. Telecomunicaciones (075/13) stays out: its file ends inside the third year.
plan_misiones_higiene_seguridad = _transcripto("a496127f7eaf0f9f4a68d08e6c8bdcb6", [
    "Administración de las Organizaciones;Psicología Laboral;Física I;Química I;Medios de Representación;"
    "Medicina del Trabajo I;Normas de Seguridad I;Derecho del Trabajo;Práctica Profesionalizante I",
    "Estadísticas;Física II;Química II;Inglés Técnico I;Ergonomía;Normas de Seguridad II;"
    "Higiene Laboral y Medio Ambiente I;Medicina de Trabajo II;Práctica Profesionalizante II",
    "Comunicación y Administración de Medios;Capacitación de Personal;Normas de Seguridad III;"
    "Higiene Laboral y Medio Ambiente II;Inglés Técnico II;Control de Contaminación;"
    "Práctica Profesionalizante III: Pasantías",
    # A vertical line of the scan crosses these five; read in the picture and accepted by the user (2026-12-26).
], sin_leer=("Administración de las Organizaciones", "Medicina del Trabajo I", "Práctica Profesionalizante II",
             "Comunicación y Administración de Medios", "Práctica Profesionalizante III: Pasantías"))
plan_misiones_higiene_seguridad.__name__ = "plan_misiones_higiene_seguridad"

plan_misiones_economia_social = _transcripto("e7ed8519bbfe38ea38030b48f36a44c3", [
    "Problemática Sociocultural y Antropológica;Lenguajes e Imaginarios Sociales;Informática Aplicada;"
    "Territorio y Desarrollo Local;Economía Social I;Práctica Profesionalizante I;Economía General;"
    "Problematización del mundo del Trabajo;Estadística Aplicada al Desarrollo local",
    "Economía Social II;Comunicación y Participación Social;Metodología de la Investigación Social;"
    "Taller de Programas y Proyectos;Procesos Productivos;Práctica Profesionalizante II;"
    "Medio Ambiente, Territorio y Desarrollo Sustentable;Procesos Latinoamericanos del Desarrollo",
    "Estado y Sociedad;Grupos, Organizaciones y Redes;Portugués;"
    "Gestión, Administración y Planeamiento Estratégico en y de las Organizaciones de la Economía Social;"
    "Práctica Profesionalizante III;Ética Profesional;Intercambios y Comercialización;Comunidades de Aprendizaje",
])
plan_misiones_economia_social.__name__ = "plan_misiones_economia_social"

plan_misiones_bromatologia = _transcripto("ff58082c63654d64c4616ffb5b7bc85e", [
    "Fundamentos de Química General;Química de los Alimentos;Legislación Alimentaria;Física Aplicada;"
    "Matemática Aplicada;Introducción a la Bromatología;Microbiología de los Alimentos;Práctica Profesionalizante I",
    "Tecnología de la Información y la Comunicación (TIC);Estadística Aplicada;Bioquímica de los Alimentos;"
    "Inspección y Control de Calidad de los Alimentos;Bromatología I;"
    "Seguridad e Higiene Industrial y del Medio Ambiente;Práctica Profesionalizante II;"
    "Laboratorio de Análisis de Alimentos I",
    "Lengua Extranjera: Portugués;Inclusión Educativa;Salud Pública;"
    "Organización y Gestión de Microemprendimientos Alimentarios;Bromatología II;Toxicología Alimentaria;"
    "Práctica Profesionalizante III;Laboratorio de Análisis de Alimentos II",
])
plan_misiones_bromatologia.__name__ = "plan_misiones_bromatologia"

plan_misiones_gestion_ambiental = _transcripto("2241fdaf63a2e5fadb945d8e4f43649b", [
    "Ecología General;Problemática Ambiental;Práctica Profesionalizante I;Matemática;Química General;TIC;"
    "Introducción a la Biología;Química Ambiental;Física;Portugués;Ciencias de la Tierra",
    "Gestión de los Recursos Naturales;Gestión Integral de los Residuos Sólidos Urbanos;"
    "Economía, Ambiente y Sociedad;Inglés;Derecho Ambiental;Sistemas de Gestión y Seguridad Ambiental;Estadística;"
    "Práctica Profesionalizante II",
    "Evaluación de Impacto Ambiental;Proyecto de Gestión Ambiental;Ordenamiento Territorial y Planificación Ambiental;"
    "Educación y Comunicación Ambiental;Ética Profesional;Práctica Profesionalizante III",
], sin_leer=("Práctica Profesionalizante I",))  # read in the scan; accepted by the user, 2026-12-26
plan_misiones_gestion_ambiental.__name__ = "plan_misiones_gestion_ambiental"

plan_misiones_seguridad_vial = _transcripto("698e440673536b106b998f6d98ca23bc", [
    "Primeros Auxilios Mecánicos;Primeros Auxilios Sanitarios;Ciudadanía y Seguridad Vial;Legislación de Tránsito;"
    "Dibujo Técnico;Defensa Civil;Comunicación Social;Lengua Portuguesa I;Psicología Aplicada a la Conducción;"
    "Prevención y Seguridad Vial",
    "Planeamiento Urbano y Tránsito I;Conducción del Automóvil;Historia Regional y Mercosur;Lengua Portuguesa II;"
    "Química;Física;Informática I;Rutas y Señalización;Verificación Vehicular",
    "Planeamiento Urbano y Tránsito II;Transporte de Sustancias Peligrosas;Educación Vial y Promoción Multimedial;"
    "Ambiente Urbano y Rural;Sociología, Ética y Deontología Profesional;Procedimientos Administrativos;"
    "Práctica Profesional;Planificación Estratégica de Educación y Seguridad Vial",
])
plan_misiones_seguridad_vial.__name__ = "plan_misiones_seguridad_vial"


def plan_formosa_listado(texto):
    """Formosa's list of a technical degree ("Año Materia Hr cat. total Hr cat. semanal Formato Período"), one unit a
    line. The "Espacio de Definición Institucional" is each institute's own and is left out."""
    filas = []
    for linea in texto.splitlines():
        m = re.match(r"\s*([1-4])\s+(\S.*?)\s+\d{2,3}\s+\d{1,2}\s+(?:Asignatura|Taller|Seminario|Laboratorio|Módulo)\b", linea)
        if m and "definición institucional" not in m[2].lower():
            filas.append((" ".join(m[2].split()), int(m[1])))
    return filas


# Buenos Aires, technical degrees of the arts schools: Res. 13253/99 (visual arts, from the province's catalogue of norms)
# and 13255/99 (acting). Their tables run the units side by side, so they are transcribed. Each "Espacio Institucional" and
# Ilustración's three "Espacios de Especialización" are each school's own and are left out.
plan_pba_actor = _transcripto("6c972c38a9b741c6d8e656e0e05758d8", [
    "Movimiento I;Voz I;Maquillaje I;Teatro y Literatura Dramática I;Teorías de la percepción y comunicación;"
    "Actuación I",
    "Movimiento II;Voz II;Maquillaje II;Escenografía;Teatro y Literatura Dramática II;"
    "Teorías y tendencias teatrales contemporáneas;Análisis del espectáculo;Actuación II",
    "Movimiento III;Voz III;Organización y gestión de espectáculos;Teatro y Literatura Dramática III;"
    "Arte, cultura y estética del mundo contemporáneo;Actuación III",
])
plan_pba_actor.__name__ = "plan_pba_actor"
plan_pba_actor.titulo, plan_pba_actor.anios = "Tecnicatura Superior", 3

plan_pba_diseno_grafico = _transcripto("fb63f51665b7a6bf01959a96aba759a5", [
    "Tipografía I;Gráfica asistida por Computadora I;Dibujo;Percepción Visual;Taller de Texto;"
    "Historia del Arte y el Diseño;Comunicación;Taller de Diseño I",
    "Tipografía II;Gráfica asistida por Computadora II;Tecnología I;Semiología de la Imagen;"
    "Historia del Diseño;Organización de las Instituciones;Taller de Diseño II",
    "Taller de Multimedia;Fotografía;Tecnología II;Sociología de la Comunicación;Etica y legislación;"
    "Taller de Diseño III y Proyecto",
])
plan_pba_diseno_grafico.__name__ = "plan_pba_diseno_grafico"
plan_pba_diseno_grafico.titulo, plan_pba_diseno_grafico.anios = "Tecnicatura Superior", 3

plan_pba_fotografia = _transcripto("fb63f51665b7a6bf01959a96aba759a5", [
    "Fotografía I;Tecnología I;Fotografía Digital I;Laboratorio Monocromo;Percepción Visual;"
    "Medios Audiovisuales I;Historia de la Fotografía y la Cultura I;Comunicación",
    "Fotografía II;Tecnología II;Fotografía Digital II;Luminotecnia;Semiología de la Imagen;"
    "Medios Audiovisuales II;Historia de la Fotografía y la Cultura II",
    "Fotografía III;Laboratorio Color;Taller de Preimpresión;Taller de Impresión;Iluminación aplicada;"
    "Taller de Texto;Medios Audiovisuales III;Historia de la Fotografía y la Cultura III;Etica y Legislación;"
    "Diseño y Fotografía",
    "Fotografía de Medio y Gran Formato;Fotografía en el área de prensa;Fotografía en área científica;"
    "Proyectos de fotografía;Arte, cultura y estética en el mundo contemporáneo",
])
plan_pba_fotografia.__name__ = "plan_pba_fotografia"
plan_pba_fotografia.titulo, plan_pba_fotografia.anios = "Tecnicatura Superior", 4

plan_pba_ilustrador = _transcripto("fb63f51665b7a6bf01959a96aba759a5", [
    "Dibujo I;Diseño Gráfico;Gráfica asistida por Computadora I;Técnicas Bidimensionales de Ilustración I;"
    "Percepción Visual;Taller de Texto;Historia del Arte y el Diseño;Comunicación;Taller de Ilustración I",
    "Dibujo II;Tecnología I;Gráfica asistida por Computadora II;Técnicas Bidimensionales de Ilustración II;"
    "Semiología de la Imagen;Taller de Sonido;Historia de la Ilustración;Taller de Ilustración II",
    "Dibujo III;Fotografía;Imagen Digital;Técnicas tridimensionales de Ilustración;"
    "Sociología de la Comunicación;Etica y legislación;Taller de Ilustración III",
    "Taller de Ilustración aplicada;Arte, cultura y estética en el mundo contemporáneo",
])
plan_pba_ilustrador.__name__ = "plan_pba_ilustrador"
plan_pba_ilustrador.titulo, plan_pba_ilustrador.anios = "Tecnicatura Superior", 4

# Res. 3100/00, annex III: three years of its own. The one-year "Formación Básica" (annex I) is an entry requirement
# shared by all the stage-design careers, not a year of this one: that is why its units start at "II".
plan_pba_escenografo = _transcripto("2a2ecaf77cfa075ef16f388bf457e209", [
    "Dibujo, Pintura y Composición Escenográfica II;Escenografía II;Iluminación I;Arte y Arquitectura II;Música;"
    "Historia del Traje II;Fundamentos del Diseño II;Teorías y tendencias teatrales contemporáneas;"
    "Teatro y Literatura Dramática II",
    "Dibujo, Pintura y Composición Escenográfica III;Escenografía III;Iluminación II;Arte y Arquitectura III;Cine;"
    "Historia del Traje III;Análisis del Espectáculo;Teatro y Literatura Dramática III",
    "Producción;Vestuario I;Escenografía y Realización;Escenotecnia;Iluminación;Vestuario II;Escenografía",
], sin_leer=("Arte y Arquitectura II", "Dibujo, Pintura y Composición Escenográfica III"))  # accepted by the user, 2026-12-26
plan_pba_escenografo.__name__ = "plan_pba_escenografo"
plan_pba_escenografo.titulo, plan_pba_escenografo.anios = "Tecnicatura Superior", 3

# Res. 283/03. Fourth year's three workshops are "Práctica Profesional IV (Taller Principal)", etc. in the scan.
plan_pba_realizador = _transcripto("d947ce8e35fa6c614c0fad2908abd881", [
    "Lenguaje Visual I;Historia del Arte I;Perspectiva Filosófica;Dibujo I;Pintura I;Escultura I;Grabado I",
    "Lenguaje Visual II;Historia del Arte II;Teorías de la Percepción y la Comunicación;Dibujo II;Pintura II;"
    "Escultura II;Grabado II",
    "Medios Audiovisuales;Historia del Arte III y Proyecto de Análisis;Dibujo III;Pintura III;Escultura III;"
    "Grabado III;Proyecto",
    "Arte, Cultura y Estética del Mundo Contemporáneo;Dibujo IV;Taller Principal;Taller Complementario I;"
    "Taller Complementario II",
], sin_leer=("Taller Principal", "Taller Complementario I", "Taller Complementario II"))  # the user's yes, 2026-12-26
plan_pba_realizador.__name__ = "plan_pba_realizador"
plan_pba_realizador.titulo, plan_pba_realizador.anios = "Tecnicatura Superior", 4

plan_pba_ceramista = _transcripto("fb63f51665b7a6bf01959a96aba759a5", [
    "Dibujo;Química Aplicada;Alfarería;Moldería I;Lenguaje Visual I;Historia del Arte I;Cerámica",
    "Proyecto y Diseño Cerámico I;Tecnología aplicada a la Cerámica I;Moldería II;Lenguaje Visual II;"
    "Teoría de la Percepción y la Comunicación;Historia del Arte II;Cerámica y Alfarería",
    "Proyecto y Diseño Cerámico II;Tecnología aplicada a la Cerámica II;"
    "Artes, culturas y estéticas en el mundo contemporáneo;Historia de la Cerámica y Proyecto de análisis;"
    "Cerámica – Moldería – Alfarería",
])
plan_pba_ceramista.__name__ = "plan_pba_ceramista"
plan_pba_ceramista.titulo, plan_pba_ceramista.anios = "Tecnicatura Superior", 3

plan_pba_vitralista = _transcripto("fb63f51665b7a6bf01959a96aba759a5", [
    "Dibujo;Química Aplicada;Esmaltes sobre Vidrio;Lenguaje Visual I;Historia del Arte I;Vitral I",
    "Proyecto y Diseño del Vitral I;Tecnología Aplicada al Vitral I;Termomoldeado del Vidrio;"
    "Lenguaje Visual II;Teoría de la Percepción y la Comunicación;Historia del Arte II;Vitral II",
    "Proyecto y Diseño del Vitral II;Tecnología Aplicada al Vitral II;Escultura en Vidrio;"
    "Artes, culturas y estéticas contemporáneas;Historia del Arte III;Vitral III",
])
plan_pba_vitralista.__name__ = "plan_pba_vitralista"
plan_pba_vitralista.titulo, plan_pba_vitralista.anios = "Tecnicatura Superior", 3

# Res. 13235/99, the music technical degrees (four years), read from the annexes the Conservatorio de Bahía Blanca publishes.
plan_pba_instrumentista_superior = _transcripto("75d7ab59ced88ad054ef528a7ad6f026", [
    "Instrumento I;Instrumento armónico;Conjunto de Cámara I;Espacio Institucional alternativo I;"
    "Taller de Trabajo Corporal;Elementos Técnicos de la Música I;Historia de la Música I",
    "Instrumento II;Conjunto de Cámara II;Espacio Institucional Alternativo II;Taller de Música Popular;"
    "Elementos Técnicos de la Música II;Historia de la Música II",
    "Instrumento III;Conjunto de Cámara III;Acústica;Técnicas de Improvisación;"
    "Elementos Técnicos de la Música III;Historia de la Música III",
    "Instrumento IV;Conjunto de Cámara IV;Medios Electroacústicos;Elementos Técnicos de la Música IV;"
    "Historia de la Música Argentina y Latinoamericana;Literatura;Artes Visuales",
])
plan_pba_instrumentista_superior.__name__ = "plan_pba_instrumentista_superior"
plan_pba_instrumentista_superior.titulo, plan_pba_instrumentista_superior.anios = "Tecnicatura Superior", 4

plan_pba_cantante_superior = _transcripto("d94ada322d4352f14195dfb172d187e1", [
    "Canto I;Instrumento armónico;Conjunto de Cámara I;Repertorio I;Práctica Escénica I;"
    "Elementos Técnicos de la Música I;Historia de la Música I",
    "Canto II;Conjunto de Cámara II;Repertorio II;Práctica Escénica II;Elementos Técnicos de la Música II;"
    "Taller o Seminario",
    "Canto III;Conjunto de Cámara III;Repertorio III;Acústica;Elementos Técnicos de la Música III;"
    "Historia de la Música III",
    "Canto IV;Repertorio IV;Conjunto de Cámara IV;Medios Electroacústicos;Elementos Técnicos de la Música IV;"
    "Historia de la Música Argentina y Latinoamericana;Literatura;Artes Visuales",
])
plan_pba_cantante_superior.__name__ = "plan_pba_cantante_superior"
plan_pba_cantante_superior.titulo, plan_pba_cantante_superior.anios = "Tecnicatura Superior", 4

plan_pba_musica_popular = _transcripto("308390d09ff96169da9da2e7dd39ee0f", [
    "Instrumento – Canto I (género);Instrumento – Canto I (género complementario 1);"
    "Instrumento – Canto I (género complementario 2);Instrumento armónico I;"
    "Práctica de Conjunto vocal e instrumental;Taller de Trabajo Corporal;Elementos Técnicos de la Música I;"
    "Historia de la Música I",
    "Instrumento – Canto II;Instrumento armónico II;Práctica de Conjunto del género I;"
    "Elementos Técnicos del Género I;Historia de la Música II",
    "Instrumento Canto III;Práctica de Conjunto del Género II;Acústica;Elementos Técnicos del Género II;"
    "Historia del Género;Música Latinoamericana I",
    "Instrumento – Canto de Género IV;Práctica de Conjunto del Género III;Medios Electroacústicos;"
    "Arreglos Vocales e Instrumentales;Elementos Técnicos del Género III;Música Latinoamericana II;"
    "Medios Audiovisuales",
])
plan_pba_musica_popular.__name__ = "plan_pba_musica_popular"
plan_pba_musica_popular.titulo, plan_pba_musica_popular.anios = "Tecnicatura Superior", 4


# Chaco, Profesorado de Educación Especial con Orientación en Discapacidad Intelectual (Res. 7629/14 M.E.C.C. y T.,
# Annex I: the plan of the design approved by Res. 7591/14), as San Fernando Rey's IES publishes it: its 37 units by
# year, transcribed (the table's field column cuts several names in two); every name must be said by the PDF.
plan_chaco_especial_intelectual = _transcripto("cc87a9816a7c0960299e2bb331c35bf2", [
    "Pedagogía;Alfabetización Académica;Didáctica General;Neurociencia y Aprendizaje;Sujetos de la Educación Especial;"
    "Problemática Contemporánea de la Educación Especial;Lengua y Literatura;Matemática;Práctica Docente I",
    "Psicología Educacional;Filosofía;Tecnología de la Información y de la Comunicación en Educación;"
    "Cultura y Lengua Originarias;Matemática y su Didáctica;Lengua y Literatura y su Didáctica;Educación Psicomotriz;"
    "Alfabetización Inicial;Desarrollo del Lenguaje;Diversidad Funcional;Práctica Docente II",
    "Sociología de la Educación;Historia y Política de la Educación Latinoamericana, Argentina y Chaqueña;"
    "Ciencias Sociales y su Didáctica;Ciencias Naturales y su Didáctica;Abordaje Pedagógico I;TIC en Educación Especial;"
    "Educación Sexual Integral (ESI);Práctica Docente III",
    "Formación en Derechos Humanos, Ética y Ciudadanía;Educación Rural;Arte en Educación Especial I: Artes Visuales;"
    "Arte en Educación Especial II: Expresión Corporal y Musical;"
    "Detección de Barreras al Aprendizaje y la Participación;Subjetividad y Discapacidad;Abordaje Pedagógico II;"
    "Formación Pre Profesional y Ocupacional;Residencia",
])
plan_chaco_especial_intelectual.__name__ = "plan_chaco_especial_intelectual"


# Corrientes, Profesorado de Educación Física (R.M. 2614/15, which the ISEF "Antonio A. Álvarez" and Bella Vista's
# institute both name as their plan; the design on mec.gob.ar is the earlier one, of 2010): the 35 units by year of the
# annex of correlatives the ISEF publishes as text, the same as the resolution's tables, which its page of the plan
# gives as pictures. The two "E.D.I." of fourth year are each institute's own pick and are left out.
plan_corrientes_educacion_fisica = _transcripto("d310bb4b8047bc152c6529c9967c544f", [
    "Pedagogía;Didáctica General;Lectura y Escritura Académica;Anatomía Funcional y Biomotricidad;"
    "Prácticas Gimnásticas y Expresivas;Juego y Recreación;Deporte Individual (Atletismo);Deportes Colectivos I;"
    "Práctica Docente I",
    "Psicología Educacional;Historia Latinoamericana y Argentina;TIC;Didáctica Específica I (N Inicial y Primaria);"
    "Sujeto de la Educación (Inicial y Primaria);Fisiología y Motricidad;Deportes Colectivos II;"
    "Historia e Investigación en la Educ. Física;Práctica Docente II",
    "Filosofía de la Educación;Historia y Política de la Educación Argentina;TIC en la Enseñanza;"
    "Didáctica Específica II (N. Secundario);Sujeto de la Educación (Nivel Secundario);Sociología de la Educación;"
    "Prácticas Acuáticas;Deportes Colectivos III (Fútbol, Rugby, Softbol);Prácticas en Ambientes Naturales I;"
    "Práctica Docente III",
    "Práctica en Ambientes Naturales II;Educ. Física en la Educ. Especial;Teoría del Entrenamiento I;"
    "Cs. de la Salud y ESI;Teoría del Entrenamiento II;Ética y Ciudadanía;Residencia Docente",
])
plan_corrientes_educacion_fisica.__name__ = "plan_corrientes_educacion_fisica"


# Salta, Profesorado de Inglés (Res. 1219/19): the 34 units by year of the annex of correlatives (Disposición Conjunta
# 129 y 143/2019), a cleaner scan than the design's own, read by eye; the "EDI" of fourth year is left out. The verifier's
# OCR breaks nine names over the lines of their narrow cells, so the plan stays DORMANT until the user accepts them
# (``sin_leer``): Gramática Inglesa I; Práctica Docente I, III and IV; Lengua Inglesa III and IV; the two Didáctica
# Especial; Historia de la Cultura II.
plan_salta_ingles = _transcripto("35e789bf8573989f2cb7cb6689f47838", [
    "Pedagogía;Psicología Educacional;Didáctica General;Lectura y Escritura Académica en Lengua Castellana;"
    "Lengua Inglesa I;Gramática Inglesa I;Fonética Inglesa;Práctica Docente I: Contexto, Comunidad y Escuela",
    "Historia Argentina y Latinoamericana;Sociología de la Educación;"
    "Tecnologías de la Información y de la Comunicación (TIC);Lengua Inglesa II;Gramática Inglesa II;"
    "Fonética Inglesa II;Sujetos de la Educación;Producción de Textos;"
    "Práctica Docente II: Gestión Institucional, Currículum y Enseñanza",
    "Historia y Política de la Educación Argentina;Educación Sexual Integral;Filosofía;Historia de la Cultura I;"
    "Lengua Inglesa III;Literatura de la Lengua Inglesa I;Lingüística;"
    "Didáctica Especial de la Lengua Inglesa en el Nivel Inicial y Educación Primaria;"
    "Didáctica Especial de la Lengua Inglesa en el Nivel Secundario y Modalidades;"
    "Práctica Docente III: Práctica y Residencia en el Nivel Inicial y Primario",
    "Ética y Deontología de la Profesión Docente;Inclusión Educativa;Historia de la Cultura II;Lengua Inglesa IV;"
    "Literatura de la Lengua Inglesa II;Análisis del Discurso;"
    "Práctica Docente IV: Residencia Pedagógica en el Nivel Secundario",
])
plan_salta_ingles.__name__ = "plan_salta_ingles"


# Catamarca, Profesorado de Música (DCJ 2014, 4160 class hours in four years): the 39 units of its "Estructura curricular por
# año de estudios", whose tables break the names over several lines; the "EDI" of first year is left out. The table repeats
# "Instrumento Principal (1)" and "Instrumento Complementario (2)" every year: they carry the number (I to IV, I to III)
# that the sheet of each one gives them. The optional units (Música Vocal, Creación Musical, Producción Final) go once.
plan_catamarca_musica = _transcripto("4a6f5a61ce45c35cf254ce8a9ca46fc9", [
    "Pedagogía;Psicología Educacional;Instrumento Principal I;Instrumento Complementario I;Lenguaje Musical;"
    "Formación Vocal y Canto;Prácticas instrumentales en conjuntos convencionales y no convencionales;"
    "Práctica de producción musical I;Música y contextos I;Escuela y Comunidad",
    "Didáctica General;Sociología de la Educación;Sujeto de educación inicial, primaria y secundaria;"
    "Instrumento Principal II;Instrumento Complementario II;Conjunto vocal - Conjunto Instrumental;"
    "Música y contextos II;Didáctica de la Música I;Práctica de producción musical II;Institución Escolar;"
    "Programación Curricular",
    "Historia y Política de la Educación Argentina;Filosofía de la Educación;Instrumento Principal III;"
    "Instrumento Complementario III;Música y contexto III;Música Vocal I;Didáctica de la Música II;"
    "Prácticas de Producción Musical III;Prácticas de Enseñanza",
    "Ética Profesional;Tecnología de la Información y la Comunicación;Instrumento Principal IV;"
    "Didáctica de la música para sujetos con N. E. E.;Creación Musical;Tecnología musical básica;Producción Final;"
    "Práctica Docente y Residencia;Música Vocal II",
])
plan_catamarca_musica.__name__ = "plan_catamarca_musica"


# Neuquén, Profesorado de Música: the province's Plan N° 662 (in force since 2017), which the five music schools that
# give the career follow (the ESMN and its Zapala annex, Zapala's, Chos Malal's and San Martín de los Andes' schools).
# Transcribed from the Consejo Provincial de Educación's plan (60 spaces in four years), as the Zapala school's INFoD
# page names them; the two optional seminars of the fourth year are one space each.
plan_neuquen_musica_662 = _transcripto_de_pagina([
    "Audioperceptiva I;Instrumento Armónico I (Piano o Guitarra);Instrumento Armónico Popular I (Piano o Guitarra);"
    "Canto I;Flauta Dulce/Aerófonos Andinos y Ensamble;Instrumento Popular de Percusión y Ensamble;Expresión Corporal;"
    "Informática y Nuevos Medios I;Didáctica General;Taller de Lectura, Escritura y Oralidad;"
    "Taller de Práctica Institucional y Construcción de la Identidad Profesional;Psicología General;Pedagogía General;"
    "Sujeto del Aprendizaje I;Historia Argentina Contemporánea",
    "Audioperceptiva II;Elementos de Análisis Musical I;Instrumento Armónico II (Piano o Guitarra);"
    "Instrumento Armónico Popular II (Piano o Guitarra);Canto II;Coro;Historia de la Música I;"
    "Informática y Nuevos Medios II;Expresión Teatral;"
    "Taller de Práctica Docente y Construcción de la Identidad Profesional I;Sujeto del Aprendizaje II;"
    "Didáctica de la Música para Nivel Inicial;Historia Social de la Educación;Didáctica de la Música para Nivel Primario",
    "Elementos de Análisis Musical II;Instrumento Armónico III (Piano o Guitarra);Danzas Folklóricas;"
    "Instrumento Popular Complementario I;Canto III;Instrumento de Rock / Jazz;Dirección Coral;Historia de la Música II;"
    "Taller de Práctica Docente y Construcción de la Identidad Profesional II;Instituciones Educativas;"
    "Didáctica de la Música para Nivel Medio;Praxis y Elementos Técnicos en la Música Popular I (Latinoamericana);"
    "Sociología de la Educación;Ensamble con Orientación Popular I (Latinoamericana);Filosofía de la Educación",
    "Canto IV;Técnicas de Improvisación;Elementos de Análisis Musical III;"
    "Metodología de la Investigación con fines Educativos y Artísticos;Instrumento Popular Complementario II;"
    "Historia Social del Arte;Residencia en Nivel Inicial;Praxis y Elementos Técnicos en la Música Popular II (Tango / Rock);"
    "Taller de la Práctica Vocal Instrumental y de Recursos Musicales para Nivel Inicial y Primario;"
    "Residencia en Nivel Primario;Estéticas Contemporáneas;Residencia en Nivel Medio;Seminario optativo;"
    "Ensamble con Orientación Popular II (Tango / Rock);"
    "Taller de la Práctica Vocal Instrumental y de Recursos Musicales para Nivel Medio;Seminario Taller",
])
plan_neuquen_musica_662.__name__ = "plan_neuquen_musica_662"


# Salta, Profesorados de Educación Secundaria en Física (Res. 2290/14), Química (Res. 511/14) and Biología (Res. 510/14):
# the scanned designs of the province's DGES, whose "Estructura curricular" tables (one per year, numbered 1 to 40) the
# OCR breaks; transcribed by eye and checked against each unit's sheet ("Denominación"). The three share the general
# training and the first three Prácticas. Química's "E.D.I." of fourth year is left out (each institute's own); Física's
# "Unidad Variable Complementaria" is one unit whose content the institute picks among four.
_SALTA_GENERAL = [
    "Pedagogía;Didáctica General;Psicología Educacional;Lectura y Escritura Académica",
    "Sociología de la Educación;Historia Argentina y Latinoamericana;Tecnologías de la Información y la Comunicación",
    "Historia y Política de la Educación Argentina;Filosofía;Inclusión Educativa en el Nivel Secundario",
    "Formación Ética y Ciudadana;Educación Sexual Integral",
]
_SALTA_PRACTICAS = ["Práctica Docente I: Contexto, Comunidad y Escuela",
                    "Práctica Docente II: Gestión Institucional, Currículum y Enseñanza",
                    "Práctica Docente III: Prácticas de Enseñanza"]


def _salta_secundaria(huella, especificos):
    return _transcripto(huella, [_SALTA_GENERAL[i] + ";" + especificos[i] + (";" + _SALTA_PRACTICAS[i] if i < 3 else "")
                                 for i in range(4)])


plan_salta_fisica = _salta_secundaria("5a7016dde700e6410ce0c41ca0a7e729", [
    "Física I;Matemática I;Introducción a la Química;Álgebra y Geometría Analítica",
    "Sujetos de la Educación Secundaria;Matemática II;Didáctica Especial de la Física;Biología General;Física II",
    "Física III;Química Orgánica y Biológica;Física Experimental I;Fisicoquímica I;"
    "Problemática de la Enseñanza de la Física en la Escuela Secundaria;Probabilidad y Estadística",
    "Historia y Epistemología de la Física;Astrofísica;Física Experimental II;Física IV;Unidad Variable Complementaria;"
    "Fisicoquímica II;Práctica Docente IV: Residencia",
])
plan_salta_fisica.__name__ = "plan_salta_fisica"

plan_salta_quimica = _salta_secundaria("fd8df45ceb2115f97e5eb75cbc13d8aa", [
    "Fundamentos de Química General I;Fundamentos de Química General II;Matemática;Laboratorio I",
    "Sujetos de la Educación Secundaria;Química Inorgánica;Química Orgánica I;Didáctica Especial de la Química;Física;"
    "Laboratorio II",
    "Química Analítica;Química Biológica;Fisicoquímica;Biología;Química Orgánica II;Geología",
    "Problemática de la Enseñanza de la Química en la Escuela;Química Industrial;Química Ambiental y Salud;"
    "Química de los Alimentos;Investigación Científica en el Contexto Escolar;Estadística;"
    "Historia y Epistemología de la Química;Práctica Docente IV: Residencia en el Nivel Secundario",
])
plan_salta_quimica.__name__ = "plan_salta_quimica"

plan_salta_biologia = _salta_secundaria("fabcbcd89e05a99957ad5b552395a6b9", [
    "Biología General;Matemática y Estadística;Química General;Física Aplicada a la Biología",
    "Sujetos de la Educación;Morfología y Diversidad Vegetal;Ciencias de la Tierra;Química Orgánica y Biológica;"
    "Didáctica de la Biología y las Ciencias Naturales",
    "Morfología y Diversidad Animal;Genética;Biología Celular y Molecular;Microbiología y Micología;Fisiología Vegetal",
    "Problemáticas de la Enseñanza de la Biología;Evolución;Ecología y Etología;Fisiología Humana y Animal;"
    "Educación Sanitaria y Ambiental;Investigación Científica en el Contexto Escolar;"
    "Epistemología de las Ciencias Naturales e Historia de la Biología;Práctica Docente IV: Residencia en el Nivel Secundario",
])
plan_salta_biologia.__name__ = "plan_salta_biologia"


# Santiago del Estero, Profesorado de Educación Secundaria en Inglés: ISFD 1's page of the plan gives its four years as
# pictures (one per year, 33 units numbered in order), the same page layout as its rural Primaria.
plan_sgo_ingles_isfd1 = _transcripto_de_imagenes_de_pagina(
    [("1_de_ingles.jpg", "f770e1811cbf49d7c81670f34eb137e0"), ("2_de_ingles.jpg", "1cbafad3c8f9f4753234c996b7842e04"),
     ("3_de_ingles.jpg", "b1cb718c10ed612b04359ea324cbebb4"), ("4_de_ingles.jpg", "55cded6c8620bc007773aa4411f7e5d1")],
    [
        "Pedagogía;Psicología Educacional;Alfabetización Académica;Historia Argentina y Latinoamericana;"
        "Historia de la educación y política educacional argentina;"
        "Práctica I: La Institución Educativa, aproximaciones desde un enfoque investigativo;"
        "Prácticas discursivas en inglés I;Gramática inglesa I;Fonética y Fonología I",
        "Sociología de la Educación;Tecnología de la Información y la Comunicación;Didáctica General;"
        "Práctica II: Currículum, Sujetos y Contextos, Aproximaciones desde un enfoque investigativo;"
        "Prácticas discursivas en inglés II;Gramática inglesa II;Fonética y Fonología II;Sujetos del aprendizaje",
        "Filosofía;Integración e Inclusión Educativa;"
        "Práctica III: Programación Didáctica y Gestión de Micro-experiencias de enseñanza para Nivel Primario y Secundario;"
        "Prácticas discursivas en inglés III;Lingüística general;Análisis del discurso;"
        "Literatura de pueblos de habla inglesa I;Didáctica de la enseñanza del inglés;"
        "Estudios socioculturales de los pueblos de habla inglesa",
        "Formación Ética y Ciudadana;Educación Sexual Integral;"
        "Residencia y Sistematización de Exp. Diseño, enseñanza y evaluación;Prácticas discursivas en inglés IV;"
        "Literatura de pueblos de habla inglesa II;Psicolingüística;Sociolingüística",
    ])
plan_sgo_ingles_isfd1.__name__ = "plan_sgo_ingles_isfd1"
plan_sgo_ingles_isfd1.base = "https://isfd1-sgo.infd.edu.ar/sitio/plan-de-estudios/"

# The private Instituto San José of Santiago publishes its own Inglés plan as text: 33 numbered units (the subjects of
# learning and the didactics split in two, Lingüística I and II) plus Teología I to IV, one a year. Its "DI" spaces,
# the institute's own definition, stay out.
plan_sgo_ingles_san_jose = _transcripto_de_pagina([
    "Pedagogía;Psicología educacional;Alfabetización Académica;Historia Argentina y Latinoamericana;"
    "Historia de la educación y pol. educ. argentina;Práctica I;Prácticas discursivas en Inglés I;Gramática Inglesa I;"
    "Fonética y Fonología I;Teología I",
    "Sociología de la educación;Tecnología de la Información y la Comunicación;Didáctica General;Práctica II;"
    "Prácticas Discursivas en Inglés II;Gramática Inglesa II;Fonética y Fonología II;Sujetos del aprendizaje I;"
    "Sujetos del aprendizaje II;Teología II",
    "Filosofía;Integración e Inclusión educativa;Práctica III;Prácticas discursivas en Inglés III;Lingüística I;"
    "Literatura de pueblos de habla inglesa I;Didáctica de la enseñanza del inglés I;"
    "Didáctica de la enseñanza del inglés II;Estudios sociológicos de los pueblos de habla inglesa;Teología III",
    "Educación Sexual Integral;Formación Ética y Ciudadana;Residencia y Sistematización de experiencias;"
    "Prácticas discursivas en Inglés IV;Literatura de pueblos de habla inglesa II;Lingüística II;Teología IV",
])
plan_sgo_ingles_san_jose.__name__ = "plan_sgo_ingles_san_jose"
