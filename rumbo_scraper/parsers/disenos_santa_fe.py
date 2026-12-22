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


# A kept reading is filed under the reader's name: each transcription its own.
for _nombre, _lector in list(globals().items()):
    if callable(_lector) and hasattr(_lector, "huella"):
        _lector.__name__ = _nombre
