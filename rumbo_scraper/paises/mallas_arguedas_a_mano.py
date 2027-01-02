"""Mallas de la Universidad Nacional José María Arguedas (Perú), transcritas de la imagen.

Son grillas de cajas sueltas enlazadas en su portal de transparencia. Quedan
afuera electivos, prácticas preprofesionales y tesis. De Agroindustrial vale la
primera página (malla 2021); la segunda es el plan anterior.

    python -m rumbo_scraper.paises.mallas_arguedas_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from . import planes

CODIGO = "89"
MALLAS = {
    "Educación Primaria Intercultural": ("http://unajma.edu.pe/wp-content/uploads/2025/07/malla-curricular-epepi.pdf", """
Historia del Perú contemporáneo; Ciudadanía intercultural y ética; Filosofía de la Educación; Técnicas para el Aprendizaje Universitario; Redacción y Argumentación 1; Matemática 1
Realidad regional y nacional; Problemas Ambientales Globales; Pensamiento Arguediano; Cultura y lengua Andina; Redacción y Argumentación 2; Matemática 2
Historia de la Educación Peruana; Psicología y desarrollo humano; Educación Intercultural 1; Quechua y Cultura Andina 1; Fundamentos curriculares; Procesos sociales andinos y amazónicos; Taller de competencias digitales
Pedagogía 1; Psicología Educativa; Didáctica de arte y Cultura; Quechua y Cultura Andina 2; Planificación curricular; Educación Intercultural 2
Pedagogía 2; Antropología de la Educación; Didáctica de la Comunicación 1; Quechua y Cultura Andina 3; Evaluación de los aprendizajes; Didáctica de Personal Social
Neurociencia y educación; Didáctica de Educación para la salud; Didáctica de la Comunicación 2; Quechua y Cultura Andina 4; Didáctica Ciencia y tecnología; Metodología de la investigación científica
Gestión y políticas Educativas; Estadística; Didáctica de la matemática 1; Quechua y Cultura Andina 5
Gestión y liderazgo pedagógico; Didáctica de la matemática 2
Tutoría y Mediación Intercultural; Deontología docente"""),
    "Ingeniería Agroindustrial": ("https://epia.unajma.edu.pe/archivos/malla-curricular/malla-curricular-epia.pdf", """
Matemática Básica; Redacción y Composición; Introducción a la Ingeniería Agroindustrial; Técnicas del Aprendizaje Universitario; Pensamiento Arguediano; Filosofía y Ética; Realidad Regional y Nacional
Cálculo I; Física; Problemas Ambientales Globales; Química General; Economía; Biología General
Cálculo II; Propiedades Físicas de los Alimentos; Mecánica Agroindustrial; Bioquímica Agroindustrial; Química Orgánica; Materias Primas Agroindustriales
Métodos numéricos para Ingeniería Agroindustrial; Termodinámica; Circuitos y Máquinas Eléctricas; Microbiología; Química Analítica Instrumental; Estadística para Ingenieros
Balance de Materia y Energía; Análisis de Productos Agroindustriales; Mecanización Agroindustrial; Microbiología Agroindustrial; Fisiología de Post Cosecha
Ingeniería de Operaciones Agroindustriales I; Procesos Agroindustriales I; Sistemas de Información Gerencial; Alimentación y Nutrición; Métodos Estadísticos para la Investigación Agroindustrial
Ingeniería de Operaciones Agroindustriales II; Procesos Agroindustriales II; Organización y Administración Agroindustrial; Metodología de la Investigación Científica
Ingeniería de Operaciones Agroindustriales III; Procesos Agroindustriales III; Agronegocios y Comercio Internacional; Control y Automatización de Procesos Agroindustriales; Dibujo en Ingeniería Agroindustrial
Diseño de Plantas Agroindustriales; Control de Calidad de Productos Agroindustriales; Biotecnología Agroindustrial; Proyección a la comunidad
Proyectos Agroindustriales; Planeamiento y Control de la Producción Agroindustrial; Envases y Embalajes para la Agroindustria"""),
    "Administración de Empresas": ("https://epae.unajma.edu.pe/wp-content/uploads/2025/06/17.-Resolucion-N%C2%B0-071-Aprobacion-de-diseno-curricular-de-EPAE-vigencia-a-partir-del-ano-lectivo-2022-1-57.pdf", """
