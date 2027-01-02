"""UTEC (Uruguay): the plans `utec.py` cannot read by itself.

- Intermediate titles (tecnólogos) that share the document of a longer career: its first six semesters.
- Scanned documents, drawings and tables with split cells, copied by hand with the credits they print; each semester has to
  add up to the credits it declares. "+n" are credits that are not a subject of the plan: UTECinnova / Programas Especiales,
  Vinculación con el medio and electives.

Usage: python -m rumbo_scraper.paises.mallas_utec_titulos OUT.tsv"""
import csv
import re
import sys

from rumbo_scraper.paises import planes, utec
from rumbo_scraper.paises.mallas_uruguay_copiadas import materias

UTEC = "universidad-tecnologica-del-uruguay"
CARRERAS = "https://utec.edu.uy/es/que-estudiar/carreras/"
_NO_MATERIA = re.compile(r"(?i)^(programas especiales|optativas?\b|electiva)")

# Tecnólogo -> (address, units of semesters 1-6 its document marks as not compulsory for this title)
DE_SEIS_SEMESTRES = {
    "Tecnólogo en Análisis y Gestión de Datos": ("tecnologo-en-analisis-y-gestion-de-datos", {
        "Física para Ingeniería de Datos e IA", "Teoría de Autómatas y Lenguajes Formales", "Métodos de Optimización"}),
    "Tecnólogo en Energías Renovables": ("tecnologo-en-energias-renovables", set()),
    "Tecnólogo en Logística": ("tecnologo-en-logistica", set()),
    "Tecnólogo en Jazz y Música Creativa": ("tecnologo-en-jazz-y-musica-creativa", set()),
    "Tecnólogo en Mecatrónica": ("tecnologo-en-mecatronica", set()),
}

AGROAMBIENTAL = [
    (50, "Química General 8|Física General 8|Métodos Cuantitativos I 8|Introducción al SIG y pensamiento espacial 8|"
         "Elementos de Cartografía y Topografía 8|Proyecto Integrador: SIG / CyT 4|Inglés 4|+2"),
    (50, "Química Agrícola 8|Óptica 8|Métodos Cuantitativos II 8|Sensoramiento Remoto 8|Ciencias de la Tierra 8|"
         "Proyecto Integrador: SR 4|+4|+2"),
    (41, "Biología y Biodiversidad 7|Salud Vegetal y Animal 7|Clima y Agrometeorología 5|Agricultura de Precisión (AP) 7|"
         "Programación Aplicada I 5|Proyecto Integrador: AP 4|+4|+2"),
    (40, "Fisiología y Nutrición Vegetal 7|Programación Aplicada II 5|Cambio Climático y Manejo de Recursos Naturales 6|"
         "Análisis y Modelamiento de Datos 7|Sistemas Agropecuarios, Agroindustriales y Medio Ambiente 5|"
         "Proyecto Integrador: MRN / AI 4|+4|+2"),
    (43, "Química Ambiental 6|Sistemas de Observación Terrestre 7|Manejo Integrado de Plagas y Enfermedades 6|"
         "Hidrología e Hidrogeología 7|Diseño Experimental 6|Práctica Profesional Curricular 5|+4|+2"),
    (40, "Polución y Remediación 6|Calidad de Aguas 6|Geoestadística 5|Ordenamiento Ambiental 7|"
         "Formulación, evaluación y gestión de proyectos 6|Proyecto Integrador Tecnólogo 4|+4|+2"),
    (42, "Indicadores Ambientales 6|Fruticultura y Horticultura 7|Agricultura Orgánica y Agroecología 8|"
         "Metodología de la Investigación 6|Proyecto Integrador: AOA/ IA 4|Proyecto I 5|+4|+2"),
    (44, "Monitoreo Ambiental 7|Gestión de Recursos Hídricos 6|Silvicultura de Precisión 7|Seguridad Alimentaria y Nutricional 4|"
         "Ecología y Sustentabilidad 5|Proyecto Integrador: SP/MA 4|Proyecto II 5|+4|+2"),
    (44, "Políticas Ambientales 6|Marketing & Comunicación Verde 6|Evaluación de Impacto Ambiental 5|Investigación de operaciones 6|"
         "Bioeconomía 6|Proyecto Integrador Bio 4|Proyecto III 5|+4|+2"),
    # the document says 40, its rows 38 (it gives 7 credits to the 120 hours of Gestión Ambiental)
    (38, "Gestión Ambiental 7|Economía Ambiental 5|Mercados y Políticas Ambientales Internacionales 5|Gestión de Emprendimientos 5|"
         "Proyecto Integrador: GA/EA/GE 4|Proyecto IV 6|+4|+2")]

