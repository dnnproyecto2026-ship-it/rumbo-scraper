"""Plans of the Universidad Católica Boliviana, Cochabamba (cba.ucb.edu.bo): a two-page brochure per career.

    python -m rumbo_scraper.paises.mallas_ucb_cba SALIDA.tsv

Each career's page links its brochure ("Descargar Brochure"), one on the site and the others on Google Drive: the user authorized
those fourteen on 2026-12-27, by their address, and no other file of Drive. A box per semester ("3er SEMESTRE") lists the subjects
with bullets, and the brochure says how many they are ("Nº de Asignaturas: 53"): a plan enters only if it has that many. The PDFs
the site itself calls "planes" are payment plans.
"""
from __future__ import annotations

import csv
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pdfplumber

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_pdf_peru import _bajar
from rumbo_scraper.paises.mallas_ucb import CODIGO

SEDE = "Cochabamba"
DRIVE = "https://drive.google.com/uc?export=download&id="
FOLLETOS = {
    "Administración de Empresas": DRIVE + "1HcLeM9ymVzUy8544o7i9rAoh0uM5EwDM",
    "Antropología": DRIVE + "1ecv9vdGKsKEajTDnJzomzKBjddX7IDaC",
    "Comunicación Social": DRIVE + "1kmhv2W-DE6Gq_S9a1w1GH0J3nYiUArZv",
    "Contaduría Pública": DRIVE + "1qLMz6eGZOv4TlV1TzEjHAdVwMwal_w5X",
    "Derecho": DRIVE + "1wagFIb8tYgzFPpoVlRerV7VYUAW0BHfK",
    "Filosofía y Letras": DRIVE + "1s8Q5uOAEotjFTKlJB9JLbHSw8JVX8p3A",
    "Ingeniería Ambiental": DRIVE + "10-pkDkgF7_T5p2c6RssUBs7P01Z5Plf1",
    "Ingeniería Civil": DRIVE + "1u5Y5niRwrfgaL5t_xoHZp3PTWutCA3Oj",
    "Ingeniería Comercial": DRIVE + "1cQmJ1Yz8Kkq5a_fODRLzha2SO17q12U7",
    "Ingeniería de Sistemas": DRIVE + "1Nf7sF76zbLwWfAK1poxE9aekbhMtIgY0",
    "Ingeniería Financiera": DRIVE + "1oVQw1iT0jzYvzp2wfpUE6Jom1Vg3-9ks",
    "Ingeniería Industrial": "https://cba.ucb.edu.bo/brochures/Ing-Industrial.pdf",
    "Ingeniería Mecatrónica": DRIVE + "1NgJAWfUuC0S3ZwlopzRPumDn56D86zQZ",
    "Ingeniería Química": DRIVE + "12OTJ10JhgeZHtgQVC5kG3t4_o3uRoc7w",
    "Psicología": DRIVE + "1roKl2Ua8nNPvRUjAZA9obZ2xG81_rlOP",
}


def semestres(palabras: list[dict]) -> dict[int, list[str]]:
    """{semester: subjects} from the words of the page; {} if the boxes are not semesters 1, 2, 3..."""
    cajas = []
    for p in palabras:
        if p["text"] == "SEMESTRE":
            n = [re.match(r"\d+", q["text"]) for q in palabras if abs(q["top"] - p["top"]) < 5 and 0 < p["x0"] - q["x0"] < 40]
            cajas += [(int(m[0]), p["x0"], p["top"]) for m in n if m]
    if len(cajas) < 6 or sorted(n for n, _, _ in cajas) != list(range(1, len(cajas) + 1)):
        return {}
    ciclos = {}
    for n, x, y in sorted(cajas):
        izquierda = min((p["x0"] for p in palabras if p["text"].startswith("•") and abs(p["x0"] - (x - 25)) < 14 and 0 < p["top"] - y < 60),
                        default=None)
        if izquierda is None:
            return {}
        piso = min([b for _, a, b in cajas if abs(a - x) < 40 and b > y + 5]
                   + [p["top"] for p in palabras if p["top"] > y and (
                       p["text"] in ("DATOS", "ÁREA") or p["text"] == "MINOR" and izquierda - 20 < p["x0"] < izquierda + 100)], default=y + 200)
        lineas: dict[int, list[dict]] = {}
        for p in palabras:
            if izquierda - 1 < p["x0"] < izquierda + 118 and y + 10 < p["top"] < piso - 6 and 7 < p["size"] < 8.7:
                lineas.setdefault(round(p["top"]), []).append(p)
        materias: list[str] = []
        for alto in sorted(lineas):
            texto = " ".join(p["text"] for p in sorted(lineas[alto], key=lambda p: p["x0"]))
            if texto.startswith("•"):
                materias.append(texto.lstrip("• "))
            elif materias:
                materias[-1] += " " + texto
        ciclos[n] = materias
    return ciclos


def _leer(tarea: tuple[str, str]) -> tuple[str, str, dict[int, list[str]], list[int]]:
    programa, url = tarea
    documento = _bajar(url)
    if documento is None or documento.suffix != ".pdf":
        return programa, url, {}, []
    with pdfplumber.open(documento) as pdf:
        for pagina in pdf.pages:
            ciclos = semestres(pagina.extract_words(x_tolerance=1.5, extra_attrs=["size"]))
            if ciclos:
                return programa, url, ciclos, [int(n) for n in re.findall(r"de Asignaturas:\s*(\d+)", pagina.extract_text() or "")]
    return programa, url, {}, []


def escribir(destino: Path) -> None:
    filas = []
    with ProcessPoolExecutor(4) as procesos:
        for programa, url, ciclos, total in procesos.map(_leer, FOLLETOS.items()):
            n = sum(map(len, ciclos.values()))
            bien = n in total
            print(f"{programa:28} {len(ciclos):2} semestres {n:3} materias, declara {total} {'' if bien else '-> afuera ' + str({s: len(m) for s, m in ciclos.items()})}")
            if bien:
                filas += [["BOL", CODIGO, programa, "grado", (s + 1) // 2, f"semestre {s}", m, url, "", SEDE]
                          for s, ms in sorted(ciclos.items()) for m in ms]
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow((*planes.COLUMNAS, "modalidad", "sede"))
        w.writerows(filas)
    print(f"{len(filas)} filas en {destino.name}")


if __name__ == "__main__":
    escribir(Path(sys.argv[1]))
