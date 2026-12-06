"""Lectores de diseños de PBA, CABA y Santa Fe (ronda 5; propuestos para parsers/disenos_centro.py).

Dos clases:
- lectores que sacan el plan del texto del documento;
- transcripciones (``_transcripto``): el cuadro del documento leído a la vista sobre la imagen de la página, para
  escaneos cuyo cuadro ningún lector reconstruye. Sólo devuelven el plan si el archivo es exactamente el leído (md5)
  y el verificador encuentra literalmente cada nombre en el texto que él mismo lee del documento.
"""
import hashlib
import re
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


def _transcripto(huella, por_anio):
    filas = [(n.strip(), a) for a, bloque in enumerate(por_anio, 1) for n in bloque.split(";")]

    def lector(ruta):
        if hashlib.md5(Path(ruta).read_bytes()).hexdigest() != huella:
            return []
        return [] if _dichas(ruta, [n for n, _ in filas]) else filas

    lector.ruta = lector.lento = True
    lector.filas, lector.huella = filas, huella
    return lector


# --- PBA: tecnicaturas de la tabla "Estructura curricular" con un nombre en mayúsculas -------------------------------

def plan_pba_tecnicatura_limpia(texto):
    """``planes_sitios.plan_pba_tecnicatura`` con el nombre en mayúsculas ("INGLÉS II") llevado a "Inglés II"."""
    from rumbo_scraper.parsers import planes_sitios

    salida = []
    for nombre, anio in planes_sitios.plan_pba_tecnicatura(texto):
        nombre = nombre.strip()
        if nombre.isupper() and not re.fullmatch(r"[IVX]+", nombre):
            nombre = re.sub(r"\b([IVX]+)\b", lambda m: m.group(1), nombre[:1] + nombre[1:].lower())
            nombre = re.sub(r"\b(i{1,3}|iv|v)\b", lambda m: m.group(1).upper(), nombre)
        salida.append((nombre, anio))
    return salida


# --- PBA: diseños de Educación Artística (Res. 175/11, 177/11, 885-887/11, ...) ---------------------------------------

_CAMPOS = r"(?:Espec[ií]fica|General|Pr[aá]ctica Profesional|Institucional|Formaci[oó]n [A-Za-záéíóú ]+?)"


def unidades_pba_artistica(texto):
    """La tabla "ESTRUCTURA CURRICULAR" (Año / Campo de formación / Nº / Asignatura / Horas) del diseño de un profesorado
    o tecnicatura de Educación Artística de la provincia. La numeración corre sin saltos (por año o de corrido) y
    las filas leídas son las "N ASIGNATURAS" que la tabla suma al pie, o no se lee nada."""
    lineas = texto.splitlines()
    inicio = next((i for i, l in enumerate(lineas) if re.search(r"A[ñn]o\s+Campos?\s+de\s+Formaci[oó]n\s+N[º°o]?\s+Asignaturas?", l)), None)
    if inicio is None:
        return []
    filas, anio, previo, total = [], 0, 0, None
    cuerpo = lineas[inicio + 1:]
    i = 0
    while i < len(cuerpo):
        linea = cuerpo[i]
        pie = re.search(r"(?:(\d{1,2})\s*\+?\s*ASIGNA\s?TURAS|ASIGNA\s?TURAS\s+(\d{1,2}))", linea, re.I)
        if pie:
            total = int(pie.group(1) or pie.group(2))
            break
        m = re.match(r"^\s*(?:(\d)(?:er|do|ro|to|º|°|\.)?\s+)?(?:" + _CAMPOS + r"\s+)?(\d{1,2})\s+(\S.*?)(?:\s{2,}(\d{2,3}))?\s*$", linea)
        i += 1
        if not m:
            continue
        a, numero, nombre, horas = m.groups()
        if not horas:  # el nombre sigue en la línea de abajo, que trae las horas
            sig = re.match(r"^\s{10,}(\S.*?)\s{2,}(\d{2,3})\s*$", cuerpo[i]) if i < len(cuerpo) else None
            if not sig:
                return []
            nombre, i = nombre + " " + sig.group(1), i + 1
        if a:
            anio = int(a)
        numero = int(numero)
        if numero != previo + 1 and numero != 1:
            return []
        previo = numero
        filas.append((" ".join(nombre.split()), anio))
    if not filas or total != len(filas) or not all(a for _, a in filas):
        return []
    return filas


def plan_pba_artistica(texto):
    return unidades_pba_artistica(texto)


# --- Transcripciones (cuadros leídos sobre la imagen o la capa de texto con erratas de OCR) --------------------------

