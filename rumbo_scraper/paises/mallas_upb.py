"""Plans of the Universidad Privada Boliviana, one PDF grid per career, linked from each career's page (upb.edu).

The PDFs are in Google Drive: the user authorized these exact documents on 2026-12-27. The grids were read by the place of each
box and are kept here with the number of boxes of each semester. That number is the one the grid prints, except where the grid
does not count one of its own boxes (Arquitectura 3, Derecho 8, Diseño Gráfico 4, 5 and 7, Economía 8, Ingeniería Comercial 8):
those were counted on the picture. The text of the career pages is not used: Ingeniería Civil's shows Administración's plan.
Electives are counted but not loaded. Three names are misprinted in the grids ("Amálisis del entorno", "Introdcción a la EDTI",
"Drección estratégica") and are written here as they should be: the user accepted them on 2026-12-27.

    python -m rumbo_scraper.paises.mallas_upb SALIDA.tsv
"""
import csv
import re
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_umsa import leer as leer_malla

UPB = "universidad-privada-boliviana"
DRIVE = "https://drive.google.com/uc?export=download&id="

# (programme, Drive id, "semester [boxes]: subject; ...")
PLANES = [
    ("Administración de Empresas", "13ZAdu7FSSFsd-XiANERKRwLCTGP7g77t", """
1 [8]: Administración de empresas I; Computación I; Matemáticas I; Contabilidad básica; Introducción a la economía; Innovación y creatividad; Técnicas de comunicación escrita; English beginners
2 [8]: Administración de empresas II; Estadística I; Mercadotecnia I; Contabilidad de costos I; Microeconomía I; Macroeconomía; Métodos y técnicas de investigación; English intermediate
3 [8]: Comportamiento organizacional; Estadística II; Matemáticas II; Matemática financiera I; Marketing de servicios; Análisis del entorno; Introducción al derecho empresarial; English high intermediate
4 [7]: Gestión del talento humano; Administración pública; Liderazgo y ética; Contabilidad administrativa; Comportamiento del consumidor; Administración estratégica; English advanced
5 [8]: Modelos cuantitativos I; Investigación de mercados I; Tributación; Negociación; Análisis de estados financieros; Comercio exterior; Administración de ventas; Práctica profesional I
6 [8]: Diseño de procesos; Administración de producción y operaciones; Administración de sistemas de información; E-business; Finanzas gerenciales I; Presupuestos; Estrategia logística; Administración de compras
7 [9]: Inteligencia de negocios; Administración de la calidad; Electiva I; Dirección estratégica; Finanzas gerenciales II; Preparación y evaluación de proyectos I; Marketing digital; Electiva II; Práctica profesional II
8 [9]: Emprendedurismo; Control de gestión; Marketing estratégico; Administración internacional; Mercado de valores; Electiva III; Electiva IV; Electiva V; Seminario de grado
"""),
    ("Arquitectura", "17002LmMNwqTDy-NolfysueAlTJWjGnlH", """
1 [7]: Geometría descriptiva I; Diseño asistido por computadora I; Expresión gráfica I; Morfología I; Composición arquitectónica I; Matemáticas I; Técnicas de comunicación escrita
2 [6]: Geometría descriptiva II; Expresión gráfica II; Composición arquitectónica II; Materiales de construcción; Historia del arte y la arquitectura I; English beginners
3 [7]: Diseño asistido por computadora II; Expresión gráfica III; Composición arquitectónica III; Mecánica de cuerpos rígidos I; Teoría de la arquitectura I; Historia del arte y la arquitectura II; English intermediate
4 [7]: Diseño asistido por computadora III; Composición arquitectónica IV; Mecánica de materiales I; Construcciones I; Innovación y creatividad; Historia del arte y la arquitectura III; English high intermediate
5 [7]: Topografía; Diseño asistido por computadora IV; Composición arquitectónica V; Estructuras I; Construcciones II; Historia del arte y la arquitectura IV; English advanced
6 [8]: Bioarquitectura I; Electiva I; Composición arquitectónica VI; Estructuras II; Costos y presupuestos; Teoría de la arquitectura II; Métodos y técnicas de investigación; Análisis del entorno
7 [7]: Bioarquitectura II; Composición arquitectónica VII; Estructuras III; Instalaciones I; Organización de obras; Taller de construcción; Urbanismo I
8 [7]: Paisajismo I; Composición arquitectónica VIII; Estructuras especiales; Instalaciones II; Urbanismo II; Liderazgo y ética; Práctica profesional I
9 [7]: Evaluación del impacto ambiental; Proyecto de grado I; Patologías de las edificaciones; Valores socioculturales I; Urbanismo III; Emprendedurismo; Práctica profesional II
10 [5]: Seminario de grado I; Arquitectura legal; Urbanismo IV; Electiva II; Electiva III
"""),
    ("Comunicación", "1X1rbqVHibDY8tgW45vlXOZB1tvp08P6t", """
1 [9]: Comunicación corporativa; Administración de empresas I; Economía general; Contexto mundial contemporáneo; Técnicas de comunicación escrita; Filosofía del arte contemporáneo; Diseño de la comunicación gráfica; Computación; English beginners
2 [8]: Branding e identidad corporativa; Mercadotecnia I; Historia de Bolivia; Métodos y técnicas de investigación; Fotografía I; Lenguaje de la imagen; Innovación y creatividad; English intermediate
3 [9]: Estadística para comunicación; Comportamiento organizacional; Plan estratégico de marketing; Teoría de la comunicación I; Literatura contemporánea; Taller de diseño gráfico avanzado; Guionización; Análisis del entorno; English high intermediate
4 [9]: Investigación de mercados; Comunicación interna y gestión del cambio; Gestión del talento humano; Storytelling visual; Fotografía II; Multimedios y tecnología de la comunicación; Taller de creación audiovisual I; Liderazgo y ética; English advanced
5 [9]: Medición de audiencias y tráfico virtual; Calidad y servicio al cliente; Sociología; Teoría de la comunicación II; Arte y cultura latinoamericana; Nuevas tecnologías; Taller de creación audiovisual II; Introducción al derecho empresarial; Práctica profesional I
6 [8]: Electiva I; Electiva III; Relaciones públicas y protocolo; Publicidad; Comunicación intercultural y globalización; Taller de periodismo I; Gestión de redes sociales; Presupuestos y costos
7 [9]: Electiva II; Planificación y estrategias de comunicación; Organización de eventos; Electiva IV; Filosofía política; Análisis del discurso; Electiva V; Emprendedurismo; Práctica profesional II
8 [8]: Planificación, evaluación y gestión de proyectos; Responsabilidad social; Planificación y gestión de medios publicitarios; Comunicación política; Edición de contenidos comunicacionales; Electiva VI; Proyecto de grado; Seminario de grado
"""),
    ("Derecho", "1fd3UJ16mTAR6PU0gHUcMPb0CL76lOisy", """
1 [8]: Derecho romano; Introducción al estudio del derecho; Sociedad y Estado; Contexto mundial contemporáneo; Técnicas de comunicación escrita; Innovación y creatividad; Computación; English beginners
2 [8]: Personas y bienes; Teoría general del proceso; Derecho penal I; Derecho constitucional I; Sociología del derecho; Derecho laboral; Análisis del entorno; English intermediate
3 [8]: Obligaciones; Derecho penal II; Derecho constitucional II; Derecho comercial I; Seguridad social; Métodos y técnicas de investigación; Derecho internacional público I; English high intermediate
4 [8]: Contratos I; Derecho de familia y del menor; Derecho administrativo I; Filosofía y deontología jurídica; Derecho comercial II; Liderazgo y ética; Derecho internacional privado I; English advanced
5 [9]: Contratos II; Sucesiones; Derecho administrativo II; Derecho comercial III; Derecho procesal laboral; Presupuestos y costos; Economía general; Derecho internacional privado II; Práctica profesional I
6 [8]: Procedimiento civil I; Derecho procesal penal; Derecho aduanero; Derecho ambiental y de los recursos; Derecho tributario; Derecho y gestión de seguros; Práctica forense laboral; Derecho de integración
7 [9]: Procedimiento civil II; Práctica forense penal; Derecho financiero; Derecho industrial e intelectual; Electiva I; Electiva II; Emprendedurismo; Comercio internacional; Práctica profesional II
8 [10]: Práctica forense civil; Métodos alternativos de solución de controversias; Procedimientos especiales; Derecho bursátil; Electiva III; Electiva IV; Electiva V; Contratación internacional; Seminario de grado; Proyecto de grado
"""),
    ("Diseño Gráfico", "17h86PZNbPMXVQ8VCFuKmEVcUDejnwf2F", """
1 [8]: Geometría descriptiva I; Dibujo I; Técnicas de comunicación escrita; Color; Innovación y creatividad; Filosofía del arte contemporáneo; Taller de diseño computarizado I; English beginners
2 [8]: Fundamentos de diseño gráfico I; Dibujo II; Forma; Administración de empresas I; Análisis del arte I; Fotografía I; Taller de diseño computarizado II; English intermediate
3 [9]: Fundamentos de diseño gráfico II; Mercadotecnia I; Dibujo III; Dibujo gráfico; Tipografía I; Liderazgo y ética; Fotografía II; Taller de diseño computarizado III; English high intermediate
4 [7]: Diseño gráfico I; Comportamiento del consumidor I; Técnicas de representación gráfica I; Análisis del entorno; Análisis del arte II; Fotografía publicitaria; English advanced
5 [8]: Diseño gráfico II; Técnicas de representación gráfica II; Empaque I; Tipografía II; Presupuestos y costos; Historia del diseño gráfico; Taller de diseño computarizado IV; Práctica profesional I
6 [8]: Diseño gráfico III; Ilustración I; Empaque II; Organización de eventos; Introducción al derecho empresarial; Electiva I; Electiva II; Taller de diseño computarizado V
7 [8]: Imagen corporativa I; Ilustración II; Semiología de la imagen; Electiva III; Electiva IV; Fotografía documental; Técnicas de desarrollo de proyectos; Práctica profesional II
8 [7]: Diseño gráfico IV; Imagen corporativa II; Sistemas de impresión I; Sistemas de impresión II; Electiva V; Proyecto de grado I; Seminario de grado
"""),
    ("Economía", "1wd1unGpFA2PBeLOIjUWwen4a0jGTKSnT", """
1 [8]: Fundamentos de economía I; Fundamentos de economía II; Matemáticas I; Teoría estadística I; Computación I; Contabilidad financiera I; Técnicas de comunicación escrita; English beginners
2 [7]: Teoría económica I; Matemáticas II; Teoría estadística II; Taller de estadística; Contabilidad de costos I; Contabilidad financiera II; English intermediate
3 [7]: Teoría económica II; Matemáticas III; Álgebra lineal aplicada; Teoría estadística III; Contabilidad administrativa; Matemática financiera I; English high intermediate
4 [9]: Teoría microeconómica I; Teoría microeconómica II; Teoría macroeconómica I; Teoría macroeconómica II; Econometría I; Econometría II; Economía pública I; Economía pública II; English advanced
5 [9]: Teoría microeconómica III; Teoría microeconómica IV; Teoría macroeconómica III; Teoría macroeconómica IV; Econometría III; Econometría IV; Economía pública III; Electiva I; Technical English I
6 [9]: Economía internacional I; Economía internacional II; Teoría y política monetaria I; Teoría y política monetaria II; Economía del trabajo I; Economía del trabajo II; Desarrollo económico I; Desarrollo económico II; Análisis de estados financieros
7 [8]: Economía internacional III; Teoría y política monetaria III; Economía del trabajo III; Desarrollo económico III; Finanzas I; Preparación y evaluación de proyectos I; Electiva II; Electiva III
8 [9]: Liderazgo y ética; Innovación y creatividad; Administración de empresas I; Análisis del entorno; Electiva IV; Práctica profesional I; Práctica profesional II; Proyecto de grado; Seminario de grado
"""),
    ("Ingeniería Comercial", "1yQIZQj-lQm0Sgnny5CeQ4x6HV7eMUZnr", """
1 [8]: Introducción a la economía; Administración de empresas I; Contabilidad básica; Matemáticas I; Computación I; Innovación y creatividad; Técnicas de comunicación escrita; English beginners
2 [8]: Microeconomía I; Macroeconomía; Gestión del talento humano; Contabilidad de costos I; Estadística I; Mercadotecnia I; Métodos y técnicas de investigación; English intermediate
3 [8]: Análisis del entorno; Administración de empresas II; Análisis de estados financieros; Matemática financiera I; Matemáticas II; Estadística II; Comportamiento del consumidor I; English high intermediate
4 [8]: Liderazgo y ética; Comportamiento organizacional; Contabilidad administrativa; Análisis multivariable; Comportamiento del consumidor II; Mercadotecnia II; Introducción al derecho empresarial; English advanced
5 [8]: Tributación; Presupuestos; Finanzas gerenciales I; Modelos cuantitativos I; Investigación de mercados I; Calidad y servicio al cliente; Administración de compras; Comercio exterior
6 [9]: Electiva I; Preparación y evaluación de proyectos I; Modelos cuantitativos II; Investigación de mercados II; Comunicación integrada de marketing; Estrategia y política de precios; Mercadotecnia internacional; Técnicas de negociación y comercialización; Práctica profesional I
7 [9]: Electiva II; Electiva III; Preparación y evaluación de proyectos II; Dirección estratégica; Sistema de inteligencia de mercados; Innovación y desarrollo del producto; Administración de ventas; Administración de canales de distribución; Práctica profesional II
8 [9]: Electiva IV; Electiva V; Administración internacional; Marketing estratégico; Simulación gerencial; Gestión de negocios digitales; Negocios y comercialización internacional; Proyecto de grado; Seminario de grado
"""),
    ("Ingeniería Financiera", "1uZWeN_XsIZ0gyyoq1uXMqHsfvYu0Ywv5", """
1 [8]: Fundamentos de economía I; Fundamentos de economía II; Contabilidad financiera I; Teoría estadística I; Matemáticas I; Computación I; Técnicas de comunicación escrita; English beginners
2 [7]: Teoría económica I; Contabilidad de costos I; Contabilidad financiera II; Teoría estadística II; Matemáticas II; Taller de estadística; English intermediate
3 [7]: Teoría económica II; Contabilidad de costos II; Matemática financiera I; Matemáticas III; Administración de empresas I; Teoría estadística III; English high intermediate
4 [8]: Sistemas de costos ABC; Contabilidad administrativa; Matemática financiera II; Análisis de estados financieros; Econometría I; Econometría II; Métodos y técnicas de investigación; English advanced
5 [10]: Presupuestos; Finanzas I; Tributación; Electiva I; Electiva II; Instituciones financieras; Introducción al derecho empresarial; Modelamiento financiero; Análisis del entorno; Práctica profesional I
6 [10]: Preparación y evaluación de proyectos I; Finanzas II; Electiva III; Mercado de valores; Gabinete de finanzas corporativas; Administración de créditos; Derecho financiero; Gestión de talento humano; Liderazgo y ética; Práctica profesional II
7 [8]: Preparación y evaluación de proyectos II; Valoración económica de empresas; Ingeniería financiera I; Gerencia de riesgos; Gerencia de tesorería; Electiva IV; Electiva V; Innovación y creatividad
8 [7]: Finanzas III; Simulación financiera; Ingeniería financiera II; Finanzas internacionales; Gabinete de mercado de valores; Electiva VI; Seminario de grado
"""),
    ("Ingeniería Civil", "1IVkTMXSk6-bmoDiSPxmR2lpGV2z3BbyA", """
1 [7]: Programación I; Diseño para ingeniería I; Álgebra lineal; Matemática para ingeniería I; Química I; Técnicas de comunicación escrita; English beginners
2 [6]: Diseño asistido por computadora II; Matemática para ingeniería II; Física I; Probabilidad y estadística; Innovación y creatividad; English intermediate
3 [7]: Topografía; Sistemas de información geográfica; Ecuaciones diferenciales; Matemática para ingeniería III; Mecánica de cuerpos rígidos; Física II; English high intermediate
4 [7]: Geología y geofísica; Métodos numéricos; Análisis estructural I; Mecánica de materiales I; Fundamentos de ingeniería eléctrica; Análisis del entorno; English advanced
5 [8]: Termodinámica y mecánica de fluidos I; Hidrología; Mecánica de suelos I; Materiales de construcción; Análisis estructural II; Mecánica de materiales II; Métodos y técnicas de investigación; Práctica profesional I
6 [7]: Mecánica de fluidos II; Medio ambiente y sistemas integrados de gestión; Mecánica de suelos II; Hormigón armado I; Procesos constructivos; Estructuras metálicas y de madera; Costos y presupuestos
7 [9]: Ingeniería sanitaria I; Obras hidráulicas; Carreteras I; Hormigón armado II; Maquinaria y equipo de construcción; Ingeniería de cimentaciones; Organización de obras; Liderazgo y ética; Práctica profesional II
8 [8]: Ingeniería sanitaria II; Electiva I; Ingeniería de tráfico; Hormigón pretensado; Diseño avanzado asistido por computadora; Gestión en seguridad de la construcción; Electiva II; Emprendedurismo
9 [6]: Electiva III; Carreteras II; Puentes; Estructuras especiales; Electiva IV; Seminario de grado
"""),
    ("Ingeniería de Sistemas Computacionales", "1-L3bgVEVb5RkkIMVGd04BXybMeNnIBa7", """
1 [7]: Álgebra lineal; Matemáticas para ingeniería I; Programación I; Introducción a la EDTI; Arquitectura y tecnología de computadoras; Técnicas de comunicación escrita; English beginners
2 [7]: Probabilidad y estadística; Matemáticas para ingeniería II; Física I; Programación II; Lógica formal; Sistemas lógicos; English intermediate
3 [7]: Ecuaciones diferenciales; Física II; Bases de datos relacionales; Programación III; Algorítmica I; Autómatas y calculabilidad; English high intermediate
4 [6]: Métodos numéricos; Sistemas operativos I; Ingeniería de software; Programación funcional; Algorítmica II; English advanced
5 [7]: Teleinformática; Patrones de diseño; Certificación I; Compilación; Innovación y creatividad; Métodos y técnicas de investigación; Práctica de inducción profesional
6 [7]: Electiva I; Aplicaciones con redes; Proyecto de ingeniería de software; Certificación II; Análisis del entorno; Liderazgo y ética; Práctica interna
7 [7]: Electiva II; Sistemas distribuidos; Bases de datos avanzadas; Certificación III; Inteligencia artificial; Infografía; Práctica profesional I
8 [8]: Electiva III; Electiva IV; Gestión de proyectos informáticos; Tópicos selectos en TIC; Tópicos selectos en inteligencia artificial; Preparación y evaluación de proyectos; Emprendedurismo; Práctica profesional II
9 [4]: Electiva V; Tópicos selectos en ingeniería de software; Robótica; Seminario de grado
"""),
    ("Ingeniería Electromecánica", "1sdXJFWMOGgj2iKHsz-Myj3slqZmSCLOS", """
1 [7]: Arquitectura y tecnología de computadoras; Técnicas de comunicación escrita; Álgebra lineal; Matemática para ingeniería I; Introducción a EDTI; Programación I; English beginners
2 [7]: Innovación y creatividad; Matemática para ingeniería II; Física I; Diseño para ingeniería; Herramientas informáticas para ingeniería; Química I; English intermediate
3 [7]: Ecuaciones diferenciales; Análisis de señales y sistemas; Física II; Mecánica de cuerpos rígidos; Probabilidad y estadística; Análisis del entorno; English high intermediate
4 [6]: Métodos numéricos; Circuitos eléctricos I; Mecánica de materiales I; Termodinámica; Materiales para ingeniería; English advanced
5 [8]: Métodos y técnicas de investigación; Liderazgo y ética; Circuitos eléctricos II; Diseño mecánico I; Mecanismos; Diseño asistido por computadora; Tecnología mecánica; Práctica profesional I
6 [6]: Electrónica aplicada I; Conversión de energía electromecánica; Diseño mecánico II; Transmisión de calor; Procesos de manufactura de metales; Procesos de manufactura de no metales
7 [8]: Ingeniería de control; Electiva I; Electrónica aplicada II; Sistemas de potencia; Energía y maquinaria eléctrica; Energía y maquinaria térmica; Electiva II; Práctica profesional II
8 [7]: Energías alternativas; Electiva III; Emprendedurismo; Centrales y subestaciones; Instalaciones eléctricas; Mantenimiento industrial I; Sistemas hidráulicos y neumáticos
9 [5]: Electiva IV; Certificación energética; Proyecto de integración tecnológica; Robótica; Seminario de grado
"""),
    ("Ingeniería Electrónica y Telecomunicaciones", "1B9ZQ4AY-NqxHuklA4ypn01mWkOyhE71p", """
1 [7]: Álgebra lineal; Matemáticas para ingeniería I; Introducción a la EDTI; Programación I; Arquitectura y tecnología de computadoras; Técnicas de comunicación escrita; English beginners
2 [7]: Probabilidad y estadística; Matemáticas para ingeniería II; Física I; Programación II; Sistemas lógicos; Innovación y creatividad; English intermediate
3 [6]: Ecuaciones diferenciales; Análisis de señales y sistemas; Física II; Circuitos eléctricos I; Teleinformática; English high intermediate
4 [7]: Métodos numéricos; Ondas electromagnéticas y acústicas; Circuitos eléctricos II; Líneas de transmisión; Instrumentación y medidas electrónicas; Aplicaciones con redes; English advanced
5 [8]: Procesamiento digital de señales; Óptica y física moderna; Electrónica aplicada I; Teoría de las telecomunicaciones; Electiva I; Análisis del entorno; Métodos y técnicas de investigación; Práctica profesional I
6 [6]: Electrónica digital; Electrónica aplicada II; Antenas; Comunicaciones ópticas; Electiva II; Electiva III
7 [8]: Ingeniería de control; Sistemas embebidos; Electrónica avanzada; Redes de transporte; Redes conmutadas; Planificación y normativa en telecomunicaciones; Liderazgo y ética; Práctica profesional II
8 [6]: Energías alternativas; Electrónica de potencia; Sistemas de comunicaciones móviles; Redes de alta velocidad; Proyecto de ingeniería de telecomunicaciones; Emprendedurismo
9 [4]: Robótica; Tecnología de microondas y satélites; Electiva IV; Seminario de grado
"""),
    ("Ingeniería Industrial y de Sistemas", "14R9GKPNniwSb-sjpIHEsqsdePGyPm8KG", """
1 [7]: Programación I; Matemáticas para ingeniería I; Álgebra lineal; Técnicas de comunicación escrita; Diseño para ingeniería; Química I; English beginners
2 [7]: Programación II; Matemáticas para ingeniería II; Probabilidad y estadística; Análisis del entorno; Física I; Innovación y creatividad; English intermediate
3 [7]: Programación III; Ecuaciones diferenciales; Matemáticas para ingeniería III; Introducción a pensamiento sistémico; Física II; Diseño asistido por computadora; English high intermediate
4 [7]: Bases de datos relacionales; Métodos numéricos; Dinámica de sistemas; Sistemas integrados de gestión; Métodos y técnicas de investigación; Materiales para ingeniería; English advanced
5 [8]: Procesos industriales I; Investigación de operaciones I; Metodología de sistemas; Análisis y diseño de experimentos; Ingeniería de producción I; Costos industriales; Tecnología mecánica; Práctica profesional I
6 [7]: Procesos industriales II; Investigación de operaciones II; Modelación estructural de sistemas; Control estadístico de la calidad; Ingeniería de producción II; Contabilidad administrativa; Procesos de manufactura de no metales
7 [9]: Sistemas de información gerencial; Simulación; Diseño de sistemas; Electiva I; Ingeniería de producción III; Logística integral; Ingeniería económica y financiera; Gestión de talento humano; Práctica profesional II
8 [8]: Seguridad industrial; Electiva II; Liderazgo y ética; Sistemas de gestión de la inocuidad alimentaria; Gestión del mantenimiento; Mercadotecnia; Preparación y evaluación de proyectos I; Administración de proyectos
9 [5]: Electiva III; Dirección estratégica; Emprendedurismo; Preparación y evaluación de proyectos II; Seminario de grado
"""),
    ("Marketing y Logística", "1GcYf0DN5KqJoK4GCiIodY-KBRdNJPdEp", """
1 [8]: Introducción a la economía; Innovación y creatividad; Matemáticas I; Computación I; Contabilidad básica; Administración de empresas I; Técnicas de comunicación escrita; English beginners
2 [8]: Microeconomía I; Macroeconomía; Mercadotecnia I; Estadística I; Contabilidad de costos I; Gestión del talento humano; Métodos y técnicas de investigación; English intermediate
3 [8]: Administración de la cadena de suministros; Análisis del entorno; Mercadotecnia II; Estadística II; Matemática financiera I; Liderazgo y ética; Herramientas publicitarias; English high intermediate
4 [8]: Administración de canales de distribución; Comportamiento del consumidor I; Calidad y servicio al cliente; Análisis multivariable; Contabilidad administrativa; Presupuestos; Introducción al derecho empresarial; English advanced
5 [9]: Administración de ventas; Comercio exterior; Semiótica; Investigación de mercados I; Modelos cuantitativos I; Administración financiera; Packaging; Franquicias; Práctica profesional I
6 [9]: Estrategia logística; Mercadotecnia internacional; Comportamiento del consumidor II; Investigación de mercados II; Merchandising; Estrategia y política de precios; Marketing interno; Comunicación integrada de marketing; Electiva I
7 [9]: Trade marketing; Comportamiento del consumidor III; Sistema de inteligencia de mercados; Innovación y desarrollo del producto; Preparación y evaluación de proyectos I; Asesoría de marcas personales; Marketing digital; Organización de eventos; Práctica profesional II
8 [9]: Electiva II; Electiva III; Marketing estratégico; Electiva IV; Electiva V; Plan de marketing; Gestión de marcas; Gerencia de promoción y publicidad; Seminario de grado
"""),
]


def leer(programa: str, ident: str, malla: str) -> list[tuple]:
    sin_electivas = []
    for linea in malla.strip().splitlines():
        numero, cajas, nombres = re.fullmatch(r"(\d+) \[(\d+)\]: (.+)", linea).groups()
        materias = nombres.split("; ")
        if len(materias) != int(cajas):
            raise ValueError(f"{programa}, semestre {numero}: {len(materias)} materias, no {cajas}")
        sin_electivas.append(f"{numero}: " + "; ".join(m for m in materias if not m.startswith("Electiva ")))
    return leer_malla(UPB, programa, "grado", DRIVE + ident, "\n".join(sin_electivas))


def filas() -> list[tuple]:
    return [fila for plan in PLANES for fila in leer(*plan)]


def main() -> None:
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(filas())
    print(len(filas()), "filas,", len(PLANES), "programas")


if __name__ == "__main__":
    main()
