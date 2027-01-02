"""IP Los Leones (Chile, code 155): the "…-Malla-2026.pdf" grids its career pages (ipleones.cl/carreras/<career>/) link, in terms called "Avance" (three a year).

    python -m rumbo_scraper.paises.mallas_losleones SALIDA.tsv CARPETA     (CARPETA: the PDFs and mapa.txt, "<career> <addresses>" per line)

The text has its letters spaced out ("REL ACIONES L ABORALES"), so the letters are the PDF's and the spaces are where OCR sees them in the box.
The technical careers' grids are blurred pictures and are not read; Minería's has other boxes.
"""

import csv
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from pathlib import Path

from rumbo_scraper.paises.mallas_recuadros import cajas_con_texto
from rumbo_scraper.paises.mallas_udalba import PUNTOS, ocr
from rumbo_scraper.paises.mallas_uta import palabras_de

CODIGO = "155"
PROGRAMAS = {
    "construccion-civil": "CONSTRUCCION CIVIL", "contador-auditor": "CONTADOR AUDITOR",
    "ingenieria-en-administracion-de-negocios-y-gestion-comercial": "INGENIERIA EN ADMINISTRACION DE NEGOCIOS Y GESTION COMERCIAL",
    "ingenieria-en-informatica-y-ciberseguridad": "INGENIERIA EN INFORMATICA Y CIBER SEGURIDAD",
    "naturopatia-y-terapias-naturales": "NATUROPATIA Y TERAPIAS NATURALES", "servicio-social": "SERVICIO SOCIAL",
}


def base(texto: str) -> str:
    return re.sub(r"[L1|!]", "I", unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode().upper())


def con_espacios(letras: str, leido: str) -> str | None:
    """The PDF's letters with OCR's spaces; None when they are not the same name."""
    letras = "".join(letras.split())
    junto = "".join(leido.split())
    resto = letras[len(junto):]
    if base(letras[:len(junto)]) != base(junto) or not re.fullmatch(r"I{0,3}", resto):
        return None
    salida, i = [], 0
    for palabra in leido.split():
        salida.append(letras[i:i + len(palabra)])
        i += len(palabra)
    return " ".join(salida + [resto] * bool(resto))


def leer(documento: Path) -> list[tuple[int, int, str, str]]:
    """(term, height, letters of the PDF, what OCR reads)."""
    import pdfplumber
    from PIL import Image

    crudo = subprocess.run(["pdftoppm", "-r", str(PUNTOS), "-singlefile", "-png", str(documento)], capture_output=True, timeout=120).stdout
    imagen, e = Image.open(BytesIO(crudo)).convert("RGB"), PUNTOS / 72
    with pdfplumber.open(documento) as pdf:
        pagina = pdf.pages[0]
        cajas = cajas_con_texto([p for p in palabras_de(documento)[0] if p["upright"]], pagina.rects + pagina.curves)
    avances = [(int(m[1]), (x0 + x1) / 2, b) for x0, x1, _, b, t in cajas if (m := re.fullmatch(r"AVANCES?(\d+)", "".join(t.split())))]
    materias = []
    for x0, x1, a, b, texto in cajas:
        if 45 < x1 - x0 < 75 and 28 < b - a < 48 and a > avances[0][2]:
            n = min(avances, key=lambda v: abs(v[1] - (x0 + x1) / 2))[0]
            materias.append((n, round(a), texto, ocr(imagen.crop([round(v * e) for v in (x0 + 0.8, a + 0.8, x1 - 0.8, b - 0.8)]))))
    return sorted(materias)


def main(destino: str, carpeta: Path) -> None:
    mapa = {}
    for linea in (carpeta / "mapa.txt").read_text().splitlines():
        carrera, *urls = linea.split()
        if carrera in PROGRAMAS:
            mapa[carrera] = next(u for u in urls if "Brochure" not in u)
    with ProcessPoolExecutor(4) as ex:
        leidas = list(ex.map(leer, [carpeta / u.rsplit("/", 1)[1] for u in mapa.values()]))
    filas, mal = [], []
    for (carrera, url), materias in zip(mapa.items(), leidas):
        print(f"{PROGRAMAS[carrera]:62} {len(materias)} materias, avances {sorted({m[0] for m in materias})}")
        for avance, _, letras, leido in materias:
            nombre = con_espacios(letras, re.sub(r"\bOT$", "IOT", leido))  # OCR drops this I
            if nombre is None:
                mal.append(f"{carrera}: {letras!r} is not {leido!r}")
                continue
            filas.append(["CHL", CODIGO, PROGRAMAS[carrera], "grado", (avance + 2) // 3, f"avance {avance}", nombre, url])
    if mal:
        raise ValueError("\n".join(mal))
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        escritor.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
