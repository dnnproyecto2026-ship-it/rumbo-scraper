"""Plans of studies of the online careers of the Universidad Autónoma de Chile (Chile, 31), December 2026.

Each career's page at admision.uautonoma.cl/carreras/<carrera>/ links its malla PDF (content/uploads/...). Two kinds:

* The November 2026 posters (``*_Malla_REGULAR_V.Nov26.pdf``, ``*_ADVANCE_V.Nov26.pdf``): one page with a box per subject and a
  column per trimester. The PDF carries hidden layers with other careers' mallas under the visible one, so only the untagged
  (visible) characters and boxes are read; trimester columns come from the big trimester numbers.
* Older grids drawn as an image (Informática and Industrial online) and two small PDFs (Plan Común, Pedagogía en Matemática):
  copied by hand, as the grid prints them, with "(Ev Ciclo)", "**" and "6 SEMANAS" taken off the names.

    python -I -m rumbo_scraper.paises.mallas_uautonoma_online SALIDA.tsv

Not loaded: Ciencias Políticas y Relaciones Internacionales (12 trimesters against the registry's 5 years) and Licenciatura en
Trabajo Social (the Advance malla has 3 trimesters against 3.33 years). Electives are kept as the malla names them; one name
repeated in later trimesters stays only in the first.
"""
from __future__ import annotations

import collections
import csv
import math
import re
import sys

from rumbo_scraper.paises.planes import COLUMNAS, descargar

BASE = "https://admision.uautonoma.cl/content/uploads/"

# (programa as the registry names it, malla, number of trimesters it must show)
CARTELES = (
    ("INGENIERIA EN DATA SCIENCE", "2026/11/Ing.-en-Data-Science_Malla_REGULAR_V.Nov26.pdf", 12),
    # The registry's career is the plan for technicians (3.33 years): the Advance malla, of 10 trimesters.
    ("INGENIERIA EN CIBERSEGURIDAD", "2026/11/Ing.-en-Ciberseguridad_Malla_ADVANCE_V.Nov26.pdf", 10),
    ("LICENCIATURA EN ARTES Y LETRAS", "2026/11/Lic.-en-Artes-y-Letras_Malla_REGULAR_V.Nov26.pdf", 12),
    ("LICENCIATURA EN FILOSOFIA", "2026/11/Lic.-en-Filosofia_Malla_REGULAR_V.Nov26.pdf", 12),
    ("LICENCIATURA EN HISTORIA", "2026/11/Lic.-en-Historia_Malla_REGULAR_V.Nov26.pdf", 12),
)

# By trimester; written as the grid prints them, accents restored (the verifier ignores them).
A_MANO: dict[tuple[str, str], list[str]] = {
    ("INGENIERIA EN INFORMATICA", "2025/10/Malla-Ingenieria-en-Informatica-Online.pdf"): [
        "Álgebra | Probabilidad y Estadística | Fundamentos de Gestión | Electivo de Comunicación",
        "Cálculo | Inferencia Estadísticas | Fundamentos de Bases de Datos",  # the grid: "Fundamenos"
        "Programación | Bases de Hardware y Softwares | Finanzas | Inglés I",  # the grid: "Hadware"
        "Programación Orientada a Objetos | Bases de Datos Relacionales | Sistemas Operativos | Inglés II",
        "Metodologías Lean Diseño Sistemas | Bases de Datos No Estructuradas | Testeo Softwares | Inglés III",
        "Programación Front End | Ingeniería de Softwares | Electivo Innovación y Emprendimiento | Inglés IV",
        "Programación Back End | Arquitectura y Redes de Datos | Diseño de Sistemas | Electivo de Ética",
        "Minería de Datos | Servicios Cloud | Inteligencia Artificial | Gestión de Calidad Proyectos TI",
        "Big Data | Machine Learning | Ciberseguridad | Iot y Desarrollo Aplicaciones",
        "Bootcamp TI - Desarrollador Full Stack (Minor) | Proyecto Título",
        "Práctica Profesional"],
    ("INGENIERIA INDUSTRIAL", "2025/10/Malla-Ingenieria-Industrial-Online.pdf"): [
        "Cálculo I | Química y Medio Ambiente | Industria y Desarrollo Sostenible | Electivo de Comunicación",
        "Cálculo II | Física Mecánica | Probabilidad y Estadística",
        "Mecánica y Fluidos | Ciencia y Resistencia de Materiales | Inferencia Estadística | Estructura de Bases de Datos",
        "Termodinámica | Electricidad y Electromagnetismo | Elasticidad de Materiales | Programación",
        "Electrónica y Electrotecnia | Data Analytics | Teoría de Máquinas | Sistemas de Fabricación y Producción",
        "Máquinas Eléctricas | Máquinas Térmicas | Máquinas Hidráulicas | Estructuras",
        "Tecnología de los Materiales | Tecnología Eléctrica | Tecnología Automática | Inglés I",
        "Tecnología de la Construcción | Tecnología Energética | Economía | Inglés II",
        "Investigaciones Operativas | Contabilidad | Finanzas | Inglés III",
        "Gestión de Operaciones | Optimización Procesos Industriales | Internet Industrial de las Cosas (IoT) | Inglés IV",
        "Proyecto de Título | Electivo de Responsabilidad Social",
        "Práctica Profesional | Electivo de Ética"],
    ("PEDAGOGIA EN EDUCACION MEDIA EN MATEMATICAS", "2025/11/Malla-Pedagogia-en-Educacion-Media-en-Matematica.pdf"): [
        "Fundamentos de la Educación | Fundamentos del Curriculum y la Evaluación | Pedagogía en Contexto y Simulación | "
        "Profundización Disciplinar de la Especialidad | Inglés I",
        "Aprendizaje y Ciclo Vital | Política Educativa y Ejercicio Profesional Docente | Taller de Integración en Contexto | "
        "Currículum y Planificación de la Especialidad | Inglés II",
        "Neuroeducación en el Aula | Integración de Saberes Docentes I | Gestión de Prácticas para la enseñanza y aprendizaje | "
        "Didáctica y Evaluación de la Especialidad | Taller de Competencias Digitales | Inglés III",
        "Diseño de Aprendizajes en Contextos de Transformación Digital | Gestión de Prácticas Integradas | "
        "Didáctica y Evaluación de la Especialidad en Entornos Virtuales | Inglés IV",
        "Metodología Para la Indagación en Prácticas Pedagógicas | Aprendizaje Para la Diversidad | Taller de Sostenibilidad",
        "Trabajo de Título | Integración de Saberes Docentes II | Innovación Educativa"],
}
# Spans trimesters 5 and 6 of Pedagogía en Matemática.
PMAT_PRACTICA = "Práctica Profesional"

