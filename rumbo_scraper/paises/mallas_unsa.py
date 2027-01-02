"""Plans of the Universidad Nacional de San Agustín de Arequipa (SUNEDU 5), as its academic system prints them for every career.

Each course has a seven-digit code, whose last three figures start with the semester; electives carry an "(E)". Not loaded: electives,
internships and thesis work.

    python -m rumbo_scraper.paises.mallas_unsa SALIDA.tsv
"""
from __future__ import annotations

import csv
import html
import re
import subprocess
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON
from rumbo_scraper.verificacion import plano

PLANES = {
    "Ingeniería Agronómica": "https://fagr.unsa.edu.pe/wp-content/uploads/2025/11/plan_401_2025-ULTIMO.pdf",
    "Sociología": "https://fchs.unsa.edu.pe/sociologia/wp-content/uploads/sites/3/2025/12/plan_464_2025-sociologia.pdf",
    "Ingeniería Sanitaria": "https://fic.unsa.edu.pe/ingsanitaria/wp-content/uploads/sites/3/2025/12/PLAN-DE-ESTUDIOS-2025-ING.-SANITARIA-1.pdf",
    "Ingeniería Ambiental": "https://fip.unsa.edu.pe/ingambiental/wp-content/uploads/sites/7/2025/07/plan_ambiental_2025-1.pdf",
    "Ingeniería Metalúrgica": "https://fip.unsa.edu.pe/ingmetalurgica/wp-content/uploads/sites/9/2025/07/plan_441_2025.pdf",
    "Ingeniería de Materiales": "https://fip.unsa.edu.pe/ingmateriales/wp-content/uploads/sites/8/2025/07/plan_445_2025.pdf",
    "Ingeniería de Sistemas": "https://fips.unsa.edu.pe/ingenieriadesistemas/wp-content/uploads/sites/2/2026/08/epis-plan-de-estudios-2025.pdf",
    "Gestión con Mención en Gestión de Empresas": "https://fad.unsa.edu.pe/gestion/wp-content/uploads/sites/5/2026/04/GE-Plan-2025.pdf",
    "Gestión con Mención en Gestión Pública": "https://fad.unsa.edu.pe/gestion/wp-content/uploads/sites/5/2026/04/GP-Plan-2025.pdf",
    "Gestión con Mención en Gestión de Proyectos": "https://fad.unsa.edu.pe/gestion/wp-content/uploads/sites/5/2026/04/GPR-Plan-2025.pdf",
    "Relaciones Industriales": "https://fpsrriicc.unsa.edu.pe/relindustriales/wp-content/uploads/sites/3/2025/07/Plan-de-estudios-2025.pdf",
    "Ciencias de la Comunicación con Especialidad en Periodismo":
        "https://fpsrriicc.unsa.edu.pe/ciecomunicacion/wp-content/uploads/sites/4/2026/10/Plan_de_Estudios_2025_Periodismo.pdf",
    "Ciencias de la Comunicación con Especialidad en Relaciones Públicas":
        "https://fpsrriicc.unsa.edu.pe/ciecomunicacion/wp-content/uploads/sites/4/2026/10/Plan_de_Estudios_2025_Relaciones_Publicas.pdf",
    "Arquitectura": "https://fau.unsa.edu.pe/plan-de-estudios-2025/",
    "Medicina": "https://fmd.unsa.edu.pe/wp-content/uploads/2026/07/Plan-de-estudios-2026.pdf",
}
ANIOS = {"PRIMER": 1, "SEGUNDO": 2, "TERCER": 3, "CUARTO": 4, "QUINTO": 5, "SEXTO": 6, "SETIMO": 7, "SÉTIMO": 7, "SÉPTIMO": 7, "SEPTIMO": 7}
CURSO = re.compile(r"^\s*(?:[A-Z]\s+)?(\d{7})\s+(\S.*?)(?=\s{2,}|$)")
NO = re.compile(r"(?i)\(\s*E\s*\)|electiv|^internado|^externado|pr[aá]cticas? pre|\btesis\b|^trabajo de (investigaci|grado)")
ROMANO = re.compile(r"\b(i{1,3}|iv|vi{0,3}|ix|x)\b(?=$|[ :.,)-])", re.I)


def de_filas(renglones) -> str:
    """The rows of a table (lists of cells), as text laid out like the academic system's print."""
    salida = []
    for celdas in renglones:
        celdas = [" ".join((c or "").split()) for c in celdas]
        k = next((i for i, c in enumerate(celdas) if re.fullmatch(r"\d{7}", c)), None)
        if k is not None and len(celdas) > k + 1:
            salida.append(f"  {celdas[k]}  {celdas[k + 1]}")
        elif m := re.fullmatch(r"((?:\w )+)\s*A Ñ O", celdas[0]):
            salida.append(m[1].replace(" ", "") + " AÑO")
        else:
            salida.append(celdas[0])
    return "\n".join(salida)


