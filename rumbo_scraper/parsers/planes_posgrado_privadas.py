"""Readers for private universities' postgraduate plans (and UTN's and others'): LECTORES reads a page, LECTORES_PDF a
plan's document, PLAN_URL gives where that document or page is. Keys are domains."""
from __future__ import annotations

import io
import re
from html import unescape
from urllib.parse import urljoin

from bs4 import BeautifulSoup


def _limpio(t: str) -> str:
    return " ".join(unescape(t).split()).strip(" .;:*-–—•·")


# The thesis or final work alone, and what is named as a choice, are not compulsory subjects.
_NO_SUELTA = re.compile(r"(?i)^(tesis( de maestr[ií]a)?|trabajo final( integrador| de maestr[ií]a)?( \((TIF|TFM)\)?)?)$|"
                        r"\((optativo|electivo)\)?$|^seminario optativo \d")


def _unicos(nombres, minimo=4):
    vistos, salida = set(), []
    for n in nombres:
        n = _limpio(n)
        if _NO_SUELTA.search(n):
            continue
        if 3 < len(n) <= 180 and n.lower() not in vistos:
            vistos.add(n.lower())
            salida.append(n)
    return salida if len(salida) >= minimo else []


def lineas_pdf(contenido: bytes, paginas_max: int = 60) -> list[str]:
    import pdfplumber

    try:
        with pdfplumber.open(io.BytesIO(contenido)) as d:
            texto = "\n".join(p.extract_text() or "" for p in d.pages[:paginas_max])
    except Exception:
        return []
    return [" ".join(l.split()) for l in texto.split("\n") if l.strip()]


# ------------------------------------------------------------- Favaloro

_FAV_NO = re.compile(r"(?i)^(trabajo final|evaluaci[óo]n (final|integradora|de (primer|segundo|tercer|cuarto))|examen|tesis|actividades de investigaci[óo]n y tutor|"
                     r"actividades optativas|tutor[ií]as)")
_FAV_FIN = re.compile(r"(?i)^(3\.[6-9]|\d?\.?\s*requisitos|perfil del egresado|listado de materias optativas|m[óo]dulos optativos|"
                      r"la carga horaria|m[óo]dulo 0?1\s*[-–:]|T01\b|M01\b|programas de)")
_FAV_RUIDO = re.compile(r"(?i)^(primer|segundo|tercer|cuarto|quinto|sexto)\s+(año|ciclo|cuatrimestre)\s*:?$|^m[óo]dulos( obligatorios)?$")


def plan_favaloro_lineas(L: list[str]) -> list[str]:
    # Psicología Clínica: each subject is headed over its "Contenidos mínimos".
    if any(l == "Listado de materias" for l in L):
        return _unicos(n for n in (L[i - 1] for i, l in enumerate(L) if l == "Contenidos mínimos" and i)
                       if not re.search(r"(?i)trabajo final|año", n))

    def bloque(inicio_pat):
        i = next((i for i, l in enumerate(L) if re.match(inicio_pat, l)), None)
        if i is None:
            return []
        b = []
        for l in L[i + 1:]:
            if _FAV_FIN.match(l):
                break
            b.append(l)
        return b

    # Neurociencias: plain lines between the two headings.
    b = bloque(r"(?i)^materias obligatorias$")
    if b:
        return _unicos(n for n in b if not _FAV_NO.match(n))

    for cabeza in (r"(?i)^detalle de actividades curriculares", r"(?i)^(3\.5\.1\.?\s*)?actividades curriculares\s*:?$",
                   r"(?i)^3\.5\.?\s*organizaci[óo]n del plan de estudios", r"(?i)^plan de estudios$"):
        b = bloque(cabeza)
        if not b:
            continue
        nombres: list[str] = []
        abierto = False
        suelta = ""
        for l in b:
            if _FAV_RUIDO.match(l):
                abierto, suelta = False, ""
                continue
            m = re.match(r"^(?:[-•]\s*)?(?:\d{1,2}\s*[.)]\s*|\d{1,2}\s+(?=[A-ZÁÉÍÓÚ]))(\S.*)$", l) or re.match(r"^[•]\s*(\S.*)$", l)
            if not m and re.match(r"(?i)^- m[óo]dulo\s", l):
                m = re.match(r"^-\s*(.+)$", l)
            if m:
                nombres.append(m.group(1))
                abierto, suelta = True, ""
            elif re.fullmatch(r"\d{1,2}", l) and suelta:
                nombres.append(suelta)
                abierto, suelta = False, ""
            elif abierto and l[:1].islower():
                nombres[-1] += " " + l
            elif re.match(r"^-\s+[A-ZÁÉÍÓÚ]", l) and "organizaci" in cabeza:
                nombres.append(l[2:])
                abierto = True
            else:
                abierto, suelta = False, l
        nombres = [re.split(r"\.\s+(?:El|La)\b", _limpio(n))[0] for n in nombres]
        nombres = [n for n in nombres if not _FAV_NO.match(n) and n[:1].isupper() and not re.search(r"(?i)cr[ée]ditos|asistencia", n)]
        salida = _unicos(nombres)
        if salida:
            return salida
    return []


def plan_favaloro_pdf(contenido: bytes) -> list[str]:
    L = lineas_pdf(contenido)
    if not L or any(re.match(r"(?i)^(carrera de )?doctorado\b", l) for l in L[:3]):
        return []
    return plan_favaloro_lineas(L)


def url_favaloro(html: str, pagina: str) -> str | None:
    """The "Programa Académico" every programme page offers as "Clic aquí para descargar"."""
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        if "/files/progacad/" in a["href"] and a["href"].lower().endswith(".pdf"):
            return urljoin(pagina, a["href"])
    return None


# ------------------------------------------------------------- Austral

_AUS_NO = re.compile(r"(?i)^(trabajo final|tesis|evaluaci[óo]n final|jornadas|materias electivas|materias optativas|electivas|seguimiento)")


def _sopa(html: str):
    s = BeautifulSoup(html or "", "html.parser")
    for x in s(["script", "style", "noscript", "nav", "header", "footer", "form"]):
        x.extract()
    return s


def _lineas(s) -> list[str]:
    return [" ".join(l.split()) for l in s.get_text("\n").split("\n") if l.strip()]


def _titulo_de_li(li) -> str:
    """A list item that names a subject and then describes it: the name only."""
    fuerte = li.find(["strong", "b"])
    entero = " ".join(li.get_text(" ", strip=True).split())
    if fuerte:
        f = " ".join(fuerte.get_text(" ", strip=True).split())
        if len(f) > 5 and entero.startswith(f):
            return f
    partes = re.split(r":\s", entero, maxsplit=1)
    if len(partes) == 2 and len(partes[1]) > 60:
        entero = partes[0]
    return re.split(r"\s(?:Se (?:pretende|busca|realiza)|Permite|En esta|Esta asignatura|Esta materia|La asignatura)\b", entero)[0]


