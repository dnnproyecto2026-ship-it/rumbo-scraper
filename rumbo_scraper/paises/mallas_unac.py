"""Plans of the Universidad Nacional del Callao (SUNEDU 27): each faculty's current plan, or the resolution that approved all of them in 2023.

Every plan prints a ruled table per cycle with the course's code. The cycle comes from its own column or, without one, from the code.
Not loaded: electives, thesis, internships and cultural or sport activities.

    python -m rumbo_scraper.paises.mallas_unac SALIDA.tsv
"""
from __future__ import annotations

import csv
import logging
import re
import subprocess
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON
from rumbo_scraper.verificacion import plano

TODOS = "https://fiarn.unac.edu.pe/wp-content/uploads/2023/03/PLAN-DE-ESTUDIOS-2023.pdf"  # the sixteen plans of Resolución 012-23-CU
# programme: (document, first page, last page)
PLANES = {
    "Administración": (TODOS, 33, 38),
    "Contabilidad": ("https://fcc.unac.edu.pe/wp-content/uploads/2025/01/PLAN-DE-ESTUDIOS-2022-_modif.-Resol.102-24-CU_.pdf", 1, 2),
    "Economía": (TODOS, 161, 165),
    "Educación Física": (TODOS, 262, 264),
    "Física": ("https://fcnm.unac.edu.pe/wp-content/uploads/2026/12/R.C.U-N%C2%B0-229-26-CU-RATIFICA-ACTUALIZACION-PLAN-ESTUDIOS-DE-FISICA-FCNM-2026.pdf", 39, 41),
    "Matemática": ("https://fcnm.unac.edu.pe/wp-content/uploads/2023/07/PLAN-DE-ESTUDIOS-MATEMATICA-2023.pdf", 33, 35),
    "Ingeniería de Alimentos": ("https://fipa.unac.edu.pe/wp-content/uploads/2026/05/RES-N%C2%B0-085-2026-CFIPA-APROBAR-PLAN-CURRICULAR-DEL-PROGRAMA-DE-ESTUDIOS-DE-INGENIERIA-DE-ALIMENTOS-2026-3.pdf", 53, 55),
    "Ingeniería Pesquera": ("https://fipa.unac.edu.pe/wp-content/uploads/2026/09/237-26-CU-ATIFICA-ACTUALIZACION-PLAN-ESTUDIOS-DE-PESQUERA-FIPA-2.pdf", 36, 38),
    "Ingeniería en Energía": (TODOS, 835, 837),
    "Ingeniería Mecánica": (TODOS, 936, 938),
    "Ingeniería Industrial": (TODOS, 1025, 1029),
    "Ingeniería de Sistemas": (TODOS, 1127, 1131),
    "Ingeniería Eléctrica": (TODOS, 1247, 1251),
    "Ingeniería Electrónica": (TODOS, 1327, 1329),
    "Ingeniería Ambiental y de Recursos Naturales": (TODOS, 1456, 1458),
}
CODIGO = re.compile(r"[A-Z]{0,5}[ -]?\d{3,5}")
ROMANOS = {r: n for n, r in enumerate("I II III IV V VI VII VIII IX X".split(), 1)}
NO = re.compile(r"(?i)\(\s*\*?\s*e(lectiv[oa])?\s*\)|\(\s*e\d\s*\)|electiv|\btesis\b|pr[aá]cticas? (pre|prof)|^(taller de )?actividades? (cultural|art|deport|orat)|^trabajo de invest"
                r"|^idioma extranjero o lengua")
ARREGLOS = {  # words that the narrow columns of the resolution cut, and its slips
    "microeconómi ca": "microeconómica", "macroeconó mica": "macroeconómica", "Programació n": "Programación", "constitución al": "constitucional",
    "internacional es": "internacionales", "Microfinanza s": "Microfinanzas", "Electro magnetismo": "Electromagnetismo", "aplicadaa": "aplicada a",
    "Microeconom etría": "Microeconometría", "Macroecono metría": "Macroeconometría", "automatizacio n": "automatización", "organización ales": "organizacionales",
    "Mareomotriz, geotérmica y": "Centrales de energía mareomotriz, geotérmica y biomásica", "Producción y Tecnologías": "Producción y Tecnologías Limpias",
    "del perú": "del Perú", "rrhh": "RRHH", "Dibujo en ingeniería II:": "Dibujo en ingeniería II",
}
SIN_MARCA = {"Educación Física"}  # its E means "específico"
# rows that the table reader loses where the page breaks
SUELTAS = {"Administración": [(3, "ECONOMÍA DE EMPRESA", "1303", "O")]}
ROMANO = re.compile(r"\b(i{1,3}|iv|vi{0,3}|ix|x)\b(?=$|[ :.,)-])", re.I)


