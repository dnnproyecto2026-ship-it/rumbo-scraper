"""Plans of the Universidad Peruana de Las Américas, copied by eye from the grid drawn in each career's brochure (ulasamericas.edu.pe).

One line per cycle, in the order of the grid. Electives and pre-professional practices are left out.

    python -m rumbo_scraper.paises.mallas_las_americas CODIGO SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import materias

URL = "https://www.ulasamericas.edu.pe/wp-content/uploads/2026/10/{}.pdf"
VIDA = "Vida universitaria y herramientas digitales para el aprendizaje|Habilidades comunicativas I|Desarrollo del pensamiento lógico|Realidad nacional y globalización"
METODOS = "Métodos de investigación científica|Habilidades comunicativas II|Estadística general|Interculturalidad, diversidad y desarrollo sostenible"
CARRERAS = {
    "Administracion-de-Empresas": f"""
Introducción a la administración de empresas|{VIDA}|Economía general|Inglés I
Teoría de la administración|{METODOS}|Gestión contable general|Inglés II
Planificación operacional|Diseño organizacional|Introducción al marketing|Estadística aplicada a los negocios|Matemática financiera|Microeconomía|Inglés III
Gestión logística|Gestión del talento humano I|Comportamiento del consumidor|Gestión de costos y presupuestos|Derecho empresarial|Macroeconomía y política económica|Inglés IV
Administración de la cadena de suministros|Gestión del talento humano II|Investigación de mercados|Finanzas empresariales I|Derecho del trabajo|Derecho comercial y tributario
Gestión de la producción|Ética profesional: administración de empresas|Investigación operativa|Finanzas empresariales II|Responsabilidad empresarial
Gestión comercial y de ventas|Planeamiento estratégico|Marketing estratégico|Análisis de estados financieros|Gestión de procesos y tecnología
Gestión de la calidad|Proyectos de inversión|Sistemas de información gerencial|Finanzas internacionales
Gestión estratégica|Taller de creatividad e innovación|Taller de investigación: administración de empresas|Gestión de proyectos
Gerencia y liderazgo|Taller de emprendimiento|Trabajo de investigación|Auditoría administrativa
""",
    "Comunicacion-y-Marketing-Digital": f"""
Introducción a las ciencias de la comunicación|{VIDA}|Análisis del sistema económico|Inglés I
Teoría y fundamentos de la comunicación|{METODOS}|Fundamentos de gestión de empresas|Inglés II
Fundamentos de marketing|Psicología de la comunicación|Semiótica|Introducción al arte|Ética profesional: ciencias de la comunicación|Contabilidad general|Inglés III
Medios digitales y nuevas tendencias|Edición digital y sonorización|Técnicas de narrativa|Periodismo y medios de comunicación|Legislación en comunicaciones|Responsabilidad social empresarial|Inglés IV
Estudios de mercado I|Diseño publicitario I|Taller de comunicación audiovisual I|Investigación periodística|Redacción en prensa escrita I|Comunicación para el desarrollo
Estudios de mercado II|Diseño publicitario II|Taller de comunicación audiovisual II|Taller de fotografía|Redacción en prensa escrita II|Taller de streaming
Estrategias de marketing|Gestión de campañas publicitarias I|Taller de radio|Taller de fotografía publicitaria|Taller de cortometrajes
Periodismo especializado|Gestión de campañas publicitarias II|Taller de televisión|Community manager
Estrategias para la optimización de la comunicación|Taller de creatividad e innovación|Taller de investigación: comunicación y marketing digital|Comunicación interna
Dirección de medios de comunicación|Taller de emprendimiento|Trabajo de investigación|Imagen corporativa y relaciones públicas
""",
    "Contabilidad-y-Finanzas": f"""