def plan_austral(html: str) -> list[str]:
    s = _sopa(html)
    L = _lineas(s)
    # Subjects in capitals, each over its "Objetivos".
    if "PROGRAMA DE ASIGNATURAS" in L:
        i = L.index("PROGRAMA DE ASIGNATURAS")
        n = [L[k - 1] for k in range(i + 2, len(L)) if L[k].startswith("Objetivos") and L[k - 1].isupper()]
        if (r := _unicos(n)):
            return r
    # "1) EPISTEMOLOGÍA (20 h)" under "Materias obligatorias".
    if "Materias obligatorias" in L:
        n = [m[1] for l in L[L.index("Materias obligatorias"):] if (m := re.match(r"^\d{1,2}\)\s*(.+?)\s*\(\d+\s*h[s.]*\)$", l))]
        if (r := _unicos(n)):
            return r
    # Lists headed by the year.
    anios = []
    for u in s.find_all(["ul", "ol"]):
        h = u.find_previous(string=lambda t: bool(t and t.strip()) and not t.find_parent(["ul", "ol"]))
        if h and re.match(r"(?i)^(primer|segundo|tercer) año(\s*[–-].{0,30})?\s*:?$", " ".join(h.split())):
            anios += [_titulo_de_li(li) for li in u.find_all("li", recursive=False)]
    if (r := _unicos(n for n in anios if not _AUS_NO.match(_limpio(n)))):
        return r
    # "Módulos: A - B - C" in one line.
    for i, l in enumerate(L):
        if l.startswith("Módulos:"):
            texto = " ".join(L[i:i + 3])
            texto = re.split(r"↓", texto)[0].split(":", 1)[1]
            n = [x for x in re.split(r"\s+-\s*|\s*-\s+", texto) if x.strip() and not _AUS_NO.match(x.strip())]
            if (r := _unicos(n)):
                return r
    # Dashed lines of the "Tramo Estructurado".
    i = next((i for i, l in enumerate(L) if l.startswith("Tramo Estructurado")), None)
    if i is not None:
        n = []
        for k in range(i + 1, len(L)):
            if L[k].startswith("Tramo No Estructurado"):
                break
            if L[k - 1] == "–":
                n.append(L[k])
        if (r := _unicos(n)):
            return r
    # Numbered "1.1" over each name.
    for i, l in enumerate(L):
        if re.match(r"(?i)^m[óo]dulo 1$", l) and i + 1 < len(L) and L[i + 1] == "1.1":
            n = []
            for k in range(i, len(L) - 1):
                if re.search(r"(?i)enfoque optativo", L[k]):
                    break
                if re.fullmatch(r"\d\.\d", L[k]) and not _AUS_NO.match(L[k + 1]):
                    n.append(L[k + 1])
            if (r := _unicos(n)):
                return r
    seccion = s.find(id="seccion-plan-estudios")
    titulos = s.find_all(string=re.compile(r"(?i)^\s*plan de estudios?\s*$"))
    # Groups of lists under h4 headings.
    if seccion is not None:
        n = []
        for h in seccion.find_all("h4"):
            u = h.find_next_sibling()
            if u is not None and u.name == "ul" and re.match(r"(?i)^(core|major|minor)\b", h.get_text(strip=True)):
                n += [li.get_text(" ", strip=True) for li in u.find_all("li", recursive=False)]
        if (r := _unicos(x for x in n if not _AUS_NO.match(x.strip()))):
            return r
    # What follows a "Plan de estudio" title: a list, or paragraphs each headed in bold over its description.
    for cabeza in reversed(titulos):
        u = cabeza.find_next(["ul", "ol"])
        if u is not None and not u.find("a"):
            entre = []
            for t in cabeza.find_all_next(string=True):
                if t.find_parent(["ul", "ol"]) is u:
                    break
                entre.append(t.strip())
            if len(" ".join(entre)) < 200:
                n = [_titulo_de_li(li) for li in u.find_all("li", recursive=False)]
                if n and all(len(x) < 110 and not x.endswith(".") for x in n) and (r := _unicos(x for x in n if not _AUS_NO.match(_limpio(x)))):
                    return r
        n = []
        for p in cabeza.find_all_next("p", limit=60):
            f = p.find("strong")
            if f is None or p.find("br") is None:
                continue
            nombre = " ".join(f.get_text(" ", strip=True).split())
            entero = " ".join(p.get_text(" ", strip=True).split())
            if nombre and len(nombre) < 90 and entero.startswith(nombre) and len(entero) > len(nombre) + 60:
                n.append(nombre)
        if (r := _unicos(n, 6)):
            return r
    # The modules of a "PROGRAMA" told by cátedras.
    if "PROGRAMA" in L and any(l.startswith("Cátedra I") for l in L):
        n = [l for l in L[L.index("PROGRAMA"):] if re.match(r"^M[óo]dulo de [^.:]{4,120}$", l)]
        if (r := _unicos(n)):
            return r
    i = next((i for i, l in enumerate(L) if l.startswith("Contenido de las materias obligatorias")), None)
    if i is not None:
        u = s.find(string=re.compile("Contenido de las materias obligatorias")).find_next("ul")
        if u is not None:
            return _unicos(li.get_text(" ", strip=True) for li in u.find_all("li", recursive=False))
    return []


_AUS_PROFESORES = re.compile(r"^(?:[A-ZÁÉÍÓÚÑ][\wáéíóúñü'’]*\.?,?\s*)+$")


def _unir(lineas) -> list[str]:
    """A name broken over lines goes on in lower case."""
    n: list[str] = []
    for l in lineas:
        if n and (l[:1].islower() or l.startswith("TRONCO") or re.search(r"\s(la|el|de|del|en|y)$", n[-1])):
            n[-1] += " " + l
        else:
            n.append(l)
    return n


def _entre(L, inicio, fin):
    i = next((i for i, l in enumerate(L) if re.match(inicio, l)), None)
    if i is None:
        return []
    salida = []
    for l in L[i + 1:]:
        if re.match(fin, l):
            return salida
        salida.append(l)
    return []