BIOMEDICA = [  # the yearly units print their credits only in the semester they end
    (41, "Álgebra, Análisis y Geometría Analítica 8|Mecánica, Ondas y Calor 10|Química General e Inorgánica 9|"
         "Taller Inicial de Tecnologías (Anual) 0|Salud & Sociedad 8|+2|Inglés 1 4"),
    (51, "Números Complejos y Ecuaciones Diferenciales 8|Electricidad y Magnetismo 10|Química Orgánica y Biológica 9|+8|"
         "Anatomía y Fisiología Humanas 10|+2|Inglés 2 4"),
    (52, "Óptica y Radiaciones 10|Electrónica Analógica 10|Electrotecnia 9|Instalaciones Hospitalarias 9|"
         "Programación de Computadoras 8|+2|Inglés 3 4"),
    (45, "Electrofisiología Clínica 10|Electrónica Digital 10|Mecánica, Máquinas y Materiales 9|Imágenes Médicas 10|"
         "Práctica Profesional Curricular A 0|+2|Inglés 4 4"),
    (55, "Seguridad Eléctrica y Radiante 10|Normativa sobre Equipamiento Médico 8|Taller de Mantenimiento de Equipos Médicos 10|"
         "Matemática Avanzada I 9|+12|+2|Inglés 5 4"),
    (58, "Instrumental de Laboratorio Clínico 9|Informática Médica 8|Instrumentación Médica Complementaria 10|"
         "Matemática Avanzada II 9|Física Avanzada 8|Proyecto Final de Titulación (a nivel de Tecnólogo) 8|+2|Inglés 6 4"),
    (39, "Fisiopatología 9|Radiaciones No-ionizantes 7|Programación Digital Avanzada 7|Legislación para la Salud 5|"
         "Economía para la Salud 5|+2|Inglés 7 4"),
    (38, "Bioestadística 7|Señales y Sistemas 8|Biomecánica y Biomateriales 7|Metodología de la Investigación 5|"
         "Higiene y Seguridad en Ambientes Hospitalarios 5|+2|Inglés 8 4"),
    (41, "Radioterapia 7|Gestión de Sistemas de Salud 9|Investigación Clínica y Bioética 5|+8|Práctica Profesional Curricular B 6|"
         "+2|Inglés 9 4"),
    (30, "Telesalud y Telemedicina 8|+8|Proyecto Final de Titulación (a nivel de Ingeniero) 8|+2|Inglés 10 4")]

