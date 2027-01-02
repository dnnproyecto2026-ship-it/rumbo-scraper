"""Bolivia: Universidad Simón I. Patiño. Each career's page gives its plan as a picture with a box per semester; they are transcribed
here. "(Formación Integral II)", a label after some names, is left out. Three slips of the pictures are put right: two subjects under
one bullet in Derecho ("Derecho Internacional Privado Derecho a la Seguridad Social") and in Ingeniería Financiera ("Pronósticos
Empresariales Finanzas Corporativas I", two in Ingeniería Comercial), one under two bullets there ("Taller de Auditoría y Consultoría" /
"Financiera"), and "Elementos de Máquina" twice in the same semester of Ingeniería Electromecánica.

    python -m rumbo_scraper.paises.mallas_usip SALIDA.tsv
"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_umsa import leer as leer_malla

USIP = "universidad-simon-i-patino"
FOTO = "https://usip.edu.bo/wp-content/uploads/2024/04/"

# (programme, picture, "semester: subject; ...")
PLANES = [
    ("Arquitectura", "ARQUITECTURA-Q.png", """
1: Técnicas de Representación Gráfica I; Taller de Proyecto I; Matemática Aplicada I; Geometría Descriptiva; Laboratorio Digital CAD; Técnicas de Estudio
2: Técnicas de Representación Gráfica II; Taller de Proyecto II; Matemática Aplicada II; Análisis de Formas Arquitectónicas; Historia del Arte y la Arquitectura I; Realidad Boliviana
3: Taller de Proyecto III; Física Aplicada; Fundamentos Teóricos de la Arquitectura; Historia del Arte y la Arquitectura II; Redes e Instalaciones; Ética Profesional
4: Taller de Proyecto IV; Teoría de la Arquitectura; Técnicas de Construcción I; Historia del Arte y la Arquitectura III; Técnicas de Acondicionamiento; Ecología y Medio Ambiente
5: Taller de Proyecto V; Concepción y Diseño Estructural I; Técnicas de Construcción II; Historia del Arte y la Arquitectura IV; Arquitectura Ecológica y Bioclimática I; Normativa Arquitectónica
6: Taller de Proyecto VI; Concepción y Diseño Estructural II; Técnicas de Construcción III; Desarrollo Territorial y Planeamiento Urbano I; Arquitectura Ecológica y Bioclimática II; Catastro
7: Taller de Investigación I; Taller de Proyecto Final I; Concepción y Diseño Estructural III; Técnicas de Construcción IV; Desarrollo Territorial y Planeamiento Urbano II; Patrimonio
8: Taller de Investigación II; Taller de Proyecto Final II; Concepción y Diseño Estructural IV; Técnicas de Construcción V; Desarrollo Territorial y Planeamiento Urbano III; Preparación y Evaluación de Proyectos
"""),
    ("Derecho", "DERECHO.png", """
1: Introducción al Derecho; Teorías del Estado; Derecho Romano; Principios Constitucionales; El Derecho de las Culturas Originarias; Formación Integral (Técnicas de Estudio)
2: Política Económica; Derecho Civil 1; Derecho Constitucional I; Criminología; Sistemas Alternativos de Resolución de Conflictos; Formación Integral (Realidad Boliviana)
3: Derecho Constitucional II; Derecho Civil II; Derecho Administrativo I; Derecho Marítimo y Territorial; Derecho Informático; Formación Integral (Expresión Oral y Escrita)
4: Derecho Penal I; Derecho Civil III; Derecho Comercial I; Derecho Administrativo II; Lógica Jurídica; Formación Integral (Ecología y Medio Ambiente)
5: Derecho Penal II; Derecho Civil IV; Derecho Laboral; Derecho de las Entidades Financieras y Cooperativas; Derecho Internacional Público; Derecho Minero
6: Derecho Procesal Penal; Derecho Civil V; Derecho Comercial II; Derecho Internacional Privado; Derecho a la Seguridad Social; Filosofía del Derecho
7: Derecho Procesal Civil; Derecho del Sistema Tributario Boliviano; Derecho de Familia y del Menor; Derecho Hidrocarburífero; Derecho Ambiental; Taller de Grado I
8: Práctica Forense Penal; Práctica Forense Civil; Procedimientos Especiales; Derecho de la Defensa del Estado; Ética y Deontología Jurídica; Taller de Grado II
"""),
    ("Ingeniería Ambiental", "AMBIENTAL.png", """
