"""Plans that three universities of Peru publish in their transparency portals, and the common part of three careers of UPC.

- Nacional de Cajamarca (transparencia.unc.edu.pe): one JSON per career and plan, each course with its cycle and
  whether it is compulsory; the latest plan with ten cycles or more is taken. It cuts names at 50 letters: `CORTADOS` says what each one is,
  and those are loaded only once the user accepts them.
- Nacional de San Martín (transparencia.unsm.edu.pe): a page per plan with a table per cycle. Only plans from 2019 on, with every cycle.
- Marcelino Champagnat (transparencia.umch.edu.pe): one-page PDFs in three columns of "SEMESTRE n" boxes with bulleted courses.
- UPC (pregrado.upc.edu.pe): Psicología, Traducción and Educación, whose menciones share the cycles of the career's page.

Not loaded: electives, internships, thesis work, sport and outreach activities.

    python -m rumbo_scraper.paises.mallas_transparencia_peru SALIDA.tsv [unc|unsm|umch|upc ...]
"""
from __future__ import annotations

import csv
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote_plus

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON
from rumbo_scraper.verificacion import plano

FUERA = re.compile(r"^(externado|internado|rotaciones|cti\b|especialidad (\d|i)|curso de especialidad|electiv|practicas? (pre)? ?-?prof|practica pre|"
                   r"actividad(es)? (de proyeccion|artistic|fisic|deportiv|cultural|recreativ|complement)|proyeccion social|proyecto de responsabilidad|"
                   r"(elaboracion|proyecto|desarrollo|seminario|taller|informe|sustentacion)( final)?( de)?( la)? tesis|tesis\b|trabajo de investigacion|trabajo de grado)"
                   r"|\belectiv|\(e\)$|^practicas? [ivx]+$|\btesis$|\bde tesis\b")

UNC = "http://transparencia.unc.edu.pe/Academico/AcademicoPlanEstudios_Detalle?codigo={}&plan={}"
# Programme of the registry -> code(s) of the portal: with several campuses, what their plans share.
CAJAMARCA = {
    "Administración": "84", "Agronomía": "04", "Biología y Biotecnología": "47", "Contabilidad": "08 95", "Derecho": "13", "Economía": "09",
    "Educación-Especialidad Ciencias Naturales, Química y Biología": "93", "Educación-Especialidad Educación Primaria": "94",
    "Educación-Especialidad Inglés-Español": "63", "Educación-Especialidad Lenguaje y Literatura": "40",
    "Educación-Especialidad Matemática y Física": "64", "Enfermería": "01 27 28", "Ingeniería Ambiental": "81", "Ingeniería Civil": "10 87",
    "Ingeniería de Minas": "82", "Ingeniería de Sistemas": "11", "Ingeniería en Agronegocios": "85", "Ingeniería en Industrias Alimentarias": "26 86",
    "Ingeniería Forestal": "07 29", "Ingeniería Geológica": "25", "Ingeniería Hidráulica": "99", "Ingeniería Sanitaria": "48",
    "Ingeniería Zootecnista": "06", "Medicina Humana": "03", "Medicina Veterinaria": "05", "Obstetricia": "02", "Sociología": "12",
    "Turismo y Hotelería": "98",
}
PLAN_UNC = {"05": "2024 - v.01.1", "27": "2019 - v.01.1 - CON TRABAJO DE INVESTIGACIÓN"}
CORTADOS = {c.split("|")[0]: c.replace("|", "") for c in """
ALCANTARILLADO SANITARIO Y TRATAMIENTO EN AGUAS RE|SIDUALES
CUIDADO ENFERMERO EN LA SALUD DE LA MUJER Y NEONAT|O
CUIDADO ENFERMERO EN LA SALUD DEL ESCOLAR Y ADOLES|CENTE
DEONTOLOGIA CONTABLE Y RESPONSABILIDAD SOCIAL EMPR|ESARIAL
DERECHO INTERNACIONAL PRIVADO Y COMERCIAL INTERNAC|IONAL
DERECHO PROCESAL PENAL III:PROCESOS PENALES ESPECI|ALES
DESAR. DE HABILID. DIREC. Y GERENC. EN LOS AGRONEG|OCIOS
ESTRATEGIAS PARA EL DESARR. SOCIO EMOCIONAL EN EDU|CACION
FUNDAM. DE AGROECOSISTEMAS PRODUCTIVOS Y BIOCOMERC|IO
FUNDAM. PARA LA COMERC. PRODUCTI. AGROPEC. Y FORES|TAL
FUNDAMENTOS DE LA ECONOMIA APLICADA A LOS AGRONEGO|CIOS
GERENCIA ESTRATEGICA EN EMPR. DE SERVIC. TURISTICO|S
GESTION DE RECURSOS TURISTICOS Y POLITICAS CULTURA|LES
INTRODUCCIÓN A LAS CIENCIAS BIOLOGICAS Y BIOTECNOL|OGICAS
MECAN. ALTERN. DE RES. CONFLICTOS Y ARBITRAJE INTE|RNACIONAL
MECANIZACION Y MAQUINARIA EN LA PRODUCCION PECUARI|A
METODOLOGIA DE LA INV. CIENTIFICA EN LA PROD. PECU|ARIA
PLANIFICACION ESTRATEGICA PARA EL DESARROLLO GANAD|ERO
PROC. Y AN. DE DATOS PARA LA T. DE DEC. EN AGRONEG|OCIOS
PROYECT. DE BIOINVESTIGAC. APLICADA E INOV. BIOTEC|NOLOGICA
SEMINARIO EN TECNOLOGIAS AGROINDUSTRIALES INTERNAC|IONALES
T. MET. INV. II: TRAB. INV. CIENC. CLINIC. Y QUIRU|RGICAS
""".strip().splitlines()} | {"EVALUACIÓN DEL EMPRENDIMINETO": "EVALUACIÓN DEL EMPRENDIMIENTO", "E-COMERCE": "E-Commerce"}

