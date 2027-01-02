"""Bolivia: Universidad Mayor de San Simón, from the "Pensum de Materias" its own system prints for each career.

Each row has its level (a letter per semester, or the year in the annual careers), its subject and an "S" when elective: only the
compulsory ones are taken. The system cuts a name at 45 letters: those names are completed in `FINALES`. A career is not here
if it has several versions in force and nothing to tell which the registry means.

Usage: python -m rumbo_scraper.paises.mallas_umss OUT.tsv"""
import csv
import html
import re
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos

CODIGO = "universidad-mayor-de-san-simon"
URL = "https://websis.umss.edu.bo/umss_carrerasDesc.asp?codSer=UMSS&idCat=45&qual="

GRADO = {
    "Administración de Empresas": "109401", "Antropología": "142131", "Biología": "399501", "Bioquímica y Farmacia": "049001",
    "Ciencia Política": "280101", "Derecho": "279901", "Didáctica de la Física": "760101", "Economía": "059801",
    "Física": "359201", "Fisioterapia y Kinesiología": "129091", "Ing. Agroforestal": "157161",
    "Ingeniería Agroindustrial": "117071", "Ingeniería Agronómica": "718801", "Ingeniería Civil": "320902",
    "Ingeniería Comercial": "125091", "Ingeniería de Sistemas": "411702", "Ingeniería Electromecánica": "650001",
    "Ingeniería Electrónica": "429701", "Ingeniería en Agricultura Tropical y Manejo de Recursos Renovables": "103020",
    "Ingeniería en Alimentos": "409701", "Ingeniería en Matemáticas": "439801", "Ingeniería Forestal": "730602",
    "Ingeniería Industrial": "309801", "Ingeniería Mecánica": "319801", "Ingeniería Química": "339701",
    "Ing. Petroquímica": "150141", "Licenciatura en Construcciones": "151141", "Matemáticas": "349701", "Medicina": "188301",
    "Música": "145141", "Nutrición y Dietética": "133011", "Psicología": "240101",
    "Recursos Hídricos para la Agropecuaria": "154141", "Sociología": "150802",
}
TECNICATURA = {
    "Agronomía": "168201", "Construcción Civil": "589401", "Industria de Alimentos": "569201", "Mecánica Automotriz": "720101",
    "Mecánica Industrial": "489201", "Química Industrial": "529801",
}
# The system cuts a name at 45 letters: the endings the user accepted on 2026-12-27 for these 14 careers.
CORTADAS = {
    "Arquitectura": "202002", "Contaduría Pública": "089801", "Ing. Ambiental": "149141", "Ingeniería Eléctrica": "299701",
    "Ingeniería Financiera": "126091", "Ingeniería Informática": "134111", "Medicina, Veterinaria y Zootecnia": "039503",
    "Mecánica Automotriz y Maquinaria Agroindustrial": "131091", "Odontología": "179901",
    "Planificación del Territorio y Medio Ambiente": "127091", "Química": "389701", "Trabajo Social": "108061",
    "Turismo": "231802", "Lingüística Aplicada a la Enseñanza de Lenguas": "172261",
}
FINALES = {
    "HISTORIA DE LA ARQUITECT. Y EL URBANISMO UNIV": "ERSAL",
    "POLITICAS PLANIFIC. Y PLANES URBANO AMBIENTAL": "ES",
    "CONTABILIDAD DE BANCOS Y ENTIDADES FINANCIERA": "S",
    "GEST. INT. RIESGO DE DES. Y ADAP. CAMBIO CLIM": "ÁTICO",
    "TOPICOS ELECTRICOS II (ELECTRONICA DE POT. II": ")",
    "ESTRUCTURA Y SEMANTICA DE LENGUAJES DE PROGRA": "MACION",
    "PRACTICA EN CLINICAS FARMAC. Y CIRUGIA VETER": "INARIA",
    "ERGONOMIA Y SEGURIDAD DE LA MAQUINARIA AGRICO": "LA",
    "MATERIALES ODONTOLOGICOS Y TECNICAS DE LABORA": "TORIO",
    "INFRAESTRUCTURA PARA ESPACIOS URBANOS Y RURAL": "ES",
    "PLANIFICACION ORGANIZACION Y CONTROL DE CALID": "AD",
    "FUNDAMENTOS DE LA SOCIOLOGIA PARA TRABAJO SOC": "IAL",
    "FUNDAMENTOS DE LA PSICOLOGIA PARA TRABAJO SOC": "IAL",
    "ESTUDIOS AVANZADOS EN INTERV. SOCIAL INDIVIDU": "AL",
    "ESTUDIOS AVANZADOS EN INTERV SOCIAL COMUNITAR": "IA",
    "INCIDENCIA EN POLITICA PUBLIC Y ACCION COLECT": "IVA",
    "INVESTIGACION CUANTITATIVA APLICADA A LA LING": "ÜISTICA",
}


def filas_del_pensum(pagina: str) -> list[list[str]]:
    """[level, code, subject, kind, elective, ...] of each subject."""
    salida = []
    for tr in re.findall(r"<tr.*?</tr>", pagina, re.S | re.I):
        celdas = [" ".join(html.unescape(re.sub("<[^>]+>", " ", c)).split())
                  for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S | re.I)]
        if len(celdas) >= 6 and re.fullmatch(r"\d{5,8}", celdas[1]) and re.fullmatch(r"[A-L1-7]", celdas[0]):
            salida.append(celdas)
    return salida


def leer(programa: str, nivel: str, qual: str, pagina: str) -> list[tuple]:
    if f"digo: {qual}" not in " ".join(html.unescape(re.sub("<[^>]+>", " ", pagina)).split()):
        raise ValueError(f"{programa}: la página no es la del código {qual}")
    salida, vistos = [], set()
    for celdas in filas_del_pensum(pagina):
        nombre = con_acentos(celdas[2] + FINALES.get(celdas[2], ""))
        if celdas[4] == "S" or nombre.lower() in vistos:
            continue
        vistos.add(nombre.lower())
        if celdas[0].isdigit():
            anio, periodo = int(celdas[0]), "anual"
        else:
            semestre = ord(celdas[0]) - 64
            anio, periodo = (semestre + 1) // 2, f"semestre {semestre}"
        salida.append(("BOL", CODIGO, programa, nivel, anio, periodo, nombre, URL + qual))
    anios = {f[4] for f in salida}
    if len(salida) < 20 or anios != set(range(1, max(anios) + 1)):
        raise ValueError(f"{programa}: {len(salida)} materias en los años {sorted(anios)}")
    return salida


def filas() -> list[tuple]:
    salida = []
    for nivel, carreras in (("grado", GRADO), ("grado", CORTADAS), ("tecnicatura", TECNICATURA)):
        for programa, qual in carreras.items():
            salida += leer(programa, nivel, qual, planes.descargar(URL + qual).read_bytes().decode("latin-1"))
    return salida


def main() -> None:
    hechas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(hechas)
    print(len(hechas), "filas,", len({f[2:4] for f in hechas}), "programas")


if __name__ == "__main__":
    main()
