"""Plans of studies of the Universidad de Aysén (Chile, 896): thirteen grids published as pictures, copied by hand from the document each
career page links in Google Drive (the user authorized those documents, and only those, on 2026-12-28).

Not here: the slots without a subject's name ("Electivo I", "Formación Fundamental I"...). "Probreza", a slip of the Trabajo Social grid,
is corrected: the verifier does not find that name, the user accepts it. Energías Renovables' "Práctica Profesional" takes both
semesters of the fifth year: it is under the first.

    python -m rumbo_scraper.paises.mallas_uaysen SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises.planes import COLUMNAS

DRIVE = "https://drive.google.com/uc?export=download&id="

PLANES = {  # programme: (document, the subjects of each of its ten semesters)
    "ADMINISTRACION PUBLICA": ("12Fvm2lxKL9TKRO3PL286ds4XWxvuQp65", """
Introducción a la Administración Pública|Introducción al Derecho|Contabilidad|Matemáticas|Herramientas Informáticas
Teoría de la Administración|Derecho Constitucional|Contabilidad Pública|Cálculo
Estructura y Funcionamiento de la Adm. Pública|Derecho Administrativo I|Microeconomía|Ciencia Política I|Inglés I
Administración Pública Local y Regional|Derecho Administrativo II|Macroeconomía|Ciencia Política II|Inglés II
Gestión Territorial y Descentralización|Gestión de Personas en el Sector Público|Metodología de la Investigación Social|Estadística y Probabilidades|Inglés III
Legislación Tributaria y Finanzas del Sector Público|Diseño y Gestión de Proyectos|Ciencia de Datos para la Gestión Pública|Teoría de las Políticas Públicas|Inglés IV
Planificación Estratégica|Administración Presupuestaria|Evaluación de Proyectos Sociales|Transformación Digital y Sistemas de Información en el Sector Público|Análisis y Evaluación de Políticas Públicas
Innovación en la Gestión Pública|Compras Públicas|Control de Gestión Pública|Ética y Probidad en el Sector Público|Participación Ciudadana en la Gestión Local
Práctica Profesional I|Taller de Titulación I
Práctica Profesional II|Taller de Titulación II"""),
    "AGRONOMIA": ("1K1NQTdijvhLwLvVnPSlwdN-jIkHlEbsF", """
Botánica|Geografía y Geomorfología|Álgebra y Trigonometría|Climatología|Taller Silvoagropecuario I|Herramientas Informáticas I
Taxonomía Vegetal|Química|Cálculo I|Herramientas Informáticas II|Inglés I
Bioquímica|Edafología y Morfología de Suelos|Física|Cálculo II|Taller Silvoagropecuario II|Inglés II
Fisiología Vegetal|Ecología de Ecosistemas|Zoología|Estadística|Taller Agroecología|Inglés III
Economía|Agroecología I|Fitopatología y Microbiología|Fertilidad y Nutrición Vegetal|Entomología|Inglés IV
Desarrollo y Extensión Rural|Ecología y Manejo de Praderas|Comercialización y Adm. de Empresas Silvoagropecuarias|Hidrología, Riego y Topografía|Manejo Sanitario Integrado|Genética
Fisiología y Alimentación Animal|Manejo Sustentable de Cereales y Cultivos|Recepción Remota y SIG|Tecnología de Ambientes Controlados y Uso de Energías Renovables|Economía y Naturaleza|Práctica Integrada
Formulación y Evaluación de Proyectos|Producción Animal Sustentable y Bienestar Animal I|Horticultura y Flores|Ordenación Territorial y Predial|Fruticultura Sustentable
Taller de Título I|Producción Animal Sustentable y Bienestar Animal II|Ética Profesional|Práctica Profesional I
Taller de Título II|Cambio Climático y su impacto en la Agricultura|Agroecología II|Estudios de Casos Agropecuarios"""),
    "DERECHO": ("15ry_f9F4DM0HkIaLN8lD7rjoHV1gaRFl", """
