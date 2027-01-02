"""Plans that eight private universities of Peru write, cycle by cycle, in the page of each career.

ESAN (SUNEDU 79), UCAL (108), UTEC of Lima (132), Peruana Unión (38), Antonio Ruiz de Montoya
(80), Antenor Orrego (46), Piura (29) and Privada de Tacna (43): a heading per cycle
("Ciclo 01", "Primer ciclo", "Ciclo 1", "SEGUNDO CICLO", "1 Semestre") and the list of its subjects. A career joins a programme
only if the names are the same; a grid with a cycle missing or with another number of cycles than the registry's years is not taken.
Not loaded: electives' slots, internships, degree work, tutoring, workshops of "extracurricular" credit and ESAN's cycle 0.

    python -m rumbo_scraper.paises.mallas_ciclos_peru SALIDA.tsv [CODIGO ...]
"""
from __future__ import annotations

import csv
import html
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.verificacion import plano

AGENTE = "RumboScraper/0.4 (+catalogo educativo publico)"
SITIOS = {"79": "https://www.ue.edu.pe/pregrado/", "108": "https://ucal.edu.pe/", "132": "https://utec.edu.pe/",
          "38": "https://upeu.edu.pe/", "80": "https://www.uarm.edu.pe/", "46": "https://upao.edu.pe/",
          "29": "https://www.udep.edu.pe/", "43": "https://portal.upt.edu.pe/"}
DE_CARRERA = {"79": "/pregrado/carreras/", "108": "/carreras-pregrado/", "132": "/carreras/", "38": "/facultad-de-", "80": "/carrera/facultad-de-",
              "46": "https://descubre.upao.edu.pe/", "29": "/carrera/", "43": "/site/web/contenido/"}
MAS_INICIOS = {"29": [f"https://www.udep.edu.pe/{f}/" for f in ("cceeee", "comunicacion", "educacion", "humanidades", "ingenieria")],
               "43": [f"https://portal.upt.edu.pe/site/web/contenido/{e}" for e in ("educacion", "tecnologia-medica")]}
SECUNDARIA = "Ciencias de la Educación, Nivel Secundaria Especialidad "
MISMAS = {"29": {"Administración y Marketing": "Administración de Empresas y Marketing",  # the site shortens the registry's name
                 "Administración y Negocios Internacionales": "Administración de Empresas y Negocios Internacionales",
                 "Educación Inicial": "Ciencias de la Educación. Nivel Inicial", "Educación Primaria": "Ciencias de la Educación, Nivel Primaria",
                 **{f"Educación Secundaria: {e}": SECUNDARIA + e for e in ("Historia y Ciencias Sociales", "Lengua Inglesa", "Lengua y Literatura",
                                                                           "Matemática y Física")}},
          "43": {"Humanidades - Psicología": "Psicología"}}
ORDINALES = {p: n for n, ps in enumerate(("primer primero", "segundo", "tercer tercero", "cuarto", "quinto", "sexto", "septimo setimo", "octavo",
                                          "noveno", "decimo", "undecimo", "duodecimo", "decimotercer decimotercero", "decimocuarto"), 1) for p in ps.split()}
ROMANOS = {r: n for n, r in enumerate("I II III IV V VI VII VIII IX X XI XII XIII XIV".split(), 1)}
NO_SON = re.compile(r"(?i)^(curso |asignatura )?(electiv|optativ)|\belectivo\b|^pr[aá]cticas? (pre ?-?profesional|profesional)|^internado|^tutor[ií]a|^tesis\b|^proyecto final|"
                    r"^pr[aá]cticas? de especialidad|^(taller|seminario) de tesis\b|/ trabajo d ?e investigaci|^(curso de )?trabajo de (investigaci[oó]n|grado|suficiencia)|^actividad(es)? extracurricular|^(menci[oó]n|certificaci[oó]n)\b|^cr[eé]ditos?\b")

