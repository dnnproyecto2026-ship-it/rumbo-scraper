"""Uruguay: degrees of UdelaR's Facultad de Ingeniería whose suggested curriculum the faculty publishes by semester, copied
here with the credits it prints. "+0" marks a semester that also holds electives, which are not subjects.

- Tecnólogo Industrial Mecánico: only the fundamental units, common to the four profiles; the profile's sheet declares 224
  credits for them. The semester comes from the faculty's sheet of examples ("Bloque semestre"), the same in the four.
- Tecnólogo en Telecomunicaciones: the career's page prints the semesters without credits.
- Ingeniería Civil: the plan (2021) prints one example curriculum for each of its four profiles. Only the trunk is copied: the
  subjects in all four that the profile that tells them apart does not mark as optional. Three change semester with the profile.

Usage: python -m rumbo_scraper.paises.mallas_udelar_fing OUT.tsv"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_uruguay_copiadas import UDELAR, materias

FING = "https://www.fing.edu.uy/"
ARCHIVOS = FING + "sites/default/files/"

# (programme, level, address, credits declared for the whole or None, [block of each semester])
PLANES = [
    ("Ingeniería Química", "grado", ARCHIVOS + "2016/25044/Curr_sug%20260220_FING.pdf", None, [
        "Cálculo diferencial e integral en una variable 13|Geometría y álgebra lineal 1 9|Física 1 10|Química General 1 7|"
        "Prevención y riesgos 4",
        "Cálculo diferencia e integral en varias variables 13|Geometría y álgebra lineal 2 9|Física 2 10|Química General 2 8",
        "Cálculo vectorial 10|Física 3 10|Probabilidad y Estadística 1 10|Química Orgánica 101 11|Química Analítica 1 10|"
        "Química Inorgánica 11",
        "Introducción a las ecuaciones diferenciales 10|Fisicoquímica 101 13|Química Analítica 2 10|Química Orgánica 102 6|"
        "Introducción a la Ingenería Química y de Procesos 7",
        "Fisicoquímica 103 12|Química Orgánica 103 5|Fenómenos de transporte 14|Termodinámica aplicada 9|Física experimental 1 5",
        "Fluidodinámica 14|Transferencia de Calor y Masa 1 14|Computación 1 10|Fisicoquímica 104 7",
        "Ingeniería de las reacciones químicas 1 14|Teconología y servicios industriales 1 10|"
        "Transferencia de calor y masa 2 14|Electrotécnica 1 9",
        "Ingeniería de las reacciones químicas 2 10|Tecnología y servicios industriales 2 10|"
        "Introducción a la ingeniería bioquímica 7|Mecánica aplicada 8|+0",
        "Ingeniería Bioquímica 14|Proyecto Industrial 1 8|Dinámica y Control de Procesos 10|+0",
        "Proyecto Industrial 2 20|Pasantía 12|+0"]),
    ("Tecnólogo Industrial Mecánico", "tecnicatura",
     ARCHIVOS + "2012/6564/Perfil%20Planta%20tecn%C3%B3logo%20industrial%20mec%C3%A1nico_2016.pdf", 224, [
         "Matemática 1 14|Intr. a la Ciencia de Materiales 12|Taller 1: Ajuste y Montaje 4|Taller 2: Metrología 2|"
         "Taller 3: Máquinas herramientas 5|Taller 4: Motores de Comb. Interna 4|Taller 5: Soldadura 5",
         "Matemática 2 14|Física 1 14|Metalurgia Física 12|Costos para Ingeniería 8",
         "Matemática 3 12|Física 2 14|Comp. Mec. de Materiales 10|Diseño Asistido por Computador 8",
         "Intr. a la Termodinámica 8|Intr. a la Mecánica de los Fluidos 8|Intr. a la Electrotécnica 10|"
         "Gestión del Mantenimiento 8|+0",
         "Máquinas para Fluidos 12|Transferencia de Calor 10|Máquinas Eléctricas 10|Instrumentación y Control 10|+0",
         "Pasantía 10|+0"]),
]
SIN_CREDITOS = [
    ("Tecnólogo en Telecomunicaciones", "tecnicatura", FING + "es/carrera/grado/tecn%C3%B3logo-en-telecomunicaciones-rocha", [
        "Matemática 1|Matemática 2|Física General 1|Programación 1",
        "Matemática 3|Programación 2|Física General 2|Introducción a la gestión de Organizaciones",
        "Modulación y Procesamiento de Señales|Teoría de Circuitos|Redes de datos",
        "Telefonía|Taller de Gestión de Redes|Taller de Redes Inalámbricas",
        "Temas Avanzados en red|Taller de Administración de servicios en Red|Telemática|Pasantía / Proyecto"]),
]


CIVIL = ARCHIVOS + "PlandeEstudios_Ingenieria_Civil2021.pdf"
TRONCO_CIVIL = [
    "Cálculo Diferencial e Integral en Una Variable|Geometría y Álgebra Lineal 1|Física 1|Principios de Química General",
    "Cálculo Diferencial e Integral en Varias Variables|Geometría y Álgebra Lineal 2|Física 2|Economía",
    "Cálculo Vectorial|Probabilidad y Estadística|Mecánica Newtoniana|Física Experimental 1|Física 3",
    "Computación 1|Resistencia de Materiales 1|Elementos de Ingeniería Ambiental|Ingeniería Legal",
    "Materiales y Ensayos|Elasticidad|Elementos de Mecánica de los Fluidos",
    "Resistencia de Materiales 2|Hidrología e Hidráulica Aplicadas|"
    "Taller de Diseño, Comunicación y Representación Gráfica “Módulo B”|Geología de Ingeniería",
    "Hormigón Estructural 1|Introducción a la Mecánica de Suelos|Costos"]
CIVIL_SIN_SEMESTRE = ["Introducción a la Construcción", "Introducción al Transporte", "Introducción a la Ingeniería Sanitaria"]


def tronco_civil() -> list[tuple]:
    comun = ("URY", UDELAR, "Ingeniería Civil", "grado")
    return [(*comun, (k + 1) // 2, f"semestre {k}", n, CIVIL) for k, b in enumerate(TRONCO_CIVIL, 1) for n in b.split("|")] + [
        (*comun, "", "tronco común", n, CIVIL) for n in CIVIL_SIN_SEMESTRE]


def filas() -> list[tuple]:
    salida = []
    todos = [(p, n, u, d, b, True) for p, n, u, d, b in PLANES] + [(p, n, u, None, b, False) for p, n, u, b in SIN_CREDITOS]
    for programa, nivel, url, declarados, semestres, con_creditos in todos:
        total = 0.0
        for numero, bloque in enumerate(semestres, 1):
            nombres, suma = materias(bloque, con_creditos)
            total += suma
            salida += [("URY", UDELAR, programa, nivel, (numero + 1) // 2, f"semestre {numero}", n, url) for n in nombres]
        if declarados is not None and total != declarados:
            raise ValueError(f"{programa}: suma {total} y declara {declarados}")
    return salida + tronco_civil()


def main() -> None:
    hechas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(hechas)
    print(len(hechas), "filas")


if __name__ == "__main__":
    main()
