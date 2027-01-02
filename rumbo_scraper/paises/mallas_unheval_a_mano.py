"""Three grids of the Universidad Nacional Hermilio Valdizán (SUNEDU 23) copied by eye: they are drawings with one column per cycle.

One line per cycle: the credits printed for it (Civil prints none), then its courses with theirs. Electives, thesis and internships are
written so the credits add up, and are not loaded.

    python -m rumbo_scraper.paises.mallas_unheval_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import re
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import materias

SITIO = "https://webs.unheval.edu.pe/public/"
FUERA = re.compile(r"(?i)electivo|seminario( de tesis.*)?$|internado|prácticas preprofesionales|trabajo de investigación|proyecto de tesis")
CARRERAS = {
    "Odontología": ("filemanager/files/FAC-MEDICINA/ODONTOLOGIA/DOCS/malla_curricular_odontologia2023.pdf", """
22|Ciencias matemáticas 6|Comunicación 6|Biología celular y genética 5|Química orgánica e inorgánica 4|Electivo 1
22|Anatomía humana I 5|Ciencias naturales y del ambiente 6|Idioma inglés 6|Embriología e histología general 4|Electivo 1
23|Anatomía humana II 5|Fisiología humana 3|Ciencias sociales y del comportamiento humano 6|Embriología e histología estomatológica 4|Anatomía dental 2|Microbiología general y aplicada 3
23|Oclusión 3|Patología general 4|Filosofía 6|Semiología general y aplicada 3|Cariología I 4|Biomateriales 3
23|Fisiopatología 4|Farmacología y terapéutica 4|Primeros auxilios e inyectoterapia 2|Periodoncia I 3|Cariología II 4|Prótesis completa 4|Epidemiología I 2
23|Cirugía bucal I 4|Patología oral y maxilofacial 4|Imagenología oral y maxilofacial 3|Periodoncia II 3|Urgencias y emergencias 3|Prótesis fija 4|Epidemiología II 2
23|Cirugía bucal II 4|Endodoncia I 3|Prótesis parcial removible 4|Crecimiento y desarrollo maxilofacial 3|Odontopediatría I 4|Odontología preventiva y social I 3|Redacción científica 2
23|Cirugía maxilofacial 4|Endodoncia II 3|Medicina estomatológica I 3|Ortodoncia I 3|Odontopediatría II 4|Odontología preventiva y social II 3|Bioética y deontología 3
23|Ortodoncia II 4|Odontología legal y forense 3|Medicina estomatológica II 3|Clínica integral del adulto I 6|Clínica integral del niño I 4|Seminario de tesis I 3
22|Implantología 3|Gestión y gerencia en salud 3|Salud pública 3|Clínica integral del adulto II 6|Clínica integral del niño II 4|Seminario de tesis II 3
18|Internado odontológico hospitalario 18
18|Internado odontológico comunitario 18
"""),
    "Obstetricia": ("filesfac/files/FAC-OBSTETRICIA/Malla%20curricular%202024.pdf", """
25|Ciencias morfofisiológicas básicas 7|Introducción al trabajo universitario 6|Ciencias matemáticas 6|Comunicación 6
26|Ciencias morfofisiológicas especializadas 9|Identificación y lectura de técnicas microscópicas de tejidos y organismos vivos 5|Ciencias naturales y del ambiente 6|Idioma inglés 6
26|Farmacología y nutrición humana 8|Intervención en la comunidad 6|Análisis del proceso salud enfermedad 6|Ciencias sociales y del comportamiento humano 6
25|Atención y diagnóstico del paciente 10|Atención integral de la salud sexual y reproductiva I 9|Filosofía 6
25|Introducción a la atención materna 10|Acciones organizadas en la prevención y protección de la persona familia y comunidad 9|Gerencia en salud y administración hospitalaria 6
25|Atención obstétrica normal 9|Atención integral de la salud sexual y reproductiva II 9|Educación y atención materno perinatal para la gestación, parto y puerperio 7
23|Avances en la atención obstétrica distócica 13|Medicina legal y forense en ginecológica-obstétrica y neonatal 4|Atención integral del niño por nacer y nacido 6
24|Atención y cuidados críticos en obstetricia 7|Cuidados de la mujer y medicina basada en evidencias 6|Trabajo de investigación 3|Atención de cuidados médicos y urgencias 8
26|Prácticas preprofesionales en clínica obstétrica - internado 26
25|Prácticas preprofesionales en clínica obstétrica - externado 25
"""),
    "Ingeniería Civil": ("filemanager/files/FAC-CIVIL-ARQ/malla_civil.pdf", """
|Física I|Matemática I|Química|Ingeniería Gráfica I|Matemática Básica I|Metodología de la Investigación
|Física II|Matemática II|Geología|Ingeniería Gráfica II|Matemática Básica II|Ecología
|Estática|Matemática III|Estadística y Probabilidades|Topografía I|Programación Digital|Cultura Peruana
|Materiales de Construcción|Dinámica|Matemática IV|Topografía II|Métodos Numéricos|Constitución y Derechos Humanos
|Modelación Mecánica|Resistencia de Materiales|Mecánica de Fluidos I|Geotecnia I|Geodesia Satelital|Ingeniería Económica
|Tecnología de Concreto|Análisis Estructural I|Mecánica de Fluidos II|Geotecnia II|Construcción I|Ética y Sociedad
|Análisis Estructural II|Concreto Armado I|Hidrología General|Impacto Ambiental|Construcción II|Arquitectura y Diseño
|Diseño en Acero y Madera|Abastecimiento de Agua y Alcantarillado|Diseño de Obras Hidráulicas|Pavimentos|Caminos I|Seminario
|Dinámica Estructural|Proyecto de Tesis|Diseño de Puentes|Programación y Control de Obras|Costos y Presupuestos en Ingeniería
|Diseño Sísmico|Ingeniería de Valuaciones|Planeamiento Urbano y Regional
"""),
}


def leer(texto: str) -> tuple[list[tuple[int, str]], list[int]]:
    """The courses to load and the cycles whose credits do not add up."""
    cursos, mal = [], []
    for ciclo, renglon in enumerate(texto.strip("\n").split("\n"), 1):
        total, *partes = renglon.split("|")
        pares = [re.fullmatch(r"(.+?)(?: (\d+))?", p).groups() for p in partes]
        if total and sum(int(c) for _, c in pares) != int(total):
            mal.append(ciclo)
        cursos += [(ciclo, n) for n, _ in pares if not FUERA.match(n)]
    return cursos, mal


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for programa, (archivo, texto) in CARRERAS.items():
            quedan = materias(leer(texto)[0])
            w.writerows(["PER", "23", programa, "grado", (c + 1) // 2, f"ciclo {c}", n, SITIO + archivo] for c, n in quedan)
            print(f"{programa}: {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
