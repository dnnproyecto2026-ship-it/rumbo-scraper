"""Arts academies that are not in the ministries' register: private schools of acting, music, film and the like.

    python -m rumbo_scraper.spiders.academias [slug ...]

Each academy is a site of its own and a reader of its own (what its pages say is what is kept). Each writes
``data/academias/<slug>.json``: the institution (name, site, address, kind) and its programs (name, kind, duration in
years when the page states it, ages, frequency, url). A program whose page says nothing of a duration has none: it is
not guessed. An academy is added with a ``leer_<slug>`` function and a line in ``ACADEMIAS``.
"""

from __future__ import annotations

import html as html_
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any, Callable

from rumbo_scraper.spiders.cursos_comun import Sitio, texto, titulo

SALIDA = Path("data/academias")
_NUMEROS = {"un": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6}


def _limpio(html: str) -> str:
    """The page's text without its menus, and without the attributes some frameworks leave inside tags."""
    sin_menu = re.sub(r"(?is)<(nav|header|footer)[^>]*>.*?</\1>", " ", html)
    return re.sub(r"\s+", " ", re.sub(r"\S*svg\]:\S*|data-\S+", " ", texto(sin_menu)))


def anios(frase: str | None) -> float | None:
    """"4 años", "cuatro años", "dos años y medio" -> years."""
    if not frase:
        return None
    m = re.search(r"(\d+(?:[.,]\d+)?|\b(?:" + "|".join(_NUMEROS) + r")\b)\s*años?( y medio)?", frase.lower())
    if not m:
        return None
    n = float(m.group(1).replace(",", ".")) if m.group(1)[0].isdigit() else float(_NUMEROS[m.group(1)])
    return n + (0.5 if m.group(2) else 0)


def leer_otromundo() -> dict[str, Any]:
    """Otro Mundo, the academy of Cris Morena (Martínez): four-year "caminos" and the annual "aventuras"."""
    base = "https://otromundo.com.ar"
    sitio = Sitio(base)
    programas = []
    for ruta, tipo in (("/camino-de-las-artes-escenicas", "Camino"), ("/camino-de-la-musica", "Camino"),
                       ("/camino-de-produccion-audiovisual", "Camino"), ("/aventura-de-las-artes-escenicas", "Aventura"),
                       ("/aventura-de-la-musica", "Aventura")):
        html = sitio.get(base + ruta)
        if not html:
            continue
        t = _limpio(html)
        nombre = titulo(html) or re.sub(r"\s*\|.*", "", re.search(r"<title>(.*?)</title>", html, re.S).group(1))
        duracion = re.search(r"Duración\s+([^.]{3,25}?)(?=\s+(?:Car|Sede|Ingreso|Frecuencia|Edad)|\.|$)", t)
        edad = re.search(r"Edad\s+(\d+ a \d+ años)", t)
        horas = re.search(r"(\w+) horas semanales", t)
        programas.append({"nombre": nombre.strip(), "tipo": tipo, "duracion_anios": anios(duracion.group(1)) if duracion else None,
                          "duracion_texto": duracion.group(1).strip() if duracion else None, "edad": edad.group(1) if edad else None,
                          "horas_semanales": horas.group(1) if horas else None, "url": base + ruta})
    return {"nombre": "Otro Mundo", "descripcion": "Academia de arte de Cris Morena", "sitio": base, "ciudad": "Martínez",
            "provincia": "Buenos Aires", "areas": ["artes escénicas", "música", "producción audiovisual"], "programas": programas}


def leer_alezzo() -> dict[str, Any]:
    """Escuela Agustín Alezzo (CABA), since 1966: the professional acting course in four levels and the workshops."""
    base = "https://agustinalezzoescuela.com"
    sitio = Sitio(base)
    html = sitio.get(base + "/") or ""
    t = _limpio(html)
    niveles = re.search(r"(\w+) niveles de entrenamiento", t)
    programas = [{"nombre": "Formación actoral", "tipo": "Formación profesional", "duracion_anios": None,
                  "niveles": _NUMEROS.get(niveles.group(1).lower()) if niveles else None, "url": base + "/"}]
    if re.search(r"Taller para adolescentes", t):
        programas.append({"nombre": "Taller para adolescentes, niñas y niños", "tipo": "Taller", "duracion_anios": None, "url": base + "/"})
    return {"nombre": "Escuela Agustín Alezzo", "descripcion": "Escuela de formación actoral, desde 1966", "sitio": base,
            "ciudad": "Ciudad de Buenos Aires", "provincia": "Ciudad de Buenos Aires", "areas": ["actuación"], "programas": programas}


