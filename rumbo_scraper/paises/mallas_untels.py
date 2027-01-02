"""Plans of the Universidad Nacional Tecnológica de Lima Sur, from the "Plan de Estudios" PDFs of its undergraduate page (untels.edu.pe).

Five are tables with text: a heading per cycle, one row per course, and the third letter of the code says whether it is compulsory (R) or
elective (E). They repeat the tables further on, with other columns: only the first pass is read. The other five are scans, copied here by eye with the credits of each cycle. In both, the credits of every cycle must add up to
the printed total. Elective slots, internships and thesis work are left out.

    python -m rumbo_scraper.paises.mallas_untels SALIDA.tsv
"""
from __future__ import annotations

import csv
import re
import sys
from collections import defaultdict
from urllib.parse import quote

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import ROMANOS, materias
from rumbo_scraper.paises.mallas_uch import palabras

CODIGO = "88"
CARPETA = "https://www.untels.edu.pe/documentos/plan de estudios/"
ESCRITOS = {
    "Administración de Empresas": "plan 2026/PLAN DE ESTUDIOS 2021-AD-v2.pdf",
    "Ingeniería de Software": "plan 2026/PLAN DE ESTUDIOS 2026-ISF.pdf",
    "Ingeniería en Ciencia de Datos e Inteligencia Artificial": "plan 2026/PLAN DE ESTUDIOS 2026-CD.pdf",
    "Ingeniería Mecatrónica": "plan 2026/PLAN DE ESTUDIOS 2026-MC.pdf",
    "Marketing y Negocios Internacionales": "plan 2026/PLAN DE ESTUDIOS 2026-MK.pdf",
}
# Each line: credits printed for the cycle, then the courses with theirs ("Curso electivo" is the elective slot).
ESCANEADOS = {
    "Ingeniería Ambiental": ("plan 2021/PLAN DE ESTUDIOS 2021- IA.pdf", """
22|Cálculo Diferencial 3|Matemática Básica 5|Filosofía y Ética 3|Química General e Inorgánica 4|Biología 4|Introducción a la Ingeniería Ambiental 3
23|Cálculo Integral 4|Física I 4|Álgebra Lineal 4|Investigación, Desarrollo e Innovación 4|Química Orgánica 4|Evolución de la Tierra 3
25|Física II 4|Cálculo de Varias Variables 4|Estadística General 4|Técnicas de Comunicación 4|Dibujo Técnico para Ingeniería 2|Ecología General 4|Química Ambiental 3
26|Introducción a las Ecuaciones Diferenciales Ordinarias 4|Estadística Aplicada 4|Interpretación y Producción de Textos 4|Topografía 4|Fisicoquímica 4|Bioquímica Ambiental 3|Geología y Geomorfología 3
24|Métodos Numéricos 3|Realidad Nacional y Mundial 4|Termodinámica 4|Mecánica de Fluidos 3|Microbiología Ambiental 3|Edafología 4|Sistemas de Información Geográfica 3
25|Desarrollo Sostenible 4|Ecología Aplicada 3|Legislación y Normas Ambientales 4|Toxicología Básica y Aplicada 3|Contaminación y Recuperación de Suelos 4|Meteorología y Climatología 4|Economía Ambiental 3
24|Liderazgo 3|Sistemas Ambientales 3|Ética Ambiental y Política de Conservación 3|Contaminación Atmosférica 4|Hidrología e Hidrogeología 4|Residuos Sólidos 4|Curso electivo 3
26|Emprendimiento 4|Modelamiento y Simulación de Sistemas 4|Tratamiento de Aguas Potables y Residuales 4|Sistemas de Gestión Ambiental 4|Cambio Climático 3|Gestión de Riesgos Ambientales 4|Curso electivo 3
26|Tesis I 4|Prácticas y Proyección Profesional 3|Monitoreo Ambiental y Ocupacional 4|Tecnología Ambiental 4|Manejo y Conservación de Áreas Naturales 4|Evaluación de Impacto Ambiental 4|Curso electivo 3
26|Tesis II 4|Seguridad y Salud Ocupacional 4|Restauración y Remediación Ambiental 3|Ordenamiento Territorial 4|Formulación y Evaluación de Proyectos Ambientales 4|Conflictos Ambientales y Responsabilidad Social 4|Curso electivo 3
"""),
    "Ingeniería Electrónica y Telecomunicaciones": ("plan 2021/PLAN DE ESTUDIOS 2021-IET.pdf", """
21|Química 3|Cálculo Diferencial 4|Matemática Básica 5|Filosofía y Ética 3|Introducción a Ingeniería Electrónica 3|Dibujo para Ingeniería 3
21|Cálculo Integral 4|Física I 4|Álgebra Lineal 4|Investigación, Desarrollo e Innovación 4|Programación para Ingeniería I 3|Laboratorios de Introducción a la Electrónica Básica I 2
21|Física II 4|Cálculo de Varias Variables 4|Técnicas de Comunicación 4|Estadística General y Aplicada 4|Programación para Ingeniería II 3|Laboratorio de Introducción a la Electrónica Básica II 2
22|Física III 4|Ecuaciones Diferenciales Ordinarias 4|Interpretación y Producción de Textos 4|Física del Estado Sólido 4|Economía 2|Análisis de Circuitos Eléctricos I 4
23|Series y Transformadas 4|Métodos Numéricos 3|Realidad Nacional y Mundial 4|Teoría de Campos Electromagnéticos 3|Análisis de Circuitos Eléctricos II 3|Dispositivos Electrónicos 3|Circuitos Digitales I 3
22|Desarrollo Sostenible 4|Análisis de Señales y Sistemas 3|Propagación y Radiación Electromagnética 3|Redes de Comunicación 3|Máquinas Eléctricas 3|Circuitos Electrónicos I 3|Circuitos Digitales II 3
24|Liderazgo 3|Procesamiento Digital de Señales 3|Telecomunicaciones I 3|Líneas de Transmisión 3|Transmisión de Datos 3|Circuitos Electrónicos II 3|Sistemas Embebidos 3|Control Automático I 3
24|Emprendimiento 4|Telecomunicaciones II 3|Radio propagación y Antenas 3|Arquitectura de Redes y Protocolos 3|Circuitos Electrónicos III 3|Control Automático II 3|Empleabilidad 2|Curso electivo 3
23|Tesis I 3|Telecomunicaciones III 3|Sistemas de Microondas y Vía Satélite 3|Comunicaciones Ópticas 3|Control Automático III 3|Instrumentación Electrónica 3|Curso electivo 5
20|Tesis II 3|Formulación y Evaluación de Proyectos 3|Curso electivo 14
"""),
    "Ingeniería Mecánica y Eléctrica": ("plan 2021/PLAN DE ESTUDIOS 2021-IME_act.pdf", """
22|Química 3|Cálculo diferencial 4|Matemática básica 5|Filosofía y ética 3|Investigación, desarrollo e innovación 4|Fundamentos de Ingeniería Mecánica y Eléctrica 3
23|Cálculo Integral 4|Física I 4|Álgebra Lineal 4|Técnicas de comunicación 4|Dibujo mecánico I 4|Dibujo Eléctrico 3
24|Física II 4|Cálculo de Varias Variables 4|Estadística General 4|Interpretación y producción de textos 4|Algoritmos de Programación para Ingeniería 3|Dibujo mecánico II 3|Seguridad e higiene Industrial 2
23|Física III 4|Introducción a las ecuaciones diferenciales ordinarias 4|Realidad nacional y mundial 4|Termodinámica 4|Estática 4|Ciencia de los materiales 3
24|Series y transformadas 4|Métodos numéricos 4|Desarrollo sostenible 4|Dinámica 4|Resistencia de materiales 4|Circuitos eléctricos I 4
23|Liderazgo 3|Medidas eléctricas 3|Circuitos Eléctricos II 4|Electrónica Aplicada 3|Diseño de Elementos de Máquinas 4|Ingeniería Económica 3|Mecánica de Fluidos 3
24|Emprendimiento 4|Instalaciones Eléctricas I 3|Turbomáquinas 3|Control de Procesos Automáticos 3|Transferencia de Calor y de Masa 4|Máquinas Eléctricas I 4|Curso electivo 3
24|Instalaciones Eléctricas II 3|Máquinas y Sistemas Industriales 4|Procesos de Manufactura I 4|Máquinas Eléctricas II 4|Motores de Combustión Interna 4|Formulación y Evaluación de Proyectos 2|Curso electivo 3
24|Tesis I 3|Procesos de Manufactura II 4|Centrales Eléctricas 4|Refrigeración y Aire Acondicionado 3|Análisis de Sistemas de Potencia 4|Automatización Industrial 3|Curso electivo 3
22|Tesis II 4|Protección de Sistemas de Potencia 4|Líneas de Transmisión 4|Gestión de Mantenimiento 4|Legislación, Gestión Empresarial y empleabilidad 3|Curso electivo 3
"""),
    "Ingeniería de Sistemas": ("plan 2026/PLAN DE ESTUDIOS 2021-IS-v2.pdf", """
24|Matemática básica 5|Filosofía y ética 3|Química 3|Cálculo diferencial 3|Introducción a la programación 4|Organización de empresas 3|Estructuras discretas 3
26|Investigación, desarrollo e innovación 4|Cálculo Integral 4|Física I 4|Álgebra Lineal 4|Teoría general de sistemas 3|Algoritmos y estructura de datos 4|Sistemas Digitales 3
24|Técnicas de comunicación 4|Física II 4|Cálculo de Varias Variables 4|Estadística General 4|Dibujo Técnico 2|Diseño de base de datos 3|Micro procesadores 3
26|Interpretación y producción de textos 4|Física moderna 3|Introducción a las ecuaciones diferenciales ordinarias 4|Estadística Aplicada 4|Gestión de base de datos 4|Taller de programación I 4|Diseño y gestión procesos de negocio 3
25|Realidad nacional y mundial 4|Series y transformadas 4|Investigación operativa I 3|Ingeniería Económica 3|Sistemas de información 3|Inteligencia de negocio 4|Taller de programación II 4
23|Desarrollo sostenible 4|Métodos numéricos 3|Investigación operativa II 3|Sistemas integrados 3|Ingeniería de requerimientos 3|Sistemas Operativos 3|Taller de programación III 4
22|Liderazgo 3|Dinámica y Simulación de sistemas 3|Análisis y Diseño de Sistemas 4|Computación Gráfica 3|Taller de programación para móviles 4|Arquitectura de Computadoras 3|Curso electivo 2
21|Emprendimiento 4|Gestión de los servicios informáticos 3|Ingeniería de software 3|Inteligencia artificial 3|Redes de Computadoras I 3|Formulación y evaluación de proyectos TI 3|Curso electivo 2
23|Tesis I 3|Legislación y auditoría de sistemas 3|Arquitectura de software 4|Desarrollo de juegos 4|Redes de Computadoras II 4|Gestión de proyectos de TI 3|Curso electivo 2
21|Tesis II 3|Taller de actualización de sistemas 4|Seguridad de la información 3|Planeamiento estratégico de sistemas 3|Testing y calidad de software 3|E-commerce y e-Business 3|Curso electivo 2
"""),
    # One page without credits.
    "Ingeniería Industrial": ("plan 2026/planEstudios_IngIndustrial.pdf", """
|Matemática Básica|Filosofía y Ética|Química General e Inorgánica|Biología|Introducción a la Ingeniería Industrial I|Dibujo para Ingeniería
|Investigación, Desarrollo e Innovación|Matemática I|Álgebra Lineal|Física I|Química Orgánica|Estudio del Trabajo I
|Técnicas de Comunicación|Física II|Matemática II|Estadística General|Estudio del Trabajo II|Programación para Ingeniería I
|Interpretación y Producción de Textos|Estadística Aplicada|Programación para Ingeniería II|Procesos Unitarios Industriales|Investigación de Operaciones I|Gestión por Procesos y Mejora Continua
|Realidad Nacional y Mundial|Ecología Industrial|Analítica de Datos para Ingenieros|Ciencia de los Materiales|Planificación y Control de la Producción I|Investigación de Operaciones II
|Diseño de Plantas Industriales|Desarrollo Sostenible|Sistemas de Manufactura|Logística y Cadena de Suministro|Economía Empresarial|Planificación y Control de la Producción II|Simulación de Sistemas
|Liderazgo|Metodología de la Investigación|Inclusión, Accesibilidad y Ciudadanía Digital|Sistemas Integrados de Gestión|Costos y Presupuestos|Gestión de Proyectos|Seguridad e Higiene Industrial
|Emprendimiento|Seminario de Investigación|Proyecto Integrador|Control de Procesos Industriales|Práctica Preprofesional|Curso electivo
|Tesis I|Gestión Estratégica|Tecnología Industrial|Cadena de Bloques (Blockchain)|Curso electivo
|Tesis II|Gestión de la Innovación y Tecnología|Auditoría de Sistema de Gestión|Gerencia de Operaciones|Curso electivo
"""),
}


