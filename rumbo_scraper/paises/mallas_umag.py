"""The plans of the Universidad de Magallanes (code 77): each career's page links a one page PDF with a column of centred names under
each semester. The lines of one name are closer to each other than two names are.

    python -m rumbo_scraper.paises.mallas_umag SALIDA.tsv CARPETA

CARPETA has "mallas.json", [page number, career, address of the PDF], and each PDF as "<page number>.pdf"."""
import csv
import html
import json
import re
import subprocess
import sys
from pathlib import Path

from rumbo_scraper.paises.acentos import con_acentos

ORDINALES = {o: n for n, o in enumerate("PRIMER SEGUNDO TERCER CUARTO QUINTO SEXTO SÉPTIMO OCTAVO NOVENO DÉCIMO".split(), 1)}
PIE = re.compile(r"@|admisi[oó]n(\.umag\.cl)?$|^\.umag|^ACREDITAD|^CNA$|^Comisi[oó]n$|^NIVEL$|^Salida$|^Obtenci[oó]n$|^Escanea$", re.I)
# The page of each career -> (the programme as the registry names it, its level). Left out: the engineerings the registry has only as
# "Plan Común" (20 to 35), Pedagogía en Educación Diferencial (55, a drawing with arrows) Agronomía (77, part of its text is drawn) and the ones published as a picture (51, 3270).
CARRERAS = {
    37: "INGENIERIA EN CONSTRUCCION", 39: "ARQUITECTURA", 41: "PEDAGOGIA EN EDUCACION PARVULARIA",
    43: "PEDAGOGIA EN EDUCACION BASICA MENCION LENGUAJE Y MATEMATICA.", 45: "PEDAGOGIA EN EDUCACION FISICA PARA ENSEÑANZA BASICA Y MEDIA",
    47: "PEDAGOGIA EN INGLES PARA ENSEÑANZA BASICA Y MEDIA", 49: "PEDAGOGIA EN CASTELLANO Y COMUNICACION PARA ENSEÑANZA MEDIA",
    53: "PEDAGOGIA EN MATEMATICA PARA ENSEÑANZA MEDIA", 57: "PSICOLOGIA", 59: "TRABAJO SOCIAL", 61: "ENFERMERIA", 63: "KINESIOLOGIA",
    65: "TERAPIA OCUPACIONAL", 67: "NUTRICION Y DIETETICA", 69: "FONOAUDIOLOGIA", 71: "INGENIERIA COMERCIAL", 73: "AUDITORIA", 75: "DERECHO",
    79: "MEDICINA", 368: "BIOLOGIA MARINA", 119: "INGENIERIA DE EJECUCION EN ADMINISTRACION DE EMPRESAS",
    3202: "INGENIERIA EN PREVENCION DE RIESGOS Y GESTION DE SISTEMAS INTEGRADOS", 3252: "INGENIERIA DE EJECUCION INDUSTRIAL",
    3265: "INGENIERIA CIVIL INDUSTRIAL",
}
TECNICAS = {n: f"TECNICO DE NIVEL SUPERIOR EN {t}" for n, t in {
    83: "CONSTRUCCION", 85: "ENFERMERIA", 87: "EFICIENCIA ENERGETICA Y ENERGIAS NO CONVENCIONALES", 89: "EDUCACION PARVULARIA",
    91: "MANTENIMIENTO INDUSTRIAL", 93: "PROCESOS INDUSTRIALES", 95: "ACUICULTURA", 97: "ADMINISTRACION", 99: "TURISMO SOSTENIBLE",
    101: "ANALISIS DE SISTEMAS COMPUTACIONALES", 103: "EDUCACION ESPECIAL",
    105: "PREVENCION DE RIESGOS MENCION HIGIENE INDUSTRIAL Y SALUD OCUPACIONAL", 107: "INSTRUMENTACION Y AUTOMATIZACION INDUSTRIAL"}.items()}
