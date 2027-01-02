"""IP Providencia (Chile, code 106): the plan each career's page (ipp.cl/carrera/<career>/) lists by terms of two months.

    python -m rumbo_scraper.paises.mallas_ipp SALIDA.tsv CARPETA     (CARPETA: <career>.html)

The site's robots.txt closes the PDFs, not the pages: only the pages are read.
"""

import csv
import html
import re
import sys
from pathlib import Path

CODIGO = "106"
TNS = "TECNICO DE NIVEL SUPERIOR EN "
CARRERAS = {
    "tecnico-superior-en-acompanamiento-terapeutico": "ACOMPAÑANTE TERAPEUTICO", "tecnico-superior-en-negocios-digitales-fintech": None,
    "tecnico-en-comercio-electronico-e-commerce": "COMERCIO ELECTRONICO", "contador-auditor": "CONTADOR AUDITOR", "contador-general": "CONTADOR GENERAL",
    "diseno-grafico-digital": "DISEÑO GRAFICO DIGITAL", "tecnico-en-diseno-y-desarrollo-de-ia": "DISEÑO Y DESARROLLO CON IA",
    "tecnico-superior-en-gestion-de-alimentos": "GESTION DE ALIMENTOS", "tecnico-superior-en-gestion-de-energias-renovables": "GESTION DE ENERGIAS RENOVABLES",
    "tecnico-en-gestion-de-ia-y-transformacion-digital": "GESTION DE IA Y TRANSFORMACION DIGITAL",
    "ingenieria-en-administracion-publica": "INGENIERIA EN ADMINISTRACION PUBLICA Y MUNICIPAL", "ingenieria-en-control-de-gestion": "INGENIERIA EN CONTROL DE GESTION",
    "publicidad-en-marketing-digital": "PUBLICIDAD EN MARKETING DIGITAL", "servicio-social": "SERVICIO SOCIAL",
    # In the registry these last two years: they are the continuity plans.
    "programa-de-continuidad-ingenieria-en-administracion-mencion-finanzas": "INGENIERIA EN ADMINISTRACION DE EMPRESAS MENCION FINANZAS",
    "programa-de-continuidad-ingenieria-en-administracion-mencion-en-marketing": "INGENIERIA EN ADMINISTRACION DE EMPRESAS MENCION MARKETING",
    "continuidad-ingenieria-en-administracion-mencion-recursos-humanos": "INGENIERIA EN ADMINISTRACION DE EMPRESAS MENCION RECURSOS HUMANOS",
    "tecnico-en-administracion-de-empresas-mencion-finanzas": TNS + "ADMINISTRACION DE EMPRESAS MENCION FINANZAS",
    "tecnico-en-administracion-de-empresas-mencion-marketing": TNS + "ADMINISTRACION DE EMPRESAS MENCION MARKETING",
    "tecnico-en-administracion-de-empresas-mencion-recursos-humanos": TNS + "ADMINISTRACION DE EMPRESAS MENCION RECURSOS HUMANOS",
    "tecnico-en-administracion-publica": TNS + "ADMINISTRACION PUBLICA", "tecnico-en-agile-coaching": TNS + "AGILE COACHING",
    "tecnico-en-data-science": TNS + "CIENCIA DE DATOS", "tecnico-en-cloud-administration": TNS + "CLOUD ADMINISTRATION",
    "tecnico-en-comercio-exterior": TNS + "COMERCIO EXTERIOR", "tecnico-en-control-de-gestion": TNS + "CONTROL DE GESTION",
    "tecnico-en-control-de-la-produccion-industrial": TNS + "CONTROL DE LA PRODUCCION INDUSTRIAL", "tecnico-en-customer-experience": TNS + "CUSTOMER EXPERIENCE",
    "tecnico-en-diseno-grafico": TNS + "DISEÑO GRAFICO DIGITAL", "tecnico-en-gestion-turistica": TNS + "GESTION TURISTICA",
    "tecnico-en-inbound-marketing": TNS + "INBOUND MARKETING", "tecnico-en-marketing-digital": TNS + "MARKETING DIGITAL",
    "tecnico-en-quality-assurance": TNS + "QUALITY ASSURANCE", "tecnico-en-reclutamiento": TNS + "RECLUTAMIENTO Y ATRACCION DE TALENTO",
    "tecnico-en-servicio-social": TNS + "SERVICIO SOCIAL", "tecnico-en-social-media": TNS + "SOCIAL MEDIA", "tecnico-superior-en-user-experience": TNS + "USER EXPERIENCE",
    "tecnico-en-ciberseguridad": TNS + "SEGURIDAD INFORMATICA", "tecnico-en-animacion-digital": "TECNICO EN ANIMACION DIGITAL",
    "tecnico-en-educacion-diferencial": "TECNICO EN EDUCACION DIFERENCIAL", "tecnico-en-educacion-parvularia-y-primer-ciclo": "TECNICO EN EDUCACION PARVULARIA Y PRIMER CICLO BASICO",
    "tecnico-en-logistica": "TECNICO EN LOGISTICA", "tecnico-en-programacion": "TECNICO EN PROGRAMACION", "tecnico-superior-en-redes-informaticas": "TECNICO EN REDES INFORMATICAS",
    "tecnico-juridico-en-gestion-judicial": "TECNICO JURIDICO EN GESTION JUDICIAL",
}
CARRERAS = {k: v for k, v in CARRERAS.items() if v}
NO_SON = re.compile(r"^electiv|^optativ|certificado|certificaci[oó]n intermedia|salida intermedia|^t[ií]tulo|^\(?\*", re.I)