1: Introducción a las Ciencias Ambientales; Biología; Química General I; Matemática I; Dibujo Técnico; Formación Integral (Técnicas de Estudio)
2: Geología; Microbiología Ambiental; Química General II; Cálculo I; Física I; Formación Integral (Primeros Auxilios y Técnicas de Sobrevivencia)
3: Hidrología; Probabilidad y Estadística I; Química Orgánica; Cálculo II; Física II; Formación Integral (Ética Profesional)
4: Edafología; Probabilidad y Estadística II; Química Ambiental; Ecuaciones Diferenciales; Físico-Química; Formación Integral (Realidad Boliviana)
5: Manejo Integral de Cuencas; Economía Ambiental; Desechos Sólidos; Operaciones Unitarias Aplicadas; Derecho Ambiental; Manejo y Gestión de Riesgos Naturales
6: Ecosistemas de Bolivia I; Tratamiento y Provisión de Agua Potable; Elaboración de Documentos Ambientales; Sistemas de Información Geográfica; Bioindicación Vegetal; Culturas y Etnias de Bolivia
7: Ecosistemas de Bolivia II; Evaluación del Impacto Ambiental; Tratamiento y Reuso de Aguas Residuales; Bioclimatología; Sistemas de Gestión Ambiental; Taller de Grado I
8: Restauración Ecológica; Producción Limpia; Energías Renovables y No Renovables; Gestión de la Calidad del Aire; Práctica Empresarial; Taller de Grado II
"""),
    ("Ingeniería Comercial", "comercial.png", """
1: Matemática I; Estadística I; Contabilidad I; Economía General; Computación; Técnicas de Estudio
2: Matemática II; Administración General; Contabilidad II; Estadística II; Legislación Societaria; Realidad Boliviana
3: Matemática III; Microeconomía; Contabilidad de Costos; Investigación de Mercados; Legislación Empresarial Financiera; Ética Profesional
4: Fundamentos de Marketing; Macroeconomía; Comportamiento Organizacional; Matemática Financiera; Investigación de Operaciones; Ecología y Medio Ambiente
5: Econometría; Análisis de Estados Financieros; Elaboración de Proyectos; Comercio Internacional; Marketing Estratégico; Comportamiento del Consumidor
6: Mercados e Instituciones Financieras; Pronósticos Empresariales; Finanzas Corporativas I; Gestión y Evaluación de Proyectos; Desarrollo Empresarial Sostenible; Marketing Digital y Comercio Electrónico
7: Finanzas Corporativas II; Logística del Comercio Internacional; Estrategias de Publicidad y Promoción; Administración de Canales de Distribución; Marketing y Servicios; Taller de Grado I
8: Marketing Internacional; Gestión de la Calidad; Gerencia de Ventas; Finanzas Internacionales; Práctica Empresarial; Taller de Grado II
"""),
    ("Ingeniería de Sistemas", "SISTEMAS.png", """
1: Matemática I; Arquitectura y Tecnología de Computadoras; Estructuras de Datos; Álgebra Lineal; Electrotecnia; Técnicas de Estudio
2: Cálculo I; Física I; Sistemas Operativos; Matemáticas Discretas; Lógica Simbólica; Realidad Boliviana
3: Cálculo II; Probabilidad y Estadística I; Programación I; Física II; Representación del Conocimiento; Ética Profesional
4: Ecuaciones Diferenciales; Principios de Administración; Programación II; Tecnología de Interfaces de Hardware; Bases de Datos; Ecología y Medio Ambiente
5: Taller de Programación I; Diseño y Desarrollo de Compiladores; Redes de Computadoras; Redes Digitales de Banda Ancha; Análisis de Sistemas I; Tópicos de Ingeniería de Software
6: Investigación Operativa; Taller de Programación II; Sistemas de Información; Inteligencia Artificial; Análisis de Sistemas II; Principios de Ingeniería Financiera
7: Taller de Programación III; Software Quality Assurance (SQA); Tecnología de Internet; Tecnología de Software; Tecnología Comunicacional; Taller de Grado I
8: Taller de Programación IV; Gestión de Tecnología; Legislación Informática; Sistemas Paralelos y Distribuidos; Práctica Empresarial; Taller de Grado II
"""),
    ("Ingeniería de Telecomunicaciones", "Telecomunicaciones.png", """
1: Matemática I; Arquitectura y Tecnología de Computadoras; Telecomunicaciones I; Álgebra Lineal; Electrotecnia; Técnicas de Estudio
2: Cálculo I; Física I; Telecomunicaciones II; Medidas en Telecomunicaciones; Lógica Simbólica; Realidad Boliviana
3: Cálculo II; Probabilidad y Estadística I; Programación I; Física II; Electrónica Analógica y Digital; Ética Profesional
4: Ecuaciones Diferenciales; Principios de Administración; Programación II; Bases de Datos para Telecomunicaciones; Tecnología de Interfaces de Hardware; Ecología y Medio Ambiente
5: Taller de Redes I; Transformadas e Integrales; Sistemas de Conmutación; Redes Digitales de Banda Ancha; Variable Compleja; Redes de Computadoras
6: Investigación Operativa; Taller de Redes II; Sistemas de Gestión para Telecomunicaciones; Procesamiento Digital de Señales; Antenas y Rx/Tx de señales; Principios de Ingeniería Financiera
7: Taller de Redes III; Tecnología de Internet; Servicios de Valor Agregado; Quality of Service (QoS); Sistemas de Broadcasting; Taller de Grado I
8: Taller de Redes IV; Gestión de Tecnología; Telemática; Sistemas Inalámbricos; Práctica Empresarial; Taller de Grado II
"""),
    ("Ingeniería Electromecánica", "Electromecanica.png", """