CORTES = {65: 0.95, 71: 0.85, 73: 0.85, 79: 0.95, 3202: 1.6}  # the grids that set their names tighter, or looser
ERRATAS = {
    "Teorias": "Teorías", "Psicologia": "Psicología", "Atletísmo": "Atletismo", "Vóleibol": "Vóleibol", "Nivelacion": "Nivelación",
    "acádemicas": "académicas", "epistémológicos": "epistemológicos", "Profesioonal": "Profesional", "Lingúistica": "Lingüística",
    "Sociolingüistica": "Sociolingüística", "Eufonia": "Eufonía", "Resoluciónde": "Resolución de", "ControlInterno": "Control Interno",
    "Tesis De Grado": "Tesis de Grado", ", 1 er Ciclo": "", ", 2º Ciclo": "", "Costos Para": "Costos para", "Metodología. de": "Metodología de",
    "Fisico Química": "Físico Química", "Maquinas": "Máquinas", "Auditorias": "Auditorías", "de Titulo": "de Título", "- Acción": "-Acción",
    "Investigación- ": "Investigación-", "macro- economía": "macroeconomía", " en nee.": " en NEE", " neep": " NEEP", " neet": " NEET", "de tic": "de TIC",
    "Fundamientos": "Fundamentos", "Riegos químicos": "Riesgos químicos", "alternarios": "alternativos", "IX menciones": "IX: menciones",
    "Proceso industriales": "Procesos industriales", "Práctica Pedagógica III Acercamiento": "Práctica Pedagógica III: Acercamiento",
    "Especialidades II Quirúrgicas": "Especialidades Quirúrgicas",  # the "II" is of the line above, a little lower
    "Invervención": "Intervención",
}
NO_SON = re.compile(r"\b(electiv[oa]s?|optativ[oa]s?)\b|^Asignaturas del [ÁA]mbito|^Formaci[oó]n (Pr[aá]ctica|Institucional)|^VIII Semestre:|^Examen de|^Menci[oó]n|^I$", re.I)


def palabras_de(pdf: Path) -> list[dict]:
    """The words of the page; the ones drawn twice, a hair apart, once."""
    crudo = subprocess.run(["pdftotext", "-bbox", "-l", "1", str(pdf), "-"], capture_output=True, text=True, errors="replace", timeout=60).stdout
    salida: list[dict] = []
    for x0, y0, x1, y1, t in re.findall(r'xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*?)</word>', crudo):
        p = {"x0": float(x0), "y": float(y0), "x1": float(x1), "alto": float(y1) - float(y0), "t": html.unescape(t)}
        if not any(q["t"] == p["t"] and abs(q["x0"] - p["x0"]) < 4 and abs(q["y"] - p["y"]) < 2 for q in salida):
            salida.append(p)
    return salida


def encabezados(palabras: list[dict]) -> list[dict]:
    salida = []
    for p in palabras:
        if p["t"].upper() not in ("SEMESTRE", "SEMESTRES"):
            continue
        medio = (p["x0"] + p["x1"]) / 2
        numero = [int(q["t"]) for q in palabras if q["t"].isdigit() and abs(q["y"] - p["y"]) < 4 and -5 <= q["x0"] - p["x1"] < 20]
        cerca = sorted((q for q in palabras if q["t"].upper() in ORDINALES and -4 < p["y"] - q["y"] < 16),
                       key=lambda q: min(abs((q["x0"] + q["x1"]) / 2 - medio), abs(p["x0"] - q["x1"])))
        numero = [n for n in numero if n > 1] or numero  # over an older "SEMESTRE 1" left hidden
        numero += [ORDINALES[q["t"].upper()] for q in cerca[:1]]
        if len(set(numero)) != 1:
            raise ValueError(f"semestre sin número en ({p['x0']:.0f}, {p['y']:.0f}): {numero}")
        salida.append({"n": numero[0], "x": (p["x0"] + p["x1"]) / 2, "y": p["y"], "fin": p["y"] + p["alto"]})
    unicos = {}
    for e in salida:
        unicos.setdefault(e["n"], e)
    if sorted(unicos) != list(range(1, len(unicos) + 1)):
        raise ValueError(f"semestres {sorted(unicos)}")
    return list(unicos.values())


def _nombres(renglones: list[tuple[float, float, str]], corte: float) -> list[str]:
    """The names of a column from its lines (y, height, text): a gap over `corte` heights starts another."""
    nombres: list[str] = []
    anterior = None
    for y, alto, texto in renglones:
        if anterior is not None and y - anterior <= corte * alto:
            nombres[-1] += " " + texto
        else:
            nombres.append(texto)
        anterior = y
    return nombres


