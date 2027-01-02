"""Bolivia: plans that the UMSA and the UAGRM publish as pictures, transcribed here.

Construcciones Civiles of the UMSA is one plan in three pictures: the técnico superior is its first six semesters and the licenciatura all
ten ("Proyecto de Grado", printed in both the sixth and the tenth, counts in the tenth for the licenciatura). Electives and ways of
graduating are left out. Ofimática's picture is the licenciatura's: the técnico superior the registry holds is its first six semesters.

    python -m rumbo_scraper.paises.mallas_bo_fotos SALIDA.tsv
"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_umsa import leer

UMSA, UAGRM = "universidad-mayor-de-san-andres", "universidad-autonoma-gabriel-rene-moreno"
CONCIVIL = "https://concivil.umsa.bo/documents/748933/0/"
ARCHIVOS = "https://files.uagrm.edu.bo/entidad/"

# picture of each semester
FOTOS_CONCIVIL = {
    **dict.fromkeys(range(1, 5), CONCIVIL + "pensumA+%281%29.jpg/64102ea0-bcec-9a0f-9454-bfb2263d0402?t=1569346708386"),
    **dict.fromkeys(range(5, 7), CONCIVIL + "pensumB+%281%29.jpg/5e1acc08-e305-a501-4d8f-6f2b2baf6a96?t=1569346270152"),
    **dict.fromkeys(range(7, 11), CONCIVIL + "pensumC.jpg/27f4a263-7717-ca49-a3cc-eb35cc9ce691?t=1569346342010"),
}
TECNICO = """
1: Álgebra; Cálculo I; Física Básica I; Laboratorio de Física Básica I; Dibujo Técnico I; Química General
2: Cálculo II; Física Básica II; Laboratorio de Física Básica II; Geología Aplicada; Dibujo Técnico II; Estructuras Isostáticas I
3: Topografía I; Hidráulica General; Estructuras Isostáticas II; Resistencia de Materiales I; Materiales de Construcción; Detalles Constructivos e Interpretación de Planos
4: Topografía II; Informática II; Obras Sanitarias I; Resistencia de Materiales II; Laboratorio de Materiales de Construcción; Mecánica de Suelos I; Laboratorio Mecánica de Suelos I
5: Construcción de Carreteras; Hormigón Armado; Obras Sanitarias II; Tecnología del Hormigón; Mecánica de Suelos II; Laboratorio Mecánica de Suelos II; Maquinaria y Equipo de Construcción
6: Construcción en Madera y Metal; Instalación en Edificios; Costos y Presupuestos; Fundaciones; Práctica Constructiva; Construcción de Edificios; Ingeniería Legal; Proyecto de Grado
"""
LICENCIATURA = TECNICO.replace("; Proyecto de Grado", "") + """7: Cálculo III; Análisis Numérico y Matemático; Estadística Aplicada; Computación Aplicada; Introducción a la Investigación
8: Hidrología Aplicada; Formulación y Evaluación de Proyectos; Programación de Obras; Fundaciones II; Análisis Estructural II
9: Organización y Administración de Empresas; Contabilidad y Costos; Control y Evaluación de Obras; Control de Calidad de Estructuras
10: Seguridad e Higiene Industrial; Seminario; Proyecto de Grado
"""

PLANES = [
    (UAGRM, "Ingeniería Sistemas", "grado", ARCHIVOS + "13/image/2025/plan_de_estudio.jpeg", """
1: Física I; Intro. a la Informática; Estructuras Discretas; Inglés Técnico I; Cálculo I
2: Física II; Programación I; Inglés Técnico II; Cálculo II; Álgebra Lineal
3: Administración; Programación II; Arq. de Computadoras; Ecuaciones Diferenciales; Física III
4: Contabilidad; Estructura de Datos I; Programación Ensamblador; Probabilidades y Estadísticas I; Métodos Numéricos
5: Organización y Métodos; Economía para la Gestión; Estructura de Datos II; Base de Datos I; Probabilidades y Estadísticas II
6: Finanzas para la Empresa; Base de Datos II; Sistemas Operativos I; Sistemas de Información I; Investigación Operativa I
7: Sistemas Operativos II; Sistemas para el Sop. a la Toma de Dec.; Investigación Operativa II; Redes I; Sistemas de Información II
8: Preparación y Evaluación de Proyectos; Ingeniería de Software I; Redes II; Sistemas de Información Geográfica; Auditoría Informática
9: Taller de Grado I; Ingeniería de Software II; Tecnología Web; Arquitectura del Software
"""),
    (UAGRM, "Electricidad Industrial", "tecnicatura", ARCHIVOS + "32/image/Plan_de_Estudio__304-3_.jpg", """
