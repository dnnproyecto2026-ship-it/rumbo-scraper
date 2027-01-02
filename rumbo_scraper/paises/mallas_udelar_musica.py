"""Uruguay: UdelaR's music degrees, copied from the tables of the 2005 plan, each semester added up against its printed total.

"+n" are the credits of a subject that goes on in the second semester of the same year. Electives (58 to 86 credits) and
special projects (8) are not subjects. "Licenciatura en Música" and "Licenciatura en Interpretación Musical" carry only what
their options have in common, because the registry does not say the option.

Usage: python -m rumbo_scraper.paises.mallas_udelar_musica OUT.tsv"""
import csv
import sys

from rumbo_scraper.paises import planes
from rumbo_scraper.paises.mallas_uruguay_copiadas import UDELAR, materias

URL = "https://www.artes.udelar.edu.uy/wp-content/uploads/2023/09/plan_2005_libro_naranja.pdf"

# (programme, credits of its named subjects, [block of each semester])
OPCIONES = [
    ("Licenciatura en Composición", 294, [
        "lectoescritura musical 8|lectura sobre el teclado 4|rítmica/métrica 3|introducción a la universidad 1|"
        "armonía 4|acústica 4|práctica coral 2|composición 8|práctica conjunto 6",
        "historia de la música 4|repertorio 2|instrumentación 6|+32",
        "lectoescritura musical 8|lectura sobre el teclado 4|historia de la música 4|repertorio 2|armonía 4|"
        "contrapunto 4|metodología de la investigación 4|composición 8|instrumentación 6",
        "músicas populares y tradicionales 4|+42",
        "lectoescritura musical 8|historia de la música 4|análisis 4|música y sociedad 4|composición 8|"
        "instrumentación 8|taller armonia 4|taller contrapunto 4",
        "composición y arreglos en música popular 8|+32",
        "análisis 4|composición 12",
        "seminario 4|+16"]),
    ("Licenciatura en Musicología", 266, [
        "lectoescritura musical 8|lectura sobre el teclado 4|rítmica/métrica 3|introducción a la universidad 1|"
        "armonía 4|acústica 4|práctica coral 2|introducción a la musicología 4|organología 4|práctica de conjunto 6",
        "historia de la música 4|repertorio 2|+32",
        "lectoescritura musical 8|lectura sobre el teclado 4|historia de la música 4|repertorio 2|armonía 4|"
        "contrapunto 4|metodología de la investigación 4|transcripción 4",
        "músicas populares y tradicionales 4|+26",
        "lectoescritura musical 8|historia de la música 4|análisis 4|música y sociedad 4|investigación 12|"
        "músicas populares y tradicionales 4",
        "+32",
        "análisis 4|investigación 18|músicas populares y tradicionales 4",
        "seminario 4|+26"]),
    ("Licenciatura en Dirección Orquestal", 266, [
        "lectoescritura musical 8|lectura sobre el teclado 4|rítmica/métrica 3|introducción a la universidad 1|"
        "armonía 4|acústica 4|práctica coral 2|dirección de orquesta 8|sensibilización corporal 1|"
        "práctica de conjunto 6",
        "historia de la música 4|repertorio 2|instrumentación 6|+33",
        "lectoescritura musical 8|lectura sobre el teclado 4|historia de la música 4|repertorio 2|armonía 4|"
        "contrapunto 4|metodología de la investigación 4|dirección de orquesta 8|instrumentación 6",
        "músicas populares y tradicionales 4|+42",
        "lectoescritura musical 8|historia de la música 4|análisis 4|música y sociedad 4|dirección de orquesta 8|"
        "instrumentación 8|dirección de coro 1",
        "+25",
        "análisis 4|dirección de orquesta 8",
        "seminario 4|+12"]),
    ("Licenciatura en Dirección Coral", 274, [
        "lectoescritura musical 8|lectura sobre el teclado 4|rítmica/métrica 3|introducción a la universidad 1|"
        "armonía 4|acústica 4|práctica coral 2|dirección de coro 8|sensibilización corporal 1|técnicas vocales 4",
        "historia de la música 4|repertorio 2|práctica de coro 4|+31",
        "lectoescritura musical 8|lectura sobre el teclado 4|historia de la música 4|repertorio 2|armonía 4|"
        "contrapunto 4|metodología de la investigación 4|dirección de coro 8|técnicas vocales 4|práctica de coro 4",
        "músicas populares y tradicionales 4|+42",
        "lectoescritura musical 8|historia de la música 4|análisis 4|música y sociedad 4|dirección de coro 8|"
        "práctica de coro 4|dirección de orquesta 1|arreglos corales 4",
        "+29",
        "análisis 4|dirección de coro 8|práctica de coro 4",
        "seminario 4|+16"]),
]
# common to "instrumentos" and "canto": 138 credits of common trunk, 18 of the degree's trunk (2 of them are choir practice, which
# each option names in its own way) and 15 of the graduation activity
INTERPRETACION = ("Licenciatura en Interpretación Musical", 138 + 18 - 2 + 15, [
    "lectoescritura musical 8|lectura sobre el teclado 4|rítmica/métrica 3|introducción a la universidad 1|armonía 4|acústica 4|"
    "seminario de interpretación 1|sensibilización corporal 1",
    "historia de la música 4|repertorio 2|+18",
    "lectoescritura musical 8|lectura sobre el teclado 4|historia de la música 4|repertorio 2|armonía 4|"
    "seminario de interpretación 1",
    "músicas populares y tradicionales 4|+19",
    "lectoescritura musical 8|historia de la música 4|contrapunto 4|análisis 4|práctica de conjunto 2|"
    "seminario de interpretación 1", "+23",
    "análisis 4|seminario de interpretación 1", "práctica de conjunto 2|actividad de graduación 15|+5"])


def leer(programa: str, declarados: float, semestres: list[str]) -> list[tuple]:
    leidos = [materias(b, True) for b in semestres]
    suma = sum(s for _, s in leidos)
    if suma != declarados:
        raise ValueError(f"{programa}: suma {suma} y declara {declarados}")
    return [("URY", UDELAR, programa, "grado", (k + 1) // 2, f"semestre {k}", n[0].upper() + n[1:], URL)
            for k, (nombres, _) in enumerate(leidos, 1) for n in nombres]


def filas() -> list[tuple]:
    opciones = [leer(*o) for o in OPCIONES]
    # what the four options of "Licenciatura en Música" share, in the same semester
    comunes = [f for f in opciones[0] if all(any(g[5:7] == f[5:7] for g in otra) for otra in opciones[1:])]
    salida = [f for o in opciones for f in o] + leer(*INTERPRETACION)
    return salida + [f[:2] + ("Licenciatura en Música",) + f[3:] for f in comunes]


def main() -> None:
    hechas = filas()
    with open(sys.argv[1], "w", newline="") as f:
        salida = csv.writer(f, delimiter="\t")
        salida.writerow(planes.COLUMNAS)
        salida.writerows(hechas)
    print(len(hechas), "filas")


if __name__ == "__main__":
    main()