AGUA = [
    (44, "Matemática I 8|Física I 8|Química General 8|Gestión del Agua en el Desarrollo Rural Sostenible 8|Proyecto Integrador I 6|+2|"
         "Inglés I 4"),
    (44, "Matemática II 8|Física II 8|Físico-Química 8|Geografía Física 4|Introducción a las Ciencias Biológicas 4|"
         "Proyecto Integrador II 6|+2|Inglés II 4"),
    (46, "Mecánica de Fluidos e Hidráulica 6|Estadística I 6|Cartografía y Topografía Digital 6|"
         "Sistemas Productivos y Medio Ambiente 4|Química Ambiental 6|Fisiología Vegetal 6|Proyecto Integrador III 6|+2|Inglés III 4"),
    (50, "Hidrología 6|Microbiología Ambiental 6|Manejo de Cultivos Bajo Riego 6|Manejo de Suelos 6|"
         "Introducción a la Gestión Ambiental 4|Clima y Agrometeorología 4|Laboratorio de Análisis Ambiental 6|"
         "Proyecto Integrador IV 6|+2|Inglés IV 4"),
    (48, "Biotecnología Ambiental 8|Metodología de la Investigación 4|Efluentes y Residuos 8|Métodos y Sistemas de Riego y Drenaje 8|"
         "Política de Aguas y Normativa Ambiental del Uruguay 4|Ecología Agraria y Sustentabilidad 4|Proyecto Integrador V 6|+2|Inglés V 4"),
    (46, "Operación y Mantenimiento de Plantas de Potabilización y Tratamiento de Efluentes 5|"
         "Diseño, Operación y Mantenimiento de Sistemas de Riego 9|Potabilización de Agua 4|Fertirrigación en Cultivos Intensivos 4|"
         "Operación y Procesos Unitarios 4|Gestión Integrada de Recursos Hídricos 8|Proyecto Integrador VI 6|+2|Inglés VI 4"),
    (44, "Estadística II 8|Hidráulica de Conducción e Hidrometría 8|Hidrología Subterránea 4|Ingeniería de Procesos 8|"
         "GIS y Bases de Datos 4|Proyecto Integrador VII 6|+2|Inglés VII 4"),
    (44, "Investigación de Operaciones 4|Hidroinformática 8|Ingeniería de Riego por Gravedad 8|Cinética y Cálculo de Reactores 8|"
         "Diseño de Plantas de Potabilización de Agua 4|Proyecto Integrador VIII 6|+2|Inglés VIII 4"),
    (44, "Obras Hidráulicas I 6|Ingeniería de Riego a Presión 6|Software de Diseño de Riego 6|"
         "Diseño de Plantas de Tratamiento de Efluentes y Residuos 6|Formulación, Evaluación y Gestión de Proyectos 4|"
         "Gestión de Distritos y Unidades de Riego 4|Proyecto Integrador IX 6|+2|Inglés IX 4"),
    (42, "Obras Hidráulicas II 6|Modelado de Plantas de Tratamiento de Efluentes 4|Proyección Empresarial 4|Equipos de Bombeo 8|"
         "Automatización y Telecontrol de Sistemas de Riego 8|Proyecto Integrador X 6|+2|Inglés X 4")]

CONTROL = [
    (44, "Cálculo I 9|Química 5|Introducción a la Mecatrónica Industrial 4|Herramientas CAD 7|Algoritmos y Programación en C 9|Inglés I 4|"
         "Metodología de la Investigación y Producción Científica 4|+2"),
    (50, "Cálculo II 9|Geometría Analítica y Álgebra Lineal I 9|Ciencias de los Materiales 5|Física I 8|"
         "Programación Orientada a Objetos 9|Proyecto Integrador I 4|Inglés II 4|+2"),
    (54, "Análisis de Circuitos Eléctricos 9|Manufactura Asistida por Computadora 7|Señales y Sistemas Lineales 7|Física II 8|"
         "Diseño Lógico 9|Proyecto Integrador II 4|Inglés III 4|Ética Profesional y Legislación Laboral 4|+2"),
    (52, "Electrónica Analógica 9|Resistencia de Materiales 7|Introducción a los Sistemas de Control 9|Fenómenos de Transporte 4|"
         "Microcontroladores 9|Proyecto Integrador III 4|Inglés IV 4|Seguridad Laboral y Salud Ocupacional 4|+2"),
    (47, "Mecánica Aplicada a Máquinas 7|Actuadores Electromecánicos 8|Hidráulica y Neumática 7|Informática Industrial 8|"
         "Electrotécnica 7|Proyecto Integrador IV 4|Inglés V 4|+2"),
    (41, "Proyecto Final de Titulación Intermedia 6|Introducción a la Robótica Industrial 9|Instrumentación Industrial 8|"
         "Redes Industriales 8|Inglés VI 4|Administración de Organizaciones y Gestión de Proyectos 4|+2"),
    (43, "Cálculo III 9|Mecánica Clásica 7|Geometría Analítica y Álgebra Lineal II 7|Sistemas de Supervisión 5|Electromagnetismo 9|"
         "Inglés VII 4|+2"),
    (45, "Ecuaciones Diferenciales 9|Sistemas de Control en Tiempo Discreto 7|Termodinámica 9|"
         "Modelado y Control de Sistemas a Eventos Discretos 7|Cálculo Numérico 7|Inglés VIII 4|+2"),
    (49, "Procesos de Fabricación Mecánica para la Automatización 5|Modelado y Simulación de Procesos 6|"
         "Electrónica de Potencia y Control 9|Emprendedurismo 4|Inteligencia Artificial 6|+6|Probabilidad y Estadística 7|Inglés IX 4|+2"),
    (28, "Proyecto Final de Carrera 15|+7|Inglés X 4|+2")]

