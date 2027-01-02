"""Plans of the Universidad Peruana Los Andes (SUNEDU 37), from the "Malla Curricular" PDF each career's page links.

The grid has a row per cycle: a box with the number and then a box per subject; the tables of electives below have no number of cycle.
Not loaded: electives' slots, internships and thesis work.

    python -m rumbo_scraper.paises.mallas_upla_peru SALIDA.tsv
"""
from __future__ import annotations

import csv
import logging
import re
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_ciclos_peru import NO_SON, bajar
from rumbo_scraper.verificacion import plano

SITIO = "https://upla.edu.pe/"
FACULTADES = ("ciencias-administrativas-y-contables", "derecho-y-ciencias-politicas", "ciencias-de-la-salud", "medicina-humana", "ingenieria")
OTRO_NOMBRE = {  # address of the page -> name in SUNEDU's registry, when they are written differently
    "administracion-gestion-del-talento-humano": "Administración y Gestión del Talento Humano",
    "administracion-inteligencia-de-negocios": "Administración e Inteligencia de Negocios",
    "ingenieria-ambiental": "",  # the registry has "Ingeniería del Medio Ambiente y Desarrollo"
    "obstetricia-2": "Obstetricia", "veterinaria-y-zootecnia": "Medicina Veterinaria y Zootecnia",
}
MENCION = "Tecnología Médica, con Mención en la Especialidad de: "
for final, mencion in (("especialidad-de-optometria", "Optometría"), ("especialidad-de-radiologia", "Radiología"),
                       ("laboratorio-clinico-y-anatomia-patologica", "Laboratorio Clínico y Anatomía Patológica"),
                       ("terapia-fisica-y-de-rehabilitacion", "Terapia Física y Rehabilitación")):
    OTRO_NOMBRE["tecnologia-medica-" + final] = MENCION + mencion
NO = re.compile(r"(?i)^(taller|seminario) de tesis|^externado|^internado|^pr[aá]cti[cv]as? pre")


def celdas(numeros: list[dict], cajas: list[tuple], palabras: list[dict]) -> list[tuple[int, str]]:
    """(cycle, text of each box to the right of its number)."""
    filas = []
    for numero in sorted(numeros, key=lambda p: int(p["text"])):
        medio = (numero["top"] + numero["bottom"]) / 2
        fila = sorted({tuple(round(v) for v in c) for c in cajas if c[0] > numero["x1"] and c[1] < medio < c[3] and 40 < c[2] - c[0] < 200 and c[3] - c[1] < 80})
        for x0, arriba, x1, abajo in fila:
            dentro = [p for p in palabras if x0 - 1 <= (p["x0"] + p["x1"]) / 2 <= x1 + 1 and arriba - 1 <= (p["top"] + p["bottom"]) / 2 <= abajo + 1]
            texto = " ".join(p["text"] for p in sorted(dentro, key=lambda p: (round(p["top"] / 3), p["x0"])))
            texto = re.sub(r"([a-záéíóú])- (?=[a-záéíóú])", r"\1", texto)  # a word cut at the end of the line
            texto = texto[:1].upper() + texto[1:]
            if texto and (int(numero["text"]), texto) not in filas:
                filas.append((int(numero["text"]), texto))
    return filas


def leer(ruta: str) -> list[tuple[int, str]]:
    import pdfplumber

    logging.disable(logging.ERROR)
    with pdfplumber.open(ruta) as pdf:
        pagina = pdf.pages[-1]
        palabras = pagina.extract_words(extra_attrs=["size"])
        numeros = [p for p in palabras if re.fullmatch(r"\d\d", p["text"]) and p["size"] > 20]
        return celdas(numeros, [(r["x0"], r["top"], r["x1"], r["bottom"]) for r in pagina.rects], [p for p in palabras if p["size"] < 20])


def filas() -> list[list]:
    base = {}
    for linea in planes._psql("select programa, nivel, duracion_anios from paises_programas where pais = 'PER' and nivel = 'grado' "
                              "and codigo_institucion = '37';").splitlines():
        programa, nivel, anios = linea.split("\t")
        base[plano(programa)] = (programa, nivel, float(anios or 0))
    inicio = "".join(bajar(f"{SITIO}facultad-de-{f}/") for f in FACULTADES)
    enlaces = sorted({u.rstrip("/") + "/" for u in re.findall(r"https://upla\.edu\.pe/carrera/[a-z0-9-]+", inicio)})
    with ThreadPoolExecutor(3) as hilos:
        paginas = list(hilos.map(bajar, enlaces))
    documentos = {}
    for url, pagina in zip(enlaces, paginas):
        corta = url.split("/")[-2]
        nombre = next((v for k, v in OTRO_NOMBRE.items() if corta == k), corta.split("-upla-")[0].replace("-", " "))
        pdf = [u for u in sorted(set(re.findall(r"""https?://upla\.edu\.pe/[^"'\s)]+?\.pdf""", pagina))) if "MALLA" in u.split("/")[-1].upper()]
        if plano(nombre) in base and len(pdf) == 1:
            documentos[plano(nombre)] = pdf[0]
        else:
            print(f"{corta:60} {'no está en la base' if pdf else 'sin malla'}")
    with ThreadPoolExecutor(3) as hilos:
        rutas = [str(r) for r in hilos.map(planes.descargar, documentos.values())]
    with ProcessPoolExecutor(3) as procesos:
        leidas = dict(zip(documentos, procesos.map(leer, rutas)))
    salida = []
    for clave, url in documentos.items():
        (programa, nivel, anios), suyas, vistas = base[clave], [], set()
        ciclos = sorted({n for n, _ in leidas[clave]})
        for n, m in leidas[clave]:
            if not NO_SON.search(m) and not NO.search(m) and plano(m) not in vistas:
                vistas.add(plano(m))
                suyas.append(["PER", "37", programa, nivel, (n + 1) // 2, f"ciclo {n}", m, url])
        entera = ciclos == list(range(1, round(anios * 2) + 1))
        print(f"{programa[-55:]:55} leídas {len(leidas[clave]):3} quedan {len(suyas):3} {'' if entera else f'AFUERA: {len(ciclos)} ciclos y {anios} años'}")
        salida += suyas if entera else []
    return salida


if __name__ == "__main__":
    todas = filas()
    with open(sys.argv[1], "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS)
        w.writerows(todas)
    print(len(todas), "materias,", len({f[2] for f in todas}), "carreras")
