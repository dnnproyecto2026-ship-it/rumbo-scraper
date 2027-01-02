"""Plans of the Universidad del Norte (Paraguay), from the curriculum sheet of each career page.

The second page of the sheet has a block per year: its title ("1° AÑO", upwards, or "1ER. AÑO") and, at its right, the subjects, each after a
hyphen, in one or two columns. The electives, internships and the final work are left out.

    python -m rumbo_scraper.paises.mallas_uninorte_py FOLDER ADDRESSES.txt OUT.tsv

ADDRESSES has "norp/<file> <address>" per line, for the files of FOLDER.
"""

from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from pathlib import Path

INSTITUCION = "universidad-del-norte"
FUERA = re.compile(r"(?i)^(optativ[ao]|electiv[ao]|pasant[ií]a|tesis|tesina|trabajo (final|de grado|de conclusi[oó]n)|tutor[ií]a|internado|extensi[oó]n universitaria|requisitos?)\b")
# Sheet → programmes of the registry. Only the newest sheet of each career.
HOJAS = {
    "Plan_Curricular_2027_Administracion": ("Administración de Empresas", "Administración de Empresa", "Licenciatura en Administración de Empresas"),
    "Plan_Curricular_2027_Bioquimica_ACRED": ("Bioquímica",),
    "Plan_Curricular_2027_Derecho_ACRED": ("Derecho",),
    "Plan_Curricular_2027_Enfermeria_ACRED": ("Enfermería", "Licenciatura en Enfermería"),
    "Plan_Curricular_2027_Fisioterapia_ACRED": ("Fisioterapia y Kinesiología", "Licenciatura en Fisioterapia y Kinesiología"),
    "Plan_Curricular_2027_Ing._Comercial": ("Ingeniería Comercial",),
    "Plan_Curricular_2027_Nutricion_ACRED": ("Nutrición", "Licenciatura en Nutrición"),
    "Plan_Curricular_2027_Psciologia": ("Psicología", "Licenciatura en Psicología"),
    "Plan_Curricular_2027_Medicina_ACRED": ("Medicina",),
    "plan_curricular_2026_CIENCIAS_CONTABLES_OK": ("Ciencias Contables",),
    "plan_curricular_2026_ING._EN_INFORMATICA_ACRED_OK": ("Ingeniería en Informática", "Ingeniería Informática"),
    "plan_curricular_2026_MERCADOTECNIA": ("Mercadotecnia",),
    "plan_curricular_2026_ODONTOLOGIA": ("Odontología",),
    "plan_curricular_2026___COMERCIO_EXTERIOR_Y_RELACIONES_INTERNACIONALES": ("Comercio Exterior y Relaciones Internacionales",),
}


def materias(palabras: list[dict], cuerpo: float) -> list[tuple[int, str]]:
    """Year and name of each subject, from the pieces of text (x0, top, size, text) of the sheet."""
    # Middle of the title of each year: "1° AÑO" upwards (its figure is the lowest letter) or "1ER." over "AÑO".
    anios = []
    for p in palabras:
        if p["size"] > cuerpo + 1 and (m := re.fullmatch(r"([1-6])(?P<ordinal>(?:er|do|ro|to)\.?)?", p["text"].strip().lower())):
            anios.append((p["x0"], p["top"] + (15 if m["ordinal"] else -25), int(m[1])))
    renglones = sorted((p for p in palabras if abs(p["size"] - cuerpo) < 0.6), key=lambda p: (p["x0"], p["top"]))
    abiertas: list[dict] = []
    for p in renglones:
        texto = " ".join(p["text"].split())
        if texto.startswith("-"):
            abiertas.append({"x0": p["x0"], "top": p["top"], "fin": p["top"], "texto": texto.lstrip("- ")})
            continue
        previa = next((a for a in reversed(abiertas) if abs(a["x0"] - p["x0"]) < 8 and 0 < p["top"] - a["fin"] < 14), None)
        if previa:
            previa["texto"], previa["fin"] = f"{previa['texto']} {texto}", p["top"]
    salida = []
    for a in sorted(abiertas, key=lambda a: a["top"]):
        # The title of a year is at the left of its subjects, half way down the block.
        cerca = [(abs(y - a["top"]), y, a["x0"] - x, n) for x, y, n in anios if x < a["x0"]]
        if not cerca or min(cerca)[0] > 110:
            raise ValueError(a["texto"])
        # Two years side by side are at the same height: the one of the nearest column.
        alto = min(cerca)[1]
        anio = min((c for c in cerca if abs(c[1] - alto) < 15), key=lambda c: c[2])[3]
        if a["texto"] and not FUERA.match(a["texto"]):
            salida.append((anio, a["texto"].strip(" .")))
    return sorted(dict.fromkeys(salida), key=lambda s: s[0])


def main(argv: list[str]) -> int:
    import pdfplumber

    carpeta, direcciones, destino = argv
    urls = dict(linea.split() for linea in Path(direcciones).read_text(encoding="utf-8").splitlines())
    filas = []
    for hoja, programas in HOJAS.items():
        with pdfplumber.open(Path(carpeta) / f"{hoja}.pdf") as pdf:
            palabras = pdf.pages[1].extract_words(keep_blank_chars=True, x_tolerance=2, extra_attrs=["size"])
        try:
            letras = Counter()
            for p in palabras:
                if p["text"].strip().startswith("-"):
                    letras[round(p["size"], 1)] += 1
            plan = materias(palabras, letras.most_common(1)[0][0])
        except ValueError as error:
            print(hoja, "sin año:", error)
            continue
        print(hoja, len(plan), [sum(a == n for a, _ in plan) for n in range(1, 7)])
        for programa in programas:
            filas += [["PRY", INSTITUCION, programa, "grado", a, "", m, urls[f"norp/{hoja}.pdf"]] for a, m in plan]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        salida = csv.writer(fh, delimiter="\t", lineterminator="\n")
        salida.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        salida.writerows(filas)
    print(len(filas), "filas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