Redacción universitaria y oratoria; Matemática I; Pensamiento arguediano I; Técnicas de aprendizaje universitario; Fundamentos de las ciencias empresariales; Realidad de la economía regional y nacional; Ética y moral
Redacción y documentación empresarial; Matemática II; Liderazgo y comunicación efectiva; Problemas ambientales globales; Procesos administrativos empresariales; Economía general; Sociología
English for management; Matemática financiera; Estadística empresarial; Contabilidad general; Taller de innovación y creatividad; Economía aplicada a la gestión; Comportamiento organizacional
Epistemología de la ciencia de la administración; Diseño organizacional; Fundamentos de marketing; Contabilidad empresarial; Formulación de planes de negocio; Derecho empresarial y comercial; Introducción a la administración pública
Gestión logística; Administración del talento humano; Investigación de mercados; Costos y presupuestos; Taller de formalización de MYPES; Derecho laboral; Sistema de planeamiento, presupuesto y presupuesto por resultados del sector público
Investigación operativa; Planeación estratégica; Marketing de servicios; Análisis e interpretación de estados financieros; Taller de administración moderna; Comportamiento del consumidor; Modernización de la gestión pública, sistema administrativo de gestión de recursos humanos y reforma del servicio civil
Administración de operaciones; Gestión de empresas turísticas; Gestión del comercio internacional; Finanzas operativas; Gestión del conocimiento; Sistemas administrativos: abastecimiento, contabilidad, endeudamiento y tesorería
Gestión de riesgos empresariales; Módulo de proyecto de investigación científica; Metodología para la toma de decisiones; Finanzas estructurales; Seguridad y salud laboral; Taller de sistemas administrativos de gestión pública
Módulo de investigación empresarial; Taller de estadística para la investigación; Sistemas de gestión de la calidad; Gobernabilidad
Módulo de informe de investigación; Auditoría administrativa y de procesos; Deontología de la administración; Gerencia estratégica"""),
    "Ingeniería Civil": ("http://unajma.edu.pe/wp-content/uploads/2025/07/malla-curricular-epic.pdf", """
Matemática I; Lenguaje y Comunicación; Historia del Perú Contemporáneo; Ciudadanía Intercultural y Ética; Informática y Tecnologías Educativas; Pensamiento Arguediano; Taller de Relaciones Humanas
Cálculo Diferencial e Integral; Química; Ecología; Globalización y Economía; Ciencia y Filosofía; Redacción Académica; Introducción a la Ingeniería Civil
Física; Cálculo Multivariable y Modelado; Estática; Topografía I; Tecnología de Materiales; Geología General; Dibujo en Ingeniería
Ecuaciones Diferenciales; Dinámica; Estadística y Probabilidades; Topografía II; Tecnología del Concreto; Modelado en Ingeniería
Métodos Numéricos; Resistencia de Materiales I; Mecánica de Suelos I; Mecánica de Fluidos I; Tecnología de la Construcción I
Mecánica de Suelos II; Resistencia de Materiales II; Mecánica de Fluidos II; Tecnología de la Construcción II; Análisis Estructural I; Ingeniería de Caminos I
Análisis Estructural II; Ingeniería de Caminos II; Concreto Armado I; Hidráulica General; Instalaciones en Edificaciones; Construcción en BIM
Concreto Armado II; Ingeniería de Cimentaciones; Albañilería Estructural; Costos y Presupuestos; Hidrología General
Estructuras Metálicas y Compuestas; Ingeniería Sismo Resistente y Prevención de Desastres; Ciencia de Datos Aplicada a la Ingeniería Civil; Planificación y Control de la Construcción; Gestión de Proyectos en Ingeniería
Puentes y Obras de Arte; Pavimentos; Trabajo Aplicado de Carretera; Abastecimiento de Agua y Alcantarillado"""),
}


def filas() -> list[list]:
    return [["PER", CODIGO, programa, "grado", (ciclo + 1) // 2, f"ciclo {ciclo}", nombre.strip(), url]
            for programa, (url, texto) in MALLAS.items() for ciclo, linea in enumerate(texto.strip().split("\n"), 1) for nombre in linea.split(";")]


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        w.writerows(filas())


if __name__ == "__main__":
    main(sys.argv[1])
