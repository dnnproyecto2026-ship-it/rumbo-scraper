"""Paraguay: Instituto Superior de Bellas Artes (ISBA), five careers read by eye from the leaflet each career page links in Google
Drive (download of these five files authorized by the user on 2026-12-30).

Left out: electives' slots and the graduation work. The CONES registry has some careers twice ("Danza" and "Licenciatura en Danza"):
the leaflet's name decides which one gets the plan.

    python -m rumbo_scraper.paises.mallas_isba_a_mano SALIDA.tsv
"""
from __future__ import annotations

import csv
import sys

from rumbo_scraper.paises import planes

DRIVE = "https://drive.google.com/uc?export=download&id="

# programme: (file id, one line per semester)
MALLAS = {
    "Licenciatura en Arte Dramático": ("1BQisC2m6yZD15LdQQNCi3uTBb6SDMlee", """
Comunicación Oral y Escrita; Historia del Arte I; Antropología y Sociología del Arte; Actuación I; Expresión Vocal I; Expresión Corporal I; Teoría Teatral
Lengua y Cultura Guaraní; Historia del Arte II; Actuación II; Expresión Vocal II; Expresión Corporal II; Análisis de Textos Dramáticos; Psicología de la Personalidad
Filosofía General; Lengua Extranjera; Actuación III; Expresión Vocal III; Expresión Corporal III; Historia del Teatro I; Teatro de Títeres
Semiótica; Actuación IV; Expresión Vocal IV; Expresión Corporal IV; Historia del Teatro II; Teatro de Objetos; Pantomima y Máscaras
Estética; Actuación V; Expresión Vocal V; Expresión Corporal V; Maquillaje y Vestuario; Lenguaje Musical
Metodología de la Investigación; Medios Digitales; Actuación VI; Dirección Teatral; Gestión de Proyectos I; Producción y Montaje Teatral
Teatro de Vanguardia; Dramaturgia; Actuación ante Cámara I; Estadística; Gestión de Proyectos II
Teatro Contemporáneo; Actuación ante Cámara II; Semiología Teatral; Animación Teatral; Ética Profesional; Escenotecnia"""),
    "Licenciatura en Artes Visuales": ("1-8aoDXc8C7yD36lPO3VcMD4H-P8LRmU1", """
Laboratorio de Dibujo I; Laboratorio y Teoría del Color; Laboratorio de Grabado I; Laboratorio de Escultura I; Comunicación Oral y Escrita; Historia del Arte I; Antropología y Sociología del Arte
Laboratorio de Dibujo II; Laboratorio de Pintura II; Laboratorio de Grabado II; Laboratorio de Escultura II; Lengua y Cultura Guaraní; Historia del Arte II; Filosofía General
Laboratorio de Dibujo III; Laboratorio de Pintura III; Laboratorio de Grabado III; Laboratorio de Escultura III; Historia de las Artes Visuales I; Lengua Extranjera; Semiótica
Proyecto Profesional A1; Proyecto Profesional B1; Historia de las Artes Visuales II; Dibujo Técnico; Política y Gestión Cultural; Arte Digital; Estética
Proyecto Profesional A2; Proyecto Profesional B2; Historia de la Cultura Paraguaya; Fotografía; Ética Profesional; Cultura Visual
Proyecto Profesional A3; Proyecto Profesional B3; Restauración I; Teoría del Arte; Marketing; Metodología de la Investigación
Arte Contemporáneo I; Restauración II; Museología de los Bienes Culturales; Estadística; Medios Digitales
Arte Contemporáneo II; Audiovisual; Psicología del Arte; Videoarte; Crítica del Arte y Curaduría"""),
    "Licenciatura en Danza": ("1AenLbYhf0-Vvgtd-AZYrV6j_aCefnT_8", """
Técnica de Danza Clásica I; Técnica de Danza Contemporánea I; Danza Paraguaya I; Improvisación; Introducción a la Música; Comunicación Oral y Escrita; Historia del Arte I; Antropología y Sociología del Arte
Técnica de Danza Clásica II; Técnica de Danza Contemporánea II; Danza Paraguaya II; Prácticas Somáticas I; Anatomía Aplicada a la Danza I; Música Aplicada a la Danza; Lengua y Cultura Guaraní; Historia del Arte II
Técnica de Danza Clásica III; Técnica de Danza Contemporánea III; Danza Paraguaya III; Anatomía Aplicada a la Danza II; Historia de la Danza; Prácticas Somáticas II; Filosofía General; Lengua Extranjera
Técnica de Danza Clásica IV; Técnica de Danza Contemporánea IV; Danza Paraguaya IV; Biomecánica Aplicada a la Danza; Estrategias Creativas para Formadores; Psicología del Desarrollo I; Lengua Extranjera II; Semiótica
Técnica de Danza Clásica V; Técnica de Danza Contemporánea V; Composición Coreográfica; Gestión de Proyectos I; Psicología del Desarrollo II; Semiótica del Movimiento; Estética
Técnica de Danza Clásica VI; Técnica de Danza Contemporánea VI; Laboratorio de Práctica para Formadores en Danza I; Gestión de Proyectos II; Metodología de la Investigación
Laboratorio de Práctica para Formadores en Danza II; Análisis del Repertorio Coreográfico I; Ética Profesional
Laboratorio de Práctica para Formadores en Danza III; Análisis del Repertorio Coreográfico II; Técnicas de Expresión Escénica; Medios Digitales"""),
    "Licenciatura en Diseño Gráfico": ("1yyY0twvc9oQjq7CY5xERY55MCZcpiLf8", """
Comunicación Oral y Escrita; Historia del Arte I; Antropología y Sociología del Arte; Taller de Diseño I; Representación Visual I; Gráfica Computarizada I; Dibujo Técnico
Lengua y Cultura Guaraní; Historia del Arte II; Filosofía General; Taller de Diseño II; Representación Visual II; Gráfica Computarizada II; Teoría del Color
Lengua Extranjera; Estética; Taller de Diseño III; Representación Visual III; Gráfica Computarizada III; Tipografía I; Historia del Diseño Gráfico I; Fotografía I; Semiótica Visual
Taller de Diseño Editorial; Ilustración I; Gráfica Computarizada IV; Tipografía II; Historia del Diseño Gráfico II; Sistema de Producción; Fotografía II
Taller de Diseño de Identidad; Ilustración II; Introducción a la Animación Digital; Metodología Proyectual I; Marketing I; Lenguaje Audiovisual; Creatividad e Innovación
Metodología de la Investigación; Taller de Diseño Publicitario; Ilustración III; Diseño 3D; Metodología Proyectual II; Marketing II
Taller de Diseño de Información; Ilustración IV; Diseño Web; Diseño de Envases y Productos; Estadística
Taller de Diseño UX/UI; Ilustración V; Prototipado UX-UI; Gestión de Empresas; Ética Profesional para el Diseño"""),
    "Música": ("1E33j0jNih5OSKVoQBJbmqsJqpy8dOuv5", """
Lenguaje Musical I; Morfología de la Música y Análisis I; Historia de la Música I; Práctica Coral I; Comunicación Oral y Escrita; Medios Digitales
Lenguaje Musical II; Morfología de la Música y Análisis II; Historia de la Música II; Informática Musical; Práctica Coral II; Semiótica
Lenguaje Musical III; Morfología de la Música y Análisis III; Armonía I; Contrapunto I; Práctica Coral III; Lengua y Cultura Guaraní
Lenguaje Musical IV; Morfología de la Música y Análisis IV; Armonía II; Contrapunto II; Práctica Coral IV; Antropología y Sociología
Acústica y Organología I; Armonía III; Contrapunto III; Práctica Coral V; Lengua Extranjera
Acústica y Organología II; Historia de la Música Paraguaya I; Armonía IV; Contrapunto IV; Práctica Coral VI; Filosofía General; Metodología de la Investigación
Taller de Producción Musical; Historia de la Música Paraguaya II; Práctica Coral VII; Historia del Arte I; Estética
Taller de Emprendimiento Musical; Estética y Filosofía de la Música; Práctica Coral VIII; Historia del Arte II; Ética Profesional"""),
}


def filas() -> list[list]:
    return [["PRY", "instituto-superior-de-bellas-artes-isba", programa, "grado", (n + 1) // 2, f"semestre {n}", materia, DRIVE + archivo]
            for programa, (archivo, malla) in MALLAS.items()
            for n, semestre in enumerate(malla.strip().split("\n"), 1) for materia in semestre.split("; ")]


def main(destino: str) -> None:
    datos = filas()
    with open(destino, "w", encoding="utf-8", newline="") as archivo:
        w = csv.writer(archivo, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        w.writerows(datos)
    print(len(datos), "materias")


if __name__ == "__main__":
    main(sys.argv[1])
