"""Bolivia: Universidad Mayor de San Andrés and Universidad Juan Misael Saracho, from the plan each career publishes on its own
site. Every career has its own layout, so the plans are transcribed here and the loader checks each name against the document.

Only compulsory subjects: electives, and the subjects of one mention ("orientación"), are left out. One line per semester
("1: a; b") or, in the annual plans, per year ("año 1: a; b"); an address alone means that the following lines come from another document.

Usage: python -m rumbo_scraper.paises.mallas_umsa OUT.tsv"""
import csv
import re
import sys

from rumbo_scraper.paises import planes

UMSA, UAJMS = "universidad-mayor-de-san-andres", "universidad-autonoma-juan-misael-saracho"

PLANES = [
    (UMSA, "Economía", "grado", "https://economia.umsa.bo/documents/1712416/14662004/PENSUN+2012+COMPLEMENTADO+-+Innovaci%C3%B3n+Curricular+Res.+H.C.F.+No.1264-2025.pdf/510c0233-0453-f4b4-4631-7f267430bb89", """
1: Economía política I; Historia económica general; Introducción a la economía; Administración empresarial; Análisis matemático I; Álgebra lineal; Sociología económica; Taller de métodos y técnicas de investigación
2: Economía política II; Historia económica latinoamericana; Microeconomía I; Contabilidad básica; Análisis matemático II; Estadística descriptiva; Ciencia política
3: Economía política III; Historia económica de Bolivia; Microeconomía II; Macroeconomía I; Matemáticas financieras; Ecuaciones diferenciales y en diferencias; Probabilidades
4: Economía política IV; Pensamiento económico I; Macroeconomía II; Cuentas nacionales; Investigación operativa; Inferencia y muestreo; Derecho
5: Pensamiento económico II; Economía monetaria I; Economía fiscal I; Economía mundial I; Economía financiera; Preparación de proyectos; Econometría I
6: Economía monetaria II; Economía fiscal II; Economía mundial II; Evaluación de proyectos; Econometría II; Taller de inglés; Investigación aplicada
7: Política económica; Crecimiento y ciclos económicos; Planificación económica; Economía ambiental; Inglés técnico
8: Economía boliviana; Teoría del desarrollo económico; Métodos computacionales
"""),
    (UMSA, "Medicina", "grado", "https://medicina.umsa.bo/plan-de-estudios", """
año 1: Salud Pública I; Anatomía; Embriología y Genética; Histología
año 2: Salud Pública II; Fisiología - Biofísica; Bioquímica y Biología Molecular; Parasitología; Microbiología
año 3: Farmacología; Fisiopatología; Anatomía Patológica; Medicina I; Psicología Médica; Cirugía I
año 4: Salud Pública III; Medicina II; Neurología - Neurocirugía; Psicopatología Psiquiátrica; Cirugía II; Traumatología y Ortopedia
año 5: Medicina III; Cirugía III; Pediatría; Medicina Legal; Ginecología; Obstetricia; Salud Pública IV
"""),
    (UMSA, "Nutrición y Dietética", "grado", "https://nutricion.umsa.bo/plan-de-estudios", """
año 1: Taller desarrollo personal; Introducción a la alimentación y nutrición; Biología y genética; Morfofisiología; Bioquímica; Sociología y antropología; Idioma nativo (quechua y/o aymara); Inglés técnico
año 2: Nutrición básica; Técnica dietética; Bioquímica de los alimentos y bromatología; Educación (PDyC) y educación alimentaria y nutricional; Microbiología; Parasitología; Metodología de la investigación y estadística descriptiva
año 3: Fisiopatología; Dietoterapia (adulto); Nutrición aplicada; Investigación aplicada e introducción a la estadística inferencial; Farmacología; Psicología general y evolutiva
año 4: Dietoterapia del niño y adolescente; Demografía-epidemiología y saneamiento ambiental; Planificación de programas y proyectos en nutrición; Economía y política alimentaria; Administración general y sanitaria; Administración departamentos de alimentación y nutrición; Nutrición y deporte; Vigilancia epidemiológica y seguridad alimentaria nutricional; Tecnología de alimentos
"""),
    (UMSA, "Odontología", "grado", "https://fo.umsa.bo/pensum", """
año 1: Anatomía humana y neuroanatomía; Citología e histología; Embriología y genética; Sociología; Bioquímica
año 2: Anatomía y escultura dentaria; Fisiología general y de la oclusión; Patología general e histopatología bucal; Farmacología general y terapéutica; Microbiología y parasitología; Bioestadística y demografía y metodología de la investigación; Materiales odontológicos
año 3: Semiología general; Patología estomatológica; Periodoncia I (profilaxis bucal); Prótesis removible I; Operatoria dental I; Cirugía bucal I; Prótesis fija I; Semiología estomatológica; Radiología I
año 4: Psicología aplicada a la odontología; Periodoncia II; Operatoria dental II y endodoncia; Cirugía bucal II; Prótesis fija II; Prótesis removible II; Odontopediatría I; Ortodoncia preventiva I; Radiología II
año 5: Clínica integral adultos; Clínica integral niños; Odontología legal y deontología; Odontología sanitaria; Ortodoncia correctiva II
"""),
    (UMSA, "Matemáticas", "grado", "http://cmat.umsa.bo/media/planes_estudios/pensum2017.pdf", """
1: Álgebra I; Cálculo Diferencial e Integral I; Geometría I; Heurística Matemática; Computación Científica I
2: Álgebra Lineal I; Cálculo Diferencial e Integral II; Geometría II; Teoría de Números; Computación Científica II
3: Álgebra II; Análisis Real; Análisis Combinatorio; Física I; Ecuaciones Diferenciales
4: Álgebra Lineal II; Análisis en Rn; Probabilidades y Estadística; Lógica Matemática y Teoría de Conjuntos
5: Análisis I; Álgebra Abstracta I; Topología General
6: Análisis Complejo I; Álgebra Abstracta II
7: Teoría de la Medida en Espacios Euclidianos; Geometría Diferencial
"""),
    (UMSA, "Ciencias Químicas", "grado", "http://www.fcpn.edu.bo/wp-content/uploads/2021/08/PLAN-DC-2017-CCQ-PRE-REQUISITOS.pdf", """
1: Química I; Laboratorio de Química I; Álgebra y Álgebra Lineal; Física I; Laboratorio de Física I; Cálculo I
2: Química II; Laboratorio de Química II; Cálculo II; Quimiometría; Física II; Laboratorio de Física II
3: Química Orgánica I; Laboratorio de Química Orgánica I; Química Analítica I; Laboratorio de Química Analítica I; Fisicoquímica I; Laboratorio de Fisicoquímica I
4: Química Analítica II; Laboratorio de Química Analítica II; Química Inorgánica I; Laboratorio de Química Inorgánica I; Fisicoquímica II; Laboratorio de Fisicoquímica II
5: Química Orgánica II; Laboratorio de Química Orgánica II; Química Inorgánica II; Laboratorio de Química Inorgánica II; Fisicoquímica III; Laboratorio de Fisicoquímica III
6: Química Biológica; Laboratorio de Química Biológica; Química Analítica III; Laboratorio de Química Analítica III; Química Inorgánica III; Laboratorio de Química Inorgánica III; Investigación I
7: Química Analítica IV; Laboratorio de Química Analítica IV; Investigación II
8: Investigación III
"""),
    (UMSA, "Física", "grado", "https://fisica.fcpn.edu.bo/wp-content/uploads/2025/07/plan-fisica.pdf", """
1: Física I; Laboratorio de Física I; Química General; Álgebra I; Cálculo Diferencial e Integral I
2: Física II; Laboratorio de Física II; Álgebra Lineal; Cálculo Diferencial e Integral II; Probabilidad y Estadística
3: Física III; Laboratorio de Física III; Métodos Matemáticos I; Ecuaciones Diferenciales
4: Mecánica Clásica; Electrónica General; Cálculo Complejo; Métodos Matemáticos II; Cálculo Numérico y Programación
5: Física Moderna I; Laboratorio Medio I; Métodos Matemáticos III; Electromagnetismo
6: Física Moderna II; Laboratorio Medio II; Termodinámica; Óptica; Laboratorio de Óptica
7: Mecánica Estadística; Física Nuclear y de Partículas; Laboratorio Avanzado
8: Mecánica Cuántica; Física de Estado Sólido
"""),
    # The rows of the "Management" degree, inside the thick frame; the starred ones belong to the other two degrees.
    (UMSA, "Administración de Empresas", "grado", "http://ae.umsa.bo/wp-content/uploads/2026/02/PENSUM-2012.pdf", """
1: Administración I; Cálculo; Contabilidad I; Derecho constitucional y administrativo; Economía general; Sociología y realidad boliviana; Taller de Investigación
2: Administración II; Contabilidad II; Derecho empresarial; Estadística I; Investigación operativa I; Liderazgo; Microeconomía
3: Administración de costos I; Administración III; Emprendimiento; Estadística II; Gestión del talento humano I; Macroeconomía; Marketing
4: Administración de costos II; Administración IV; Gestión del talento humano II; Investigación de mercados; Investigación operativa II; Matemática financiera y actuarial; Tecnología de la Información y comunicación I
5: Administración de operaciones I; Administración V; Comercio exterior I; Finanzas I; Gestión pública I; Tecnología de la Información y comunicación II; Innovación y desarrollo de productos
6: Administración de operaciones II; Comercio exterior II; Finanzas II; Administración VI; Administración de ventas y merchandising; Logística
7: Políticas públicas; Preparación y evaluación de proyectos; Tecnología de la Información y comunicación III; Administración VII; Finanzas III; Gerencia de promoción y publicidad; Marketing de servicios I
8: Administración y evaluación ex post de proyectos; Ética y responsabilidad social; Administración VIII; Emprendimientos para la exportación; Administración IX; Gestión estratégica
"""),
    # Common part of its two mentions, industrial maintenance and welding.
    (UMSA, "Mecánica Industrial", "grado", "https://mecindustrial.umsa.bo/documents/679255/0/pen5.png/0d1e2c96-dac5-44bb-4c8d-19024df73d08?t=1581712317983", """
1: Tecnología mecánica I; Taller mecánico I; Dibujo técnico; Álgebra; Cálculo I; Física básica I; Laboratorio de física básica I
2: Tecnología mecánica II; Taller mecánico II; Dibujo mecánico I; Cálculo II; Física básica II; Laboratorio de física básica II; Tecnología de los materiales y laboratorio
3: Tecnología mecánica III; Taller mecánico III; Dibujo mecánico asistido por computadora; Informática I; Soldadura I y taller; Electrotecnia industrial I y laboratorio
4: Informática II; Estadística; Soldadura II y taller; Tecnología mecánica IV; Taller mecánico IV; Electrotecnia industrial II y laboratorio
5: Tecnología mecánica V; Taller mecánico V; Electrónica industrial y laboratorio; Mecanismos de máquinas; Resistencia de materiales y laboratorio; Metodología de la investigación
https://mecindustrial.umsa.bo/documents/679255/0/pen6.png/7449150f-bc14-68b9-f734-ea9cf3136eed?t=1581712340061
6: Sistemas neumáticos e hidráulicos; Mantenimiento I y taller; Elementos de máquinas; Mecánica de fluidos; Costos industriales; Procesos de producción y taller
7: Montaje industrial; Máquinas y equipos industriales; Gestión empresarial; Gestión de la calidad; Diseño mecánico; Termodinámica
8: Máquinas térmicas; Planificación y control de la producción; Contaminación y medio ambiente; Preparación y evaluación de proyectos
"""),
    (UMSA, "Contaduría Pública", "grado", "https://contaduriapublica.umsa.bo/planes/pensum_2013.pdf", """
año 1: Contabilidad Básica; Administración General; Derecho Comercial y Corporativo; Derecho Laboral y Seguridad Social; Microeconomía; Cálculo; Matemáticas Financieras; Métodos y Técnicas de Investigación
año 2: Contabilidad Intermedia; Contabilidad de Sociedades; Contabilidad de Tributos; Administración de Sistemas Gerenciales; Derecho Tributario y Legislación Aduanera; Macroeconomía; Álgebra y Programaciones Lineales
año 3: Contabilidad Internacional; Contabilidad de Costos y Gestión; Contabilidad de Bancos y Entidades Financieras; Contabilidad y Presupuesto Gubernamental; Sistemas de Información; Desarrollo Organizacional y Comportamiento Organizacional; Preparación y Evaluación de Proyectos; Estadística; Matemáticas Actuariales
año 4: Contabilidad Minera y Petrolera; Contabilidad Agrícola y Ganadera; Contabilidad del Seguro Privado y Seguro Social; Sistemas de Contabilidad Automatizados; Diseño e Implantación de Sistemas de Contabilidad; Finanzas y Finanzas Corporativas; Auditoría Financiera; Auditoría Interna, Control Interno y Gestión de Riesgos
año 5: Auditoría Operativa; Gabinete de Auditoría Financiera; Gabinete de Auditoría Tributaria; Gabinete de Auditoría Gubernamental; Gabinete de Auditoría de Sistemas; Gabinete de Auditoría Ambiental; Gabinete de Auditoría de Proyectos; Gabinete de Auditoría Forense; Gabinete de Auditoría de Entidades Financieras; Ética Profesional; Seminario de Grado
"""),
    (UMSA, "Derecho y Ciencias Jurídicas", "grado", "http://carrera-derecho.umsa.bo/images/Plan%202017/PLAN_2017__FINAL_revisado_.pdf", """
año 1: Teoría general del derecho y pluralismo jurídico; Historia del derecho, derecho romano e historia jurídica de Bolivia; Derecho civil I: personas y bienes; Derecho penal I: parte general; Introducción a la economía y al derecho económico; Teoría política y del Estado; Sociología general y sociología jurídica; Metodología de la investigación; Idioma I
año 2: Derecho civil II: obligaciones; Derecho penal II: parte especial; Teoría general del proceso y organización judicial; Derecho constitucional; Derecho minero y de hidrocarburos; Derecho internacional público; Derecho ecológico y derecho internacional del medio ambiente; Metodología de la investigación jurídica; Idioma II
año 3: Derecho civil III: contratos; Criminología; Derecho administrativo; Derechos del trabajo y procesal laboral; Derecho de familia, niño, niña y adolescente y sus procedimientos; Derecho financiero, tributario y aduanero; Derecho autonómico; Derecho procesal constitucional; Derecho agrario y sus procedimientos; Derecho informático
año 4: Derecho civil IV: sucesiones; Derecho procesal civil y práctica forense; Derecho procesal penal y práctica forense; Derecho comercial, empresarial y corporativo; Filosofía y deontología jurídicas; Derecho internacional privado; Derecho de la seguridad social y su procedimiento; Derecho internacional de los derechos humanos; Taller de grado para licenciatura I; Pasantía I
"""),
    (UMSA, "Enfermería", "grado", "https://enfermeriafment.umsa.bo/documents/876549/0/plan+de+estudios+2017.pdf/5c3489f3-5cb5-ba06-9855-935db5d4effb", """
año 1: Anatomía y fisiología humana; Bioestadística y demografía; Bioquímica; Psicología del desarrollo humano; Socio-antropología; Microbiología; Parasitología; Pedagogía y didáctica; Enfermería en atención primaria; Enfermería básica
año 2: Epidemiología; Metodología de la investigación; Idioma nativo; Nutrición y dietoterapia; Farmacología; Enfermería fundamental; Enfermería social y comunitaria
año 3: Administración sanitaria; Medicina tropical y de la altura; Ética y legislación en enfermería; Enfermería en salud del adulto y trabajador; Enfermería médico quirúrgico; Enfermería en salud mental y psiquiatría
año 4: Enfermería en salud materno infantil; Enfermería pediátrica; Enfermería gineco obstétrica; Administración de servicios en enfermería
año 5: Internado rotatorio
"""),
    (UMSA, "Filosofía", "grado", "https://filosofia.umsa.bo/wp-content/uploads/2026/11/Malla-Curricular.pdf", """
1: Filosofía oriental; Filosofía griega I; Lenguaje I; Lógica formal; Axiología
2: Filosofía griega II; Lenguaje II; Lógica simbólica; Ética; Antropología filosófica
3: Filosofía medieval; Gnoseología; Estética; Metafísica; Filosofía de la naturaleza
4: Filosofía moderna I; Epistemología; Ontología; Filosofía de la educación; Filosofías feministas
5: Filosofía moderna II; Taller de investigación I; Filosofía política; Análisis y comentario de textos filosóficos
6: Filosofía contemporánea I; Taller de investigación II; Filosofía del lenguaje; Pensamiento social boliviano contemporáneo
7: Filosofía contemporánea II; Filosofía latinoamericana; Taller de investigación III; Filosofía de la historia; Estudios postcoloniales
8: Filosofía boliviana; Filosofía andina; Taller de investigación IV; TICs aplicadas en la investigación filosófica; Filosofías contemporáneas
"""),
    (UMSA, "Literatura", "grado", "https://literatura.umsa.bo/plan-de-estudios-2/plan-de-estudios/", """
año 1: Novela; Poesía; Drama; Cuento; Ensayo; Introducción a la Teoría Literaria; Taller de Escritura; Escritura y formas literarias; Retórica y semiótica literaria
año 2: Literatura y Filosofía; Literatura y Sociedad; Literatura Española; Curso de Lectura de Lit. Boliviana y Latinoamericana; Escritura académica e investigación
año 3: Seminario de Teoría Literaria; Seminario de Lit. Boliviana y Latinoamericana; Taller de Cultura Popular; Seminario de Literatura Europea
año 4: Taller de Literatura Boliviana y Latinoamericana; Seminario de Historia Literaria Comparada
año 5: Seminario de Crítica y Teoría Lit. Latinoamericana; Panel de Tesis
"""),
    (UMSA, "Ingeniería Civil", "grado", "https://ingenieriacivil.umsa.bo/documents/1745551/1787444/PLAN+DE+ESTUDIOS+DE+LA+CARRERA+DE+INGENIER%C3%8DA+CIVIL.pdf/2bb4c49c-2d73-0aa5-00a4-0af5ac063e65", """
1: Química General; Física I y Laboratorio; Cálculo I; Dibujo I; Álgebra
2: Cálculo II; Física II y Laboratorio; Geometría Descriptiva; Dibujo II (Dibujo Técnico); Álgebra Lineal y Teoría Matricial
3: Ecuaciones Diferenciales; Física III y Laboratorio; Estructuras Isostáticas I; Topografía I; Análisis Vectorial y Tensorial; Análisis de Variable Compleja
4: Estructuras Isostáticas II; Topografía II; Probabilidades y Estadística; Electrotecnia; Mecánica Racional; Computación para Ingeniería
5: Materiales de Construcción y Laboratorio; Resistencia de Materiales I; Geodesia y Fotogrametría; Hidráulica I; Geología Aplicada; Ingeniería Económica
6: Resistencia de Materiales II; Hidráulica II; Hidrología; Tecnología del Hormigón; Mecánica de Suelos y Laboratorio; Carreteras I; Recursos Naturales
7: Mecánica de Suelos II y Laboratorio; Estructuras Hiperestáticas I; Ingeniería Sanitaria I; Carreteras II; Estructuras de Madera; Ingeniería Legal
8: Estructuras Hiperestáticas II; Ingeniería Sanitaria II; Hormigón Armado I; Fundaciones; Maquinaria y Equipo de Construcción; Sistemas de Ingeniería
9: Hormigón Armado II; Obras Hidráulicas; Construcción de Edificios; Estructuras Metálicas; Arquitectura y Planeamiento Urbano y Regional; Dirección de Obras
10: Formulación y Evaluación de Proyectos
"""),
    (UMSA, "Ingeniería Geográfica", "grado", "https://geografia.umsa.bo/documents/3654576/0/INGENIERIA+GEOGRAFICA.pdf/684d350f-2e8e-f210-7353-9e12ceb5923a", """
año 1: Álgebra; Cálculo I; Dibujo Topográfico Automatizado; Física I; Biología; Introducción a la Geografía Física y Humana; Química; Cálculo II; Topografía; Física II; Epistemología de la Geografía; Campo 1
año 2: Programación; Geodesia; Climatología; Geología I; Estadística I; Geografía de la Población; Sociología; Base de Datos; Cartografía; Hidrología; Geología II; Estadística II; Campo 2
año 3: Geografía Urbana y Rural; Geomorfología; Sistemas de Información Geográfica; Edafología; Ecología y Biogeografía; Fotointerpretación; Geografía Regional; Geografía Económica; Conservación y Medio Ambiente; Campo 3
año 4: Métodos de Investigación y Elaboración de Proyectos; Percepción Remota; Métodos Estadísticos en Geografía; Métodos de Evaluación de Impacto Ambiental; Ecología del Paisaje; Levantamientos Integrados; Catastro; Planificación Territorial; Campo 4
año 5: Pasantía
"""),
    (UMSA, "Catastro y Ordenamiento Territorial", "tecnicatura", "https://geografia.umsa.bo/documents/3654576/0/CATASTRO+Y+ORDENAMINETO+TERRITORIAL.pdf/51c73254-8639-9891-32b4-3c18b5e36167", """
1: Álgebra; Física I; Química I; Dibujo topográfico y CAD; Geografía I; Medio ambiente y ecología
2: Cálculo I; Física II; Química ambiental; Topografía I; Geografía II; Geología general
3: Informática I; Hidrología; Edafología; Catastro I; Cartografía I; Topografía II
4: Teledetección; Sist. de info. geográfica I; Geodesia; Geomorfología; Fotointerpretación y fotogrametría; Catastro II
5: Geografía económica; Estadística; Climatología y meteorología; Ordenamiento territorial I; Evaluación de impacto ambiental; Sist. de info. geográfica II
6: Ordenamiento territorial II; Geoestadística; Auditoría ambiental; Medio ambiente y conservación; Gestión tierra y territorio de Bolivia; Investigación y proyectos
"""),
    (UMSA, "Electricidad", "grado", "https://electricidadindustrial.umsa.bo/plan-de-estudios", """
1: Álgebra; Cálculo I; Física I; Laboratorio de física; Circuitos eléctricos I y laboratorio; Seguridad industrial y salud ocupacional
2: Cálculo II; Física II; Laboratorio de física II; Electromagnetismo; Circuitos eléctricos II y laboratorio; Informática I
3: Matemática aplicada; Laboratorio de electromagnetismo; Instalaciones eléctricas; Taller electromecánico; Electrónica aplicada y laboratorio; Informática industrial
4: Transformadores y laboratorio; Máquinas eléctricas I y laboratorio; Taller de instalaciones eléctricas; Laboratorio de sistemas microprocesados; Laboratorio de medidas eléctricas e instrumentación
5: Taller de transformadores; Taller de máquinas eléctricas I; Máquinas eléctricas II y laboratorio; Convertidores de potencia y laboratorio; Costos y presupuestos
6: Refrigeración y taller; Taller de máquinas eléctricas II; Emprendimiento empresarial; Automatismos y laboratorio; Redes de distribución eléctrica
7: Preparación y evaluación de proyectos; Sistemas de protección; Taller de electricidad del automóvil; Automatismos II y laboratorio; Taller de redes de distribución eléctrica; Centrales termoeléctricas
8: Métodos y técnicas de investigación; Energías alternativas; Centrales hidroeléctricas; Sistemas de control y laboratorio; Instalaciones industriales y laboratorio
9: Taller de grado
"""),
    (UMSA, "Mecánica Automotriz", "grado", "https://mecautomotriz.umsa.bo/plan-de-estudios", """
1: Álgebra; Química general; Física I; Laboratorio de física I; Sistemas del automotor; Dibujo técnico I; Cálculo I
2: Cálculo II; Física II; Laboratorio de física II; Combustibles y lubricantes; Electrotecnia y laboratorio; Metrología, ajuste y taller; Dibujo automotriz
3: Cálculo III; Mecánica de fluidos; Tecnología de los mecanismos del automotor y taller; Electricidad del automotor y taller; Informática; Mecánica teórica I
4: Electrónica del automotor y laboratorio; Hidroneumática; Mecánica teórica II; Resistencia de materiales I; Termodinámica; Cinemática de los mecanismos I; Programación
5: Autotrónica; Metalurgia automotriz I; Transmisión de calor; Tecnología de los motores a explosión y taller; Resistencia de materiales II; Cinemática de los mecanismos II
6: Ingeniería de los mecanismos del automotor y laboratorio; Tecnología de los motores diesel y taller; Diseño de elementos I; Inglés técnico I; Metalurgia automotriz II; Metodología de la investigación; Electrónica aplicada al automotor
7: Controles automáticos; Vibraciones mecánicas; Diagnóstico automotriz y taller; Diseño de elementos II; Inglés técnico II; Gestión de talleres
8: Formulación y evaluación de proyectos; Ingeniería de mantenimiento; Ingeniería de los motores de combustión interna; Equipo pesado; Administración de equipos; Economía del transporte
9: Taller de grado
"""),
    # The same page marks with "**" the subjects of the Técnico Universitario Superior.
    (UMSA, "Mecánica Automotriz", "tecnicatura", "https://mecautomotriz.umsa.bo/plan-de-estudios", """
1: Álgebra; Química general; Física I; Laboratorio de física I; Sistemas del automotor; Dibujo técnico I
2: Física II; Laboratorio de física II; Combustibles y lubricantes; Electrotecnia y laboratorio; Metrología, ajuste y taller
3: Mecánica de fluidos; Tecnología de los mecanismos del automotor y taller; Electricidad del automotor y taller; Informática
4: Electrónica del automotor y laboratorio; Resistencia de materiales I; Termodinámica
5: Metalurgia automotriz I; Tecnología de los motores a explosión y taller
6: Tecnología de los motores diesel y taller; Inglés técnico I; Metodología de la investigación
7: Diagnóstico automotriz y taller; Gestión de talleres
"""),
    (UAJMS, "Ingeniería Informática", "grado", "https://www.uajms.edu.bo/fcyt/wp-content/uploads/sites/24/2018/12/PLAN-DE-ESTUDIOS-2018-INGENIER%C3%8DA-INFORM%C3%81TICA.pdf", """
1: Programación I; Arquitectura de computadores I; Física I; Cálculo I; Álgebra
2: Programación II; Arquitectura de computadores II; Administración de sistemas operativos; Física II; Cálculo II; Probabilidad y estadísticas
3: Programación III; Teoría de autómatas y lenguajes formales; Estructuras de datos complejas; Metodología de la investigación; Cálculo III; Investigación operativa
4: Programación IV; Redes I; Base de datos I; Análisis de sistemas I; Análisis numérico
5: Taller I; Preparación y evaluación de proyectos tecnológicos; Redes II; Base de datos II; Análisis de sistemas II
6: Ingeniería de software I; Redes III; Base de datos III; Fundamentos de los sistemas de información geográfica
7: Taller II; Ingeniería de software II; Tecnologías emergentes; Programación gráfica
8: Robótica; Tecnología de programación en red; Inteligencia artificial
9: Taller III; Auditoría informática; Modelos y simulación
"""),
    # The common cycle, seven semesters; the last three belong to each mention.
    (UAJMS, "Derecho", "grado", "https://www.uajms.edu.bo/fcjp/plan-de-estudios-2017/", """
1: Introducción al derecho; Derecho romano; Pensamiento político y teoría del estado; Sociología jurídica; Derecho del medio ambiente y sus reglamentos; Ética y deontología jurídica
2: Derecho civil I (personas y actos jurídicos); Derecho penal I (parte general); Der. procesal orgánico e int. práctica al proced.; Derecho constitucional I; Oratoria jurídica; Derecho administrativo
3: Derecho civil II (bienes); Penal II (parte especial); Internacional público; Derecho agrario; Filosofía jurídica; Derecho de hidrocarburos y minero; Lógica jurídica
4: Derecho civil III (obligaciones); Penal III (parte esp. y legis. penal accesoria); Derecho constitucional II y procesal constitucional; Derechos humanos y protección multinivel; Derecho de la seguridad social y su procedimiento; Metodología de la investigación I
5: Derecho notarial y registral; Derecho comercial; Sistemas de adm. finan. y control gubernamental; Derecho laboral y su procedimiento; Economía política; Derecho financiero, tributario y aduanero; Metodología de la investigación II
6: Teoría general de los contratos (parte gral. y esp.); Procesal civil I; Derecho procesal penal I; Derecho procesal administrativo I; Derecho comercial II; Derecho de las familias y su procedimiento
7: Derecho civil V (sucesiones); Procesal civil II; Derecho procesal administrativo II; Derecho internacional privado; Derecho niño, niña y adolescente y su proced.; Procesal penal II y ley del min. público
"""),
    # The four Drive documents are the plans these careers' own pages link; the user authorized them on 2026-12-27.
    (UMSA, "Electromecánica", "grado", "https://drive.google.com/uc?export=download&id=1vPTMosEPo931IyfL-HarnGZS8CvpQP3h", """
1: Álgebra; Cálculo I; Física I y laboratorio; Química general y laboratorio; Dibujo técnico
2: Cálculo II; Física II y laboratorio; Mecánica técnica; Tecnología mecánica I y taller; Dibujo electromecánico; Taller de soldadura
3: Ecuaciones diferenciales; Electromagnetismo y laboratorio; Tecnología mecánica II y taller; Termodinámica técnica; Mecánica de fluidos; Tratamientos térmicos y taller
4: Análisis complejo; Resistencia de materiales y laboratorio; Transmisión de calor; Circuitos eléctricos I y laboratorio; Máquinas eléctricas I y taller; Mecanismos
5: Elementos de máquinas; Máquinas hidráulicas y neumáticas; Refrigeración, aire acondicionado y taller; Circuitos eléctricos II y laboratorio; Máquinas térmicas y taller; Máquinas eléctricas II y taller
6: Instalaciones eléctricas y taller; Distribución y transmisión de E.E.; Taller de bobinados; Electrónica industrial y laboratorio; Máquinas eléctricas III y taller; Montaje industrial; Prácticas industriales
7: Informática industrial; Instalaciones eléctricas industriales; Electrónica aplicada y control; Turbomáquinas term. y calderas; Equipos de tracción y elevación
8: Sistemas microprocesados; Centrales eléctricas; Instalaciones electromecánicas; Técnicas y métodos de investigación; Economía y costos
9: Preparación y evaluación de proyectos; Automatización industrial; Operación y mantenimiento industrial; Preparación proyecto de grado I; Organización y adm. de empresas
10: Preparación proyecto de grado II
"""),
    # The 2019 plan (the page also keeps the 2008 one), without its three electives.
    (UMSA, "Química Industrial", "grado", "https://drive.google.com/uc?export=download&id=1Jr3qyLQ43d2iPBjtLxkEKm7nhxxBUnar", """
1: Álgebra; Cálculo I; Física General I; Laboratorio Física Básica I; Química General; Laboratorio de Química General
2: Cálculo II; Química Inorgánica; Laboratorio Química Inorgánica; Química Orgánica I; Laboratorio de Química Orgánica I; Metodología de la Investigación; Higiene y Seguridad Industrial
3: Cálculo III; Fisicoquímica; Laboratorio de Fisicoquímica; Química Analítica Cualitativa; Laboratorio Química Analítica Cualitativa; Química Orgánica II; Laboratorio Química Orgánica II
4: Termodinámica; Química Analítica Cuantitativa; Laboratorio Química Analítica Cuantitativa; Microbiología Industrial; Laboratorio Microbiología Industrial; Control de Calidad
5: Operaciones Unitarias I; Balance de Materia; Tecnología Inorgánica; Análisis de Alimentos; Química Analítica Instrumental; Laboratorio Química Analítica Instrumental; Costos Industriales
6: Operaciones Unitarias II; Taller de Tecnología de Alimentos I; Tecnología Orgánica; Química Aplicada Orgánica; Química Aplicada Inorgánica; Prácticas Industriales
7: Operaciones Unitarias III; Suministro de Energía; Cinética Química; Taller de Electroquímica Industrial; Taller de Procesos I; Taller de Tecnología de Alimentos II
8: Instrumentación y control de Procesos; Catálisis Industrial; Taller de Procesos II; Formulación y Evaluación de Proyectos; Sistemas de Gestión de la Producción
9: Taller de Grado
"""),
    # Semesters 8 and 9 list four ways to graduate side by side (thesis, directed work, project, internship): left out.
    (UMSA, "Trabajo Social", "grado", "https://drive.google.com/uc?export=download&id=10jP-FzdOtKScI5yi2DaFoC9eR_Ti6PqR", """
1: Teoría e historia del trabajo social; Epistemología de las ciencias sociales; Estadística social y demográfica; Fundamentos psicológicos; Economía política; Teoría del Estado; Teorías sociológicas
2: Teoría del trabajo social; Investigación cuantitativa; Formación social boliviana; Legislación social; Psicología social y salud mental; Administración de los servicios sociales; Idioma nativo I
3: Teoría e intervención del trabajo social I; Trabajo social con familias I; Trabajo social rural; Investigación cualitativa; Política social I; Planificación social; Idioma nativo II
4: Teoría e intervención del trabajo social II; Trabajo social con familias II; Trabajo social comunitario I; Trabajo social con grupos I; Práctica de investigación; Política social II; Educación social I
5: Trabajo social urbano; Trabajo social comunitario II; Gestión y gerencia social; Trabajo social con grupos II; Género y violencias; Educación social II
6: Práctica integrada I
7: Práctica integrada II
8: Tecnología de la información; Idioma extranjero I
9: Análisis y gestión de conflictos sociales; Idioma extranjero II
"""),
    # The workshop repeats every year from the second on, so it goes once; mentions and optional seminars stay out.
    (UMSA, "Ciencias de la Comunicación Social", "grado", "https://drive.google.com/uc?export=download&id=0B0j9-_EpvW8tMUppWUxPbGVZd2s&resourcekey=0-YNzdGmOSw7mTfuuk-Xq-cw", """
año 1: Economía política; Procesos históricos; Teoría y práctica de la comunicación I; Lenguaje; Introducción a la investigación; Diseño y diagramación
año 2: Teorías sociológicas; Teoría y práctica de la comunicación II; Redacción I; Epistemología y lógica; Lenguaje de la imagen; Taller vertical de síntesis
año 3: Legislación y ética en la comunicación; Formación social boliviana; Investigación de la realidad comunicacional boliviana; Redacción II; Métodos de investigación; Publicidad y propaganda
año 4: Procesos y tendencias políticas actuales; Teoría y análisis de los lenguajes; Redacción III; Investigación en la comunicación
año 5: Elaboración y desarrollo de proyectos
"""),
    (UMSA, "Antropología", "grado", "https://antropologia.umsa.bo/pensum-antropolog%C3%ADa", """
1: Introducción a la Invest. Científica; Arqueología General; Antropología General; Ecosistemas de Bolivia; Economía Política; Sociología General
2: Teoría Antropológica Materialista; Parentesco y Organización Social; Estadística Socio Cultural; Realidad Precolombina y Colonial; Etnología Americana; Psicología
3: Teoría Antropológica Funcionalista; Antropología Física I; Métodos de Investigación Social; Realidad Boliviana; Movimientos Indígenas y Campesinos; Idiomas Originarios 1-2
4: Teoría Antropológica Estructuralista; Métodos de Investigación Antropológica; Antropología Económica; Antropología Rural y Campesina; Antropología Urbana; Idioma Originario 3-4
5: Sistemas Simbólicos; Relaciones Interétnicas y Etnicidad; Teoría Antropológica Latinoamericana; Antropología Aplicada; Etnografía Andina
6: Etnografía Amazónica Chaco Platense; Antropología Jurídica; Antropología Política; Antropología del Desarrollo; Antropología del Género
7: Antropología Andina; Antropología Amazónica; Antropología Chaco Platense; Antropología de la Educación
8: Taller (Antropología Andina); Taller B (Antropología Amazónica, Chaco Platense)
9: Taller de Tesis y Trabajo de Campo 1; Taller de Tesis y Trabajo de Campo 2
"""),
    (UMSA, "Arqueología", "grado", "https://antropologia.umsa.bo/pensum-arqueolog%C3%ADa", """
1: Introducción a la Inv. Científica; Arqueología General; Antropología General; Economía Política; Sociología General; Ecosistemas de Bolivia
2: Historia de la Arqueología; Estadística Socio Cultural; Arqueología del Viejo Mundo I; Realidad Precolombina y Colonial; Teoría Antropológica Materialista; Sistemas de Documentación Gráfica I
3: Geología General; Arqueología del Viejo Mundo II; Realidad Boliviana; Teoría Antropológica Funcionalista; Materiales Arqueológicos Cerámica; Sistemas de Documentación Gráfica II
4: Diseño de la Investigación Arqueológica; Materiales Arqueológicos - Lítica; Arqueología de América I; Teoría Antropológica Estructuralista y P.; Etnografía de Bolivia; Prospección Técnica
5: Materiales Arqueológicos - Metales; Arqueología de América II; Antropología Económica; Teoría Arqueológica I; Prospección Análisis; Relaciones Interétnicas y Etnicidad
6: Antropología Política; Materiales Arqueológicos - Orgánicos; Arqueología de Bolivia I; Teoría de Conservación y Restauración; Teoría Arqueológica II; Antropología Física I
7: Idioma Originario 1-2; Excavación Técnica; Arqueología de Bolivia II; Iconografía; Seminario de Teoría Arqueológica Andina; Antropología Física II
8: Idioma Originario 3-4; Excavación - Análisis; Arqueología de Bolivia III; Etnohistoria Arqueológica; Seminario de Teoría Arqueológica Amaz.; Patrones de Asentamientos Arqueológicos
9: Arqueología Colonial y Republicana; Ecología General; Etnografía Amazónica Chaco Platense
10: Taller de Tesis - Trabajo de Campo
"""),
    # Only what its seven mentions share, in the same semester (2022 plan).
    (UMSA, "Informática", "grado", "http://informatica.umsa.bo/static/pdf/malla2023.pdf", """
1: Programación I; Fundamentos digitales; Programación web I; Álgebra; Cálculo I
2: Programación II; Programación web II; Electrónica general I; Estadística I; Álgebra lineal; Cálculo II
3: Programación III; Base de datos I; Programación web III; Estadística II; Metodología de la investigación
4: Investigación Operativa I
5: Legislación informática y ética
7: Práctica profesional
8: Taller de graduación I
9: Taller de graduación II
"""),
    (UAJMS, "Economía", "grado", "https://fcef.uajms.edu.bo/oferta-academica/economia/", """
1: Economía General; Historia de la Economía de Bolivia; Contabilidad General; Administración General; Matemáticas I; Legislación Económica
2: Microeconomía I; Economía Política; Historia del Pensamiento Económico; Investigación Económica I; Matemáticas II; Estadística I
3: Microeconomía II; Macroeconomía I; Demografía; Matemáticas III; Estadística II
4: Microeconomía III; Macroeconomía II; Presupuestos Públicos y Privados; Matemáticas IV; Estadística III
5: Macroeconomía III; Desarrollo Económico I; Economía Fiscal; Matemáticas Financieras; Estadística IV
6: Desarrollo Económico II; Economía Monetaria; Contabilidad Nacional; Investigación de Operaciones; Econometría I
7: Preparación de Proyectos; Planificación del Desarrollo y Ordenamiento Territorial; Planificación Económica I; Economía Internacional e Integración; Econometría II
8: Evaluación Privada de Proyectos; Política Económica; Planificación Económica II; Economía, Energía y Medio Ambiente; Investigación Económica II
9: Evaluación Social de Proyectos; Economía Agraria; Taller de Grado I
10: Taller de Grado II
"""),
    (UAJMS, "Administración de Empresas", "grado", "https://fcef.uajms.edu.bo/wp-content/uploads/2024/02/Plan-de-estudios-2024-Carrera-de-Administracion-de-Empresas.pdf", """
1: Administración I; Contabilidad I; Matemáticas I; Economía General; Legislación Empresarial I
2: Administración II; Contabilidad II; Matemáticas II; Microeconomía; Comportamiento Org.; Legislación Empresarial II
3: Administración III; Gestión de Costos Gerenciales I; Estadística I; Marketing I; Met. de la Inv. en Ciencias Adm.
4: Gestión Pública I; Gestión de Costos Gerenciales II; Estadística II; Gestión de Recursos Humanos I; Marketing II; Macroeconomía
5: Gestión de Rec. Humanos II; Gestión de Operaciones I; Gestión Financiera I; Emprendedurismo; Investigación de Mercados I
6: Decisiones Empresariales I; Gestión de la Calidad; Gestión de Operaciones II; Gestión Financiera II; Investigación de Mercados II
7: Decisiones Empresariales II; Dirección Estratégica I; Gerencia Social; Gestión de Proyectos I; Marketing Internacional
8: Dirección Estratégica II; Diagnóstico Empresarial; Gestión de Proyectos II; Sist. de Gestión Empresarial
9: Gestión de Mypes; Taller de Profesionalización I
10: Taller de Profesionalización II
"""),
    # The next five are pictures. Ingeniería de Recursos Hídricos has one too, but its boxes cut the names short.
    (UAJMS, "Ingeniería Agronómica", "grado", "https://www.uajms.edu.bo/fcaf/wp-content/uploads/sites/23/2026/12/image_7a9952ff.jpg", """
1: Física; Cálculo I; Botánica general; Química general; Agricultura general
2: Botánica sistemática; Metodología de la investigación; Cálculo II; Química orgánica; Sociología rural
3: Bioquímica; Fisiología vegetal; Suelos I; Zootecnia general; Biometría
4: Agrometeorología y fenología; Agroecología; Agrimensura; Genética; Suelos II; Nutrición animal
5: Mecanización agrícola; Hidráulica agrícola; Economía agrícola; Suelos III; Adm. de unidades agropecuarias
6: Riegos; Diseños experimentales; Cereales y forrajes; Fruticultura; Zoología agrícola; Fitopatología
7: Fitomejoramiento; Sanidad vegetal; Zootecnia especial; Extensión agrícola; Tecnología de semillas; Horticultura
8: Vitivinicultura; Elaboración de proy. agropecuarios; Planificación del desarrollo agropecuario; Cultivos tropicales; Fruticultura II
9: Procesos y conservación de productos agropecuarios; Construcciones agropecuarias; Mercadeo agropecuario; Actividad de profesionalización I
10: Actividad de profesionalización II
"""),
    (UAJMS, "Ingeniería Forestal", "grado", "https://www.uajms.edu.bo/fcaf/wp-content/uploads/sites/23/2026/12/image_6dcc166f.jpg", """
1: Taller I; Química general; Física; Cálculo I; Botánica; Geomorfología
2: Cálculo II; Química analítica; Edafología; Sistemática forestal; Fisiología vegetal
3: Álgebra lineal; Biometría; Dendrología; Química de la madera; Climatología; Entomología forestal; Anatomía de la madera
4: Ecología forestal; Diseño experimental; Genética forestal; Informática aplicada; Patología forestal; Economía forestal
5: Topografía y caminos forestales; Dasometría; Silvicultura de bosques implantados; Fotointerpretación forestal; Tecnología de madera; Taller II
6: Inventarios forestales; Silvicultura de bosques naturales; Sistema de información geográfica; Formulación y evaluación de proyectos; Preservación y secado de la madera; Taller III
7: Aprovechamiento forestal; Agroforestería; Hidrología forestal; Industrias forestales I; Estructuras de madera
8: Manejo forestal; Productos no maderables; Metodología de la investigación; Industrias forestales II; Desarrollo forestal comunitario; Taller IV
9: Manejo de vida silvestre y áreas protegidas; Evaluación de impactos ambientales; Conservación y recuperación de suelos; Manejo de cuencas hidrográficas; Taller V; Actividad de profesionalización I
10: Actividad de profesionalización II
"""),
    (UAJMS, "Ingeniería en Medio Ambiente (Entre Ríos)", "grado", "https://www.uajms.edu.bo/fcaf/wp-content/uploads/sites/23/2026/12/image_8f4f7d8a.jpg", """
1: Cálculo I; Ecología; Química general; Biología; Sociología
2: Cálculo II; Física I; Química inorgánica; Geología; Microbiología; Módulo integrador I
3: Ecuaciones diferenciales; Física II; Química orgánica; Climatología; Recursos naturales renovables; Geología del gas y petróleo
4: Estadística y diseños experimentales; Química analítica; Termodinámica; Hidrología; Recursos naturales no renovables; Módulo integrador II
5: Administración y economía ambiental; Química ambiental; Balance de energía y masa; Zoología; Ordenamiento territorial y medio ambiente; Operaciones unitarias I
6: Derecho ambiental; Contaminación y tratamiento de aguas; Restauración ecológica; Control y contaminación atmosférica; Operaciones unitarias II; Módulo integrador III
7: Gestión de residuos sólidos; Seguridad industrial e higiene; Suelos y geomorfología; Formulación y evaluación de proyectos ambientales
8: Control y contaminación de suelos; Toxicología ambiental y salud pública; Sistema de información geográfica; Evaluación de impacto ambiental I
9: Seminario de investigación I; Control de calidad y sistema gestión ambiental; Monitoreo y seguimiento ambiental; Manejo y conservación de recursos naturales; Evaluación de impacto ambiental II
10: Seminario de investigación II
"""),
    (UAJMS, "Ingeniería Agronómica (El Palmar)", "grado", "http://www.uajms.edu.bo/firnt/wp-content/uploads/sites/84/2024/05/plan-INGENIERIA-AGRONOMICA-YACUIBA.jpg", """
1: Botánica general; Sociología rural; Cálculo I; Química general; Producción pecuaria I
2: Cálculo II; Física; Botánica sistemática; Química orgánica; Edafología; Módulo I
3: Fisiología vegetal; Zoología agrícola; Topografía; Bioestadística; Climatología y fenología
4: Maquinaria y mecanización agrícola; Hidráulica agrícola; Agroecología; Producción pecuaria II; Bioquímica; Módulo II
5: Diseños experimentales; Fertilidad y nutrición vegetal; Malezas; Horticultura; Fruticultura; Fitopatología
6: Fuentes y captación de aguas; Módulo III; Manejo y conservación de suelos; Genética; Administración agropecuaria; Riegos; Construcciones agropecuarias
7: Producción de cereales y granos; Tecnología de semillas; Extensión agrícola; Investigación agropecuaria; Fitomejoramiento; Producción de oleaginosas
8: Agronegocios; Proyectos agropecuarios; Sistemas de producción; Forrajicultura; Recuperación de suelos; Módulo IV
9: Procesamiento de productos agropecuarios; Seminario I
10: Seminario II; Prácticas de profesionalización
"""),
    (UAJMS, "Ingeniería Sanitaria y Ambiental", "grado", "http://www.uajms.edu.bo/firnt/wp-content/uploads/sites/84/2025/10/plan-estudio-isa-2024.jpeg", """
1: Álgebra lineal; Ecología aplicada; Química general y laboratorio; Materiales de construcción; Diseño asistido por computadora
2: Cálculo I; Física I y laboratorio; Estadística y probabilidades aplicada; Química orgánica y laboratorio; Biología-microbiología aplicada y laboratorio
3: Cálculo II; Geología aplicada; Química sanitaria y laboratorio; Física II y laboratorio; Topografía; Metodología de la investigación aplicada a la ingeniería
4: Ecuaciones diferenciales; Legislación sanitaria y ambiental; Mecánica de fluidos y laboratorio; Mecánica de suelos y laboratorio; Análisis de estructuras; Climatología e hidrología aplicada
5: Hidráulica aplicada y laboratorio; Seguridad y salud ocupacional; Hormigón armado para obras sanitarias; Sistemas de información geográfico aplicado; Instalaciones hidrosanitarias en edificios
6: Procesos fisicoquímicos de tratamiento de agua y laboratorio; Tratamiento de aguas residuales domésticas-comerciales y laboratorio; Saneamiento ambiental; Sistema de alcantarillado; Sistema de abastecimiento de agua
7: Diseño de plantas de agua residual; Gestión de residuos sólidos I; Diseño de plantas de agua potable; Monitoreo ambiental; Evaluación del impacto ambiental
8: Preparación, evaluación y gestión de proyectos sanitarios y ambientales; Gestión de residuos sólidos II; Gestión de calidad ambiental; Estructuras de costos; Actividad de profesionalización I
9: Actividad de profesionalización II
"""),
    # The plan in force from 2027 (competences).
    (UAJMS, "Ingeniería Química", "grado", "https://www.uajms.edu.bo/fcyt/wp-content/uploads/sites/24/2026/09/Plan-de-estudios-2027-FBC-ing-Quimica.pdf", """
1: Física I; Álgebra lineal; Cálculo diferencial e integral; Química general; Dibujo técnico computarizado
2: Física II; Cálculo vectorial; Química inorgánica; Química orgánica I; Aplicaciones computacionales; Metodología de la investigación
3: Física III; Ecuaciones diferenciales; Química analítica cualitativa; Química orgánica II; Fisicoquímica I; Introducción a la ingeniería química
4: Electrotecnia y maq. eléctricas; Matemáticas especiales p/ing.; Química analítica cuantitativa; Ingeniería de los materiales; Fisicoquímica II; Balance de materia y energía
5: Fenómenos de transporte I; Diseño de experimentos; Análisis instrumental aplicado; Termodinámica I; Microbiología industrial; Resistencia de materiales y elementos de máquinas
6: Fenómenos de transporte II; Electroquímica y corrosión; Termodinámica II; Operaciones unitarias I; Biotecnología industrial; Seguridad y salud ocupacional
7: Diseño de reactores I; Equipos e instalaciones térmicas; Operaciones unitarias II; Medio ambiente; Gestión de proyectos industriales; Economía y organización industrial; Práctica industrial I
8: Diseño de reactores II; Diseño de plantas; Operaciones unitarias III; Operaciones unitarias IV; Simulación y optimización de procesos
9: Proyecto de grado I; Medición y control de procesos; Laboratorio de operaciones unitarias II
10: Ética y legislación industrial; Proyecto de grado II
"""),
    (UAJMS, "Ing. de Alimentos", "grado", "http://www.uajms.edu.bo/fcyt/wp-content/uploads/sites/24/2023/07/3.-REDISENO-CURRICULAR-DE-INGENIERIA-DE-ALIMENTOS.pdf", """
1: Física I; Álgebra lineal y teoría matricial; Análisis matemático I; Química general; Taller de alimentos I; Informática aplicada
2: Física II; Análisis matemático II; Química orgánica de alimentos; Fisicoquímica de alimentos I; Química analítica aplicada; Taller de alimentos II
3: Química de alimentos I; Fisicoquímica de alimentos II; Ecuaciones diferenciales; Microbiología de alimentos I; Estadística aplicada; Análisis de alimentos
4: Microbiología de alimentos II; Química de alimentos II; Tecnología de la conservación de alimentos; Investigación y metodología experimental; Balance de materia y energía en la industria de alimentos; Taller de alimentos III
5: Tecnología de lácteos; Nutrición y alimentación I; Tecnología de frutas y hortalizas; Costos de producción; Evaluación sensorial; Fenómenos de transporte en ingeniería de alimentos I
6: Tecnología de cereales; Tecnología de la carne; Operaciones unitarias de ingeniería de alimentos I; Nutrición y alimentación II; Biotecnología alimentaria I; Fenómenos de transporte en ingeniería de alimentos II
7: Tecnología del secado de alimentos; Operaciones unitarias de ingeniería de alimentos II; Tecnología de bebidas analcohólicas; Biotecnología alimentaria II; Tecnología de sacáridos; Administración en la industria alimentaria
8: Ingeniería de proyectos e investigación científica; Operaciones unitarias de ingeniería de alimentos III; Biotecnología alimentaria III; Tecnología frigorífica; Tecnología de alimentos balanceados; Taller de alimentos IV
9: Trabajo final I; Control de calidad; Diseño y desarrollo de productos alimenticios; Tecnología de grasas y aceites; Tecnología de la uva y sus derivados; Toxicología y sanidad alimentaria
10: Práctica profesional; Trabajo final II; Equipos e instalaciones de industrias alimenticias; Tecnología de envases y empaques
"""),
    (UAJMS, "Técnologia de Alimentos", "tecnicatura", "http://www.uajms.edu.bo/fcyt/wp-content/uploads/sites/24/2023/07/3.-REDISENO-CURRICULAR-DE-INGENIERIA-DE-ALIMENTOS.pdf", """
1: Física I; Álgebra lineal y teoría matricial; Análisis matemático I; Química general; Taller de alimentos I; Informática aplicada
2: Física II; Análisis matemático II; Química orgánica de alimentos; Fisicoquímica de alimentos I; Química analítica aplicada; Taller de alimentos II
3: Química de alimentos I; Fisicoquímica de alimentos II; Ecuaciones diferenciales; Microbiología de alimentos I; Estadística aplicada; Análisis de alimentos
4: Microbiología de alimentos II; Química de alimentos II; Tecnología de la conservación de alimentos; Investigación y metodología experimental; Balance de materia y energía en la industria de alimentos; Taller de alimentos III
5: Tecnología de lácteos; Nutrición y alimentación I; Tecnología de frutas y hortalizas; Costos de producción; Evaluación sensorial; Fenómenos de transporte en ingeniería de alimentos I
6: Tecnología de cereales; Tecnología de la carne; Operaciones unitarias de ingeniería de alimentos I; Biotecnología alimentaria I; Pasantía en la industria
"""),
    # A picture; the last year is one block of two subjects.
    (UAJMS, "Enfermería", "grado", "http://www.uajms.edu.bo/enfermeria/wp-content/uploads/sites/65/2025/04/PLAN-DE-ESTUDIOS.jpg", """
1: Microbiología y parasitología; Fundamentos de enfermería I; Psicología del desarrollo humano; Anatomía y fisiología I; Biología y genética; Expresión oral y escrita
2: Sociología y antropología; Formación habilidades; Enf. comunitaria (salud y rel. nal); Nutrición y dietética; Fundamentos de enfermería II; Anatomía y fisiología II
3: Farmacología I; Bioquímica y laboratorio; Enfermería médico quirúrgica I; Enf. comunitaria II; Pedagogía y didáctica
4: Embriología; Farmacología II; Enfermería médico quirúrgica II; Enfermería comunitaria III; Bioestadística y demografía
5: Enf. de atención a la mujer y RN I; Enf. comunitaria IV; Epidemiología; Metodología de la investigación
6: Enf. atención de la mujer y RN II; Enfermería comunitaria V; Administración sanitaria
7: Enfermería pediátrica; Enfermería comunitaria VI; Adm. de servicios de enfermería I
8: Adm. de servicios en enfermería II; Investigación aplicada
9: Internado rotatorio clínico y comunitario; Proyecto de intervención
"""),
    (UAJMS, "Medicina Veterinaria y Zootecnia", "grado", "https://www.uajms.edu.bo/fciv/medicina-veterinaria-y-zootecnia/", """
1: Anatomía descriptiva veterinaria; Histología veterinaria I; Bioquímica veterinaria I; Bioestadística; Ecología; Práctica laboral I
2: Anatomía topográfica veterinaria; Histología veterinaria II; Bioquímica veterinaria II; Redacción técnica-científica; Diseño experimental; Práctica laboral II
3: Fisiología veterinaria I; Parasitología veterinaria; Microbiología e inmunología; Genética; Práctica laboral III
4: Patología general veterinaria; Fisiología veterinaria II; Bacteriología, micología y virología; Mejoramiento genético; Práctica laboral IV
5: Farmacología veterinaria; Semiología y anatomía aplicada; Patología sistémica; Reproducción animal; Forrajes
6: Farmacología veterinaria II; Enfermedades parasitarias; Enfermedades infecciosas; Técnicas quirúrgicas; Manejo de praderas
7: Patología de la reproducción; Nutrición animal; Porcinotecnia; Avicultura; Metodología de la investigación
8: Clínica y cirugía animales menores; Laboratorio clínico; Alimentos y alimentación; Bovinos de leche; Bovinos de carne
9: Clínica y cirugía animales mayores; Adm. agropecuario; Actividad profesionalización I
10: Elaboración y evaluación de proyectos; Actividad profesionalización
"""),
    # FAADU: the basic plan of each career, one level per year; the fifth year of Arquitectura is the degree work (taller de grado,
    # trabajo dirigido or tesis, one of the three), left out. Optional subjects and those of one mention are left out too, and
    # Diseño Gráfico's "Seminarios", repeated on every level, is written once.
    (UMSA, "Arquitectura", "grado", "https://faadu.umsa.bo/carreras/arquitectura/malla-curricular/", """
año 1: Taller de proyectos 1; Teoría y morfología 1; Representación y expresión 1; Introducción a historia de la arquitectura; Teoría, métodos y técnicas de investigación; Edificaciones 1; Condiciones ambientales en arquitectura; Razonamiento matemático
año 2: Taller de proyectos 2; Teoría y morfología 2; Representación y expresión 2; Historia de la arquitectura 1; Urbanismo y territorio 1; Edificaciones 2; Diseño de instalaciones; Tipología estructurales
año 3: Taller de proyectos 3; Teoría y morfología 3; Representación y expresión 3; Historia de la arquitectura 2; Urbanismo y territorio 2; Edificaciones 3; Instalaciones especiales; Análisis estructural 1
año 4: Taller de proyectos 4; Teoría y morfología 4; Historia de la arquitectura 3; Urbanismo y territorio 3; Edificaciones 4; Análisis estructural 2
"""),
    (UMSA, "Artes Plásticas", "grado", "https://faadu.umsa.bo/carreras/artes/malla-curricular", """
año 1: Taller de Dibujo 1; Taller de Escultura 1; Taller de Grabado 1; Taller de Pintura 1; Diseño y Composición; Historia general del Arte 1; Sociología del Arte; Iniciación a la investigación
año 2: Taller de Dibujo II; Taller de Escultura II; Taller de Grabado II; Taller de Pintura II; Taller de Cerámica I; Historia General del Arte II; Psicología del Arte; Dibujo Lineal
año 3: Taller de Dibujo III; Taller de Fotografía; Historia General del Arte III; Historia del Arte Americano y Nacional I; Taller de Cerámica II
año 4: Taller de Dibujo IV; Historia General del Arte IV; Historia del Arte Americano y Nacional II; Teoría General del Arte; Serigrafía Artística; Metodología de la investigación
"""),
    (UMSA, "Diseño Gráfico", "grado", "https://faadu.umsa.bo/carreras/diseno/malla-curricular", """
año 1: Taller de Dibujo I; Técnicas de impresión I; Diseño y Composición; Taller Pintura I; Historia del Diseño grafico; Seminarios; Historia general del Arte I; Sociología del Arte; Iniciación a la investigación
año 2: Taller de Dibujo II; Técnicas de Impresión II; Taller de Diseño Publicitario I; Taller de Tipografía; Diseño Gráfico Computarizado; Taller de Fotografía; Redacción Publicitaria; Historia General Del Arte II; Dibujo Lineal; Historia Del Arte Americano y Nacional I
año 3: Taller de Dibujo Publicitario; Serigrafía Técnica I; Taller de Diseño Publicitario II; Teoría y técnica de la publicidad I; Diseño Grafico computarizado II; Taller de Fotografía Publicitaria; Marketing; Historia general del Arte III; Historia Del Arte Americano y Nacional II
año 4: Practicas Profesional; Serigrafia II; Taller de Audiovisual; Teoría y técnica de la publicidad II; Diseño Grafico computarizado III; Historia general del Arte IV; Metodología de la Investigación
"""),
]