def sin_plantilla(palabras: list[dict]) -> list[dict]:
    """Without the words of another grid left hidden under the last semester: "Electivo A*" to "D*", "Proyecto Titulación"."""
    marcas = {p["t"]: p for p in palabras if p["t"] in ("B*", "C*", "D*")}
    if len(marcas) < 3:
        return palabras
    b, d = marcas["B*"], marcas["D*"]
    ocultas = [("Electivo", b["y"] - 16.8)] + [("Electivo", m["y"]) for m in marcas.values()]
    ocultas += [("Proyecto", d["y"] + 14.5), ("Titulación", d["y"] + 21.5)]
    return [p for p in palabras if p["t"] not in marcas
            and not any(p["t"] == t and abs(p["y"] - y) < 1.5 and 10 < d["x0"] - p["x0"] < 30 for t, y in ocultas)]


def malla_de(palabras: list[dict], corte: float = 1.2) -> list[tuple[int, str]]:
    """(semester, subject as printed)."""
    palabras = sin_plantilla(palabras)
    cabezas = encabezados(palabras)
    centros = sorted({round(c["x"]) for c in cabezas})
    paso = min((b - a for a, b in zip(centros, centros[1:]) if b - a > 40), default=200)
    pie = min((p["y"] for p in palabras if PIE.search(p["t"]) and p["y"] > min(c["y"] for c in cabezas)), default=1e9)
    columnas = {}
    for c in sorted(cabezas, key=lambda c: c["n"]):
        abajo = min([d["y"] for d in cabezas if abs(d["x"] - c["x"]) < paso / 2 and d["y"] > c["y"] + 20] + [pie])
        # a word is of the column its line is centred on: words are chained into lines first
        dentro = sorted((p for p in palabras if c["fin"] - 1 < p["y"] < abajo - 1 and abs((p["x0"] + p["x1"]) / 2 - c["x"]) < paso * 0.55
                         and not re.fullmatch(r"(?i)semestres?", p["t"])), key=lambda p: (p["y"], p["x0"]))
        renglones: list[list[dict]] = []
        for p in dentro:
            if renglones and abs(renglones[-1][0]["y"] - p["y"]) < 2:
                renglones[-1].append(p)
            else:
                renglones.append([p])
        columnas[c["n"]] = [(r[0]["y"], r[0]["alto"], " ".join(p["t"] for p in sorted(r, key=lambda p: p["x0"]))) for r in renglones]
        if not renglones:
            raise ValueError(f"semestre {c['n']} vacío")
    malla: list[tuple[int, str]] = []
    for n, lineas in columnas.items():
        for materia in _nombres(lineas, corte):
            if malla and malla[-1][0] == n and re.search(r" (de|del|la|y|en)$", malla[-1][1]):  # a name set with a gap before its last word
                malla[-1] = (n, f"{malla[-1][1]} {materia}")
            else:
                malla.append((n, materia))
    return malla


def nombre(impreso: str) -> str:
    texto = " ".join((con_acentos(impreso) if impreso == impreso.upper() else impreso).split())
    for mal, bien in ERRATAS.items():
        texto = texto.replace(mal, bien)
    return texto


def main(destino: str, carpeta: Path) -> None:
    total = 0
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        for numero, carrera, url in json.loads((carpeta / "mallas.json").read_text()):
            programa = CARRERAS.get(numero) or TECNICAS.get(numero)
            if not programa:
                continue
            try:
                malla = [(s, nombre(m)) for s, m in malla_de(palabras_de(carpeta / f"{numero}.pdf"), CORTES.get(numero, 1.2)) if not NO_SON.search(m)]
            except ValueError as e:
                print(f"{numero} {carrera}: {e}")
                continue
            vistas = set()
            for semestre, materia in malla:
                if materia not in vistas:
                    vistas.add(materia)
                    escritor.writerow(["CHL", "77", programa, "tecnicatura" if numero in TECNICAS else "grado", (semestre + 1) // 2,
                                       f"semestre {semestre}", materia, url])
            total += len(vistas)
            print(f"{numero:5} {carrera[:60]:60} {len(vistas):4}")
    print(f"{total} filas")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
