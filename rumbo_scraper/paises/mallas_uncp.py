"""Plans of the Universidad Nacional del Centro del Perú (SUNEDU 10): one ruled table per career in its faculty's brochure.

The table starts at cycle III; the first year is the general studies, in a file of its own with a plan for Sciences and another for
Letters. The site does not say which one each career follows, so only the six subjects both share are loaded.

    python -m rumbo_scraper.paises.mallas_uncp SALIDA.tsv
"""
from __future__ import annotations

import csv
import logging
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON
from rumbo_scraper.verificacion import plano

BASE = "https://files.uncp.edu.pe/La+Universidad/Pregrado/"
GENERALES = BASE + "Estudios+Generales/Plan-de-estudios-generales.pdf"
COMUNES = [(1, "Comprensión lectora y redacción"), (1, "Realidad nacional, globalización"), (1, "Filosofía y ética"), (1, "Propedeútica"),
           (2, "Ecología y medio ambiente"), (2, "Desarrollo de vida y cultura universitaria")]
ARCHIVOS = {
    "Administración de Empresas": "Administracion/Administracion-Malla-curricular.pdf",
    "Administración de Negocios": "Administracion+de+Negocios/Administracion-de-Negocios-Malla-curricular.pdf",
    "Agronomía": "Agronomia/Agronomia-Malla-curricular.pdf",
    "Agronomía Tropical": "Agronomia+Tropical/Agronomia-Tropical-Malla-curricular.pdf",
    "Antropología": "Antropologia/Antropologia-Malla-curricular.pdf",
    "Arquitectura": "Arquitectura/Arquitectura-Malla-curricular.pdf",
    "Ciencias Forestales y del Ambiente": "Forestales/Ciencias-Forestales-y-del-Ambiente-Malla-curricular.pdf",
    "Contabilidad": "Contabilidad/Contabilidad-Malla-curricular.pdf",
    "Economía": "Economia/Economia-Malla-curricular.pdf",
    "Educación Física y Psicomotricidad": "Educacion/Educacion-Fisica-y-Psicomotricidad-Malla-curricular.pdf",
    "Educación Inicial": "Educacion/Educacion-Inicial-Malla-curricular.pdf",
    "Educación Secundaria: Ciencias Matemáticas e Informática": "Educacion/Educacion-Ciencias-Matematicas-e-Informatica.pdf",
    "Educación Secundaria: Ciencias Naturales y Ambientales": "Educacion/Educacion-Ciencias-Naturales-y-Ambientales-Malla-curricular.pdf",
    "Educación Secundaria: Filosofía, Ciencias Sociales y Relaciones Humanas": "Educacion/Educacion-Filo-CS-y-RRHH-Malla-curricular.pdf",
    "Educación Secundaria: Lenguas, Literatura y Comunicación": "Educacion/Educacion-LenguaLiteratura-y-Comunicacion-Malla-curricular.pdf",
    "Enfermería": "Enfermeria/Enfermeria.pdf",
    "Ingeniería Agroindustrial": "Agroindustrial/Ingenieria-Agroindustrial-Malla-curricular.pdf",
    "Ingeniería Civil": "Ingenieria+Civil/Ing.-Civil-Malla-curricular.pdf",
    "Ingeniería de Minas": "Ingenieria+de+Minas/Ing.-Minas-Malla-curricular.pdf",
    "Ingeniería de Sistemas": "Ingenieria+de+Sistemas/Ing.-Sistemas-Malla-curricular.pdf",
    "Ingeniería en Industrias Alimentarias": "Industrias+Alimentarias/Ingenieria-en-Industrias-Almentarias-Malla-curricular.pdf",
    "Ingeniería en Industrias Alimentarias Tropical": "Industrias+Alimentarias+Tropical/Industrias-Alimentarias-Tropical-Malla-curricular.pdf",
    "Ingeniería Forestal Tropical": "Forestal+Tropical/Ingenieria-Forestal-Tropical-Malla-curricular.pdf",
    "Ingeniería Mecánica": "Ingenieria+Mecanica/Ing.-Mecanica-Malla-curricular.pdf",
    "Ingeniería Metalúrgica y de Materiales": "Ingenieria+Metalurgica/Ing.-Metalurgica-y-de-Materiales-Malla-curricular.pdf",
    "Ingeniería Química": "Ingenieria+Quimica/Ing.-Quimica-Malla-curricular.pdf",
    "Ingeniería Química Ambiental": "Ingenieria+Quimica/QUIMICA-AMBIENTAL.pdf",
    "Ingeniería Química Industrial": "Ingenieria+Quimica/ING+QUIMICA+INDUSTRIAL.pdf",
    "Medicina Humana": "Medicina+Humana/Medicina-Humana.pdf",
    "Sociología": "Sociologia/Sociologia-Malla-curricular.pdf",
    "Trabajo Social": "Trabajo+Social/Trabajo-Social-Malla-curricular.pdf",
    "Zootecnia": "Zootecnia/Zootecnia-Malla-curricular.pdf",
}
# Law prints its twelve semesters as a list, first year included; its either-or subjects are electives and are not loaded.
DERECHO = "https://files.uncp.edu.pe/La%20Universidad/Pregrado/Facultades/Derecho%20y%20Ciencias%20Pol%C3%ADticas/Malla%20Escuela%20Profesional%20de%20Derecho%20y%20C.%20P..pdf"
LISTA_DERECHO = """
Comprensión lectora y redacción; Realidad nacional y globalización; Filosofía y ética; Propedéutica; Relaciones interpersonales
Matemática básica; Cultura y sociedad; Ecología y medio ambiente; Economía y recursos naturales; Desarrollo de vida y cultura universitaria
Teoría del derecho I; Antropología del derecho; Comprensión de la diversidad de contextos sociales y culturales; Derecho romano; Razonamiento jurídico
Hermenéutica del derecho; Sociología del derecho; Derechos humanos y discapacidad; Interculturalidad; Teoría del derecho II
Derecho de los pueblos originarios; Teoría y gestión del conflicto; Estado y políticas públicas; Derecho civil I; Derecho penal I
Derechos reales; Derecho civil II; Derecho constitucional; Derecho penal II; Quechua
Metodología de la investigación; Derecho público y gestión administrativa; Derecho civil III; Teorías del caso y de la prueba; Derecho penal III
Derecho internacional público; Derecho de familia y sucesores; Teoría de contratos; Derecho de sucesiones; Derecho internacional privado
Derecho laboral; Derecho mercantil y comercial; Derecho procesal; Criminología; Peritaje cultural
Interpretación jurídica de los derechos humanos; Derecho notarial y registral; Peritaje forense; Jurisprudencia tributaria; Derecho administrativo
Seminario de investigación jurídica I; Derecho corporativo; Negociación, conciliación y arbitraje; Litigación oral; Derechos de propiedad
Seminario de investigación jurídica II; Deontología y responsabilidad social; Derecho concursal; Derecho de industrias extractivas; Delitos funcionariales"""
NO = re.compile(r"(?i)electiv|^pr[aá]cticas? |\btesis\b|^internado|extracurricular|^actividad(es)?( formativas?.*|:.*)?$|^t[eé]sis$|ciclo$|^act\w*dades obligatorias$|^SOIDUTSE ED NALP$|^trabajo de investigaci")
# A cell cut short by a line drawn across it; the brochure's text has the whole name.
RECORTADAS = {"Form": "Formulación y evaluación de proyectos de inversión"}
ROMANO = {r: n for n, r in enumerate("I II III IV V VI VII VIII IX X XI XII XIII XIV".split(), 1)}