# Names the source misprints or breaks ("Hormigón Armando", "Empredimiento", "EPISTEMOLOGÍ A") are written right here
# and listed, as the user accepted them, in data/correcciones/nombres_aceptados_bolivia_2026-12-27.txt.


def leer(codigo: str, programa: str, nivel: str, url: str, malla: str) -> list[tuple]:
    salida, vistos = [], set()
    for linea in malla.strip().splitlines():
        if linea.startswith("http"):  # the plan goes on in another document
            url = linea
            continue
        etapa, nombres = linea.split(": ", 1)
        numero = int(re.search(r"\d+", etapa)[0])
        anual = etapa.startswith("año")
        for nombre in nombres.split("; "):
            if nombre.lower() in vistos:
                raise ValueError(f"{programa}: repetida {nombre}")
            vistos.add(nombre.lower())
            salida.append(("BOL", codigo, programa, nivel, numero if anual else (numero + 1) // 2,
                           "" if anual else f"semestre {numero}", nombre, url))
    anios = {f[4] for f in salida}
    if anios != set(range(1, max(anios) + 1)):
        raise ValueError(f"{programa}: años {sorted(anios)}")
    return salida


def filas() -> list[tuple]:
    return [fila for plan in PLANES for fila in leer(*plan)]


def main() -> None:
    hechas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(hechas)
    print(len(hechas), "filas,", len({f[1:4] for f in hechas}), "programas")


if __name__ == "__main__":
    main()