def plan_austral_pdf(contenido: bytes) -> list[str]:
    """Austral's plan documents, each faculty with its layout."""
    import pdfplumber
    from rumbo_scraper.parsers.datos_posgrado import nombres_de_tablas

    L = lineas_pdf(contenido, 12)
    if not L:
        return []
    # "1.1 – Fundamentos de ..." (the brochure of the master in AI).
    n = [m[1] for l in L if (m := re.match(r"^\d\.\d\s*[–-]\s*(.+)$", l))]
    if len(n) >= 8:
        return _unicos(n)
    # Bulleted subjects of a "tramo estructurado".
    b = _entre(L, r"^PLAN DE ESTUDIOS$", r"^TRAMO NO ESTRUCTURADO")
    if b and any(l.startswith("TRAMO ESTRUCTURADO") for l in b):
        n, abierto = [], False
        for l in b:
            if l.startswith("•"):
                n.append(l[1:])
                abierto = True
            elif l.isupper() or l.startswith(("TRAMO", "MÓDULO")):
                abierto = False
            elif abierto:
                n[-1] += " " + l
        return _unicos(n)
    # Subjects listed under thematic areas, each area with its teachers.
    b = _entre(L, r"^Materia obligatoria Materia optativa$", r"^Además de las materias")
    if b:
        n = [l for l in b if not (l.isupper() or l.startswith(("Profesor", "www.")) or _AUS_PROFESORES.match(l))]
        if (r := _unicos(_unir(n))):
            return r
    # The modules of a brochure, each titled in a heavier face over its description.
    if any(l.startswith("CINCO MÓDULOS OBLIGATORIOS") for l in L):
        with pdfplumber.open(io.BytesIO(contenido)) as d:
            filas = [(" ".join(r["text"].split()), {c["fontname"] for c in r["chars"]}, round(r["chars"][0]["size"], 1))
                     for pag in d.pages for r in pag.extract_text_lines()]
        i = next(i for i, f in enumerate(filas) if f[0].startswith("CINCO MÓDULOS OBLIGATORIOS"))
        j = next(k for k, f in enumerate(filas) if k > i and f[0].startswith("TRABAJO FINAL INTEGRADOR"))
        tramo = filas[i + 1:j]
        cuerpo = max({f[2] for f in tramo}, key=lambda t: sum(len(f[0]) for f in tramo if f[2] == t))
        letra = max((x for f in tramo for x in f[1]), key=lambda x: sum(len(f[0]) for f in tramo if x in f[1]))
        n = [f[0] for f in tramo if letra not in f[1] and not f[0].isupper() and not f[0].startswith("www") and f[2] >= cuerpo and len(f[0]) > 5]
        return _unicos(n)
    # A table of "Materia | Carga horaria" per axis.
    if any(l == "Materia Carga horaria" for l in L):
        with pdfplumber.open(io.BytesIO(contenido)) as d:
            C = [" ".join(l.split()) for pag in d.pages for l in (pag.crop((0, 0, pag.width * 0.72, pag.height)).extract_text() or "").split("\n") if l.strip()]
        n, dentro = [], False
        for l in C:
            if re.match(r"^Materia( Carga.*)?$", l):
                dentro = True
            elif re.match(r"^(EJE\b|Materias electivas|El Seminario|El tronco)", l) or re.search(r"temáticos|^Espacio|^Desarrolla|^Forma ", l):
                dentro = False
            elif dentro:
                n.append(re.sub(r"\s*\d+ hs\.$", "", l))
        n = [re.sub(r"\s*(TRONCO COMÚN|·.*$)", "", x).strip() for x in _unir([x for x in n if x])]
        return _unicos(x for x in n if not any(l == x and k + 1 < len(L) and L[k + 1].startswith("EJE ") for k, l in enumerate(L)))
    # Areas or cycles of a doctorate's plan.
    if L[0] == "Plan de Estudios" and len(L) > 1 and L[1].startswith("Doctorado"):
        b = L[2:next((i for i, l in enumerate(L) if i > 2 and re.match(r"^(TESIS DOCTORAL|OTRAS ACTIVIDADES|\(\*\))", l)), len(L))]
        n = _unir([l.lstrip("·• ") for l in b if not re.match(r"(?i)^(área|ciclo)\b|^carga horaria", l.lstrip("·• ")) and not l.isupper()])
        return _unicos(x for x in n if not re.search(r"(?i)electivos|actividades de|\(\*\)", x))
    with pdfplumber.open(io.BytesIO(contenido)) as d:
        return nombres_de_tablas([t for pag in d.pages[:10] for t in pag.extract_tables()])


def url_austral(html: str, pagina: str) -> str | None:
    """The programme's own plan document or brochure."""
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        h = a["href"].split("?")[0]
        if h.lower().endswith(".pdf") and re.search(r"(?i)plan[-_ ]*(de[-_ ]*)?estudi|brochure|programa-mobile", h) \
                and not re.search(r"(?i)reglamento|normativa|/LLM", h):
            return urljoin(pagina, a["href"])
    return None


# ------------------------------------------------------------- Belgrano (UB)


def plan_ub_pdf(contenido: bytes) -> list[str]:
    L = lineas_pdf(contenido, 12)
    # "1. Name 14 6 20": a table of subjects and their hours.
    n = [m[1] for l in L if (m := re.match(r"^\d{1,2}\.\s*([A-ZÁÉÍÓÚ].+?)(?:\s+\d+\s+\d+\s+\d+)$", l))]
    if len(n) >= 4:
        return _unicos(x for x in n if not x.startswith("Trabajo Final"))
    if "MATERIAS" in L:
        return _unicos(m[1] for l in L[L.index("MATERIAS"):] if (m := re.match(r"^\d\.\s*([A-ZÁÉÍÓÚ].+)$", l)))
    n = [l[1:].strip() for l in L if l[0] in "\uf0d8\uf0b7"]
    if len(n) >= 4:
        return _unicos(n)
    b = _entre(L, r"^Cursos obligatorios del área principal$", r"^Cursos del área de estudios secundaria")
    return _unicos(b)


def url_ub(html: str, pagina: str) -> str | None:
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        if a["href"].lower().endswith(".pdf") and re.search(r"(?i)plan de estudios", a.get_text(" ", strip=True)):
            return urljoin(pagina, a["href"])
    return None


# ------------------------------------------------------------- UCES

_UCES_NO = re.compile(r"(?i)^(trabajo (final|integrador|de integraci)|evaluaci[óo]n(es)? (final|parcial)|tesis\b|total\b|carga horaria|horas\b|"
                      r"primer|segundo|tercer|cuarto|plan de estudio|nivel\b|certificaci|universidad de ciencias|especializaci[óo]n en|"
                      r"maestr[ií]a en|a[ñn]o\b|asignaturas|materias\b|\d|jornadas$|niveles\b|trabajo integrativo)|\boptativ|\belectiv|\baprobado")