def ciclo_de(codigo: str) -> int | None:
    """The cycle that the code states: IA 101 -> 1, FI-1001 -> 10, IP008 -> 10, E0843 -> 8, 1101 -> 1."""
    if re.fullmatch(r"E010\d\d", codigo):  # Energía writes five figures in the tenth
        return 10
    letras, n = re.fullmatch(r"([A-Z]*)[ -]?(\d+)", codigo).groups()
    if len(n) == 3:
        return int(n[0]) or 10
    if len(n) == 4 and (n[0] == "0" or letras):
        return int(n[:2])
    return int(n[1:-2]) or 10 if len(n) >= 4 else None


def de_tabla(renglones: list[list]) -> list[tuple[int, str, str, str]]:
    """(cycle, name, code, mark). The mark is O (compulsory), E (elective) or nothing. A name goes on in the rows that hold only text."""
    salida: list[list] = []
    abierta = False
    for renglon in renglones:
        celdas = [" ".join((c or "").split()) for c in renglon]
        llenas = [c for c in celdas if c]
        k = next((i for i, c in enumerate(celdas) if i < 6 and CODIGO.fullmatch(c)), None)
        if k is not None:
            j = next((i for i in range(k + 1, len(celdas)) if celdas[i] not in ROMANOS and len(re.sub(r"[^A-Za-zÁÉÍÓÚÑáéíóúñ]", "", celdas[i])) > 3), None)
            romano = next((ROMANOS[c] for c in celdas[:j] if c in ROMANOS), None) if j else None
            ciclo = romano or ciclo_de(celdas[k])
            abierta = bool(j and ciclo)
            if abierta:
                resto = celdas[k + 1:j] + celdas[j + 1:]
                siguiente = next((c for c in celdas[j + 1:] if c), "")
                marca = "O" if "O" in resto or siguiente in ("0", "-0") or "OBLIGATORIO" in resto else "E" if "E" in resto or "ELECTIVO" in resto else ""
                salida.append([ciclo, celdas[j], celdas[k], marca, romano])
        elif abierta and len(llenas) == 1 and re.search(r"[A-Za-zÁÉÍÓÚÑ]", llenas[0]) and not re.search(r"(?i)ciclo|total|tabla", llenas[0]):
            salida[-1][1] += " " + llenas[0]
        elif llenas and any(re.search(r"[A-Za-z]", c) for c in llenas):
            abierta = False
    con_ciclo = sum(bool(f[4]) for f in salida) * 2 > len(salida)  # the lists by area that follow don't state the cycle
    return [(c, n, cod, m) for c, n, cod, m, romano in salida if romano or not con_ciclo]


def de_texto(texto: str) -> list[tuple[int, str, str, str]]:
    """The pages whose table has no rules: Ingeniería Mecánica and the end of Energía. A long name is written above and below its code."""
    lineas = [l for l in texto.splitlines() if l.strip()]
    salida = []
    for i, linea in enumerate(lineas):
        if m := re.match(r"\s*(?:\d\d\s+)?([EM][O0]\d{3,4}|[EM]\d{4})\s+(.*?)\s*-?\b([OE0])\s+[\d-]\s", linea):
            nombre = m[2] or " ".join(l.strip() for l in (lineas[i - 1], lineas[i + 1]))
            codigo = m[1].replace("O", "0")
            salida.append((ciclo_de(codigo), nombre, codigo, "E" if m[3] == "E" else "O"))
    return salida