UNSM = "https://transparencia.unsm.edu.pe/facultades/plan-estudio/detalle/"
SAN_MARTIN = {
    "Agronomía": "3fe8ec0f-94eb-443f-2758-08dd5d7534a1", "Contabilidad": "fbedf5ea-d9d8-4d25-858d-08df17e9b924",
    "Derecho": "08dc3c6b-c4a3-43ae-8e01-832cbf9f01c8", "Educación Inicial": "e0605ccb-dfa6-4b2e-7314-08de641d4f20",
    "Educación Primaria": "787b1083-9264-4cf2-7278-08de65a8985c", "Educación Secundaria": "890162f6-2149-45b7-3ca8-08de65165493",
    "Enfermería": "eafb5cf6-5e1a-49f9-4326-08df603a6666", "Idiomas": "8e1199ba-ffef-4132-7ba1-08de6f12c799",
    "Ingeniería Agroindustrial": "f8be8ae0-d093-401c-8c21-08de5dc735a0", "Ingeniería de Sistemas e Informática": "556f0b51-e8b4-732a-b486-35536b5a47f6",
    "Medicina Humana": "08db6c38-783c-4ac1-8288-2b2675fd88c8", "Psicología": "40320176-54d2-4118-a1bf-08de60210af6",
}  # Obstetricia's 2021 plan has 12 cycles and the registry gives it 5 years

UMCH = "https://transparencia.umch.edu.pe/wp-content/uploads/2026/12/Malla_{}.pdf"
SEC = "Educación Secundaria, Especialidad "
CHAMPAGNAT = {
    "Educación Inicial": "Educacion_Inicial_2025", "Educación Primaria": "Educacion_Primaria_2025", SEC + "Lengua y Literatura": "Lengua_y_Literatura_2025",
    SEC + "Ciencias Histórico Sociales": "Ciencias_Historico_Sociales_2025", SEC + "Ciencias Religiosas": "Ciencias_Religiosas_2025",
    SEC + "Física y Matemática": "Fisica_y_Matematica_2025", SEC + "Biología y Química": "Biologia_y_Quimica_2025",
    "Administración": "Administracion_Presencial_2022", "Contabilidad": "Contabilidad_Presencial_2022", "Psicología": "Psicologia_CPT_2023",
}

