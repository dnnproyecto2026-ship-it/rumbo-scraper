"""Paraguay: the "Registro Nacional de Ofertas Académicas" of the CONES (Consejo Nacional de Educación Superior). One page per
institution with a table: program, type (Pregrado, Grado, Postgrado), campus, faculty, resolution and state. The registry gives
no duration nor degree title. Campuses are written as "Departamento/Ciudad"; a bare "Central" is the city of the institution's own
address on the page, and a campus whose city is not said ("Campus Itapúa") goes, as written, to `observaciones`. Programs declared INACTIVO are left out, and so are the rows that are acts and not programs
(rectifications, transfers, the closing of a past class...) and the postgraduate ones whose name does not say which level they are: `leer` returns them apart."""
import csv
import html
import re
import sys
import unicodedata
from pathlib import Path

COLUMNAS = ("pais", "codigo_universidad", "universidad", "tipo_institucion", "gestion", "programa", "nivel", "titulo",
            "grado_academico", "duracion_anios", "modalidad", "area", "acreditada", "observaciones", "sedes", "ofertas", "fuente_url")
NO_ES_PROGRAMA = re.compile(r"^(rectifica|transl?ado|traslado|unificacion|aprobacion|facultad\b|habilitacion|ampliacion|cierre|"
                            r"modificacion|cambio de|actualizacion|ajuste|rediseno|nueva\b|renovacion|"
                            r"reestructuracion|comando de|interes educativo|post? ?titulo|didactica universitaria$)|\bcohorte\b")
POSGRADO = [(r"^(programa de )?(post?doctorado|posdoctorado)", None), (r"doctorado|^doctor\b", "doctorado"),
            (r"maestria|\bmaster(ado)?\b|magister", "maestria"), (r"especiali[sz]a|especialista|residencia", "especializacion"),
            (r"diplomado|^diploma\b|capacitacion|^curso\b", "diplomado")]
MODALIDAD = [(r"semi ?-?presencial|blended|hibrid", "semipresencial"), (r"a distancia|virtual|\bead\b|on ?-?line", "distancia"),
             (r"presencial", "presencial")]
# state universities and institutes: national universities, armed forces, police, prosecution, health ministry, state arts and teaching ones
PUBLICAS = re.compile(r"^universidad nacional|politecnica taiwan|^comando de|altos estudios estrategicos|educacion policial|ministerio publico|"
                      r"instituto nacional de (salud|educacion superior)|bellas artes")
ENTRE_PARENTESIS = re.compile(r"\s*\(([^()]*)\)")
# "Obstetricia / Res. MEC N° 1282/1980 Ley 663/1960": the act is not the name
COLA_ACTO = re.compile(r"\s*[/–-]\s*(Res\.|Resoluci[oó]n|Acta|Ley|Dec\.|Decreto)\s.*$", re.I)
COLA_MODALIDAD = re.compile(r"\s*[-–—]?\s*(en |con )?(la )?(modalidad|educaci[oó]n a distancia|ead$)\b.*$", re.I)


# plain typing mistakes of the registry -> the word meant. Only those with one possible reading.
ERRATAS = {
    "Licencitura": "Licenciatura", "Lienciatura": "Licenciatura", "Licenatura": "Licenciatura", "Lic. en": "Licenciatura en",
    "Lic. En": "Licenciatura en", "Licenciado/a en": "Licenciatura en", "Licenciado en": "Licenciatura en", "Licenciatura e ": "Licenciatura en ",
    "Masterado en": "Maestría en", "Maestra en": "Maestría en", "Ingemería": "Ingeniería", "Ingeniera en": "Ingeniería en",
    "Agronómic": "Agronómica", "Ambietales": "Ambientales", "Adaministración": "Administración", "Cuidades Inteligentes": "Ciudades Inteligentes",
    "en Filosofa": "en Filosofía", "Cardiologiía": "Cardiología", "Compliace": "Compliance", "Conociminto": "Conocimiento",
    "Documentológic a": "Documentológica", "Educacioón": "Educación", "Evalucaión": "Evaluación", "Psicología Forence": "Psicología Forense",
    "Gerontolía": "Gerontología", "Negocios Internaciones": "Negocios Internacionales", "Maestría en iseño": "Maestría en Diseño",
    "Nueropediatría": "Neuropediatría", "Bilinguistico": "Bilingüístico", "Aérea de": "Área de",
    "Enseñanza de Ia": "Enseñanza de la", "Química Industria": "Química Industrial", "Contador Pública": "Contador Público",
    "en Enfermiza": "en Enfermería", "Ciencias Contable": "Ciencias Contables", "Sistemas Informáticas": "Sistemas Informáticos",
}
ERRATA = re.compile("|".join(rf"(?<!\w){re.escape(k)}" + ("" if k.endswith(" ") else r"(?!\w)") for k in ERRATAS))
# what a resolution adds after the name: the act it corrects, the degree it gives
COLA_TRAMITE = re.compile(r"[\s,;(–-]*(rectificaci[oó]n( de)? horas|t[ií]tulo otorgado|habilitaci[oó]n provisoria|pregrado$|/? ?(nota|res\.?) mec\b|"
                          r"licenciado/a en .*\) - \(|\s[–-] m[aá]g[ií]ster (en|profesional|scientiae)\b).*$", re.I)
