"""Plans of the Universidad Nacional de Frontera (Sullana, Peru), from the "Malla Curricular" PDFs of its transparency page (archivos.unf.edu.pe).

The first page is a drawn grid: ten columns "CICLO I" to "CICLO X" of boxes, one course per box, read box by box.
Not loaded: electives (Ingeniería Económica draws them as boxes too; its second page lists them), internships and thesis work. Administración is
read from the coded table of its next pages: its grid mixes the electives with the rest and puts two courses in some boxes, and there the
code says the cycle and whether the course is elective ("A10250" cycle 2, "A105E2" elective of cycle 5).

    python -m rumbo_scraper.paises.mallas_unf SALIDA.tsv
"""
from __future__ import annotations

import csv
import itertools
import re
import sys
import unicodedata

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_transparencia_peru import ROMANOS, materias
from rumbo_scraper.paises.mallas_uch import _dentro, nombre, paginas

CODIGO = "106"
MALLA = "https://archivos.unf.edu.pe/uploads/sysgear/Facultades/MallasCurriculares/{}.pdf"
CARRERAS = {
    "Administración Hotelera y de Turismo": "Malla_Curricular_Administracin_Hotelera_y_de_Turismo",
    "Contabilidad": "MALLA_CURRICULAR_CONTABILIDAD",
    "Derecho": "MALLA_CURRICULAR_DERECHO",
    "Educación Inicial": "MALLA_CURRICULAR_EDUCACIN_INICIAL",
    "Educación Primaria": "MALLA_CURRICULAR_EDUCACIN_PRIMARIA",
    "Ingeniería Ambiental": "Malla_Curricular_Ingeniera_Ambiental",
    "Ingeniería de Industrias Alimentarias": "Malla_curricular_Ingenieria_de_Industrias",
    "Ingeniería Económica": "Malla_Curricular",
    "Ingeniería en Biotecnología": "Malla_Curricular_Ingeniera_en_Biotecnologia",
    "Ingeniería Forestal": "Malla_Curricular_Ingeniera_Forestal",
}
ELECTIVAS = {"Ingeniería Económica": set("""
Calentamiento global
Economía del medio ambiente
Economía pública
Geografía económica
Geopolítica
Gestión de riesgos
Globalización
Integración Latinoamericana
Planificación regional
Tópicos de progreso tecnológico
Tratados de libre comercio
""".strip().splitlines())}
PRACTICA = re.compile(r"(?i)^ppp\b")


def por_codigo(texto: str) -> list[tuple[int, str]]:
    """The compulsory courses of Administración's table, by their code."""
    hallados = {codigo: (int(codigo[2:4]), re.sub(r" i$", " I", " ".join(curso.split())))
                for codigo, curso in re.findall(r"\b(A1[01]\d\d0) +(\S+(?: \S+)*)", unicodedata.normalize("NFKC", texto))}
    return [hallados[c] for c in sorted(hallados)]


def leer(palabras: list[dict], dibujos: list[tuple]) -> tuple[list[tuple[int, str]], list[str]]:
    """Courses of the grid, and the words between the headings and the last box that no box holds."""
    titulos = [((a["x0"] + b["x1"]) / 2, a["bottom"], ROMANOS[b["text"]]) for a in palabras if a["text"] == "CICLO"
               for b in palabras if b["text"] in ROMANOS and abs(b["top"] - a["top"]) < 4 and 0 <= b["x0"] - a["x1"] < 12]
    cajas: list[tuple] = []
    for d in dibujos:
        if 80 < d[2] - d[0] < 152 and 24 < d[3] - d[1] < 56 and not any(abs(d[0] - c[0]) < 6 and abs(d[1] - c[1]) < 6 for c in cajas):
            cajas.append(d)
    cursos, dentro = [], set()
    for caja in sorted(cajas, key=lambda c: (c[0], c[1])):
        suyas = [p for p in palabras if _dentro(p, caja)]
        dentro |= {id(p) for p in suyas}
        if suyas and titulos:
            cursos.append((min(titulos, key=lambda t: abs(t[0] - (caja[0] + caja[2]) / 2))[2], nombre(suyas, "")))
    desde, hasta = max((t[1] for t in titulos), default=0), max((c[3] for c in cajas), default=0)
    sueltas = [p["text"] for p in palabras if id(p) not in dentro and desde < p["top"] < hasta and not re.fullmatch(r"\d*\s*(cr[eé]ditos)?", p["text"], re.I)]
    return sorted(cursos, key=lambda c: c[0]), sueltas


def main(destino: str) -> None:
    with open(destino, "w", encoding="utf-8", newline="") as salida:
        w = csv.writer(salida, delimiter="\t", lineterminator="\n")
        w.writerow(planes.COLUMNAS[:8])
        vistos: dict[tuple, str] = {}
        administracion = MALLA.format("MALLA_CURRICULAR_ADMINISTRACIN")
        quedan = materias(por_codigo(planes.texto_escrito(planes.descargar(administracion))))
        if {c for c, _ in quedan} != set(range(1, 10)):  # the tenth cycle is thesis and internship
            raise SystemExit(f"Administración: ciclos {sorted({c for c, _ in quedan})}")
        w.writerows(["PER", CODIGO, "Administración", "grado", (c + 1) // 2, f"ciclo {c}", n, administracion] for c, n in quedan)
        print(f"Administración: {len(quedan)} materias, por código")
        for programa, archivo in CARRERAS.items():
            url = MALLA.format(archivo)
            cursos, sueltas = leer(*next(itertools.islice(paginas(planes.descargar(url)), 1)))
            if {c for c, _ in cursos} != set(range(1, 11)) or sueltas:
                print(f"{programa}: {len(cursos)} cajas, palabras fuera de ellas: {' '.join(sueltas)[:200]}; no se carga", file=sys.stderr)
                continue
            quedan = [(c, (n[:1].upper() + n[1:]).replace("infanti l", "infantil")) for c, n in materias([c for c in cursos if c[1] not in ELECTIVAS.get(programa, ())])
                      if not PRACTICA.match(n)]
            if (gemela := vistos.setdefault(tuple(quedan), programa)) != programa:
                raise SystemExit(f"{programa} trae el mismo plan que {gemela}")
            w.writerows(["PER", CODIGO, programa, "grado", (c + 1) // 2, f"ciclo {c}", n, url] for c, n in quedan)
            print(f"{programa}: {len(cursos)} cajas, {len(quedan)} materias")


if __name__ == "__main__":
    main(sys.argv[1])