def unir(texto: str) -> str:
    """The text of a cell: a word cut by the end of the line is joined."""
    junto = " ".join(re.sub(r"(\w)-\s*\n\s*(?=[a-záéíóúñ])", r"\1", texto).split()).strip(" *•-")
    return re.sub(r"\s*\((A, ?B,? Y C|el que haya elegido)\)$", "", junto)


def tablas(pagina) -> list:
    """The page's tables; when the first column is left out because its lines do not quite meet, they are read more loosely."""
    halladas = pagina.find_tables()
    primero = min((w for w in pagina.extract_words() if w["text"] == "CICLO"), key=lambda w: w["x0"], default=None)
    for t in halladas:
        if primero and t.bbox[1] <= primero["top"] <= t.bbox[3] and primero["x1"] < t.bbox[0]:
            for holgura in (8, 12, 16):
                sueltas = pagina.find_tables({"join_tolerance": holgura, "intersection_tolerance": holgura})
                if any(x.bbox[0] < primero["x0"] and sum("CICLO" in (c or "") for c in x.extract()[0]) >= 8 for x in sueltas):
                    return sueltas
    return halladas


def tabla(pagina) -> list[tuple[int, str]]:
    salida = []
    for t in tablas(pagina):
        filas = [[(c, unir(x or "")) for c, x in zip(f.cells, textos) if c] for f, textos in zip(t.rows, t.extract())]
        cabeza = next((f for f in filas if sum("CICLO" in x for _, x in f) >= 5), None)
        if not cabeza:
            continue
        columnas = [((c[0] + c[2]) / 2, ROMANO[m[1]]) for c, x in cabeza if (m := re.fullmatch(r"([IVX]+) CICLO", x))]
        if len(columnas) != sum("CICLO" in x for _, x in cabeza):
            return []
        for fila in filas[filas.index(cabeza) + 1:]:
            for c, x in fila:
                if x:
                    centro = (c[0] + c[2]) / 2
                    salida.append((min(columnas, key=lambda k: abs(k[0] - centro))[1], x))
    return salida


