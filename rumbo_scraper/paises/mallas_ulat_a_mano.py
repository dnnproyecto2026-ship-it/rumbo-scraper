"""Bolivia: Universidad Latinoamericana (ULAT, Cochabamba). Each career's "malla curricular" is an image, transcribed by eye.

Left out: the subjects of the mentions (Auditoría's ninth semester is the one of Gestión Tributaria), internships, practices and
the graduation work; a course the grid prints twice goes once, in its first semester. The images also carry leftovers of another
career's grid, not loaded: "Terapia Intensiva I" in Geodesia y Topografía, "Carreteras I" and "Ingeniería Económica" in
Odontología. Misprints are corrected ("Fisolofía", "Obtetricia", "Bussnies"...).

    python -m rumbo_scraper.paises.mallas_ulat_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises import planes

CODIGO = "universidad-latinoamericana"
SITIO = "https://ulat.edu.bo/wp-content/uploads/2023/01/"
MALLAS = {
    ("Medicina", "mallaMedicina.jpeg"): """
1: Anatomía Humana I; Histología I; Embriología y Genética I; Salud Pública I; Idiomas I (Quechua - Castellano); Soporte Básico de Vida
2: Anatomía Humana II; Histología II; Embriología y Genética II; Salud Pública II; Idiomas II (Quechua - Castellano)
3: Fisiología I; Microbiología I; Parasitología I; Bioquímica I; Ética Médica
4: Fisiología II; Microbiología II; Parasitología II; Bioquímica II; Psicología Médica
5: Farmacología y Terapéutica I; Semiológica I; Fisiopatología I; Técnica Quirúrgica I; Patología General; Imagenología
6: Farmacología y Terapéutica II; Semiológica II; Fisiopatología II; Técnica Quirúrgica II; Patología Especial; Nutrición
7: Cirugía I; Medicina Interna I (Inmunología); Epidemiología; Urología; Medicina Interna I (Nefrología); Traumatología y Ortopedia
8: Cirugía II; Medicina Interna II (Cardiología); Medicina Interna II (Neumología); Medicina Interna II (Reumatología); Psiquiatría; Medicina Legal
9: Pediatría I; Ginecología; Medicina Interna III (Gastroenterología); Neurología y Neurocirugía; Medicina Interna III (Endocrinología); Medicina Interna III (Hematología)
10: Pediatría II; Obstetricia; Medicina Interna IV (Dermatología); Medicina Interna IV (Infectología); Otorrinolaringología; Oftalmología; Administración Hospitalaria
""",
    ("Auditoría", "mallaAuditoria.jpeg"): """
1: Contabilidad Básica; Administración General; Economía General; Álgebra; Comunicación Escrita; Derecho Comercial
2: Contabilidad Intermedia; Sistemas Administrativos; Microeconomía; Cálculo; Matemática Financiera; Derecho del Trabajo
3: Contabilidad Bancaria; Contabilidad de Sociedades; Macroeconomía; Estadística I; Administración de Personal; Derecho Tributario
4: Contabilidad de Costos I; Contabilidad de Servicios; Informática I; Estadística II; Matemática Actuarial; Organización y Métodos
5: Contabilidad de Costos II; Contabilidad Petrolera y Minera; Informática II; Contabilidad Agropecuaria; Contabilidad Fiscal
6: Taller de Costos; Gabinete de Contabilidad; Análisis e Interpretación de Estados Financieros; Economía Fiscal; Comercio Internacional; Metodología de la Investigación
7: Auditoría I; Auditoría Tributaria I; Administración Financiera; Presupuestos Fiscales; Preparación y Evaluación de Proyectos; Presupuestos Empresariales
8: Auditoría II; Auditoría Tributaria II; Seminario Superior; Auditoría Operativa; Auditoría Forense
""",
    ("Derecho", "IMG-20230126-WA0008.jpg"): """
1: Introducción al Derecho; Psicología Jurídica; Derecho Romano; Sociología General; Economía Política; Comunicación Escrita y Oratoria Forense
2: Derecho Civil I (Personas); Criminología; Teorías del Estado; Sociología Jurídica; Derecho Procesal y Organización Judicial
3: Derecho Civil II (Reales); Derecho Penal I (Parte General); Derecho Constitucional I; Ciencia Política; Derecho Administrativo
4: Derecho Civil III (Contratos); Derecho Penal II (Parte General); Derecho Constitucional II; Derecho Financiero y Tributario; Medicina Legal
5: Derecho Civil IV (Obligaciones); Derecho Penal III (Parte Especial); Derecho del Trabajo; Derecho Comercial I; Derecho Minero y Petrolero; Derecho Humano
6: Derecho Civil V (Sucesiones); Derecho Penal IV (Parte Especial); Seguridad Social; Derecho Comercial II; Derecho Notarial y Registro Civil; Filosofía Jurídica
7: Derecho Procesal Civil I y Práctica Forense Civil I; Derecho Procesal Penal I y Práctica Forense Penal I; Derecho Internacional Público; Arbitraje y Conciliación; Derecho Aduanero; Derecho de Familia y del Menor I
8: Derecho Procesal Civil II y Práctica Forense Civil II; Derecho Procesal Penal II y Práctica Forense Penal II; Derecho Internacional Privado; Derecho Agrario; Derecho de Familia y del Menor II
9: Procedimientos Especiales; Derecho de Integración; Derecho Municipal; Derecho Ambiental y sus Procedimientos; Metodología en la Investigación
""",
    ("Ciencias de la Educación", "mallaCienciasDeLaEducacion.jpeg"): """
