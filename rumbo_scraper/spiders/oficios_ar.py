"""Oficios y cursos de formación para el trabajo en Argentina, en el CSV que valida
``database/scripts/cargar_oficios.py`` del repo de la app (columnas abajo, en COLUMNAS).

    python -m rumbo_scraper.spiders.oficios_ar --salida oficios_y_cursos.csv [--crudo data/oficios] [--sin-pba]

Fuentes (todas oficiales y públicas, leídas de a una página por segundo y respetando robots.txt):

1. Ciudad de Buenos Aires, Agencia de Habilidades para el Futuro: el buscador
   https://formacionesagencia.bue.edu.ar/buscador/buscar lee todo su catálogo de un JSON abierto
   (/inscribiteba/api/formaciones/buscar). Trae Formación Profesional (CFP), Educación No Formal
   (CENOF) y Talento Tech. Las tecnicaturas superiores se dejan afuera: son carreras, no cursos.
   Los requisitos de los CFP salen del PDF oficial "Requisitos de Ingreso FP" cuando el nombre del
   curso aparece ahí.
2. Provincia de Buenos Aires, Instituto Provincial de Formación Laboral: el buscador
   https://cursosipfl.trabajo.gba.gob.ar, recorrido municipio por municipio. La ficha de cada curso
   pide iniciar sesión, así que sólo queda lo que muestra la tarjeta (nombre, familia, CFL, municipio).
3. EMAD (Escuela Metropolitana de Arte Dramático, CABA): sus cursos de teatro, página por página.

Regla de oro: nada se inventa. Un dato que la fuente no trae queda vacío. Lo único que se decide
acá es la clasificación (tipo oficio/curso y el área del catálogo), con las reglas de ``clasificar``
y ``AREA_POR_CATEGORIA``.
"""

from __future__ import annotations

import argparse
import csv
import html as html_
import json
import re
import subprocess
import tempfile
import time
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Iterable
from urllib import robotparser
from urllib.parse import urlencode, urlsplit

AGENTE = "Mozilla/5.0 (compatible; rumboi-catalogo)"
PAUSA = 1.0  # segundos entre pedidos al mismo sitio

COLUMNAS = [
    "tipo", "nombre", "institucion", "categoria", "area", "descripcion", "duracion",
    "modalidad", "localidad", "provincia", "requisitos", "gratuito", "certificacion",
    "sitio_web", "fuente", "verificado_en",
]

# --- Fuentes de la Ciudad ---------------------------------------------------------------------
CABA_API = "https://formacionesagencia.bue.edu.ar/inscribiteba/api/formaciones/buscar"
CABA_BUSCADOR = "https://formacionesagencia.bue.edu.ar/buscador/buscar"
CABA_REQUISITOS_PDF = "https://static.buenosaires.gob.ar/sites/default/files/2026-07/Requisitos%20de%20Ingreso%20FP.pdf"
# Estas páginas dicen que la oferta es gratuita (y, la de FP, con certificación oficial de validez
# nacional; la de Educación No Formal, para mayores de 16 años). Se citan en el informe.
CABA_FP_PAGINA = "https://www.buenosaires.gob.ar/formacionprofesional"
CABA_ENOF_PAGINA = "https://buenosaires.gob.ar/gcaba_historico/EducacionNoFormal"
CABA_TALENTO_PAGINA = "https://buenosaires.gob.ar/talentotech"

# --- Fuentes de la Provincia ------------------------------------------------------------------
PBA_BUSCADOR = "https://cursosipfl.trabajo.gba.gob.ar"
# "cursos y trayectos formativos gratuitos, con reconocimiento oficial" (página del IPFL).
PBA_IPFL_PAGINA = "https://www.trabajo.gba.gov.ar/ipfl/content/%C2%BFqu%C3%A9-es-el-instituto-provincial-de-formaci%C3%B3n-laboral"

# --- EMAD -------------------------------------------------------------------------------------
EMAD_PAGINAS = [
    "https://buenosaires.gob.ar/gcaba_historico/cultura/ensenanza-artistica/escuela-metropolitana-de-arte-dramatico-emad/formacion-del-actor-y-la",
    "https://buenosaires.gob.ar/gcaba_historico/cultura/ensenanza-artistica/escuela-metropolitana-de-arte-dramatico-emad/curso-de-dramaturgia",
    "https://buenosaires.gob.ar/gcaba_historico/cultura/ensenanzaartistica/escuela-metropolitana-de-arte-dramatico/oferta-academica/curso-de-formacion-del-actor",
]
EMAD_INSTITUCION = "Escuela Metropolitana de Arte Dramático (EMAD)"


# ==============================================================================================
# Pedidos educados
# ==============================================================================================