TECNOLOGIAS = [
    (45, "Introducción y Perspectivas de las TI 2|Fundamentos e Introducción a la Programación 10|Análisis de Requerimientos 6|"
         "Base de Datos: Conceptos y Diseño 6|Metodologías de Testing Funcional 5|Proyecto Semestre 1 / Caso de Estudio 6|+2|Inglés 1 4|+4"),
    (45, "Algoritmos y Patrones de Diseño 10|Programación SQL 8|Implementación del Testing Funcional 5|"
         "Fundamentos de Arquitectura, Ciberseguridad y Cloud 7|Proyecto Semestre 2 / Proyecto de Desarrollo 7|+2|Inglés 2 4|+2"),
    (45, "Redes/ Infraestructura e Interconexión 12|Gestión de Ingeniería de Software 5|Programación Backend 7|"
         "Metodologías de Desarrollo 3|Diseño y Experiencia de Usuario 3|"
         "Proyecto Semestre 3 / Proyecto Desarrollo e Infraestructura 5|+2|+4|+2|+2"),
    (45, "Sistemas Operativos de Red y Virtualización 9|Seguridad y Auditoria de Redes 6|Programación Frontend 7|Datawarehousing 4|"
         "Proyecto Semestre 4 / Proyecto Final Tecnicatura 9|+2|+4|+2|+2"),
    (45, "Programación en Dispositivos Móviles 6|Bases de Datos No Relacionales 6|Gestión de la Calidad 4|Data Science 7|"
         "Derecho Informático y Normativa Asociada 2|Gestión de Proyectos 5|Automatización del Testing 5|+2|+4|+2|+2"),
    (45, "Inteligencia Artificial Aplicada 7|Programación Funcional 5|Arquitectura y Modelos de Cloud Computing 11|"
         "Testing de Performance 4|Ciberseguridad en Ambientes de Cloud 6|Ética Tecnología y Sociedad 2|+2|+4|+2|+2"),
    (45, "Fundamentos de Robótica y Sistemas Autónomos 6|Gestión de la Ciberseguridad 12|Taller de Ciberseguridad 5|"
         "Introducción a DevOps 7|Anteproyecto 5|+2|+4|+2|+2"),
    (45, "Taller DevOps 8|Preparación Proyecto Final 2|Proyecto Final de Licenciatura 25|+2|+4|+2|+2")]

SISTEMAS = [
    (23, "Lógica de Programación 6|Matemática básica y razonamiento lógico 4|Relaciones humanas, ética y ciudadanía 2|"
         "Comunicación y expresión en Español y Portugués 3|Ingeniería de Requisitos 4|Introducción a la informática 4"),
    (23, "Programación orientada a objetos I 4|Estructura de datos 3|Probabilidad y estadística aplicada 4|Inglés I 2|"
         "Producción textual 2|Proyecto de software 4|Bases de datos relacionales I 4"),
    (23, "Programación orientada a objetos II 4|Programación Web I 4|Procesos y calidad del software 4|Metodología Científica 2|"
         "Bases de datos relacionales II 4|Sistemas operacionales 3|Inglés II 2"),
    (23, "Programación Web II 4|Programación Mobile I 4|Computación aplicada I 2|Computación aplicada II 3|"
         "Verificación y validación y Pruebas de Software 4|Base de datos NoSQL 3|Patrones de diseño de proyecto 3"),
    (23, "Programación Mobile II 4|Computación aplicada III 4|Medición y Análisis 4|Interfaz Hombre - ordenador 3|"
         "Implementación y Mantenimiento de Software 4|Redes de Computadoras 4"),
    (19, "Computación aplicada IV 4|Gestión de Proyectos 4|Sistemas Distribuidos 2|Emprendedurismo 3|"
         "Seguridad y Auditoría de Sistemas 4|Sociedad y Tecnología 2")]

