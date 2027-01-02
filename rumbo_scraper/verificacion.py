"""Whether what the catalogue says is what the university says.

Every row of the catalogue came from a university's site, read by a reader
that can be wrong: a heading taken for a subject, a list page taken for a
career, a name glued to the next one. The check goes back to the source and
asks three things, each on its own, and a row is verified only when all
three agree:

1. the source is the university's: its address is on the university's own
   domain (a subdomain counts: ``economicas.uba.ar`` is the UBA's), not a
   social network, a directory or another institution;
2. the source is still there: it answers, today;
3. the source says it: the career's page names the career, the plan names
   the subject, the profile names the person.

Nothing here decides what to do with a row that fails; it says why it
failed, and the catalogue shows the verified ones as such.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from rumbo_scraper.normalizers.text import clean_text, comparison_key

VERIFICADO = "verificado"
NO_LO_DICE = "no_lo_dice"
FUENTE_CAIDA = "fuente_caida"
FUENTE_NO_OFICIAL = "fuente_no_oficial"
SIN_FUENTE = "sin_fuente"

_SEGUNDO_NIVEL = frozenset({"edu", "com", "gob", "gov", "gub", "org", "net"})


def dominio(url: str | None) -> str:
    """The registrable domain of an address: ``fi.uba.ar`` is ``uba.ar``,
    ``www.unq.edu.ar`` is ``unq.edu.ar``. The same in every country: ``posgrado.pucp.edu.pe`` is ``pucp.edu.pe``, and not
    ``edu.pe``, which would make every Peruvian university's page official for any other."""
    host = urlparse(url or "").netloc.lower().split(":")[0].removeprefix("www.")
    partes = [p for p in host.split(".") if p]
    if len(partes) >= 3 and len(partes[-1]) == 2 and partes[-2] in _SEGUNDO_NIVEL:
        return ".".join(partes[-3:])
    return ".".join(partes[-2:])


# A university's other domains, linked from its own site's home: they are
# its own (UNTREF's distance careers live on untrefvirtual.edu.ar).
# (UNDEF's faculties teach in the schools of the forces: the IUA, the *.mil.ar
# sites, the Escuela de Guerra Naval and the Escuela de Náutica publish their plans.)
# (UNR's Instituto Politécnico Superior, whose tecnicaturas unr.edu.ar lists,
# publishes their plans on ips.edu.ar.)
OTROS_DOMINIOS = {"untref.edu.ar": {"untrefvirtual.edu.ar"}, "hospitalitaliano.edu.ar": {"hospitalitaliano.org.ar"},
                  "undef.edu.ar": {"iua.edu.ar", "mil.ar", "esgn.edu.ar", "escueladenautica.edu.ar"},
                  "unr.edu.ar": {"ips.edu.ar"},
                  # UADER's Humanidades has its own domain, linked from uader.edu.ar's home.
                  "uader.edu.ar": {"fhaycs-uader.edu.ar"},
                  # UNSO's files are served by its system's domain (api.unsanisidro.edu.ar).
                  "unso.edu.ar": {"unsanisidro.edu.ar"}}
# Another site of the same body, by its host (its domain is everyone's): the
# home of Córdoba's Dirección General de Educación Superior (dges-cba.edu.ar,
# its institutes' map) links its curricular designs on its INFoD site.
# (ITBA serves its site's files from its own bucket; the Agencia's IFTS have
# their plans' resolutions in the Boletín Oficial of the City.)
OTROS_SITIOS = {"dges-cba.edu.ar": {"dges-cba.infd.edu.ar"},
                "itba.edu.ar": {"webitba.s3.amazonaws.com"},
                "bue.edu.ar": {"documentosboletinoficial.buenosaires.gob.ar"}}


# The sites of the education authorities themselves: the INFoD (where every
# province hosts its institutes and its curricular designs), the Province of
# Buenos Aires' Dirección General de Cultura y Educación, Mendoza's DGE. An
# institute has its plan from its province's design, which these publish.
DOMINIOS_DE_LA_EDUCACION = frozenset({"infd.edu.ar", "abc.gob.ar", "mendoza.edu.ar"})


