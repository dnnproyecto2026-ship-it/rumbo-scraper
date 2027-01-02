"""Study plans of the Universidad Americana (Paraguay), from its career pages.

    python -m rumbo_scraper.paises.mallas_americana_py CARPETA SALIDA.tsv      # CARPETA: the pages, as presencial_NAME.html / online_NAME.html

Each page carries the plan in one list per year. A career taught both ways has the same plan in its two pages."""

from __future__ import annotations

import csv
import html
import re
import sys
from pathlib import Path

INSTITUCION = "universidad-americana"
SITIO = "https://tufuturo.americana.edu.py/{}/{}.html"
CARRERAS = {
    "presencial_administraciondeempresas": "Licenciatura en Administración de Empresas",
    "presencial_arquitectura": "Arquitectura",
    "presencial_comerciointernacional": "Licenciatura en Comercio Internacional",
    "presencial_comunicacionaudiovisual": "Licenciatura en Comunicación Audiovisual",
    "presencial_contaduriapublica": "Contaduría Publica",
    "presencial_derecho": "Derecho",
    "presencial_disenografico": "Licenciatura en Diseño Gráfico",
    "presencial_disenomoda": "Licenciatura en Diseño de Moda e Indumentaria",
    "presencial_economia": "Economía",
    "presencial_hoteleriayturismo": "Licenciatura en Gestión de Turismo y Hotelería",
    "presencial_informatica": "Ingeniería en Informática",
    "presencial_ingenieriacomercial": "Ingeniería Comercial",
    "presencial_ingenieriaindustrial": "Ingeniería Industrial",
    "presencial_ingenieriamarketingypublicidad": "Ingeniería en Marketing y Publicidad",
    "presencial_relacionesinternacionales": "Licenciatura en Relaciones Internacionales y Ciencias Políticas",
    "online_Innovaciondesarrollo": "Licenciatura en Innovación y Desarrollo",
    "online_administracionagraria": "Licenciatura en Administración Agraria",
    "online_administracionpublica": "Licenciatura en Administración Publica",
    "online_analisisdesistemas": "Licenciatura en Análisis de Sistemas",
    "online_criminologiayseguridad": "Licenciatura en Criminología y Seguridad",
    "online_liccienciaseducacion": "Licenciatura en Educación",
    "online_licendisenoanimacion": "Licenciatura en Diseño y Animación Digital",
    "online_licengestionrrhh": "Licenciatura en Gestión de Recursos Humanos",
    "online_licenhigienesegambiente": "Licenciatura en Higiene, Seguridad y Medio Ambiente",
    "online_liceniarobotica": "Licenciatura en Inteligencia Artificial y Robótica",
    "online_licenlogisticaglobal": "Licenciatura en Logística Global",
    "online_licenmarketingpublicidad": "Licenciatura en Marketing y Publicidad",
    "online_licpsicopedagogia": "Licenciatura en Psicopedagogía",
    "online_psicologia": "Licenciatura en Psicología",
    "online_terapiaocupacional": "Licenciatura en Terapia Ocupacional y Desarrollo Humano",
}
FUERA = re.compile(r"(?i)^(materia )?(optativ[ao]|electiv[ao])s?\b( [ivx\d]+)?$")


def leer(pagina: str) -> list[tuple[int, str]]:
    """(year, subject) of the plan's tabs, whose buttons must name the years in order."""
    panel = re.search(r'id="plan-panel-curriculum"(.*?)id="plan-panel-', pagina, re.S)[1]
    botones = re.findall(r'<button class="tab-btn[^>]*>\s*(\d+)\.º año\s*</button>', panel)
    hojas = re.split(r'<div class="tab-pane[^>]*>', panel)[1:]
    if botones != [str(n) for n in range(1, len(hojas) + 1)]:
        raise ValueError(f"años {botones}, {len(hojas)} listas")
    salida = []
    for anio, hoja in enumerate(hojas, 1):
        for celda in re.findall(r"<li[^>]*>(.*?)</li>", hoja, re.S):
            nombre = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", celda)).split()).strip(" .*")
            if nombre and not FUERA.match(nombre):
                salida.append((anio, nombre))
    return list(dict.fromkeys(salida))


def main(argv: list[str]) -> int:
    carpeta, salida = Path(argv[0]), []
    for archivo, programa in CARRERAS.items():
        plan = leer((carpeta / f"{archivo}.html").read_text(errors="ignore"))
        print(f"{programa}: {len(plan)}", [sum(a == n for a, _ in plan) for n in range(1, 6)])
        salida += [["PRY", INSTITUCION, programa, "grado", str(a), "", m, SITIO.format(*archivo.split("_", 1))] for a, m in plan]
    with open(argv[1], "w", encoding="utf-8", newline="") as fh:
        hoja = csv.writer(fh, delimiter="\t", lineterminator="\n")
        hoja.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        hoja.writerows(salida)
    print(len(salida), "filas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
