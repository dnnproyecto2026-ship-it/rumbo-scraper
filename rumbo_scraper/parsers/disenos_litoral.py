"""Readers for designs of the littoral provinces."""
import csv, io, re, subprocess, tempfile, unicodedata
from pathlib import Path

from PIL import Image

from rumbo_scraper.parsers import planes_sitios
from rumbo_scraper.parsers.sin_rayas import sin_rayas

DEPURAR = False

def _tsv(png: str) -> list[list[dict]]:
    salida = subprocess.run(["tesseract", png, "-", "-l", "spa", "--psm", "6", "tsv"],
                            capture_output=True, text=True).stdout
    lineas: dict = {}
    for f in csv.DictReader(io.StringIO(salida), delimiter="\t", quoting=csv.QUOTE_NONE):
        if f["level"] == "5" and (f["text"] or "").strip():
            lineas.setdefault((f["block_num"], f["par_num"], f["line_num"]), []).append(f)
    return list(lineas.values())


def _plano(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return " ".join(re.findall(r"[a-z]+", "".join(c for c in t if unicodedata.category(c) != "Mn")))


def _cotejada(ruta: str, titulo: str, tabla: str) -> list[tuple[str, int]]:
    """A table of a scanned design, written down from its page image (name and year, a line each) and given only as far
    as the OCR of that same file confirms it: the document's title is read, every name is found on the table's pages and
    no row the OCR reads whole puts a unit in another year. Any other file reads as nothing."""
    from rapidfuzz import fuzz

    paginas = subprocess.run(["pdftotext", "-layout", ruta, "-"], capture_output=True, text=True).stdout.split("")
    if _plano(titulo) not in _plano(" ".join(paginas[:6])):
        return []
    donde = [i + 1 for i, p in enumerate(paginas)
             if re.search(r"(?i)estructura curricular por camp\w+ de formaci", p) and re.search(r"(?i)a continua", p) and "....." not in p]
    if not donde:
        return []
    materias = [(l.rsplit("=", 1)[0].strip(), int(l.rsplit("=", 1)[1])) for l in tabla.strip().splitlines()]
    lineas, filas = [], []
    for dpi in (300, 400):
        for pagina in (donde[0], donde[0] + 1):
            with tempfile.TemporaryDirectory() as d:
                subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", "-singlefile", "-f", str(pagina), "-l",
                                str(pagina), ruta, f"{d}/p"], check=True, capture_output=True)
                sin_rayas(Image.open(f"{d}/p.png"), int(110 * dpi / 300)).save(f"{d}/x.png")
                leidas = [" ".join(w["text"] for w in l) for l in _tsv(f"{d}/x.png")]
        # (both pages' lines, and each with the next: a wrapped name)
            lineas += [_plano(l) for l in leidas] + [_plano(a + " " + b) for a, b in zip(leidas, leidas[1:])]
            for l in leidas:
                m = re.match(r"^(.*?)\s([123])\s+\W{0,3}\s*(?:Anual|Cuatr)", l)
                if m:
                    filas.append((_plano(m.group(1)), int(m.group(2))))
    for nombre, anio in materias:
        clave = _plano(re.sub(r" I{1,3}$", "", nombre))
        if not any(fuzz.partial_ratio(clave, l) >= 82 and len(l) >= len(clave) * .8 for l in lineas):
            if DEPURAR: print("no hallada", nombre, max(fuzz.partial_ratio(clave, l) for l in lineas))
            return []
        propias = [a for n, a in filas if n.endswith(_plano(nombre)) and len(n) - len(_plano(nombre)) < 8]
        # (the OCR drops a stroke of a numeral: any year of its numbered family)
        base = re.sub(r" I{1,3}$", "", nombre)
        familia = {a for n, a in materias if re.sub(r" I{1,3}$", "", n) == base}
        if propias and not familia.intersection(propias):
            if DEPURAR: print("año", nombre, anio, propias)
            return []
    return materias


_SOFTWARE_SFE = """
Comunicación=1
Unidad de Definición Institucional I=1
Matemática=1
Inglés Técnico I=1
Administración=1
Tecnología de la Información=1
Lógica y Estructura de Datos=1
Ingeniería de Software I=1
Sistemas Operativos=1
Problemáticas Socio Contemporáneas=2
Unidad de Definición Institucional II=2
Inglés Técnico II=2
Innovación y Desarrollo Emprendedor=2
Estadística=2
Programación I=2
Ingeniería de Software II=2
Bases de Datos I=2
Práctica Profesionalizante I=2
Ética y Responsabilidad Social=3
Derecho y Legislación Laboral=3
Redes y Comunicación=3
Programación II=3
Gestión de Proyectos de Software=3
Bases de Datos II=3
Práctica Profesionalizante II=3
"""

_ENFERMERIA_SFE = """
Comunicación=1
Unidad de Definición Institucional I=1
Salud Pública=1
Biología Humana I=1
Sujeto, Cultura y Sociedad I=1
Fundamentos del Cuidado en Enfermería=1
Cuidados de Enfermería en la Comunidad y en la Familia=1
Práctica Profesionalizante I=1
Problemáticas Socio Contemporáneas=2
Unidad de Definición Institucional II=2
Informática en Salud=2
Sujeto, Cultura y Sociedad II=2
Biología Humana II=2
Bioseguridad y Medio Ambiente en el Trabajo=2
Farmacología en Enfermería=2
Cuidados de Enfermería a los Adultos y a los Adultos Mayores=2
Práctica Profesionalizante II=2
Ética y Responsabilidad Social=3
Derecho y Legislación Laboral=3
Inglés Técnico=3
Organización y Gestión en Instituciones de Salud=3
Investigación en Enfermería=3
Cuidados de Enfermería en Salud Mental=3
Cuidados de Enfermería al Niño y al Adolescente=3
Práctica Profesionalizante III=3
"""

