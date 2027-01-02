"""Bolivia: Escuela Militar de Ingeniería, from the interactive grid of each career's page (`malla9Semestres`, "Estudiantes
nuevos", plan 2027-2030: nine semesters). A career enters only if every campus that teaches it prints the same grid.

Usage: python -m rumbo_scraper.paises.mallas_emi OUT.tsv"""
import csv
import re
import sys

from rumbo_scraper.paises import planes

CODIGO = "escuela-militar-de-ingenieria-mariscal-antonio-jose-de-sucre"
EMI = "https://www.emi.edu.bo/"
CARRERAS = {
    "Ingeniería Agroindustrial": ["cbba-ingenieria-agroindustrial"],
    "Ingeniería Agronómica": ["scz-ingenieria-agronomica"],
    "Ingeniería Ambiental": ["lp-ingenieria-ambiental"],
    "Ingeniería Civil": ["lp-ingenieria-civil", "cbba-ingenieria-civil", "scz-ingenieria-civil", "rib-ingenieria-civil",
                         "trop-ingenieria-civil"],
    "Ingeniería Comercial": ["lp-ingenieria-comercial", "cbba-ingenieria-comercial", "scz-ingenieria-comercial",
                             "rib-ingenieria-comercial", "trop-ingenieria-comercial"],
    "Ingeniería de Sistemas": ["lp-ingenieria-sistemas", "cbba-ingenieria-sistemas", "scz-ingenieria-sistemas",
                               "rib-ingeniera-sistemas", "trop-ingenieria-sistemas"],
    "Ingeniería en Sistemas Electrónicos": ["lp-ingenieria-sistemas-electronicos", "cbba-ingenieria-sistemas-electronicos",
                                            "scz-ingenieria-sistemas-electronicos"],
    "Ingeniería en Telecomunicaciones": ["lp-ingenieria-telecomunicaciones"],
    "Ingeniería Financiera": ["lp-ingenieria-financiera"],
    "Ingeniería Geográfica": ["lp-ingenieria-geografica"],
    "Ingeniería Industrial": ["lp-ingenieria-industrial", "scz-ingenieria-industrial", "rib-ingenieria-industrial"],
    "Ingeniería Mecatrónica": ["lp-ingenieria-mecatronica", "scz-ingenieria-mecatronica"],
}


def malla(pagina: str) -> list[list[str]]:
    """The subjects of each semester of the new students' grid."""
    inicio = re.search(r"const malla9Semestres\s*=\s*\[", pagina)
    if not inicio:
        raise ValueError("la página no trae la malla de ingresantes")
    semestres, hondo, desde = [], 0, 0
    for i in range(inicio.end(), len(pagina)):
        if pagina[i] == "[":
            hondo += 1
            if hondo == 1:
                desde = i
        elif pagina[i] == "]":
            hondo -= 1
            if hondo < 0:
                break
            if hondo == 0:
                semestres.append(re.findall(r'name:\s*"([^"]+)"', pagina[desde:i]))
    return semestres


def leer(programa: str, paginas: list[tuple[str, str]]) -> list[tuple]:
    mallas = [malla(p) for _, p in paginas]
    plana = [[" ".join(n.lower().split()) for s in m for n in s] for m in mallas]
    if any(p != plana[0] for p in plana):
        raise ValueError(f"{programa}: la malla cambia entre sedes")
    if len(mallas[0]) != 9 or not all(mallas[0]):
        raise ValueError(f"{programa}: {len(mallas[0])} semestres")
    salida = [("BOL", CODIGO, programa, "grado", (k + 1) // 2, f"semestre {k}", " ".join(n.split()), paginas[0][0])
              for k, nombres in enumerate(mallas[0], 1) for n in nombres if not re.match(r"(?i)(materia )?(electiva|optativa)\b", n)]
    if len({f[6].lower() for f in salida}) != len(salida):
        raise ValueError(f"{programa}: materias repetidas")
    return salida


def filas() -> list[tuple]:
    salida = []
    for programa, slugs in CARRERAS.items():
        try:
            salida += leer(programa, [(EMI + s, planes.descargar(EMI + s).read_text("utf-8")) for s in slugs])
        except ValueError as error:
            print("afuera:", error, file=sys.stderr)
    return salida


def main() -> None:
    hechas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(hechas)
    print(len(hechas), "filas,", len({f[2] for f in hechas}), "programas")


if __name__ == "__main__":
    main()
