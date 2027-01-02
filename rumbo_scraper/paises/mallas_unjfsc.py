"""Planes de la Universidad Nacional José Faustino Sánchez Carrión (Perú): una página por escuela, con una tabla por plan.

De cada escuela se toma el plan de número más alto, sin electivos ni
complementarios ("(E)", "(C)", "(CE)"). Quedan afuera Derecho (12 ciclos
contra 5 años en el registro) e Ingeniería Civil (la tabla llega al ciclo VIII). Una
dirección que no existe lleva a la página de Bromatología: por eso se exige que la
página se nombre a sí misma con la dirección pedida. Las cuatro especialidades de
Secundaria muestran la misma tabla, la de Matemática: sólo vale para ésa.

    python -m rumbo_scraper.paises.mallas_unjfsc SALIDA.tsv
"""
from __future__ import annotations

import csv
import html
import re
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import ROMANOS, materias

CODIGO = "28"
PAGINA = "https://unjfsc.edu.pe/facultades/{}/plan-estudios/"
AGRARIA, INDUSTRIAL = "agraria-alimentaria-ambiental/", "industrial-sistemas-informatica/"
SECUNDARIA = "educacion-fac/secundaria/"
CARRERAS = {
    "Administración": "ciencias-empresariales/administracion", "Biología con mención en Biotecnología": "ciencias-fac/biologia",
    "Bromatología y Nutrición": "bromatologia-nutricion/bromatologia", "Ciencias Contables y Financieras": "ciencias-economicas/contable",
    "Ciencias de la Comunicación": "ciencias-sociales/comunicacion", "Economía y Finanzas": "ciencias-economicas/economia",
    "Educación Física y Deportes": "educacion-fac/fisica", "Educación Inicial y Arte": "educacion-fac/inicial",
    "Educación Primaria y Problemas de Aprendizaje": "educacion-fac/primaria", "Enfermería": "medicina-humana/enfermeria",
    "Estadística e Informática": "ciencias-fac/estadistica", "Física": "ciencias-fac/fisica", "Gestión en Turismo y Hotelería": "ciencias-empresariales/hoteleria",
    "Ingeniería Acuícola": "ingenieria-pesquera/acuicola", "Ingeniería Agronómica": AGRARIA + "agronomica", "Ingeniería Ambiental": AGRARIA + "ambiental",
    "Ingeniería Electrónica": INDUSTRIAL + "electronica", "Ingeniería en Industrias Alimentarias": AGRARIA + "alimentarias",
    "Ingeniería Industrial": INDUSTRIAL + "industrial", "Ingeniería Informática": INDUSTRIAL + "informatica",
    "Ingeniería Metalúrgica": "quimica-metalurgica/metalurgica", "Ingeniería Pesquera": "ingenieria-pesquera/pesquera",
    "Ingeniería Química": "quimica-metalurgica/quimica", "Ingeniería Zootécnica": AGRARIA + "zootecnica", "Ingeniería de Sistemas": INDUSTRIAL + "sistemas",
    "Educación Secundaria especialidad en Matemática, Física e Informática": SECUNDARIA + "matematica-fisica-informatica",
    "Educación Tecnológica especialidad en Construcciones Metálicas": "educacion-fac/tecnologica/metalicas",
    "Educación Tecnológica especialidad en Electrónica": "educacion-fac/tecnologica/electronica",
    "Matemática Aplicada": "ciencias-fac/matematica", "Medicina Humana": "medicina-humana/medicina",
    "Negocios Internacionales": "ciencias-empresariales/negocios", "Sociología": "ciencias-sociales/sociologia", "Trabajo Social": "ciencias-sociales/social",
}

SIGLAS = re.compile(r"(?i)\bn?tac\b|\bntacs\b|\bntc\b|(?<= de )ti$")
OPCIONAL = re.compile(r"(?i)\((e|c|ce|complementario[^)]*|electivo)\)( o)?\s*$|^servicio del graduando")


def texto(trozo: str) -> str:
    trozo = re.sub(r"<(script|style)\b.*?</\1>", " ", trozo, flags=re.S)
    return " ".join(html.unescape(re.sub("<[^>]+>", " ", trozo)).split())


def leer(pagina: str) -> tuple[int, list[tuple[int, str]]]:
    """Number and courses of the latest plan: the heading "PLAN ... N° 07" stands right before its table."""
    mejor: tuple[int, list[tuple[int, str]]] = (0, [])
    for tabla in re.finditer(r"<table.*?</table>", pagina, re.S):
        titulos = re.findall(r"PLAN (?:DE ESTUDIOS? |CURRICULAR )?(?:POR COMPETENCIAS )?(?:N ?[°ºª] ?)?(\d{1,2})\b", texto(pagina[max(0, tabla.start() - 1500):tabla.start()]))
        filas = []
        for renglon in re.findall(r"<tr.*?</tr>", tabla[0], re.S):
            celdas = [texto(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", renglon, re.S)]
            if len(celdas) > 3 and celdas[0] in ROMANOS and celdas[2] and not OPCIONAL.search(celdas[2]):
                filas.append((ROMANOS[celdas[0]], celdas[2].rstrip(" *")))
        if titulos and int(titulos[-1]) > mejor[0]:
            mejor = int(titulos[-1]), sorted(filas, key=lambda f: f[0])
    return mejor


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        vistos: dict[tuple, str] = {}
        for programa, ruta in CARRERAS.items():
            url = PAGINA.format(ruta)
            pagina = planes.descargar(url).read_text("utf-8", errors="ignore")
            if f'rel="canonical" href="{url}"' not in pagina:
                print(f"{programa}: la dirección lleva a otra página, no se carga", file=sys.stderr)
                continue
            plan, filas = leer(pagina)
            if {c for c, _ in filas} != set(range(1, 15 if programa == "Medicina Humana" else 11)):
                print(f"{programa}: plan {plan} con ciclos {sorted({c for c, _ in filas})}, no se carga", file=sys.stderr)
                continue
            quedan = materias(filas)
            if (gemela := vistos.setdefault(tuple(quedan), programa)) != programa:
                raise SystemExit(f"{programa} trae el mismo plan que {gemela}: una de las dos páginas está mal")
            w.writerows(["PER", CODIGO, programa, "grado", (c + 1) // 2, f"ciclo {c}", SIGLAS.sub(lambda m: m[0].upper().replace("S", "s"), n), url]
                        for c, n in quedan)
            print(f"{programa}: plan {plan}, {len(filas)} cursos, {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
