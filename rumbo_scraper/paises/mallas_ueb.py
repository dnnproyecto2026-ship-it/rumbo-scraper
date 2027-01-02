"""Plans of the Universidad Evangélica Boliviana, one picture per career, linked from each career's page (ueb.edu.bo).

The pictures are in Google Drive: the user authorized these exact documents on 2026-12-27. They are transcribed here with each
subject's credits, and a semester whose credits do not add up to the total the picture prints is an error, so no row can be missed.
Electives (and the instrument each Música student chooses) are counted but not loaded.

Six names the OCR does not read were accepted by the user on 2026-12-27 (`data/correcciones/nombres_aceptados_bolivia_2026-12-27.txt`).

Not here: Comunicación Multimedia Estratégica, Ingeniería de Sistemas and Medicina, which the registry does not have by that name.

    python -m rumbo_scraper.paises.mallas_ueb SALIDA.tsv
"""
import csv
import re
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_umsa import leer as leer_malla

UEB = "universidad-evangelica-boliviana"
DRIVE = "https://drive.google.com/uc?export=download&id="
ELECTIVA = re.compile(r"(Electiva|Instrumento electivo)\b")

# (programme, level, Drive id, "semester [credits]: subject credits; ...")
PLANES = [
    ("Administración General", "grado", "1nEvYZvV_iCsNQM3D70IWULRUGksMHICO", """
1 [29]: Administración I 4; Contabilidad I 5; Estr. de aprendiz. y redacc. 4; El origen de la vida 3; Taller SIPES I (Empto. I) 5; Legislación comer. - tribut. 4; Matemática aplicada 4
2 [30]: Administración II 4; Contabilidad II 5; Introducción a la economía 4; Gestión del talento humano 4; Proyecto de vida 5; Taller SIPES II (Invest. I) 5; Legislación laboral 3
3 [30]: Contabilidad III 5; Microeconomía 4; Comportamiento organizacional 4; Inglés 5; Relaciones humanas 3; Taller SIPES III (Empto. II) 5; Estadística I 4
4 [31]: Mercadotecnia I 4; Contabilidad IV 5; Macroeconomía 4; Matemática financiera 4; Idioma nativo 5; Taller SIPES IV (Invest. II) 5; Estadística II 4
5 [29]: Organización y método 4; Mercadotecnia II 4; Costos I 5; Finanzas 4; Desarrollo organizacional 4; Ciencia y fe 3; Taller SIPES V (Resp. social) 5
6 [30]: Adm. de la producción 5; Comercio exterior 4; Costos II 4; Sistemas de inf. gerenciales 4; Análisis e inter. de EEFF. 4; Ética crist. y mis. integral 4; Taller SIPES VI (Empto. III) 5
7 [29]: Presupuesto y control 4; Decisiones gerenciales 5; Prácticas profesionales 6; Prep. y eval. de proyectos 5; Métodos de investigación 5; Investigación operativa 4
8 [36]: Taller de habilid. gerenciales 4; Seminario de grado 20; Electiva 4; Electiva 4; Electiva 4
"""),
    ("Auditoría", "grado", "1zpI_8IueYV5PIVe1xA96JUpJx9GoqCDn", """
1 [29]: Administración I 4; Contabilidad I 5; Estr. de aprendiz. y redacc. 4; El origen de la vida 3; Taller SIPES I (Empto. I) 5; Legislación comer. - tribut. 4; Matemática aplicada 4
2 [30]: Administración II 4; Contabilidad II 5; Introducción a la economía 4; Gestión del talento humano 4; Proyecto de vida 5; Taller SIPES II (Invest. I) 5; Legislación laboral 3
3 [30]: Informática contable I 4; Contabilidad III 5; Microeconomía 4; Inglés 5; Relaciones humanas 3; Taller SIPES III (Empto. II) 5; Estadística I 4
4 [31]: Informática contable II 4; Contabilidad IV 5; Macroeconomía 4; Matemática financiera 4; Idioma nativo 5; Taller SIPES IV (Invest. II) 5; Estadística II 4
5 [29]: Contabilidad agropecuaria 4; Contabilidad bancaria 4; Contabilidad de cooperativas 4; Costos I 5; Finanzas 4; Ciencia y fe 3; Taller SIPES V (Resp. social) 5
6 [30]: Auditoría I 5; Contab. minera y petrolera 4; Costos II 4; Sistemas de info. gerenciales 4; Análisis e inter. de EEFF. 4; Ética crist. y mis. integral 4; Taller SIPES VI (Empto. III) 5
7 [29]: Prácticas profesionales 6; Auditoría II 5; Auditoría impositiva 4; Presupuesto y control 4; Prep. y eval. de proyectos 5; Métodos de investigación 5
8 [36]: Auditoría de gestión (oper.) 4; Seminario de grado 20; Electiva 4; Electiva 4; Electiva 4
"""),
    ("Bioquímica y Farmacia", "grado", "1XutLoWYvEqgdtG5S-41USVjSih6BqlLu", """
1 [32]: Anatomía humana 5; Biología celular y genética 5; Estr. de aprendiz. y redacc. 4; El origen de la vida 3; Matemática aplicada 5; Física aplicada 4; Química general e inorgánica 6
2 [33]: Fisiología humana 5; Química orgánica 4; Idioma nativo 5; Proyecto de vida 5; Bioest. y epidem. (SIPES I) 4; Química analítica 5; Termodinámica 5
3 [33]: Química orgánica funcional 4; Inglés 5; Relaciones humanas 3; Intr. a la salud pública 5; Anal. químico instrm. SIPES II 6; Farmacobotánica y fitoterapia 5; Operaciones unitarias 5
4 [30]: Bacteriología general 5; Bioquímica estructural 4; Parasitología y entomología 5; Fisiopat. y clín. propedéutica 5; Farmacog. y fitoqmc. SIPES III 6; Farmacotecnia y homeopatía 5
5 [33]: Bioquímica metabólica 5; Bacteriología y micología 5; Farmacología general 5; Ciencia y fe 3; Bioquímica de los alimentos 5; Farm. ind. y contr. de calidad 6; Electiva 4
6 [33]: Análisis químico clínico 6; Inmunología y virol. SIPES IV 5; Farmacología aplicada 5; Ética crist. y mis. integral 4; Bromatología 4; Tec. farmacéut. y cosmiatría 5; Electiva 4
7 [33]: Biología molecular 5; Hematología y banco de sangre 5; Toxicología clínica y forense 6; Met. de la investigación 4; Deontología y legislación 3; Microbiología industrial 5; Química farmacéutica 5
8 [38]: Biotecnología 4; Farm. hospt. y comunt. SIPES V 5; Seminario de grado 20; Administración y regencia 4; Toxicología de los alimentos 5
"""),
    ("Enfermería", "grado", "19pQWe-hJjAwaEZx1jbRlLvjg2UTk74nW", """
1 [34]: Anatomía humana 5; Biología celular y genética 5; Química gral. e inorgánica 5; Introducción a la enfermería 8; Salud pública 4; Estr. de aprendiz. y redacc. 4; El origen de la vida 3
2 [33]: Fisiología humana 5; Bioquímica 4; Cuidados básicos de la salud 8; Nutrición y dietoterapia 4; Proyecto de vida 5; Taller SIPES I (Intr. proy.) 3; Matemática aplicada 4
3 [33]: Epidemiología 4; Farmacología general 3; Fisiopatología 4; Microbiología 4; Salud del adulto 12; Relaciones humanas 3; Taller SIPES II (C.C.V.A.M.) 3
4 [33]: Farmacología clínica 4; Enfermería quirúrgica 4; Psicología del desarrollo hum. 4; Progr. salud y medio ambiente 4; Salud de la mujer 10; Ética crist. y mis. integral 4; Taller SIPES III (C.C.V.Mujer) 3
5 [33]: Didáctica en enfermería 3; Salud mental y psiquiatría 8; Preparación evaluación proy. 3; Salud del niño y del adolesc. 10; Ciencia y fe 3; Taller SIPES IV (C.C.V.N. y A.) 3; Electiva 3
6 [33]: Administración general 3; Cuidados intensivos 14; Deontología en enfermería 3; Métodos de investigación 5; Idioma nativo 5; Taller SIPES V (Investig. EBE) 3
7 [33]: Gerencia de servicios hospit. 15; Seminario de grado I 10; Inglés 5; Electiva 3
8 [35]: Gerencia de serv. salud publ. 10; Internado rotatorio 12; Inglés técnico 3; Seminario de grado II 10
"""),
    ("Agropecuaria", "grado", "16GL8N1YkZ-LuwyoxkCWAItM6OOlLfB1T", """
1 [33]: Genética general 5; Física aplicada 5; Estr. de aprendiz. y redacc. 5; El origen de la vida 3; Taller SIPES I 5; Química general 5; Anatomía animal 5
2 [33]: Fisiología vegetal 5; Botánica general 5; Agrometereología 3; Taller SIPES II 5; Matemáticas I 5; Química orgánica aplicada 5; Fisiología animal 5
3 [34]: Entomología agrícola 4; Prod. y manejo de praderas 4; Suelos y fertilizantes 5; Inglés 3; Relaciones humanas 3; Taller SIPES III 5; Matemática II 5; Sanidad animal I 5
4 [32]: Sanidad vegetal 5; Mecanización agrícola 5; Idioma nativo 3; Proyecto de vida 3; Taller SIPES IV 5; Riegos y drenajes 5; Sanidad animal II 6
5 [34]: Legislación agropecuaria 4; Agricultura general 5; Diseño experimental 5; Taller SIPES V 5; Const. rurales y agrimensura 4; Nut. y alimentación animal 6; Reproducción animal 5
6 [34]: Prod. de hortalizas y frutales 4; Ética crist. y mis. integral 4; Taller SIPES VI 5; Producción de aves 5; Producción de carne 6; Producción de leche 5; Producción de cerdos 5
7 [32]: Adm. agropecuaria y marketing 5; Prepar. y elabor. de proyectos 5; Fitomejoramiento 5; Agroecología 4; Ext. agrícola y desarr. rural 5; Ciencia y fe 3; Métodos de investigación 5
8 [34]: Prácticas pre-profesional 16; Seminario de grado 10; Electiva 4; Electiva 4
"""),
    ("Electromecánica", "grado", "1uD93XqshZ8sPph7pceJHL_7PJN6xQjo8", """
1 [31]: Medidas eléct. y electrónicas 5; Análisis de circuitos I 5; Estr. de aprendiz. y redacc. 4; El origen de la vida 3; Programación I 5; Álgebra I 5; Química general 4
2 [35]: Análisis de circuitos II 5; Física I 5; Proyecto de vida 5; Taller eléctrico I SIPES I 5; Programación II 5; Cálculo I 5; Álgebra II 5
3 [32]: Estabilidad 4; Electrónica analógica I 5; Física II 5; Relaciones humanas 3; Taller electrónico SIPES II 5; Cálculo II 5; Probabilidades y estadística 5
4 [33]: Ciencia de los materiales 4; Dibujo técnico computarizado 5; Mecánica racional 4; Proyectos eléctricos 5; Física III 5; Taller eléctrico II-SIPES III 5; Ecuaciones diferenciales 5
5 [33]: Control y servomecanismos I 5; Termodinámica 4; Resistencia de los materiales 4; Tecnología mecánica 4; Mecánica de fluidos 4; Electromagnetismo 5; Ética crist. y mis. integral 4; Ciencia y fe 3
6 [34]: Control y servomecanismos II 5; Máquinas térmicas 4; Máquinas hidráulicas 4; Elementos de máquinas 4; Máquinas eléctricas 4; Idioma nativo 3; Taller mecánico I SIPES IV 5; Electiva 5
7 [34]: Automatización de procesos I 5; Máquinas de elevación y trans. 5; Sist. hidráulicos y neumáticos 5; Inglés I 4; Métodos de investigación 5; Taller mecánico II SIPES V 5; Electiva 5
8 [34]: Automatización de procesos II 5; Electrónica de potencia 4; Seminario de grado 20; Taller automatización SIPES VI 5
"""),
    ("Ingeniería Electrónica", "grado", "1WFckjGCscNJZf2A9Y3pKi35thoUxlTRd", """
1 [32]: Medidas eléct. y electrónicas 5; Análisis de circuitos I 5; Estr. de aprendiz. y redacc. 5; El origen de la vida 3; Programación I 5; Álgebra I 5; Química general 4
2 [34]: Análisis de circuitos II 5; Física I 5; Proyecto de vida 4; Taller eléctrico SIPES I 5; Programación II 5; Cálculo I 5; Álgebra II 5
3 [32]: Electrónica analógica I 5; Física II 5; Inglés I 4; Relaciones humanas 3; Taller electrónico I- SIPES II 5; Cálculo II 5; Probabilidades y estadística 5
4 [33]: Electrónica analógica II 5; Sistemas digitales I 5; Física III 5; Idioma nativo 3; Taller electrón. II- SIPES III 5; Ecuaciones diferenciales 5; Redes I 5
5 [33]: Control y servomecanismos I 5; Sistemas digitales II 5; Electromagnetismo 5; Ciencia y fe 3; Redes II 5; Telecomunicaciones I 5; Procesamiento digi. de señales 5
6 [34]: Control y servomecanismos II 5; Microprocesadores 5; Ética crist. y mis. integral 4; Taller telecomunic. SIPES IV 5; Redes III 5; Telecomunicaciones II 5; Electiva 5
7 [38]: Automatización de procesos I 5; Métodos de investigación 5; Taller redes SIPES V 5; Redes IV 5; Telecomunicaciones III 5; Sistemas de comunicaciones 4; Telefonía I 4; Electiva 5
8 [38]: Automatización de procesos II 5; Electrónica de potencia 4; Seminario de grado 20; Taller automatización SIPES VI 5; Telefonía II 4
"""),
    ("Ingeniería en Redes y Telecomunicaciones", "grado", "1S31hUrNX2Q4fwBL1hngUI0-uAtd45Hge", """
1 [31]: Medidas eléct. y electrónicas 5; Análisis de circuitos I 5; Estr. de aprendiz. y redacc. 4; El origen de la vida 3; Programación I 5; Álgebra I 5; Química general 4
2 [35]: Análisis de circuitos II 5; Física I 5; Proyecto de vida 5; Taller eléctrico SIPES I 5; Programación II 5; Cálculo I 5; Álgebra II 5
3 [33]: Electrónica analógica I 5; Física II 5; Inglés I 5; Relaciones humanas 3; Taller electr. I - SIPES II 5; Cálculo II 5; Telecomunicaciones I 5
4 [30]: Electrónica analógica II 5; Sistemas digitales I 5; Taller electr. II - SIPES III 5; Ecuaciones diferenciales 5; Redes I 5; Telecomunicaciones II 5
5 [32]: Administración I 5; Ciencia y fe 3; Probabilidades y estadística 5; Redes II 5; Telecomunicaciones III 5; Telefonía I 4; Procesamiento digi. de señales 5
6 [33]: Microprocesadores 5; Ética crist. y mis. integral 4; Idioma nativo 5; Taller de telecomuni. SIPES IV 5; Redes III 5; Sistemas operativos I 5; Telefonía II 4
7 [34]: Métodos de investigación 5; Taller redes SIPES V 5; Sistemas operativos II 5; Redes IV 5; Sistemas de comunicaciones 4; Electiva 5; Electiva 5
8 [38]: Seminario de grado 20; Taller de seguridad SIPES VI 4; Redes V 4; Seguridad en redes 5; Seguridad informática 5
"""),
    ("Inglés", "grado", "1erMCev7ft4TBxXu6SbrFelgM5bFS9rUQ", """
1 [27]: Estr. de aprendiz. y redacc. 4; El origen de la vida 3; Lengua española I 5; Lengua inglesa I 5; Gramática inglesa I 5; Tecnologías educativas 5
2 [30]: Proyecto de vida 5; Lengua española II 5; Literatura universal 5; Lengua inglesa II 5; Gramática inglesa II 5; Pedagogía I 5
3 [31]: Relaciones humanas 3; SIPES I 4; Composición I 4; Lengua inglesa III 5; Gramática inglesa III 5; Pedagogía II 5; Traducción I 5
4 [33]: Idioma nativo 5; Taller SIPES II 4; Literatura hispanoamericana 5; Composición II 4; Lengua inglesa IV 5; TESOL I 5; Traducción II 5
5 [31]: Ciencia y fe 3; Métodos de investigación 5; Fonética inglesa 4; Literatura inglesa I 5; Conversación I 4; TESOL II 5; ESP I - Tecnología 5
6 [25]: Ética crist. y mis. integral 4; Taller SIPES III 3; Conversación II 4; Literatura inglesa II 5; Práctica docente I 5; Interpretación I 4
7 [33]: Seminario de grado I 5; Taller SIPES IV 4; Literatura inglesa III 5; Práctica docente II 5; Interpretación II 5; ESP II Turismo 5; Electiva I 4
8 [21]: Seminario de grado II 8; Lingüística 4; Electiva II 5; Electiva III 4
"""),
    ("Laboratorio Clínico", "tecnicatura", "19XSN_TcLznnfDZi0FmURc2-NQ4h7CEA4", """
1: Biología celular y genética; Anatomía humana; Operaciones básicas de laboratorio; Química general e inorgánica; Primeros auxilios; Origen de la vida; Estrategias de aprendizaje e informática
2: Parasitología y entomología; Fisiología humana; Bioquímica estructural; Histología; Bioestadística y epidemiología; Proyecto de vida; Idioma nativo
3: Inmunología y virología; Citopatología; Fisiopatología y clínica; Propedéutica; Introducción a la salud pública; Histotecnia; Relaciones humanas; Ciencia y fe
4: Bacteriología general; Serología clínica; Análisis químico instrumental; Ética y realidad nacional
5: Metodología de la investigación; Hematología y banco de sangre; Bacteriología y micología; Deontología y legislación; Toxicología clínica y forense; Internado rotatorio
6: Administración y regencia
"""),
    ("Música", "grado", "1zZ05v_7xqDIz8wcMHqP7jaduFWZlK7oN", """
1 [30]: Piano complementario I 4; Ensamble vocal-instrumental I 5; Estr. de aprendiz. y redacc. 4; El origen de la vida 3; Teoría y audio perceptiva I 5; Ritmo y expresión corporal I 5; Instrumento electivo I 4
2 [32]: Piano complementario II 4; Ensamble vocal-instrumental II 4; Proyecto de vida 5; Historia de la música I 3; Teoría y audio perceptiva II 5; Ritmo y expresión corporal II 3; SIPES I - Proyectos musicales 4; Instrumento electivo II 4
3 [31]: Piano complementario III 4; Ensamble voc.-instrum. III 4; Inglés 5; Relaciones humanas 3; Historia de la música II 3; Adiestramiento armónico I 3; Armonía I 5; Instrumento electivo III 4
4 [32]: Piano complementario IV 4; Ensamble vocal-instrumental IV 4; Idioma nativo 5; Historia de la música III 3; Adiestramiento armónico II 3; Armonía II 5; SIPES II 4; Instrumento electivo IV 4
5 [30]: Dirección coral e instrum. I 3; Ensamble vocal-instrumental V 4; Ciencia y fe 3; Historia de la mús. boliviana 3; Análisis musical 4; Contrapunto 4; SIPES III 4; Electiva I 5
6 [30]: Dirección coral e instrum. II 3; Metodología del canto coral 3; Ensamble vocal-instrumental VI 4; Ética crist. y mis. integral 4; Armonía funcional 4; Pedagogía musical 3; SIPES IV - Musicoterapia I 4; Electiva II 5
7 [27]: Dirección coral e instrum. III 3; Ensamble voc. instrum. VII 4; Metod. de la investigación 5; Pedagogía especializada 3; Práctica pedagógica I 3; SIPES V - Musicoterapia II 4; Electiva III 5
8 [28]: Seminario de grado I 20; Práctica pedagógica II 3; Electiva IV 5
"""),
    ("Nutrición y Dietética", "grado", "1qfZPjtrfSHKPcEVccUix0jf2SmlolZli", """
1 [31]: Anatomía humana 5; Biología celular y genética 4; Química general e inorgánica 5; Introducción a la nutrición 5; Estr. de aprendiz. y redacc. 4; El origen de la vida 3; Matemática aplicada 5
2 [35]: Fisiología humana 5; Química orgánica 5; Nut. en el ciclo de la vida 5; Nutrición básica 5; Proyecto de vida 5; Introd. a la salud pública 5; Bioestadística y epidemiología 5
3 [32]: Fisiopatología del adulto 5; Inglés 5; Relaciones humanas 3; Técnica dietética 5; Bioquímica nutricional 5; IEC en salud y nutrición 4; Eval. del estado nutricional 5
4 [35]: Fisiopatología infanto-juvenil 5; Microbiología general 5; Idioma nativo 5; Técnica dietoterápica 5; Taller SIPES I (Ind. aliment.) 5; Tecnología de alimentos 6; Marketing en nutrición 4
5 [32]: Dietoterapia del adulto 5; Ciencia y fe 3; Adm. gral. de serv. de alim. 4; Taller SIPES II (Deporte) 5; Bromatología 6; Nutrición en el deporte I 4; Polít. y prog. en salud y nut. 5
6 [32]: Dietoterapia infanto-juvenil 5; Ética crist. y mis. integral 4; Adm. en serv. de alim. asist. 5; Taller SIPES III (GSA) 5; Inoc. alim. y sist. de calidad 5; Nutrición en el deporte II 4; Métodos de investigación 4
7 [35]: Farmacología aplicada a nut. 4; Nutrición ortomolecular 4; Gest. y emprendimiento en GSA 4; Taller SIPES IV (Salud publ.) 5; Seguridad alimentaria nutrnal. 4; Prep. eval. de proy. sociales 4; Seminario de grado I 10
8 [34]: Taller SIPES V (Clínica) 9; Polít. y legislación aliment. 3; Seminario de grado II 10; Electiva 4; Electiva 4; Electiva 4
"""),
    ("Psicología", "grado", "1OKH7mjUxF2PeD0TSS7XnsaDdxGXTTheU", """
1 [24]: Bio-psicología 4; Estr. de aprendiz. y redacc. 4; El origen de la vida 3; Fundamentos de la psicología 5; Filosofía 4; Psicología social comunitaria 4
2 [31]: Estadística 4; Proyecto de vida 5; Psico. - fisiología 4; Teorías y sistemas en psi. 5; Psi. del desarrollo humano I 5; Teorías del aprendizaje 4; Comportamiento organizacional 4
3 [30]: Inglés 5; Relaciones humanas 3; Neuropsicología 5; Psi. del desarrollo humano II 5; Psicología educativa I 4; Psicología organizacional 4; SIPES I (Social) 4
4 [31]: Idioma nativo 5; Psicología de la personalidad 5; Psicopatología I 5; Psicología educativa II 4; Adm. y gestión de RRHH 4; Etno-psicología 4; SIPES II (Educativa) 4
5 [30]: Ciencia y fe 3; Metodología de la invest. I 5; Test psicométricos 5; Psicopatología II 5; Psi. del trab. y salud ocupac. 4; Diag. e interv. soc. comunit. 4; SIPES III (Clínico) 4
6 [29]: Ética crist. y mis. integral 4; Metodología de la invest. II 4; Técnicas proyectivas 5; Psicología clínica 4; Intervención educativa 4; Diseño y eval. de proy. soc. 4; SIPES IV (Organizacional) 4
7 [34]: Seminario de grado I 10; Teor. y téc. de psicoterapia 4; Evaluación psicológica 4; Educación especial 4; Interv. en la emp. y organiz. 4; SIPES V (Clínico) 4; Electiva 4
8 [31]: Seminario de grado II 10; Taller de psicoterapia 5; Psicología de la sexualidad 4; Psicología jurídica y forense 4; Electiva 4; Electiva 4
"""),
    ("Teología", "grado", "1I3Mn9mqns8suKpFGXaauMGiEQGnPkfIx", """
1 [31]: Filosofía y santidad 5; Teología I 4; Estr. de aprendiz. y redacc. 5; El origen de la vida 3; Introducción a la misiología 5; Pentateuco 5; Evangelios 4
2 [31]: Teología II 5; Proyecto de vida 4; Taller SIPES I 4; Historia eclesiástica I 4; Fundamentos bíblicos de misión 5; Evangelismo y discipulado 4; Hechos, romanos y gálatas 5
3 [31]: Hermenéutica 5; Inglés 3; Relaciones humanas 3; Taller SIPES II (Homilética) 5; Historia eclesiástica II 5; Epístolas pastorales 5; Libros históricos 5
4 [31]: Reflexión teológica 4; Teo. del antiguo testamento 5; Idioma nativo 3; Taller SIPES III 4; Antropología cultural y misión 5; Libros poéticos 5; Escatología 5
5 [31]: Griego gramática 5; Teología del nuevo testamento 5; Ciencia y fe 3; Taller SIPES IV 4; Religiones comparadas 4; Consejería pastoral 5; Profetas mayores y menores 5
6 [29]: Griego lectura y exégesis 5; Ética crist. y mis. integral 4; Taller SIPES V (Capellanía) 5; Misión transcultural 5; Administración pastoral 5; Métodos de investigación I 5
7 [30]: Métodos exegéticos 5; Pedagogía y didáctica 5; Taller SIPES VI 5; Teología pastoral 5; Métodos de investigación II 5; Electiva 5
8 [26]: Teología contemporánea 5; Taller SIPES VII 5; Liderazgo en misión 5; Seminario de grado 6; Electiva 5
"""),
    ("Medicina Veterinaria y Zootecnia", "grado", "1K4Q2KANRyN1_xacJBaT8RGFtENuQb5aS", """
1 [30]: Bioquímica veterinaria 4; Estr. de aprendiz. y redacc. 5; El origen de la vida 3; Anatomía descriptiva vet. I 5; Zootecnia especial 5; Etol. - comportamiento animal 4; Saberes originarios en la MVZ 4
2 [30]: Proyecto de vida 4; Taller SIPES I 5; Anatomía topográfica vet. II 5; Fisiología especial vet. 5; Parasit. y enfer. paras. vet. 5; Imagenología veterinaria 3; Ecología zootécnica 3
3 [34]: Forrajicultura 5; Inglés 3; Relaciones humanas 3; Taller SIPES II 5; Histopatología veterinaria 5; Microbiología veterinaria 5; Equinocultura 4; Cebuinocultura 4
4 [31]: Bioestadística 4; Genética general y aplicada 4; Técnicas quirúrgicas 4; Idioma nativo 3; SIPES III 5; Pato. clínica e inter. diagnos 4; Farmacología veterinaria 4; Toxicología veterinaria 3
5 [34]: Clínica animales menores exot. 5; Planif. empresas agropecuarias 4; Ciencia y fe 3; Diseño experimental 4; Taller SIPES IV 5; Enfermedades infecciosas vet. 4; Nutrición y alimentac. animal 5; Electiva 4
6 [33]: Clínica de animales mayores 4; Prep. evaluación de proyectos 4; Ética crist. y mis. integral 4; Taller SIPES V 5; Epidemiología veterinaria 4; Repro. manejo genét. androlog. 4; Producción de leche 4; Producción de carne 4
7 [30]: Métodos de investigación 4; Taller SIPES VI 5; Hig. insp. alim. orig. animal 5; Deod. legisl. ética prof. vet. 4; Producción de cerdos 4; Producción de aves 4; Electiva 4
8 [20]: Seminario de grado 10; Prácticas pre-profesionales 10
"""),
]


def leer(programa: str, nivel: str, ident: str, malla: str) -> list[tuple]:
    sin_creditos = []
    for linea in malla.strip().splitlines():
        etapa, nombres = linea.split(": ", 1)
        numero, total = re.fullmatch(r"(\d+)(?: \[(\d+)\])?", etapa).groups()
        materias = [re.fullmatch(r"(.+) (\d+)", m).groups() if total else (m, 0) for m in nombres.split("; ")]
        if total and sum(int(c) for _, c in materias) != int(total):
            raise ValueError(f"{programa}, semestre {numero}: los créditos suman {sum(int(c) for _, c in materias)}, no {total}")
        sin_creditos.append(f"{numero}: " + "; ".join(n for n, _ in materias if not ELECTIVA.match(n)))
    return leer_malla(UEB, programa, nivel, DRIVE + ident, "\n".join(sin_creditos))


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