Introducción a la contabilidad y finanzas|{VIDA}|Economía general|Inglés I
Fundamentos de gestión empresarial|{METODOS}|Gestión contable general|Inglés II
Gestión contable intermedia|Contabilidad de sociedades I|Sistema de información contable I|Estadística aplicada a los negocios|Matemática financiera|Microeconomía|Inglés III
Gestión contable avanzada|Contabilidad de sociedades II|Sistema de información contable II|Gestión de costos y presupuestos|Derecho empresarial|Macroeconomía y política económica|Inglés IV
Gestión organizacional|Normas internacionales de información financiera I|Contabilidad avanzada de costos|Finanzas empresariales I|Derecho del trabajo|Derecho comercial y tributario
Normas del derecho tributario|Normas internacionales de información financiera II|Ética profesional: contabilidad y finanzas|Finanzas empresariales II|Responsabilidad empresarial
Auditoría financiera I|Tributación I|Contabilidad gerencial|Análisis de estados financieros|Contabilidad de instituciones financieras
Auditoría financiera II|Tributación II|Sistemas de información gerencial|Finanzas internacionales
Auditoría de gestión|Taller de creatividad e innovación|Taller de investigación: contabilidad y finanzas|Contabilidad sectorial
Peritaje contable|Taller de emprendimiento|Trabajo de investigación|Contabilidad pública
""",
    "Derecho": f"""
Introducción al derecho|{VIDA}|Análisis del sistema económico|Inglés I
Filosofía e historia del derecho|{METODOS}|Fundamentos de gestión de empresas|Inglés II
Derecho de las personas|Ciencias políticas|Derecho penal general|Derecho constitucional|Análisis de las finanzas empresariales|Contabilidad general|Inglés III
Derecho de familia y sucesiones|Derecho administrativo I|Derecho penal especial|Derecho procesal constitucional|Derecho corporativo|Responsabilidad social empresarial|Inglés IV
Derechos reales y garantías|Derecho administrativo II|Derecho penal económico|Derecho procesal civil I|Derecho laboral|Ética profesional: derecho
Acto jurídico|Derecho tributario I|Derecho procesal penal|Derecho procesal civil II|Derecho procesal laboral|Derecho de la competencia y tutela del consumidor
Derecho de las obligaciones|Derecho tributario II|Litigación oral|Derecho internacional público|Derecho comercial general|Derecho notarial y registral
Teoría general de los contratos|Derecho regulatorio|Régimen MYPE|Derecho internacional privado|Derecho de sociedades
Contratos especiales|Taller de creatividad e innovación|Derecho concursal|Taller de investigación: derecho|Títulos y valores
Responsabilidad civil|Taller de emprendimiento|Arbitraje y resolución de conflictos|Trabajo de investigación|Fusiones y adquisiciones
""",
    "Ingenieria-Industrial": f"""
Introducción a la ingeniería industrial|{VIDA}|Fundamentos de gestión empresarial para ingenierías|Inglés I
Dibujo técnico para ingeniería|{METODOS}|Economía|Inglés II
Introducción a la gestión de procesos|Algoritmos|Estadística inferencial|Física I|Matemáticas para ingeniería|Contabilidad empresarial|Inglés III
Ingeniería de métodos: estudio del trabajo|Programación orientada a objetos|Química aplicada a la ingeniería|Física II|Cálculo I|Gestión de costos y presupuestos para ingenierías|Inglés IV
Planeamiento y control de operaciones|Gestión del talento humano|Ingeniería eléctrica|Estática y resistencia de materiales|Cálculo II|Investigación operativa I|Inglés técnico para ingeniería
Operaciones y procesos unitarios|Innovación y diseño de productos|Máquinas e instrumentos|Ética profesional: ingeniería industrial|Finanzas empresariales|Investigación operativa II
Logística integral|Gestión del mantenimiento|Automatización e innovación industrial|Seguridad y salud ocupacional|Diseño y evaluación de proyectos
Gestión de la cadena de suministros|Estrategias para la optimización de procesos|Seminario de oportunidades de industrialización e innovación en el Perú|Dirección de proyectos
Gestión avanzada de manufacturas|Taller de creatividad e innovación|Taller de investigación: ingeniería industrial|Gestión de la calidad y modelos de excelencia
Gerencia estratégica industrial|Taller de emprendimiento|Trabajo de investigación|Medio ambiente y responsabilidad social
""",
    "Ingenieria-de-Software-y-Sistemas": f"""