Introducción al Derecho|Historia del Derecho|Fundamentos Filosóficos del Derecho|Instituciones Políticas|Herramientas Informáticas
Derecho Civil: Personas y Acto Jurídico|Derecho Constitucional|Metodología y Razonamiento Jurídico|Pensamiento Económico|Inglés I
Derecho Civil: Derechos Reales|Derecho Procesal Orgánico|Derechos Fundamentales|Inglés II
Derecho Civil: Derecho de las Obligaciones|Derecho Procesal: Disposiciones Comunes y Juicio Ordinario|Derecho Procesal Constitucional|Derecho Administrativo I|Inglés III
Derecho Civil: Derecho de Contratos|Derecho Procesal: Procedimiento Ejecutivo y Especiales|Derecho Penal: Parte General|Derecho Administrativo II|Derecho Económico|Inglés IV
Derecho de Daños|Derecho Procesal: Acciones y Recursos|Derecho Penal: Parte Especial I|Derecho Individual del Trabajo|Derecho Ambiental|Acto de Comercio y Contratación Mercantil
Derecho Civil: Derecho de Familia y Sucesorio|Derecho Procesal Penal|Derecho Penal: Parte Especial II|Derecho Colectivo del Trabajo y Seguridad Social|Derecho Tributario: Parte General|Organización Jurídica de los Negocios
Solución Alternativa de Conflictos|Internacional Público: Temas Actuales|Régimen Jurídico de Zonas Extremas|Derecho Tributario: Parte Especial|Derecho de los Recursos Naturales
Clínica Jurídica y Taller de Litigación y Redacción Jurídica I|Actividad de Licenciatura Seminario Integrativo de Derecho Privado
Clínica Jurídica y Taller de Litigación y Redacción Jurídica II|Actividad de Licenciatura Seminario Integrativo de Derecho Público"""),
    "ENFERMERIA": ("1QIoR6cdtAG-TeMESqgsdB6AORon2NT9F", """
Fundamentos Disciplinarios de la Enfermería|Biología Celular y Genética|Anatomía|Fundamentos Socioculturales de la Salud|Herramientas Informáticas
Cuidados de la Enfermería en el Ciclo Vital I|Química y Bioquímica|Fisiología General y de Sistemas|Histología
Cuidados de la Enfermería en el Ciclo Vital II|Inmunología y Agentes Vivos|Fisiopatología|Psicología General y del Desarrollo|Inglés I
Gestión del Cuidado de la Persona Adulta|Educación para la Salud e Interculturalidad|Farmacología|Salud Pública y Epidemiología I|Inglés II
Enfermería en Salud Mental y Psiquiatría|Gestión y Liderazgo en Salud|Salud Pública y Epidemiología II|Enfermería en Trabajo Comunitario y Ruralidad|Inglés III
Gestión del Cuidado en Recién Nacido, Infancia y Adolescencia I|Gestión del Cuidado de Personas Mayores I|Liderazgo en la Gestión del Cuidado I|Investigación en Salud I|Inglés IV
Gestión del Cuidado en Recién Nacido, Infancia y Adolescencia II|Gestión del Cuidado de Personas Mayores II|Liderazgo en la Gestión del Cuidado II|Investigación en Salud II|Módulo Integrado de Ética, Bioética y Género del Cuidado
Enfermería en Urgencias, Emergencias y Desastres|Formulación y Evaluación de Proyectos de Salud|Enfermería en el Paciente en Unidad de Agudo|Seminario de Investigación
Internado Profesional I
Internado Profesional II"""),
    "INGENIERIA CIVIL EN ENERGIAS RENOVABLES": ("13BaelsAP01B-7gCOolOjTJeEQqHlr7Q8", """
Álgebra y Trigonometría|Introducción al Cálculo|Química|Taller de Ingeniería I|Herramientas Informáticas
Álgebra Lineal|Cálculo I|Física I|Taller de Ingeniería II|Programación I
Cálculo II|Física II|Taller de Ingeniería III Energías Renovables|Programación II|Inglés I
Cálculo III|Física III|Probabilidad y Estadística Aplicada|Regulación y Mercado Energético|Inglés II
Fundamentos de Ingeniería Eléctrica|Termodinámica|Tecnologías de Generación Convencionales|Optimización|Inglés III
Sistemas Eléctricos de Potencia|Mecánica de Fluidos y Transferencia de Calor|Tecnologías de Generación No Convencionales I|Cambio Climático y Mecanismos de Mitigación|Normativa y Seguridad Eléctrica|Inglés IV
Planificación y Gestión Energética|Taller de Modelamiento de Recursos Energéticos|Tecnologías de Generación No Convencionales II|Sistemas de Control y Automatización|Taller de Generación Eléctrica e Instalación en Baja Tensión
Eficiencia Energética y Construcción Sustentable|Sistemas de Almacenamiento|Diseño y Evaluación de Proyectos Energéticos Sustentables|Operación y Mantenimiento de Sistemas Eléctricos|Participación Ciudadana|Taller Diseño y Proyecto de Instalaciones Eléctricas
Taller de Título I|Práctica Profesional
Taller de Título II"""),
    "INGENIERIA CIVIL INDUSTRIAL": ("1Gwj6yib7D6sa8YnJS1WHYTarLE6KXOrw", """
