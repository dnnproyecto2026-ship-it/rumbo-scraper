"""Plans of studies of Universidad del Bío-Bío (Chile), from the table each career's admission page prints.

    python -m rumbo_scraper.paises.mallas_ubiobio SALIDA.tsv

writes the rows `planes cargar` reads. The table has a column per year ("Año 3") and in it a list per semester ("V SEMESTRE"). A page
is taken only if its semesters run I..N, two to a year, and all have subjects. A career given in both Concepción and Chillán has
a page for each: only what both print is taken, and the career is left out when they differ in more than a few subjects. The slots
of electives and of the "formación integral" on offer are not subjects.
"""
from __future__ import annotations

import csv
import html
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar
from rumbo_scraper.paises.mallas_utem import ROMANOS

SITIO = "https://ubiobio.cl/admision/Todas_las_Carreras"
CODIGO = "75"
CARRERAS = {
    "ARQUITECTURA": ["1/Arquitectura"], "DISEÑO GRAFICO": ["3/Diseno_Grafico"], "DISEÑO INDUSTRIAL": ["4/Diseno_Industrial"],
    "INGENIERIA EN CONSTRUCCION": ["2/Ingenieria_en_Construccion"], "INGENIERIA CIVIL QUIMICA": ["5/Ingenieria_Civil_Quimica"],
    "INGENIERIA CIVIL ELECTRICA": ["6/Ingenieria_Civil_Electrica"], "INGENIERIA CIVIL": ["7/Ingenieria_Civil"],
    "INGENIERIA CIVIL EN AUTOMATIZACION": ["9/Ingenieria_Civil_en_Automatizacion"],
    "INGENIERIA CIVIL INDUSTRIAL": ["10/Ingenieria_Civil_Industrial"], "INGENIERIA CIVIL MECANICA": ["11/Ingenieria_Civil_Mecanica"],
    "INGENIERIA CIVIL EN INFORMATICA": ["17/Ingenieria_Civil_en_Informatica_Concepcion", "18/Ingenieria_Civil_en_Informatica_Chillan"],
    "CONTADOR PUBLICO Y AUDITOR": ["15/Contador_Publico_y_Auditor_Concepcion", "16/Contador_Publico_y_Auditor_Chillan"],
    "INGENIERIA COMERCIAL": ["19/Ingenieria_Comercial_Concepcion", "20/Ingenieria_Comercial_Chillan"],
    "INGENIERIA DE EJECUCION EN COMPUTACION E INFORMATICA": ["21/Ingenieria_de_Ejecucion_en_Computacion_e_Informatica"],
    "ENFERMERIA": ["22/Enfermeria"], "FONOAUDIOLOGIA": ["23/Fonoaudiologia"], "INGENIERIA EN ALIMENTOS": ["24/Ingenieria_en_Alimentos"],
    "NUTRICION Y DIETETICA": ["25/Nutricion_y_Dietetica"], "PEDAGOGIA EN EDUCACION MATEMATICA": ["26/Pedagogia_en_Educacion_Matematica"],
    "PEDAGOGIA EN CASTELLANO Y COMUNICACION": ["27/Pedagogia_en_Castellano_y_Comunicacion"],
    "PEDAGOGIA EN CIENCIAS NATURALES MENCION BIOLOGIA O FISICA O QUIMICA":
        ["28/Pedagogia_en_Ciencias_Naturales_mencion_Biologia_o_Fisica_o_Quimica"],
    "PEDAGOGIA EN EDUCACION FISICA": ["29/Pedagogia_en_Educacion_Fisica"],
    "PEDAGOGIA EN EDUCACION GENERAL BASICA CON MENCION EN LENGUAJE Y COMUNICACION O EDUCACION MATEMATICA":
        ["30/Pedagogia_en_Educacion_General_Basica_con_mencion_en_Lenguaje_y_Comunicacion_o_Educacion_Matematica"],
    "PEDAGOGIA EN EDUCACION PARVULARIA MENCION DIDACTICA EN PRIMERA INFANCIA":
        ["31/Pedagogia_en_Educacion_Parvularia_Mencion_Didactica_en_Primera_Infancia"],
    "PEDAGOGIA EN HISTORIA Y GEOGRAFIA": ["32/Pedagogia_en_Historia_y_Geografia"], "PEDAGOGIA EN INGLES": ["33/Pedagogia_en_Ingles"],
    "PSICOLOGIA": ["34/Psicologia"], "TRABAJO SOCIAL": ["35/Trabajo_Social_Concepcion", "36/Trabajo_Social_Chillan"],
    "INGENIERIA EN RECURSOS NATURALES": ["37/Ingenieria_en_Recursos_Naturales"], "INGENIERIA ESTADISTICA": ["38/Ingenieria_Estadistica"],
    "BACHILLERATO EN CIENCIAS": ["39/Bachillerato_en_Ciencias_Concepcion", "40/Bachillerato_en_Ciencias_Chillan"],
    "QUIMICA Y FARMACIA": ["45/Quimica_y_Farmacia"],
    "PEDAGOGIA EN EDUCACION ESPECIAL CON MENCION EN DIFICULTADES ESPECIFICAS DEL APRENDIZAJE":
        ["46/Pedagogia_en_Educacion_Especial_con_mencion_en_Dificultades_Especificas_del_Aprendizaje"],
    "DERECHO": ["49/Derecho"], "INGENIERIA ELECTRICA": ["50/Ingenieria_Electrica"],
    "INGENIERIA MECANICA": ["51/Ingenieria_Mecanica"], "INGENIERIA ELECTRONICA": ["52/Ingenieria_Electronica"],
}
CUPO = re.compile(r"(asignatura |curso |taller )?(electiv|optativ)|formaci[oó]n integral(?! prof)", re.I)
# Left out: Medicina, whose table mixes the internships of the semesters XIII and XIV with those of XI and XII.
ERRATAS = {"Comunicacionall": "Comunicacional", "InglésComunicacional": "Inglés Comunicacional", "Amércia": "América",
           "Atividad": "Actividad", "Educació ": "Educación ", "Curiculum": "Currículum", "Ecometría": "Econometría",
           "Profesional ll": "Profesional II"}