Introducción a la ingeniería de software y sistemas|{VIDA}|Fundamentos de gestión empresarial para ingenierías|Inglés I
Teoría general de sistemas|{METODOS}|Economía|Inglés II
Tecnologías de la comunicación|Algoritmos|Estadística inferencial|Matemática discreta|Matemáticas para ingeniería|Contabilidad empresarial|Inglés III
Ingeniería de procesos|Programación orientada a objetos|Bases de datos I|Arquitectura del computador|Cálculo I|Gestión de costos y presupuestos para ingenierías|Inglés IV
Análisis de requerimientos|Taller de programación I|Bases de datos II|Sistemas operativos|Cálculo II|Investigación operativa I|Inglés técnico para ingeniería
Arquitectura de software|Taller de programación II|Ética profesional: ingeniería de software y sistemas|Desarrollo de aplicaciones multicapa|Desarrollo de aplicaciones web|Investigación operativa II
Desarrollo de software I|Desarrollo de aplicaciones 3D|Seguridad informática|Diseño orientado a objetos I|Diseño y evaluación de proyectos
Desarrollo de software II|Diseño, interfaz de usuario y accesibilidad universal|Dirección de proyectos|Diseño orientado a objetos II
Optimización de software y procesos|Taller de creatividad e innovación|Taller de investigación: ingeniería de software y sistemas|Ingeniería de redes y comunicaciones
Auditoría y control de sistemas|Taller de emprendimiento|Trabajo de investigación|Gestión de servicios TI
""",
    "Psicologia": f"""
Psicología general|{VIDA}|Análisis del sistema económico|Inglés I
Psicobiología|{METODOS}|Fundamentos de gestión de empresas|Inglés II
Psicología del desarrollo|Neuropsicología|Procesos cognitivos I|Estadística aplicada a la psicología|Comportamiento humano en las organizaciones|Contabilidad general|Inglés III
Psicopatología|Teorías psicológicas contemporáneas|Procesos cognitivos II|Diseño de instrumentos psicométricos|Modelos de gestión organizacional|Responsabilidad social empresarial|Inglés IV
Psicofarmacología|Psicología de la sexualidad humana|Psicología de la personalidad|Técnicas de entrevista y observación psicológica|Dinámica de grupos|Gestión del talento humano: psicología
Diagnóstico psicológico|Ética profesional: psicología|Psicología del aprendizaje|Pruebas proyectivas|Evaluación y gestión del reclutamiento|Gestión y análisis de puestos
Psicología clínica I|Psicología comunitaria|Psicología educativa|Comunicación y persuasión|Cultura y clima organizacional y atención a la diversidad
Psicología clínica II|Prevención, promoción e intervención en salud mental|Evaluación psicopedagógica|Técnicas de reclutamiento y selección
Técnicas psicoterapéuticas I|Taller de creatividad e innovación|Taller de investigación: psicología|Evaluación y gestión del rendimiento
Técnicas psicoterapéuticas II|Taller de emprendimiento|Trabajo de investigación|Estrategias de gestión del potencial humano
""",
}


def filas(texto: str) -> list[tuple[int, str]]:
    return materias([(ciclo, n) for ciclo, renglon in enumerate(texto.strip().split("\n"), 1) for n in renglon.split("|")])


def main(codigo: str, destino: str, programas: dict[str, str]) -> None:
    """`programas`: the registry's name of each brochure's career."""
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for archivo, texto in CARRERAS.items():
            quedan = filas(texto)
            w.writerows(["PER", codigo, programas[archivo], "grado", (c + 1) // 2, f"ciclo {c}", n, URL.format(archivo)] for c, n in quedan)
            print(f"{programas[archivo]}: {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], dict(a.split("=", 1) for a in sys.argv[3:]))