def _uces_plan_html(html: str) -> str:
    """The plan the page's own data (``laravel.data``) holds and its "Plan de Estudios" tab shows."""
    import json

    m = re.search(r'"planEstudios":("(?:[^"\\]|\\.)*")', html or "")
    return json.loads(m[1]) if m else ""


def plan_uces(html: str) -> list[str]:
    from rumbo_scraper.parsers.datos_posgrado import nombres_de_tablas

    plan = _uces_plan_html(html)
    if not plan:
        return []
    s = BeautifulSoup(plan, "html.parser")
    for tachado in s.select('[style*="line-through"]'):
        tachado.extract()
    # A doctorate's compulsory seminars; the lists after them are themes to choose from.
    if "Seminarios de formación general" in s.get_text():
        return _unicos(" ".join(li.get_text().split()) for li in s.find("ul").find_all("li"))
    tablas = [[[c.get_text(" ", strip=True) for c in f.find_all(["td", "th"])] for f in t.find_all("tr")] for t in s.find_all("table")]
    r = _unicos(x for x in nombres_de_tablas(tablas) if not _UCES_NO.search(x))
    if r:
        return r
    nombres: list[str] = []
    for li in s.find_all("li"):
        t = " ".join(li.get_text("", strip=False).split())
        fuerte = li.find("strong")
        # "Area: one subject; another; ..."
        if fuerte and fuerte.get_text(strip=True).endswith(":") and ";" in t:
            nombres += re.split(r";\s*|\.\s+(?=[A-ZÁÉÍÓÚ])", t[len(" ".join(fuerte.get_text("", strip=False).split())):])
        elif len(t) <= 160 and not re.match(r"(?i)pasant[ií]as hospitalarias", t):
            nombres.append(t)
        elif len(t) > 260:
            return []
    nombres = [n.strip(" ▶.") for n in nombres]
    r = _unicos(n for n in nombres if n[:1].isupper() and not _UCES_NO.search(n) and not n.endswith(":"))
    if r:
        return r
    # No lists: one subject per line, under the year's headings or after an arrow.
    for br in s.find_all("br"):
        br.replace_with("\n")
    lineas = []
    for p in s.find_all(["p", "h2", "h3", "h4"]):
        lineas += [" ".join(l.split()) for l in p.get_text("").split("\n") if l.strip()]
    flechas = [l.lstrip("▶ ") for l in lineas if l.startswith("▶")]
    if len(flechas) < 4:
        i = next((i for i, l in enumerate(lineas) if re.match(r"(?i)^primer (año|cuatrimestre)\s*:?$", l)), None)
        flechas = []
        for l in lineas[i:] if i is not None else []:
            if re.match(r"(?i)^(trabajo (final|integrador)|requisitos|destinatarios)", l):
                break
            if len(l) <= 110 and not l.endswith((".", ":")):
                flechas.append(l)
    return _unicos(n for n in flechas if n[:1].isupper() and not _UCES_NO.search(n))


# ------------------------------------------------------------- ITBA


def plan_itba(html: str) -> list[str]:
    s = _sopa(html)
    L = _lineas(s)
    # "Módulo 1:" over its name (data science).
    if "Contenido" in L and "Módulo 1:" in L:
        return _unicos(L[i + 1] for i, l in enumerate(L[:-1]) if re.fullmatch(r"Módulo \d{1,2}:", l))
    # The compulsory cycle as a list under its heading.
    h = s.find(string=re.compile(r"Ciclo común \(cursos obligatorios\)"))
    if h:
        return _unicos(li.get_text(" ", strip=True) for li in h.find_next("ul").find_all("li"))
    if "Contenidos" in L and "Cursos electivos" in L:
        return _unicos(L[L.index("Contenidos") + 1:L.index("Cursos electivos")])
    if "Nivelación" in L and "Módulo General" in L:
        n = L[L.index("Nivelación") + 1:next(i for i, l in enumerate(L) if l == "TESTIMONIOS")]
        return _unicos(x for x in n if not x.startswith("Módulo") and "(optativa)" not in x)
    return []


def plan_itba_pdf(contenido: bytes) -> list[str]:
    """ITBA's brochures: the compulsory subjects in two columns, or tables "Materia / Práctica Teórica Total"."""
    import pdfplumber

    with pdfplumber.open(io.BytesIO(contenido)) as d:
        for pag in d.pages:
            texto = pag.extract_text() or ""
            if re.search(r"Materias \((cursos )?obligatori", texto):
                nombres: list[str] = []
                for a, b in ((0, 0.5), (0.5, 1)):
                    filas = pag.crop((pag.width * a, 0, pag.width * b, pag.height)).extract_text_lines()
                    tope = next(r["top"] for r in pag.extract_text_lines() if re.search(r"Materias \((cursos )?obligatori", r["text"]))
                    antes = None
                    for r in filas:
                        t = " ".join(r["text"].split())
                        if r["top"] <= tope + 5:
                            continue
                        if re.search(r"ITBA Po|_SODARGSOP", t):
                            continue
                        if re.search(r"Total \d|^Materias (obligatorias|electivas)|itba\.edu", t):
                            break
                        if antes is not None and (r["top"] - antes < 16 or (t == "Estratégico" and nombres[-1].endswith("Planeamiento"))):
                            nombres[-1] += " " + t
                        else:
                            nombres.append(t)
                        antes = r["top"]
                return _unicos(x for x in nombres if not re.match(r"(?i)trayecto|tesis$", x))
    L = lineas_pdf(contenido)
    if not any(l == "Práctica Teórica Total" for l in L):
        return []
    nombres = []
    for i, l in enumerate(L):
        if (m := re.match(r"^([A-ZÁÉÍÓÚ].+?)\s+(?:\d+|-)\s+\d+\s+\d+$", l)):
            nombres.append(m[1])
        # A name broken around its row's hours.
        elif re.fullmatch(r"\d+ \d+ \d+", l) and i + 1 < len(L) and L[i + 1][:1].islower() and L[i - 1][:1].isupper():
            nombres.append(L[i - 1] + " " + L[i + 1])
    return _unicos(x for x in nombres if not re.search(r"(?i)^total|optativ|electiv", x))


def url_itba(html: str, pagina: str) -> str | None:
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        if "folleto" in a["href"] and a["href"].lower().endswith(".pdf"):
            return urljoin(pagina, a["href"])
    return None


# ------------------------------------------------------------- UTN

_UTN_COLUMNA = re.compile(r"(?i)^(cursos?( obligatorios)?|espacios? curricular(es)?( obligatorios)?|asignaturas?|actividades( curriculares)?( obligatorias)?|"
                          r"seminarios( y cursos)?( obligatorios)?|materias|m[óo]dulos)\b.{0,25}$")