UPC = "https://pregrado.upc.edu.pe/facultad-de-"
CIENCIAS_APLICADAS = {"Psicología": "psicologia/psicologia/", "Traducción e Interpretación Profesional": "ciencias-humanas/traduccion-e-interpretacion-profesional/",
                      "Educación y Gestión del Aprendizaje": "educacion/educacion-y-gestion-del-aprendizaje/"}
SIGLAS = re.compile(r"(?i)\b(tics?|niifs?|nics?|mypes?|pymes?|ccaa|secigra|stem|sig|fff+|bim|cad|ii|iii|iv|vi|vii|viii)\b")
TILDES = {plano(b): b for b in ("hidroeléctricas geomecánica subterráneo monogástricos cristalografía cárnicas místico pérdidas Perú psiquiátrico sintética "
                                "términos típicas típicos tubérculos Inglaterra Gesell").split()} | {
    "estados unidos": "Estados Unidos", "cristolografia": "cristalografía", "adolecente": "adolescente"}
ROMANOS = {r: n for n, r in enumerate("I II III IV V VI VII VIII IX X XI XII XIII XIV".split(), 1)}


def limpio(nombre: str) -> str:
    """"BOTANICA AGRICOLA" as the rest of the catalogue writes it; a name already in small letters only loses its capital articles."""
    nombre = re.sub(r":.*\(\d\).*|\((N|G)\)", "", nombre)  # "CIRUGÍA II: NEUROCIRUGÍA (3), UROLOGÍA (3)": the rotations of one course
    nombre = " ".join(re.sub(r"\s*\((?=\S)", " (", re.sub(r"\s*([:,])\s*", r"\1 ", nombre)).split()).strip(" .")
    if sum(c.isupper() for c in nombre) > sum(c.islower() for c in nombre):
        nombre = con_acentos(nombre.upper())
        nombre = SIGLAS.sub(lambda m: m[0].upper(), nombre)
        for mal, bien in TILDES.items():
            nombre = re.sub(rf"(?i)\b{mal}\b", lambda m: bien[0].upper() + bien[1:] if m[0][0].isupper() else bien, nombre)
    return re.sub(r"(?<= )(De|Del|La|Las|El|Los|En|Y|E|A|Para|Con)(?= )", lambda m: m[0].lower(), nombre)


def es_materia(nombre: str) -> bool:
    p = plano(nombre) + (" (e)" if nombre.lower().endswith("(e)") else "")
    return len(p) > 2 and not FUERA.search(p) and not NO_SON.search(p)


def de_cajamarca(codigos: str) -> tuple[str, list[tuple[int, str]]]:
    grillas = []
    for c in codigos.split():
        url = UNC.format(c, quote_plus(PLAN_UNC.get(c, "2019 - v.01.1")))
        datos = json.loads(planes.descargar(url).read_text("utf-8"))
        grillas.append((url, [(x["Ciclo"], x["Curso"].strip()) for x in datos["Listado"] if x["Condicion"] == "Obligatorio"]))
    comunes = set.intersection(*({plano(n)[:45] for _, n in g} for _, g in grillas))
    return grillas[0][0], [(c, n) for c, n in sorted(grillas[0][1], key=lambda f: f[0]) if plano(n)[:45] in comunes]


def de_san_martin(plan: str) -> tuple[str, list[tuple[int, str]]]:
    pagina = planes.descargar(UNSM + plan).read_text("utf-8")
    filas = [(int(m[1]), html.unescape(n)) for m in re.finditer(r"<h5>\s*Ciclo (\d+)\s*</h5>(.*?)(?=<h5>|$)", pagina, re.S)
             for n in re.findall(r'<td class="width-xlg">(.*?)</td>', m[2], re.S)]
    return UNSM + plan, filas