PLAN_COMUN = ("2026/12/Malla_Ingenieria_Civil_Plan_Comun-2027.pdf", [
    "Principio de Matemática | Álgebra | Programación | Taller Ideación y Resolución Efectiva de Problemas | "
    "Taller de Competencias Digitales | Inglés I",
    "Cálculo Diferencial e Integral en una Variable | Álgebra Lineal | Programación Avanzada | Ciencia de Datos para la Ingeniería | "
    "Taller de Habilidades Comunicativas | Inglés II"])


def cajas(ruta) -> tuple[list[tuple[int, str]], int]:
    """(trimester, name) of each visible box of a poster, and how many trimester columns it shows."""
    import pdfplumber

    pagina = pdfplumber.open(ruta).pages[0]
    visible = pagina.filter(lambda o: o.get("tag") is None)  # the hidden layers come as marked content (OC, Layer)
    rects = []
    for r in sorted((r for r in visible.rects if 140 < r["width"] < 320 and 70 < r["height"] < 220),
                    key=lambda r: (round(r["top"]), round(r["x0"]))):
        if not any(abs(r["x0"] - u["x0"]) < 8 and abs(r["top"] - u["top"]) < 8 for u in rects):
            rects.append(r)
    palabras = visible.extract_words(extra_attrs=["size"])
    columnas = [w for w in palabras if re.fullmatch(r"\d{1,2}", w["text"]) and w["size"] > 40]
    salida = []
    for r in rects:
        dentro = [w for w in palabras if w["x0"] >= r["x0"] - 2 and w["x1"] <= r["x1"] + 2
                  and w["top"] >= r["top"] - 2 and w["bottom"] <= r["bottom"] + 2]
        if not dentro:
            continue
        lineas = collections.defaultdict(list)
        for w in dentro:
            lineas[round(w["top"] / 6)].append(w)
        texto = " ".join(" ".join(x["text"] for x in sorted(l, key=lambda x: x["x0"])) for _, l in sorted(lineas.items()))
        centro = (r["x0"] + r["x1"]) / 2
        columna = min(columnas, key=lambda h: abs((h["x0"] + h["x1"]) / 2 - centro))
        salida.append((int(columna["text"]), round(r["top"]), texto))
    return [(t, n) for t, _, n in sorted(salida)], len(columnas)


def limpia(nombre: str) -> str:
    nombre = re.sub(r"\s*6 SEMANAS$", "", nombre)
    nombre = re.sub(r"\s*\(Ev ?Ciclo\)", "", nombre, flags=re.I)
    return re.sub(r"\s+", " ", nombre.replace("**", "")).strip()


def filas() -> list[dict]:
    salida = []

    def fila(programa, nivel, anio, periodo, nombre, url):
        salida.append(dict(pais="CHL", codigo_institucion="31", programa=programa, nivel=nivel, anio=str(anio), periodo=periodo,
                           nombre_materia=nombre, fuente_url=url))

    for programa, archivo, trimestres in CARTELES:
        leidas, columnas = cajas(descargar(BASE + archivo))
        if columnas != trimestres:
            raise SystemExit(f"{programa}: {columnas} trimestres en la malla, se esperaban {trimestres}")
        vistas = set()
        for trimestre, nombre in leidas:
            nombre = limpia(nombre)
            if nombre not in vistas:
                vistas.add(nombre)
                fila(programa, "grado", math.ceil(trimestre / 3), f"trimestre {trimestre}", nombre, BASE + archivo)
    for (programa, archivo), trimestres in A_MANO.items():
        vistas = set()
        for trimestre, renglon in enumerate(trimestres, 1):
            for nombre in (n.strip() for n in renglon.split("|")):
                if nombre not in vistas:
                    vistas.add(nombre)
                    fila(programa, "grado", math.ceil(trimestre / 3), f"trimestre {trimestre}", nombre, BASE + archivo)
        if programa.startswith("PEDAGOGIA EN EDUCACION MEDIA"):
            fila(programa, "grado", 2, "trimestres 5 y 6", PMAT_PRACTICA, BASE + archivo)
    archivo, semestres = PLAN_COMUN
    for semestre, renglon in enumerate(semestres, 1):
        for nombre in (n.strip() for n in renglon.split("|")):
            fila("INGENIERIA CIVIL PLAN COMUN", "pregrado", 1, f"semestre {semestre}", nombre, BASE + archivo)
    return salida


def main(argv: list[str]) -> None:
    datos = filas()
    with open(argv[0], "w", encoding="utf-8", newline="") as fh:
        escritor = csv.DictWriter(fh, COLUMNAS, delimiter="\t", lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(datos)
    print(f"{len(datos)} materias, {len({d['programa'] for d in datos})} programas")


if __name__ == "__main__":
    main(sys.argv[1:])