class Cliente:
    """Un cliente HTTP que lee robots.txt de cada sitio una vez y espera PAUSA entre pedidos."""

    def __init__(self) -> None:
        import httpx

        self.http = httpx.Client(timeout=60, follow_redirects=True, headers={"User-Agent": AGENTE})
        self.reglas: dict[str, robotparser.RobotFileParser] = {}
        self.ultimo: dict[str, float] = {}

    def _robots(self, url: str) -> robotparser.RobotFileParser:
        base = "{0.scheme}://{0.netloc}".format(urlsplit(url))
        if base not in self.reglas:
            reglas = robotparser.RobotFileParser()
            try:
                r = self.http.get(base + "/robots.txt")
                # Algunos sitios (aplicaciones de una sola página) contestan robots.txt con su HTML:
                # eso no es un robots.txt, así que no prohíbe nada.
                texto = r.text if r.status_code == 200 and "<html" not in r.text[:500].lower() else ""
                reglas.parse(texto.splitlines())
            except Exception:
                reglas.parse([])
            self.reglas[base] = reglas
        return self.reglas[base]

    def get(self, url: str, **kwargs: Any):
        """La respuesta, o None si robots.txt no deja o el sitio no contesta 200."""
        if not self._robots(url).can_fetch(AGENTE, url):
            print(f"  robots.txt no deja leer {url}")
            return None
        host = urlsplit(url).netloc
        espera = PAUSA - (time.time() - self.ultimo.get(host, 0.0))
        if espera > 0:
            time.sleep(espera)
        self.ultimo[host] = time.time()
        for intento in range(3):
            try:
                r = self.http.get(url, **kwargs)
            except Exception as e:  # red caída un momento: se reintenta
                print(f"  error leyendo {url}: {e}")
                time.sleep(3 * (intento + 1))
                continue
            if r.status_code == 200:
                return r
            if r.status_code in (429, 502, 503, 504):
                time.sleep(5 * (intento + 1))
                continue
            print(f"  {r.status_code} en {url}")
            return None
        return None


# ==============================================================================================
# Utilidades de texto
# ==============================================================================================

def plano(s: str) -> str:
    """Minúsculas, sin tildes ni signos: para comparar nombres."""
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s)).strip()


def limpio(s: str | None) -> str:
    """Espacios de más y entidades HTML fuera."""
    return re.sub(r"\s+", " ", html_.unescape(s or "")).strip()


def sin_mayusculas_gritadas(nombre: str) -> str:
    """'ALBAÑIL BÁSICO' -> 'Albañil básico'. Sólo toca nombres escritos todo en mayúsculas."""
    letras = [c for c in nombre if c.isalpha()]
    if letras and all(c.isupper() for c in letras):
        bajo = nombre.lower()
        return bajo[:1].upper() + bajo[1:]
    return nombre


def recortar(texto: str, maximo: int) -> str:
    """Corta en la última oración completa que entra (sin agregar nada)."""
    if len(texto) <= maximo:
        return texto
    corte = texto[:maximo]
    punto = corte.rfind(". ")
    return corte[: punto + 1] if punto > maximo // 2 else corte.rsplit(" ", 1)[0]


def texto_de_html(html: str) -> str:
    sin = re.sub(r"(?is)<(script|style|svg|form|nav|footer|noscript)[^>]*>.*?</\1>", " ", html)
    return limpio(re.sub(r"<[^>]+>", " ", sin))


# ==============================================================================================
# Clasificación: oficio o curso, y área del catálogo
# ==============================================================================================