# One host of a government, not its whole domain: the City of Buenos Aires' Boletín Oficial, where the resolutions with
# its tertiary institutes' plans are published (accepted as a source by the team on 2026-12-02).
# Corrientes' Dirección General de Educación Superior, where the province publishes its institutes' curricular designs
# (accepted by the team on 2026-12-05), La Pampa's Ministry of Education's resources site (2026-12-06) and Córdoba's
# Boletín Oficial, where the province publishes its curricular designs (2026-12-20).
# Corrientes' Ministry of Education's main site and the document repository of Misiones' Ministry of Education, a blog
# (that one host, not blogspot.com; the Google Drive files it links are not covered): accepted by the user on 2026-12-26.
# Buenos Aires' Dirección General de Cultura y Educación's catalogue of norms: accepted by the user on 2026-12-26.
HOSTS_DE_LA_EDUCACION = frozenset({"documentosboletinoficial.buenosaires.gob.ar", "superior.mec.gob.ar",
                                   "recursos.lapampa.edu.ar", "boletinoficial.cba.gov.ar",
                                   "www.mec.gob.ar", "repomecyt.blogspot.com", "catalogo.abc.gov.ar"})

# Documents, by their exact address, on a host that is not official: Google Drive files that an official page links,
# accepted by the user on 2026-12-26. Nothing else on Drive is official.
DOCUMENTOS_DE_LA_EDUCACION = frozenset("https://drive.google.com/uc?export=download&id=" + d for d in (
    # Misiones, linked by the ministry's repository (repomecyt.blogspot.com): Educación Inicial (Res. 043/23, corrected
    # by 183/24), Higiene y Seguridad (448/17), Economía Social (105/15), Bromatología (362/22), Gestión Ambiental
    # (447/17) and Seguridad Vial (484/16).
    "1vj-IaRhGkz-kS7OVSrtnTKRQgDO4jFZx", "1KGaxuyNO8frithTHZIY-5mWP4fWEi3UN", "1jyUfj-mu8OcEV_hpRVIhvI62eKyctm_F",
    "1IQmk00WHnG_usGyHQVfwqpsi2g4OnftC", "17wTZyeVsCOOOFap-g_yt59FEoDUqQ2NA", "13fQbGWcXeqksTUfdC7_PDVuBncdZesEV",
    # Formosa, linked by its Dirección de Educación Superior (des-for.infd.edu.ar): Desarrollador de Software, Gestión de
    # la Producción Agropecuaria and Tecnología de los Alimentos.
    "1iatahPD7u6KpgSq99qHvCjYJwGozAO4m", "10pGtdFLyIo2DRdfXUtdzVYF_jKT92-oO", "1FooKm9IivrnhWU9qCr2ojoTML2suOxC4"))


def es_oficial(url: str | None, sitio_web: str | None) -> bool:
    # (An institute follows its province's design whether it has a site or not. That the design is of its province is
    # ``planes_disenos``'s check.)
    if url and (dominio(url) in DOMINIOS_DE_LA_EDUCACION
                or urlparse(url).netloc.lower() in HOSTS_DE_LA_EDUCACION or url in DOCUMENTOS_DE_LA_EDUCACION):
        return True
    if not (url and sitio_web):
        return False
    propio = dominio(sitio_web)
    return (dominio(url) == propio or dominio(url) in OTROS_DOMINIOS.get(propio, ())
            or urlparse(url).netloc.lower().removeprefix("www.") in OTROS_SITIOS.get(propio, ()))


# A word the PDF broke at the end of a line: "Alimen- tos" (not a number's
# dash: "37- Didáctica de las Ciencias Sociales III", Mendoza's units).
_PARTIDA = re.compile(r"([^\W\d_])-\s+(?=[^\W\d_])")
_JSON_ESCAPE = re.compile(r"\\u([0-9a-fA-F]{4})")


# Where one cell of a table ends: a name matches within a cell, never
# running on into the next column's code ("Producción animal | CFE").
CORTE = "|"


def plano(texto: str | None) -> str:
    """The text as a run of plain words: no case, accents or punctuation,
    and the cell boundaries kept as ``|``."""
    texto = _PARTIDA.sub(r"\1", clean_text(texto or ""))
    # A number glued to the capital of the word after it ("4.5Práctica", a
    # plan's row number): two tokens.
    texto = re.sub(r"(\d)(?=[A-ZÁÉÍÓÚÑ][a-záéíóúñ])", r"\1 ", texto)
    return " ".join(re.findall(r"[a-z0-9]+|\|", comparison_key(texto)))


def texto_de_html(html: str) -> str:
    """All the page says, including what its scripts carry as data: a page
    built in the browser (Gatsby, Next) has its plan in a JSON blob."""
    soup = BeautifulSoup(html or "", "html.parser")
    datos = [s.string or "" for s in soup.find_all("script")]
    # An Inertia page carries its data in an attribute (the Católica de Cuyo's
    # careers, in its home's data-page).
    datos += [str(e["data-page"]) for e in soup.find_all(attrs={"data-page": True})]
    for parte in soup.find_all(["script", "style"]):
        parte.decompose()
    datos = [_JSON_ESCAPE.sub(lambda m: chr(int(m.group(1), 16)), d) for d in datos]
    return soup.get_text(" ") + " " + " ".join(datos)