_UTN_NO = re.compile(r"(?i)^trabajo de tesis|\btotal|carga horaria|^horas\b|optativ|electiv|^te[óo]ric|^pr[áa]ctic|^eje\b|^[áa]rea\b|^tesis\b|^trabajo final|^ciclo\b|^nivel\b")


def nombres_utn(tablas) -> list[str]:
    """The compulsory subjects of an ordinance's plan tables: the column headed "Cursos" (or the like), carried into the
    tables of the same width that follow, up to the total or the optional ones."""
    nombres: list[str] = []
    columna = ancho = None
    for tabla in tablas:
        filas = [[" ".join((c or "").split()) for c in f] for f in tabla]
        if not filas or len(filas[0]) < 2:
            continue
        desde = None
        for i, f in enumerate(filas[:3]):
            j = next((j for j, c in enumerate(f) if _UTN_COLUMNA.match(c)), None)
            if j is not None and re.search(r"(?i)horas|carga|te[óo]ric|cr[ée]ditos", " ".join(" ".join(x) for x in filas[:3])):
                if re.search(r"(?i)optativ|electiv", " ".join(f)):
                    return _unicos(nombres)
                columna, ancho, desde = j, len(f), i + 1
                break
        if desde is None:
            if columna is None:
                continue
            desde = 0
        for f in filas[desde:]:
            junto = " ".join(f).strip()
            if re.search(r"(?i)optativ|electiv", junto) or re.search(r"(?i)^(carga horaria )?total|^subtotal", junto):
                return _unicos(nombres)
            # The name is the last worded cell before the row's first number: a page break moves the columns.
            primero = next((k for k, c in enumerate(f) if re.fullmatch(r"\d{1,3}|-", c)), None)
            if primero is None:
                continue
            n = next((c for c in reversed(f[:primero]) if c), "") if len(f) != ancho or not f[columna] else f[columna]
            if len(n) > 3 and not _UTN_NO.search(n) and n[:1].isupper():
                nombres.append(re.sub(r"^\d{1,2}\s*[.\-)]\s*|\s*\(\*+\)$|\*+$", "", n))
    return _unicos(nombres)


def plan_utn_pdf(contenido: bytes) -> list[str]:
    import pdfplumber

    try:
        with pdfplumber.open(io.BytesIO(contenido)) as d:
            tablas = [t for pag in d.pages[:40] for t in pag.extract_tables()]
    except Exception:
        return []
    return nombres_utn(tablas)


def documentos_utn(html: str, pagina: str) -> list[str]:
    """The ordinances and resolutions a career's page lists, newest first: the page asks its own JSON for them
    (``web-oferta.php?tipo_busqueda=carreras&doc_id_carreras=``) and links each by its number."""
    import httpx

    m = re.search(r"idSeleccion=(\d+)", pagina)
    if not m:
        return []
    r = httpx.get("https://www.utn.edu.ar/modules/mod_oferta_acad/web-oferta.php",
                  params={"tipo_busqueda": "carreras", "doc_id_carreras": m[1]}, timeout=30)
    urls = []
    for d in r.json():
        n, tipo = d.get("numero"), str(d.get("id_tipos_doc_carreras"))
        if d.get("archivo"):
            urls.append(f"https://www.utn.edu.ar/images/oferta_academica/planes_estudio/{d['archivo']}.{d.get('tipo_archivo')}")
        elif d.get("url"):
            urls.append(d["url"])
        elif n and tipo == "2":
            urls.append(f"http://csu.rec.utn.edu.ar/CSU/ORD/{n}.pdf")
        elif n and tipo == "3" and "/" in n:
            numero, anio = n.split("/")
            urls.append(f"http://csu.rec.utn.edu.ar/CSU/RES/20{anio}/{numero}.pdf")
    return urls[::-1]


def url_utn(html: str, pagina: str) -> str | None:
    urls = documentos_utn(html, pagina)
    return urls[0] if urls else None


# ------------------------------------------------------------- UNTREF (the pages plan_untref leaves)

_UNTREF_FIN = re.compile(r"(?i)^(equipo|cuerpo docente|docentes\b|director|notas relacionadas|dejanos|(materias|seminarios|cursos) optativ)")
_UNTREF_NO = re.compile(r"(?i)^(m[áa]s informaci|electiv|optativ|seminario (optativo|electivo)|materia (optativa|electiva)|tesis$|trabajo final|"
                        r"(primer|segundo|segun[od]o|tercer|cuarto|quinto)\b.{0,15}(año|cuatrimestre|semestre)|campo de|ciclo|formaci[óo]n en el|(tres|cuatro|dos) seminarios)")


def plan_untref_pagina(html: str) -> list[str]:
    s = BeautifulSoup(html or "", "html.parser")
    L = [" ".join(l.split()) for l in s.get_text("\n").split("\n") if l.strip()]
    mayus = [m[1] for l in L if (m := re.match(r"^\d{1,2}\.\s*([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ ,()\-–:]{5,90})$", l))]
    i = next((i for i, l in enumerate(L) if re.match(r"(?i)^plan de estudios?\s*:?$", l)), None)
    if i is None:
        # "12. COMUNICACIÓN INSTITUCIONAL": each seminar headed by its number, over its objectives.
        return _unicos(mayus) if len(mayus) >= 6 and "SEMINARIOS" in L else []
    bloque = []
    for l in L[i + 1:]:
        if _UNTREF_FIN.match(l):
            break
        bloque.append(l)
    else:
        return []
    # A doctorate's standing offer of seminars is chosen from, not a plan.
    if any(re.search(r"(?i)oferta permanente de seminarios|programa personalizado", l) for l in bloque):
        return []
    marcadas = [m[1] for l in bloque if (m := re.match(r"^[-–•·*]\s*(\S.+)$", l))]
    if len(marcadas) < 4:
        marcadas = [l for l in bloque if re.match(r"^(M[óo]dulo|CURSO|Seminario) [IVX\d]+\s*[:\-–]", l)]
        marcadas = [re.sub(r"^(?:M[óo]dulo|CURSO) [IVX\d]+\s*[:\-–]\s*", "", l) for l in marcadas]
    if len(marcadas) < 4 and any(re.match(r"(?i)^primer año", l) for l in bloque):
        marcadas = [l for l in bloque if 5 < len(l) <= 110 and not l.endswith((".", ":")) and not l.isupper() and not re.search(r"\d+ ?h", l)]
    r = _unicos(n for n in marcadas if len(n) <= 150 and n[:1].isupper() and not _UNTREF_NO.match(n))
    if not r and len(mayus) >= 6:
        r = _unicos(mayus)
    return r


