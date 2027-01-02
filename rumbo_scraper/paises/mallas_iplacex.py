"""Plans of studies of IP IPLACEX (Chile, SIES 152), from the grid on each career's page and the modules of each postítulo.

    python -m rumbo_scraper.paises.mallas_iplacex SALIDA.tsv EN_ESPERA.tsv

writes the rows `planes cargar` reads. Each career's page has the grid in its own HTML: years, bimestres (with how many subjects
each has) and subjects with their code. A plan is taken only if its bimestres run 1..N, each has the subjects it announces and
N bimestres last what the registry says. A subject that goes on for several bimestres (Práctica Profesional) is one row that names
them all. The PDFs of the grids are not read: the site's robots.txt leaves several out. The careers with a misprinted name (ERRATAS)
go whole to the second file, with the name corrected: the verifier cannot find it in the page, so it waits for the user's acceptance.
"""
from __future__ import annotations

import csv
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar
from rumbo_scraper.paises.mallas_web import _limpio
from rumbo_scraper.verificacion import plano

INDICES = ("https://www.iplacex.cl/careers-sitemap.xml", "https://www.iplacex.cl/postitle-sitemap.xml")
CODIGO = "152"
# The page's address -> the programme as the registry names it, where the address does not say it.
PROGRAMAS = {
    "administracion-publica-mencion-en-seguridad-publica-y-gestion-de-riesgos":
        "ADMINISTRACION PUBLICA, MENCION SEGURIDAD PUBLICA Y GESTION DE RIESGOS",
    "ingenieria-de-ejecucion-en-electricidad": "INGENIERIA EN EJECUCION EN ELECTRICIDAD",
    "ingenieria-en-administracion-seguridad-privada": "INGENIERIA EN ADMINISTRACION MENCION SEGURIDAD PRIVADA",  # the title it gives
    "ingenieria-en-operaciones-de-planta-minera": "INGENIERIA EN OPERACION DE PLANTA MINERA",
    "tecnico-electrico": "TECNICO EN ELECTRICO",
    "tecnico-en-administracion-de-centros-de-salud": "TECNICO EN ADMINISTRACION EN CENTROS DE SALUD",
    "tecnico-en-operaciones-mineras": "TECNICO EN OPERACION DE PLANTA MINERA",  # its heading; the other is a day career of 2 years
    "tecnico-en-salud-natural-y-terapias-complementarias": "TECNICO EN NATUROPATIA",  # its heading and its title
    "postitulo-de-mencionen-herramientas-para-la-docencia-en-educacion-online":
        "POST-TITULO DE MENCION HERRAMIENTAS PARA LA DOCENCIA EN EDUCACION ONLINE",
    "postitulo-mencion-en-inclusion-y-aprendizaje-escolar": "POST-TITULO DE MENCION EN INCLUSION Y APRENDIZAJE ESCOLAR",
    "postitulo-en-trastorno-del-lenguaje": "POSTITULO DE MENCION EN TRASTORNOS DEL LENGUAJE",
    "postitulo-en-diseno-universal-de-aprendizaje": "POST-TITULO EN DISEÑO UNIVERSAL DE APRENDIZAJE",
    "postitulo-en-discapacidad-intelectual": "POST-TITULO EN DISCAPACIDAD INTELECTUAL",
    "postitulo-de-mencion-necesidades-educativas-especiales": "POST-TITULO DE MENCION DE NECESIDADES EDUCATIVAS ESPECIALES",
}
# Its page prints the modules of the postítulo in Trastornos del Lenguaje.
FUERA = {"postitulo-de-mencionen-curriculum-y-evaluacion-para-la-educacion-parvularia-y-basica"}
# Names the registry has more than once, for other modalities and durations: the plan is only of the modality the page states.
MODALIDAD = {"tecnico-en-recursos-humanos": "distancia", "trabajo-social": "distancia", "topografia": "semipresencial"}
ERRATAS = {  # as the page prints it -> as it should read
    "Business Inteligence": "Business Intelligence", "Estructuras Sismoresistentes": "Estructuras Sismorresistentes",
    "Gestión de Proceso Industriales y Servicios": "Gestión de Procesos Industriales y Servicios",
    "Sistema de Producción Flexibles": "Sistemas de Producción Flexibles",
    "Sistemas de Protección Eléctricas": "Sistemas de Protecciones Eléctricas",
}
MENORES = set("a al con de del e el en la las los o para por sus u y".split())
SIGLAS = {s.lower(): s for s in ("BIM CAD ERP ETL IA IAAS IFRS II III IV MQ-UPC NIC PLC SAG SCADA SEO SEM SQL TIC UPC UX WAN "
                                 "GORE GRD IVA HW IoT").split()} | {"incoterms": "Incoterms", "docker": "Docker", "bi": "BI", "ms": "MS"}
TILDES = {"títulación": "titulación", "tecnologias": "tecnologías", "energetica": "energética", "construccion": "construcción",
          "publica": "pública", "deficit": "déficit"}


def nombre(texto: str) -> str:
    """The name with the capitals of a title ("Derecho De Familia" -> "Derecho de Familia") and without trade marks or final stop."""
    texto = " ".join(re.sub(r"\s*®", "", texto).split()).rstrip(".")

    def palabra(m: re.Match) -> str:
        baja = m[0].lower()
        if m.start() and baja in MENORES and not re.search(r"[:.]\s*$", texto[:m.start()]):
            return baja
        if baja in SIGLAS:
            return SIGLAS[baja]
        if baja in TILDES:
            return TILDES[baja].capitalize() if m[0][0].isupper() else TILDES[baja]
        return m[0]

    texto = re.sub(r"[^\W\d_]+(?:-upc)?", palabra, texto)
    return texto[:1].upper() + texto[1:]