Matemáticas|Química|Taller de Ingeniería I|Herramientas Informáticas|Inglés: Taller de Conversación
Cálculo I: Diferencial e Integral|Álgebra Lineal|Física I|Taller de Ingeniería II|Programación I: Introducción
Cálculo II: Cálculo en Varias Variables|Biociencias|Física II|Taller de Ingeniería III|Programación II: Creación de APP Computacionales|Inglés I
Cálculo III: Ecuaciones Diferenciales|Matemáticas Discretas: Combinatoria, Grafos|Física III|Taller de Ingeniería IV|Métodos Experimentales|Inglés II
Probabilidades y Estadísticas Aplicadas|Optimización|Física IV|Micro y Macroeconomía|Inglés III
Investigación de Operaciones|Emprendimiento e Innovación|Evaluación de Proyectos|Introducción a las TICA|Inglés IV
Gestión de Operaciones I|Marketing|Gestión de Recursos Humanos|Ingeniería de Datos
Gestión de Operaciones II|Finanzas|Gestión de Proyectos (PMO)|Taller de Proyecto TICA
Taller de Título I|Gestión Estratégica|Derecho para la Ingeniería
Taller de Título II"""),
    "INGENIERIA CIVIL INFORMATICA": ("1aA7pQ9AGgpLwWKW3awDWJEzFPxkJqVgS", """
Matemáticas|Química|Taller de Ingeniería I|Herramientas Informáticas
Cálculo I: Diferencial e Integral|Álgebra Lineal|Fundamentos de la Programación|Taller de Ingeniería II|Inglés I
Cálculo II: Cálculo en Varias Variables|Física I: Mecánica|Programación Avanzada|Taller de Ingeniería III|Inglés II
Cálculo III: Ecuaciones Diferenciales|Física II: Electromagnetismo y Óptica|Algoritmos y Estructuras de Datos|Taller de Ingeniería IV|Inglés III
Probabilidades y Estadísticas|Física III: Ondas y Física Moderna|Teoría de la Computación|Base de Datos|Inglés IV
Arquitectura de Computadores|Micro y Macroeconomía|Ingeniería de Software|Lenguajes de Programación|Minería de Datos
Sistemas Operativos|Gestión de Proyectos Informativos|Taller de Desarrollo Avanzado de Software|Visualización de Datos
Redes y Sistemas Distribuidos|Procesos de Gestión de Información|Proyecto de Software y Datos|Big Data
Taller de Título I|Gestión Estratégica de la Información
Taller de Título II"""),
    "INGENIERIA COMERCIAL": ("1HPjUYnw2wZVhkawTDiTGzMdZ0gIIvmEH", """
Desarrollo Sostenible|Taller de Emprendimiento e Innovación I|Matemática|Teoría Económica|Herramientas Informáticas I
Taller de Emprendimiento e Innovación II|Administración I|Cálculo|Micro Economía
Dinámicas Empresariales e Impacto Socioambiental|Administración II|Contabilidad I|Macro Economía|Inglés I
Marketing|Gestión de Personas I|Contabilidad II|Estadísticas y Probabilidades|Inglés II
Negocios y Asociatividad|Economías en Contexto de Cambio Climático|Finanzas I|Legislación Empresarial y Laboral|Inferencia Estadística|Inglés III
Economía Digital y Nuevos Negocios|Gestión de Personas II|Finanzas II|Econometría|Inglés IV
Taller de Proyectos Sostenibles|Analítica de Marketing|Gestión Estratégica|Economía Internacional|Economía Política y Social
Formulación y Evaluación de Proyectos|Sistemas de Información y Control de Gestión|Gestión y Políticas Públicas|Políticas Económicas y Desarrollo|Legislación Tributaria y Finanzas del Sector Público
Práctica Profesional I|Taller de Titulación I
Práctica Profesional II|Taller de Titulación II"""),
    "INGENIERIA FORESTAL": ("1OSDu9pZDucGC92swST65jbG1EQS_MZOu", """