def materias(filas: list[tuple[int, str, str, str]]) -> list[tuple[int, str]]:
    marcadas = any(m == "O" for *_, m in filas)
    salida, vistas = [], set()
    for ciclo, nombre, codigo, marca in filas:
        nombre = " ".join(nombre.split()).strip("-. ")
        if not nombre or marcadas and marca != "O" or NO.search(nombre) or NO_SON.search(nombre) or re.match(r"EL[ -]?\d", codigo) or plano(nombre) in vistas:
            continue
        vistas.add(plano(nombre))
        nombre = con_acentos(nombre) if nombre.isupper() else nombre
        nombre = ROMANO.sub(lambda r: r[0].upper(), nombre[0].upper() + nombre[1:])
        for mal, bien in ARREGLOS.items():
            nombre = nombre.replace(mal, bien)
        salida.append((ciclo, nombre))
    return sorted(salida, key=lambda f: f[0])


def filas_de(url: str, primera: int, ultima: int) -> list[tuple[int, str, str, str]]:
    import pdfplumber
    logging.getLogger("pdfminer").setLevel(logging.ERROR)
    documento = planes.descargar(url)
    salida, renglones = [], []
    with pdfplumber.open(documento, pages=list(range(primera, ultima + 1))) as pdf:
        for pagina in pdf.pages:
            if tablas := pagina.find_tables():
                renglones += [r for t in tablas for r in t.extract()]
            else:
                n = str(pagina.page_number)
                salida += de_texto(subprocess.run(["pdftotext", "-layout", "-f", n, "-l", n, str(documento), "-"], stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout)
    return de_tabla(renglones) + salida


# Ingeniería Química, pages 1543 and 1544 of the resolution, copied by eye because its rows overlap; a line per cycle, without electives and thesis
QUIMICA = """Matemática I; Matemática básica; Química general I; Recursos naturales del Perú; Metodología del trabajo universitario; Estado, sociedad, cultura y desarrollo humano
Matemática II; Química general II; Física I; Psicología industrial; Informática aplicada para ingeniería
Matemática III; Física II; Química orgánica I; Química inorgánica; Estadística; Dibujo técnico para ingeniería química
Química orgánica II; Electricidad y electrónica aplicada; Fisicoquímica I; Química analítica cualitativa; Métodos numéricos
Fisicoquímica II; Balance de materia y energía; Química analítica cuantitativa; Termodinámica I; Materiales de ingeniería
Análisis instrumental; Fenómenos de transporte; Metodología de la investigación; Termodinámica II; Tratamiento de aguas
Mecánica de fluidos; Transferencia de calor; Procesos biotecnológicos; Ingeniería de procesos I
Laboratorio de ingeniería química I; Transferencia de masa I; Ingeniería de las reacciones químicas I; Mecánica de partículas; Modelamiento y simulación de procesos; Ingeniería de procesos II
Transferencia de masa II; Ingeniería de las reacciones químicas II; Automatización y control de procesos; Ingeniería económica; Laboratorio de ingeniería química II
Laboratorio de ingeniería química III; Ingeniería ambiental; Diseño de plantas; Seguridad industrial; Formulación y evaluación de proyectos"""


def filas() -> list[list]:
    salida = []
    for programa, (url, primera, ultima) in PLANES.items():
        crudas = filas_de(url, primera, ultima) + SUELTAS.get(programa, [])
        if programa in SIN_MARCA:
            crudas = [(*f[:3], "") for f in crudas]
        suyas = materias(crudas)
        por_ciclo = [sum(c == n for c, _ in suyas) for n in range(1, 11)]
        print(f"{programa:45} filas {len(crudas):3} materias {len(suyas):3} por ciclo {por_ciclo}")
        salida += [["PER", "27", programa, "grado", (n + 1) // 2, f"ciclo {n}", m, url] for n, m in suyas]
    salida += [["PER", "27", "Ingeniería Química", "grado", (n + 1) // 2, f"ciclo {n}", m, TODOS] for n, l in enumerate(QUIMICA.splitlines(), 1) for m in l.split("; ")]
    return salida


if __name__ == "__main__":
    todas = filas()
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(todas)
    print(len(todas), "materias,", len({f[2] for f in todas}), "carreras")