# Un "oficio" es una certificación de un oficio manual o de servicio: construcción e instalaciones,
# electricidad, mecánica, metalmecánica y soldadura, operación de máquinas, estética y peluquería,
# cocina y panadería, gastronomía de salón, textil y costura, cuero, madera, artesanías de taller,
# producción agropecuaria y alimentaria, cuidado de personas, vigilancia y limpieza.
# Todo lo demás (informática, programación, administración, marketing, diseño, comunicación,
# fotografía, arte, idiomas, deporte, apoyo escolar...) es "curso".
_OFICIO = re.compile(r"\b(" + "|".join([
    # construcción e instalaciones
    r"albanil", r"alambrador", r"aislacionista", r"armador", r"montador", r"carpinter", r"cerrajer",
    r"colocador", r"colocacion", r"gasista", r"gas\b", r"herreri", r"herrero", r"instalador", r"instalacion(es)?",
    r"sanitari", r"plomer", r"pintor", r"pintura de paredes", r"mortero", r"revestimiento", r"yeso", r"techist",
    r"vidrier", r"bioconstruccion", r"constructor", r"computista", r"topograf", r"vial(es)?",
    r"cocinas hornos", r"estufas",
    # electricidad, electrónica, mecánica, frío
    r"electricista", r"electricidad", r"electric[ao]s? del hogar", r"electromecan", r"electronica", r"bobinador",
    r"tablerista", r"empalmador", r"fibra optica", r"mecanic[oa]", r"mecanica", r"gomero", r"chapista",
    r"refrigeracion", r"climatizacion", r"aire acondicionado", r"calderist", r"calderas", r"ascensores",
    r"reparador", r"reparacion(es)?", r"mantenimiento", r"electrodomesticos", r"lavarropas", r"porteros electricos",
    r"alarmas", r"camaras de seguridad", r"bicicletas", r"motos",
    # metalmecánica e industria
    r"soldad", r"soldadura", r"torno", r"tornero", r"matricer", r"fresador", r"cañista", r"canista", r"operari[oa]",
    r"operador[a]?(/a)? de maquinas", r"maquinista", r"inyector", r"extrusor", r"rectilinea", r"cortador",
    r"autoelevador", r"conductor", r"chofer", r"impresor", r"flexografic",
    # estética
    r"peluquer", r"barber", r"barbero", r"manicur", r"pedica", r"unas", r"depila", r"maquill", r"estetic",
    r"cosmetolog", r"colorista", r"peinador", r"corte masculino", r"capilar(es)?", r"color y corte",
    # cocina y gastronomía
    r"cocin", r"panader", r"pastel", r"reposter", r"pizzer", r"factur", r"bomboner", r"chocolat", r"golosinas",
    r"barista", r"bartender", r"barman", r"mozo", r"camarer", r"somm?elier", r"carnicer", r"depostador",
    r"charqueador", r"elaborador", r"elaboracion", r"conservas", r"pastas", r"quesos", r"cerveza", r"catering",
    r"tortas", r"alfajores", r"helados", r"chacinados", r"lunch", r"mermeladas",
    # textil, cuero, madera, artesanías de taller
    r"costura", r"modist", r"confeccion", r"confeccionista", r"molderia", r"modelista", r"patronista",
    r"corseteria", r"lenceria", r"tejid", r"tejedor", r"telar", r"bordad", r"blanqueria", r"marroquiner", r"calzado",
    r"tapicer", r"talabart", r"ebanist", r"lustrador", r"vitraux", r"vitreaux", r"vitrofusion", r"ceramist",
    r"alfarer", r"joyeri", r"orfebre", r"fileteador", r"serigraf", r"estampador", r"encuadern", r"bolsillero",
    r"bijouterie", r"cesteria", r"muebles", r"tallista", r"mosaic", r"cuero", r"esmaltado", r"metales",
    # agro y alimentos
    r"apicult", r"apicola", r"avicult", r"cunicult", r"criador", r"horticult", r"huerter", r"jardiner",
    r"viverist", r"podador", r"cosechador", r"tractorist", r"embalador", r"clasificador", r"hongos",
    r"cultivo", r"hidropon", r"compost", r"forestador", r"ladriller", r"hilander", r"estampado", r"tambero", r"ordeñ", r"ovinos", r"porcinos", r"abejas",
    # cuidado, vigilancia, limpieza
    r"cuidador", r"auxiliar de limpieza", r"limpieza", r"vigilador", r"controlador", r"bomber",
    r"acompanante terapeutico", r"auxiliar de familia", r"canchero", r"guardavidas",
]) + r")")

# Palabras que hacen "curso" aunque aparezca algo de arriba (p. ej. "Diseño asistido", "Marketing").
_CURSO = re.compile(r"\b(" + "|".join([
    r"marketing", r"programacion", r"programador", r"software", r"informatic", r"datos", r"web",
    r"diseno de redes", r"seguridad e higiene", r"higiene", r"gestion", r"administracion", r"contab",
    r"liquidacion", r"emprend", r"ventas", r"turistic", r"redes sociales", r"oratoria", r"fotograf",
    r"video", r"audiovisual", r"guion", r"podcast", r"streaming", r"teatro", r"actuacion", r"dramaturgia",
    r"tango", r"musica", r"piano", r"guitarra", r"coro", r"dibujo", r"yoga", r"gimnasia", r"idioma",
    r"portugues", r"ingles", r"apoyo escolar", r"inteligencia artificial", r"\bia\b", r"digital",
    r"ceremonial", r"protocolo", r"vino", r"gerenciamiento", r"eventos gastronomicos", r"sistemas informaticos",
    r"redes informaticas", r"multimedia", r"prestaciones", r"laboratorista", r"calidad", r"medio ambiente",
]) + r")")


def clasificar(nombre: str, categoria: str = "") -> str:
    """'oficio' o 'curso' según el nombre (ver las listas de arriba)."""
    n = plano(nombre)
    if _CURSO.search(n) and not re.search(r"\b(electricista|gasista|soldad|mecanic|peluquer|cocin|pastel|panader)", n):
        return "curso"
    return "oficio" if _OFICIO.search(n) else "curso"


