"""Uruguay: plans whose official source is a single short document with a layout of its own, copied here by hand with the
credits it prints, so that each block adds up to the total the document declares. "+n" are the credits of the block's
electives, which are not subjects. The loader still looks each name up in its document.

Usage: python -m rumbo_scraper.paises.mallas_uruguay_copiadas OUT.tsv"""
import csv
import sys

from rumbo_scraper.paises import planes

UDELAR, CLAEH = "universidad-de-la-republica", "universidad-claeh"
FDER = "https://www.fder.edu.uy/sites/default/files/"

ROMANOS = "I II III IV V VI VII VIII".split()

TRADUCTORADO = [  # each row of the document covers both semesters of the year
    (1, "anual", 80, "Idioma Español I y II 16|Lengua Extranjera I y II 16|Lingüística Aplicada I y II 12|Derecho Público I y II 12|"
                     "Herramientas Informáticas I y II 12|+12"),
    (2, "anual", 80, "Idioma Español III y IV 16|Lengua Extranjera III y IV 16|Derecho Privado I y II 12|Teoría e Historia I y II 16|"
                     "Derecho Procesal I y II 12|+8"),
    (3, "anual", 80, "Lengua Extranjera V y VI 12|Práctica Profesional I y II 20|Derecho Privado: Contratos y Obligaciones I y II 12|"
                     "Derecho Privado: Derecho Comercial I y II 12|Cultura de la Lengua Extranjera 12|+12"),
    (4, "anual", 80, "Lengua Extranjera VII y VIII 12|Práctica Profesional III y IV 24|Derecho Extranjero y Comparado I y II 12|"
                     "Interpretación Judicial 12|Derecho Penal 12|+8")]