def malla(pagina: str) -> tuple[list[tuple[int, int, str]], int, str]:
    """(year, bimestre and subject as printed, in order; how many bimestres; why it was not taken)."""
    pagina = pagina[pagina.find('class="ipx-mv2"'):]
    filas: list[tuple[int, int, str]] = []
    anuncia: dict[int, int] = {}
    anio = bimestre = 0
    for clase, texto in re.findall(r'<(?:span|h\d) class="(?:ipx-mv2__acc-title )?ipx-mv2__(acc-title|acc-title--bim|acc-sub--bim|asig-name|'
                                   r'acc-sub ipx-mv2__acc-sub--bim)">(.*?)</(?:span|h\d)>', pagina, re.S):
        texto = _limpio(texto)
        if clase == "asig-name":
            filas.append((anio, bimestre, texto))
        elif numero := re.search(r"\d+", texto):
            if clase == "acc-title":
                anio = int(numero[0])
            elif clase == "acc-title--bim":
                bimestre = int(numero[0])
                if bimestre in anuncia:
                    return [], 0, f"el bimestre {bimestre} está dos veces"
                anuncia[bimestre] = 0
            else:
                anuncia[bimestre] = int(numero[0])
    if list(anuncia) != list(range(1, len(anuncia) + 1)):
        return [], 0, f"bimestres salteados: {list(anuncia)}"
    mal = [b for b, n in anuncia.items() if n != sum(b == suyo for _, suyo, _ in filas)]
    return ([], 0, f"bimestres con otra cantidad de materias que la anunciada: {mal}") if mal else (filas, len(anuncia), "")


def modulos(pagina: str) -> list[str]:
    inicio = pagina.find("Plan de estudio</h2>")
    lista = pagina[inicio:pagina.find("</ul>", inicio)] if inicio >= 0 else ""
    return [_limpio(m) for m in re.findall(r'ipx-sp__card-body">(.*?)</div>', lista, re.S)]


def de_corrido(numeros: list[int]) -> str:
    if len(numeros) == 1:
        return f"bimestre {numeros[0]}"
    if len(numeros) > 2 and numeros == list(range(numeros[0], numeros[-1] + 1)):
        return f"bimestres {numeros[0]} a {numeros[-1]}"
    return f"bimestres {', '.join(map(str, numeros[:-1]))} y {numeros[-1]}"


def escribir(destino: Path, espera: Path) -> None:
    urls = [u for indice in INDICES if (ruta := _bajar(indice))
            for u in re.findall(r"<loc>(https://www\.iplacex\.cl/(?:carreras/carreras-[a-z0-9-]*online|postitulos)/[a-z0-9-]+/)</loc>",
                                ruta.read_text(errors="ignore"))]
    base: dict[str, tuple[str, str]] = {}
    duraciones: dict[str, set[float]] = {}
    for linea in planes._psql("select programa, nivel, duracion_anios from paises_programas where pais = 'CHL' and "
                              f"codigo_institucion = '{CODIGO}' and nivel <> 'diplomado';").splitlines():
        programa, nivel, anios = linea.split("\t")
        base[plano(programa)] = (programa, nivel)
        duraciones.setdefault(plano(programa), set()).add(float(anios or 0))
    with ThreadPoolExecutor(5) as hilos:
        paginas = list(hilos.map(_bajar, urls))
    filas, esperan = [], []
    for url, ruta in zip(urls, paginas):
        carrera = url.split("/")[-2]
        clave = plano(PROGRAMAS.get(carrera, carrera.replace("-", " ")))
        if carrera in FUERA or clave not in base or ruta is None:
            print(f"{carrera[:70]:70} {'afuera' if carrera in FUERA else 'no está en la base' if clave not in base else 'sin página'}")
            continue
        pagina = ruta.read_text(errors="ignore")
        if "/postitulos/" in url:
            suyas = [("", f"módulo {n}", nombre(m)) for n, m in enumerate(modulos(pagina), 1)]
            corregida, motivo = False, "" if len(suyas) == 6 else f"{len(suyas)} módulos"
        else:
            leidas, cuantos, motivo = malla(pagina)
            # two months each, and the registry counts twelve to the year
            if not motivo and not any(abs(cuantos * 2 / 12 - d) < 0.02 for d in duraciones[clave]):
                motivo = f"{cuantos} bimestres, duración en la base {sorted(duraciones[clave])}"
            corregida = any(m in ERRATAS for _, _, m in leidas)
            juntas: dict[str, tuple[int, str, list[int]]] = {}
            for anio, bimestre, materia in leidas:
                propio = nombre(ERRATAS.get(materia, materia))
                veces = juntas.setdefault(plano(propio), (anio, propio, []))[2]
                if bimestre not in veces:
                    veces.append(bimestre)
            suyas = [(anio, de_corrido(veces), propio) for anio, propio, veces in juntas.values()]
        print(f"{base[clave][0][:70]:70} {len(suyas):3} mat {motivo}{'EN ESPERA' if corregida else ''}")
        if not motivo:
            (esperan if corregida else filas).extend(
                ["CHL", CODIGO, *base[clave], anio, periodo, materia, url, MODALIDAD.get(carrera, ""), ""] for anio, periodo, materia in suyas)
    for ruta, contenido in ((destino, filas), (espera, esperan)):
        with open(ruta, "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter="\t", lineterminator="\n")
            w.writerow([*planes.COLUMNAS, "modalidad", "sede"])
            w.writerows(contenido)
        print(f"{len(contenido)} filas en {ruta.name}")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]), Path(sys.argv[2]))
