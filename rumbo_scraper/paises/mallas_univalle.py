"""Study plans of the Universidad Privada del Valle (Bolivia), from the "Plan de Estudios" PDF each faculty page links.

    python -m rumbo_scraper.paises.mallas_univalle CARPETA_DE_PDF SALIDA.tsv

Every row has name, code, weekly hours, semester hours and credits, and every semester a total: a semester is accepted only when
its rows, electives included, add up to that total. Electives, proofs of proficiency and mentions stay out."""
import csv
import re
import subprocess
import sys
from pathlib import Path

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.acentos import con_acentos

UNIVALLE = "universidad-privada-del-valle"
SUBIDAS = "https://www.univalle.edu/wp-content/uploads/"
# Document -> career of the registry. Interiors' sister, Diseño Gráfico, links Arquitectura's document by mistake.
CARRERAS = {
    "2026/01/ADMINISTRACION-DE-EMPRESAS.pdf": "Administración de Empresas",
    "2026/01/ARQUITECTURA.pdf": "Arquitectura y Urbanismo",
    "2025/12/BIOQUIMICA-Y-FARMACIA.pdf": "Bioquímica y Farmacia",
    "2026/01/DERECHO-Y-CIENCIAS-JURIDICAS.pdf": "Derecho y Ciencias Jurídicas",
    "2026/01/DISENO-DE-INTERIORES-Y-PAISAJISMO.pdf": "Diseño de Interiores y Paisajismo",
    "2025/12/ENFERMERIA.pdf": "Enfermería",
    "2025/12/FISIOTERAPIA-Y-KINESIOLOGIA.pdf": "Fisioterapia y Kinesiología",
    "2026/01/GASTRONOMIA.pdf": "Gastronomía",
    "2026/01/INGENIERIA-AERONAUTICA.pdf": "Ingeniería Aeronáutica",
    "2026/01/INGENIERIA-BIOMEDICA.pdf": "Ingeniería Biomédica",
    "2026/01/INGENIERIA-CIVIL.pdf": "Ingeniería Civil",
    "2026/01/INGENIERIA-COMERCIAL.pdf": "Ingeniería Comercial",
    "2026/01/INGENIERIA-DE-SISTEMAS-INFORMATICOS.pdf": "Ingeniería de Sistemas Informáticos",
    "2026/01/INGENIERIA-ELECTROMECANICA.pdf": "Ingeniería Electromecánica",
    "2026/01/INGENIERIA-ELECTRONICA.pdf": "Ingeniería Electrónica",
    "2026/01/INGENIERIA-EN-INDUSTRIAS-ALIMENTARIAS.pdf": "Ingeniería en Industrias Alimentarías",
    "2026/01/INGENIERIA-INDUSTRIAL.pdf": "Ingeniería Industrial",
    "2026/01/INGENIERIA-MECANICA-Y-AUTOMATIZACION-INDUSTRIAL.pdf": "Ingeniería Mecánica y de Automatización Industrial (Mecatrónica)",
    "2025/12/MEDICINA.pdf": "Medicina",
    "2025/12/ODONTOLOGIA.pdf": "Odontología",
    "2026/01/PSICOLOGIA.pdf": "Psicología",
}
FILA = re.compile(r"^(?P<nombre>.*?)\s*(?<![A-ZÁÉÍÓÚÑ])(?P<codigo>[A-ZÑ]{2,4}(?: A)?\s?\d{3,4})\s+(?:(?P<horas>\d+)\s+)?(?P<total>\d+)\s+(?P<creditos>\d+[,.]\d)")
BLOQUE = re.compile(r"^\s{0,12}(\d+)\s?(?:er|do|to|mo|vo|no)\.? (SEMESTRE|AÑO)\b")
TOTAL = re.compile(r"^\s*TOTAL\s+(\d+)\s+[\d.,]+\s+(\d+[,.]\d)")
FUERA = re.compile(r"^(ELECTIVA|SUFICIENCIA|ASIGNATURA DE MENCI[ÓO]N)\b", re.I)


# What the documents misprint, as it should read. The verifier does not find these in the source: the user accepts them.
ERRATAS = {"Compontentes": "Componentes", "Mcrobiología": "Microbiología", "Microbología": "Microbiología", "artifical": "artificial",
           "culinaros": "culinarios", "especilidades": "especialidades", "oleginosas": "oleaginosas", "intepretación": "interpretación",
           "derecho reales": "derechos reales", "terapeútica": "terapéutica"}


