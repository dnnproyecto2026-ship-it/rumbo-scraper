"""Bolivia: Universidad Nacional Ecológica (Santa Cruz), from the "MALLA CURRICULAR" of each career's page: one list per semester,
with a tick image before every course.

Electives, practices, internships, community service and degree work are left out, and so is a course the page repeats in a later
semester. Medicina and Odontología publish the grid as an image, transcribed here. Fisioterapia is not read: the page's career has another name than the ones in the registry.

    python -m rumbo_scraper.paises.mallas_ecologica SALIDA.tsv
"""
from __future__ import annotations

import csv
import html
import re
import sys

from rumbo_scraper.paises import planes

CODIGO = "universidad-nacional-ecologica"
SITIO = "https://www.uecologica.edu.bo/carreras/{}.html"
CARRERAS = {
    "Bioquímica y Farmacia": "bioquimica",
    "Enfermería": "enfermeria",
    "Ingeniería de Alimentos": "alimentos",
    "Ingeniería del Medio Ambiente": "ambiente",
    "Ingeniería en Sistemas de Gestión": "sistemas",
    "Nutrición y Dietética": "nutricion",
}
SEMESTRES = ["PRIMER", "SEGUNDO", "TERCER", "CUARTO", "QUINTO", "SEXTO", "SEPTIMO", "OCTAVO", "NOVENO", "DECIMO"]
FUERA = re.compile(r"(?i)^(electiva|optativa|pr[aá]cticas?\b|internado|taller de grado|tesis|servicio )")
# Misprints of the pages.
ERRATAS = {
    "Idioma guaraní II Salud ocupacional": "Idioma guaraní II; Salud ocupacional",
    "Álgrebra II": "Álgebra II",
    "Microbilogía General": "Microbiología General",
    "Procesos industrtiales sostenibles": "Procesos industriales sostenibles",
    "Sistema de Información Geográficos": "Sistemas de Información Geográficos",
}
IMAGENES = {
    ("Medicina", "https://www.uecologica.edu.bo/carreras/img/planmed-2.png"): """
1: Anatomía humana I; Citohistología y embriología I; Neurociencia y aprendizaje; Tecnología, información y comunicación I; Interacción social: ecología y ambiente
2: Anatomía humana II; Citohistología y embriología II; Metodología de la investigación; Tecnología, información y comunicación II; Inglés básico; Interacción social: ecología y salud
3: Fisiología I; Bioquímica; Microbiología y parasitología; Bioestadística y demografía; Inglés técnico; Bases biológicas de las neurociencias; Interacción social: educación para la salud pública
4: Fisiología II; Inmunogenética; Virología y micología; Biofísica; Psicología médica; Neurociencia cognitiva; Interacción social: epidemiología y comunidad
5: Fisiopatología I; Semiología I; Anatomía patológica I; Farmacología I; Diagnóstico por imágenes I; Idioma guaraní I; Interacción social: salud ocupacional y sociedad
6: Fisiopatología II; Semiología II; Anatomía patológica II; Farmacología II; Diagnóstico por imágenes II; Idioma guaraní II; Interacción social: enfermedades tropicales y comunidad
7: Cirugía I; Medicina interna I; Pediatría I; Ginecología y obstetricia I; Psiquiatría; Interacción social: enfermedades infecciosas y comunidad
8: Cirugía II; Medicina interna II; Pediatría II; Ginecología y obstetricia II; Medicina legal; Interacción social: educación y promoción de salud
9: Cirugía III; Medicina interna III; Pediatría III; Ginecología y obstetricia III; Interacción social: administración y gestión de salud comunitaria
10: Cirugía IV; Medicina interna IV; Pediatría IV; Ginecología y obstetricia IV; Interacción social: atención médica comunitaria
""",
    ("Odontología", "https://www.uecologica.edu.bo/carreras/img/plan_odt.png"): """
1: Anatomía humana I; Embriología; Biofísica; Histología; Neurociencias y aprendizaje; Inglés básico; Ecología y medio ambiente
2: Anatomía humana II; Bioquímica; Tecnología, información y comunicación I; Fisiología general; Microbiología; Bioestadística y demografía; Inglés técnico; Ecología y salud
3: Anatomía dentaria I; Biomateriales dentales I; Tecnología, información y comunicación II; Semiología general; Patología general; Metodología de la investigación; Bases biológicas de las neurociencias; Idioma guaraní I; Odontología social y salud pública I
4: Anatomía dentaria II; Biomateriales dentales II; Psicología odontológica; Farmacología estomatológica; Semiología estomatológica; Neurociencia cognitiva; Idioma guaraní II; Odontología social y salud pública II
5: Técnicas quirúrgicas; Operatoria y endodoncia pre clínica; Prótesis removible pre clínica; Prótesis fija pre clínica; Imagenología odontológica I; Odontología legal y forense; Odontología social y salud pública III
6: Cirugía; Operatoria y endodoncia; Prótesis removible; Prótesis fija; Oclusión; Imagenología odontológica II; Patología estomatológica II; Odontología social y salud pública IV
7: Clínica integral pediátrica I; Clínica integral de adultos I; Odontología social y salud pública V
8: Clínica integral pediátrica II; Clínica integral de adultos II; Odontología social y salud pública VI
9: Clínica integral pediátrica III; Clínica integral de adultos III; Odontología social y salud pública VII
10: Interacción social y salud pública VIII
""",
}
# Words the pages print without their accent, or with it in the wrong place.
ACENTOS = {"Ingles": "Inglés", "Enferméria": "Enfermería", "Quimica": "Química", "Comunicacion": "Comunicación", "Gestion": "Gestión",
           "Auditoria": "Auditoría", "Auditorias": "Auditorías", "genetica": "genética", "Bioquimica": "Bioquímica", "Ingenieria": "Ingeniería",
           "Proteinas": "Proteínas", "Alcoholicas": "Alcohólicas", "farmacoterapeútico": "farmacoterapéutico", "Análitica": "Analítica"}


