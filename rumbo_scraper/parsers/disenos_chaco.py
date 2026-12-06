"""Readers of Chaco's Ministry designs (scans read by eye, gated on the file's md5). See disenos_santa_fe._transcripto."""
from rumbo_scraper.parsers.disenos_santa_fe import _transcripto

# Res. 1941 (2022), Anexo I: Profesorado de Educación Superior en Educación Física, five years.
plan_chaco_educacion_fisica = _transcripto("50ca22f20e874205d4777d1e97874dd8", [
    'Pedagogía;Psicología Educacional;Alfabetización Académica;La Gimnasia y su Enseñanza I;Los juegos y su Enseñanza I;Los Deportes y su Enseñanza;Anatomía Funcional;Hándbol;El Sujeto de la educación del nivel inicial y primario en contextos diversos;Práctica Docente I',
    'Didáctica General;Filosofía;Teoría y Epistemología de la Educación Física;Biomotricidad y Fisiología del ejercicio;Fútbol;Atletismo I;La Gimnasia y su Enseñanza II;Los juegos y su enseñanza II;El Sujeto de la educación del nivel secundario y superior en contextos diversos;Práctica Docente II',
    'Tecnología de la Información y la Comunicación en Educación;Sociología de la Educación;Historia y Política de la Educación Latinoamericana, Argentina y Chaqueña;La Gimnasia y sus Prácticas;Atletismo II;Basquetbol;Natación I;Didáctica de la Educación Física Nivel inicial y nivel primario;Didáctica de la Educación Física Nivel secundario y nivel superior;Práctica Docente III',
    'Formación en Derechos Humanos, Ética y Ciudadanía;Cultura y Lengua Originaria;Natación II;Voleibol;Prácticas Corporales en el Medio Ambiente II;Teoría y Práctica del Entrenamiento;Educación Física y Diversidad;Residencia Pedagógica I',
    'Psicosociología de la Formación;Prácticas Corporales en el medio Acuático;Gestión y Legislación en el campo de la Educación Física;Investigación en Educación Física;Unidad Curricular: Propuesta Variable I;Unidad Curricular: Propuesta Variable II;Residencia Pedagógica II',
])
plan_chaco_educacion_fisica.__name__ = "plan_chaco_educacion_fisica"

# Res. 7629/14, Anexo I: Profesorado de Educación Especial con Orientación en Discapacidad Intelectual (Anexo II names the institutes).
plan_chaco_especial_di = _transcripto("dcd292c2ba8981a8ec213970553febea", [
    'Pedagogía;Alfabetización Académica;Didáctica General;Neurociencia y aprendizaje;Sujetos de la educación Especial;Problemática contemporánea de la Educación Especial;Lengua y Literatura;Matemática;Práctica Docente I',
    'Psicología Educacional;Filosofía;Tecnología de la Información y de la Comunicación en educación;Cultura y Lengua Originarias;Matemática y su didáctica;Lengua y Literatura y su didáctica;Educación Psicomotriz;Alfabetización Inicial;Desarrollo del Lenguaje;Diversidad funcional;Práctica Docente II',
    'Sociología de la Educación;Historia y Política de la Educación Latinoamericana, Argentina y Chaqueña;Ciencias Sociales y su Didáctica;Ciencias naturales y su Didáctica;Abordaje Pedagógico I;TIC en Educación Especial;Educación Sexual Integral (ESI);Práctica Docente III',
    'Formación en Derechos Humanos, Ética y Ciudadanía;Educación Rural;Arte en Educación Especial I: Artes visuales;Arte en Educación Especial II: Expresión corporal y musical;Detección de barreras al aprendizaje y la participación;Subjetividad y Discapacidad;Abordaje Pedagógico II;Formación pre profesional y Ocupacional;Residencia',
])
plan_chaco_especial_di.__name__ = "plan_chaco_especial_di"

# Res. 7603/14, Anexo I: Profesorado de Educación Superior en Artes Visuales con Orientación en Grabado o Escultura o Pintura (Anexo II names the institutes).
plan_chaco_artes_visuales = _transcripto("9817b7680682cdb5451e80d654c4eae2", [
    'Didáctica General;Alfabetización Académica;Pedagogía;Dibujo I;Pintura I;Escultura I;Grabado I;Sujeto de la Educación en Artes;Práctica Docente I',
    'Tecnología de la Información y de la Comunicación en Educación;Psicología Educacional;Filosofía y Estética;Historia del Arte Visual I;Dibujo II;Fundamentos Visuales del Arte I;Didáctica Especial para la Educación Inicial y Primaria;Pintura II o Escultura II o Grabado II;Práctica Docente II',
    'Sociología de la Educación;Historia y Política de la Educación Latinoamericana, Argentina, Chaqueña;Cultura y Lengua Originarias;Didáctica Especial para la Educación Secundaria y Superior;Dibujo III;Fundamentos Visuales del Arte II;Pintura III o Escultura III o Grabado III;Historia del Arte Visual II;Práctica Docente III',
    'Formación en Derechos Humanos, ética y Ciudadanía;Metodología de la Investigación;Fundamentos Visuales del Arte III;Dibujo IV;Pintura IV o Escultura IV o Grabado IV;Historia del Arte Visual III;Tecnología de la Información y de la Comunicación y la Enseñanza del Arte Visual;Residencia Pedagógica I',
    'Semiótica;Producción Artística en Pintura o Grabado o Escultura;Mural y Arte Público;Residencia Pedagógica II',
])
plan_chaco_artes_visuales.__name__ = "plan_chaco_artes_visuales"


# --- Text readers -----------------------------------------------------------------------------------------------
import re


def plan_estructura_curricular_numerada(texto: str):
    """Designs whose "Plan de Estudios - Estructura Curricular" lists the units numbered 1..N under "Primer Año",
    "Segundo Año", ... (Chaco's Tecnicatura en Desarrollo de Software, INET format). Numbers must run without a gap,
    the years in order, and the later table "Organización de Asignaturas" must give the same names."""
    inicio = re.search(r"Estructura Curricular", texto)
    if not inicio:
        return []
    cuerpo = texto[inicio.end():]
    fin = re.search(r"Organizaci[óo]n de Asignaturas", cuerpo)
    if not fin:
        return []
    bloque, tabla = cuerpo[:fin.start()], cuerpo[fin.end():]
    anio, esperado, vistos, filas = 0, 1, [], []
    ordinales = {"primer": 1, "segundo": 2, "tercer": 3, "cuarto": 4}
    for linea in bloque.splitlines():
        linea = linea.strip()
        if not linea or linea.isdigit():  # (a page's number)
            continue
        cabeza = re.fullmatch(r"(Primer|Segundo|Tercer|Cuarto) A[ñn]o", linea)
        if cabeza:
            anio = ordinales[cabeza[1].lower()]
            vistos.append(anio)
            continue
        m = re.fullmatch(r"(\d{1,2})\s+(\S.*)", linea)
        if not m or not anio or int(m[1]) != esperado:
            return []
        filas.append((" ".join(m[2].split()), anio))
        esperado += 1
    if vistos != list(range(1, len(vistos) + 1)) or len(vistos) < 2 or not filas:
        return []
    plano = " ".join(tabla.split())
    if any(nombre not in plano for nombre, _ in filas):
        return []
    return filas