INDUSTRIAL_MECANICO = [  # Diario Oficial, annex II; only the units annex I calls compulsory
    (None, "Matemática 1|Introducción a la ciencia de los materiales|Taller 1: Ajuste y montaje|Taller 2: Metrología|"
           "Taller 3: Máquinas herramientas|Taller 4: Motores de combustión interna|Taller 5: Soldadura"),
    (None, "Matemática 2|Física 1|Metalurgia física|Costos para ingeniería"),
    (None, "Matemática 3|Física 2|Comportamiento mecánico de los materiales"),
    (None, "Introducción a la termodinámica|Introducción a la mecánica de los fluidos|Introducción a la electrotecnia|"
           "Gestión de mantenimiento"),
    (None, "Transferencia de momento, calor y masa|Máquinas para fluidos|Maquinas eléctricas|Instrumentación y Control"),
    (None, "Pasantía")]

ALIMENTARIO = [
    (None, "Seguridad y Operaciones en el Laboratorio|Cálculo I|Intr. a las C. Biológicas|Química General e Inorgánica|Física I|Inglés I"),
    (None, "Química Analítica I|Cálculo II|Química Orgánica I|Física II|Estadística Aplicada|Inglés II"),
    (None, "Química Analítica II|Fisicoquímica General|Microbiología I|Seguridad y Legislación Industrial|Procesos Industriales I|"
           "Química Orgánica II|Inglés III"),
    (None, "Fisicoquímica Industrial|Microbiología II|Control de Calidad de Laboratorio y Procesos|Procesos Industriales II|"
           "Sanidad e Higiene industrial|Intr. a Servicios Industriales|Nutrición I|Ingles IV"),
    (None, "Química de los Alimentos|Propiedades Físicas de los Alimentos|Análisis Microbiológico de los Alimentos|"
           "Análisis Químico de los Alimentos|Investigación Aplicada I|Nutrición II|Ingles V"),
    (None, "Legislación Alimentaria y Normativas Certificables|Bioestadística|Tecnologías de la Conservación I|Operaciones Unitarias I|"
           "Análisis Instrumental|Investigación Aplicada II|Ingles VI"),
    (None, "Biotecnología en los alimentos|Tecnologías de la Conservación II|Evaluación Sensorial|Operaciones Unitarias II|"
           "Investigación Aplicada III|Ingles VII"),
    (None, "Impacto Ambiental de la Industria|Toxicología e Inocuidad Alimentaria|Inocuidad, BPM y HACCP|Investigación Aplicada IV|"
           "Ingles VIII")]

LACTEOS = [  # ISPL, ICTL and PIL are printed only as initials
    (None, "Química General|ISPL|ICTL|PIL|Proyecto de Inducción a la Investigación|Matemática I|Inglés I"),
    (None, "Matemática II|Química Analítica|Inglés II"),
    (None, "Estadística I|Bioquímica|Gestión de industrias lácteas|Matemática III|Inglés III"),
    (None, "Química de Leche y Productos Lácteos I|Microbiología alimentaria|Análisis de Productos Lácteos|Ingles IV"),
    (None, "Microbiología de Lácteos|Inocuidad y legislación|Química de Leche y Productos Lácteos II|Fisicoquímica I|Ingles V"),
    (None, "Procesos para la Industria Láctea I|Estadística II|Práctica Profesional Curricular|Fisicoquímica II|Ingles VI"),
    (None, "Procesos para la Industria Láctea II|Tecnología de Productos Lácteos I|"
           "Desarrollo de Productos Lácteos y Evaluación sensorial|Proyecto final de I+D+i|"
           "Ingeniería de procesos para la industria láctea I|Ingles VII"),
    (None, "Producción Sostenible en Industrias Lácteas|Tecnología de Productos Lácteos II|"
           "Ingeniería de procesos para la industria láctea II|Ingles VIII")]