1: Dibujo Técnico I; Electricidad Básica; Física I; Inglés I; Álgebra; Cálculo I
2: Teoría de Circuitos I; Instrumentos y Medidas; Tecnología de Materiales eléctricos; Física II; Inglés II; Cálculo II
3: Computación I; Sistemas de Distribución I; Teoría de Circuitos II; Electrónica I; Laboratorio de Electrónica I; Matemáticas Aplicadas
4: Sistemas de Distribución II; Protecciones Eléctricas I; Máquinas Eléctricas I; Instalaciones Eléctricas I; Electrónica II; Física III
5: Diseño Eléctrico Computarizado; Máquinas Eléctricas II; Instalaciones Eléctricas II; Energías Alternativas; Centros de Transformación; Métodos Estadísticos
6: Gestión Empresarial; Mantenimiento y Seguridad Indust.; Proyectos Eléctricos; Fundamentos de Centrales Eléctr.; Protecciones Eléctricas II; Trabajo de Grado
"""),
    (UAGRM, "Farmacia", "grado", ARCHIVOS + "10/image/plan_de_estudio_Farmacia_2.jpg", """
año 1: Matemática Aplicada; Física Aplicada; Química General e Inorgánica; Biología y Genética; Anatomía Humana (Micro, Macro); Química Orgánica I
año 2: Química Analítica (Cualitativa, Cuantitativa); Química Orgánica II; Físico Química; Bioestadística y Metodología de la Investigación; Fisiología Humana; Parasitología y Micología; Botánica General y Sistemática
año 3: Química Analítica Orgánica e Instrumental; Bioquímica General; Farmacognosia y Fitoquímica; Farmacología; Microbiología Aplicada; Farmacotecnia; Salud Pública
año 4: Control de Calidad; Toxicología; Fisiopatología; Farmacia Industrial; Bromatología; Farmacología Aplicada; Biotecnología y Biología Molecular
año 5: Farmacia Clínica; Legislación y Administración; Seminario de Grado I
"""),
    (UAGRM, "Ingeniería Informática", "grado", ARCHIVOS + "12/image/IMAGENES/Malla-Curricular-Infromatica.png", """
1: Cálculo I; Estructuras Discretas; Introducción a la Informática; Física I; Inglés Técnico I
2: Cálculo II; Álgebra Lineal; Programación I; Física II; Inglés Técnico II
3: Ecuaciones Diferenciales; Programación II; Arquitectura de Computadoras; Física III; Administración
4: Probabilidades y Estadísticas I; Métodos Numéricos; Estructura de Datos I; Programación Ensamblador; Contabilidad
5: Probabilidades y Estadísticas II; Programación Lógica y Funcional; Estructura de Datos II; Base de Datos I; Lenguajes Formales
6: Investigación Operativa I; Sistemas de Información I; Sistemas Operativos I; Base de Datos II; Compiladores
7: Investigación Operativa II; Inteligencia Artificial; Sistemas Operativos II; Redes I; Sistemas de Información II
8: Preparación y Evaluación de Proyectos; Sistemas Expertos; Sistemas de Información Geográfica; Redes II; Ingeniería de Software I
9: Taller de Grado I; Ingeniería de Software II; Tecnología Web; Arquitectura del Software
"""),
    (UAGRM, "Ingeniería Electromecánica", "grado", ARCHIVOS + "21/image/118-5_INGENIERIA_ELECTROMECANICA_MALLA_.png", """
