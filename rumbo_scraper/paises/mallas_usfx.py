"""Study plans of the Universidad San Francisco Xavier de Chuquisaca (Bolivia), from its own plan system, si.usfx.bo/planestudio.

    python -m rumbo_scraper.paises.mallas_usfx CARPETA_DE_PAGINAS SALIDA.tsv

Each page is one career's table by "Curso". The column T.M. says what a subject is: N (normal), O (optional) or G (graduation).
Optional ones stay out. "Curso" is a year or a semester: it is a year when there are no more of them than the career lasts."""
import csv
import html
import re
import sys
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos

USFX = "universidad-mayor-real-y-pontificia-de-san-francisco-xavier"
DIRECCION = "https://si.usfx.bo/planestudio/ctrl/index.php?id=0&pag=123&ex=yes&op=pln&idc={}&idp={}&idf={}"
# Left out: Idiomas (HE 9), four languages of which a student takes two, and Ingeniería Civil (IC 32), whose last semesters list
# the subjects of every mention together, all of them marked as normal.
# (faculty, career, plan) as the system numbers them -> (name it shows, career of the registry, level, years it lasts there)
CARRERAS = {
    ("AR", 34, 11): ("ARQUITECTURA", "Arquitectura", "grado", 5),
    ("AR", 103, 1): ("DISEÑO DE INTERIORES", "Diseño de Interiores", "grado", 5),
    ("CP", 6, 15): ("CONTADURÍA PÚBLICA", "Contaduría Pública", "grado", 5),
    ("EA", 5, 14): ("ADMINISTRACIÓN DE EMPRESAS", "Administración de Empresas", "grado", 5),
    ("EA", 13, 15): ("ECONOMÍA", "Economía", "grado", 5),
    ("EF", 4, 13): ("ENFERMERÍA", "Enfermería", "grado", 5),
    ("EF", 70, 2): ("ENFERMERÍA OBSTETRIZ", "Enfermería Obstetriz", "grado", 5),
    ("FB", 33, 13): ("BIOQUÍMICA", "Bioquímica", "grado", 5),
    ("FB", 38, 13): ("QUÍMICA FARMACEUTICA", "Química Farmacéutica", "grado", 5),
    ("HE", 17, 16): ("TURISMO", "Turismo", "grado", 5),
    ("HE", 31, 12): ("PEDAGOGÍA", "Pedagogía", "grado", 5),
    ("HE", 40, 5): ("PSICOLOGÍA", "Psicología", "grado", 5),
    ("TC", 11, 13): ("MECÁNICA AUTOMOTRIZ", "Mecánica Automotriz", "tecnicatura", 3),
    ("TC", 12, 13): ("ELECTRICIDAD", "Electricidad", "tecnicatura", 3),
    ("TC", 24, 12): ("CONSTRUCCIÓN CIVIL", "Construcción Civil", "tecnicatura", 3),
    ("TC", 25, 12): ("TOPOGRAFÍA", "Topografía", "tecnicatura", 3),
    ("TC", 28, 13): ("ELECTRÓNICA", "Electrónica", "tecnicatura", 3),
    ("TC", 30, 12): ("MECÁNICA INDUSTRIAL", "Mecánica Industrial", "tecnicatura", 3),
    ("TC", 50, 4): ("METAL MECÁNICA", "Metal Mecánica", "tecnicatura", 3),
    ("TE", 8, 12): ("INGENIERÍA QUÍMICA", "Ingeniería Química", "grado", 5),
    ("TE", 18, 12): ("QUÍMICA INDUSTRIAL", "Química Industrial", "tecnicatura", 3),
    ("TE", 22, 12): ("INDUSTRIAS DE LA ALIMENTACIÓN", "Industrias de la Alimentación", "tecnicatura", 3),
    ("TE", 26, 11): ("INFORMÁTICA", "Informática", "tecnicatura", 3),
    ("TE", 35, 9): ("INGENIERÍA DE SISTEMAS", "Ingeniería de Sistemas", "grado", 5),
    ("TE", 37, 12): ("INGENIERÍA INDUSTRIAL", "Ingeniería Industrial", "grado", 5),
    ("TE", 43, 5): ("INGENIERÍA AMBIENTAL", "Ingeniería Ambiental", "grado", 5),
    ("TE", 56, 4): ("INGENIERÍA EN TELECOMUNICACIONES", "Ingeniería en Telecomunicaciones", "grado", 5),
    ("TE", 74, 2): ("PETROLEO Y GAS NATURAL TÉCNICO SUPERIOR", "Petróleo y Gas Natural", "tecnicatura", 3),
    ("TM", 14, 13): ("LABORATORIO CLÍNICO", "Laboratorio Clínico", "tecnicatura", 3),
    ("TM", 41, 4): ("NUTRICIÓN Y DIETÉTICA", "Nutrición y Dietética", "grado", 5),
    ("TM", 67, 3): ("KINESIOLOGÍA Y FISIOTERAPIA", "Kinesiología y Fisioterapia", "grado", 5),
    ("TM", 79, 3): ("BIO-IMAGENOLOGÍA", "Bioimagenología", "grado", 5),
}