# ------------------------------------------------------------- USAL (the blocks plan_usal leaves)

_USAL_NO = re.compile(r"(?i)^(seminarios? (optativo|de actualizaci[óo]n|electivo)|materias? (optativa|electiva)|optativ|electiv|primer|segundo|tercer|cuarto|"
                      r"total|plan de|m[óo]dulos?$|seminarios$|materias$|actividades curriculares|[áa]rea\b|resoluci|dictamen|resfc|sesi[óo]n|idioma$|horas|"
                      r"carga|ciclo|tesis$|matr[íi]cula|duraci[óo]n|modalidad|objetivos|a[ñn]o\b)")


def plan_usal_otros(html: str) -> list[str]:
    s = BeautifulSoup(html or "", "html.parser")
    e = s.select_one("div.propuesta-plan")
    if e is None:
        return []
    texto = e.get_text(" ", strip=True)
    if re.search(r"(?i)personalizad|semiestructurad|a elecci[óo]n de cada", texto):
        return []

    def limpiar(n):
        return _unicos(x for x in (_limpio(re.sub(r"\s*\((?:Cr[ée]ditos|\d+ ?h)[^)]*\)?\s*$", "", y)) for y in n)
                       if len(x) <= 140 and x[:1].isupper() and not _USAL_NO.match(x))

    # A table headed "Materias" or "Actividad curricular": its first column.
    n = []
    for t in e.find_all("table"):
        filas = [[" ".join(c.get_text(" ", strip=True).split()) for c in f.find_all(["td", "th"])] for f in t.find_all("tr")]
        k = next((i for i, f in enumerate(filas[:3]) if f and re.match(r"(?i)^(materias?|actividad(es)? curricular(es)?|asignaturas?|seminarios?)$", f[0])), None)
        if k is not None:
            n += [f[0] for f in filas[k + 1:] if len(f) == len(filas[k])]
    if (r := limpiar(n)):
        return r
    if (r := limpiar(li.get_text(" ", strip=True) for li in e.find_all("li") if not li.find("li"))):
        return r
    for br in e.find_all("br"):
        br.replace_with("\n")
    L = []
    for p in e.find_all(["p", "div"]):
        if not p.find(["p", "div"]):
            L += [" ".join(l.split()) for l in p.get_text("").split("\n") if l.strip()]
    # Marked lines: "-Name", "o Name", "1. Name", "• Name".
    n = [m[1] for l in L if (m := re.match(r"^(?:[-–•·▪➢]\s*|o\s+|\d{1,2}\s*[.)]\s*)(\S.+)$", l))]
    if (r := limpiar(n)):
        return r
    # "Name (Créditos: 4; Horas Totales: 40)".
    n = [l for l in L if re.search(r"\(Cr[ée]ditos", l)]
    if (r := limpiar(n)):
        return r
    # Capitals with the subject's initials, each over its description.
    n = [m[1] for l in L if (m := re.match(r"^([A-ZÁÉÍÓÚÑ ,]{8,90}?)\s*\([A-ZÁÉÍÓÚ]{2,6}\)$", l))]
    n += [m[1] for l in L if (m := re.match(r"^([A-ZÁÉÍÓÚ][^.]{8,80}?)\s*\([A-Z]{3,6}\)$", l))]
    if (r := limpiar(n)):
        return r
    i = next((i for i, l in enumerate(L) if re.match(r"(?i)^actividades curriculares$", l)), None)
    if i is not None:
        n = []
        for l in L[i + 1:]:
            if re.match(r"(?i)^(RESFC|Resoluci|Dictamen)", l):
                break
            n.append(l)
        return limpiar(x for x in n if not x.startswith("TIF"))
    return []


# ------------------------------------------------------------- UNLa

_UNLA_NO = re.compile(r"(?i)^(tesis|trabajo final|trabajo integrador|requisit|preguntas|ingreso|inscripci|arancel|beca|contacto|documentaci|"
                      r"resoluci|reglamento|graduad|publicaci|cuerpo|docentes|seminarios? (optativo|electivo)s?\b(?! \d)|materias optativas|horas de|"
                      r"(primer|segundo|tercer|cuarto)\b.{0,20}(año|cuatrimestre|semestre|bloque)|n[úu]cleo|¿|\d{4}\b|cohorte)")


def plan_unla(html: str) -> list[str]:
    """UNLa's "Plan de estudios" tab: a folding block per subject, titled with its name."""
    s = BeautifulSoup(html or "", "html.parser")
    etiquetas = s.select(".su-tabs-nav > span")
    paneles = s.select(".su-tabs-pane")
    i = next((i for i, e in enumerate(etiquetas) if re.match(r"(?i)plan de estudio", e.get_text(strip=True))), None)
    if i is None or i >= len(paneles):
        return []
    nombres = [" ".join(t.get_text(" ", strip=True).split()) for t in paneles[i].select(".su-spoiler-title")]
    return _unicos(n for n in nombres if not _UNLA_NO.search(n))


# ------------------------------------------------------------- UCA

_UCA_NO = re.compile(r"(?i)^(materias?|asignaturas?|hs\b|horas|total|sub\s*total|optativ|electiv|(materias?|seminarios?|cursos?) (optativ|electiv)|"
                     r"(primer|segundo|tercer|cuarto|quinto)\b.{0,25}(año|cuatrimestre|semestre|trimestre|m[óo]dulo)?$|(1|2|3|4)(er|do|to|°|º)\b|a[ñn]o\b|cuatrimestre|"
                     r"tesis$|seminarios$|actividades complementarias$|trabajo final( de maestr[ií]a)?$|carga|cr[ée]ditos|c[óo]digo|duraci[óo]n|modalidad)|\boptativ[ao]s?\b|\belectiv[ao]s?\b")


def url_uca(html: str, pagina: str) -> str | None:
    """The career page is an Angular shell; its plan comes from this JSON, asked with the page's last path segment."""
    tramo = pagina.rstrip("/").rsplit("/", 1)[-1]
    return f"https://wadmin.uca.edu.ar/api/studyplan/?q={tramo}&locale=es"


