"""The plans of the Universidad Austral de Chile (code 90): each career's page links "plandeestudio.php?car=N", one table per semester
with the code and the name of each subject in capitals.

    python -m rumbo_scraper.paises.mallas_uach SALIDA.tsv

The "Mención" and "Elección Profesional" blocks give only the subjects all of them share, and the subjects marked (a) to (d), which
are the alternative ways to the degree, are left out, as are the slots for electives ("OFG" is one). A career given in several campuses goes in once when its plans are the same, and once per campus when they are not."""
import csv
import html
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.verificacion import plano

AGENTE = "RumboScraper/0.4 (+catalogo educativo publico)"
CODIGO = "90"
PORTADA = "https://www.uach.cl/admision/"
PLAN = "https://www.uach.cl/dw/admision/plandeestudio.php?car="
# Valdivia's list goes on in a second address, "va1divia", which its own menu links.
SEDES = {"valdivia": "Valdivia", "va1divia": "Valdivia", "osorno": "Osorno", "puerto-montt": "Puerto Montt", "coyhaique": "Coyhaique"}
ROMANOS = {r: n for n, r in enumerate("I II III IV V VI VII VIII IX X XI XII XIII XIV".split(), 1)}
# The page's career -> the programme as the registry names it, when they differ.
NOMBRES: dict[str, str] = {"administracion empresas de turismo": "ADMINISTRACION DE EMPRESAS DE TURISMO", "diseno": "DISEÑO",
                           "ingenieria en conservacion de recursos naturales ingenieria forestal":
                           "INGENIERIA EN CONSERVACION DE RECURSOS NATURALES - INGENIERIA FORESTAL"}
FUERA = {"licenciatura en ciencias con mencion"}  # its two mentions share only fourteen subjects
NO_SON = re.compile(r"\b(optativ[oa]s?|electiv[oa]s?)\b|^OFG \d|\([a-d]\)$", re.I)
PROPIOS = {"chile": "Chile", "patagonia": "Patagonia", "euclides": "Euclides", "esol": "ESOL", "tesol": "TESOL", "elt": "ELT", "l2": "L2",
           "tic": "TIC", "orl": "ORL", "english": "English", "inglesa": "inglesa", "cs": "Cs", "cad": "CAD", "bim": "BIM", "sig": "SIG"}
ERRATAS = {"Exámen": "Examen", "exámen": "examen", "Metódo": "Método", "comprehensión": "comprehension", "lingüistics": "linguistics",
           "Guión": "Guion", "guión": "guion", "vernácularidad": "vernacularidad", "Talller": "Taller", "audivisual": "audiovisual",
           "MÚSICA, ARTE Y SOCIEDAD": "Música, arte y sociedad", "Esol": "ESOL", "traumología": "traumatología", " ,": ","}


def _bajar(url: str) -> str:
    hecho = subprocess.run(["curl", "-sL", "--fail", "--max-time", "40", "-A", AGENTE, url], capture_output=True, timeout=60)
    return hecho.stdout.decode("utf-8", errors="replace") if hecho.returncode == 0 else ""


