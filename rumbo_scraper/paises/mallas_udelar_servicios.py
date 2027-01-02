"""Uruguay: degrees of UdelaR's Facultad de Artes, Facultad de Odontología, ISEF and CURE, copied from the plan or grid each
one publishes.

- Artes: yearly units with credits; each plan adds up to what it declares ("+n" are electives). The modules listed inside
  "Taller Paralelo" are its contents, not subjects. The same workshop runs in years 4, 5 and 6.
- Odontología: the 2026 grid, which prints no credits; "anual" are the units that span both semesters.
- Educación Física: only the common trunk, which the page tells apart by colour; each option adds its own units.
- Turismo: the compulsory units, which the plan groups by module and not by year.

Usage: python -m rumbo_scraper.paises.mallas_udelar_servicios OUT.tsv"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_uruguay_copiadas import UDELAR, materias

ARTES = "https://www.artes.udelar.edu.uy/wp-content/uploads/"
TLOEP = "Taller Paralelo de Libre Orientación Estético Pedagógica"
TRES_ANIOS = ["Taller de los fenómenos de la percepción y lenguajes 55", "Seminario Taller de la Estéticas I 55",
              "Seminario Taller de la Estéticas II 55"]
LICENCIATURA = TRES_ANIOS + [f"{TLOEP} 50|Seminario de las Estéticas III 5", f"{TLOEP} 50|Seminario de las Estéticas III 5",
                             f"{TLOEP} 30|Seminario de las Estéticas III 5|Trabajo Final de Egreso 20"]

# (programme, level, address, credits declared, [block of each year])
ANUALES = [(f"Licenciatura en Artes - {p}", "grado", f"{ARTES}2023/09/Plan_Estudios_{a}.pdf", 330, LICENCIATURA) for p, a in (
    ("Cerámica", "CERAMICA"), ("Dibujo y Pintura", "DIBUJO_Y_PINTURA"), ("Diseño Gráfico", "DISEO_GRAFICO"),
    ("Escultura y Volumen en el Espacio", "ESCULTURA_Y_VOLUMEN"), ("Fotografía", "FOTOGRAFIA"))] + [
    ("Licenciatura en Arte Digital y Electrónico", "grado", ARTES + "2023/07/Plan_de_Estudios_Lic_en_Arte_Digital_y_Electronico.pdf",
     480, ["Taller de los Fenómenos de la Percepción y Lenguajes 65|+15", "Seminario - Taller de la Estéticas I 65|+15",
           "Seminario - Taller de la Estéticas II 65|+15",
           f"Seminario-Taller de las Estéticas III 5|{TLOEP} 30|Área de los Lenguajes Computarizados 30|+15",
           f"Seminario-Taller de las Estéticas III 5|{TLOEP} 30|Área de Lenguajes Computarizados 30|+15",
           f"Seminario de las Estéticas III 5|{TLOEP} 25|Área de Lenguajes Computarizados 30|"
           "Trabajo final de egreso vinculado a los lenguajes estudiados 20"])]

# (programme, level, address, credits declared or None, [block of each semester]); without credits when None
SEMESTRALES = [
    ("Tecnicatura en Tecnologías de la Imagen Fotográfica", "tecnicatura",
     ARTES + "2023/09/PLAN_DE_ESTUDIOS_TECNICATURA_FOTOGRAFIA_web_v.2.pdf", 240, [
         "Introducción a la Universidad 2|Estética y Percepción I 38",
         "Estética y Percepción II 30|Fotografía I 5|T.L.O.E.P. I 5",
         "Estética y Percepción III 20|Fotografía II 10|T.L.O.E.P. II 5|+5",
         "Estética y Percepción IV 20|Fotografía III 10|T.L.O.E.P. III 5|+5",
         "Estética y Percepción V 10|Fotografía IV 25|T.L.O.E.P. IV 5",
         "Fotografía V 15|T.L.O.E.P. V 5|Seminario de educación artística 15|Trabajo Final de Egreso 5"]),
    ("Licenciatura en Danza Contemporánea", "grado",
     ARTES + "2024/06/Licenciatura_Danza_Contemporanea_Plan_de_Estudios_v2.pdf", None, [
         "Danza I: Prácticas sensoperceptivas|Teoria de la danza I: Introducción|Fundamentos anatomo fisiológicos|Danza y Sociedad",
         "Danza II: Cuerpo-Espacio-Tiempo|Teoría de la danza II: Abordaje Histórico - Teoríco|"
         "Met. de la inv. I: Introducción al campo de inv en danza|Educación artística",
         "Arte y enunciados estéticos I|Met. de la inv. II: Formas académicas de la investigacion|"
         "Danza III: Metodologías de la composición|Aproximaciones teóricas al cuerpo|Análisis e investigación del movimiento",
         "Arte y enunciados estéticos II|Met. de la inv. III: investigación textual- escénica|Danza IV - Composición por talleres|"
         "Estudios contemporáneos del cuerpo|Gestión y Curaduría",
         "Danza V: investigación coreográfica c/semiótica aplicada|Seminarios teórico - analíticos|Performance|Políticas culturales",
         "Diseño Integrado|Seminario de investigación|Danza VI: investigación coreográfica c/dramaturgia aplicada|"
         "Teoría de la Educación del Cuerpo",
         "Espacio Sonoro|Ante proyecto", "Cuerpo y Cultura Visual|Proyecto Realización"]),
    ("Licenciatura en Educación Física", "grado", "https://isef.udelar.edu.uy/ensenanza/licenciatura-en-educacion-fisica/", None, [
        "Teoría de la Educación|Teoría de la Educación Física|Fundamentos Generales de las Ciencias Humanas|"
        "Fundamentos Anátomo-Fisiológicos|Teoría del Aprendizaje y el Sujeto",
        "Teoría de la Enseñanza|Teoría y Práctica del Deporte|Educación Física y Salud I|Gimnasia I|Juego y Prácticas Lúdicas I",
        "Educación Física y Salud II|Deportes Colectivos I|Ritmo y Danza|Recreación|Fisiología del Ejercicio",
        "Planificación, Metodología y Evaluación|Deportes Individuales|Gimnasia II|Vida en la Naturaleza y Campamento I|"
        "Historia de la Educación Física|Fundamentos del Movimiento Humano",
        "Teoría del Entrenamiento|Deportes Colectivos II|Técnicas Corporales I|Iniciación a la investigación|"
        "Práctica Profesional I Sistema Educativo",
        "Natación I|Deportes Colectivos III|Teoría de la Educación del Cuerpo|Educación Física Adaptada I",
        "Práctica Profesional II Comunitaria|Seminario", ""]),
    # "Deporte I" to "IV" are the chosen sport: volleyball, handball, artistic gymnastics or triathlon
    ("Tecnicatura en Deportes", "tecnicatura", "https://isef.udelar.edu.uy/tecnicatura-en-deporte/", None, [
        "Deporte I|Fundamentos Anátomo Fisiológicos|Aspectos psicológicos y aprendizaje en el deporte|Práctica pre Profesional 1",
        "Deporte II|Teoría y práctica del deporte|Fisiología del ejercicio|Introducción a la didáctica del deporte",
        "Deporte III|Historia del deporte|Teoría del entrenamiento|Motricidad Deportiva|Práctica pre Profesional 2",
        "Deporte IV|Ejercicio profesional y producción de conocimiento en el deporte|"
        "Entrenamiento específico de la modalidad deportiva"]),
]

ODONTOLOGIA = [
    (1, "anual", "Salud Colectiva 1 - Salud y Prevención"),
    (1, "semestre 1", "BBO 1 Anatomía|BBO 1 Bioquímica- Fisiología|BBO 1 Histología"),
    (1, "semestre 2", "BBO 2 Anatomía|BBO 2 Bioquímica|BBO 2 Histología|Materiales Dentales 1"),
    (2, "semestre 3", "BBO3 - Biología Celular y Sistema Neuroendocrino|Iniciación a la Investigación|Materiales Dentales 2"),
    (2, "semestre 4", "BBO4 - Sistema Estomatognático y Sistemas Generales|Microbiología 1|"
                      "Fisiopatología General - Imagenología Básica"),
    (2, "anual", "Práctica Preclínica y Clínica Integrada Preventiva|Introducción a la Prostodoncia y Oclusión"),
    (3, "semestre 5", "Semiología y Clínica Estomatológica 1|Microbiología 2"),
    (3, "semestre 6", "Semiología y Clínica Estomatológica 2"),
    (3, "anual", "Clínica - Cirugía Bucomaxilofacial 1|Farmacología y Terapéutica|Clínica Integrada Restauradora|"
                 "Clínica de Prostodoncia Removible 1|Pasantía en Comunidad|Salud Colectiva 2 - Epidemiología y Ciencias Sociales"),
    (4, "anual", "Clínica - Cirugía Bucomaxilofacial 2|Clínica Terapéutica Periodontal|Clínica Terapéutica Endodóntica|"
                 "Clínica Restauradora|Clínica de Prostodoncia Removible 2"),
    (5, "anual", "Clínica - Cirugía Bucomaxilofacial 3|Clínica Pediátrica|Clínica Ortodoncia|Clínica de Prostodoncia Fija|"
                 "Pasantía en Servicios|Salud Colectiva 3 - Sistema de Salud y Gestión de Servicios"),
    (6, "anual", "Trabajo Final de Carrera|Pasantía Pre-Profesional")]

# compulsory credits of each module, and the thesis
TURISMO = [(41, "Introducción a la Economía 13|Introducción al Turismo 13|Geografía Turística 13|Introducción a la Universidad 2"),
           (18, "Comprensión Lectora Inglés I 6|Comprensión Lectora Portugués 6|Comprensión Lectora Inglés II 6"),
           (26, "Administración General 13|Metodología de la Investigación en Ciencias Sociales 13"),
           (39, "Antropología del Turismo 13|Sociología del Turismo 13|Teoría del Turismo 13"),
           (39, "Marketing Turístico 13|Planificación Turística 13|Organizaciones Turísticas 13"),
           (46, "Seminario 13|Taller de investigación 13|Proyectos Turísticos 8|Prácticas profesionales 12"), (30, "Tesina 30")]


def comprobar(programa: str, declarados: float | None, suma: float) -> None:
    if declarados is not None and suma != declarados:
        raise ValueError(f"{programa}: suma {suma} y declara {declarados}")


def filas() -> list[tuple]:
    salida = []
    for programa, nivel, url, declarados, anios in ANUALES:
        leidos = [materias(b, True) for b in anios]
        comprobar(programa, declarados, sum(s for _, s in leidos))
        salida += [("URY", UDELAR, programa, nivel, a, "anual", n, url) for a, (nombres, _) in enumerate(leidos, 1) for n in nombres]
    for programa, nivel, url, declarados, semestres in SEMESTRALES:
        leidos = [materias(b, declarados is not None) if b else ([], 0) for b in semestres]
        comprobar(programa, declarados, sum(s for _, s in leidos))
        salida += [("URY", UDELAR, programa, nivel, (k + 1) // 2, f"semestre {k}", n, url)
                   for k, (nombres, _) in enumerate(leidos, 1) for n in nombres]
    odon = "https://odon.edu.uy/sitio/carrera-de-odontologia-plan-2026/"
    salida += [("URY", UDELAR, "Odontología", "grado", a, p, n, odon) for a, p, b in ODONTOLOGIA for n in b.split("|")]
    for declarados, bloque in TURISMO:
        nombres, suma = materias(bloque, True)
        comprobar("Licenciatura en Turismo", declarados, suma)
        salida += [("URY", UDELAR, "Licenciatura en Turismo", "grado", "", "", n,
                    "https://new.cure.edu.uy/wp-content/uploads/2021/12/Plan-de-Estudios-Licenciatura-en-Turismo1.pdf") for n in nombres]
    return salida


def main() -> None:
    hechas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(hechas)
    print(len(hechas), "filas")


if __name__ == "__main__":
    main()