def plan_uca(texto: str) -> list[str]:
    import json

    try:
        datos = json.loads(texto)["data"]
    except Exception:
        return []
    cuerpos = []

    def recorrer(x):
        if isinstance(x, dict):
            if re.match(r"(?i)\s*plan de estudios?", str(x.get("title") or "")) and x.get("body"):
                cuerpos.append(x["body"])
            for v in x.values():
                recorrer(v)
        elif isinstance(x, list):
            for v in x:
                recorrer(v)

    recorrer(datos)
    if len(set(cuerpos)) != 1:
        return []
    s = BeautifulSoup(cuerpos[0], "html.parser")
    if re.search(r"(?i)semiestructurado|personalizado", s.get_text()) and not s.find("table"):
        return []
    nombres: list[str] = []
    optativas = False
    for f in s.find_all("tr"):
        celdas = [" ".join(c.get_text(" ", strip=True).split()) for c in f.find_all(["td", "th"])]
        llenas = [c for c in celdas if c]
        if not llenas:
            continue
        if len(llenas) == 1 and re.search(r"(?i)optativ|electiv", llenas[0]) and len(celdas) <= 2 and llenas[0].isupper():
            optativas = True
        elif len(llenas) == 1 and llenas[0].isupper():
            optativas = False
        elif not optativas and len(celdas) >= 2 and celdas[0] and any(re.fullmatch(r"\d{1,4}(\s*hs?\.?)?|-", c) for c in celdas[1:]):
            nombres.append(celdas[0])
        elif not optativas and len(celdas) >= 3 and re.fullmatch(r"[\dA-Z.]{1,8}", celdas[0]) and len(celdas[1]) > 4 and any(c.isdigit() for c in celdas[2:]):
            nombres.append(celdas[1])
    if not nombres:
        nombres = [" ".join(li.get_text(" ", strip=True).split()) for li in s.find_all("li")]
        if any(len(n) > 150 or n.endswith(".") for n in nombres):
            nombres = []
    nombres = [re.sub(r"\s*\(\*+\)|\*+$", "", n) for n in nombres]
    return _unicos(n for n in nombres if len(n) <= 160 and n[:1].isupper() and not _UCA_NO.search(n))


# ------------------------------------------------------------- Palermo, UADE (their plan pages)


def plan_palermo(html: str) -> list[str]:
    """A UP plan page: the folding "Cursos Obligatorios", the "Core" list, or the ticked core courses. Electives are left out."""
    html = html or ""
    i = html.find("Cursos Obligatorios")
    if i >= 0:
        j = html.find("Cursos Optativos", i)
        trozo = BeautifulSoup(html[i:j if j > 0 else len(html)], "html.parser")
        return _unicos(x for x in (" ".join(p.get_text().split()) for p in trozo.select(".togglet")) if not re.match(r"(?i)^(tesis|organizaci[óo]n de la tesis|defensa)", x))
    s = _sopa(html)
    L = _lineas(s)
    k = next((i for i, l in enumerate(L) if l == "Core"), None)
    if k is None:
        return []
    bloque = []
    for l in L[k + 1:]:
        if re.match(r"(?i)^(materias electivas|orientaciones|8 cursos electivos|estos cursos)", l):
            break
        bloque.append(l)
    else:
        return []
    if "✓" in bloque or any(l.startswith("✓") for l in bloque):
        nombres: list[str] = []
        abierto = False
        for l in bloque:
            if l.startswith("✓"):
                nombres.append(l[1:].strip())
                abierto = True
            elif abierto:
                nombres[-1] = (nombres[-1] + " " + l).strip()
        return _unicos(nombres)
    return _unicos(l for l in bloque if not re.match(r"(?i)^(\d+ cursos|lo componen|entre|fundamentos de ciencias del comportamiento:)", l)
                   and l[:1].isupper() and len(l) < 100)


def url_palermo(html: str, pagina: str) -> str | None:
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        h = a["href"].split("#")[0]
        if re.search(r"(?:^|/)plan(?:[-_]estudios)?\.html$", h):
            return urljoin(pagina, h)
    return None


def plan_uade(html: str) -> list[str]:
    """UADE's "plan-de-estudios" page: the subjects of each year, without the levelling ones, electives or the final work."""
    L = _lineas(_sopa(html))
    i = next((i for i, l in enumerate(L) if l.upper() == "PRIMER AÑO"), None)
    if i is None:
        return []
    nombres = []
    for l in L[i + 1:]:
        if l.startswith("Título a obtener"):
            return _unicos(nombres)
        if not re.match(r"(?i)^(segundo año|tercer año|optativa|tutor[ií]as|\*?trabajo final|bloques)", l) and len(l) < 150:
            nombres.append(l.lstrip("*"))
    return []


def url_uade(html: str, pagina: str) -> str | None:
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        if a["href"].split("#")[0].endswith("plan-de-estudios/"):
            return urljoin(pagina, a["href"])
    return None


# ------------------------------------------------------------- UCSE, UCEMA


def plan_ucse_pdf(contenido: bytes) -> list[str]:
    """UCSE's two-page leaflets: the left column under "PLAN DE ESTUDIOS" marks each subject with a box, grouped by module."""
    import pdfplumber

    nombres: list[str] = []
    try:
        with pdfplumber.open(io.BytesIO(contenido)) as d:
            for pag in d.pages[:4]:
                palabras = pag.extract_words()
                titulo = next((w for w in palabras if w["text"] == "PLAN"), None)
                otra = next((w for w in palabras if w["text"] in ("REQUISITOS", "ALCANCES")), None)
                if titulo is None or otra is None or otra["x0"] <= titulo["x0"]:
                    continue
                # The right column's edge: where most words of the middle of the page start.
                medio = [round(w["x0"]) for w in palabras if w["top"] > titulo["top"] and pag.width * 0.38 < w["x0"] <= otra["x0"] + 2]
                borde = min((x for x in set(medio) if medio.count(x) >= 5), default=otra["x0"])
                col = pag.crop((0, titulo["top"] - 2, borde - 1.5, pag.height))
                abierto = False
                for r in col.extract_text_lines():
                    t = " ".join(r["text"].split())
                    if t.startswith("£"):
                        nombres.append(t.split("£")[1].strip())
                        abierto, margen = True, r["x0"]
                    elif abierto and (t[:1].islower() or r["x0"] > margen + 5):
                        nombres[-1] += " " + t
                    else:
                        abierto = False
    except Exception:
        return []
    return _unicos(n for n in nombres if not re.match(r"(?i)^(m[óo]dulo [IVX]+$|graduad|se establecer|quienes)", n))


def url_ucse(html: str, pagina: str) -> str | None:
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        h = a["href"]
        if h.lower().endswith(".pdf") and re.search(r"(?i)especializaci|maestr|/esp-", h):
            return urljoin(pagina, h)
    return None


