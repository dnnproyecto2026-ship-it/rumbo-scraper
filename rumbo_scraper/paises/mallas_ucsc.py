"""Plans of studies of Universidad Católica de la Santísima Concepción (Chile, SIES 93), from the lists on each career's page.

    python -m rumbo_scraper.paises.mallas_ucsc SALIDA.tsv EN_ESPERA.tsv

writes the rows `planes cargar` reads. The pages of admision.ucsc.cl and it.ucsc.cl print, under "Malla curricular", a heading per
semester and a list of its subjects; where a career has menciones or a day and an evening plan, one after the other under a
heading of its own. Of the menciones only what all share is taken; of the day and evening plans, the one that lasts what the
registry says. A plan is taken only if its semesters run 1..N, N is the registry's duration and no two semesters are the same list.
Electives ("Optativo de profundización") are left out. The careers with a misprinted name (ERRATAS) go whole to the second file, with
the name corrected: the verifier cannot find it in the page, so it waits for the user's acceptance.
"""
from __future__ import annotations

import csv
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_pdf_peru import _bajar
from rumbo_scraper.paises.mallas_web import _limpio
from rumbo_scraper.verificacion import plano

SITIOS = ("https://admision.ucsc.cl/carreras/", "https://it.ucsc.cl/carreras/")
CODIGO = "93"
# The page's career -> the programme as the registry names it, where the address does not say it.
CARRERAS = {
    "derecho": "LICENCIATURA EN DERECHO",
    "pedagogia-en-educacion-basica-con-mencion-en-lenguaje-comunicacion-y-ciencias-sociales-matematica-y-ciencias-naturales":
        "PEDAGOGIA EN EDUCACION BASICA",
    "tecnico-universitario-en-administracion-online": "TECNICO UNIVERSITARIO EN ADMINISTRACION",
    "tecnico-universitario-en-administracion-publica-online": "TECNICO UNIVERSITARIO EN ADMINISTRACION PUBLICA",
}
MODALIDAD = {  # the only two careers with a page for each modality
    "tecnico-universitario-en-administracion": "presencial", "tecnico-universitario-en-administracion-online": "distancia",
    "tecnico-universitario-en-administracion-publica": "presencial", "tecnico-universitario-en-administracion-publica-online": "distancia",
}
# The continuity programme (3 years) has the name of the regular one (4.5) in the registry, and the load goes to the regular one.
FUERA = {"programa-de-prosecucion-de-estudios-en-educacion-de-parvulos"}
ERRATAS = {  # as the page prints it -> as it should read
    "FUDAMENTOS TEOLÓGICOS": "FUNDAMENTOS TEOLÓGICOS", "FUDAMENTOS FILOSÓFICOS": "FUNDAMENTOS FILOSÓFICOS",
    "FISOLOGÍA Y FISIOPATOLOGÍA I": "FISIOLOGÍA Y FISIOPATOLOGÍA I", "FISOLOGÍA Y FISIOPATOLOGÍA II": "FISIOLOGÍA Y FISIOPATOLOGÍA II",
    "Cirugía dentomaxiar I": "Cirugía dentomaxilar I", "Autoregulación y autocuidado": "Autorregulación y autocuidado",
}
NO_SON = re.compile(r"optativo|cursos? carrera de inter[eé]s", re.I)
PROPIOS = {"bim": "BIM", "cad": "CAD", "erp": "ERP", "iva": "IVA", "tu": "TU", "tic": "TIC", "3d": "3D", "chile": "Chile", "san": "San",
           "pablo": "Pablo", "juan": "Juan", "tomás": "Tomás", "aquino": "Aquino", "big": "Big", "data": "Data", "tics": "TICs"}
ROMANOS = {r: n for n, r in enumerate("I II III IV V VI VII VIII IX X XI XII XIII XIV".split(), 1)}


def nombre(texto: str) -> str:
    texto = re.sub(r"\s*\([^)]*\)$", "", texto)  # "(ANUAL)", "(acreditar realización entre 1er y 4to semestre)"
    if texto != texto.upper():
        return texto[:1].upper() + texto[1:]
    texto = re.sub(r"[^\W_]+", lambda m: PROPIOS.get(m[0].lower(), m[0]), con_acentos(texto))
    return texto.replace("psicoterapeúticos", "psicoterapéuticos").replace("contínua", "continua").replace(
        "guión", "guion").replace("Lengua Latina", "Lengua latina")


def _semestres(titulo: str) -> list[int]:
    """The semesters a heading names: "1° Semestre", "IX Semestre", "11º Y 12° Semestre", "10°"; none if it is another heading."""
    m = re.match(r"(?:(\d+)\s*[°º]|([IVX]+)(?= SEMESTRE))(?:\s*y\s*(\d+)\s*[°º])?\s*(?:(?:seme|sesme)\w+.*)?$", titulo, re.I)
    if not m:
        return []
    return [int(m[1]) if m[1] else ROMANOS[m[2].upper()]] + ([int(m[3])] if m[3] else [])