INFORMATICA = [
    (None, "Principios de Programación|Arquitectura de Computadoras|Matemática Discreta y Lógica I|Matemáticas"),
    (None, "Estructuras de Datos y Algoritmos|Sistemas Operativos|Matemática Discreta y Lógica II|Base de Datos I"),
    (None, "Programación Avanzada|Redes de Computadoras|Base de Datos II"),
    (None, "Programación de Aplicaciones|Administración de Infraestructura|Ingeniería de Software"),
    (None, "Pasantía Laboral"),
    (None, "Proyecto")]

# (programme, level, address, semesters)
POR_SEMESTRE = [
    ("Ingeniería Agroambiental", "grado", "ingenieria-agroambiental", AGROAMBIENTAL),
    ("Tecnológo Agroambiental", "grado", "ingenieria-agroambiental", AGROAMBIENTAL[:6]),
    ("Ingeniería Biomédica", "grado", "ingenieria-biomedica", BIOMEDICA),
    ("Tecnólogo en Ingeniería Biomédica", "tecnicatura", "ingenieria-biomedica", BIOMEDICA[:6]),
    ("Ingeniería en Agua y Desarrollo Sostenible", "grado", "ingenieria-en-agua-y-desarrollo-sostenible", AGUA),
    ("Tecnólogo en Agua y Desarrollo Sostenible", "tecnicatura", "ingenieria-en-agua-y-desarrollo-sostenible", AGUA[:6]),
    ("Ingeniería en Control y Automática", "grado", "ingenieria-en-control-y-automatica", CONTROL),
    ("Tecnólogo en Mecatrónica Industrial", "tecnicatura", "ingenieria-en-control-y-automatica", CONTROL[:6]),
    ("Licenciatura en Tecnologías de la Información", "grado", "licenciatura-en-tecnologias-de-la-informacion", TECNOLOGIAS),
    ("Tecnicatura en Tecnologías de la Información", "tecnicatura", "licenciatura-en-tecnologias-de-la-informacion", TECNOLOGIAS[:4]),
    ("Tecnólogo en Análisis y Desarrollo de Sistemas", "tecnicatura", "tecnologo-en-analisis-y-desarrollo-de-sistemas", SISTEMAS),
    ("Tecnólogo Industrial Mecánico", "tecnicatura", "tecnologo-industrial-mecanico", INDUSTRIAL_MECANICO),
    ("Licenciatura en Análisis Alimentario", "grado", "licenciatura-en-analisis-alimentario", ALIMENTARIO),
    ("Tecnicatura en Procesos y Análisis Químico", "tecnicatura", "tecnicatura-en-procesos-y-analisis-quimico", ALIMENTARIO[:4]),
    ("Licenciatura en Ciencia y Tecnología de Lácteos", "grado", "licenciatura-en-ciencia-y-tecnologia-de-lacteos", LACTEOS),
    ("Tecnólogo en Ciencia y Tecnología de Lácteos", "tecnicatura", "tecnologo-en-ciencia-y-tecnologia-de-lacteos", LACTEOS[:6]),
    ("Tecnológo en Informática", "grado", "tecnologo-en-informatica", INFORMATICA)]