# A guide that writes the degree short ("Lic. en Kinesiología", "Tec.
# Universitaria en Museología") names the career the export spells out.
_ABREVIADAS = (
    (re.compile(r"^licenciatura en "), ("lic en ", "lic ")),
    (re.compile(r"^tecnicatura universitaria en "), ("tec universitaria en ", "tec univ en ", "tecn univ en ")),
    (re.compile(r"^tecnicatura en "), ("tec en ", "tec ")),
    (re.compile(r"^profesorado en "), ("prof en ", "prof ", "profesor a en ", "profesor en ")),
    (re.compile(r"^profesorado de "), ("profesor a de ", "profesor de ")),
    # A province's registry names the degree: "Técnica/o Superior en ...".
    (re.compile(r"^tecnicatura superior "), ("tecnica o superior ", "tecnico a superior ", "tecnico superior ",
                                             "tecnica superior ")),
    (re.compile(r"^ingenieria en "), ("ing en ",)),
)


_PALABRAS_ABREVIADAS = ((" administracion ", " adm "), (" organizacion ", " org "),
                        (" recursos humanos ", " rr hh "),
                        # The UBA's CBC: "Intr. al Pensamiento Científico".
                        (" introduccion ", " intr "))


def dice(fuente_plana: str, nombre: str | None) -> bool:
    """Whether the source, already made plain, has the name as whole words."""
    # A hyphenated name the source broke at its hyphen ("Primavero-" /
    # "Estivales") reads there as one word, as the break is undone.
    unido = plano(re.sub(r"([^\W\d_])-(?=[^\W\d_])", r"\1", nombre or ""))
    nombre = plano(nombre)
    if not nombre:
        return False
    # A plan naming a pair at once ("Economía Política I y II") names each.
    par = re.fullmatch(r"(.+) (ii|iii)", nombre)
    juntas = [f"{par[1]} i y ii", f"{par[1]} i ii"] if par and par[2] == "ii" else \
        [f"{par[1]} i ii y iii", f"{par[1]} ii y iii"] if par else []
    formas = [nombre] + ([unido] if unido != nombre else []) + juntas + [patron.sub(corta, nombre) for patron, cortas in _ABREVIADAS
                         if patron.match(nombre) for corta in cortas]
    for largo, corto in _PALABRAS_ABREVIADAS:
        formas += [f" {forma} ".replace(largo, corto).strip() for forma in formas if largo in f" {forma} "]
    fuente = f" {fuente_plana} "
    if any(f" {forma} " in fuente for forma in formas):
        return True
    return (_dice_con_romano_leido(fuente, nombre) or _dice_con_cortes(fuente, nombre)
            or _dice_entre_paginas(fuente, nombre))


# A closing roman numeral the OCR read as digits or "l" ("Física I" scanned
# as "Física 1", "Procesos biotecnológicos II" as "lI", FCQ-UNC's Ord. 6/2018):
# only the numeral's own token, whole, after the rest of the name.
def _dice_con_romano_leido(fuente: str, nombre: str) -> bool:
    final = re.fullmatch(r"(.+) (i{1,3})", nombre)
    if not final:
        return False
    numeral = "".join("[il1]" for _ in final[2])
    return re.search(rf" {re.escape(final[1])} {numeral} ", fuente) is not None


# A long name read by OCR or from a PDF with cuts inside its words ("dela",
# "Inorg á nica", "I I I", "lnvasiva"): the same letters, from a word's start
# to a word's end, with a space allowed between two of them and "l"/"1" for
# an "i". Short names are not tried: too many things would match.
_MIN_LETRAS_CON_CORTES = 15


def _dice_con_cortes(fuente: str, nombre: str) -> bool:
    letras = re.sub(r"[^a-z0-9]", "", nombre)
    if len(letras) < _MIN_LETRAS_CON_CORTES:
        return False
    patron = " ?".join("[il1]" if letra in "i1" else re.escape(letra) for letra in letras)
    return re.search(rf"(?<![a-z0-9]){patron}(?![a-z0-9])", fuente) is not None