ROTULO = re.compile(r"\d(?:er|do|to) año|ESPECIALIDAD|FACULTAD|CARRERA|GENERALES|ELECTIVO")  # UCAL's tabs and colour key


def bajar(url: str) -> str:
    return subprocess.run(["curl", "-sL", "--max-time", "40", "-A", AGENTE, url], capture_output=True, stdin=subprocess.DEVNULL).stdout.decode("utf-8", "ignore")


def limpio(trozo: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", trozo)).split())


FUERA = {("38", "Enfermería")}  # cycle 3 has "Fundamentos de Enfermería" and "Clínica" as two items: one subject or two


def ciclo_de(titulo: str) -> int | None:
    """The cycle a heading names, or none if it is another heading ("Ciclo 0" is 0)."""
    t = plano(titulo)
    if m := re.fullmatch(r"(?:ciclo|semestre) 0*(\d+)(?: pre ?formacion)?|0*(\d+)(?:er|do|to|mo|vo|no)? (?:ciclo|semestre)", t):
        return int(m[1] or m[2])
    if m := re.fullmatch(r"(?:ciclo|semestre) ([ivx]+)|([ivx]+) (?:ciclo|semestre)", t):
        return ROMANOS.get((m[1] or m[2]).upper())
    m = re.fullmatch(r"(\w+) (?:ciclo|semestre)", t)
    return ORDINALES.get(m[1]) if m else None


def grillas(pagina: str) -> list[dict[int, list[str]]]:
    """Every grid of the page: a new one starts when a cycle that is already there comes again."""
    pagina = re.sub(r"<(script|style|svg)\b.*?</\1>|<!--.*?-->", " ", pagina, flags=re.S | re.I)
    pagina = re.sub(r'CICLO</h1>\s*<div class="dsm_card_carousel_child_subtitle">\s*(\d+)\s*</div>', r"CICLO \1</h1>", pagina)  # Peruana Unión
    pagina = re.sub(r"<span[^>]*>(\d+)°</span>\s*<span[^>]*>CICLO</span>", r"<h3>CICLO \1</h3>", pagina)  # Privada de Tacna
    if (ultimo := pagina.rfind("<h3>CICLO ")) >= 0 and (fin := pagina.find("</ul>", ultimo)) >= 0:
        pagina = pagina[:fin] + "</ul><h2>fin</h2>" + pagina[fin + 5:]  # the lists of the foot of the page are not subjects
    salida: list[dict[int, list[str]]] = [{}]
    actual = None
    for etiqueta, dentro in re.findall(r"<(h[1-6]|span|p|li)\b[^>]*>((?:(?!<(?:h[1-6]|p|li)\b).)*?)</\1>", pagina, re.S):
        texto = limpio(dentro)
        if etiqueta == "p" or etiqueta == "span" or etiqueta.startswith("h"):
            n = ciclo_de(texto)
            if n is not None:
                if n in salida[-1]:
                    salida.append({})
                actual = salida[-1].setdefault(n, [])
                continue
            if re.match("Certificaciones|Concentraciones|Especializaciones", texto):  # UTEC lists the electives of each after the grid
                actual = None
            if etiqueta != "h5":
                if etiqueta.startswith("h"):
                    actual = None
                continue
        if actual is not None and texto and not ROTULO.fullmatch(texto):
            if actual and re.search(r"(?i)\s(y|e|de|del|la|en|para)$", actual[-1]):  # one subject written in two items
                actual[-1] += " " + texto
            else:
                actual.append(texto)
    return [{n: ms for n, ms in g.items() if n} for g in salida if g]


def nombre(texto: str) -> str:
    texto = re.sub(r"\s*\((?:cp\.? ?\w+|\*+|e|o)\)|\s*\*+$", "", texto, flags=re.I).strip(" .-:")
    if texto != texto.upper():
        return texto[:1].upper() + texto[1:]
    return re.sub(r"\bperú\b", "Perú", con_acentos(texto)).replace("con el estado", "con el Estado")


def malla(grilla: dict[int, list[str]], anios: float | None) -> tuple[list[tuple[int, str]], str]:
    """(cycle and subject of each row; why the grid was not taken)."""
    if not grilla or sorted(grilla) != list(range(1, len(grilla) + 1)) or not all(grilla.values()):
        return [], f"ciclos {sorted(grilla)}"
    if len(grilla) < 8 or anios and len(grilla) != round(anios * 2) and (len(grilla), anios) != (12, 7):  # Medicine: the last year is the internship
        return [], f"{len(grilla)} ciclos y {anios} años"
    filas, vistas = [], set()
    for n in sorted(grilla):
        for m in map(nombre, grilla[n]):
            if not NO_SON.search(m) and plano(m) not in vistas:
                vistas.add(plano(m))
                filas.append((n, m))
    return filas, ""


def carreras(codigo: str, inicio: str) -> dict[str, str]:
    """Address -> the name its link gives."""
    vistas: dict[str, str] = {}
    for u, t in re.findall(r'<a\b[^>]*href="([^"#?]+)[^"]*"[^>]*>(.*?)</a>', inicio, re.S):
        u, t = urljoin(SITIOS[codigo], html.unescape(u)).rstrip("/"), limpio(t)
        if DE_CARRERA[codigo] in u and t and not re.search(r"(?i)posgrado|maestr|diplom", u + t):
            vistas.setdefault(u, t)
    return vistas


def leer(codigo: str) -> list[list]:
    base = {}
    for linea in planes._psql("select programa, nivel, duracion_anios from paises_programas where pais = 'PER' and nivel in ('grado', 'pregrado') "
                              f"and codigo_institucion = '{codigo}';").splitlines():
        programa, nivel, anios = linea.split("\t")
        base[plano(programa)] = (programa, nivel, float(anios) if anios else None)
    enlaces = carreras(codigo, "".join(map(bajar, [SITIOS[codigo], *MAS_INICIOS.get(codigo, [])])))
    mismas = {plano(k): plano(v) for k, v in MISMAS.get(codigo, {}).items()}
    with ThreadPoolExecutor(3) as hilos:
        paginas = dict(zip(enlaces, hilos.map(bajar, enlaces)))
    filas, tomados = [], set()
    for url, enlace in enlaces.items():
        titulo = re.search(r"<h1\b[^>]*>(.*?)</h1>", paginas[url], re.S)
        nombres = [enlace, limpio(titulo[1]) if titulo else ""]
        nombres = [re.sub(r"(?i)^(carrera|escuela) (profesional )?(de|en) ", "", x) for x in nombres]
        nombres = [mismas.get(plano(x), x) for x in nombres]
        clave = next((plano(x) for x in nombres if plano(x) in base), None)
        if clave is None or clave in tomados or (codigo, base[clave][0]) in FUERA:
            print(f"{codigo} {enlace[:50]:50} {'repetida o afuera' if clave else 'no está en la base'}  {url[-60:]}")
            continue
        programa, nivel, anios = base[clave]
        leidas = [malla(g, anios) for g in grillas(paginas[url])] or [([], "sin malla")]
        buenas = [f for f, _ in leidas if f]
        if len({tuple(f) for f in buenas}) != 1:
            print(f"{codigo} {programa[:50]:50} {len(buenas)} mallas; {[m for _, m in leidas if m][:3]}  {url[-60:]}")
            continue
        tomados.add(clave)
        print(f"{codigo} {programa[:50]:50} {len(buenas[0])} materias")
        filas += [["PER", codigo, programa, nivel, (n + 1) // 2, f"ciclo {n}", m, url] for n, m in buenas[0]]
    print(codigo, "sin página:", [p for c, (p, _, _) in base.items() if c not in tomados])
    return filas


if __name__ == "__main__":
    filas = [f for codigo in (sys.argv[2:] or SITIOS) for f in leer(codigo)]
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(len(filas), "materias,", len({(f[1], f[2]) for f in filas}), "carreras")