def corregir(nombre: str) -> str:
    for mal, bien in ERRATAS.items():
        nombre = nombre.replace(mal, bien)
    return nombre


def leer(texto: str) -> list[tuple[str, int, str]]:
    """("SEMESTRE" or "AÑO", number, name as printed) of every row. Each block must add up to its total, by weekly hours or by
    credits (one document misprints the hours), and no row may fall outside a block."""
    filas, bloque, horas, creditos, sueltas = [], None, 0, 0.0, []
    abierta = None  # row whose name started on the line above and may go on below
    for linea in texto.replace("\f", "\n").splitlines():
        if not linea.strip():
            continue
        if m := BLOQUE.match(linea):
            if bloque:
                raise ValueError(f"{bloque} sin total")
            bloque, horas, creditos, sueltas, abierta = (m[2], int(m[1])), 0, 0.0, [], None
            continue
        if m := TOTAL.match(linea):
            if bloque and int(m[1]) != horas and abs(float(m[2].replace(",", ".")) - creditos) > 0.15:
                raise ValueError(f"{bloque}: las filas suman {horas} horas y {creditos:.1f} créditos; el total dice {m[1]} y {m[2]}")
            if sueltas:
                raise ValueError(f"{bloque}: texto sin fila {sueltas}")
            bloque, abierta = None, None
            continue
        if m := FILA.match(linea):
            if not bloque:
                raise ValueError(f"fila fuera de bloque: {linea.strip()[:60]}")
            nombre, columna = m["nombre"].strip(), m.start("codigo")
            horas, creditos = horas + int(m["horas"] or 0), creditos + float(m["creditos"].replace(",", "."))
            fila = [*bloque, nombre]
            if not nombre:
                if not sueltas and m["codigo"].startswith("SUF"):
                    abierta = ([0, 0, ""], columna)  # its name may go on below
                    continue
                if not sueltas:
                    raise ValueError(f"{bloque}: {m['codigo']} sin nombre")
                fila[2], sueltas, abierta = " ".join(sueltas), [], (fila, columna)
            elif sueltas:
                raise ValueError(f"{bloque}: texto sin fila {sueltas}")
            else:
                abierta = None
            filas.append(fila)
            continue
        if bloque and len(linea) - len(linea.lstrip()) < 12:  # the requirements column wraps too, far to the right
            if FUERA.match(linea.strip()):  # a proof of proficiency without hours
                continue
            suelta = " ".join(t for k, t in enumerate(re.split(r"\s{3,}", linea.strip()))
                              if not re.match(r"(aprobar|semestre)\b", t, re.I) and not (k and re.search(r"\d", t)))
            if abierta:
                abierta[0][2] += " " + suelta
                abierta = None
            else:
                sueltas.append(suelta)
    if bloque:
        raise ValueError(f"{bloque} sin total")
    return [(t, n, re.sub(r",(?=\S)", ", ", " ".join(nombre.replace("*", " ").split()))) for t, n, nombre in filas]


def main() -> None:
    carpeta, salida, vistas = Path(sys.argv[1]), [], 0
    for ruta, programa in CARRERAS.items():
        texto = subprocess.run(["pdftotext", "-layout", str(carpeta / ruta.rsplit("/", 1)[1]), "-"], capture_output=True, text=True, check=True).stdout
        try:
            filas = leer(texto)
            nombres = [(numero if tipo == "AÑO" else (numero + 1) // 2, "" if tipo == "AÑO" else f"semestre {numero}", corregir(con_acentos(n)))
                       for tipo, numero, n in filas if not FUERA.match(n)]
            repetidas = {n for *_, n in nombres if sum(n == o for *_, o in nombres) > 1}
            if repetidas:
                raise ValueError(f"repetidas: {sorted(repetidas)}")
            anios = {anio for anio, *_ in nombres}
            if anios != set(range(1, max(anios) + 1)):
                raise ValueError(f"años {sorted(anios)}")
        except ValueError as error:
            print(f"{programa}: NO. {error}")
            continue
        print(f"{programa}: {len(nombres)} materias en {max(anios)} años")
        salida += [("BOL", UNIVALLE, programa, "grado", anio, periodo, n, SUBIDAS + ruta) for anio, periodo, n in nombres]
        vistas += 1
    with open(sys.argv[2], "w", newline="") as f:
        escritor = csv.writer(f, delimiter="\t")
        escritor.writerow(planes.COLUMNAS)
        escritor.writerows(salida)
    print(len(salida), "filas,", vistas, "programas")


if __name__ == "__main__":
    main()
