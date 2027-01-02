"""Universidad del Alba (Chile, code 9): the grid of each career's Malla_<career>.pdf (udalba.cl/pregrado/<career>).

    python -m rumbo_scraper.paises.mallas_udalba SALIDA.tsv CARPETA     (CARPETA: the PDFs and mapa.txt, "<career> <address>" per line)

The letters are drawn as curves, so the coloured boxes are found in the PDF and each one is read by OCR. What OCR read is kept in <name>.json.
"""

import csv
import io
import json
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

CODIGO = "9"
PUNTOS = 400
NO_SON = re.compile(r"^electu?iv|^optativ", re.I)
# Misprints of the grids, and the name the foot of Enfermería's grid gives in full.
ERRATAS = {"Matrerno": "Materno", "Fiosiología": "Fisiología",
           "Enf. en Med. Comp. y Prácticas de Bienestar en Salud*": "Enfermería en Medicinas Complementarias y Prácticas de Bienestar en Salud"}
CARRERAS = {c: c.replace("-", " ").upper() for c in (
    "agronomia derecho enfermeria ingenieria-civil-en-minas ingenieria-civil-industrial kinesiologia medicina-veterinaria medicina nutricion-y-dietetica "
    "psicologia terapia-ocupacional").split()}


def ocr(recorte, puntos: int = PUNTOS) -> str:
    from PIL import ImageOps

    gris = ImageOps.expand(ImageOps.autocontrast(recorte.convert("L")), 30, fill=255)
    salida = io.BytesIO()
    gris.save(salida, "PNG")
    texto = subprocess.run(["tesseract", "-", "-", "-l", "spa", "--psm", "6", "--dpi", str(puntos)], input=salida.getvalue(), capture_output=True, timeout=60,
                           env={"OMP_THREAD_LIMIT": "1", "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"}).stdout.decode()
    return " ".join(texto.split())


def nombre(leido: str) -> str:
    """OCR writes the numerals with any upright stroke: "Cirugía Il", "Derecho Penal !11", "Física |"."""
    texto = re.sub(r" ([Il1|!]{1,3})(?=$|:| \()", lambda m: " " + "I" * len(m[1]), leido)
    texto = re.sub(r"\s*\((?:MI|Plan Común)\)$", "", texto)
    for mal, bien in ERRATAS.items():
        texto = texto.replace(mal, bien)
    return texto.strip()


def leer(documento: Path) -> list[tuple[int, float, str]]:
    """(semester, height, text) of every box of the grid."""
    import pdfplumber
    from PIL import Image

    guardada = documento.with_suffix(".json")
    if guardada.exists():
        return [tuple(f) for f in json.loads(guardada.read_text())]
    with pdfplumber.open(documento) as pdf:
        n = len(pdf.pages)
        pagina = pdf.pages[-1]
        cajas = sorted({(round(r["x0"]), round(r["top"]), round(r["x1"]), round(r["bottom"])) for r in pagina.rects + pagina.curves
                        if 40 < r["x1"] - r["x0"] < 110 and 17 < r["bottom"] - r["top"] < 40 and r.get("fill") and len(r["non_stroking_color"] or ()) == 3
                        and max(r["non_stroking_color"]) - min(r["non_stroking_color"]) > 0.2})
        franjas = [r for r in pagina.rects + pagina.curves if r["x1"] - r["x0"] > 500 and r.get("fill") and len(r["non_stroking_color"] or ()) == 3 and max(r["non_stroking_color"]) < 0.35]
    if not cajas or not franjas:
        raise ValueError("no boxes")
    crudo = subprocess.run(["pdftoppm", "-r", str(PUNTOS), "-f", str(n), "-l", str(n), "-png", str(documento)], capture_output=True, timeout=120).stdout
    imagen = Image.open(io.BytesIO(crudo)).convert("RGB")
    e = PUNTOS / 72
    izquierdas = []
    for x0, *_ in cajas:
        if not izquierdas or x0 - izquierdas[-1] > 20:
            izquierdas.append(x0)
    ancho = min(b - a for a, b in zip(izquierdas, izquierdas[1:]))
    # The dark band holds "Semestre 1"… over each column: the number is read, not counted, to notice a column without boxes.
    franja = max(franjas, key=lambda r: r["x1"] - r["x0"])
    materias = []
    for x0, arriba, x1, abajo in cajas:
        k = min(range(len(izquierdas)), key=lambda i: abs(izquierdas[i] - x0))
        semestre = round((izquierdas[k] - franja["x0"]) / ancho) + 1
        materias.append((semestre, arriba, ocr(imagen.crop((round((x0 + 1) * e), round((arriba + 1) * e), round((x1 - 1) * e), round((abajo - 1) * e))))))
    guardada.write_text(json.dumps(materias, ensure_ascii=False))
    return materias


def intento(documento: Path):
    try:
        return leer(documento)
    except Exception as e:  # the career is left out and said
        return f"{type(e).__name__} {e}"


def main(destino: str, carpeta: Path) -> None:
    mapa = {l.split()[0]: l.split()[-1] for l in (carpeta / "mapa.txt").read_text().splitlines() if len(l.split()) > 1}
    carreras = [c for c in CARRERAS if c in mapa and (carpeta / mapa[c].rsplit("/", 1)[1]).exists()]
    with ProcessPoolExecutor(4) as ex:
        leidas = list(ex.map(intento, [carpeta / mapa[c].rsplit("/", 1)[1] for c in carreras]))
    filas = []
    for carrera, materias in zip(carreras, leidas):
        if isinstance(materias, str):
            print(f"{carrera}: {materias}")
            continue
        semestres = [s for s, *_ in materias]
        print(f"{carrera:28} {len(materias)} cajas, semestres {sorted(set(semestres))}")
        for semestre, _, texto in sorted(materias):
            texto = nombre(texto)
            if texto and not NO_SON.search(texto):
                filas.append(["CHL", CODIGO, CARRERAS[carrera], "grado", (semestre + 1) // 2, f"semestre {semestre}", texto, mapa[carrera]])
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        escritor.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