Botánica|Geografía y Geomorfología|Álgebra y Trigonometría|Climatología|Taller Silvo-Agropecuario I|Herramientas Informáticas I
Taxonomía Vegetal|Química|Cálculo I|Herramientas Informáticas II|Inglés I
Bioquímica|Edafología y Morfología de Suelos|Física|Cálculo II|Taller Silvo-Agropecuario II|Inglés II
Fisiología Vegetal|Ecología de Ecosistemas|Zoología|Estadística|Uso y Conservación de Suelos|Inglés III
Economía|Sanidad Vegetal|Dendrometría y Dasometría|Percepción Remota y SIG|Ecofisiología|Inglés IV
Comercialización y Adm. de Empresas Silvoagropecuarias|Hidrología y Manejo de Cuencas|Mensura de Bosques|Genética|Ecología y Dinámica de Bosques|Propagación de Plantas y Establecimientos
Conservación Biológica|Prevención y Control de Incendios Forestales|Economía y Naturaleza|Legislación y Política Forestal y Ambiental|Silvicultura|Anatomía y Propiedades de la Madera|Práctica Integrada
Gestión Forestal|Gestión, Conservación de Humedales y Sectores Riparios|Industria de la Madera y Biomateriales I|Desarrollo y Extensión Rural|Ordenación Territorial y Predial|Formulación y Evaluación de Proyectos
Ecología de Restauración de Ecosistemas Terrestres|Ética Profesional|Industria de la Madera y Biomateriales II|Práctica Profesional|Taller de Título I
Técnicas y Prácticas de Restauración de Ecosistemas Terrestres|Evaluación de Impacto Ambiental|Gestión de Áreas Protegidas|Sistemas Agroforestales|Taller de Título II"""),
    "OBSTETRICIA": ("1xoZr4RHUPMdqRcQ90ypnl9REgvvkTmfi", """
Fundamentos Disciplinarios de la Profesión|Biología Celular y Genética|Anatomía|Fundamentos Socioculturales de la Salud|Herramientas Informáticas
Salud de la Mujer y Recién Nacido I|Química y Bioquímica|Fisiología General y de Sistemas|Histología
Salud de la Mujer y Recién Nacido II|Inmunología y Agentes Vivos|Fisiopatología|Psicología General y del Desarrollo|Inglés I
Salud de la Mujer y Recién Nacido III|Educación para la Salud e Interculturalidad|Farmacología|Salud Pública y Epidemiología I|Inglés II
Clínica Salud de la Mujer y Recién Nacido I|Gestión y Liderazgo en Salud I|Salud Pública y Epidemiología II|Inglés III
Salud de la Mujer y Recién Nacido IV|Gestión y Liderazgo en Salud II|Liderazgo en la Gestión del Cuidado I|Investigación en Salud I|Inglés IV
Salud de la Mujer y Recién Nacido V|Gestión y Liderazgo en Salud III|Investigación en Salud II|Bioética Clínica
Clínica Salud de la Mujer y Recién Nacido II: APS|Clínica Salud de la Mujer y Recién Nacido III: Intrahospitalaria|Formulación y Evaluación en Proyectos en Salud
Internado Obstetricia I|Internado Neonatología I|Internado Ginecología I|Internado APS I
Internado Obstetricia II|Internado Neonatología II|Internado Ginecología II|Internado APS II"""),
    "PSICOLOGIA": ("1M_WQzaFbc1JKFH2ML2RcIDilqRh-1cJb", """