# (programme, level, address, [(year or "", period, credits declared or None, units)]); no year where the plan is by modules
POR_BLOQUES = [
    ("Tecnólogo en Manejo de Sistemas de Producción Lechera", "tecnicatura", "tecnologo-en-manejo-de-sistemas-de-produccion-lechera", [
        (1, "", None, "Desarrollo humano 1|Gestión 1|Inglés 1|Producción animal aplicada a los SPL|Producción de forraje aplicada a los SPL|"
                      "Prácticas de producción animal aplicada a los SPL|Prácticas de producción de forraje aplicada a los SPL|"
                      "Química aplicada a los SPL|Taller integrador 1"),
        (2, "", None, "Comunidad de prácticas|Desarrollo humano|Gestión 2|Inglés 2|Producción animal aplicada a los SPL 2|Proyecto|"
                      "Taller integrador 2|Práctica profesional en empresa formadora")]),
    ("Tecnicatura en Comunicación Creativa y Entretenimiento Digital", "tecnicatura",
     "tecnicatura-en-comunicacion-creativa-y-entretenimiento-digital", [
         ("", "transversales", None, "Pensamiento creativo aplicado|Diseño centrado en seres humanos|Gestión de proyectos creativos|"
                                     "Liderazgo y trabajo colaborativo|Inglés I|Inglés II|Inglés III|Inglés VI|Datos e Inteligencia Artificial"),
         ("", "desarrollo de videojuegos", None, "Fundamentos de Programación para Videojuegos|Construcción de prototipos interactivos 2D/3D|"
                                                 "Sistemas de Juego y Scripting Avanzado"),
         ("", "postproducción audiovisual", None, "Edición y montaje digital|Efectos visuales y colorización|Narrativas audiovisuales"),
         ("", "ilustración y animación digital", None, "Dibujo digital e ilustración conceptual|Técnicas de animación 2D/3D|"
                                                       "Diseño de personajes y storyboarding"),
         ("", "comunicación digital", None, "Narrativas digitales y storytelling|Estrategias de comunicación multicanal|"
                                            "Laboratorio de campañas digitales")]),
    # the modules every student takes; the sectoral ones (dairy, rice, fruit, honey) are chosen
    ("Tecnólogo en Ciencias Gastronómicas y de Alimentación", "tecnicatura", "tecnologo-en-ciencias-gastronomicas-y-de-alimentacion", [
        ("", "módulo básico científico y culinario", 46, "Química General 8|Bioquímica de Alimentos 10|Matemáticas I 11|"
                                                         "Fundamentos y Técnicas Culinarias 10|Proyecto de Inducción a la Investigación 7"),
        ("", "módulo de unidades transversales", 41, "Microbiología Alimentaria 10|Desarrollo de productos y Evaluación Sensorial 9|"
                                                     "Inocuidad y Legislación Alimentaria 9|Producción sostenible de alimentos 9|"
                                                     "Nutrición y Salud Humana 4"),
        ("", "módulo de innovación en ciencias gastronómicas", 50, "Gastronomía saludable 7|Sistemas Dispersos 9|"
                                                                   "Procesos de cocción y preservación 10|"
                                                                   "Laboratorio integrador gastronómico 14|Innovación en gastronomía 10")])]


def direccion(slug: str) -> str:
    return f"{CARRERAS}{slug}/plan-de-estudios/"


def copiadas() -> list[tuple]:
    filas = []
    bloques = [(p, n, s, [((i + 1) // 2, f"semestre {i}", c, m) for i, (c, m) in enumerate(semestres, 1)])
               for p, n, s, semestres in POR_SEMESTRE] + POR_BLOQUES
    for programa, nivel, slug, lista in bloques:
        for anio, periodo, declarados, bloque in lista:
            nombres, suma = materias(bloque, declarados is not None)
            if declarados is not None and suma != declarados:
                raise ValueError(f"{programa}, {periodo}: suma {suma} y declara {declarados}")
            filas += [("URY", UTEC, programa, nivel, anio, periodo, n, direccion(slug)) for n in nombres]
    return filas


def seis_semestres(unidades: list[tuple], excluidas: set[str]) -> list[tuple]:
    """The units of the first six semesters, without the ones the title does not require nor the slots."""
    plan = [(a, p, n) for a, p, n in unidades
            if int(p.split()[-1]) <= 6 and n not in excluidas and not _NO_MATERIA.search(n)]
    if {int(p.split()[-1]) for _, p, _ in plan} != set(range(1, 7)):
        raise ValueError("no están los seis semestres")
    if faltan := excluidas - {n for _, _, n in unidades}:
        raise ValueError(f"no aparecen en el documento: {faltan}")
    return plan


def main() -> None:
    filas = copiadas()
    for programa, (slug, excluidas) in DE_SEIS_SEMESTRES.items():
        documento = planes.descargar(direccion(slug))
        unidades = utec.materias_del_plan(documento)
        if len(unidades) < 8:
            unidades = utec.materias_de_grilla(documento)
        filas += [("URY", UTEC, programa, "tecnicatura", a, p, n, direccion(slug)) for a, p, n in seis_semestres(unidades, excluidas)]
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(filas)
    print(len(filas), "filas", len({f[2] for f in filas}), "programas")


if __name__ == "__main__":
    main()
