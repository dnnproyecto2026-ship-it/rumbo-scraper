"""Plans of the CFT del Medio Ambiente IDMA (435), Chile, copied by eye from the third page of the brochure each career page links.

    python -m rumbo_scraper.paises.mallas_idma SALIDA.tsv

Three careers go by semester; the other six by "10 bimestres", which the registry counts as 1.67 years: six to a year.
The certifications and the "Proceso de título" block are not subjects. Two boxes are printed with two names on top of each other:
Paisajismo's "BoTaller de jardinería sustentable IItánica II" and Restauración's "InglésSistemas de información geográfica técnico";
here they carry the name that fits the series around them, and the loader decides whether the source confirms it.
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://www.idma.cl/wp-content/uploads/"
FIN = ["Formación para la empleabilidad|Perspectiva de género para la formación laboral"]
FIN_BIMESTRES = ["Perspectiva de género para la formación laboral", "Formación para la empleabilidad"]
INICIO = "Uso de herramientas tecnológicas|Comunicación y estrategias de aprendizaje|"
AMBIENTE = "Medio ambiente y sustentabilidad|"
EMPRENDER = ("|Emprendimiento e innovación I", "|Emprendimiento e innovación II")

PLANES = [  # registry's programme, document, subjects of each term
    ("TECNICO EN AGRICULTURA ECOLOGICA", "2025/10/MALLA-CURRICULAR-AGRICULTURA-ECOLOGICA.pdf", [
        INICIO + "Ciencias básicas|Fundamentos de la agricultura ecológica|Botánica agrícola|Práctica agrícola I",
        AMBIENTE + "Fitopatología agrícola|Fundamentos básicos de riego|Entomología agrícola|Transición agroecológica de los agroecosistemas|"
        "Edafología y nutrición vegetal|Práctica agrícola II|Ganadería Ecológica I",
        "Manejo de plagas y enfermedades para la producción ecológica|Sistema de riego y drenaje|Sistema de producción ecológica I|"
        "Diseño y gestión predial|Manejo ecológico de suelo y flora arvense|Práctica agrícola III|Ganadería ecológica II" + EMPRENDER[0],
        "Operación, instalación y supervisión de obras de riego y drenaje|Sistema de producción ecológica II|Economía social y solidaria|"
        "Apicultura ecológica|Práctica agrícola IV|Ganadería ecológica III y manejo de residuos" + EMPRENDER[1]] + FIN),
    ("TECNICO EN ECOTURISMO", "2025/10/MALLA-CURRICULAR-ECOTURISMO.pdf", [
        INICIO + "Fundamentos del ecoturismo|Ecología|Teoría del sistema turístico|Capacidades físicas y salud I|Inglés técnico inicial",
        AMBIENTE + "Guías ecoturísticos|Fauna silvestre de Chile|Destinos turísticos sustentables|Capacidades físicas y salud II|"
        "Inglés técnico intermedio|Geografía física",
        "Técnicas de trekking|Flora silvestre de Chile|Birdwatching|Capacidades físicas y salud III|Inglés técnico avanzado|"
        "Arqueoastronomía" + EMPRENDER[0],
        "Travesías en áreas remotas|Entomología|Áreas silvestres protegidas|Capacidades físicas y salud IV|Inglés técnico aplicado|"
        "Agroturismo y etnoturismo" + EMPRENDER[1]] + FIN),
    ("TECNICO VETERINARIO", "2026/10/Malla-Curricular-Veterinaria.pdf", [
        INICIO + "Anatomía de animales de compañía|Nociones generales de química y matemáticas en ciencias veterinarias|Entrenamiento animal|"
        "Bases moleculares y celulares de los seres vivos|Terapias complementarias en animales",
        AMBIENTE + "Fisiología veterinaria|Anatomía del bovino y equino|Enfermedades interespecie|"
        "Estructura microscópica y macroscópica del organismo animal|Interacción hospedador agente etiológico|"
        "Arsenalería veterinaria y cuidados de enfermería",
        "Farmacología veterinaria|Internado clínico I|Taller de clínica I|Patología veterinaria|Ética y bienestar animal|"
        "Mascotas no convencionales" + EMPRENDER[0],
        "Bases de tecnología diagnóstica|Internado clínico II|Taller de clínica II|Cuidados y mantención de fauna en cautiverio|"
        "Protocolos de bioseguridad alimentaria|Nociones clínicas y productivas de animales mayores" + EMPRENDER[1]] + FIN),
    ("TECNICO EN ENERGIAS RENOVABLES Y EFICIENCIA ENERGETICA", "2025/10/MALLA-CURRICULAR-ENERGIAS-RENOVABLES-Y-EFICIENCIA-ENERGETICA.pdf", [
        INICIO + "Matemáticas|Introducción energías renovables",
        AMBIENTE + "Inglés I|Prevención de riesgos|Diseño CAD I",
        "Inglés II|Electricidad I|Introducción energía solar|Diseño CAD II",
        "Electricidad II|Introducción a la eficiencia energética|Diseño CAD III",
        "Laboratorio I|Instalaciones térmicas|Gestión energética|Instalaciones hidráulicas",
        "Laboratorio II|Sistemas solares térmicos I|Acondicionamiento térmico en edificaciones|Sistemas eólicos",
        "Laboratorio III|Sistemas solares térmicos II|Sistemas solares fotovoltaicos I" + EMPRENDER[0],
        "Laboratorio final|Sistemas de iluminación eficiente|Sistemas solares fotovoltaicos II" + EMPRENDER[1]] + FIN_BIMESTRES),
    ("TECNICO EN MANEJO DE AREAS SILVESTRES PROTEGIDAS", "2026/10/Malla-Curricular-Manejo-de-Areas-Silvestres-Protegidas.pdf", [
        INICIO + "Fundamentos de las áreas silvestres protegidas|Administración de áreas silvestres protegidas",
        AMBIENTE + "Zoología|Geografía",
        "Climatología|Técnicas de interpretación ambiental|Normativa para la Conservación|Fundamentos de la biodiversidad en áreas silvestres",
        "Ecología|Bioestadística|Ecosistemas acuáticos",
        "Botánica y Fisiología Vegetal|Fauna Silvestre de Chile|Conservación Acuática",
        "Flora Silvestre de Chile|Entomología|Saneamiento ambiental y zoonosis|Manejo de los recursos acuáticos",
        "Técnicas para el monitoreo de la flora y fauna terrestre|Sistema de evaluación de impacto ambiental|"
        "Manejo de los recursos naturales terrestres" + EMPRENDER[0],
        "Planificación territorial en áreas silvestres|Manejo de los recursos culturales" + EMPRENDER[1]] + FIN_BIMESTRES),
    ("TECNICO EN MEDIO AMBIENTE", "2026/10/Malla-Curricular-Medio-Ambiente.pdf", [
        INICIO + "Geografía física y humana|Introducción a la gestión ambiental",
        AMBIENTE + "Matemáticas y estadísticas aplicadas a las licencias ambientales|Cartografía y sistemas de información geográfica|"
        "Física / química ambiental",
        "Ecología|Fundamentos de la educación ambiental|Manejo integrado de cuencas|Metodologías e instrumentos de medición ambiental",
        "Administración y evaluación de proyectos|Metodologías para la educación ambiental|Legislación ambiental|"
        "Contaminación atmosférica y acústica",
        "Toxicología ambiental|Eficiencia energética y energías renovables|Procesos productivos y producción limpia",
        "Gestión y tratamiento de residuos líquidos|Organismos públicos con competencias ambientales|Evaluación de impacto ambiental I|"
        "Sistemas integrados de gestión y seguridad ocupacional",
        "Gestión de residuos sólidos urbanos|Evaluación de impacto ambiental II" + EMPRENDER[0],
        "Manejo de sustancia y residuos peligrosos|Tecnologías alternativas para la crisis climática|"
        "Herramientas tecnológicas avanzadas" + EMPRENDER[1]] + FIN_BIMESTRES),
    ("TECNICO EN PAISAJISMO SUSTENTABLE", "2026/10/Malla-Curricular-Paisajismo-Sustentable-10-Bimestres.pdf", [
        INICIO + "Sistema paisaje",
        AMBIENTE + "Dibujo y representación I|Botánica I|Matemáticas aplicadas para proyectos de paisajismo",
        "Percepción y composición espacial|Dibujo y representación II|Botánica II|Materiales de construcción",
        "Taller de paisajismo sustentable I|Dibujo y representación III|Reproducción vegetal|Control administrativo y presupuestario de obra",
        "Historia del paisajismo|Conservación de la biodiversidad y restauración|Técnicas constructivas I",
        "Taller de paisajismo sustentable II|Viveros e invernaderos|Técnicas constructivas II",
        "Taller de jardinería sustentable I|Técnicas de manejo del agua y riego" + EMPRENDER[0],
        "Taller de paisajismo sustentable III|Taller de jardinería sustentable II|Supervisión y mantención de áreas verdes" + EMPRENDER[1]]
        + FIN_BIMESTRES),
    ("TECNICO EN PREVENCION DE RIESGOS Y MEDIO AMBIENTE", "2025/10/MALLA-CURRICULAR-PREVENCION-DE-RIESGOS-Y-MEDIO-AMBIENTE.pdf", [
        INICIO + "Psicología de la emergencia|Fundamentos de la prevención de riesgos y medio ambiente",
        AMBIENTE + "Matemáticas|Ruido y radiación",
        "Higiene industrial|Estadística aplicada|Inglés técnico|Gestión de residuos y sustancias peligrosas",
        "Riesgos ergonómicos|Estadística aplicada a la gestión digital|Identificación de peligro y riesgos|Gestión ambiental aplicada",
        "Riesgos respiratorios|Sistema integrado de gestión|Reciclaje",
        "Riesgo psicosocial y de género|Biodiversidad y toxicología|Mejora continua en un sistema integrado",
        "Aspectos e impactos ambientales|Herramientas de gestión preventiva" + EMPRENDER[0],
        "Salud ocupacional y vigilancia médica|Administración de riesgo" + EMPRENDER[1]] + FIN_BIMESTRES),
    ("TECNICO EN RESTAURACION ECOLOGICA", "2025/10/MALLA-CURRICULAR-RESTAURACION-ECOLOGICA.pdf", [
        INICIO + "Ciencias básicas",
        AMBIENTE + "Geografía|Introducción a la restauración ecológica",
        "Botánica|Sistemas de información geográfica|Ecología",
        "Manejo y conservación de agua y suelo|Sistemas de información geográfica y teledetección|Ecología aplicada",
        "Legislación e impactos ambientales|Implementación de técnicas de restauración I|Zoología",
        "Diseño de programas de educación ambiental|Fundamentos y aplicaciones de la restauración de ecológica|"
        "Implementación de técnicas de restauración II|Manejo de especies invasoras",
        "Implementación de iniciativas comunitarias I|Gestión integrada de proyectos de restauración|"
        "Propagación y viverización" + EMPRENDER[0],
        "Implementación de iniciativas comunitarias II|Planificación en restauración ecológica|"
        "Modelado de proyectos de restauración" + EMPRENDER[1]] + FIN_BIMESTRES),
]


def filas() -> list[list]:
    salida = []
    for programa, documento, terminos in PLANES:
        nombre, por_anio = ("bimestre", 6) if len(terminos) == 10 else ("semestre", 2)
        for n, materias in enumerate(terminos, 1):
            salida += [["CHL", "435", programa, "tecnicatura", (n - 1) // por_anio + 1, f"{nombre} {n}", m, BASE + documento]
                       for m in materias.split("|")]
    return salida


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