_LOGISTICA_SFE = """
Comunicación=1
Unidad de Definición Institucional I=1
Matemática y Estadística=1
Informática=1
Economía=1
Contabilidad=1
Física=1
Gestión de Seguridad, Salud Ocupacional y Medio Ambiente=1
Gestión de Abastecimiento e Inventarios=1
Inglés Técnico=1
Problemáticas Socio Contemporáneas=2
Unidad de Definición Institucional II=2
Administración=2
Innovación y Desarrollo Emprendedor=2
Gestión de Almacenamiento=2
Gestión del Transporte=2
Comercio Internacional=2
Evaluación y Gestión de Proyectos de Inversión=2
Práctica Profesionalizante I=2
Ética y responsabilidad Social=3
Derecho y Legislación Laboral=3
Estrategia Empresarial=3
Gestión de la Cadena Logística=3
Costos Logísticos=3
Sistemas de Información Logísticos=3
Distribución=3
Práctica Profesionalizante II=3
"""


def plan_software_santa_fe(ruta: str) -> list[tuple[str, int]]:
    return _cotejada(ruta, "Desarrollo de Software", _SOFTWARE_SFE)


def plan_enfermeria_santa_fe(ruta: str) -> list[tuple[str, int]]:
    return _cotejada(ruta, "Enfermería", _ENFERMERIA_SFE)


def plan_logistica_santa_fe(ruta: str) -> list[tuple[str, int]]:
    return _cotejada(ruta, "Logística", _LOGISTICA_SFE)


plan_software_santa_fe.ruta = plan_enfermeria_santa_fe.ruta = plan_logistica_santa_fe.ruta = True


def _partida(clave: str, lineas: list[str]) -> bool:
    """A name its cell wraps, with the other columns' text between its two lines: both halves found."""
    from rapidfuzz import fuzz

    palabras = clave.split()
    for k in range(1, len(palabras)):
        mitades = " ".join(palabras[:k]), " ".join(palabras[k:])
        if min(map(len, mitades)) >= 10 and all(any(fuzz.partial_ratio(m, l) >= 90 and len(l) >= len(m) for l in lineas)
                                                for m in mitades):
            return True
    return False


def _confirmada(ruta: str, paginas: list[int], titulo: str, tabla: str, umbral: int = 80,
                giro: int = 0) -> list[tuple[str, int]]:
    """The same for a design that is only pictures: the table's pages are known, its heading is read on them and every
    name written down from them is found there by the OCR. Any other file reads as nothing."""
    from rapidfuzz import fuzz

    lineas, todo = [], ""
    for dpi in (300, 400):
        for pagina in paginas:
            with tempfile.TemporaryDirectory() as d:
                hecho = subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", "-singlefile", "-f", str(pagina),
                                        "-l", str(pagina), ruta, f"{d}/p"], capture_output=True)
                if hecho.returncode:
                    return []
                sin_rayas(Image.open(f"{d}/p.png").rotate(giro, expand=True), int(110 * dpi / 300)).save(f"{d}/x.png")
                leidas = [" ".join(w["text"] for w in l) for l in _tsv(f"{d}/x.png")]
            todo += " " + " ".join(leidas)
            lineas += [_plano(l) for l in leidas] + [_plano(a + " " + b) for a, b in zip(leidas, leidas[1:])]
    if giro:
        # (the heading above a table set sideways is upright)
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png", "-singlefile", "-f", str(paginas[0]), "-l",
                            str(paginas[0]), ruta, f"{d}/p"], capture_output=True)
            todo += " " + " ".join(w["text"] for l in _tsv(f"{d}/p.png") for w in l)
    if fuzz.partial_ratio(_plano(titulo), _plano(todo)) < 85:
        if DEPURAR: print("sin título", fuzz.partial_ratio(_plano(titulo), _plano(todo)))
        return []
    materias = [(l.rsplit("=", 1)[0].strip(), int(l.rsplit("=", 1)[1])) for l in tabla.strip().splitlines()]
    for nombre, _ in materias:
        clave = _plano(re.sub(r" I{1,3}$| IV$", "", nombre))
        mejor = max((fuzz.partial_ratio(clave, l) for l in lineas if len(l) >= len(clave) * .8), default=0)
        if mejor < umbral and not _partida(clave, lineas):
            if DEPURAR: print("no hallada", nombre, mejor)
            return []
    return materias


def _por_anio(**anios: str) -> str:
    return "\n".join(f"{n.strip()}={a[1:]}" for a, bloque in anios.items() for n in bloque.strip().splitlines())


_ENFERMERIA_ER = _por_anio(a1="""
Introducción y Fundamentos de los cuidados de Enfermería
Anatomía y Fisiología
Bioquímica
Biofísica
Bioética y Deontología
Metodología de la Investigación I
Salud Pública
Farmacología I
Conocimiento de la Realidad Social en el Contexto Global
Microbiología y Parasitología
Primeros Auxilios
Prácticas Profesionalizantes I
""", a2="""
Cuidados de Enfermería del Adulto y Anciano
Enfermería en Salud Mental y Psiquiatría
Aspectos Psicosociales y Culturales del Desarrollo
Proceso Social Aplicado en el contexto de Salud
Metodología de la Investigación II
Alimentación, Nutrición y Dietoterapia
Enfermería en Salud Comunitaria
Farmacología II
Cuidados integrados basados en la evidencia I
Idioma extranjero: Inglés Técnico
Prácticas Profesionalizantes II
""", a3="""
Enfermería de la madre, niño y adolescentes
Administración y Gestión de los Recursos en Enfermería
Comunicación y Educación
Marcos Legales
Urgencia y Emergencia
Informática
Cuidados Integrados basados en la evidencia II
Idioma Extranjero: Portugués
Derechos Humanos
Seminario de Investigación
Prácticas Profesionalizantes III
""")