Procesos Psicológicos I|Objeto de la Psicología|Bases Biológicas del Ser Humano|Filosofía y Ética|Historia Social y Política Contemporánea|Herramientas Informáticas
Procesos Psicológicos II|Individuo y Sociedad|Neurociencia|Introducción a la Investigación Social|Socioantropología|Epistemología de las Ciencias Sociales
Desarrollo y Aprendizaje I|Grupos e Instituciones|Psicopatología|Producción de Datos|Práctica Territorial y Metodologías Participativas|Inglés I
Desarrollo y Aprendizaje II|Psicodiagnóstico|Psiquiatría|Análisis de Datos|Práctica Territorial y Desarrollo Psicosocial|Inglés II
Salud Mental y Clínica I|Psicología y Educación I|Psicología, Trabajo y Organizaciones|Taller de Memoria I|Práctica Territorial y Políticas Públicas|Inglés III
Salud Mental y Clínica II|Psicología y Educación II|Gestión de RR.HH|Taller de Memoria II|Práctica Territorial y Evaluación de Proyectos|Inglés IV
Enfoques de Género en Ciencias Sociales|Taller de Memoria III|Psicología Ambiental
Psicología Jurídica|Taller de Licenciatura|Desarrollo Sustentable
Práctica Profesional I
Práctica Profesional II"""),
    "TERAPIA OCUPACIONAL": ("1AuIAP1bD52n8dOTfe3LLnZP7pHIc0jfN", """
Fundamentos Disciplinares de Terapia Ocupacional|Biología Celular y Genética|Anatomía|Fundamentos Socioculturales en Salud|Herramientas Informáticas
Ciencias de la Ocupación Humana I|Química y Bioquímica|Fisiología General y de Sistemas|Psicología Social Comunitaria
Ciencias de la Ocupación Humana II|Biomecánica y Movimiento Humano|Neurología y Neuroanatomía Funcional|Psicología General y del Desarrollo|Inglés I
Traumatología|Patología General|Salud Pública y Epidemiología|Salud, Cultura y Ocupación|Inglés II
Estrategias de Intervención en Terapia Ocupacional I|Ayudas Técnicas y Tecnologías de Apoyo I|Ergonomía y Salud Ocupacional|Psicopatología y Salud Mental con Enfoque en APS|Bioestadística|Inglés III
Estrategias de Intervención en Terapia Ocupacional II|Ayudas Técnicas y Tecnologías de Apoyo II|Integrado de Terapia Ocupacional y Razonamiento Clínico|Terapia Ocupacional con Niñez y Adolescencia|Investigación en Salud I|Inglés IV
Formulación y Evaluación de Proyectos|Terapia Ocupacional en Salud Comunitaria y Rural|Terapia Ocupacional con Adultos|Investigación en Salud II
T.O. en Inclusión Socio Laboral y Justicia|Terapia Ocupacional y Educación Inclusiva|Intervenciones en Telemedicina|Terapia Ocupacional con Personas Mayores|Gestión e Innovación en Salud
Práctica Profesional I|Taller de Titulación I
Práctica Profesional II|Taller de Titulación II"""),
    "TRABAJO SOCIAL": ("14Sszn4VDFSLfe4JbLksLfKbQN2AFnlv1", """
Introducción al Trabajo Social|Historia Social y Política Contemporánea|Introducción a la Psicología|Herramientas Informáticas
Trabajo Social Pobreza y Exclusión Social|Introducción a la Investigación Social|Sociología|Psicología Social
Fundamentos Teóricos del Trabajo Social|Metodología de Investigación Cualitativa|Economía Social|Derecho y Trabajo Social|Taller de Práctica I
Fundamentos de la Intervención Social|Análisis de Datos Cualitativos|Territorios I|Políticas Públicas I|Taller de Práctica II
Enfoques de Género y Trabajo Social|Metodología de Investigación Cuantitativa|Territorios II|Políticas Públicas II|Taller de Práctica III|Inglés I
Intervención Social en Familias|Análisis de Datos Cuantitativos|Territorios III|Políticas Públicas III|Inglés II
Diseño de Proyectos Sociales|Práctica Profesional I|Inglés III
Evaluación Social de Proyectos|Práctica Profesional II|Inglés IV
Seminario de Titulación I
Seminario de Titulación II"""),
}


def filas() -> list[list]:
    return [["CHL", "896", programa, "grado", (n + 1) // 2, f"semestre {n}", materia, DRIVE + documento]
            for programa, (documento, malla) in PLANES.items() for n, semestre in enumerate(malla.strip().split("\n"), 1)
            for materia in semestre.split("|")]


def main() -> None:
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        csv.writer(fh, delimiter="\t", lineterminator="\n").writerows([list(COLUMNAS), *filas()])


if __name__ == "__main__":
    main()
