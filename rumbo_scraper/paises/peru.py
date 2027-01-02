"""Peru: SUNEDU's open-data sheet "Programas de Universidades" (datosabiertos.gob.pe, ODC-BY). One row per program per site
of a licensed university; the sheet has level and place but no duration and no plan of subjects."""
import csv
import sys
import unicodedata
from collections import defaultdict

NIVELES = {"Carrera Profesional": "grado", "Maestría": "maestria", "Doctorado": "doctorado",
           "Segunda Especialidad": "especializacion"}


def _filas(ruta: str):
    import xlrd  # the old .xls format needs xlrd
    hoja = xlrd.open_workbook(ruta).sheet_by_index(0)
    cab = [str(c).strip() for c in hoja.row_values(0)]
    for i in range(1, hoja.nrows):
        yield dict(zip(cab, hoja.row_values(i)))


def _clave(texto: str) -> str:
    sin = unicodedata.normalize("NFD", texto.lower())
    return " ".join("".join(c for c in sin if unicodedata.category(c) != "Mn").split())


def leer_programas(ruta: str) -> list[dict]:
    """One dict per (university, program, level), with every place it is taught at."""
    por_clave: dict[tuple, dict] = {}
    sedes = defaultdict(set)
    for f in _filas(ruta):
        nivel = NIVELES.get(str(f["NIVEL_ACADEMICO"]).strip())
        nombre = " ".join(str(f["DENOMINACION_PROGRAMA"]).split())
        if not nivel or not nombre:
            continue
        codigo = str(int(f["CODIGO_ENTIDAD"])) if isinstance(f["CODIGO_ENTIDAD"], float) else str(f["CODIGO_ENTIDAD"])
        k = (codigo, _clave(nombre), nivel)
        if k not in por_clave:
            por_clave[k] = {"pais": "PER", "codigo_universidad": codigo, "universidad": " ".join(str(f["NOMBRE"]).split()),
                            "gestion": str(f["TIPO_GESTION"]).strip(), "programa": nombre, "nivel": nivel,
                            "area": str(f["NOMBRE_CLASE_PROGRAMA_N2"]).strip().title()}
        sedes[k].add((str(f["DEPARTAMENTO_LOCAL"]).strip(), str(f["PROVINCIA_LOCAL"]).strip()))
    for k, fila in por_clave.items():
        fila["sedes"] = "; ".join(f"{d}/{p}" for d, p in sorted(sedes[k]))
    return list(por_clave.values())


MODALIDADES = {"Presencial": "Presencial", "Semi-Presencial": "Semipresencial", "A distancia": "A distancia"}


def con_tuni(filas: list[dict], ruta: str) -> int:
    """Adds duration, modality and number of courses from data/paises/peru/tuni_programas.tsv: SUNEDU's program list
    behind tuni.pe (portalapi.tuni.pe, localPrograma/listarporentidad), one row per program and modality. A duration of
    0 there means none was reported. Returns how many rows got a duration."""
    tuni = defaultdict(list)
    with open(ruta, encoding="utf-8") as fh:
        for d in csv.DictReader(fh, delimiter="\t"):
            tuni[(d["codigo_universidad"], _clave(d["programa"]), d["nivel"])].append(d)
    n = 0
    for f in filas:
        g = tuni.get((f["codigo_universidad"], _clave(f["programa"]), f["nivel"]), [])
        durs = {d["duracion_anios"] for d in g if d["duracion_anios"]}
        f["duracion_anios"] = durs.pop() if len(durs) == 1 else ""
        n += bool(f["duracion_anios"])
        mods = sorted({MODALIDADES[m] for d in g for m in d["modalidad"].split("/") if m in MODALIDADES})
        f["modalidad"] = "; ".join(mods)
        notas = []
        cursos = {d["cursos"] for d in g if d["cursos"]}
        if len(cursos) == 1:
            notas.append(f"{cursos.pop()} cursos (SUNEDU)")
        if g and all(d["autorizacion"] == "Declarado por la universidad" for d in g):
            notas.append("declarado por la universidad, no revisado en el licenciamiento")
        f["observaciones"] = ". ".join(notas)
    return n