def planes_de(pagina: str) -> list[list[tuple[list[int], list[str]]]]:
    """The plans of the page, each a list of (semesters, subjects as printed): a new one starts at every semester 1."""
    inicio = pagina.find('id="malla-curricular"')
    if inicio < 0:
        return []
    pagina = re.sub(r"<(script|style)\b.*?</\1>", " ", pagina[inicio:], flags=re.S | re.I)
    salida: list[list[tuple[list[int], list[str]]]] = []
    trozos = re.split(r"(<h[2-4]\b[^>]*>.*?</h[2-4]>)", pagina, flags=re.S)
    for marca, cuerpo in zip(trozos[1::2], trozos[2::2]):
        titulo = _limpio(marca)
        if re.match(r"Cuerpo académico|Información estudiantil", titulo):
            break
        if numeros := _semestres(titulo):
            if numeros[0] == 1 or not salida:
                salida.append([])
            lista = re.search(r"<ul[^>]*>(.*?)</ul>", cuerpo, re.S)
            salida[-1].append((numeros, [m for m in map(_limpio, re.findall(r"<li[^>]*>(.*?)</li>", lista[1] if lista else "", re.S)) if m]))
    return salida


def malla(leidos: list[list[tuple[list[int], list[str]]]], duraciones: set[float]) -> tuple[list[tuple[int, str, str]], bool, str]:
    """(rows of year, period and subject; whether a name was corrected; why the plan was not taken)."""
    largos = [max(n for ns, _ in p for n in ns) for p in leidos]
    suyos = [p for p, largo in zip(leidos, largos) if largo / 2 in duraciones]
    if not suyos:
        return [], False, f"semestres {largos}, duración en la base {sorted(duraciones)}"
    for plan in suyos:
        numeros = [n for ns, _ in plan for n in ns]
        listas = [tuple(ms) for _, ms in plan if len(ms) > 2]
        if numeros != list(range(1, len(numeros) + 1)) or any(not ms for _, ms in plan):
            return [], False, f"semestres salteados o vacíos: {numeros}"
        if len(set(listas)) != len(listas):
            return [], False, "un semestre repetido"
    de_cada_uno = [{plano(nombre(ERRATAS.get(m, m))) for _, ms in p for m in ms} for p in suyos]
    filas, vistas, corregida = [], set(), False
    for numeros, materias in suyos[0]:
        periodo = f"semestre {numeros[0]}" if len(numeros) == 1 else f"semestres {numeros[0]} y {numeros[1]}"
        for materia in materias:
            propio = nombre(ERRATAS.get(materia, materia))
            clave = plano(propio)
            if NO_SON.search(propio) or clave in vistas or not all(clave in otras for otras in de_cada_uno):
                continue
            vistas.add(clave)
            corregida |= materia in ERRATAS
            filas.append(((numeros[0] + 1) // 2, periodo, propio))
    return filas, corregida, ""


def escribir(destino: Path, espera: Path) -> None:
    urls = sorted({u for sitio in SITIOS if (indice := _bajar(sitio))
                   for u in re.findall(r"https://(?:admision|it)\.ucsc\.cl/carreras/[a-z0-9-]+/", indice.read_text(errors="ignore"))})
    base: dict[str, tuple[str, str]] = {}
    duraciones: dict[str, set[float]] = {}
    for linea in planes._psql(
            f"select programa, nivel, duracion_anios from paises_programas where pais = 'CHL' and codigo_institucion = '{CODIGO}' "
            "and nivel in ('grado', 'pregrado', 'tecnicatura');").splitlines():
        programa, nivel, anios = linea.split("\t")
        base[plano(programa)] = (programa, nivel)
        duraciones.setdefault(plano(programa), set()).add(float(anios or 0))
    with ThreadPoolExecutor(5) as hilos:
        paginas = list(hilos.map(_bajar, urls))
    filas, esperan = [], []
    for url, pagina in zip(urls, paginas):
        carrera = url.split("/")[-2]
        clave = plano(CARRERAS.get(carrera, carrera.replace("-", " ")))
        if carrera in FUERA or clave not in base or pagina is None:
            print(f"{carrera[:60]:60} {'afuera' if carrera in FUERA else 'no está en la base' if clave not in base else 'sin página'}")
            continue
        leidos = planes_de(pagina.read_text(errors="ignore"))
        materias, corregida, motivo = malla(leidos, duraciones[clave]) if leidos else ([], False, "sin malla")
        print(f"{base[clave][0][:60]:60} {len(leidos)} planes {len(materias):3} mat {motivo}{'EN ESPERA' if corregida else ''}")
        (esperan if corregida else filas).extend(
            ["CHL", CODIGO, *base[clave], anio, periodo, materia, url, MODALIDAD.get(carrera, ""), ""] for anio, periodo, materia in materias)
    for ruta, contenido in ((destino, filas), (espera, esperan)):
        with open(ruta, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter="\t", lineterminator="\n")
            w.writerow([*planes.COLUMNAS, "modalidad", "sede"])
            w.writerows(contenido)
        print(f"{len(contenido)} filas en {ruta.name}")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]), Path(sys.argv[2]))