def leer_actorsstudio() -> dict[str, Any]:
    """Actors Studio Teatro, school of Carlos Gandolfo (Almagro), since 1956: the annual course and its seminars."""
    base = "https://actors-studio.org"
    sitio = Sitio(base)
    programas = []
    for ruta, nombre, tipo in (("/clases-y-cursos-de-teatro/clases-de-teatro/", "Curso anual de actuación", "Curso anual"),
                               ("/seminario-de-tecnica-actoral/", "Seminario de técnica actoral", "Seminario"),
                               ("/seminario-de-subpersonalidades/", "Seminario de subpersonalidades", "Seminario"),
                               ("/creacion-de-la-emocion-de-un-personaje/", "Creación de la emoción de un personaje", "Seminario"),
                               ("/clases-y-cursos-de-teatro/seminario-de-analisis-de-un-texto-trabajo-de-mesa/", "Análisis de texto (trabajo de mesa)", "Seminario")):
        html = sitio.get(base + ruta)
        if html:
            programas.append({"nombre": nombre, "tipo": tipo, "duracion_anios": 1.0 if tipo == "Curso anual" else None, "url": base + ruta})
    return {"nombre": "Actors Studio Teatro (Escuela de Carlos Gandolfo)", "descripcion": "Escuela de actuación, Método Gandolfo, desde 1956",
            "sitio": base, "ciudad": "Ciudad de Buenos Aires", "provincia": "Ciudad de Buenos Aires", "areas": ["actuación"], "programas": programas}


_CARRERA_COLON = re.compile(r"(Tecnicatura Superior en [^\n\-–—.]{4,80}?|Especialización en [^\n\-–—.]{4,80}?)(?=\s+(?:REQUISITOS|Requisitos|-|–|—)|\.|$)")


def leer_colon() -> dict[str, Any]:
    """Instituto Superior de Arte del Teatro Colón: the careers its enrolment pages name (CABA and Mar del Plata)."""
    base = "https://teatrocolon.org.ar"
    sitio = Sitio(base)
    paginas = sorted({u for u in sitio.mapa() if re.search(r"inscripcion-202[67]", u) and "ultimo-llamado" not in u})
    vistos: dict[str, dict[str, Any]] = {}
    for url in paginas:
        html = sitio.get(url)
        if not html:
            continue
        t = _limpio(html)
        nombre = html_.unescape(titulo(html))
        tec = _CARRERA_COLON.search(t)
        # "Canto – Primer ciclo | Inscripción 2026 / Sede CABA" is the career "Canto – Primer ciclo".
        base_nombre = re.split(r"\s*[|–-]\s*Inscripci|\s*\|\s*INSCRIPCI|\s+Inscripci|\s*\|", nombre, flags=re.I)[0].strip(" |–-").title() \
            if nombre.isupper() else re.split(r"\s*[|–-]\s*Inscripci|\s*\|", nombre, flags=re.I)[0].strip(" |–-")
        base_nombre = re.sub(r"\s*[–-]\s*$", "", base_nombre)
        clave = re.sub(r"\W+", " ", base_nombre.lower()).strip()
        sede = "Mar del Plata" if "mar-del-plata" in url else "CABA"
        previo = vistos.setdefault(clave, {"nombre": base_nombre, "titulo": tec.group(1).strip() if tec else None,
                                           "tipo": "Tecnicatura superior" if tec and tec.group(1).startswith("Tec") else "Carrera",
                                           "duracion_anios": None, "sedes": [], "url": url})
        if tec and not previo.get("titulo"):
            previo["titulo"] = tec.group(1).strip()
        if sede not in previo["sedes"]:
            previo["sedes"].append(sede)
    return {"nombre": "Instituto Superior de Arte del Teatro Colón", "descripcion": "Danza, canto, música de orquesta, dirección escénica de ópera y artes escenotécnicas",
            "sitio": base, "ciudad": "Ciudad de Buenos Aires", "provincia": "Ciudad de Buenos Aires", "areas": ["danza", "canto lírico", "música", "ópera", "artes escenotécnicas"],
            "programas": list(vistos.values())}


ACADEMIAS: dict[str, Callable[[], dict[str, Any]]] = {"otromundo": leer_otromundo, "alezzo": leer_alezzo, "actorsstudio": leer_actorsstudio,
                                                      "teatrocolon": leer_colon}


def main() -> None:
    elegidas = [s for s in sys.argv[1:] if s in ACADEMIAS] or list(ACADEMIAS)
    SALIDA.mkdir(parents=True, exist_ok=True)
    for slug in elegidas:
        datos = ACADEMIAS[slug]()
        (SALIDA / f"{slug}.json").write_text(json.dumps({**datos, "pais": "ar", "fecha": date.today().isoformat()}, ensure_ascii=False, indent=1))
        con = sum(1 for p in datos["programas"] if p.get("duracion_anios"))
        print(f"{datos['nombre']}: {len(datos['programas'])} programas, {con} con duración -> data/academias/{slug}.json", flush=True)


if __name__ == "__main__":
    main()
