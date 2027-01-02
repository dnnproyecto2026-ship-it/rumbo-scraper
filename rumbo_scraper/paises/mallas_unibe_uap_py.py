"""Plans of the Universidad Iberoamericana and the Universidad Autónoma del Paraguay, from their career pages.

Iberoamericana: after "El plan curricular está sujeto a modificaciones", each year ("Primer año") and the lists of its
subjects. Autónoma: a tab per semester ("1° Semestre") whose panel holds the list. The electives, internships and the
final work are left out.

    python -m rumbo_scraper.paises.mallas_unibe_uap_py unibe|uap FOLDER OUT.tsv
"""

from __future__ import annotations

import csv
import html
import re
import sys
from pathlib import Path

FUERA = re.compile(
    r"(?i)^(optativ[ao]|electiv[ao]|(asignatura|materia) (optativa|electiva)|pasant[ií]as?|tesis|tesina|trabajo (final|de grado|de conclusi[oó]n)"
    r"|tutor[ií]a|internado|total|defensa|gabinete de (tesis|tesina)|extensi[oó]n universitaria|seminario de tesis|seminarios:|pr[aá]cticas? profesional(es)?|(?-i:PRÁCTICA) [IVX]+ –)(\b|(?<=[:–]))"
)
ORDEN = {"primer": 1, "primero": 1, "segundo": 2, "tercer": 3, "tercero": 3, "cuarto": 4, "quinto": 5, "sexto": 6}
SITIO = {"unibe": "https://www.unibe.edu.py/carrera/{}/", "uap": "https://uap.edu.py/{}/"}
INSTITUCION = {"unibe": "universidad-iberoamericana", "uap": "universidad-autonoma-del-paraguay"}
# Page → programmes of the registry.
CARRERAS: dict[str, dict[str, tuple[str, ...]]] = {
    "unibe": {
        "administracion-de-empresas": ("Administración de Empresas", "Licenciatura en Administración de Empresas"),
        "analisis-de-sistemas": ("Licenciatura en Análisis de Sistemas", "Licenciatura en Análisis de Sistema"),
        "contaduria-publica": ("Contaduría Publica",),
        "derecho": ("Derecho",),
        "diseno-grafico": ("Licenciatura en Diseño Grafico",),
        "educacion-escolar-basica-1er-y-2do-ciclo": ("Licenciatura en Educación Escolar Básica 1° y 2 ° Ciclo", "Licenciatura en Escolar Básica 1° y 2° ciclos"),
        "lic-en-educacion-inicial-y-primer-ciclo": ("Licenciatura en Educación Inicial y Primer Ciclo",),
        "licenciatura-en-ciencias-de-la-educacion": ("Ciencias de la Educación",),
        "licenciatura-en-comercio-internacional": ("Comercio Internacional", "Licenciatura en Comercio Internacional"),
        "licenciatura-en-enfermeria": ("Enfermería", "Licenciatura en Enfermería"),
        "licenciatura-en-kinesiologia-y-fisioterapia": ("Kinesiología y Fisioterapia", "Licenciatura en Kinesiología y Fisioterapia"),
        "marketing-y-publicidad": ("Marketing y Publicidad", "Licenciatura en Marketing y Publicidad"),
        "notariado": ("Notariado",),
        "nutricion": ("Nutrición Humana",),
        "psicologia": ("Psicología", "Licenciatura en Psicología"),
        "psicopedagogia": ("Psicopedagogía", "Licenciatura en Psicopedagogía", "Licenciatura Psicopedagogía"),
    },
    "uap": {
        "administracion-de-empresas": ("Administración de Empresas",),
        "administracion-publica": ("Licenciatura En Administración Pública",),
        "ciencias-contables": ("Ciencias Contables",),
        "ciencias-de-la-educacion": ("Licenciatura en Ciencias de la Educación",),
        "contabilidad-y-auditoria": ("Licenciatura en Contabilidad y Auditoria",),
        "contaduria-publica": ("Licenciatura en Contaduría Pública",),
        "derecho": ("Derecho",),
        "educacion-parvularia": ("Licenciatura en Educación Parvularia",),
        "fisioterapia": ("Fisioterapia",),
        "fonoaudiologia": ("Fonoaudiología", "Licenciatura en Fonoaudiología"),
        "ingenieria-comercial": ("Ingeniería Comercial",),
        "ingenieria-en-comercio-internacional": ("Ingeniería en Comercio Internacional",),
        "ingenieria-en-informatica": ("Ingeniería En Informática",),
        "ingenieria-en-marketing": ("Ingeniería en Marketing",),
        "ingenieria-en-tecnologia-de-alimentos": ("Ingeniería en Tecnología de Alimentos",),
        "marketing-y-publicidad": ("Marketing y Publicidad",),
        "nutricion": ("Licenciatura en Nutrición",),
        "periodismo": ("Licenciatura en Periodismo",),
        "podologia": ("Podología",),
        "trabajo-social": ("Licenciatura en Trabajo Social",),
    },
}


