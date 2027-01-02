"""Uruguay: UdelaR's technologist degrees, the Arts technicature, food engineering and the agribusiness economics degree, copied from their grids.

Credits are checked where the document prints them by semester ("+n" are electives); optional units are left out. "Cálculo I/A"
and "I/B" are the same course as "Cálculo I" split in two, so only the latter is taken. Cartografía's and Madera's subjects come by
area, with no semester; Madera's are the compulsory ones. Tacuarembó's two technicatures (Desarrollo Regional Sustentable, Operador
de Alimentos) are copied without their optional units, printed in blue in the first one's grid, nor the internship. Operador de
Alimentos: the names are the plan's and the year is the one in which the centre's 2026 schedule teaches them.

Usage: python -m rumbo_scraper.paises.mallas_udelar_tecnologos OUT.tsv"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_uruguay_copiadas import UDELAR, materias

FING = "https://www.fing.edu.uy/sites/default/files/"
FCEA = "https://fcea.udelar.edu.uy/ensenanza/carreras-en-centros-universitarios-regionales/"
TALLER = "Taller de Libre Orientación Estético Pedagógica y Área de las Técnicas y Medios Expresivos"
CARNES = "Procesos Agroindustriales de Producción de Carnes"

# (programme, level, address, [credits of each semester] or None, [block of each semester])
CARRERAS = [
    ("Tecnólogo Cárnico", "tecnicatura", FING + "Tecn%C3%B3logo%20C%C3%A1rnico%20Plan%20de%20Estudios.pdf", [35, 38, 37, 34, 30, 15], [
        f"Matemática 9|Química 6|Física 6|{CARNES} 1 14",
        f"Microbiología general 8|Anatomía y Fisiología 8|Bioquímica 8|{CARNES} 2 14",
        f"{CARNES} 3 14|Calidad Sanitaria, organoléptica y nutricional 1 15|Estadística 6|Economía y gestión empresarial 2",
        f"{CARNES} 4 14|Calidad Sanitaria, organoléptica y nutricional 2 15|Gestión de Recursos Humanos 2|Legislación Laboral 3",
        "Inocuidad, Sistemas de Gestión de Calidad y Medio Ambiente 15|Seguridad industrial 15", "Trabajo Final 15"]),
    ("Tecnólogo Minero", "tecnicatura", FING + "Plan_Estudios_Tec_Minero.pdf", None, [
        "Introducción a la Universidad|Cálculo|Geología Básica I|Química I",
        "Geometría|Física Mecánica|Geología Básica II|Cartografía y Topografía",
        "Descripción de Rocas y Minerales|Perforaciones y Cateos|Explosivos y voladuras",
        "Métodos de Prospección|Geoquímica aplicada|Recursos Minerales",
        "Maquinaria de Minas|Explotación de Yacimientos|Inglés Técnico|Beneficiación",
        "Geología del Uruguay|Derecho Minero|Seguridad e Higiene|Pasantía"]),
    # the plan prints "IV" both in the fourth and in the fifth semester
    ("Tecnicatura en Artes - Plásticas y Visuales", "tecnicatura",
     "https://www.artes.udelar.edu.uy/wp-content/uploads/2023/09/PlandeEstudios_TecnicaturaArtesPlsticasyVisuales_CUR.pdf", [40] * 6, [
         "Estética y Percepción I 38|Introducción a la Universidad 2", f"Estética y Percepción II 30|{TALLER} I 10",
         f"Estética y Percepción III 20|{TALLER} II 15|+5", f"Estética y Percepción IV 20|{TALLER} IV 15|+5",
         f"Estética y Percepción V 10|{TALLER} IV 30",
         f"{TALLER} V 15|Seminario-Taller de Educación artística 15|Proyecto de egreso 10"]),
    # names as the grid abbreviates them; of the units with alternatives, the first one
    ("Ingeniería de Alimentos", "grado", FING + "Curricula%20Sugerida%20IA%20con%20%20%20%20%20%20Matem%C3%A1ticas%20y%20F%C3%ADsicas"
     "%20de%20FI.pdf", None, [
         "Cálculo Dif. e Int. en una Variable|Geometría y Algebra Lineal 1|Física 1|Química General 1|Prevenc. de Riesgos en el Lab.|"
         "Intro. a las Cienc. Biológicas 1",
         "Cálculo Dif. e Int. en Varias Variables|Geometría y Algebra Lineal 2|Física 2|Química General 2|Economía",
         "Cálculo Vectorial|Física 3|Probabilidad y Estadística|Matemática 06|Química Orgánica 101|Química Analítica 1",
         "Química Orgánica 102|Química Analítica 2|Fisicoquímica 101|Int. a las Ecuaciones Diferenciales|"
         "Int. a la Ing. Química y de Procesos",
         "Fisicoquímica 103|Química Orgánica 103|Fenóm. de Transp. en Ing. de Proc.|Termodinám. Aplic. a Ing. de Proc.|"
         "Física Experimental 1|Bioquímica",
         "Fluidodinámica|Transf. de Calor y Masa 1|Microbiología General|Química de Alimentos",
         "Ing. de las Reacc. Químicas 1|Microbiología Alimentaria|Transf. de Calor y Masa 2|Análisis de Alimentos",
         "Control de Calidad|Nutrición Aplicada a la Ing. de Alim.|Higiene y Seguridad de Alimentos|"
         "Laboratorio de Qca. de Alimentos|Toxicología Alimentaria|Higiene y Serv. de Plantas Proc. Alim.",
         "Pasantía-Trabajo Práct. de Grado|Proyecto Industrial 1|Gestión de Calidad|Ingeniería Bioquímica",
         "Proyecto Industrial 2|Legislación Alimentaria"]),
    ("Tecnólogo en Administración y Contabilidad", "tecnicatura", FCEA + "10191-tecnologo-en-administracion-y-contabilidad-tac.html",
     None, ["Administración y Gestión de las Organizaciones I|Conceptos Contables|Introducción a la Microeconomía|Cálculo I",
            "Administración y Gestión de las Organizaciones II|Contabilidad General I|Derecho Civil|Matemática Financiera TAC",
            "Procesos y Sistemas de Información|Contabilidad General II|Derecho Tributario",
            "Tributaria I|Legislación Laboral y seguridad social|Administración de Recursos Humanos|Taller",
            "Tributaria II|Proyecto|Derecho Comercial"]),
    ("Licenciatura en Economía Agrícola y Gestión de Agronegocios", "grado",
     FCEA + "6743-licenciatura-en-economia-agricola-y-gestion-de-agronegocios.html", None, [
         "Administración y Gestión de las organizaciones I|Conceptos Contables|Introducción a la Microeconomía|Cálculo I",
         "Administración y Gestión de las organizaciones II|Contabilidad General I|Competitividad y Entorno Empresarial|Estadística I",
         "Introducción a los sistemas de producción agropecuarios. Empresas agropecuarias|Macroeconomía I|"
         "Comunicación Organizacional y Estrategia de Medios|Contabilidad General II|Geometría y Álgebra Lineal",
         "Cálculo II|Estadística II|Formulación y evaluación de proyectos agropecuarios|"
         "Principales desafíos de las cadenas agroindustriales|Matemática Financiera TAC",
         "Introducción a la economía de los recursos naturales|Gestión de proyectos agropecuarios y agroindustriales|"
         "Costos para la gestión",
         "Econometría Aplicada|Microeconomía I|Contabilidad Gerencial", "Economía Ecológica",
         "Cadena de valor y análisis de políticas agropecuarias|"
         "Taller de Contabilidad y Tributación aplicado al Sector Agropecuario|"
         "Métodos Cuantitativos en Decisiones Gerenciales|Modelos Dinámicos y Computacionales en Economía"]),
]
# (programme, address, [credits of each area] or None, [block of each area])
POR_AREA = [
    ("Tecnólogo en Cartografía", FING + "Tecnologo_Cartograf%C3%ADa.pdf", None, [
        "Matemática I|Matemática II|Estadística y Geoestadística",
        "Introducción a la Geodesia y sistemas de posicionamiento Global|Cartografía Matemática",
        "Territorio: Dimensiones Físicas y Sociales y su representación espacial|"
        "Evaluación de Recursos Naturales y Evaluación de Impacto ambiental",
        "Captura de Datos por percepción remota|Sistemas de Información Geográficas|Producción Cartográfica",
        "Taller de Informática|Taller de CAD|Taller de SIG", "Pasantía|Proyecto"]),
    ("Tecnólogo en Madera", FING + "Plan_Tec_Madera.pdf", [94, 65, 34], [
        "Matemática I 7|Matemática II 8|Estadística y Control de Procesos 7|Física I 7|Física II 8|"
        "Materiales- Características y Utilización 7|Propiedades Físicas y Mecánicas de la Madera 5|Botánica de Leñosas 7|"
        "Anatomía de la Madera 7|Química Orgánica 5|Química de la Madera 7|Fase Agraria del Complejo Forestal 5|"
        "Silvicultura de Especies Maderables 5|Mensura 9",
        "Complejos Foresto-industriales 5|Aserrado-Procesos de Corte en Madera 7|Nociones de Circuitos y Máquinas Eléctricas 5|"
        "Secado I 9|Secado II 6|Seguridad Laboral 7|Administracion y Costos 8|Sistemas Integrados de Gestión I 8|"
        "Gestión de Personal 5|Relaciones Laborales 5",
        "Taller I - Comunicación 3|Taller II - Debate y Argumentación 3|Taller III - Metodología Científica 3|"
        "Pasantía o Proyecto 25"]),
]

CUT = "https://www.tacuarembo.udelar.edu.uy/wp-content/uploads/"
CARRERAS.append(("Tecnicatura en Desarrollo Regional Sustentable", "tecnicatura",
                 CUT + "2023/12/Malla-TED_-cambios-abril-2023-2-3.pdf", None, [
                     "Introducción a los Problemas del Desarrollo|Metodología de la Investigación Social|"
                     "Comprensión y producción de textos académicos",
                     "Introducción a la Economía|Estadística Social|Estado, Desarrollo y PPPP",
                     "Sociedad y Ambiente|Introducción a la Economía de los RRNN|Bases Teóricas del concepto de Desarrollo|"
                     "Desarrollo Político del Territorio|Ciencia, Tecnología, Innovación y Desarrollo",
                     "Enfoques participativos en torno a los problemas del desarrollo|Desarrollo Territorial Endógeno|"
                     "Objeto y Mét. de estudios y la acción para el desarrollo|Planificación Estratégica|"
                     "Sistema Internacional, Gobernanza y Cooperación para el Desarrollo|Problemas de Población y Desarrollo Local",
                     "Experiencias Históricas del Desarrollo|Formulación y Evaluación de Proyectos|"
                     "Metodología de la intervención técnica en el medio rural|Indicadores de Desarrollo",
                     "Gestión de la Innovación para la Inclusión social y el desarrollo local|"
                     "Taller: Instrumentos de Gestión para el Desarrollo"]))
GESTION = "Gestión del operador de alimentos en los diferentes contextos de acción"
ALIMENTOS = {  # {year: subjects}
    1: ["Aparatos y Sistemas", "Nutrición humana y estado nutricional", "Dimensión psico-social de la salud", "Calidad Alimentaria",
        "Conducta alimentaria", "Alimentación en colectividades sanas y situación de enfermedad", GESTION + " I",
        "Microbiología en la naturaleza y los alimentos"],
    2: [GESTION + " II", "Servicio de comidas para colectividades sanas", "Servicio de comidas en instituciones de asistencia médica",
        "Atención en hotelería y restaurantes", "Marketing en la oferta de productos", "Taller de Atención al Usuario",
        "Taller de Herramientas para la Inserción Laboral"]}


def comprobar(programa: str, declarados: list[int] | None, bloques: list[str]) -> list[tuple[list[str], float]]:
    leidos = [materias(b, declarados is not None) for b in bloques]
    sumas = [s for _, s in leidos]
    if declarados is not None and sumas != declarados:
        raise ValueError(f"{programa}: suma {sumas} y declara {declarados}")
    return leidos


def leer(programa: str, nivel: str, url: str, declarados: list[int] | None, semestres: list[str]) -> list[tuple]:
    leidos = comprobar(programa, declarados, semestres)
    return [("URY", UDELAR, programa, nivel, (k + 1) // 2, f"semestre {k}", n, url)
            for k, (nombres, _) in enumerate(leidos, 1) for n in nombres]


def filas() -> list[tuple]:
    return [f for c in CARRERAS for f in leer(*c)] + [
        ("URY", UDELAR, programa, "tecnicatura", "", "", n, url) for programa, url, declarados, areas in POR_AREA
        for nombres, _ in comprobar(programa, declarados, areas) for n in nombres] + [
        ("URY", UDELAR, "Tecnico Operador de Alimentos", "tecnicatura", anio, "", n, CUT + "2026/04/Plan-estudios-TOA.pdf")
        for anio, nombres in ALIMENTOS.items() for n in nombres]


def main() -> None:
    hechas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(hechas)
    print(len(hechas), "filas")


if __name__ == "__main__":
    main()
