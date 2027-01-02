"""Plans of the Universidad Católica Sedes Sapientiae (SUNEDU 71), copied by eye from the grid PDF of each career.

The PDFs its transparency page links (ucss.edu.pe/images/<faculty>/malla-curricular...) carry the heading as text and the grid as
a picture. Not copied: electives' slots, internships and the degree-work course. Spelling slips of the drawing are put right
("CIENIAS", "INTRODUCION", "ELÉTRICAS").

    python -m rumbo_scraper.paises.mallas_ucss_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises import planes

SITIO = "https://www.ucss.edu.pe/images/"

PLANES = {
    "Administración": ("fcec/malla-curricular/malla-curricular-administracion-fcec-ucss.pdf", {
        1: "Inglés I | Inglés II | Antropología Religiosa | Lengua: Comunicación Escrita Académica | Matemática 1 | Matemática Básica I | "
           "Actividades I | Introducción a las Ciencias Económicas y Administrativas",
        2: "Teología I | Redacción Académica | Contabilidad General | Economía | Matemática 2 | Administración General",
        3: "Inglés III | Teología II | Sistemas de Costos | Macroeconomía Básica | Análisis Matemático I | Estadística General | "
           "Informática para los Negocios",
        4: "Inglés IV | Microeconomía Básica | Estadística Aplicada | Matemática Financiera | Tendencias de la Administración | Marketing | "
           "Derecho Empresarial",
        5: "Inglés V | Inglés VI | Costos y Presupuestos | Gestión de Procesos Empresariales | Métodos Cuantitativos Empresariales | "
           "Administración Financiera | Derecho Laboral | Gestión del Talento Humano",
        6: "Inglés VII | Fundamentos Cristianos de la Economía y la Empresa | Metodología de la Investigación | Logística | "
           "Finanzas Corporativas | Gestión de Marketing | Formulación y Evaluación de Proyectos de Inversión",
        7: "Inglés VIII | Inglés IX | Sistemas de Gestión de la Calidad | Comportamiento Organizacional | Seguridad y Salud en el Trabajo | "
           "Investigación de Mercados",
        8: "Inglés X | Administración de Operaciones | Proyectos de Inversión – Plan de Negocios | Dirección Estratégica",
        9: "Seminario de Investigación I | Dirección Estratégica Avanzada",
        10: "Gerencia de Proyectos",
    }),
    "Ingeniería Civil": ("fi/malla-curricular-ingenieria-civil-fi-ucss.pdf", {
        1: "Actividades I | Lengua: Comunicación Escrita Académica | Matemática Básica de Ingeniería | Introducción a la Ingeniería Civil | "
           "Antropología Religiosa | Herramientas CAD para Ingeniería Civil | Inglés I",
        2: "Redacción Académica | Cálculo Diferencial | Química General | Teología I | Geometría Descriptiva | "
           "Dibujo de Ingeniería y Arquitectura | Inglés II",
        3: "Asertividad y Comunicación Efectiva | Cálculo Integral | Física 1 | Geología | Algorítmica 1 | Teología II | Topografía | "
           "Inglés III | Inglés IV",
        4: "Cálculo Multivariable | Física 2 | Materiales de Construcción | Estadística General | Estática | Diseño Vial 1 | "
           "Proyecto Arquitectónico con BIM | Inglés V",
        5: "Física 3 | Tecnología de la Construcción | Estadística Aplicada | Dinámica | Resistencia de Materiales | Diseño Vial 2 | Inglés VI",
        6: "Tecnología del Concreto | Costos y Presupuestos de Obras Civiles | Mecánica de Suelos I | Hidromecánica | Análisis Estructural I | "
           "Transporte y Sostenibilidad | Modelado BIM en Edificaciones | Inglés VII",
        7: "Mecánica de Suelos II | Concreto Armado 1 | Programación y Control de Obras con BIM | Ingeniería de Fluidos | "
           "Análisis Estructural II | Instalaciones Sanitarias y Eléctricas con BIM | Inglés VIII",
        8: "Pavimentos | Diseño y Construcción en Acero | Supervisión y Gerencia de Proyectos | Metodología de la Investigación FI | "
           "Hidrología y Meteorología | Ingeniería Antisísmica | Seguridad y Salud en el Trabajo | Inglés IX",
        9: "Desarrollo Sostenible de Construcciones | Seminario de Investigación 1 Ingeniería Civil | "
           "Abastecimiento de Agua y Alcantarillado | Recursos Hídricos | Inglés X",
        10: "BIM Management | Sistemas de Gestión Ambiental | Puentes y Obras de Arte | Ética Profesional y Normatividad en Construcción | "
            "Gerencia de Proyectos",
    }),
    "Derecho": ("fdcp/malla-curricular-derecho-fdcp-ucss.pdf", {
        1: "Introducción a la Filosofía | Matemática Básica I | Axiología | Introducción al Derecho I | "
           "Lengua: Comunicación Escrita Académica | Antropología Religiosa | Inglés I",
        2: "Cultura y Sociedad | Lógica Jurídica | Psicología y Derecho | Introducción al Derecho II | Redacción Académica | Teología I | Inglés II",
        3: "Sociología y Derecho | Derecho Constitucional I | Derecho Penal I | Derecho Civil I: Título Preliminar y Personas | "
           "Sistema Romano-Germánico y Sistema Anglosajón | Teología II | Inglés III",
        4: "Teoría General del Proceso | Derecho Constitucional II | Derecho Penal II | Derecho Civil II: Acto Jurídico | "
           "Metodología de la Investigación FDCP | Doctrina Social de la Iglesia | Inglés IV",
        5: "Derecho Procesal Civil I | Derecho Administrativo I | Derecho Procesal Penal | Derecho Civil III: Familia | "
           "Medios Alternativos de Resolución de Conflictos | Economía General | Inglés V",
        6: "Derecho Procesal Civil II | Derecho Administrativo II | Derecho Comercial I: Instituciones | Derecho Civil IV: Reales | "
           "Derecho Laboral General | Derecho Procesal Constitucional | Inglés VI",
        7: "Derecho Tributario I | Derecho Comercial II: Sociedades | Derecho Civil V: Obligaciones | Derecho Laboral Especial | "
           "Defensa y Argumentación Jurídica | Inglés VII",
        8: "Derecho Tributario II | Derecho Comercial III: Títulos Valores | Derecho Civil VII: Contratos | Derecho Internacional Público | "
           "Filosofía del Derecho | Inglés VIII",
        9: "Derecho Civil VI: Sucesiones | Derecho Procesal Laboral | Derecho Civil VIII: Contratos Típicos | "
           "Derecho Internacional Privado | Deontología Jurídica | Inglés IX",
        10: "Derecho Notarial y Registral | Derecho Civil IX: Responsabilidad Civil | Derechos Humanos | "
            "Seminario de Investigación Jurídica | Inglés X",
        11: "Derecho Canónico | Garantías Reales y Comerciales | Derecho Ambiental | Investigación Jurídica I",
        12: "Legislación Municipal y Regional | Derecho Bancario y de Seguros | Derechos de la Persona con Discapacidad",
    }),
}


def filas() -> list[list]:
    return [["PER", "71", programa, "grado", (ciclo + 1) // 2, f"ciclo {ciclo}", materia.strip(), SITIO + archivo]
            for programa, (archivo, ciclos) in PLANES.items() for ciclo, texto in ciclos.items() for materia in texto.split("|")]


if __name__ == "__main__":
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(filas())
    print(len(filas()), "materias,", len(PLANES), "carreras")