1: Física I; Cálculo I; Álgebra I; Dibujo Mecánico; Química General
2: Física II; Cálculo II; Probabilidad y Estadística; Álgebra II; Geometría Descriptiva; Ingeniería Legal y Medioambiental
3: Física Básica III; Estructuras Isostáticas; Ecuaciones Diferenciales; Cálculo III; Termodinámica I; Tecnología de los Materiales
4: Teoría de Campos; Circuitos Eléctricos I; Resistencia de Materiales; Mecánica Racional; Tecnología Mecánica I; Metalurgia General
5: Electrónica Analógica I; Circuitos Eléctricos II; Ensayo de Materiales; Termodinámica II; Tecnología Mecánica II; Elementos de Máquinas I
6: Máquinas de Corriente Alterna I; Líneas de Transmisión Eléctrica; Mecánica de Fluidos; Máquinas Térmicas; Elasticidad y Plasticidad; Elementos de Máquinas II
7: Electrónica Analógica II; Instalaciones Eléctricas I; Máquinas de Corriente Alterna II; Líneas de Distribución de Energía; Máquinas y Sistemas Hidráulicos; Sist. Neumáticos y Oleohidráulicos
8: Control I; Instalaciones de Refrigeración; Centrales Termoeléctricas; Tecnología de Unión de Materiales; Turbomáquinas Térmicas; Seguridad Industrial
9: Automatización Industrial; Instalaciones Eléctricas II; Máquinas de Elevación y Transporte; Centrales Hidroeléctricas; Instalaciones Industriales II; Ingeniería Económica y Financiera
10: Prácticas Supervisadas; Metodología de la Investigación; Costos y Organización Industrial
"""),
    (UAGRM, "Contaduría Pública", "grado", ARCHIVOS + "3/image/PLAN_DE_ESTUDIO/PENSUN_GRANDE.PNG", """
1: Administración General; Contabilidad I; Introducción a la Economía; Cálculo I; Contabilidad Tributaria
2: Contabilidad II; Teoría de los Precios I; Metodología de la Investigación; Cálculo II; Informática Aplicada I
3: Contabilidad III; Teoría de los Valores; Teoría de los Precios II; Estadística I; Informática Aplicada II
4: Contabilidad IV Sociedades; Costos I; Macroeconomía; Estadística II; Matemática Financiera I
5: Derecho Comercial y Laboral; Contabilidad Agropecuaria; Costos II; Contabilidad Especiales I; Matemática Financiera II
6: Administración Pública; Presupuesto y Control; Laboratorio Profesional I; Análisis e Int. Estados Financieros; Contabilidad Especiales II
7: Auditoría I; Contabilidad Gubernamental; Finanzas I; Investigación Operativa; Sistemas de Información
8: Auditoría Gubernamental; Auditoría II; Laboratorio Profesional II; Prep. y Evaluación de Proyectos; Finanzas II
9: Auditoría Impositiva; Aud. y Control de Sist. de Inf.; Auditoría Forense; Auditoría Operativa; Auditoría Ecol. y Ambiental
"""),
    (UAGRM, "Economía", "grado", ARCHIVOS + "62/image/05_Plan_de_Estudio.png", """
1: Administración I; Contabilidad I; Economía General; Lenguaje y Estrategias de Aprendizaje; Cálculo Diferencial; Álgebra
2: Administración II; Contabilidad II; Microeconomía I; Metodología y Técnicas de Investigación; Cálculo Integral y Ecuaciones Diferenciales; Matemática Financiera
3: Contabilidad Nacional; Geografía Económica y Demografía; Estadística Descriptiva; Legislación Empresarial; Microeconomía II; Macroeconomía I
4: Investigación Operativa; Finanzas Empresariales; Estadística Inferencial; Economía Política; Macroeconomía II; Historia Económica I
5: Economía de la Empresa; Economía Monetaria; Historia Económica II; Economía Fiscal; Econometría I; Muestreo
6: Historia del Pensamiento Económico; Econometría II; Planificación Económica; Economía del Sector Público; Economía Rural y Agropecuaria
7: Economía Internacional; Elaboración de Proyectos; Crecimiento y Desarrollo Económico; Ciencia Política
8: Política Económica; Economía Nacional y Regional; Evaluación de Proyectos; Proyecto de Investigación
9: Trabajo Final de Grado
"""),
    (UAGRM, "Información y Control de Gestión", "grado", ARCHIVOS + "4/image/plan-estudio.png", """