def _texto(trozo: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", trozo)).split())


def nombre(impreso: str) -> str:
    texto = re.sub(r"\s*(\([a-e]\)|\(a,b y c\)|\(?\*\)?|\.)$", "", impreso)
    texto = re.sub(r"[^\W_]+", lambda m: PROPIOS.get(m[0], m[0]), con_acentos(texto) if texto == texto.upper() else texto)
    for mal, bien in ERRATAS.items():
        texto = texto.replace(mal, bien)
    return texto


def _semestres(titulo: str) -> list[int]:
    m = re.fullmatch(r"([IVX]+)(?: - ([IVX]+))? SEMESTRES?", titulo)
    if not m:
        raise ValueError(f"encabezado desconocido: {titulo!r}")
    return [ROMANOS[r] for r in m.groups() if r]


def _bloque(pagina: str) -> list[tuple[int, str, str]]:
    """(year, period, subject as printed) of the tables of one block; the semesters must go on one after the other."""
    titulos = list(re.finditer(r"<span[^>]*text-lg-5[^>]*>(.*?)</span>", pagina, re.S))
    salida, anterior = [], None
    for i, titulo in enumerate(titulos):
        semestres = _semestres(_texto(titulo[1]))
        if anterior and semestres[0] not in (anterior[0], anterior[0] + 1, anterior[-1] + 1):
            raise ValueError(f"tras el semestre {anterior} viene {semestres}")
        anterior = semestres
        tabla = pagina[titulo.end():titulos[i + 1].start() if i + 1 < len(titulos) else len(pagina)]
        tabla = tabla[tabla.find("<table"):].split("</table>")[0]
        filas = [[_texto(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", f, re.S)] for f in re.findall(r"<tr>(.*?)</tr>", tabla, re.S)]
        materias = [f[1] for f in filas if len(f) == 2 and f[1]]
        if not materias or len(materias) != len(filas):
            raise ValueError(f"semestre {semestres}: {len(materias)} materias en {len(filas)} filas")
        for materia in materias:
            anual = len(semestres) > 1 or materia.endswith("*") and "DIAGNÓSTICA" not in materia
            salida.append(((semestres[0] + 1) // 2, "anual" if anual else f"semestre {semestres[0]}", materia))
    return salida


def plan_de(pagina: str) -> list[tuple[int, str, str]]:
    """The subjects every student takes: the first block and those that all the blocks of mentions, if any, share."""
    pagina = re.sub(r"<(script|style)\b.*?</\1>|<!--.*?-->", " ", pagina, flags=re.S | re.I)
    tronco, *menciones = re.split(r"(?:Menci(?:ó|&oacute;|&#243;)n|Elecci(?:ó|&oacute;|&#243;)n Profesional)\s*(?:<[^>]+>\s*)*:", pagina)
    plan = _bloque(tronco)
    if menciones:
        bloques = [_bloque(m) for m in menciones]
        plan += [fila for fila in bloques[0] if all(fila in otro for otro in bloques[1:])]
    if not plan or (plan[0][0], plan[0][1]) != (1, "semestre 1"):
        raise ValueError("el plan no empieza en el primer semestre")
    return plan


def carreras() -> list[tuple[str, str, str]]:
    """(career, campus, number of its plan)."""
    paginas = {}
    for sede in SEDES:
        for url, texto in re.findall(rf'href="({re.escape(PORTADA + sede)}/[^"]+)"[^>]*>(.*?)</a>', _bajar(PORTADA + sede), re.S):
            if _texto(texto) and plano(_texto(texto)) not in FUERA:
                paginas[url] = (_texto(texto).removesuffix(" Osorno"), SEDES[sede])
    with ThreadPoolExecutor(4) as hilos:
        numeros = list(hilos.map(lambda u: re.search(r"plandeestudio\.php\?car=(\d+)", _bajar(u)), paginas))
    return sorted({(*datos, n[1]) for datos, n in zip(paginas.values(), numeros) if n})


def filas_de(carrera: str, planes: dict[str, tuple[str, list[tuple[int, str, str]]]]) -> list[list]:
    """The rows of one career from its plan in each campus: campus -> (number, plan)."""
    programa = NOMBRES.get(plano(carrera), plano(carrera).upper().replace(",", ""))
    distintos = len({tuple(plan) for _, plan in planes.values()}) > 1
    salida = []
    for sede, (numero, plan) in planes.items():
        for anio, periodo, materia in dict.fromkeys(plan):
            if not NO_SON.search(materia):
                salida.append(["CHL", CODIGO, programa, "pregrado" if programa in PREGRADO else "grado", anio, periodo,
                               nombre(materia), PLAN + numero, "", sede if distintos else ""])
        if not distintos:
            break
    return salida


PREGRADO = {"INGENIERIA PLAN COMUN"}


def main(destino: str) -> None:
    por_carrera: dict[str, dict] = {}
    lista = carreras()
    with ThreadPoolExecutor(4) as hilos:
        paginas = list(hilos.map(lambda c: _bajar(PLAN + c[2]), lista))
    for (carrera, sede, numero), pagina in zip(lista, paginas):
        try:
            por_carrera.setdefault(carrera, {})[sede] = (numero, plan_de(pagina))
        except ValueError as e:
            print(f"{carrera} ({sede}, {numero}): {e}")
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url modalidad sede".split())
        total = 0
        for carrera, planes in por_carrera.items():
            filas = filas_de(carrera, planes)
            escritor.writerows(filas)
            total += len(filas)
            print(f"{carrera[:60]:60} {len(filas):4} {'por sede' if filas and filas[0][9] else ''}")
    print(f"{total} filas")


if __name__ == "__main__":
    main(*sys.argv[1:])