# (institution, programme, level, address, [(year, period, credits declared or None, "subject credits|...")])
PLANES = [(UDELAR, f"Traductorado Público {x}", "grado", FDER + "2026-12/VF%20Plan%20de%20estudio%20Traductorado.pdf", TRADUCTORADO)
          for x in ("Alemán", "Francés", "Inglés", "Italiano", "Portugués")] + [
    (UDELAR, "Licenciatura en Relaciones Internacionales", "grado", FDER + "2021-09/Plan%20de%20Estudios%20RRII%202013_0.pdf", [
        # the document declares credits by area and cycle: 60 in the first, 87 in the second, 60 in the third
        (1, "semestre 1", 32, "Derechos Sociales 9|Principios de Derecho Constitucional y Teoría del Estado 9|Teoría General del Derecho 4|"
                              "Historia del Derecho 4|Introducción a las RRII 6"),
        (1, "semestre 2", 28, "Introducción a la Investigación 5|Nociones Fundamentales de Derecho Privado 6|"
                              "Economía: Conceptos fundamentales 6|Historia de las RRII 6|Taller de Metodología de la Investigación 5"),
        (2, "semestre 3", 29, "Estadísticas – Técnicas y Métodos 5|Derecho Internacional Público I 8|"
                              "Régimen Jurídico del Comercio Exterior I: Comercio Internacional 6|"
                              "Comercio Internacional: Teoría y Políticas Comerciales 6|Organización Empresarial 4"),
        (2, "semestre 4", 24, "Régimen Jurídico del Comercio Exterior II: Derecho Aduanero 6|Organización Internacional del Comercio 4|"
                              "Historia de las RRII en América 10|Estadística Aplicada 4"),
        (3, "semestre 5", 34, "Derecho Internacional Privado I 8|Comercialización Internacional 6|Teoría de las RRII 1 10|"
                              "Práctica de Comercio Exterior 5|Taller de Técnicas de Investigación 5"),
        (3, "semestre 6", 28, "Derecho Internacional Público II 7|Derecho Internacional Privado II 6|Finanzas Internacionales 6|"
                              "Teoría de las RRII 2 4|Técnicas de Negociación 5"),
        (4, "semestre 7", 21, "Derecho Diplomático y Consular 6|Economía Mundial y las RRII 6|Laboratorio de Cooperación 5|"
                              "Competitividad Internacional 4"),
        (4, "semestre 8", 11, "Funciones Universitarias: Enseñanza, Extensión e Investigación 3|Política Exterior Uruguaya 4|"
                              "Análisis de la Coyuntura Internacional 4")]),
    (UDELAR, "Licenciatura en Biotecnología", "grado",
     "https://www.fq.edu.uy/sites/default/files/carreras/licenciatura-biotecnologia-trayectoria-fq-2026.pdf", [
        (1, "semestre 1", 26, "Matemática A 10|Qca. General I 7|Int. Ciencias Biológicas I 5|Prevención de riesgos en el lab. 4"),
        (1, "semestre 2", 42, "Matemática B 6|Matemática C 8|Qca. General II 8|Int. Ciencias Biológicas II 5|"
                              "Introducción a la Biotecnología 8|Física 101 7"),
        (2, "semestre 3", 42, "Biología Celular 11|Física 102 7|Qca. Orgánica 101 11|Qca. Analítica I 10|Introducción al diseño experimental 3"),
        (2, "semestre 4", 48, "Qca. Orgánica 102 6|Qca. Analítica II 7|Fisicoquímica 102 13|"
                              "Introducción al Análisis Multivariado utilizando el software R 3|Sistemas de gestión 4|+15"),
        # it prints 40, but its rows add up to 50, and only with 50 do the eight semesters make the degree's 360
        (3, "semestre 5", 50, "Bioquímica Op II 10|Laboratorio de Bioquímica 5|Fundamentos de ingeniería de bioprocesos 12|"
                              "Gestión tecnológica 4|Laboratorio de Qca. Orgánica 5|+14"),
        (3, "semestre 6", 50, "Microbiología General 6|Laboratorio de Análisis Microbiológico 6|Biología Molecular 11|Inmunología I 5|"
                              "Bases jurídicas de la empresa 6|+16"),
        (4, "semestre 7", 46, "Inmunología II 7|Procesos de separación y purificación 10|Calidad aplicada al Laboratorio 3|+26"),
        (4, "semestre 8", 56, "Ingeniería de Bioprocesos 10|Laboratorio de Bioprocesos 10|Legislación y propiedad intelectual 6|"
                              "Trabajo final de grado 30")]),
    (UDELAR, "Corrección de Estilo", "grado",
     "https://fhce.edu.uy/wp-content/uploads/2026/07/pdf-Malla-por-semestre-TUCE-feb-2025.pdf", [
        (1, "semestre 1", 46, "Introducción a la Vida Universitaria 2|Introducción a la Gramática del Español 9|"
                              "Informática Aplicada a la Corrección de Estilo 8|Instrumentos y Recursos del Corrector de Estilo 13|"
                              "Lectura y Escritura en Contextos Académicos 8|+6"),
        (1, "semestre 2", 47, "Gramática del Español I 13|Taller I 16|+18"),
        (2, "semestre 3", 55, "Producción Editorial 8|Sintaxis (Oración simple) 9|Taller II 16|Comprensión lectora de lengua extranjera 8|+14"),
        (2, "semestre 4", 45, "Sintaxis (Oración subordinada) 7|Sociolingüística 13|Pasantía e informe 15|+10")]),
    (UDELAR, "Tecnólogo en Informática", "tecnicatura", "https://www.fing.edu.uy/sites/default/files/plan_tecnologo_informatico.pdf", [
        (1, "semestre 1", None, "Principios de Programación|Arquitectura de Computadoras|Matemática Discreta y Lógica 1|Matemáticas"),
        (1, "semestre 2", None, "Estructuras de Datos y Algoritmos|Sistemas Operativos|Matemática Discreta y Lógica 2|Base de Datos 1"),
        (2, "semestre 3", None, "Programación Avanzada|Redes de Computadoras|Base de Datos 2"),
        (2, "semestre 4", None, "Programación de Aplicaciones|Administración de Infraestructuras|Ingeniería de Software"),
        (3, "semestre 5", None, "Pasantía Laboral"),
        (3, "semestre 6", None, "Proyecto")]),
    (CLAEH, "Medicina", "grado", "https://universidad.claeh.edu.uy/medicina/medicina-plan-de-estudios/", [
        (1, "", None, "Humanismo Médico 1|Introducción a Ciencias de la Salud|Ciencias Básicas 1|Ciencias Básicas 2|Técnicas Básicas 1|"
                      "Comunicación 1|Aprendizaje Integrado de Evidencia y Metodología 1"),
        (2, "", None, "Humanismo Médico 2|Salud Pública 2|Estructura y Función 1|Estructura y Función 2|Estructura y Función 3|"
                      "Estructura y Función 4|Técnicas Básicas 2|Aprendizaje Integrado de Evidencia y Metodología 2|Comunicación 2"),
        (3, "", None, "Humanismo Médico 3|Salud Pública 3|Nutrición|Agresión y Respuesta 1|Agresión y Respuesta 2|Agresión y Respuesta 3|"
                      "Técnicas Básicas 3|Aprendizaje Integrado de Evidencia y Metodología 3|Comunicación 3|PINE 1|Toxicología|Farmacología"),
        (4, "", None, "Humanismo Médico 4|Enfermedades Médicas y Quirúrgicas Prevalentes|"
                      "Aprendizaje Integrado de Evidencia y Metodología 4|PINE 2"),
        (5, "", None, "Medicina Legal|Ginecotología|Pediatría|Trauma y Emergencias|Especialidades Médico-quirúrgicas|Psiquiatría|Medicina Crítica"),
        (6, "", None, "Internado obligatorio")]),
    (CLAEH, "Licenciatura en Medicina Transfusional", "grado", "https://universidad.claeh.edu.uy/medicina/lmt-plan-de-estudios/", [
        (1, "", None, "Bioética|Salud Pública|Bioquímica|Genética|Biología celular|Histología|Anatomía|Fisiología|"
                      "Punción venosa y promoción de la donación|Aprendizaje integrado de evidencia y metodología (AIEM) I"),
        (2, "", None, "Farmacología|Hematología|Inmunología|Donación de sangre y preparación de hemocomponentes|Humanismo médico I|"
                      "Aprendizaje integrado de evidencia y metodología (AIEM) II"),
        (3, "", None, "Fisiopatología|Microbiología y parasitología|Inmunohematología y serología|Biología molecular|Humanismo médico II|"
                      "Aprendizaje integrado de evidencia y metodología (AIEM) III"),
        (4, "", None, "Terapia transfusional, aféresis y terapias celulares|Internado|Trabajo final")]),
    (CLAEH, "Licenciatura en Fonoaudiología", "grado", "https://universidad.claeh.edu.uy/medicina/fonaudilologia-plan-de-estudios/", [
        (1, "", None, "Ciencias básicas de la salud|Anatomía general|Historia y filosofía de la ciencia|Voz I|Pedagogía|"
                      "Construcción del rol terapéutico: teatro|Neurodesarrollo|Audiología I|Introducción a la lingüística|"
                      "Taller de lectura y escritura académica|Adquisición del lenguaje y del habla|Antropología general|"
                      "Práctica integral I: Observación de parámetros normales de voz, audiología y lenguaje|Lenguaje I|Voz II"),
        (2, "", None, "Técnicas de evaluación y diagnóstico fonoaudiológico con orientación neurolinguística|Audiología II|"
                      "Dominios de las infancias y adolescencias|Lingüística I: Psicolingüística y adquisición del lenguaje|"
                      "Neuropsicología I|Metodología de la investigación I|"
                      "Práctica integral II: Aproximación a las técnicas de evaluación y diagnóstico en voz, audiología y lenguaje|"
                      "Construcción del rol terapéutico: voz|Psicología I: Encuadre terapéutico|Audiología III|Habla I|"
                      "Lingüística II: Sociolingüística y el lenguaje en su contexto sociocultural|"
                      "Dominios de la adultez: construcción sociohistórica de los dominios de la adultez en Uruguay|Voz III|"
                      "Humanismo médico|Juego, dibujo y escritura|Práctica integral III: Observación clínica y aplicación de pruebas "
                      "estandarizadas, elaboración de informes y estrategias de tratamiento|Taller de creación de insumos I"),
        (3, "", None, "Fonoestomatología I|Habla II|Audiología IV|Neuropsicología II: Adultos|Lenguaje II|"
                      "Psicología II: Psicología evolutiva|Construcción del rol terapéutico: juego y teatro|"
                      "Práctica integral IV: Elaboración y planificación del abordaje fonoaudiológico|Psicología III: Psicopatología|"
                      "Fonoestomatología II|Dificultad de aprendizaje|Sexualidades, identidades y voz|Metodología de la investigación II|"
                      "Lingüística III: Análisis del discurso. El lenguaje como práctica social|"
                      "Práctica integral V: Elaboración y planificación del abordaje fonoaudiológico|"
                      "Taller de investigación y creación de insumos"),
        (4, "", None, "Internado (voz, estomatología, lenguaje, audiología)|Taller de elaboración de trabajo final de grado|"
                      "Trabajo final de grado")]),
    (UDELAR, "Licenciatura en Artes - Artes Plásticas y Visuales", "grado",
     "https://www.artes.udelar.edu.uy/wp-content/uploads/2023/09/Plan_Licenciatura-en-Artes-Plasticas-y-Visuales.pdf", [
        (1, "anual", 55, "Taller de los fenómenos de la percepción y lenguajes 55"),
        (2, "anual", 55, "Seminario Taller de la Estéticas I 55"),
        (3, "anual", 55, "Seminario Taller de la Estéticas II 55"),
        # years 4 to 6 are 165 credits: the seminar runs through the three of them, the workshop is 50 + 50 + 30
        (4, "anual", 145, "Seminario de las Estéticas III 15|Taller Paralelo de Libre Orientación Estético Pedagógica 130"),
        (6, "anual", 20, "Trabajo Final de Egreso 20")])] + [
    # one plan for both titles: "Instrumento / Dirección Coral", and choral practice instead of teaching practice for choirs
    (UDELAR, programa, "tecnicatura", "https://www.artes.udelar.edu.uy/carrera/tecnicaturas-instituto-de-musica-salto/",
     [((n + 1) // 2, f"semestre {n}", None, f"{propia} {r}|Lectoescritura {r}|" + (
         f"Práctica Coral {r}|Historia de la Música {r}" if n < 5 else f"Taller de Análisis {ROMANOS[n - 5]}|{taller} {ROMANOS[n - 5]}"))
      for n, r in enumerate(ROMANOS, 1)])
    for programa, propia, taller in (
        ("Tecnicatura en Dirección de Coros", "Dirección Coral", "Taller de Práctica Coral"),
        ("Tecnicatura en Interpretación - Perfil Canto- Guitarra- Piano", "Instrumento", "Taller de Práctica Docente"))]


def materias(bloque: str, con_creditos: bool) -> tuple[list[str], float]:
    """The names of a block and the credits it adds up to, electives included."""
    nombres, suma = [], 0.0
    for renglon in bloque.split("|"):
        if renglon.startswith("+"):
            suma += float(renglon[1:])
        elif con_creditos:
            nombre, creditos = renglon.rsplit(" ", 1)
            nombres.append(nombre)
            suma += float(creditos)
        else:
            nombres.append(renglon)
    return nombres, suma


def main() -> None:
    filas = []
    for institucion, programa, nivel, url, bloques in PLANES:
        for anio, periodo, declarados, bloque in bloques:
            nombres, suma = materias(bloque, declarados is not None)
            if declarados is not None and suma != declarados:
                sys.exit(f"{programa}, {periodo}: suma {suma} y declara {declarados}")
            filas += [("URY", institucion, programa, nivel, anio, periodo, n, url) for n in nombres]
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(filas)
    print(len(filas), "filas")


if __name__ == "__main__":
    main()
