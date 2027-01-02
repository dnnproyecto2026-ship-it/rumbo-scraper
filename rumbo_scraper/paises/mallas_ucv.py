"""Plans of studies of Universidad César Vallejo (Peru, SUNEDU 52), printed as text on each programme's page.

    python -m rumbo_scraper.paises.mallas_ucv SALIDA.tsv [--en-espera]

writes the rows `planes cargar` reads (`--en-espera`: only the programmes that wait for the user to accept a name). Degrees and postgraduate programmes have a card per cycle (roman numeral, list of
subjects); a "segunda especialidad" has "Primer Ciclo" and "Segundo Ciclo". The on-site, blended and distance pages of a
career print the same plan (compared one by one on 2026-12-27: they differ only in misprints), so it is loaded once, for all
of them. Left out: the elective slots and the lists of electives, the "Competencia complementaria" (Computación) and the
certificates named under a card. The number of courses, elective slots included, is compared with the one SUNEDU registers.
"""
from __future__ import annotations

import csv
import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_peru import _bajar, lineas
from rumbo_scraper.verificacion import plano

SITIO = "https://www.ucv.edu.pe/"
CODIGO = "52"
FOLLETOS = SITIO + "uploads/files/Pregrado%202026/brouchures/presencialidad/"
# The page -> the programme as the registry names it, where the page's own title says it otherwise.
PROGRAMAS = {
    "pregrado-presencial/administracion": "Administración de Empresas",
    "pregrado-presencial/administracion-negocios-internacionales": "Administración y Negocios Internacionales",
    "pregrado-presencial/administracion-turismo-y-hoteleria": "Administración en Turismo y Hotelería",
    "pregrado-presencial/artes-diseno-grafico-empresarial": "Arte & Diseño Gráfico Empresarial",
    "pregrado-presencial/economia": "Economía y Finanzas",
    "pregrado-presencial/educacion-fisica-psicomotricidad-pregrado-presencial": "Educación Física y Psicomotricidad",
    "pregrado-presencial/educacion-idiomas-pregrado-presencial": "Educación en Idiomas - Inglés",
    "pregrado-presencial/ingenieria-ciencia-de-datos": "Ingeniería en Ciencia de Datos",
    "pregrado-presencial/tecnologia-medica": "Tecnología Médica en Laboratorio Clínico y Anatomía Patológica",
    "pregrado-presencial/tecnologia-medica-terapia-fisica-rehabilitacion": "Tecnología Médica en Terapia Física y Rehabilitación",
    "posgrado-semipresencial/doctorado-en-business-administration-dba": "Doctorado en Business Administration – DBA",
    "posgrado-semipresencial/maestria-gestion-de-la-calidad-cuidado-enfermeria":
        "Maestría en Gestión de la Calidad del Cuidado en Enfermería",
    "posgrado-semipresencial/maestria-didactica-del-idioma-ingles-semi": "Maestría en Didáctica del Idioma Inglés",
}
# The registry has another plan for these (more courses, and a length that goes with them): not loaded.
CONTRADICEN = {
    "posgrado-semipresencial/maestria-administracion-de-la-educacion",  # 8 courses in 2 cycles; SUNEDU: 11 in 1.5 years
    "posgrado-semipresencial/maestria-gerencia-de-operaciones-y-logistica",  # the same
    "psicologia-organizacional-segunda-espec",  # 10 courses in 2 cycles; SUNEDU: 20 in 2 years
}
SEGUNDAS = {
    "andragogia": "Andragogía",
    "atencion-diversidad-inclusion-educativa": "Atención a la Diversidad e Inclusión Educativa",
    "bienestar-socioemocional-salud-mental": "Bienestar Socioemocional y Salud Mental",
    "ciberseguridad": "Ciberseguridad",
    "didactica-investigacion-entornos-virtuales": "Didáctica de la Investigación en Entornos Virtuales",
    "docencia-ingles-lengua-extranjera": "Docencia del Inglés como Lengua Extranjera",
    "educacion-artistica": "Educación Artística",
    "educacion-basica-alternativa": "Educación Básica Alternativa",
    "educacion-fisica-deporte": "Educación Física y Deporte",
    "educacion-inicial-y-atencion-integral-de-la-primera-infancia": "Educación Inicial y Atención Integral de la Primera Infancia",
    "educacion-intercultural-bilingue": "Educación Intercultural Bilingüe (EIB)",
    "educacion-primaria-segunda-espec": "Educación Primaria",
    "estrategias-aprendizaje-lecto-escritura-comunicacion":
        "Estrategias para el Aprendizaje de Lecto-Escritura y la Comunicación",
    "gestion-acompanamiento-pedagogico": "Gestión del Acompañamiento Pedagógico",
    "gestion-de-la-seguridad-salud-ocupacional-y-medio-ambiente":
        "Gestión de la Seguridad, Salud Ocupacional y Medio Ambiente - SSOMA",
    "ingenieria-procesos": "Ingeniería de Procesos",
    "intervencion-transtornos-aprendizaje-manejo-conductual": "Intervención en Trastornos del Aprendizaje y Manejo Conductual",
    "neuroeducacion": "Neuroeducación",
    "politicas-educativas-gestion-publica": "Políticas Educativas y Gestión Pública",
    "proyectos-publicos": "Proyectos Públicos",
    "psicologia-organizacional-segunda-espec": "Psicología Organizacional",
    "transformacion-digital-gobierno-electronico": "Transformación Digital y Gobierno Electrónico",
}
# page -> {name as the page misprints it: (the name, the other document of the university that prints it right)}
CORREGIDAS = {
    "pregrado-presencial/ingenieria-civil": {
        "Ingienería de Transportes y Diseño Vial": ("Ingeniería de Transportes y Diseño Vial", FOLLETOS + "ING_CIVIL_20260818141043.pdf")},
    "pregrado-presencial/nutricion": {
        "Crecimiento y Desarollo Humano": ("Crecimiento y Desarrollo Humano", FOLLETOS + "Nutrici__n_20260817152849.pdf")},
    "pregrado-presencial/tecnologia-medica-terapia-fisica-rehabilitacion": {
        "Fisioterapia Musculoesquelética lI": (
            "Fisioterapia Musculoesquelética II",
            FOLLETOS + "Tecnolog__a_M__dica_en_Terapia_F__sica_y_Rehabilitaci__n_20260814171837.pdf")},
    "pregrado-presencial/educacion-primaria": {
        "Inglés VIIII": ("Inglés VIII", SITIO + "pregrado-distancia/educacion-primaria")},
    "pregrado-presencial/ingenieria-industrial": {
        "Logística Integrada y Cadena de Sumistro": (
            "Logística Integrada y Cadena de Suministro", SITIO + "pregrado-distancia/ingenieria-industrial")},
    "pregrado-presencial/psicologia": {
        "Objetivo de Desarrollo Sostenible": ("Objetivos de Desarrollo Sostenible", SITIO + "pregrado-distancia/psicologia")},
    "posgrado-semipresencial/doctorado-en-administracion": {
        "Gerencia Estratégico de Talento Humano": (
            "Gerencia Estratégica de Talento Humano", SITIO + "uploads/files/doctorado-2026/Brochure-ADMINISTRACION_20260819171456.pdf")},
    "posgrado-semipresencial/maestria-gestion-ambiental-desarollo-sostenible": {
        "Participación Comunitario y Gobernanza Ambiental": (
            "Participación Comunitaria y Gobernanza Ambiental",
            SITIO + "uploads/files/posgrado-semi-2026/Brochure-GESTION_AMBIENTAL_Y_DESARROLLO_SOSTENIBLE.pdf")},
    "pregrado-presencial/educacion-fisica-psicomotricidad-pregrado-presencial": {
        "Fundamentos da la Educación Física y Psicomotricidad": (
            "Fundamentos de la Educación Física y Psicomotricidad",
            FOLLETOS + "Educaci__n_F__sica_y_Psicomotricidad_2026_20260819101601.pdf")},
    "posgrado-semipresencial/maestria-urbanismo-ciudades-sostenibles-semi": {
        "Ciudades Inclusivas y Resilentes": (
            "Ciudades Inclusivas y Resilientes", SITIO + "uploads/files/URBANISMO_Y_CIUDADES_SOSTENIBLES_20251030102437.pdf")},
    "gestion-de-la-seguridad-salud-ocupacional-y-medio-ambiente": {
        "Evaluación y Gestión de Riesgos Labores Ambientales": (
            "Evaluación y Gestión de Riesgos Laborales y Ambientales", SITIO + "uploads/files/semi_distancia_2027/BROCHURE_SE-SSOMA.pdf")},
}
# The right name of one subject is only in a drawn leaflet the verifier cannot read: they wait for the user's acceptance.
EN_ESPERA = {
    "pregrado-presencial/educacion-fisica-psicomotricidad-pregrado-presencial",
    "posgrado-semipresencial/maestria-urbanismo-ciudades-sostenibles-semi",
    "gestion-de-la-seguridad-salud-ocupacional-y-medio-ambiente",
}
# Accents the pages forget: the verifier compares without them.
ACENTOS = {"Publica": "Pública", "Publicas": "Públicas", "Intervencion": "Intervención", "Investigacion": "Investigación",
           "Economia": "Economía", "Algebra": "Álgebra", "Auditoria": "Auditoría", "Catedra": "Cátedra", "Psicologia": "Psicología",
           "Educacion": "Educación", "Direccion": "Dirección", "Metodos": "Métodos", "De": "de"}