# Área del catálogo (slugs de areas_conocimiento) que más se parece a cada familia o sector.
# Las familias sin un área parecida (gastronomía, estética, turismo, deporte, arte...) quedan vacías.
AREA_POR_CATEGORIA = {
    # Ciudad (sector del buscador o primera palabra clave de Educación No Formal)
    "informatica": "tecnologia", "tecnologia": "tecnologia", "informatica multimedia y tecnologia": "tecnologia",
    "administracion": "negocios", "administracion y gestion": "negocios",
    "diseno": "diseno", "indumentaria": "diseno", "tecnicas artesanales": "diseno",
    "construccion": "arquitectura", "mantenimiento y construccion": "arquitectura",
    "energia": "ingenieria", "industria": "ingenieria", "automotriz": "ingenieria",
    "salud": "salud", "prevencion en salud": "salud",
    "comunicacion": "comunicacion", "industrias culturales": "comunicacion",
    "educacion": "sociales", "extension a la comunidad": "sociales", "servicios personales": "sociales",
    "sustentabilidad": "ambiente",
    # Provincia (familia profesional del IPFL)
    "actividades agropecuarias": "ambiente", "actividades pesqueras": "ambiente",
    "administracion y comercializacion": "negocios", "aeronautica": "ingenieria",
    "comunicacion social": "comunicacion", "construcciones": "arquitectura", "cuero y calzado": "diseno",
    "cuidados y servicios sociocomunitarios": "sociales", "electromecanica": "ingenieria",
    "electronica": "ingenieria", "energia electrica": "ingenieria", "hidrocarburos": "ingenieria",
    "industria alimentaria": "ingenieria", "industria grafica": "diseno", "industria papelera": "ingenieria",
    "industria plastica": "ingenieria", "industrias culturales y creativas": "comunicacion",
    "madera y mueble": "diseno", "metalmecanica": "ingenieria", "oficios artesanales": "diseno",
    "seguridad y medio ambiente": "ambiente", "telecomunicaciones": "tecnologia",
    "textil e indumentaria": "diseno", "logistica y transporte": "negocios",
}
# En la Ciudad, peluquería y estética figuran bajo "Salud": no son del área salud del catálogo.
_SIN_AREA = re.compile(r"\b(peluquer|barber|manicur|depila|maquill|estetic|unas|cosmetolog|colorista)")


def area_de(categoria: str, nombre: str) -> str:
    if _SIN_AREA.search(plano(nombre)):
        return ""
    return AREA_POR_CATEGORIA.get(plano(categoria), "")


# ==============================================================================================
# 1. Ciudad de Buenos Aires
# ==============================================================================================

# Nombre lindo de cada sector del buscador porteño (vienen en mayúsculas).
_CATEGORIA_CABA = {
    "informatica": "Informática", "tecnologia": "Tecnología", "administracion": "Administración",
    "diseno": "Diseño", "construccion": "Construcción", "gastronomia": "Gastronomía", "energia": "Energía",
    "industria": "Industria", "salud": "Salud", "automotriz": "Automotriz", "educacion": "Educación",
    "turismo": "Turismo", "deporte": "Deporte", "tecnicas artesanales": "Técnicas artesanales",
    "artistica y expresion": "Artística y expresión", "indumentaria": "Indumentaria",
    "comunicacion": "Comunicación", "seguridad": "Seguridad", "estetica personal": "Estética personal",
    "industrias culturales": "Industrias culturales", "administracion y gestion": "Administración y gestión",
    "mantenimiento y construccion": "Mantenimiento y construcción", "industriaseguridad": "Industria",
}


def _categoria_caba(f: dict[str, Any]) -> str:
    sector = limpio(f.get("sector"))
    if sector:
        return _CATEGORIA_CABA.get(plano(sector), sector.capitalize())
    # Educación No Formal no trae sector: su primera palabra clave es la familia ("Gastronomía, ...").
    primera = limpio((f.get("palabrasClave") or "").split(",")[0])
    if primera and len(primera) > 3 and plano(primera) not in ("educacion no formal",):
        return primera[:1].upper() + primera[1:]
    return ""


def _institucion_caba(f: dict[str, Any]) -> str:
    lugar = limpio(f.get("lugar"))
    m = re.match(r"(?i)^CFP\s+(.+)$", lugar)
    if m:
        return f"Centro de Formación Profesional {m.group(1)}"
    m = re.match(r"(?i)^CENOF\s+(.+)$", lugar)
    if m:
        return f"Centro de Educación No Formal {m.group(1).title()}"
    if "talentotech" in (f.get("inscripcion") or "") or plano(lugar) == "talento tech":
        return "Talento Tech"
    # Centros que el buscador nombra sin la sigla ("ISAURO ARANCIBIA") pero cuya área dice qué son.
    if f.get("area") == "Centro de Formación Profesional" and lugar:
        return f"Centro de Formación Profesional {sin_mayusculas_gritadas(lugar).title()}"
    if f.get("area") == "Educación No Formal" and lugar:
        return f"Centro de Educación No Formal {lugar.title()}"
    return lugar