plan_pba_musica_educacion_musical = _transcripto("625e88243e3ca088c5ada88258bf2546", [
    'Lenguaje Musical I;Producción y Análisis Musical I;Instrumento Armónico I;Canto Colectivo I;Percusión;Trabajo Corporal;Práctica Docente I;Fundamentos de la Educación;Psicología de la Educación I;Historia Social General',
    'Lenguaje Musical II;Producción y Análisis Musical II;Historia de la Música I;Instrumento Armónico II;Canto Colectivo II;Conjuntos Vocales e Instrumentales I;Práctica Docente II;Didáctica General;Psicología de la Educación II;Historia Sociopolítica de Latinoamérica y Argentina',
    'Lenguaje Musical III;Historia de la Música II;Instrumento Armónico III;Informática y Medios Electroacústicos;Conjuntos Vocales e Instrumentales II;Didáctica de la Música I;Práctica Docente III;Política Educativa;Teorías del Arte I',
    'Lenguaje Musical IV;Historia de la Música III;Instrumento Armónico IV;Realización Musical-Escénica;Didáctica de la Música II;Práctica Docente IV;Teorías del Arte II;Metodología de la Investigación en Artes',
])
plan_pba_musica_educacion_musical.__name__ = "plan_pba_musica_educacion_musical"

# --- Santa Fe: Técnico Superior en Administración de Empresas (Decreto 3010/02, Anexo IV) --------------------------
# El cuadro de la estructura curricular (cuatro años; Inglés Técnico en 2.º como dice el cuadro, no el orden de los contenidos).
plan_sfe_administracion_de_empresas = _transcripto("716252f1b8c9298264d6e7859562bde8", [
    'Álgebra;Sistema de Información Contable I;Teoría de las Organizaciones;Introducción Histórica al Pensamiento Económico;Administración de Empresas I',
    'Análisis Matemático;Sistema de Información Contable II;Sistema Económico;Derecho Privado;Derecho Público;Administración de Empresas II;Inglés Técnico;Procesamiento de Datos',
    'Estadística y Técnica Cuantitativa Aplicada;Sistema de Información Contable III;Administración Financiera y Bancaria;Régimen Tributario;Filosofía;Administración de Empresas III;Marketing Estratégico',
    'Práctica y Ética Profesional',
])
plan_sfe_administracion_de_empresas.__name__ = "plan_sfe_administracion_de_empresas"


# --- CABA: planes de estudio de los institutos privados (Boletín Oficial, "Secuencia de implementación") -----------

_ANIOS_CABA = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4}
_TIPO_CABA = re.compile(r"^(?:M|T|PP|PPP|S|SEM\.?|L|TP|P|TC|MT|MOD\.?)(?:\s*[-/]?\s*(?:C|A|C/A|A/C|CA))?$", re.I)


def _celda(c):
    return " ".join((c or "").split())


def plan_caba_secuencia_tabla(ruta):
    """La "Secuencia de implementación del plan de estudios" de los planes que los institutos privados de la Ciudad
    presentan al Ministerio: una tabla por "PRIMER AÑO - Primer cuatrimestre", una fila por unidad (nombre, tipo
    M/T/PP/Sem, duración C/A, horas), con el nombre partido entre filas cuando la tabla cruza una página. Las horas
    de las unidades de cada año deben sumar lo que el propio plan dice de ese año ("Primer año 784"), o no se lee
    nada."""
    import pdfplumber

    materias, anio, hecho = [], 0, False
    with pdfplumber.open(ruta) as pdf:
        texto = "\n".join(p.extract_text() or "" for p in pdf.pages)
        resumen = {}
        for m in re.finditer(r"(?im)^\s*(primer|segundo|tercer|cuarto) año\s+(\d[\d.]*)\s+\d", texto):
            resumen[_ANIOS_CABA[m.group(1).lower()]] = int(m.group(2).replace(".", ""))
        if not resumen or sorted(resumen) != list(range(1, max(resumen) + 1)):
            return []
        horas = {}
        for pagina in pdf.pages:
            if hecho:
                break
            for tabla in pagina.extract_tables():
                for fila in tabla:
                    celdas = [_celda(c) for c in fila]
                    if hecho or not any(celdas):
                        continue
                    cabeza = re.match(r"(?i)(primer|segundo|tercer|cuarto) año\s*[-–—]", celdas[0])
                    if cabeza:
                        anio = _ANIOS_CABA[cabeza.group(1).lower()]
                        continue
                    if not anio:
                        continue
                    if re.match(r"(?i)carga horaria|total", celdas[0]):
                        hecho = anio == max(resumen) and horas.get(anio) == resumen[anio]
                        continue
                    resto = [c for c in celdas[1:] if c]
                    tipo = any(_TIPO_CABA.match(c) or re.match(r"(?i)^(PP|M|T|S|Sem\.?)\s+(C|A)$", c) for c in resto[:3])
                    horas_fila = resto[-1] if resto and re.fullmatch(r"\d{2,3}", resto[-1]) else None
                    nombre = celdas[0]
                    if tipo and horas_fila and re.search(r"[A-Za-záéíóúñ]{3}", nombre):
                        materias.append([nombre, anio, int(horas_fila)])
                        horas[anio] = horas.get(anio, 0) + int(horas_fila)
                    elif (not resto and materias and len(nombre) < 70 and re.search(r"[A-Za-záéíóúñ]{3}", nombre)
                          and materias[-1][1] == anio):
                        materias[-1][0] += " " + nombre  # el nombre sigue en la página de abajo
    if not materias or horas != resumen:
        return []
    return [(re.sub(r"\s*\(\*+\)", "", n).strip(), a) for n, a, _ in materias]


plan_caba_secuencia_tabla.ruta = True