ROMANOS = {r: n for n, r in enumerate("I II III IV V VI VII VIII IX X XI XII".split(), 1)} | {"1": 1, "2": 2, "3": 3}
INTERNADO = "XIII-XVI (Internado)"  # Medicina's seventh year, one card
_TARJETA = re.compile(r'class="num_card_malla_n">(.*?)</div>', re.S)
_ELECTIVA = re.compile(r"Experiencias? Curricular(es)? Electivas?$", re.I)


def _texto(trozo: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", trozo)).split())


def tarjetas(pagina: str) -> dict[int, list[str]]:
    """{cycle: its subjects, elective slots included}; {} if a cycle is missing, repeated or empty."""
    pagina = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", pagina, flags=re.S)
    partes = _TARJETA.split(pagina)
    ciclos: dict[int, list[str]] = {}
    for titulo, cuerpo in zip(partes[1::2], partes[2::2]):
        titulo = _texto(titulo)
        n = 13 if titulo == INTERNADO else ROMANOS.get(titulo, 0)
        cuerpo = re.split(r"</swiper|</section|Experiencias Curriculares Electivas", cuerpo)[0]
        materias = [_texto(x) for x in re.findall(r"<li[^>]*>(.*?)</li>", cuerpo, re.S)]
        if not materias:  # a card with a single subject may print it without a list
            solo = re.search(r'class="tx_card_malla_n">(.*?)</div>', cuerpo, re.S)
            materias = [_texto(solo[1])] if solo else []
        materias = [m for m in materias if m and not re.match(r"Computación I", m)]
        if not n or n in ciclos or not materias:
            return {}
        ciclos[n] = materias
    return ciclos if list(ciclos) == list(range(1, len(ciclos) + 1)) else {}


def dos_ciclos(pagina: str) -> dict[int, list[str]]:
    renglones = lineas(pagina)
    try:
        a, b = renglones.index("Primer Ciclo"), renglones.index("Segundo Ciclo")
        fin = renglones.index("Experiencias Curriculares Electivas", b)
    except ValueError:
        return {}
    return {1: renglones[a + 1:b], 2: renglones[b + 1:fin]}


def nombre(texto: str) -> str:
    texto = re.sub(r"[^\W\d_]+", lambda m: ACENTOS.get(m[0], m[0]), texto)
    return texto[:1].upper() + texto[1:]


def titulo_de(pagina: str) -> str:
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", pagina, re.S)
    return _texto(h1[1]) if h1 else ""


def paginas() -> list[str]:
    grado = re.findall(r"pregrado-presencial/[a-z0-9-]+", _bajar(SITIO + "pregrado-presencial"))
    posgrado = re.findall(r"posgrado-semipresencial/[a-z0-9-]+", _bajar(SITIO + "sitemapweb.xml") + _bajar(SITIO + "segunda-especialidad"))
    posgrado = [t for t in posgrado if re.search(r"/(maestria|doctorado)-", t)]
    return [t for t in sorted(set(grado)) + sorted(set(posgrado)) + sorted(SEGUNDAS) if t not in CONTRADICEN]


def escribir(destino: Path, en_espera: bool = False) -> None:
    base = {}
    for renglon in planes._psql("select programa, nivel, coalesce(substring(observaciones from '([0-9]+) cursos'), '') from paises_programas "
                                f"where pais = 'PER' and codigo_institucion = '{CODIGO}';").splitlines():
        programa, nivel, cursos = renglon.split("\t")
        base[plano(programa)] = (programa, nivel, cursos)
    tramos = [t for t in paginas() if (t in EN_ESPERA) == en_espera]
    with ThreadPoolExecutor(3) as hilos:
        leidas = list(hilos.map(lambda t: _bajar(SITIO + t), tramos))
    filas, hechos = [], set()
    for tramo, pagina in zip(tramos, leidas):
        ciclos = dos_ciclos(pagina) if tramo in SEGUNDAS else tarjetas(pagina)
        propio = (f"Segunda Especialidad en {SEGUNDAS[tramo]}" if tramo in SEGUNDAS else PROGRAMAS.get(tramo)
                  or (titulo_de(pagina) if tramo.startswith("posgrado") else tramo.split("/")[1].replace("-", " ")))
        programa, nivel, cursos = base.get(plano(propio), ("", "", ""))
        total = sum(map(len, ciclos.values()))
        aviso = "" if programa else "NO ESTÁ EN LA BASE"
        if programa in hechos:
            aviso = "REPETIDA"
        elif cursos and int(cursos) != total:
            aviso = f"SUNEDU: {cursos} cursos"
        print(f"{tramo[-50:]:50} {propio[:50]:50} {len(ciclos):2} ciclos {total:3} {aviso}")
        if not programa or not ciclos or programa in hechos:
            continue
        hechos.add(programa)
        vistas: set[str] = set()
        for n, materias in ciclos.items():
            for materia in materias:
                corregida, fuente = CORREGIDAS.get(tramo, {}).get(materia, (nombre(materia), SITIO + tramo))
                if _ELECTIVA.search(materia) or plano(corregida) in vistas:
                    continue
                vistas.add(plano(corregida))
                filas.append(["PER", CODIGO, programa, nivel, (n + 1) // 2, "internado" if n == 13 else f"ciclo {n}", corregida, fuente])
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas, {len(hechos)} programas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]), "--en-espera" in sys.argv)