1: Introducción a la Informática; Contabilidad I; Cálculo I; Administración General; Introducción a la Economía; Inglés I
2: Sistemas Operativos; Contabilidad II; Cálculo II; Metodología de la Inv.; Microeconomía I; Inglés II
3: Lógica y Algoritmos; Contabilidad III; Contabilidad Tributaria; Álgebra Lineal; Microeconomía II; Inglés III
4: Programación I; Estadística I; Contabilidad IV; Costos I; Macroeconomía; Inglés IV
5: Programación II; Sistemas Administrativos; Estadística II; Costos y Presupuesto; Análisis e Interp. de EEFF; Econometría
6: Programación III; Base de Datos; Gestión de Redes I; Sistemas de Información; Desarrollo Humano Integral; Lab. Prof. de Informática Cont.
7: Sist. de Gestión de Base de Datos; Desarrollo de Sist. de Infor.; Gestión de Redes II; Investigación Operativa; Control de Gestión; Finanzas I
8: Ingeniería de Software; Administración de Servidores; Adm. Estratégica de Inf.; Auditoría I; Valuación de Inversiones
9: Tec. Aud. Asist. por Computad.; Auditoría y Seg. Redes y Com.; Gestión de Técnicas de Inf.; Auditoría y Seg. Informática; Finanzas II
"""),
    (UAGRM, "Psicología", "grado", ARCHIVOS + "46/file/plan148-2.jpeg", """
1: Psicología I; Biopsicología; Sociología General; Antropología; Filosofía; Estrategias de Aprendizaje
2: Psicología II; Desarrollo Humano I; Psicofisiología; Formación Social Boliviana; Epistemología; Redacción Científica
3: Análisis Experimental de la Conducta Humana; Desarrollo Humano II; Psicoanálisis I; Técnicas Psicométricas I; Neuropsicología I; Estadística Aplicada a la Psicología I
4: Psicología Cognitiva I; Psicología Humanística; Psicoanálisis II; Técnicas Psicométricas II; Neuropsicología II; Comportamiento y Sociedad; Estadística Aplicada a la Psicología II
5: Psicología Cognitiva II; Técnicas Psicodinámicas; Psicopatología I; Psicolingüística; Psicología de los Grupos; Psicología Social
6: Psicología Clínica; Psicodiagnóstico; Intervención Organizacional RRHH I; Psicopatología II; Intervención Psicosocial; Método de Investigación Cuantitativa
7: Intervención Clínica Psicoanalítica; Intervención Clínica Humanista; Intervención Organizacional RRHH II; Psicología Comunitaria; Proyectos I; Métodos de Investigación Cualitativa
8: Intervención Clínica Cognitivo Conductual I; Intervención Clínica Sistémica; Intervención Educativa I; Psicología del Trabajo; Psicología de la Emergencia; Proyectos II; Métodos de Investigación Mixto
9: Intervención Clínica Cognitivo Conductual II; Terapias de la Tercera Generación; Intervención Educativa II; Psicología Jurídica Forense; Psicoética; Práctica Pre Profesional; Perfil de Grado; Gestión del Conocimiento
"""),
    (UAGRM, "Arquitectura", "grado", ARCHIVOS + "51/image/MALLA_COLOREADA_DE_ARQUITECTURA-01.png", """