def limpio(texto: str) -> str:
    plano = " ".join(html.unescape(re.sub(r"<[^>]*>|<[^>]*$", "", texto)).split())
    return re.sub(r"\s*\((FC|PP|FP|FB|FG)\)$", "", plano).strip(" .-*")


def unibe(pagina: str) -> list[tuple[int, str]]:
    """Year and name of each subject. The years come in order: a heading that breaks it raises ValueError."""
    salida: list[tuple[int, str]] = []
    anio = 0
    for etiqueta, contenido in re.findall(r"<(p|h\d|li)\b[^>]*>(.*?)</\1>", pagina.partition("sujeto a modificaciones")[2], flags=re.S):
        nombre = limpio(contenido)
        if anio and etiqueta == "li" and ("<a " in contenido or "@" in nombre):  # the menu at the foot of the page
            break
        if etiqueta != "li":
            if re.search(r"(?i)\baño$", nombre):
                numero = ORDEN.get(nombre.lower().split()[0], 0)
                if numero != anio + 1:
                    raise ValueError(nombre)
                anio = numero
            elif anio and nombre:  # the plan is over
                break
        elif anio and nombre and not FUERA.match(nombre):
            salida.append((anio, nombre))
    return list(dict.fromkeys(salida))


def uap(pagina: str) -> list[tuple[int, str]]:
    titulos = dict(re.findall(r'id="malla-tab-(\d+)"[^>]*>(.*?)</button>', pagina, flags=re.S))
    salida: list[tuple[int, str]] = []
    for numero, panel in re.findall(r'id="malla-panel-(\d+)"(.*?)</div>', pagina, flags=re.S):
        titulo = limpio(titulos.get(numero, ""))
        if not (m := re.match(r"(?i)(\d+)\s*[°ºª]?\s*(semestre|año|curso)$", titulo)):
            raise ValueError(titulo)
        anio = (int(m[1]) + 1) // 2 if m[2].lower() == "semestre" else int(m[1])
        salida += [(anio, n) for n in map(limpio, re.findall(r"<li\b[^>]*>(.*?)</li>", panel, flags=re.S)) if n and not FUERA.match(n)]
    return list(dict.fromkeys(salida))


def main(argv: list[str]) -> int:
    cual, carpeta, destino = argv
    filas = []
    for archivo in sorted(Path(carpeta).glob("*.html")):
        programas = CARRERAS[cual].get(archivo.stem, ())
        try:
            plan = {"unibe": unibe, "uap": uap}[cual](archivo.read_text(encoding="utf-8", errors="ignore"))
        except ValueError as error:
            print(archivo.stem, "encabezado sin entender:", error)
            continue
        print(archivo.stem, len(plan), [sum(a == n for a, _ in plan) for n in range(1, 7)], "" if programas else "afuera")
        for programa in programas:
            filas += [["PRY", INSTITUCION[cual], programa, "grado", a, "", m, SITIO[cual].format(archivo.stem)] for a, m in plan]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        hoja = csv.writer(fh, delimiter="\t", lineterminator="\n")
        hoja.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        hoja.writerows(filas)
    print(len(filas), "filas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