def _texto(trozo: str) -> str:
    texto = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", trozo)).split())
    return re.sub(r"\w+", lambda p: ACENTOS.get(p[0], p[0]), texto)


def leer(pagina: str) -> list[tuple[int, str]]:
    """The courses with their semester; nothing when a semester of the sequence is missing."""
    malla = pagina[pagina.find("MALLA CURRICULAR"):]
    por_semestre: dict[int, list[str]] = {}
    for bloque in re.split(r"<h3[^>]*>", malla)[1:]:
        titulo, _, cuerpo = bloque.partition("</h3>")
        ordinal = re.fullmatch(r"(\w+) SEMESTRE", _texto(titulo).upper().replace("É", "E"))
        if ordinal and ordinal[1] in SEMESTRES:
            cursos = [_texto(re.split(r"<br\s*/?>|</br>|</p>|</div>", c)[0]).rstrip(" .") for c in re.split(r"<img[^>]*check\.png[^>]*>", cuerpo)[1:]]
            por_semestre[SEMESTRES.index(ordinal[1]) + 1] = [n for c in cursos for n in ERRATAS.get(c, c).split("; ") if n]
    if sorted(por_semestre) != list(range(1, len(por_semestre) + 1)):
        return []
    salida, vistos = [], set()
    for semestre in sorted(por_semestre):
        for curso in por_semestre[semestre]:
            if not FUERA.search(curso) and curso.lower() not in vistos:
                vistos.add(curso.lower())
                salida.append((semestre, curso[0].upper() + curso[1:]))
    return salida


def transcrita(malla: str) -> list[tuple[int, str]]:
    return [(int(semestre), curso) for semestre, cursos in (linea.split(": ", 1) for linea in malla.strip().splitlines()) for curso in cursos.split("; ")]


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as archivo:
        w = csv.writer(archivo, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        for programa, pagina in CARRERAS.items():
            url = SITIO.format(pagina)
            cursos = leer(planes.descargar(url).read_text(encoding="utf-8", errors="ignore"))
            print(f"{programa}: {len(cursos)} materias en {max((s for s, _ in cursos), default=0)} semestres")
            w.writerows(["BOL", CODIGO, programa, "grado", (s + 1) // 2, f"semestre {s}", n, url] for s, n in cursos)
        for (programa, url), malla in IMAGENES.items():
            w.writerows(["BOL", CODIGO, programa, "grado", (s + 1) // 2, f"semestre {s}", n, url] for s, n in transcrita(malla))


if __name__ == "__main__":
    main(sys.argv[1])