1: Composición I; Teo. e His. del Arte y Arq. I; Teoría del Territorio I; Materiales Aplicados I; Plástica I; Cálculo I; Sistema de Representación
2: Composición II; Teo. e His. del Arte y Arq. II; Teoría del Territorio II; Materiales Aplicados II; Plástica II; Física Técnica; Estrategias del Aprendizaje
3: Arquitectura I; Teo. e His. de la Arq I; Procesos Constructivos I; Plástica III; Cálculo II; Dibujo Arquitectónico; Sociología
4: Arquitectura II; Teo. e His. de la Arq II; Medio Ambiente; Procesos Constructivos II; Plástica IV; Estática; Geometría Descriptiva
5: Arquitectura III; Teo. e His. de la Arq III; Urbanismo I; Equipamiento de Edificios I; Hiperestática; Laborat. Resist. de los Materiales; Metodología de la Investigación
6: Arquitectura IV; Teo. e His. de la Arq IV; Urbanismo II; Equipamiento de Edificios II; Sistemas Estructurales; Topografía; Técnica de la Investigación
7: Arquitectura V; Teo. e His. de la Arq V; Urbanismo III; Tecnología de la Construcción; Hormigón Armado; Ordenadores I
8: Arquitectura VI; Teo. e His. de la Arq VI; Urbanismo IV; Gestión de Obras; Planificación Regional; Ordenadores II
9: Proyecto de Grado I; Legislación y Normas; Gestión Empresarial; Práctica Pre-Profesional; Ética
10: Proyecto de Grado II
"""),
    (UAGRM, "Ciencias de la Educación", "grado", ARCHIVOS + "43/image/Semestre_5_20261020_112045_0000.png", """
1: Introducción a las Ciencias de la Educación; Historia de la Educación; Psicología General; Sociología General; Educación para la Ciudadanía; Estrategia de Aprendizaje y Gestión de la Información
2: Educación Comparada; Pedagogía General; Psicología Educativa; Sociología de la Educación; Introducción a la Investigación Científica; Producción de Textos y Expresión Oral
3: Didáctica General; Teorías del Aprendizaje; Psicología del Desarrollo Humano; Antropología y Educación; Pedagogía Social; Estadísticas Aplicadas a la Educación
4: Filosofía y Epistemología de la Educación; Didácticas Específicas; Neuropsicología Cognitiva; Antropología Sociocultural; Estrategias Comunicacionales en la Educación; Creatividad y Desarrollo de Habilidades Sociales
5: Curriculum; Orientación Vocacional y Profesional; Educación Especial; Políticas y Legislación Educativa; Diagnóstico de Necesidades Socioeducativas; Tecnología e Innovación Educativa
6: Evaluación Educativa; Dificultades de Aprendizaje e Intervención; Psicología Social; Animación Sociocultural; Proyectos de Intervención Socioeducativa; Diseño Instruccional
7: Taller de Diseño Curricular; Taller de Administración y Gestión Educativa; Taller de Investigación Cuantitativa en Educación; Taller de Producción de Medios Educativos
8: Taller de Evaluación Institucional y Planificación Estratégica; Taller de Educación Ambiental; Taller de Proyectos Educativos; Taller de Investigación Cualitativa en Educación
9: Trabajo Final de Grado
"""),
    (UAGRM, "Ofimática", "tecnicatura", ARCHIVOS + "34/image/Malla_Ofimatica_2026_con_colores.jpeg", """
1: Lenguaje I; Matemática Básica; Inglés I; Electrónica General; Realidad Nacional
2: Productos de Oficina I; Cálculo I; Inglés II; Introducción a la Informática; Lenguaje II; Práctica Profesionales I
3: Productos de Oficina II; Cálculo II; Álgebra; Programación; Organización de Oficina; Gráfica por Computadora I; Inglés Conversacional
4: Productos de Oficina III; Administración; Soporte Técnico I; Sistema Operativo I; Teleinformática I; Gráfica por Computadora II; Práctica Profesionales II
5: Base de Datos I; Paquetes Contables; Soporte Técnico II; Sistema Operativo II; Teleinformática II; Contabilidad General
6: Base de Datos II; Auditoría; Sistemas de Información; Temas Especiales I; Estadística; Práctica Profesionales III
"""),
]


def filas() -> list[tuple]:
    salida = [fila for plan in PLANES for fila in leer(*plan)]
    for nivel, malla in (("tecnicatura", TECNICO), ("grado", LICENCIATURA)):
        for *fila, _ in leer(UMSA, "Construcciones Civiles", nivel, "", malla):
            salida.append((*fila, FOTOS_CONCIVIL[int(fila[5].split()[1])]))
    return salida


def main() -> None:
    hechas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(hechas)
    print(len(hechas), "filas,", len({f[1:4] for f in hechas}), "programas")


if __name__ == "__main__":
    main()