def de_champagnat(archivo: str) -> tuple[str, list[tuple[int, str]]]:
    url = UMCH.format(archivo)
    filas: list[tuple[int, str]] = []
    with pdfplumber.open(planes.descargar(url)) as pdf:
        palabras = pdf.pages[0].extract_words(keep_blank_chars=False, use_text_flow=False)
    titulos = [(p["x0"], p["top"], ROMANOS[s["text"]]) for p in palabras if p["text"] == "SEMESTRE"
               for s in palabras if s["text"] in ROMANOS and -14 < s["top"] - p["top"] < 6 and 30 < s["x0"] - p["x0"] < 90]
    columnas = sorted({round(x) for x, _, _ in titulos})
    columnas = [x for i, x in enumerate(columnas) if i == 0 or x - columnas[i - 1] > 40]
    for x, y, ciclo in titulos:
        derecha = min((c for c in columnas if c > x + 40), default=10_000) - 6
        abajo = min((t for cx, t, _ in titulos if abs(cx - x) < 40 and t > y), default=10_000) - 15  # the numeral stands above the word
        caja = [p for p in palabras if x - 12 <= p["x0"] < derecha and y + 6 < p["top"] < abajo]
        renglones: dict[int, list[dict]] = {}
        for p in sorted(caja, key=lambda p: p["top"]):
            clave = next((k for k in renglones if abs(k - p["top"]) < 4), p["top"])
            renglones.setdefault(clave, []).append(p)
        actual: str | None = None
        for _, r in sorted(renglones.items()):
            texto = " ".join(p["text"] for p in sorted(r, key=lambda p: p["x0"]))
            if texto.startswith("•"):
                if actual:
                    filas.append((ciclo, actual))
                actual = texto[1:].strip()
            elif re.match(r"(Opciones|Electivo|-|–)", texto):  # what follows are the options of an elective
                if actual:
                    filas.append((ciclo, actual))
                actual = None
            elif actual:
                actual += " " + texto
        if actual:
            filas.append((ciclo, actual))
    return url, sorted(filas, key=lambda f: f[0])


def de_upc(ruta: str) -> tuple[str, list[tuple[int, str]]]:
    pagina = re.sub(r"<!--.*?-->", "", planes.descargar(UPC + ruta).read_text("utf-8", errors="ignore"), flags=re.S)
    filas = [(int(m[1]) + 1, " ".join(html.unescape(re.sub("<[^>]+>", " ", n)).split()))
             for m in re.finditer(r'<div[^>]+tab-pane[^>]+id="tab-(\d+)"[^>]*>(.*?)(?=<div[^>]+tab-pane|</section|<script)', pagina, re.S)
             for n in re.findall(r"<li[^>]*>(.*?)</li>", m[2], re.S)]
    return UPC + ruta, filas


FUENTES = {"unc": ("Universidad Nacional de Cajamarca", CAJAMARCA, de_cajamarca), "unsm": ("Universidad Nacional de San Martín", SAN_MARTIN, de_san_martin),
           "umch": ("Universidad Marcelino Champagnat", CHAMPAGNAT, de_champagnat), "upc": ("Universidad Peruana de Ciencias Aplicadas", CIENCIAS_APLICADAS, de_upc)}
CODIGOS = {"unc": "16", "unsm": "34", "umch": "49", "upc": "54"}


def materias(filas: list[tuple[int, str]]) -> list[tuple[int, str]]:
    salida, vistas = [], set()
    for ciclo, nombre in filas:
        nombre = limpio(CORTADOS.get(nombre, nombre))
        if es_materia(nombre) and plano(nombre) not in vistas:
            vistas.add(plano(nombre))
            salida.append((ciclo, nombre))
    return salida


def main(destino: str, cuales: list[str]) -> None:
    with Path(destino).open("w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for clave in cuales or list(FUENTES):
            _, carreras, leer = FUENTES[clave]
            for programa, documento in carreras.items():
                url, filas = leer(documento)
                propias = materias(filas)
                ciclos = {c for c, _ in filas}
                print(f"{clave} {programa}: {len(propias)} materias, ciclos 1-{max(ciclos, default=0)}", file=sys.stderr)
                if len(ciclos) < 10 or ciclos != set(range(1, max(ciclos) + 1)):
                    print("  no se carga: faltan ciclos", sorted(ciclos), file=sys.stderr)
                    continue
                w.writerows(["PER", CODIGOS[clave], programa, "grado", (c + 1) // 2, f"ciclo {c}", n, url] for c, n in propias)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