_MODALIDAD = {"presencial": "presencial", "hibrida": "mixta", "presencial hibrida": "mixta", "virtual": "virtual"}


def _duracion_caba(valores: Iterable[str]) -> str:
    """La duración tal como la escribe la fuente; si un mismo curso trae varias, todas."""
    vistos: list[str] = []
    for v in valores:
        v = limpio(v)
        if v and not re.match(r"^0 ", v) and v not in vistos:
            vistos.append(v)
    return " / ".join(vistos)[:80]


def leer_requisitos_fp(cliente: Cliente, crudo: Path) -> dict[str, str]:
    """{nombre plano: requisitos} del PDF de requisitos de los CFP de la Ciudad.

    El PDF es una planilla de dos columnas (oferta, requisitos). Se lee con pdftotext -tsv: cada
    palabra con su posición. Las palabras de la izquierda forman el nombre de cada fila y las de la
    derecha se asignan a la fila más cercana en altura (las celdas de varios renglones centran el
    nombre). Si en una fila hay palabras de la derecha encimadas (texto que se desborda en el PDF),
    esos requisitos no se usan: quedarían mal leídos.
    """
    destino = crudo / "requisitos_fp.pdf"
    if not destino.exists():
        r = cliente.get(CABA_REQUISITOS_PDF)
        if r is None:
            return {}
        destino.write_bytes(r.content)
    try:
        tsv = subprocess.run(["pdftotext", "-tsv", str(destino), "-"], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        print("  pdftotext no está o falló: los CFP quedan sin requisitos")
        return {}
    return requisitos_desde_tsv(tsv)


def requisitos_desde_tsv(tsv: str, corte_x: float = 400.0) -> dict[str, str]:
    palabras: list[tuple[int, float, float, float, str]] = []  # página, x, y, ancho, texto
    for linea in tsv.splitlines()[1:]:
        c = linea.split("\t")
        if len(c) < 12 or c[0] != "5" or not c[11].strip():
            continue
        palabras.append((int(c[1]), float(c[6]), float(c[7]), float(c[8]), c[11]))
    salida: dict[str, str] = {}
    for pagina in sorted({p[0] for p in palabras}):
        de_pag = [p for p in palabras if p[0] == pagina]
        filas_izq = _renglones([p for p in de_pag if p[1] < corte_x])
        der = [p for p in de_pag if p[1] >= corte_x]
        # Alturas donde hay texto desbordado (palabras que se pisan): las filas cercanas no se usan.
        malas = [a[2] for a in der for b in der
                 if a is not b and abs(a[2] - b[2]) < 3 and a[1] < b[1] < a[1] + a[3] - 1]
        asignadas: dict[int, list[tuple[int, float, float, float, str]]] = {}
        for p in der:
            if not filas_izq:
                break
            i = min(range(len(filas_izq)), key=lambda k: abs(filas_izq[k][0] - p[2]))
            asignadas.setdefault(i, []).append(p)
        for i, (_, nombre) in enumerate(filas_izq):
            ps = sorted(asignadas.get(i, []), key=lambda p: (round(p[2]), p[1]))
            if not ps or plano(nombre) in ("oferta",):
                continue
            if _encimadas(ps) or any(abs(p[2] - y) < 20 for p in ps for y in malas):
                continue
            texto = limpio(" ".join(p[4] for p in ps))
            if texto[:1].islower():  # empieza a mitad de frase: es la cola de otra celda
                continue
            salida[plano(nombre)] = texto
    return salida


def _renglones(ps: list[tuple[int, float, float, float, str]]) -> list[tuple[float, str]]:
    """Agrupa palabras en renglones por altura: [(y, texto)]."""
    renglones: list[list[tuple[int, float, float, float, str]]] = []
    for p in sorted(ps, key=lambda p: (p[2], p[1])):
        if renglones and abs(renglones[-1][0][2] - p[2]) < 3:
            renglones[-1].append(p)
        else:
            renglones.append([p])
    return [(r[0][2], limpio(" ".join(w[4] for w in sorted(r, key=lambda w: w[1])))) for r in renglones]


def _encimadas(ps: list[tuple[int, float, float, float, str]]) -> bool:
    """¿Hay dos palabras en el mismo renglón que se pisan? (señal de texto desbordado)."""
    for a in ps:
        for b in ps:
            if a is not b and abs(a[2] - b[2]) < 3 and a[1] < b[1] < a[1] + a[3] - 1:
                return True
    # Renglones a distinta altura que no siguen el paso normal (~14 pt) también son desborde.
    ys = sorted({round(p[2]) for p in ps})
    return any(0 < b - a < 8 for a, b in zip(ys, ys[1:]))


def leer_caba(cliente: Cliente, crudo: Path, hoy: str) -> list[dict[str, str]]:
    destino = crudo / "caba_formaciones.json"
    r = cliente.get(CABA_API)
    if r is not None:
        destino.write_text(r.text)
    elif not destino.exists():
        print("CABA: el buscador no contestó")
        return []
    formaciones = json.loads(destino.read_text())
    requisitos_fp = leer_requisitos_fp(cliente, crudo)

    # Un mismo curso en el mismo centro aparece una vez por comisión (días/horarios): se junta.
    grupos: dict[tuple[str, str], list[dict[str, Any]]] = {}
    excluidas = 0
    for f in formaciones:
        area_buscador = f.get("area") or ""
        nombre = sin_mayusculas_gritadas(limpio(f.get("name")))
        if area_buscador == "Formación Técnica Superior" or plano(nombre).startswith("tecnicatura") \
                or plano(f.get("tipoCertificacion") or "") == "tecnicatura":
            excluidas += 1
            continue
        institucion = _institucion_caba(f)
        if not nombre or not institucion or plano(institucion) == "asincronico":
            excluidas += 1
            continue
        grupos.setdefault((plano(nombre), plano(institucion)), []).append({**f, "_nombre": nombre, "_inst": institucion})

    filas = []
    for comisiones in grupos.values():
        f = comisiones[0]
        nombre, institucion = f["_nombre"], f["_inst"]
        area_buscador = f.get("area") or ""
        es_fp = area_buscador == "Centro de Formación Profesional"
        es_enof = area_buscador == "Educación No Formal"
        es_talento = institucion == "Talento Tech"
        categoria = _categoria_caba(f)
        modalidades = {_MODALIDAD.get(plano(c.get("modalidad") or ""), "") for c in comisiones} - {""}
        modalidad = modalidades.pop() if len(modalidades) == 1 else ("mixta" if modalidades else "")
        tipo_cert = limpio(f.get("tipoCertificacion"))
        if es_fp:
            certificacion = "Certificado oficial de validez nacional"
            gratuito, fuente_gratis = "si", CABA_FP_PAGINA
            requisitos = requisitos_fp.get(plano(nombre), "")
        elif es_enof:
            certificacion = {"constancia enof": "Constancia de Educación No Formal",
                             "certific cl": "Certificado de Capacitación Laboral"}.get(plano(tipo_cert), tipo_cert)
            gratuito, fuente_gratis = "si", CABA_ENOF_PAGINA
            requisitos = "Mayores de 16 años"
        elif es_talento:
            certificacion = {"certifica google": "Certificación de Google",
                             "certifica ibm": "Certificación de IBM"}.get(plano(tipo_cert), tipo_cert)
            gratuito, fuente_gratis = "si", CABA_TALENTO_PAGINA
            requisitos = ""
        else:
            certificacion, gratuito, requisitos = tipo_cert, "", ""
        inscripcion = limpio(f.get("inscripcion"))
        filas.append({
            "tipo": clasificar(nombre, categoria),
            "nombre": nombre[:120],
            "institucion": institucion[:160],
            "categoria": categoria[:80],
            "area": area_de(categoria, nombre),
            "descripcion": recortar(limpio(f.get("descripcion")), 1200),
            "duracion": _duracion_caba(c.get("duracion") or "" for c in comisiones),
            "modalidad": modalidad,
            "localidad": "CABA",
            "provincia": "Ciudad de Buenos Aires",
            "requisitos": recortar(requisitos, 400),
            "gratuito": gratuito,
            "certificacion": certificacion[:80] if len(certificacion) >= 2 else "",
            "sitio_web": inscripcion if inscripcion.startswith("https://") else CABA_BUSCADOR,
            "fuente": CABA_API,
            "verificado_en": hoy,
            "_respaldo": fuente_gratis if gratuito else "",
        })
    print(f"CABA: {len(formaciones)} comisiones -> {len(filas)} filas ({excluidas} comisiones fuera: tecnicaturas o sin centro); "
          f"requisitos del PDF para {sum(1 for f in filas if f['requisitos'] and f['institucion'].startswith('Centro de Formación Profesional'))} filas de CFP")
    return filas


# ==============================================================================================
# 2. Provincia de Buenos Aires (IPFL)
# ==============================================================================================

def _opciones(html: str, nombre_select: str) -> list[tuple[str, str]]:
    i = html.find(f'name="{nombre_select}"')
    j = html.find("</select>", i)
    return [(v, limpio(t)) for v, t in re.findall(r'<option[^>]*value="([^"]*)"[^>]*>\s*([^<]*)', html[i:j])]


def tarjetas_ipfl(html: str) -> list[dict[str, str]]:
    """Las tarjetas de curso de una página del buscador del IPFL."""
    salida = []
    for c in re.findall(r'(?s)<a href="/detalle-de-curso/(\d+)" class="card-course">(.*?)</a>', html):
        id_, cuerpo = c
        def campo(patron: str) -> str:
            m = re.search(patron, cuerpo, re.S)
            return limpio(re.sub(r"<[^>]+>", " ", m.group(1))) if m else ""
        lugar = campo(r'<span class="group-title">Lugar de dictado</span>\s*<span[^>]*>(.*?)</span>')
        salida.append({
            "id": id_,
            "familia": campo(r'<span class="card-course__family">(.*?)</span>'),
            "nombre": campo(r'<h3 class="card-course__title">(.*?)</h3>'),
            "cfl": campo(r'<span class="text-primary-400">(.*?)</span>'),
            "inicio": campo(r"<time[^>]*>(.*?)</time>"),
            "lugar": lugar,
        })
    return salida


def leer_pba(cliente: Cliente, crudo: Path, hoy: str, guardado: bool = False) -> list[dict[str, str]]:
    """Con ``guardado`` no recorre los municipios: usa las tarjetas de la última corrida."""
    destino = crudo / "pba_ipfl.json"
    portada = cliente.get(PBA_BUSCADOR + "/")
    if portada is None:
        print("PBA: el buscador no contestó")
        return []
    municipios = [(v, t) for v, t in _opciones(portada.text, "district") if v]
    # Los nombres de curso del filtro vienen bien escritos ("Cocina libre de gluten"); las
    # tarjetas, en Mayúscula Cada Palabra. Se usa el del filtro cuando coincide.
    nombres_filtro = {plano(t): t for v, t in _opciones(portada.text, "course") if v != "0"}

    tarjetas: list[dict[str, str]] = []
    if guardado and destino.exists():
        anterior = json.loads(destino.read_text())
        tarjetas, hoy = anterior["tarjetas"], anterior["fecha"]
        municipios = []
    for id_muni, muni in municipios:
        consulta = {"district": id_muni, "professional": "0", "course": "0"}
        url_muni = PBA_BUSCADOR + "/?" + urlencode(consulta)
        r = cliente.get(url_muni)
        if r is None:
            continue
        de_muni = tarjetas_ipfl(r.text)
        pagina = 2
        tiene_mas = 'data-next-page="2"' in r.text
        while tiene_mas and pagina < 400:
            r2 = cliente.get(PBA_BUSCADOR + "/courses/load-more?" + urlencode({**consulta, "page": pagina}),
                             headers={"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"})
            if r2 is None:
                break
            datos = r2.json()
            de_muni += tarjetas_ipfl(datos.get("html", ""))
            tiene_mas = bool(datos.get("hasMore"))
            pagina = int(datos.get("nextPage") or pagina + 1)
        for t in de_muni:
            t.update(municipio=muni, fuente=url_muni)
        tarjetas += de_muni
        print(f"  PBA {muni}: {len(de_muni)} comisiones")
    if municipios:
        destino.write_text(json.dumps({"fecha": hoy, "tarjetas": tarjetas}, ensure_ascii=False, indent=1))

    filas: dict[tuple[str, str, str], dict[str, str]] = {}
    for t in tarjetas:
        if not t["nombre"] or not t["cfl"]:
            continue
        nombre = nombres_filtro.get(plano(t["nombre"]), t["nombre"])
        institucion = re.sub(r"^CFL\b", "Centro de Formación Laboral", t["cfl"])
        clave = (plano(nombre), plano(institucion), plano(t["municipio"]))
        if clave in filas:
            continue
        filas[clave] = {
            "tipo": clasificar(nombre, t["familia"]),
            "nombre": nombre[:120],
            "institucion": institucion[:160],
            "categoria": t["familia"][:80],
            "area": area_de(t["familia"], nombre),
            "descripcion": "",
            "duracion": "",
            "modalidad": "",
            "localidad": t["municipio"],
            "provincia": "Buenos Aires",
            "requisitos": "",
            "gratuito": "si",
            "certificacion": "Reconocimiento oficial",
            "sitio_web": PBA_BUSCADOR,
            "fuente": t["fuente"],
            "verificado_en": hoy,
            "_respaldo": PBA_IPFL_PAGINA,
        }
    print(f"PBA: {len(tarjetas)} comisiones en {len({t['municipio'] for t in tarjetas})} municipios -> {len(filas)} filas")
    return list(filas.values())


# ==============================================================================================
# 3. EMAD
# ==============================================================================================

def ficha_emad(html: str, url: str, hoy: str) -> dict[str, str] | None:
    t = texto_de_html(html)
    m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    nombre = limpio(re.sub(r"<[^>]+>", " ", m.group(1))) if m else ""
    if not nombre:
        return None
    fin = t.find("Ayudanos a mejorar")
    cuerpo = t[:fin] if fin > 0 else t

    def dato(patron: str) -> str:
        mm = re.search(patron, cuerpo, re.I)
        return limpio(mm.group(1)) if mm else ""

    # El nombre aparece también en el menú de la escuela: la descripción es lo que sigue al título
    # (el h1) hasta "Compartir en redes".
    tras_titulo = texto_de_html(html[m.end():])
    k = tras_titulo.find("Compartir en redes")
    descripcion = tras_titulo[:k].strip() if k > 0 else ""
    if "Información general" not in cuerpo:
        # La página del curso en espacios abiertos no tiene ficha: su texto es la descripción.
        descripcion = dato(r"Compartir en redes\s+(.*)$")
    titulo = dato(r"(?:Título|Certificado) que otorga:\s*(.*?)\s+Duración")
    anios = dato(r"Duración total de la carrera \(en años\):\s*(\d+)") or dato(r"Duración total del curso\s*\(en años\):\s*(\d+)")
    duracion = f"{anios} años" if anios else dato(r"duración de (\w+ años)")
    modalidad = dato(r"Modalidad:\s*(Presencial|Virtual|Híbrida|Mixta)")
    gratuita = re.search(r"Modalidad:\s*\w+\s+Gratuita", cuerpo) is not None
    nivel = dato(r"Nivel educativo requerido:\s*(.*?)(?:\s+Equipo docente|$)")
    return {
        "tipo": "curso",
        "nombre": nombre[:120],
        "institucion": EMAD_INSTITUCION,
        "categoria": "Teatro",
        "area": "",
        "descripcion": recortar(descripcion, 1200),
        "duracion": duracion,
        "modalidad": {"presencial": "presencial", "virtual": "virtual", "hibrida": "mixta", "mixta": "mixta"}.get(plano(modalidad), ""),
        "localidad": "CABA",
        "provincia": "Ciudad de Buenos Aires",
        "requisitos": nivel,
        "gratuito": "si" if gratuita else "",
        "certificacion": (f"Título: {titulo.title()}" if titulo.lower().startswith(("actor",)) else (f"Certificado: {titulo.title()}" if titulo else ""))[:80],
        "sitio_web": url,
        "fuente": url,
        "verificado_en": hoy,
        "_respaldo": "",
    }


def leer_emad(cliente: Cliente, crudo: Path, hoy: str) -> list[dict[str, str]]:
    """Cada página se guarda en crudo/emad/; si el sitio no contesta se usa la copia guardada."""
    filas = []
    (crudo / "emad").mkdir(parents=True, exist_ok=True)
    for url in EMAD_PAGINAS:
        copia = crudo / "emad" / (url.rstrip("/").rsplit("/", 1)[-1] + ".html")
        r = cliente.get(url)
        if r is not None:
            copia.write_text(r.text)
        elif copia.exists():
            print(f"  EMAD: {url} no contestó; se usa la copia guardada")
        else:
            continue
        f = ficha_emad(copia.read_text(), url, hoy)
        if f:
            filas.append(f)
    print(f"EMAD: {len(filas)} filas")
    return filas


# ==============================================================================================
# Salida
# ==============================================================================================

def escribir(filas: list[dict[str, str]], salida: Path) -> None:
    vistas: set[tuple[str, str, str, str]] = set()
    unicas = []
    for f in filas:
        clave = (f["tipo"], f["nombre"].lower(), f["institucion"].lower(), f["localidad"].lower())
        if clave not in vistas:
            vistas.add(clave)
            unicas.append(f)
    salida.parent.mkdir(parents=True, exist_ok=True)
    with salida.open("w", newline="", encoding="utf-8") as archivo:
        w = csv.DictWriter(archivo, fieldnames=COLUMNAS, extrasaction="ignore")
        w.writeheader()
        w.writerows(unicas)
    print(f"{len(unicas)} filas -> {salida}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--salida", default="data/oficios/oficios_y_cursos.csv")
    p.add_argument("--crudo", default="data/oficios", help="dónde guardar lo leído tal cual (JSON, PDF)")
    p.add_argument("--sin-pba", action="store_true", help="no recorrer la Provincia (son unos 1.000 pedidos)")
    p.add_argument("--pba-guardado", action="store_true", help="la Provincia, de lo leído en la última corrida")
    a = p.parse_args()
    crudo = Path(a.crudo)
    crudo.mkdir(parents=True, exist_ok=True)
    hoy = date.today().isoformat()
    cliente = Cliente()
    filas = leer_caba(cliente, crudo, hoy)
    filas += leer_emad(cliente, crudo, hoy)
    if not a.sin_pba:
        filas += leer_pba(cliente, crudo, hoy, guardado=a.pba_guardado)
    escribir(filas, Path(a.salida))


if __name__ == "__main__":
    main()
