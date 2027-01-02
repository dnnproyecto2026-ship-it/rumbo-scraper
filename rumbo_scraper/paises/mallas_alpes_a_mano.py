"""Plans of studies copied by hand from the drawn grids that alpescft.cl links (CFT Alpes, Chile, 382), December 2026.

    python -m rumbo_scraper.paises.mallas_alpes_a_mano SALIDA.tsv

Not here: practices and "Proyecto de Título". The register has one career for the two specialities (Publicitaria and Periodística): only what
both grids share, in the same semester. The grid prints "Fotografía de Gastronómica".
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

BASE = "https://alpescft.cl/wp-content/uploads/"
PLANES: dict[str, tuple[str, dict[int, str]]] = {
    "ANIMACION DIGITAL": ("2025/01/MALLA-ANIMACION-DIGITAL.pdf", {
        1: "Sociedad y Comunicación | Animación Digital I | Comunicación Escrita | Lenguaje Audiovisual I | Taller de Dibujo | "
           "Animación de Personajes I | Introducción al Color | Historia de la Animación",
        2: "Animación Digital II 2D | Taller de Narrativa | Lenguaje Audiovisual II | Dibujo Figura Humana | Animación de Personajes II | "
           "Color Aplicado | Taller de Diseño | Mecanismo Movimiento I",
        3: "Animación Digital III 2D | Guión I | Sonido | Dibujo de Paisaje | Taller Creación de Marca | "
           "Gestión de Proyecto de Animación | Dirección de Arte | Mecanismo Movimiento II",
        4: "Ética y Derechos Humanos | Animación Digital IV 3D | Guión II | Edición y Montaje | Storyboard | Metodología"}),
    "FOTOGRAFIA": ("2025/01/MALLA-FOTOGRAFIA.pdf", {
        1: "Técnica Fotográfica I | Taller de Expresión Fotográfica | Laboratorio Digital I | Comunicación Escrita | "
           "Historia y Estética Fotográfica | Sociedad y Comunicación | Apreciación del Arte",
        2: "Técnica Fotográfica II | Taller de Experimentación Fotográfica | Laboratorio Digital II | Taller Creación de Marca | "
           "Historia y Estética Fotográfica Latinoamericana | Comunicación y Medios Digitales | Semiótica Visual",
        3: "Técnica Fotográfica III Iluminación | Prensa y Fotorreportaje | Taller de Fotografía Comercial | Taller de Creación Visual | "
           "Laboratorio Digital III | Gestión de Proyecto Fotográfico | Estética y Audiovisual | Comunicación y Contenidos Digitales",
        4: "Técnica Fotográfica IV | Ensayo y Fotorreportaje | Fotografía de Producto y Gastronomía | Taller de Fotog. Retrato y Desnudo | "
           "Taller Audiovisual y Multimedia | Ética y Derechos Humanos"}),
    "FOTOGRAFIA ESPECIALIDADES FOTOGRAFIA PUBLICITARIA Y FOTOGRAFIA PERIODISTICA": ("2025/01/MALLA-FOTOGRAFIA-PUBLICITARIA.pdf", {
        1: "Técnica Fotográfica I | Taller de Expresión Fotográfica | Laboratorio Digital I | Comunicación Escrita | "
           "Historia y Estética Fotográfica | Sociedad y Comunicación | Apreciación del Arte",
        2: "Técnica Fotográfica II | Taller de Experimentación Fotográfica | Laboratorio Digital II | Taller Creación de Marca | "
           "Historia y Estética Fotográfica Latinoamericana | Comunicación y Medios Digitales | Semiótica Visual",
        3: "Técnica Fotográfica III Iluminación | Taller de Creación Visual | Laboratorio Digital III | Gestión de Proyecto Fotográfico",
        4: "Técnica Fotográfica IV | Taller de Fotog. Retrato y Desnudo | Laboratorio Digital IV | Portafolio de Gestión Digital | "
           "Ética y Derechos Humanos",
        5: "Taller de Edición Fotográfica | Taller Audiovisual y Multimedia"}),
    "FOTOGRAFIA EN MEDIOS DIGITALES": ("2025/08/MALLA-FOTOG-online-ok-scaled.png", {
        1: "Tecnología de la Cámara Digital | Control de la Imagen Digital | Tratamiento de la Imagen Digital | Edición y Revelado Digital | "
           "Creación Visual | Experimentación Fotográfica | Gramática Visual | Composición Fotográfica | "
           "Comunicación y Medios Digitales | Comunicación y Contenidos Digitales",
        2: "Narrativa Lumínica Natural | Narrativa Lumínica Artificial | Edición y Retoque Básico | Edición y Retoque Avanzado | "
           "Historia y Estética Fotográfica | Lenguaje y Estética Audiovisual | Ensayo Fotográfico | Fotografía de Evento | "
           "Gestión y Marca Personal I | Gestión y Marca Personal II | Ética y Derechos Humanos",
        3: "Retrato Documental | Retrato Corporativo | Producción Audiovisual | Edición y Montaje | Fotografía Urbana y Arquitectura | "
           "Fotografía Documental de Autor | Marketing Digital I | Marketing Digital II | Gestión y Emprendimiento I | "
           "Gestión y Emprendimiento II",
        4: "Fotografía de Productos | Fotografía Gastronómica | Diseño en Postproducción | "
           "Narrativas Fotográficas y Formatos Digitales | Portafolio Digital"}),
    "ILUSTRACION ARTISTICA": ("2025/01/MALLA-ILUSTRACION-ARTISTICA.pdf", {
        1: "Sociedad y Comunicación | Taller de Ilustración I | Comunicación Escrita | Ilustración y Apreciación del Arte | "
           "Taller de Dibujo I | Expresión Gráfica I | Introducción al Color | Ilustración Digital I",
        2: "Comunicación y Medios Digitales | Taller de Ilustración II | Taller de Narrativa | Diseño Digital Editorial | "
           "Taller de Dibujo II | Expresión Gráfica II | Color Aplicado | Ilustración Digital II",
        3: "Semiótica Visual | Taller de Ilustración III | Taller de Comics I | Taller de Edición Gráfica | Dibujo Figura Humana I | "
           "Dibujo Paisaje I | Taller de Retrato | Pintura Digital",
        4: "Taller Creación de Marca | Taller de Ilustración IV | Taller de Comics II | Dibujo Figura Humana II | Dibujo Paisaje II | "
           "Ilustración de Flora y Fauna | Taller Ficticios y Reconstrucción",
        5: "Gestión de Proyecto de Ilustración | Taller de Publicación | Ética y Derechos Humanos"}),
    "ILUSTRACION DIGITAL": ("2025/08/MALLA-ILUSTRACION-DIGITAL-online-ok-1-scaled.png", {
        1: "Creatividad en la Ilustración Digital | Ilustración Infantil e Imaginario | Herramientas Básicas del Dibujo | "
           "Dibujo y Naturaleza | Introducción al Color | Forma y Color en la Ilustración | Creación Digital | "
           "Experimentación en la Edición Digital | Estética del Arte | Semiótica de la Ilustración | "
           "Comunicación y Medios Digitales | Comunicación y Contenidos Digitales",
        2: "Creación de Personajes en la Ilustración Juvenil | Ilustración Fantástica y Literatura | Dibujo Experimental | "
           "Dibujo de Paisajes Urbanos | Creatividad y Color Aplicado | Experimentación Gráfica | Producción de la Imagen Digital | "
           "Postproducción Digital | Gestión y Marca Personal I | Gestión y Marca Personal II | Ética y Derechos Humanos",
        3: "Sketchbook Ilustrado | Ilustración de Flora | Anatomía del Rostro | Proporción y Estructura de la Figura Humana | "
           "Paleta Creativa Digital | Color y Fauna Nativa | Retoque Digital Avanzado | Edición de Piezas Digitales | "
           "Gestión y Emprendimiento I | Gestión y Emprendimiento II | Marketing Digital I | Marketing Digital II",
        4: "Ilustración y Animalario | Ilustración y Nuevas Tendencias | Diseño Creativo Publicitario | Ilustración Editorial | "
           "Portafolio Profesional"}),
}


def filas() -> list[list]:
    return [["CHL", "382", programa, "tecnicatura", (n + 1) // 2, f"semestre {n}", materia.strip(), BASE + archivo]
            for programa, (archivo, semestres) in PLANES.items() for n, materias in semestres.items() for materia in materias.split(" | ")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(COLUMNAS)
        w.writerows(filas())
    print(f"{len(filas())} materias, {len(PLANES)} carreras")


if __name__ == "__main__":
    main()