def _texto(marcado: str) -> str:
    texto = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", marcado)).split())
    texto = re.sub(r" ?\((FIP|FIOI|PFC|\*+)\)$", "", texto).strip(" .*")
    texto = re.sub(r"^Formación integral Prof\. \((.+)\)$", r"\1", re.sub(r"([IV]):(?=\w)", r"\1: ", texto))
    for mal, bien in ERRATAS.items():
        texto = texto.replace(mal, bien)
    return texto


def malla(pagina: str) -> list[tuple[int, str]]:
    """The page's subjects as (semester, name). Raises if its semesters are not whole or not under their years."""
    i = pagina.find('class="scrollh sumalla"')
    if i < 0:
        raise ValueError("sin tabla")
    tabla = pagina[i:pagina.find("</div>", i)]
    anios = [int(n) for n in re.findall(r'<th class="an">\s*Año\s+(\d+)', tabla)]
    if not anios or anios != list(range(1, len(anios) + 1)):
        raise ValueError(f"años {anios}")
    filas, vistos = [], []
    for romano, romano2, contenido in re.findall(r"<th[^>]*>\s*(?:([IVX]+)\s+SEMESTRE|SEMESTRE\s+([IVX]+))\s*</th>(.*?)</table>", tabla, re.S | re.I):
        n = ROMANOS.get((romano or romano2).upper(), 0)
        nombres = [t for li in re.split(r"<li[^>]*>", contenido)[1:] if (t := _texto(li))]
        if not nombres:
            raise ValueError(f"semestre {n} vacío")
        vistos.append(n)
        filas += [(n, t) for t in nombres if not CUPO.match(t)]
    if sorted(vistos) != list(range(1, len(vistos) + 1)) or (len(vistos) + 1) // 2 != len(anios):
        raise ValueError(f"semestres {vistos} en {len(anios)} años")
    return sorted(filas, key=lambda f: f[0])


def _leer(paginas: list[str]) -> tuple[str, list[tuple[int, str]], str]:
    url, leidas = f"{SITIO}/{paginas[0]}/", []
    for pagina in paginas:
        documento = _bajar(f"{SITIO}/{pagina}/")
        if documento is None:
            return url, [], "sin respuesta"
        try:
            leidas.append(malla(documento.read_text(errors="ignore")))
        except ValueError as e:
            return url, [], f"{pagina}: {e}"
    comunes = [f for f in leidas[0] if all(f in otra for otra in leidas[1:])]
    distintas = max(len(otra) for otra in leidas) - len(comunes)
    if distintas > 3:
        return url, [], f"las sedes difieren en {distintas} materias"
    return url, comunes, f"({distintas} distintas entre sedes)" if distintas else ""


def escribir(destino: Path) -> None:
    filas = []
    with ThreadPoolExecutor(4) as ex:
        for programa, (url, materias, error) in zip(CARRERAS, ex.map(_leer, CARRERAS.values())):
            print(f"{programa[:50]:50} {max((n for n, _ in materias), default=0):2} sem {len(materias):3} mat {error}")
            filas += [["CHL", CODIGO, programa, "pregrado" if programa.startswith("BACHILLERATO") else "grado", (n + 1) // 2,
                       f"semestre {n}", nombre, url] for n, nombre in materias]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