1: Matemática I; Dibujo Técnico; Ciencia de los Materiales; Química Básica; Electrotecnia; Técnicas de Estudio
2: Cálculo I; Física I; Álgebra Lineal; Estática y Dinámica; Lógica Simbólica; Realidad Boliviana
3: Cálculo II; Probabilidad y Estadística I; Programación I; Física II; Termodinámica y Transferencia de Calor; Ética Profesional
4: Ecuaciones Diferenciales; Resistencia de Materiales; Mecánica de Fluidos; Electrónica Digital; Física III; Ecología y Medio Ambiente
5: Inglés Técnico I; Cálculo Numérico; Máquina de Corriente Continua; Elementos de Máquinas; Instalaciones Eléctricas; Gestión de Administración
6: Inglés Técnico II; Máquinas Asíncronas; Tecnología Mecánica; Sistemas de Control y Automatización; Líneas Eléctricas; Refrigeración y Aire Acondicionado
7: Desarrollo Tecnológico I; Máquinas de Evaluación y transporte; Máquinas Hidráulicas; Robótica y Mecatrónica; Instalaciones Electromecánicas; Taller de Grado I
8: Desarrollo Tecnológico II; Sistemas Hidráulicos y Neumáticos; Mantenimiento Industrial; Gestión de Calidad; Práctica Empresarial; Taller de Grado II
"""),
    ("Ingeniería Financiera", "FINANCIERA.png", """
1: Matemática I; Estadística I; Contabilidad I; Economía General; Computación; Técnicas de Estudio
2: Matemática II; Administración General; Contabilidad II; Estadística II; Legislación Societaria; Realidad Boliviana
3: Matemática III; Microeconomía; Contabilidad de Costos; Investigación de Mercados; Legislación Empresarial Financiera; Ética Profesional
4: Marketing Financiero; Macroeconomía; Contabilidad Gerencial; Matemática Financiera; Investigación de Operaciones; Ecología y Medio Ambiente
5: Análisis de Estados Financieros; Econometría; Elaboración de Proyectos; Comercio Internacional; Gestión del Riesgo Financiero; Economía de Seguros y Pensiones
6: Mercados e Instituciones Financieras; Pronósticos Empresariales; Finanzas Corporativas I; Gestión y Evaluación de Proyectos; Ingeniería Financiera; Desarrollo Empresarial Sostenible
7: Finanzas Corporativas II; Logística del Comercio Internacional; Mercado de Valores; Derecho del Sistema Tributario Boliviano; Taller de Auditoría y Consultoría Financiera; Taller de Grado I
8: Valoración y Reestructuración de Empresas; Administración y Finanzas Públicas; Gestión de Portafolios; Finanzas Internacionales; Práctica Empresarial; Taller de Grado II
"""),
    ("Matemáticas", "MATEMATICAS.png", """
1: Matemática I; Estadística I; Geometría; Álgebra Lineal; Economía General; Formación Integral (Técnicas de Estudio)
2: Cálculo I; Física I; Matemática Discreta; Estadística II; Formación Integral (Realidad Boliviana)
3: Cálculo II; Lógica y Conjuntos; Teoría de Probabilidades; Física II; Programación I; Formación Integral (Ética Profesional)
4: Ecuaciones Diferenciales; Teoría de Números; Programación II; Base de Datos; Formación Integral (Ecología y Medio Ambiente)
5: Variable Compleja; Análisis Matemático; Álgebra Abstracta; Análisis Numérico; Econometría; Análisis de Sistemas
6: Investigación Operativa; Topología; Modelización Matemática; Historia de la Matemática; Matemática Financiera Superior
7: Tópicos de Matemática Pura I; Tópicos de Matemática Aplicada I; Inglés Técnico I; Taller de Grado I
8: Tópicos de Matemática Pura II; Tópicos de Matemática Aplicada II; Inglés Técnico II; Taller de Grado II
"""),
]


def filas() -> list[tuple]:
    return [fila for programa, foto, malla in PLANES for fila in leer_malla(USIP, programa, "grado", FOTO + foto, malla)]


def main() -> None:
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(filas())
    print(len(filas()), "filas,", len(PLANES), "programas")


if __name__ == "__main__":
    main()