ERRATAS = {"Ciudaanía": "Ciudadanía", "STartups": "Startups"}


def copiados(texto: str) -> tuple[list[tuple[int, str]], list[int]]:
    """The courses of a copied plan and the cycles whose credits do not add up."""
    cursos, mal = [], []
    for ciclo, renglon in enumerate(texto.strip("\n").split("\n"), 1):
        total, *nombres = renglon.split("|")
        partes = [re.fullmatch(r"(.+?)(?: (\d+))?", n).groups() for n in nombres]
        if total and sum(int(c or 0) for _, c in partes) != int(total):
            mal.append(ciclo)
        cursos += [(ciclo, n) for n, _ in partes if n != "Curso electivo"]
    return cursos, mal


def _alto(p: dict) -> float:
    return (p["top"] + p["bottom"]) / 2


def _renglones(pagina: list[dict]) -> list[list[dict]]:
    salida: list[list[dict]] = []
    for p in sorted(pagina, key=_alto):
        if salida and _alto(p) - _alto(salida[-1][0]) < 3.5:
            salida[-1].append(p)
        else:
            salida.append([p])
    return [sorted(r, key=lambda p: p["x0"]) for r in salida]


def leer(paginas: list[list[dict]]) -> tuple[list[tuple[int, str]], list[int]]:
    """The compulsory courses with their cycle, and the cycles whose credits add up to the total of their table."""
    ciclo = suma = 0
    cursos: list[tuple[int, str]] = []
    cierran: list[int] = []
    for pagina in paginas:
        creditos_en = [p for p in pagina if p["text"] == "CR"]
        codigos = [p for p in pagina if re.fullmatch(r"[A-Z]{2}[RE]\d{2,4}", p["text"]) and p["x0"] < 130]
        slots = [p for p in pagina if p["text"] == "Electivo" and p["x0"] < 300]
        filas = codigos + [e for e in slots if not any(abs(_alto(e) - _alto(c)) < 4 for c in codigos)]
        hechos: list[tuple[float, int, str, int]] = []
        for c in filas:
            letras = [p for p in pagina if p["text"] in ("G", "S", "E") and (c in slots or p["x0"] >= c["x1"]) and abs(_alto(p) - _alto(c)) < 14
                      and min(filas, key=lambda f: abs(_alto(f) - _alto(p))) is c]
            tipo = min(letras, key=lambda p: p["x0"], default=None)
            if not tipo:
                continue  # the lists of electives leave the type blank
            numeros = [p for p in pagina if p["text"].isdigit() and p["x0"] > tipo["x1"] and min(abs(_alto(p) - _alto(tipo)), abs(_alto(p) - _alto(c))) < 9]
            if tipo["x0"] - c["x1"] < 40 and c in codigos:  # type before the name
                desde, hasta = tipo["x1"], min(p["x0"] for p in numeros)
            else:
                desde, hasta = c["x1"], tipo["x0"]
            suyos = [p for p in pagina if desde <= p["x0"] and p["x1"] <= hasta and abs(_alto(p) - _alto(c)) < 22 and p["text"] not in ("Total", "Electivo")
                     and min(filas, key=lambda f: abs(_alto(f) - _alto(p))) is c]
            # A name has its lines together: what comes after a wide gap belongs to something else.
            nombre, antes = [], None
            for p in sorted(suyos, key=lambda p: (round(_alto(p) / 5), p["x0"])):
                if antes is None or _alto(p) - _alto(antes) < 16:
                    nombre.append(p["text"])
                    antes = p
            arriba = [h for h in creditos_en if _alto(h) < _alto(c)] or creditos_en
            if not arriba and not numeros:
                continue
            columna = max(arriba, key=_alto) if arriba else ultima
            valor = [p for p in numeros if abs((p["x0"] + p["x1"]) / 2 - (columna["x0"] + columna["x1"]) / 2) < 12]
            obligatoria = c in codigos and c["text"][2] == "R"
            hechos.append((_alto(c), 1, " ".join(nombre) if obligatoria else "", int(valor[0]["text"]) if valor else 0))
        if creditos_en:
            ultima = max(creditos_en, key=_alto)
        for r in _renglones(pagina):
            texto = " ".join(p["text"] for p in r)
            if (m := re.fullmatch(r"([IVX]+) CICLO|CICLO ([IVX]+)", texto.strip())) and (m[1] or m[2]) in ROMANOS:
                hechos.append((_alto(r[0]), 0, "", ROMANOS[m[1] or m[2]]))
            elif re.match(r"(Total )?\d+( \d+){3,5}$", texto):
                hechos.append((_alto(r[0]), 2, "", int(texto.split()[-1])))
        for _, clase, nombre, n in sorted(hechos):
            if clase == 0:
                if n == 1 and ciclo:
                    return cursos, cierran
                ciclo, suma = ciclo + 1, 0  # counted: a heading may be misprinted ("II" twice)
            elif ciclo and ciclo not in cierran:
                if clase == 1:
                    suma += n
                    if nombre:
                        cursos.append((ciclo, nombre))
                elif n == suma:
                    cierran.append(ciclo)
                else:
                    print(f"ciclo {ciclo}: suma {suma}, declara {n}", file=sys.stderr)
    return cursos, cierran


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        leidos = {}
        for programa, archivo in ESCRITOS.items():
            url = CARPETA.replace(" ", "%20") + quote(archivo)
            leidos[programa] = (url, *leer(palabras(planes.descargar(url))))
        for programa, (archivo, texto) in ESCANEADOS.items():
            cursos, mal = copiados(texto)
            leidos[programa] = (CARPETA.replace(" ", "%20") + quote(archivo), cursos, [c for c in range(1, 11) if c not in mal])
        for programa, (url, cursos, cierran) in leidos.items():
            if cierran != list(range(1, 11)):
                print(f"{programa}: solo cierran los ciclos {cierran}, no se carga", file=sys.stderr)
                continue
            quedan = materias([(c, re.sub("|".join(ERRATAS), lambda m: ERRATAS[m[0]], n)) for c, n in cursos])
            w.writerows(["PER", CODIGO, programa, "grado", (c + 1) // 2, f"ciclo {c}", n, url] for c, n in quedan)
            print(f"{programa}: {len(cursos)} obligatorias, {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