def plan_ucema(html: str) -> list[str]:
    """UCEMA's "Plan de estudios" tab: the program's list ("Programa General"), or each course headed over its description."""
    L = []
    inicial = ""
    for l in _lineas(_sopa(html)):
        if re.fullmatch(r"[A-ZÁÉÍÓÚ]", l):
            inicial = l
            continue
        L.append(inicial + l if inicial and l[:1].islower() else l)
        inicial = ""
    if "Programa General" in L and "Otros requisitos:" in L:
        return _unicos(x for x in L[L.index("Programa General") + 1:L.index("Otros requisitos:")] if x[:1].isupper())
    if "Estructura Curricular" in L and "Materias Optativas" in L:
        return _unicos(x for x in L[L.index("Estructura Curricular") + 1:L.index("Materias Optativas")] if not x.endswith(":"))
    i = next((i for i, l in enumerate(L) if l == "Estructura del programa"), None)
    if i is not None:
        n = []
        for k in range(i + 1, len(L) - 1):
            if re.match(r"(?i)^\d+ materias optativas|^profesores", L[k]):
                return _unicos(n)
            if len(L[k]) < 90 and not L[k].endswith(".") and len(L[k + 1]) > 90:
                n.append(L[k])
        return []
    if "Enfoque de las Materias" in L:
        j = L.index("Enfoque de las Materias")
        i = next((i for i, l in enumerate(L) if l == "Plan de estudios" and i > 80), None)
        a = next((k for k in range(i or 0, j) if L[k].startswith("Para el primer punto")), None)
        b = next((k for k in range(i or 0, j) if L[k].startswith("Para el segundo punto")), None)
        if a is not None and b is not None:
            return _unicos(L[a + 1:b])
    # "Virtual" or "Presencial" over each course, by year and term.
    i = next((i for i, l in enumerate(L) if l == "PRIMER TRIMESTRE"), None)
    if i is not None:
        n = []
        for k in range(i, len(L) - 1):
            if re.search(r"(?i)materias electivas", L[k]):
                return _unicos(n)
            if re.match(r"^(Virtual|Presencial( cada 15 días)?)$", L[k]):
                partes = []
                for x in L[k + 1:k + 5]:
                    if re.match(r"^(Virtual|Presencial|PRIMER|SEGUNDO|TERCER|Modalidad|1er)", x):
                        break
                    partes.append(x)
                n.append(" ".join(partes))
    return []


# ------------------------------------------------------------- Di Tella


def url_utdt(html: str, pagina: str) -> str | None:
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        if re.match(r"(?i)^plan de estudios( completo)?$", " ".join(a.get_text().split())):
            return urljoin(pagina, a["href"])
    return None


def plan_utdt(html: str) -> list[str]:
    """Di Tella's plan pages, one layout per programme; electives are left out. Takes the plan's page (or, for the master
    in management and analytics, the programme's own)."""
    L = _lineas(_sopa(html))

    def entre(a, b):
        i = next((i for i, l in enumerate(L) if re.match(a, l)), None)
        j = next((j for j in range(i + 1, len(L)) if re.match(b, L[j])), None) if i is not None else None
        return L[i + 1:j] if j else []

    # Management and analytics: "» Name (*)" marks the compulsory courses.
    n = [m[1] for l in L if (m := re.match(r"^»\s*(.+?)\s*\(\*{1,2}\)$", l))]
    if len(n) >= 8:
        return _unicos(n)
    if (b := entre(r"^Ciclo General \(cursos obligatorios\)", r"^Ciclo Específico")):
        return _unicos(x for x in b if not re.search(r"trimestre", x))
    if (b := entre(r"^Materias obligatorias$", r"^CICLO DE ESTUDIOS ESPECÍFICOS")):
        return _unicos(b)
    if (b := entre(r"^Seminarios temáticos:", r"^El presente listado")):
        return _unicos(x for x in b if not x.endswith(":") and x != "histórica")
    # "Name" / "-" / "Teacher".
    n = [L[i - 1] for i in range(1, len(L)) if L[i] == "-" and len(L[i - 1]) > 8]
    if "PRIMER AÑO" in L and len(n) >= 6:
        return _unicos(x for x in n if not re.search(r"(?i)optativ|electiv", x))
    # The master in international studies: a grid by year and term.
    if any(l.startswith("Fundamentos Conceptuales") for l in L):
        i = next(i for i, l in enumerate(L) if l.startswith("Fundamentos Conceptuales"))
        n = []
        for l in L[i:]:
            n.append(l)
            if l.startswith("Taller de Trabajo Final"):
                break
        return _unicos(x for x in n if len(x) > 6 and not re.match(r"(?i)^seminario optativo|^\d|trimestre", x))
    return []


# ------------------------------------------------------------- UFLO, UMaza


def plan_uflo(html: str) -> list[str]:
    L = _lineas(_sopa(html))
    i = next((i for i, l in enumerate(L) if l == "Plan de estudios" and i + 3 < len(L) and not L[i + 1].isupper()), None)
    if i is None:
        return []
    n = []
    for l in L[i + 1:]:
        if re.match(r"^(INSCRIBITE|Electiva)", l):
            return _unicos(x for x in n if not x.startswith("Área "))
        n.append(l)
    return []


def plan_umaza(html: str) -> list[str]:
    """A UMaza landing: "MÓDULO I:" over its name under "PLAN DE ESTUDIO"."""
    L = _lineas(_sopa(html))
    return _unicos(L[i + 1] for i, l in enumerate(L[:-1]) if re.fullmatch(r"MÓDULO [IVX]+:", l))


LECTORES: dict = {"uflouniversidad.edu.ar": plan_uflo, "umaza.edu.ar": plan_umaza, "utdt.edu": plan_utdt, "ucema.edu.ar": plan_ucema, "palermo.edu": plan_palermo, "uade.edu.ar": plan_uade, "uca.edu.ar": plan_uca, "unla.edu.ar": plan_unla, "usal.edu.ar": plan_usal_otros, "untref.edu.ar": plan_untref_pagina, "itba.edu.ar": plan_itba, "uces.edu.ar": plan_uces, "austral.edu.ar": plan_austral}
LECTORES_PDF: dict = {"ucse.edu.ar": plan_ucse_pdf, "favaloro.edu.ar": plan_favaloro_pdf, "austral.edu.ar": plan_austral_pdf, "ub.edu.ar": plan_ub_pdf, "itba.edu.ar": plan_itba_pdf, "utn.edu.ar": plan_utn_pdf}
PLAN_URL: dict = {"utdt.edu": url_utdt, "ucse.edu.ar": url_ucse, "palermo.edu": url_palermo, "uade.edu.ar": url_uade, "uca.edu.ar": url_uca, "favaloro.edu.ar": url_favaloro, "austral.edu.ar": url_austral, "ub.edu.ar": url_ub, "itba.edu.ar": url_itba, "utn.edu.ar": url_utn}