def leer(pagina: str) -> list[tuple[int, str]]:
    """(two-month term, subject)."""
    s = re.sub(r"<(script|style|svg).*?</\1>", "", pagina, flags=re.S)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"</(?:p|li|h\d|div|td|tr|ul)>|<br ?/?>|<(?:li|p|ul|div|h\d)\b[^>]*>", "\n", s)
    lineas = [" ".join(html.unescape(re.sub(r"<[^>]+>", "", x)).replace("\u200b", "").split()) for x in s.split("\n")]
    lineas = [x for x in lineas if x]
    inicio = next(n for n, x in enumerate(lineas) if re.match(r"malla curricular", x, re.I))
    bimestre, materias = 0, []
    for linea in lineas[inicio + 1:]:
        if re.match(r"descargar malla", linea, re.I):
            break
        for trozo in re.split(r"(?=•)|(?=\bBimestre \d+ ?:?)", linea):
            trozo = trozo.strip(" •\t")
            if m := re.match(r"bimestre (\d+) ?:?\s*(.*)$", trozo, re.I):
                bimestre, trozo = int(m[1]), m[2].strip(" •")
            if not trozo or re.match(r"(primer|segundo|tercer|cuarto|quinto|sexto|s[eé]ptimo|octavo)o? (a[nñ]o|semestre)\b", trozo, re.I) or NO_SON.search(trozo):
                continue
            trozo = re.sub(r"\s*\(asignatura semestral\)", "", trozo, flags=re.I).rstrip(" .:")
            if bimestre and trozo[0].islower() and materias and materias[-1][0] == bimestre:
                materias[-1] = (bimestre, f"{materias[-1][1]} {trozo}")  # a name cut in two lines
            elif bimestre:
                materias.append((bimestre, trozo))
    return materias


def main(destino: str, carpeta: Path) -> None:
    filas = []
    for carrera, programa in CARRERAS.items():
        documento = carpeta / f"{carrera}.html"
        if not documento.exists():
            print(f"{carrera}: no page")
            continue
        materias = list(dict.fromkeys(leer(documento.read_text(encoding="utf-8", errors="ignore"))))
        nivel = "grado" if programa.startswith("INGENIERIA") or programa in ("CONTADOR AUDITOR", "SERVICIO SOCIAL", "DISEÑO GRAFICO DIGITAL", "PUBLICIDAD EN MARKETING DIGITAL") else "tecnicatura"
        print(f"{programa:78} {len(materias)} materias, bimestres {sorted({b for b, _ in materias})}")
        for bimestre, materia in materias:
            filas.append(["CHL", CODIGO, programa, nivel, (bimestre + 3) // 4, f"bimestre {bimestre}", materia, f"https://ipp.cl/carrera/{carrera}/"])
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        escritor.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