CORTADO = re.compile(r"(\b(de|del|en|y|e|la|las|los|sus|con|con [eé]nfasis)|[:,/(])$", re.I)


def _k(t: str) -> str:
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9()/-]+", " ", t).split())


def _texto(t: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", t)).split())


def modalidad_de(nombre: str) -> str:
    k = _k(nombre)
    return next((m for patron, m in MODALIDAD if re.search(patron, k)), "")


def programa_de(nombre: str) -> str:
    """The name without the modality, which has its own column, nor what the resolution adds to it, and with the plain typing
    mistakes corrected. Any other parenthesis stays. Empty when the registry cut the name short."""
    nombre = COLA_TRAMITE.sub("", re.sub(r"\ben(?=[A-ZÁÉÍÓÚ])", "en ", nombre))
    nombre = ERRATA.sub(lambda m: ERRATAS[m[0]], nombre)
    nombre = ENTRE_PARENTESIS.sub(lambda m: "" if modalidad_de(m[1]) else m[0], nombre)
    nombre = COLA_MODALIDAD.sub("", COLA_ACTO.sub("", nombre)).strip(" .-–—,“”\"")
    return "" if CORTADO.search(nombre) else nombre


def nivel_de(nombre: str, tipo: str) -> str | None:
    """The registry's type decides between degree and postgraduate; the name says which postgraduate level it is."""
    k, tipo = _k(nombre), _k(tipo)
    if NO_ES_PROGRAMA.search(k):
        return None
    if tipo in ("pregrado", "grado") and re.search(r"^(capacitacion|curso)\b", k):
        return "diplomado"
    if tipo == "pregrado":
        return "tecnicatura"
    if tipo == "grado":
        if re.search(r"^(tecnicatura|tecnico)\b", k):
            return "tecnicatura"
        # some master's degrees, doctorates and short courses are registered as "Grado": their own name says what they are
        if re.search(r"^(doctorado|maestria|master(ado)?|especiali[sz]acion|diplomado|capacitacion|curso)\b", k):
            return next(n for patron, n in POSGRADO if n and re.search(patron, k))
        return "grado"
    if tipo == "postgrado":
        return next((n for patron, n in POSGRADO if re.search(patron, k)), None)
    return None


DEPARTAMENTOS = {
    "Capital": "Asunción", "Concepción": "Concepción, Horqueta, Yby Yaú=yby ya ?u, Vallemí",
    "San Pedro": "San Pedro del Ycuamandiyú=san pedro del y[ck]uamand[a-z]+, San Estanislao, Choré, Santa Rosa del Aguaray, Guayaibí=gua(jayv|yaib)i, "
                 "General Elizardo Aquino=(gral|general)( e)? aquino, Itacurubí del Rosario, Capiibary, 25 de Diciembre",
    "Cordillera": "Caacupé, Piribebuy, Eusebio Ayala, Atyrá", "Guairá": "Villarrica=villarri ?ca, Iturbe, Colonia Independencia=colonia independenci ?a",
    "Caaguazú": "Coronel Oviedo=(coronel|cnel) oviedo, Juan Eulogio Estigarribia=(juan|j) eulogio estigarribia|campo 9, Vaquería, "
                "Juan Manuel Frutos, 3 de Febrero=tres de febrero, Caaguazú",
    "Caazapá": "San Juan Nepomuceno, Yuty, Caazapá", "Paraguarí": "Carapeguá, La Colmena, Ybycuí, Paraguarí",
    "Itapúa": "Encarnación, Hohenau, Obligado, Natalio, María Auxiliadora, Coronel Bogado, San Pedro del Paraná, Cambyretá, Edelira, "
              "General Artigas, Capitán Meza=capitan me[sz]a, Mayor Otaño=mayor (julio dionisio )?otano",
    "Misiones": "San Juan Bautista, San Ignacio Guazú=san ignacio( gua[zs]u)?|^unidad pedagogica ignacio guazu, Ayolas, Santa María de Fe",
    "Alto Paraná": "Ciudad del Este=(ciu ?da ?d|cuidad) ?del? ?este|\\bcde, Hernandarias, Minga Guazú, Presidente Franco=(presidente|pdte|pte) franco, "
                   "Santa Rita(?! del), San Cristóbal, Juan León Mallorquín, Juan Emilio O'Leary=juan e o l eary, San Alberto, Naranjal, Itakyry",
    "Central": "San Lorenzo, Luque, Ñemby, Lambaré, Fernando de la Mora=(fernan ?do|fdo) de la mora, Itauguá=itau?gua, Capiatá, Itá, "
               "Ypacaraí, Limpio, Mariano Roque Alonso, Villa Elisa, Guarambaré, Villeta",
    "Ñeembucú": "Pilar", "Amambay": "Pedro Juan Caballero=pedro j(uan)? caballero, Bella Vista",
    "Canindeyú": "Salto del Guairá=saltos? del guaira, Curuguaty, Katueté, La Paloma del Espíritu Santo, Nueva Esperanza, Villa Ygatimí, "
                 "General Francisco Caballero Álvarez",
    "Presidente Hayes": "Villa Hayes", "Boquerón": "Filadelfia, Loma Plata", "Alto Paraguay": "Fuerte Olimpo",
}
CAMPUS_CENTRAL = re.compile(r"^(sede ?)?centra(l)?( sede)?( campus universitario)?$")


def _ciudades_conocidas() -> list[tuple[re.Pattern, str]]:
    salida = []
    for departamento, lista in DEPARTAMENTOS.items():
        for item in lista.split(", "):
            ciudad, _, patron = item.partition("=")
            ciudad = ciudad.split("(?!")[0]
            patron = patron or _plano(ciudad) + (r"(?! del\b)" if "(?!" in item else "")
            salida.append((re.compile(rf"\b(?:{patron})\b"), f"{departamento}/{ciudad}"))
    return salida


def _plano(t: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", _k(t)).split())


CIUDADES = _ciudades_conocidas()


def ciudades_de(sede: str) -> list[str]:
    """The cities a campus names. "Caaguazú/Coronel Oviedo" is the department and its city: only the city stays."""
    k = _plano(sede)
    halladas = [c for patron, c in CIUDADES if patron.search(k)]
    if len(halladas) > 1:
        halladas = [c for c in halladas if len(set(c.split("/"))) > 1 or not any(o != c and o.split("/")[0] == c.split("/")[0] for o in halladas)]
    return halladas


def departamento_de(sede: str) -> str:
    """The department of a campus that does not say its city. "Central" is not one: it is the main campus."""
    k = _plano(sede)
    return next((d for d in DEPARTAMENTOS if d not in ("Central", "Capital") and re.search(rf"\b{_plano(d)}\b", k)), "")


def ciudad_propia(pagina: str) -> list[str]:
    """The city of the institution's address, above the table."""
    cabeza = pagina[:pagina.find("<table")]
    m = re.search(r"Ciudad:(.{2,200}?)(?:URL:|Resoluciones|$)", _texto(cabeza)) or re.search(r"Direcci[oó]n:(.{2,200}?)(?:URL:|Resoluciones|$)", _texto(cabeza))
    return ciudades_de(m[1])[-1:] if m else []


def filas_de(pagina: str) -> list[dict]:
    """The rows of the registry's tables (the National University's has other columns); their <tr> are not always closed."""
    filas = []
    for tabla in re.findall(r"<table.*?</table>", pagina, re.S):
        cabeza = None
        for f in re.split(r"<tr[^>]*>", tabla)[1:]:
            celdas = [_texto(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", f, re.S)]
            if celdas and re.match(r"carrera\s*(o|/)\s*programa", _k(celdas[0])):
                cabeza = [_k(c).split()[0] if c else "" for c in celdas]
                cabeza[0] = "programa"
            elif cabeza and len(celdas) == len(cabeza) and celdas[0]:
                filas.append(dict(zip(cabeza, celdas)))
    return filas


def leer(pagina: str, institucion: str, url: str) -> tuple[list[dict], list[tuple[str, str, str]]]:
    codigo = re.sub(r"[^a-z0-9]+", "-", _k(institucion)).strip("-")
    propia = ciudad_propia(pagina)
    salida: dict[tuple, dict] = {}
    fuera = []
    for fila in filas_de(pagina):
        crudo, tipo, estado = fila["programa"], fila.get("tipo", ""), fila.get("estado", "")
        nivel, programa = nivel_de(crudo, tipo), programa_de(crudo)
        if "inactiv" in _k(estado) or not nivel or not programa:
            fuera.append((crudo, tipo, estado))
            continue
        f = salida.setdefault((_k(programa), nivel), {
            **dict.fromkeys(COLUMNAS, ""), "pais": "PRY", "codigo_universidad": codigo, "universidad": institucion,
            "tipo_institucion": "Universidad" if _k(institucion).startswith("universidad") else "Instituto superior",
            "gestion": "Pública" if PUBLICAS.search(_k(institucion)) else "Privada",
            "programa": programa, "nivel": nivel, "fuente_url": url, "sedes": [], "modalidad": set(), "observaciones": [], "ofertas": []})
        modalidad = modalidad_de(crudo)
        f["modalidad"].add(modalidad)
        sede = fila.get("sede", "").strip(" .-")
        lugares = ciudades_de(sede) or (propia if CAMPUS_CENTRAL.search(_plano(sede)) else [])
        f["sedes"] += [c for c in lugares if c not in f["sedes"]]
        if sede and not lugares and sede not in f["observaciones"]:
            f["observaciones"].append(sede)
        for lugar in lugares or ([departamento_de(sede) + "/"] if departamento_de(sede) else []):
            if (oferta := f"{modalidad or 'presencial'}@{lugar}") not in f["ofertas"]:
                f["ofertas"].append(oferta)
    for f in salida.values():
        if len(f["modalidad"]) > 1 and "" in f["modalidad"]:
            f["modalidad"].add("presencial")
        f["modalidad"] = "; ".join(sorted(m for m in f["modalidad"] if m))
        f["ofertas"] = "; ".join(f["ofertas"])
        f["sedes"] = "; ".join(f["sedes"])
        f["observaciones"] = "sede según el registro: " + "; ".join(f["observaciones"]) if f["observaciones"] else ""
    return list(salida.values()), fuera


def main() -> None:
    """LISTA.tsv (page address, institution) and the folder with each saved page -> programas.csv."""
    lista, carpeta, salida = sys.argv[1:4]
    todas, fuera = [], []
    for linea in Path(lista).read_text(encoding="utf-8").splitlines():
        url, institucion = linea.split("\t")
        nombre = re.sub(r"\s+[–-]\s+[A-Z]{2,}$", "", institucion.strip()).replace("del Guaira", "del Guairá")
        pagina = Path(carpeta, url.rstrip("/").split("/")[-1] + ".html").read_text(encoding="utf-8", errors="ignore")
        filas, otras = leer(pagina, nombre, url)
        if not filas:
            print(f"sin programas: {nombre}")
        todas += filas
        fuera += [(nombre, *o) for o in otras]
    with open(salida, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, COLUMNAS, lineterminator="\n")
        w.writeheader()
        w.writerows(todas)
    print(f"{len(todas)} programas de {len({f['codigo_universidad'] for f in todas})} instituciones; {len(fuera)} filas fuera")
    for f in fuera:
        print("  fuera:", " | ".join(f))


if __name__ == "__main__":
    main()