def plan_enfermeria_entre_rios(ruta: str) -> list[tuple[str, int]]:
    return _confirmada(ruta, [14, 15], "Estructura curricular del plan de estudio: Enfermería", _ENFERMERIA_ER)


plan_enfermeria_entre_rios.ruta = True


_ORDINAL = {"1er": 1, "2do": 2, "3er": 3, "4to": 4, "primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4, "quinto": 5, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5}
_ENCABEZADO_ANIO = re.compile(r"(?i)^\s*(?:\d\.\d(?:\.\d)?\.?\s+)?(primer|segundo|tercer|cuarto|quinto|1er|2do|3er|4to)\s+año\s*$")
_ENCABEZADO_UNIDAD = re.compile(r"^\s*(\d{1,2})\s*[.\-–]\s*([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ0-9 ,:;()“”\"–-]{2,})\s*$")
_CAMPO_DE_FICHA = re.compile(r"(?i)^\s*(Ubicaci|Formato|R[ée]gimen|Carga|Finalidad|Ejes?\b|Marco|Campo|S[ií]ntesis|"
                             r"Hs\b|Horas|Eje:)")
_DENOMINACION = re.compile(r"^\s*(?:N[°º] y denominaci[óo]n|Denominaci[óo]n|DENOMINACIÓN)\s*(?::\s*Denominaci[óo]n\s*)?:?\s*(.*)$")
_NUMERADA = re.compile(r"^(\d{1,2})(?!\.\d)\s*[.\-–:]?\s*(\S.*)$")
_UBICACION = re.compile(r"(?i)Ubicaci[óo]n en el (?:mapa|diseño) curricular\s*:\s*(primer|segundo|tercer|cuarto|\d)")


def _como_nombre(nombre: str) -> str:
    nombre = " ".join(nombre.split()).strip(" .")
    nombre = nombre.replace("UNIDAD DE DEFINICIÓN JURISDICCIONAL", "Unidad de definición jurisdiccional")
    if nombre.isupper():
        nombre = nombre.capitalize()
        nombre = re.sub(r"(?i)\b(i{1,3}|iv|v|ppd|uce)\b", lambda m: m.group(1).upper(), nombre).replace("mendoza", "Mendoza")
    return nombre


def plan_fichas_mendoza(texto: str) -> list[tuple[str, int]]:
    """Mendoza's secondary and special designs of 2023 on: a heading per year ("PRIMER AÑO", "6.5.1. Primer año") and,
    under it, a card per unit named in "Denominación:", numbered there ("Denominación: 7. Pedagogía") or in the card's
    heading. Nothing unless the numbers run from 1 to the last with none missing (the numbered cards) or the cards up to
    the numbered "PPD IV" are as many as its number (the electives that follow are no part of the plan), and every card
    that says where it sits agrees with the year's heading."""
    lineas = texto.replace("\f", "\n").splitlines()
    anio, fichas, pendiente = None, [], None
    for i, linea in enumerate(lineas):
        m = _ENCABEZADO_ANIO.match(linea)
        if m:
            anio = _ORDINAL[m.group(1).lower()]
            continue
        if anio is None:
            # (the first year's heading left out: its first card, number 1, opens it)
            m = _DENOMINACION.match(linea)
            if not (m and re.match(r"0?1\s*[.\-–]\s*[A-ZÁÉÍÓÚ]", m.group(1))):
                continue
            anio = 1
        m = _ENCABEZADO_UNIDAD.match(linea)
        if m:
            pendiente = int(m.group(1))
            continue
        m = _UBICACION.search(linea)
        if m and fichas and fichas[-1][3] is None:
            fichas[-1][3] = _ORDINAL[m.group(1).lower()]
            continue
        m = _DENOMINACION.match(linea)
        if not m:
            continue
        resto, propio = m.group(1).strip(), None
        n = _NUMERADA.match(resto)
        if n:
            propio, resto = int(n.group(1)), n.group(2)
            if re.match(r"\d{1,2}\s*-", resto):
                # (the options of an elective unit, "28-1-Cálculo numérico": the unit itself, once)
                if (fichas and fichas[-1][2][0] != propio and "Complemento de la Formación Específica" in texto):
                    fichas.append(["Complemento de la Formación Específica", anio, (propio, None), anio])
                pendiente = None
                continue
        partes = [resto]
        for sigue in lineas[i + 1:i + 3]:
            if not sigue.strip() or _CAMPO_DE_FICHA.search(sigue) or _DENOMINACION.match(sigue):
                break
            partes.append(sigue.strip())
        fichas.append([_como_nombre(" ".join(partes)), anio, (propio, pendiente), None])
        pendiente = None
    if not fichas:
        return []
    propios = [f[2][0] for f in fichas]
    if sum(p is not None for p in propios) >= len(fichas) - 1 and propios[0] == 1:
        # numbered cards
        # (a number the document repeats, followed by the one after next, is its own slip: "7, 7, 9")
        for k, p in enumerate(propios):
            if p != k + 1 and not (p == k and k + 1 < len(propios) and propios[k + 1] == k + 2):
                return []
    else:
        fin = next((k for k, f in enumerate(fichas) if f[1] == 4 and re.match(r"(?i)(PPD IV|Pr[áa]ctica Profesional Docente IV)", f[0])), None)
        if fin is None or fichas[fin][2][1] != fin + 1:
            return []
        fichas = fichas[:fin + 1]
        numeros = [(f[2][1], k + 1) for k, f in enumerate(fichas) if f[2][1] is not None]
        if any(a != b for a, b in numeros) or len(numeros) < len(fichas) * .6:
            return []
    if sum(f[3] not in (None, f[1]) for f in fichas) > 1:   # (one card's slip: the heading stands)
        return []
    materias = [(f[0], f[1]) for f in fichas]
    if len(materias) < 25 or sorted({a for _, a in materias}) != [1, 2, 3, 4] or any(len(n) > 160 or len(n) < 4 for n, _ in materias):
        return []
    return materias


def plan_enfermeria_mendoza(texto: str) -> list[tuple[str, int]]:
    """Mendoza's nursing plan of 2024, read by ``plan_uda`` up to the third year's last practice: what follows it in the
    document are the teachers' profiles."""
    leidas = planes_sitios.plan_uda(texto)
    for k, (nombre, anio) in enumerate(leidas):
        if nombre == "Práctica Profesionalizante III" and anio == 3:
            return leidas[:k + 1]
    return []


def plan_matematica_mendoza(texto: str) -> list[tuple[str, int]]:
    """Mendoza's mathematics design of 2023, read by ``plan_mapa_curricular_numerado``, with the two marks its map's
    cells carry beside the name ("A definir", "Asignatura") taken out."""
    materias = []
    for nombre, anio in planes_sitios.plan_mapa_curricular_numerado(texto):
        nombre = " ".join(re.sub(r"\bA definir\b|\s+Asignatura$", " ", nombre).split())
        materias.append((nombre, anio))
    return materias


_FISICA_ER = _por_anio(a1="""
Pedagogía
Oralidad, lectura, escritura y TIC
Psicología educacional
Corporeidad, juego y lenguajes artísticos
Biología humana
Prácticas ludomotrices
Prácticas gimnásticas y expresivas I
Prácticas deportivas individuales: Atletismo
Prácticas acuáticas I
Prácticas docentes I
""", a2="""
Filosofía
Didáctica general
Historia social y política argentina y latinoamericana
Biomotricidad I
Sujetos de la educación
Prácticas gimnásticas y expresivas II
Prácticas deportivas de conjunto I
Prácticas acuáticas II
Didáctica de la Educación Física I
Prácticas docentes II
""", a3="""
Historia y política de la educación argentina
Sociología de la educación
Educación sexual integral
Biomotricidad II
Recreación y tiempo libre
Educación inclusiva
Prácticas deportivas de conjunto II
Didáctica de la Educación Física II
Unidad de definición institucional
Prácticas docentes III
""", a4="""
Análisis y organización de las instituciones educativas
Derechos humanos: ética y ciudadanía
Actividad física y salud
Prácticas en ambientes naturales
Epistemología y problemáticas contemporáneas de la Educación Física
Prácticas deportivas de conjunto III
Prácticas docentes IV
""")

_MUSICA_ER = _por_anio(a1="""
Pedagogía
Oralidad, lectura, escritura y TIC
Psicología educacional
Corporeidad, juego y lenguajes artísticos
Lenguaje musical I
Instrumentos I
Canto colectivo
Historia social de la Música I
Sujetos de la educación
Prácticas docentes I
""", a2="""
Filosofía
Didáctica general
Historia social y política argentina y latinoamericana
Lenguaje musical II
Instrumentos II
Conjunto vocal/instrumental
Historia social de la Música II
Didáctica de la Música I
Prácticas docentes II
""", a3="""
Historia y política de la educación argentina
Sociología de la educación
Análisis y organización de las instituciones educativas
Lenguaje musical III
Instrumentos III
Dirección de conjunto vocal/instrum.
Historia y repertorio de la música popular argentina y latinoamericana
Didáctica de la Música II
Producción musical con medios digitales
Prácticas docentes III
""", a4="""
Derechos humanos: ética y ciudadanía
Educación sexual integral
Lenguaje musical IV
Instrumentos IV
Estética y Crítica de la Música
Puesta en escena
Unidad de definición institucional
Prácticas docentes IV
""")

_ARTES_ER = _por_anio(a1="""
Pedagogía
Oralidad, lectura, escritura y TIC
Psicología Educacional
Corporeidad, juego y lenguajes artísticos
Arte, cultura y sociedad I
Lenguaje visual I
Producción en Plano I: Dibujo I – Pintura I
Producción en el espacio I: Escultura I – Cerámica I
Prácticas Docentes I
""", a2="""
Didáctica general
Filosofía
Historia social y política argentina y latinoamericana
Arte, cultura y sociedad II
Lenguaje visual II
Producción en Plano II: Dibujo II – Pintura II
Producción en el espacio II: Escultura II – Cerámica II
Sujetos de la educación
Prácticas Docentes II
""", a3="""
Educación sexual integral
Historia de la educación argentina
Sociología de la Educación
Arte, cultura y sociedad III
Lenguaje visual III
Producción en Plano III: Grabado
Producción multimedia y digital
Didáctica de las artes visuales I
Prácticas Docentes III
""", a4="""
Derechos humanos: ética y ciudadanía
Análisis y organización de las instituciones educativas
Semiótica de las Artes Visuales
Producciones artísticas contemporáneas
Taller producción optativo: Pintura, Escultura, Grabado, o Cerámica
Didáctica de las artes visuales II
Estética de las Artes Visuales
Prácticas Docentes IV
""")


def plan_educacion_fisica_entre_rios(ruta: str) -> list[tuple[str, int]]:
    """The numbered index of the design (Res. 0979/17 C.G.E.), a unit per card by field and year; Res. 5785/17 amends
    names' tags only."""
    return _confirmada(ruta, [7, 8, 9], "Educación Física", _FISICA_ER, 76) if _paginas(ruta) == 187 else []


def plan_musica_entre_rios(ruta: str) -> list[tuple[str, int]]:
    """The table of Res. 5786/17 C.G.E., which replaces the one of the design (Res. 0977/17)."""
    return _confirmada(ruta, [4], "Música con orientación en Educación Musical", _MUSICA_ER) if _paginas(ruta) == 7 else []


def plan_artes_visuales_entre_rios(ruta: str) -> list[tuple[str, int]]:
    """The table of Res. 5732/17 C.G.E., which replaces the one of the design (Res. 0978/17)."""
    return _confirmada(ruta, [4], "Profesorado de Artes Visuales", _ARTES_ER, 76, giro=-90) if _paginas(ruta) == 7 else []


def _paginas(ruta: str) -> int:
    m = re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", ruta], capture_output=True, text=True).stdout)
    return int(m.group(1)) if m else 0


plan_educacion_fisica_entre_rios.ruta = plan_musica_entre_rios.ruta = plan_artes_visuales_entre_rios.ruta = True


_ADMINISTRACION_ER = _por_anio(a1="""
Matemática Financiera
Contabilidad I
Administración I
Derecho I
Microeconomía
Diseños de Sistemas de Información I
Procesos Históricos I
Psicología Social
Informática I
Lengua extranjera: Inglés I
Prácticas Profesionalizantes I
""", a2="""
Probabilidad y Estadística
Contabilidad II
Procesos Históricos II
Derecho II
Administración II
Sociología de la Empresa
Informática II
Macroeconomía
Lengua extranjera: Portugués I
Lengua extranjera Inglés II
Metodología de la investigación
Prácticas Profesionalizantes II
""", a3="""
Administración III
Contabilidad III
Derechos Humanos
Derecho Tributario
Comercio Exterior
Lengua extranjera: Inglés III
Taller de Informática III
Lengua Extranjera: Portugués II
Metodología de la Investigación Aplicada
Prácticas Profesionalizantes III
""")


def plan_administracion_entre_rios(ruta: str) -> list[tuple[str, int]]:
    return _confirmada(ruta, [10, 11], "Estructura Curricular del Plan de Estudios", _ADMINISTRACION_ER, 80) if _paginas(ruta) == 28 else []


plan_administracion_entre_rios.ruta = True


def plan_fichas_chaco(texto: str) -> list[tuple[str, int]]:
    """Chaco's designs of 2014 for secondary teaching: under a year's heading ("SEGUNDO AÑO"), a card per unit, its name
    on the line (or lines in capitals) above "FORMATO:". Nothing unless the four years are there and the cards' own
    "Ubicación en el diseño" agrees with the heading in all but two."""
    lineas = texto.replace("\f", "\n").splitlines()
    anio, materias, distintas = None, [], 0
    for i, linea in enumerate(lineas):
        m = re.match(r"^\s*(PRIMER|SEGUNDO|TERCER|CUARTO)\s+AÑO\s*$", linea)
        if m:
            anio = _ORDINAL[m.group(1).lower()]
            continue
        if anio is None or not re.match(r"^\s*FORMATO\s*(CURRICULAR)?\s*:", linea, re.I):
            continue
        j = i - 1
        while j >= 0 and (not lineas[j].strip() or lineas[j].strip().isdigit()):
            j -= 1
        partes = [lineas[j].strip()]
        # (a name wrapped: the line right above, in capitals too and not a heading)
        k = j - 1
        while k >= 0 and lineas[k].strip() and lineas[k].strip().replace(" y ", " ").isupper() and not re.search(
                r"AÑO\s*$|CAMPO|PROVINCIA|MINISTERIO", lineas[k]) and len(lineas[k].strip()) > 8:
            partes.insert(0, lineas[k].strip())
            k -= 1
        nombre = " ".join(" ".join(partes).split())
        nombre = re.sub(r"^.*Campo de la Formación (?:General|Específica|de la Práctica(?: Profesional)?)\s*", "", nombre)
        nombre = nombre.strip(" .:")
        for sigue in lineas[i:i + 9]:
            u = re.search(r"(?i)ubicaci[óo]n en el (?:diseño|dc|mapa)[^:]*:\s*(\d)", sigue)
            if u:
                distintas += int(u.group(1)) != anio
                break
        materias.append((nombre, anio))
    nombres = [n.lower() for n, _ in materias]
    if (distintas > 2 or len(materias) < 25 or sorted({a for _, a in materias}) != [1, 2, 3, 4]
            or len(set(nombres)) != len(nombres) or any(not 4 <= len(n) <= 140 or n.isdigit() for n in nombres)):
        return []
    return materias


def plan_ingles_chaco(texto: str) -> list[tuple[str, int]]:
    """Chaco's English design (2014), read by ``plan_formato_de_unidad``: the "Denominación:" label taken off each name,
    the three options of the fourth year's institutional unit (sign language, native language, interculturality) as the
    one unit the design's table counts them as, and the units in year order."""
    opciones = ("lengua de señas", "lengua originaria", "interculturalidad")
    materias = []
    for nombre, anio in planes_sitios.plan_formato_de_unidad(texto):
        nombre = re.sub(r"^Denominación:\s*", "", nombre).strip()
        if nombre.lower() == opciones[0]:
            materias.append(("UDI: Lengua de Señas / Lengua Originaria / Interculturalidad", anio))
        elif nombre.lower() not in opciones:
            materias.append((nombre, anio))
    return sorted(materias, key=lambda m: m[1]) if len(materias) >= 30 else []


_REGIMEN = r"(?i:anual|cuatrimestral|[12]\s*[°º]\s*cuat\w*\.?)"


def plan_numeradas_corrientes(texto: str) -> list[tuple[str, int]]:
    """A "Plan de estudio" table with a heading per year ("1Año", "2º año") and a numbered row per unit with its term
    ("12   Fonética y Fonología II   anual   materia   4 horas"), as Corrientes' designs give it; a name its cell wraps
    goes on in the lines right under the row, or sits above and below a row that holds only the number and the term.
    Nothing unless the numbers run from 1 with none missing and the years follow one another."""
    lineas = texto.replace("\f", "\n").splitlines()
    anio, filas, suelto, abierta = None, [], None, None
    usadas: set = set()
    cabeza = re.compile(r"^\s*(?:\d\s+)?([1-5])\s*[º°]?\s*Año\s*$", re.I)
    fila = re.compile(r"^\s*(\d{1,2})\s+(.*?)\s*\b" + _REGIMEN + r"(?=\s|$)")
    sin_numero = re.compile(r"^\s+([A-ZÁÉÍÓÚ].*?)\s{2,}" + _REGIMEN + r"(?=\s|$)")
    texto_solo = re.compile(r"^\s{3,}([^\d\s].{2,60}?)\s*$")
    for i, linea in enumerate(lineas):
        m = cabeza.match(linea)
        if m:
            n = int(m.group(1))
            if n == 1 and not filas or filas and n == anio + 1:
                anio = n
            abierta = None
            continue
        if anio is None:
            continue
        if filas and re.search(r"(?i)campos? de (conocimiento|formaci)|total", linea):
            break
        m = fila.match(linea)
        if m:
            nombre = m.group(2).strip()
            if not nombre:
                antes = texto_solo.match(lineas[i - 1])
                nombre = antes.group(1) if antes else ""
                despues = texto_solo.match(lineas[i + 1])
                if despues:
                    nombre += " " + despues.group(1)
                    usadas.add(i + 1)
                abierta = None
            else:
                abierta = len(filas)
            filas.append([int(m.group(1)), nombre, anio])
            continue
        m = sin_numero.match(linea)
        if m and suelto is not None:
            abierta = len(filas)
            filas.append([suelto, m.group(1).strip(), anio])
            suelto = None
            continue
        if re.fullmatch(r"\s*\d{1,2}\s*", linea) and filas and int(linea) == filas[-1][0] + 1:
            suelto, abierta = int(linea), None
            continue
        m = texto_solo.match(linea)
        if m and abierta is not None and i not in usadas and len(m.group(1)) > 2 and lineas[i - 1].strip():
            filas[abierta][1] += " " + m.group(1)
            continue
        abierta = None
    if len(filas) < 15 or [f[0] for f in filas] != list(range(1, len(filas) + 1)):
        if DEPURAR: print([f[0] for f in filas])
        return []
    materias = [(" ".join(f[1].split()), f[2]) for f in filas]
    if any(len(n) < 4 for n, _ in materias) or sorted({a for _, a in materias}) != list(range(1, materias[-1][1] + 1)):
        return []
    return materias


def plan_cuatrimestres_corrientes(texto: str) -> list[tuple[str, int]]:
    """Corrientes' software design: "PLAN DE ESTUDIOS", a numbered row per unit with its weekly hours under the term of
    its year (a column per term, two per year). The year is told by the column of the row's first hours. Nothing
    unless the numbers run from 1 with none missing."""
    lineas = texto.replace("\f", "\n").splitlines()
    inicio = next((i for i, l in enumerate(lineas) if re.match(r"\s*Año\s+Ref\.\s+UNIDADES CURRICULARES", l)), None)
    if inicio is None:
        return []
    columnas = [m.start() for m in re.finditer(r"[12]°", lineas[inicio + 1])]
    if len(columnas) != 6:
        return []
    filas = []
    for i in range(inicio + 2, min(inicio + 60, len(lineas))):
        linea = lineas[i]
        if re.search(r"(?i)total horas", linea):
            break
        m = re.match(r"^\s*(?:\d\s*°)?\s*(\d{1,2})\s+(.*?)\s{3,}(\d{1,2}(?:\s+\d{1,2})?)\s*$", linea)
        solo = re.match(r"^\s*(?:\d\s*°)?\s*(\d{1,2})\s{20,}(\d{1,2}(?:\s+\d{1,2})?)\s*$", linea)
        if m and m.group(2).strip():
            numero, nombre, donde = int(m.group(1)), m.group(2), m.start(3)
        elif solo or m:
            solo = solo or m
            numero, donde = int(solo.group(1)), solo.start(solo.lastindex)
            nombre = " ".join(re.sub(r"^\s*\d\s*°", "", lineas[k]).strip() for k in (i - 1, i + 1))
        else:
            continue
        columna = min(range(6), key=lambda k: abs(columnas[k] - donde))
        filas.append((numero, " ".join(nombre.split()), columna // 2 + 1))
    if len(filas) < 15 or [f[0] for f in filas] != list(range(1, len(filas) + 1)):
        return []
    anios = [f[2] for f in filas]
    return [(n, a) for _, n, a in filas] if anios == sorted(anios) and set(anios) == {1, 2, 3} else []


def plan_tabla_especial_corrientes(ruta: str) -> list[tuple[str, int]]:
    """Corrientes' special education design: the tables of its pages, a row per year ("3 Año") and a numbered row per
    unit; the letters of the watermark that fall into a cell are taken out. Nothing unless the numbers run from 1 with
    none missing."""
    import pdfplumber

    anio, filas = None, []
    with pdfplumber.open(ruta) as documento:
        for pagina in documento.pages[:40]:
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [" ".join((c or "").split()) for c in fila]
                    llenas = [c for c in celdas if c]
                    if len(llenas) == 1:
                        m = re.fullmatch(r"([1-4])\s*Año", llenas[0])
                        if m:
                            anio = int(m.group(1))
                        continue
                    if anio and len(llenas) >= 4 and llenas[0].isdigit() and int(llenas[0]) == len(filas) + 1 \
                            and re.match(r"(?i)anual|cuatrim", llenas[2]):
                        nombre = re.sub(r"^(?:ho|ra|s|A|ñ|o)(?:\s+|(?=[A-Z]))", "", llenas[1])
                        nombre = nombre.replace("Pro blemática", "Problemática").replace(" ra Comunicación", " Comunicación")
                        filas.append((nombre.strip(" ."), anio))
            if filas and re.search(r"(?i)Campos? de la formación general", pagina.extract_text() or "") and len(filas) > 30:
                break
    return filas if len(filas) >= 30 and sorted({a for _, a in filas}) == [1, 2, 3, 4] else []


plan_tabla_especial_corrientes.ruta = True


_LENGUA_CRR = _por_anio(a1="""
Lengua I
Introducción a la Literatura
Lectura y Escritura Académica
Didáctica General
Pedagogía
Filosofía de la Educación
Práctica Docente I. Contextos y Prácticas Educativas
""", a2="""
Lengua II
Literatura Argentina I
Tecnologías de la Inform. y la Comp.
Historia Argentina y Latinoamericana
Taller de Comprensión y Producción de Textos
Literatura Española I
Psicología Educacional
Sujeto de la Educación Secundaria
Psicosociolingüística
Práctica Docente II
""", a3="""
Lengua III
Historia y Política de la Educ. Argentina
Literatura Argentina II
Literatura Latinoamericana
Literatura Española II
Didáctica Específica
Lengua y Literatura Griega
Lengua y Literatura Latina
Sociología de la Educación
Práctica Docente III
""", a4="""
Lengua Extranjera
Literaturas Europeas
Historia del Arte y la Cultura
Educación Sexual Integral
Ética y Ciudadanía
Semiótica y Análisis del Discurso
Residencia Pedagógica
""")

_MATEMATICA_CRR = _por_anio(a1="""
Pedagogía
Psicología Educacional
Didáctica General
Lectura y Escritura Académica
Resolución de Problemas matemáticos
Álgebra I
Geometría I (Métrica y Trigonometría)
Tecnología de la Información y la Comunicación
Práctica Docente I: Métodos y Técnicas de Recolección / Instituciones Educativas
""", a2="""
Historia Argentina y Latinoamericana
Historia y Política de la Educación Argentina
Sujeto de la Educación Secundaria
Resolución de Problemas geométricos
Álgebra II
Análisis Matemático I
Geometría II
Didáctica de la Matemática I
Tecnologías de la Información y la Comunicación en la Enseñanza
Práctica Docente II: Programación de la Enseñanza / Curriculum y Organizaciones Escolares
""", a3="""
Sociología de la Educación
Análisis Matemático II
Álgebra III
Didáctica de la Matemática II
Estadística y Probabilidad
Cálculo numérico
Historia y Epistemología de la Matemática
Práctica Docente III: Coordinación de grupos de aprendizaje / Evaluación de los Aprendizajes
""", a4="""
Ética y Ciudadanía
Educación Sexual Integral
Filosofía
Matemática aplicada (Economía, Física, Biología)
Metodología de la Investigación Educativa en Matemática
Residencia Pedagógica: Sistematización de experiencias
""")

_INFORMATICA_CRR = _por_anio(a1="""
Pedagogía
Didáctica General
Lectura y Escritura Académica
Práctica Docente I. Contextos y Prácticas Educativas
Algoritmos y Programación
Informática
Filosofía de la Educación
Cálculo para Informática
Taller de Herramientas Informáticas
Tecnologías de la Información y Comunicación
""", a2="""
Psicología Educacional
Lógica Informática
Diseño I (Diseño Gráfico)
Historia Argentina y Latinoamericana
Práctica Docente II
Base de Datos
Sujeto de la Educación
Inglés Técnico I
Didáctica Específica I
Computación y la Web
""", a3="""
Historia y Política de la Educ. Argentina
Inglés Técnico II
Práctica Docente III
Informática Educativa
Inteligencia Artificial
Lenguajes de Programación
Didáctica Específica II
Lengua Extranjera
Redes y Comunicación de Datos
Diseño II y Elaboración Material Didáctico Asistido
""", a4="""
Residencia Pedagógica
Modelización Matemática y Simulación
Sistemas Contables Informatizados
Recursos Informáticos aplicados
Taller de Software Libre
Taller de Educación Sexual Integral
Ética y Ciudadanía
""")


def plan_lengua_corrientes(ruta: str) -> list[tuple[str, int]]:
    return _confirmada(ruta, [31, 32, 33], "Estructura Curricular por año y por Campo de Formación", _LENGUA_CRR) if _paginas(ruta) == 147 else []


def plan_matematica_corrientes(ruta: str) -> list[tuple[str, int]]:
    return _confirmada(ruta, [29, 30, 31], "Estructura Curricular por año y por Campo de Formación", _MATEMATICA_CRR) if _paginas(ruta) == 242 else []


def plan_informatica_corrientes(ruta: str) -> list[tuple[str, int]]:
    return _confirmada(ruta, [30, 31, 32], "Estructura Curricular por año y por Campo de Formación", _INFORMATICA_CRR, 72) if _paginas(ruta) == 158 else []


plan_lengua_corrientes.ruta = plan_matematica_corrientes.ruta = plan_informatica_corrientes.ruta = True


def plan_fichas_misiones(texto: str) -> list[tuple[str, int]]:
    """Misiones' primary teaching design (2014): a card per unit, its name above "Formato:" and its year in "Ubicación
    en el diseño curricular". The optional units ("Ninguna": any year) are left out; the two cards with no place ("Práctica
    II", "Residencia Pedagógica") take it from the table by year ("Práctica II. Escenarios" in second year, the
    residency in fourth). Nothing unless the cards give the table's 9, 9, 8 and 7 units besides its institutional ones."""
    lineas = texto.replace("\f", "\n").splitlines()
    materias = []
    sin_lugar = {"práctica ii": 2, "residencia pedagógica": 4}
    for i, linea in enumerate(lineas):
        if not re.match(r"\s*Formato\s*:", linea):
            continue
        j = i - 1
        while j >= 0 and not lineas[j].strip():
            j -= 1
        partes = [lineas[j].strip()]
        if j and lineas[j - 1].strip() and len(" ".join(lineas[j - 1].split())) < 90:
            partes.insert(0, lineas[j - 1].strip())
        nombre = " ".join(" ".join(partes).split()).strip(" .:")
        lugar = None
        for sigue in lineas[i + 1:i + 10]:
            m = re.search(r"(?i)ubicaci[óo]n en el diseño curricular\s*:\s*(\w+)", sigue)
            if m:
                lugar = m.group(1).lower()
                break
        if lugar == "ninguna":
            continue
        anio = _ORDINAL.get(lugar or "") or next((a for n, a in sin_lugar.items() if nombre.lower().startswith(n)), None)
        if anio is None:
            return []
        materias.append((nombre, anio))
    cuenta = [sum(a == n for _, a in materias) for n in (1, 2, 3, 4)]
    return sorted(materias, key=lambda m: m[1]) if cuenta == [9, 9, 8, 7] else []


def plan_formosa(texto: str) -> list[tuple[str, int]]:
    """Formosa's secondary designs whose cards read "9.14.- Unidad Curricular: PRÁCTICA DOCENTE II": read by
    ``plan_formato_de_unidad``, the label taken off. Nothing unless the cards' own numbers run from 1 with none
    missing."""
    materias, numeros = [], []
    for nombre, anio in planes_sitios.plan_formato_de_unidad(texto):
        m = re.match(r"^9\s*\.[\s\-]*(\d{1,2})[\s.\-]*Unidad Curricular\s*:?\s*(.+)$", nombre)
        if not m:
            return []
        numeros.append(int(m.group(1)))
        materias.append((m.group(2).strip(" .:"), anio))
    return materias if numeros == list(range(1, len(numeros) + 1)) else []


def plan_anio_academico_jujuy(texto: str) -> list[tuple[str, int]]:
    """Jujuy's "Estructura Curricular por Año Académico": a numbered row per unit ("12  Esp  Comunicación Integral I
    Materia ..."), each year's block closed by "TOTAL HORAS DE n° AÑO". A name its cell wraps sits above and below a row
    that holds only its number and field. Nothing unless every number from 1 to the last is there and the four years
    are."""
    inicio = [m.start() for m in re.finditer(r"Estructura Curricular por Año Académico", texto)
              if "TOTAL HORAS DE 1" in texto[m.start():m.start() + 6000]]
    if not inicio:
        return []
    lineas = texto[inicio[0]:].replace("\f", "\n").splitlines()[:140]
    fila = re.compile(r"^\s*(\d{1,2})\s+(?:Gral|Esp|P Prof|UDI)\s+(.*?)\s*(?:Materia|Taller|Seminario|M[óo]dulo|"
                      r"T\. de Campo|Pract\. Doc\.|Trab\. de)(?=\s|$)")
    bloque, materias, numeros = [], [], []
    for i, linea in enumerate(lineas):
        total = re.search(r"TOTAL HORAS DE (\d)\s*[°º]\s*AÑO", linea)
        if total:
            materias += [(n, int(total.group(1))) for n in bloque]
            bloque = []
            continue
        if "TOTAL HORAS DE LA CARRERA" in linea:
            break
        m = fila.match(linea)
        if not m:
            # a unit's number with no room for its format on the line
            continue
        nombre = m.group(2).strip()
        if not nombre:
            nombre = " ".join(lineas[k].strip() for k in (i - 1, i + 1))
        numeros.append(int(m.group(1)))
        bloque.append(" ".join(nombre.split()))
    if sorted(numeros) != list(range(1, len(numeros) + 1)) or sorted({a for _, a in materias}) != [1, 2, 3, 4]:
        if DEPURAR: print(sorted(numeros))
        return []
    return materias if len(materias) == len(numeros) >= 30 else []


# The readers of scanned designs (a table checked name by name against the OCR): slow, so the reading is kept beside
# the design (`planes_disenos.leer_diseno`).
for _f in [v for k, v in list(globals().items()) if k.startswith("plan_") and callable(v) and getattr(v, "ruta", False)
           and getattr(v, "__module__", "") == __name__]:
    _f.lento = True