def carrera(programa: str) -> tuple[str, list[tuple[int, str]]]:
    logging.disable(logging.CRITICAL)
    with pdfplumber.open(planes.descargar(BASE + "Facultades/" + ARCHIVOS[programa])) as pdf:
        return programa, sorted(tabla(pdf.pages[0]), key=lambda f: f[0])


def derecho() -> list[list]:
    return [["PER", "10", "Derecho y Ciencias Políticas", "grado", (n + 1) // 2, f"ciclo {n}", m.strip(), DERECHO]
            for n, linea in enumerate(LISTA_DERECHO.strip().splitlines(), 1) for m in linea.split(";")]


def filas() -> list[list]:
    salida = []
    with ProcessPoolExecutor(4) as pool:
        for programa, leidas in pool.map(carrera, ARCHIVOS):
            vistas, suyas = set(), []
            for ciclo, m in leidas:
                if NO.search(m) or NO_SON.search(m) or plano(m) in vistas:
                    continue
                m = RECORTADAS.get(m, m)
                vistas.add(plano(m))
                suyas.append((ciclo, m[0].upper() + m[1:]))
            # "SOIDUTSE" is the side label, PLAN DE ESTUDIOS turned round: inside a subject, the cells were mixed up
            if not {c for c, _ in leidas} >= {3, 4, 5, 6, 7, 8, 9, 10} or any("SOIDUTSE" in m for _, m in suyas):
                print("AFUERA, faltan ciclos o hay celdas mezcladas:", programa)
                continue
            print(f"{programa[:60]:60} celdas {len(leidas):3} materias {len(suyas):3} ciclos {sorted({c for c, _ in leidas})}")
            url = BASE + "Facultades/" + ARCHIVOS[programa]
            salida += [["PER", "10", programa, "grado", (n + 1) // 2, f"ciclo {n}", m, u]
                       for lista, u in ((COMUNES, GENERALES), (suyas, url)) for n, m in lista]
    return salida + derecho()


if __name__ == "__main__":
    todas = filas()
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(todas)
    print(len(todas), "materias,", len({f[2] for f in todas}), "carreras")