def texto_de(url: str) -> str:
    archivo = planes.descargar(url)
    if not url.endswith(".pdf"):  # Arquitectura prints it on its page
        pagina = archivo.read_text(encoding="utf-8", errors="replace")
        return de_filas([html.unescape(re.sub("<[^>]+>", " ", c)) for c in re.findall(r"<t[dh].*?</t[dh]>", r, re.S)] or [""]
                        for r in re.findall(r"<tr.*?</tr>", pagina, re.S))
    if "ciecomunicacion" in url:  # ruled tables whose long names go on above and below the code
        import pdfplumber
        partes = []
        with pdfplumber.open(archivo) as pdf:
            for pagina in pdf.pages:
                tablas = pagina.find_tables()
                sueltas = pagina.filter(lambda o: o["object_type"] != "char" or not any(
                    t.bbox[0] <= o["x0"] <= t.bbox[2] and t.bbox[1] <= o["top"] <= t.bbox[3] for t in tablas))
                trozos = [(r["top"], r["text"]) for r in sueltas.extract_text_lines()] + [(t.bbox[1], de_filas(t.extract())) for t in tablas]
                partes += [t for _, t in sorted(trozos)]
        return "\n".join(partes)
    return subprocess.run(["pdftotext", "-layout", str(archivo), "-"], capture_output=True, stdin=subprocess.DEVNULL).stdout.decode()


def cursos(texto: str) -> list[tuple[int, str]]:
    """(semester of the career, name) of every row; a long name goes on in the next line, under its beginning."""
    anio, semestre, salida, columna = 0, 0, [], None
    deptos = set(re.findall(r"(?m)^\s*(?:[A-Z]\s+)?\d{7}\s+\S.*?\s{2,}([A-Z]{2})\s{2,}", texto))
    for linea in texto.splitlines():
        if m := re.fullmatch(r"\s*(\w+) AÑO\s*", linea, re.I):
            anio, columna = ANIOS.get(m[1].upper(), 0), None
        elif m := re.fullmatch(r"\s*(PRIMER|SEGUNDO) SEMESTRE\s*", linea, re.I):
            semestre, columna = ANIOS[m[1].upper()], None
        elif m := CURSO.match(linea):
            if anio and semestre:
                nombre = m[2]
                if len(nombre) > 45 and nombre[-3] == " " and nombre[-2:] in deptos:  # the department's code, one space away
                    nombre = nombre[:-3]
                salida.append((2 * (anio - 1) + semestre, nombre))
                columna = m.start(2)
        elif columna is not None and (m := re.fullmatch(r"(\s*)(\S.*?)\s*", linea)) and abs(len(m[1]) - columna) <= 1 and "___" not in linea:
            salida[-1] = (salida[-1][0], salida[-1][1] + " " + m[2])
        else:
            columna = None
    return salida


def materias(texto: str) -> list[tuple[int, str]]:
    filas, vistas = [], set()
    for n, m in cursos(texto):
        m = " ".join(m.split())
        if NO.search(m) or NO_SON.search(m) or plano(m) in vistas:
            continue
        vistas.add(plano(m))
        filas.append((n, ROMANO.sub(lambda r: r[0].upper(), con_acentos(m) if m.isupper() else m)))
    return filas


def medicina(texto: str) -> list[tuple[int, str, str]]:
    """(year, period, name): its rows have no code but say OBLIGATORIO; fourth to sixth year rotate all year; the seventh is the internship."""
    anio, periodo, salida = 0, "", []
    for linea in texto.splitlines():
        if m := re.match(r"\s*(\w+) AÑO\b", linea):
            anio, periodo = ANIOS.get(m[1], 0), "anual"
        elif m := re.fullmatch(r"\s*(PRIMER|SEGUNDO) SEMESTRE\s*", linea):
            periodo = f"ciclo {2 * (anio - 1) + ANIOS[m[1]]}"
        elif (m := re.match(r"\s*[A-Z]\s+(\S.*?)\s{2,}OBLIGATORIO\b", linea)) and 1 <= anio <= 6 and not (NO.search(m[1]) or NO_SON.search(m[1])):
            salida.append((anio, periodo, ROMANO.sub(lambda r: r[0].upper(), con_acentos(m[1].upper()))))
    return salida


def filas() -> list[list]:
    salida = []
    for programa, url in PLANES.items():
        try:
            texto = texto_de(url)
        except ValueError as error:  # a faculty's site that does not answer today
            print(f"{programa:30} {error}")
            continue
        if programa == "Medicina":
            suyas = medicina(texto)
            print(f"{programa:30} materias {len(suyas)}")
            salida += [["PER", "5", programa, "grado", anio, periodo, m, url] for anio, periodo, m in suyas]
            continue
        suyas = materias(texto)
        print(f"{programa:30} códigos {len(set(re.findall(r'(?m)^ *[A-Z]? +([0-9]{7}) ', texto))):3} cursos {len(cursos(texto)):3} "
              f"materias {len(suyas):3} ciclos {sorted({n for n, _ in suyas})}")
        salida += [["PER", "5", programa, "grado", (n + 1) // 2, f"ciclo {n}", m, url] for n, m in suyas]
    return salida


if __name__ == "__main__":
    todas = filas()
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(todas)
    print(len(todas), "materias,", len({f[2] for f in todas}), "carreras")