def con_menciones(filas: list[dict], ruta: str) -> int:
    """Adds the degrees and titles each program awards (bachiller, licenciado, maestro, doctor, segunda especialidad)
    from data/paises/peru/tuni_menciones.tsv: SUNEDU's mentions behind tuni.pe (programamencion/ListarMencionEntidad),
    one row per program and mention. They go to grado_academico, joined with "; ", in the order SUNEDU gives them.
    Returns how many rows got at least one."""
    menc = defaultdict(list)
    with open(ruta, encoding="utf-8") as fh:
        for d in csv.DictReader(fh, delimiter="\t"):
            lista = menc[(d["codigo_universidad"], _clave(d["programa"]), d["nivel"])]
            if d["mencion"] and d["mencion"] not in lista:
                lista.append(d["mencion"])
    n = 0
    for f in filas:
        lista = menc.get((f["codigo_universidad"], _clave(f["programa"]), f["nivel"]), [])
        f["grado_academico"] = "; ".join(lista)
        n += bool(lista)
    return n


def con_sitios(filas: list[dict], ruta: str) -> int:
    """Fills the durations SUNEDU leaves at 0 from data/paises/peru/duraciones_sitios.tsv: what the university publishes on
    the program's own page (for example "Duración: 3 años" on each UPCH residency page), with the page in observaciones.
    A duration SUNEDU does give is never replaced. Returns how many rows got one."""
    with open(ruta, encoding="utf-8") as fh:
        sitio = {(d["codigo_universidad"], _clave(d["programa"]), d["nivel"]): d for d in csv.DictReader(fh, delimiter="\t")}
    n = 0
    for f in filas:
        d = sitio.get((f["codigo_universidad"], _clave(f["programa"]), f["nivel"]))
        if not d or f["duracion_anios"]:
            continue
        f["duracion_anios"] = d["duracion_anios"]
        f["observaciones"] = ". ".join(x for x in (f["observaciones"], "duración: " + d["url"]) if x)
        n += 1
    return n


def con_titulos_regla(filas: list[dict], ruta: str) -> int:
    """Fills grado_academico, only where SUNEDU gives none, from data/paises/peru/titulos_regla.tsv: titles derived from
    the program's name with a rule the user approved ("Maestría en X" gives "Maestro en X"), the rule in the fuente column.
    Returns how many rows got one."""
    with open(ruta, encoding="utf-8") as fh:
        regla = {(d["codigo_universidad"], _clave(d["programa"]), d["nivel"]): d for d in csv.DictReader(fh, delimiter="\t")}
    n = 0
    for f in filas:
        d = regla.get((f["codigo_universidad"], _clave(f["programa"]), f["nivel"]))
        if not d or f["grado_academico"]:
            continue
        f["grado_academico"] = d["titulo"]
        n += 1
    return n


if __name__ == "__main__":
    # python -m rumbo_scraper.paises.peru data/paises/peru/programas_2026.xls data/paises/peru/programas.csv
    #        [tuni_programas.tsv [tuni_menciones.tsv [duraciones_sitios.tsv [titulos_regla.tsv]]]]
    filas = leer_programas(sys.argv[1])
    if len(sys.argv) > 3:
        print(con_tuni(filas, sys.argv[3]), "con duración de SUNEDU (tuni.pe)")
    if len(sys.argv) > 4:
        print(con_menciones(filas, sys.argv[4]), "con grados y títulos de SUNEDU (tuni.pe)")
    if len(sys.argv) > 5:
        print(con_sitios(filas, sys.argv[5]), "con duración del sitio de su universidad")
    if len(sys.argv) > 6:
        print(con_titulos_regla(filas, sys.argv[6]), "con título por la regla del nombre")
    with open(sys.argv[2], "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    print(len(filas), "programas únicos")