# A table row cut by the page's end: the name's head is the last thing the
# page prints, a few cells before its footer ("Pagina 1 de 2"), and its tail
# the first cell after the next page's header ("Seminario de Investigacion" /
# "167 Integrada", UNTREF's annex of the RM 1134/20).
_PAGINA = r"pagina \d+ de \d+"


def _dice_entre_paginas(fuente: str, nombre: str) -> bool:
    palabras = nombre.split()
    if len(re.sub(r"[^a-z0-9]", "", nombre)) < _MIN_LETRAS_CON_CORTES:
        return False
    for corte in range(1, len(palabras)):
        cabeza, cola = " ".join(palabras[:corte]), " ".join(palabras[corte:])
        if len(cola.split()[0]) < 4 or cola.split()[0] in _VACIAS:
            continue
        if re.search(rf" {re.escape(cabeza)} (?:\S+ ){{0,12}}{_PAGINA} (?:\S+ ){{0,25}}{re.escape(cola)} ", fuente):
            return True
    return False


_VACIAS = frozenset(
    "de del la las los el y e en a con para por o u al licenciatura licenciado licenciada "
    "tecnicatura tecnico tecnica universitaria universitario carrera ciclo profesorado "
    "profesor grado titulo".split())


def nombra_la_carrera(html: str, carrera: str) -> bool:
    """Whether the page is the career's: its title or main heading names it,
    or its content names every word of it that says something."""
    from rumbo_scraper.parsers.unidad import es_la_pagina_de

    if es_la_pagina_de(html, carrera):
        return True
    soup = BeautifulSoup(html or "", "html.parser")
    for parte in soup.find_all(["nav", "header", "footer", "aside", "script", "style"]):
        parte.decompose()
    palabras = set(plano(soup.get_text(" ")).split())
    propias = [p for p in plano(carrera).split() if p not in _VACIAS]
    return bool(propias) and all(p in palabras for p in propias)


_PARTICULAS = frozenset("de del la las los y van von da di dos das".split())


def nombra_a_la_persona(texto_plano: str, nombre: str) -> bool:
    """Whether the text has every word of the person's name ("Gareis,
    Rodolfo" on the page as "Rodolfo Gareis")."""
    palabras = set(texto_plano.split())
    propias = [p for p in plano(nombre).split() if p not in _PARTICULAS and len(p) > 1]
    return bool(propias) and all(p in palabras for p in propias)


def estado_de_la_fuente(url: str | None, sitio_web: str | None, respondio: bool) -> str | None:
    """What stops a source from verifying anything, or None when nothing does."""
    if not url:
        return SIN_FUENTE
    if not es_oficial(url, sitio_web):
        return FUENTE_NO_OFICIAL
    if not respondio:
        return FUENTE_CAIDA
    return None


# A code the reader glued to a subject from the table's next column: "CFE",
# "- DC", "C". A roman numeral is part of the name.
_CODIGO_PEGADO = re.compile(r"(?:\s+-?\s*(?!(?:[IVX]+)\b)[A-Z]{1,4})+\s*$")


def sin_codigo(nombre: str) -> str | None:
    """The name without the codes glued at its end, or None if it has none."""
    limpio = _CODIGO_PEGADO.sub("", nombre).strip(" -")
    return limpio if limpio and limpio != nombre.strip() else None


# At least this share of a plan found in one place makes that place its plan:
# the few missing are the reader's mistakes, not a source elsewhere.
PLAN_HALLADO = 0.5


def materias_del_plan(materias: list[str],
                      fuentes: dict[str, str]) -> dict[str, tuple[str, str | None, str | None]]:
    """For each subject of a career, its state, the source that says it and,
    when the source says it without a code the reader glued to it, the name
    as the source says it.

    ``fuentes`` maps each official source of the career (its page, the plan
    it links) to its plain text. When the sources together have at least
    half the plan, they are the plan, and a subject they do not have is one
    the plan does not say. When they have less, the plan was not found, and
    nothing can be said either way.
    """
    donde: dict[str, tuple[str | None, str | None]] = {}
    for materia in materias:
        url = next((u for u, texto in fuentes.items() if dice(texto, materia)), None)
        corregida = None
        if url is None and sin_codigo(materia):
            corregida = sin_codigo(materia)
            url = next((u for u, texto in fuentes.items() if dice(texto, corregida)), None)
        donde[materia] = (url, corregida if url else None)
    halladas = sum(1 for url, _ in donde.values() if url)
    falta = SIN_FUENTE if not materias or halladas < PLAN_HALLADO * len(materias) else NO_LO_DICE
    return {m: (VERIFICADO, url, corregida) if url else (falta, None, None)
            for m, (url, corregida) in donde.items()}