# Here the graduation rows are alternatives (thesis, project or internship), not subjects everyone takes.
GRADUACION_A_ELEGIR = {"Pedagogía", "Psicología"}
SIGLAS = {"cnc": "CNC", "lan": "LAN", "fttx": "FTTX", "ti": "TI", "rrhh": "RRHH", "ssr": "SSR", "ssro": "SSRO"}
TILDES = {"automovil": "automóvil", "automaticas": "automáticas", "automecanica": "automecánica", "caldereria": "calderería",
          "avaluos": "avalúos", "radioisotopos": "radioisótopos", "diesel": "diésel", "plurilingues": "plurilingües"}
# What the system misprints, as it should read. The verifier does not find these in the source: the user accepts them.
ERRATAS = {"contrucciones": "construcciones", "mcroprocesadores": "microprocesadores", "concexiones": "conexiones",
           "requerimentos": "requerimientos"}


def nombre_propio(impreso: str) -> str:
    cambios = SIGLAS | TILDES | ERRATAS
    nombre = re.sub(r"[^\W\d_]+", lambda m: cambios.get(m[0].lower(), m[0]), con_acentos(impreso))
    return nombre[0].upper() + nombre[1:]


def _celda(texto: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", texto)).split())


def leer(pagina: str) -> tuple[str, list[tuple[int, str, str]]]:
    """The career's name and (course, kind, name as printed) of every subject."""
    pagina = re.sub(r"<!--.*?-->|<(script|style).*?</\1>", " ", pagina, flags=re.S)
    carrera = re.search(r"Carrera\s*:\s*(.*?)\s*Plan No", _celda(pagina))[1]
    curso, filas = 0, []
    for fila in re.findall(r"<tr.*?</tr>", pagina, re.S):
        celdas = [_celda(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", fila, re.S)]
        if len(celdas) == 1 and (m := re.fullmatch(r"Curso: (\d+)", celdas[0])):
            curso = int(m[1])
        elif len(celdas) == 11 and celdas[0].isdigit():
            if not curso or celdas[3] not in ("N", "O", "G") or not celdas[2]:
                raise ValueError(f"fila rara: {celdas[:4]}")
            filas.append((curso, celdas[3], celdas[2]))
    return carrera, filas


def plan(filas: list[tuple[int, str, str]], anios: int) -> list[tuple[int, str, str]]:
    """(year, period, name) of what every student takes."""
    ultimo = max(curso for curso, *_ in filas)
    por_anio = ultimo <= anios
    salida = [(c if por_anio else (c + 1) // 2, "" if por_anio else f"semestre {c}", nombre_propio(n)) for c, tipo, n in filas if tipo != "O"]
    nombres = [n.lower() for *_, n in salida]
    if repetidas := {n for n in nombres if nombres.count(n) > 1}:
        raise ValueError(f"repetidas: {sorted(repetidas)}")
    if {a for a, *_ in salida} != set(range(1, max(a for a, *_ in salida) + 1)):
        raise ValueError("hueco en los años")
    return salida


def main() -> None:
    carpeta, salida, programas = Path(sys.argv[1]), [], 0
    for (facultad, carrera, numero), (titulo, programa, nivel, anios) in CARRERAS.items():
        nombre, filas = leer((carpeta / f"{facultad}_{carrera}_{numero}.html").read_text(encoding="utf-8"))
        try:
            if nombre != titulo:
                raise ValueError(f"la página es de {nombre}")
            if programa in GRADUACION_A_ELEGIR:
                filas = [f for f in filas if f[1] != "G"]
            materias = plan(filas, anios)
        except ValueError as error:
            print(f"{programa} ({nivel}): NO. {error}")
            continue
        print(f"{programa} ({nivel}): {len(materias)} materias, {sum(t == 'O' for _, t, _ in filas)} optativas fuera, {materias[-1][0]} años")
        salida += [("BOL", USFX, programa, nivel, a, p, n, DIRECCION.format(carrera, numero, facultad)) for a, p, n in materias]
        programas += 1
    with open(sys.argv[2], "w", newline="") as f:
        escritor = csv.writer(f, delimiter="\t")
        escritor.writerow(planes.COLUMNAS)
        escritor.writerows(salida)
    print(len(salida), "filas,", programas, "programas")


if __name__ == "__main__":
    main()