1: Pedagogía General I; Fundamentos Biológicos de la Educación; Fundamentos Psicológicos de la Educación; Sociología General; Fundamentos de la Filosofía; Lenguaje
2: Pedagogía General II; Psicología Evolutiva I; Estadística Educativa I; Sociología de la Educación; Filosofía de la Educación I; Quechua I
3: Pedagogía Comparada; Psicología Evolutiva II; Estadística Educativa II; Quechua II
4: Políticas Educativas; Psicología de la Educación I; Gestión y Administración Educativa I; Historia General de la Educación; Investigación Educativa I
5: Investigación Educativa II; Psicología de la Educación II; Gestión y Administración Educativa II; Realidad Boliviana; Historia de la Educación Boliviana; Antropología
6: Investigación Educativa III; Didáctica General; Legislación Educativa; Epistemología; Proyectos Sociales y Educativos
7: Diseño Curricular; Psicopedagogía y Educación Especial; Educación Alternativa; Orientación Educativa; Evaluación Institucional y Educativa
8: Taller de Diseño y Evaluación Curricular; Taller de Psicopedagogía y Educación Especial; Taller de Educación Alternativa; Taller de Orientación Educativa; Programas Educativos Computarizados
9: Metodologías de la Investigación
""",
    ("Enfermería", "mallaEnfermeria.jpeg"): """
1: Anatomía y Fisiología I; Fundamentos de Enfermería I; Bioquímica; Salud Comunitaria I; Soporte Básico de Vida; Idiomas I
2: Anatomía y Fisiología II; Fundamentos de Enfermería II; Nutrición y Dietología; Salud Comunitaria II; Psicología General; Idiomas II
3: Semiología; Técnica Quirúrgica; Médico Quirúrgico I; Salud Comunitaria III; Farmacología I
4: Parasitología; Microbiología; Médico Quirúrgico II; Salud Comunitaria IV; Farmacología II
5: Bioestadística y Demografía; Gineco Obstetricia I; Pediatría I; Salud Comunitaria V; Psicología Clínica
6: Epidemiología; Gineco Obstetricia II; Pediatría II; Salud Comunitaria VI; Enfermería Geriátrica
7: Terapia Intensiva I; Urgencias Médicas I; Ética y Legislación; Salud Comunitaria VII; Psiquiatría
8: Terapia Intensiva II; Urgencias Médicas II; Pruebas Diagnósticas; Administración Hospitalaria; Metodología de la Investigación
""",
    ("Ingeniería Civil", "mallaIngenieriaCivil.jpeg"): """
1: Química General; Física I; Álgebra I; Cálculo I; Geometría Analítica Plana y del Espacio
2: Dibujo Técnico Computarizado; Física II; Álgebra II; Cálculo II; Geometría Descriptiva
3: Computación para Ingeniería; Electrotecnia; Análisis Vectorial y Tensorial; Cálculo III; Geología General
4: Estructuras Isostáticas; Materiales de Construcción; Métodos Geodésicos; Economía Política; Análisis Numérico; Idiomas
5: Probabilidad y Estadística; Hidráulica I; Geodesia y Fotogrametría; Geografía y Defensa de los Recursos Naturales; Resistencia de Materiales I; Sistemas de Ingeniería
6: Hidrología; Hidráulica II; Geomática; Transportes y Comunicaciones; Resistencia de Materiales II; Mecánica de Suelos I
7: Ingeniería Sanitaria I; Estructuras Hiperestáticas; Estructuras de Madera; Hormigón Armado I; Ingeniería Económica; Mecánica de Suelos II
8: Ingeniería Sanitaria II; Estructuras Metálicas; Maquinaria y Equipo de Construcción; Hormigón Armado II; Carreteras I; Mecánica de Suelos Aplicada
9: Obras Hidráulicas I; Construcción de Edificios; Ingeniería Ambiental; Dirección de Obras y Valuaciones; Fundaciones I; Mecánica del Medio Continuo
10: Metodología de la Investigación
""",
    ("Geodesia y Topografía", "mallaIngenieriaGeodesiaTopografia.jpeg"): """
1: Dibujo Técnico; Física I; Álgebra I; Cálculo I; Geometría Analítica Plana y del Espacio; Trigonometría Plana
2: Geología General; Física II; Trigonometría Esférica; Cálculo II; Dibujo Topográfico; Cartografía
3: Geometría Descriptiva; Estadística; Topografía I; Topografía de Campo I; Tecnología Instrumental; Dibujo Computarizado
4: Topografía II; Topografía de Campo II; Mecánica de Suelos; Teoría de Errores; Hidrometría e Hidráulica; Ingeniería Legal
5: Probabilidad y Estadística; Hidráulica I; Geodesia y Fotogrametría; Geografía y Defensa de los Recursos Naturales; Resistencia de Materiales
6: Topografía Aplicada; Planificación y Costos Topográficos; Geodesia Geométrica I; Catastro y Avalúo; Percepción Remota; Mensuras Subterráneas
7: Ingeniería Sanitaria I; Estructuras Hiperestáticas; Estructuras de Madera; Tecnología del Hormigón
8: Geodesia Vertical; Geodesia Física; Geodesia Astronómica; Rectificación y Restitución Fotogramétrica; Geografía y Recursos Naturales
9: Sistemas de Información Geográfica; Saneamiento Ambiental; Geodesia Satelital; Administración y Organización de Empresas
10: Metodología de la Investigación
""",
    ("Ingeniería de Sistemas", "mallaIngenieriaSistemas.jpeg"): """
1: Cálculo I; Introducción a la Programación; Álgebra I; Inglés I; Teoría de la Informática
2: Cálculo II; POO y Estructura de Datos; Álgebra II; Inglés II; Física II
3: Matemáticas Diferenciales; Taller de Programación; Electrónica Digital; Estadística I; Contabilidad Básica
4: Sistemas de Información; Bases de Datos I; Arquitectura de Computadoras; Estadística II; Costo para toma de Decisiones
5: Sistemas de Información II; Bases de Datos II; Sistemas Operativos; Programación en Internet I; Ingeniería Económica
6: Investigación Operativa I; Taller de Base de Datos; Programación en Internet II; Mercadotecnia
7: Investigación Operativa II; Ingeniería de Software; Taller de Programación en Internet; Preparación y Evaluación de Proyectos
8: Simulación y Modelaje; Taller de Ingeniería de Software; Telecomunicaciones I; E-Business (Comercio Electrónico); Inteligencia Artificial
9: Metodología de la Investigación; Evaluación y Auditoría de Sistemas; Telecomunicaciones II; Desarrollo de E-Learning (Enseñanza a Distancia); Sistemas Expertos
""",
    ("Odontología", "mallaOdontologia.jpeg"): """
1: Anatomía Humana I; Embriología y Genética I; Histología I; Anatomía Dentaria I; Salud Pública
2: Anatomía Humana II; Embriología y Genética II; Histología II; Anatomía Dentaria II; Bioquímica
3: Fisiología General; Patología I; Semiología General I; Microbiología; Materiales Dentales I; Técnicas de Laboratorio I
4: Fisiología Estomatológica y de la Oclusión; Patología II; Semiología General II; Materiales Dentales II; Técnicas de Laboratorio II
5: Cirugía I; Farmacología y Terapéutica; Operatoria I; Patología Estomatológica; Semiología Estomatológica; Radiología e Imagenología
6: Cirugía II; Periodoncia I; Operatoria II; Endodoncia I; Prostodoncia Fija I; Prostodoncia Removible I; Radiología e Imagenología Clínica
7: Cirugía III; Periodoncia II; Odontopediatría I; Ortodoncia I; Prostodoncia Fija II; Metodología de la Investigación; Endodoncia II; Prostodoncia Removible II
8: Cirugía IV; Periodoncia III; Odontopediatría II; Ortodoncia II
9: Deontología Odontología; Medicina Interna en Odontología; Odontología Legal y Forense; Psicología
10: Clínica del Niño; Clínica del Adulto
""",
}


def filas() -> list[list]:
    salida = []
    for (programa, imagen), malla in MALLAS.items():
        for linea in malla.strip().splitlines():
            semestre, cursos = linea.split(": ", 1)
            s = int(semestre)
            salida += [["BOL", CODIGO, programa, "grado", (s + 1) // 2, f"semestre {s}", c, SITIO + imagen] for c in cursos.split("; ")]
    return salida


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as archivo:
        w = csv.writer(archivo, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        w.writerows(filas())


if __name__ == "__main__":
    main(sys.argv[1])
