"""Plans of studies of the Universidad de Playa Ancha (Chile), from the grid each career's page on www.upla.cl/admision links ("…-malla-curricular.pdf").

The PDF is a picture: under the blue headings "Semestre 1"… stands one coloured box per subject on a white panel. The boxes are found by their
colour, their text is read by OCR. The two wide boxes at the foot ("Derechos humanos, género e inclusión", "Ciudadanía y responsabilidad
social") may be taken in any of several semesters, so they belong to none and are not rows; "Sello UPLA" and "Formación Complementaria" are slots.

    python -m rumbo_scraper.paises.mallas_upla SALIDA.tsv CARPETA     # CARPETA: <career's address>.html and .pdf, as downloaded
"""
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

CODIGO = "83"
PUNTOS = 172  # the picture's own resolution; each box is read at twice it
E = PUNTOS / 86  # the boxes are looked for in a copy at 86 dpi
NO_SON = re.compile(r"\belectiv[oa]s?\b|\boptativ[oa]s?\b|formaci[oó]n complementaria|^(curso )?sellos? upla|^articulaci[oó]n (de )?postgrado|^menci[oó]n ", re.I)

# The end of the page's address -> the programme as the registry names it.
CARRERAS = {
    "arquitectura": "ARQUITECTURA",
    "dibujante-proyectista": "DIBUJANTE PROYECTISTA",
    "diseno": "DISEÑO",
    "licenciatura-en-arte": "LICENCIATURA EN ARTE",
    "pedagogia-en-artes-visuales": "PEDAGOGIA EN ARTES VISUALES CON MENCION EN PATRIMONIO",
    "pedagogia-en-educacion-musical": "PEDAGOGIA EN EDUCACION MUSICAL",
    "teatro": "TEATRO",
    "tecnologia-en-deportes-y-recreacion": "TECNOLOGIA EN DEPORTE Y RECREACION",
    "pedagogia-en-educacion-fisica-2": "PEDAGOGIA EN EDUCACION FISICA",
    "enfermeria": "ENFERMERIA, LICENCIATURA EN ENFERMERIA",
    "fonoaudiologia": "FONOAUDIOLOGIA",
    "kinesiologia": "KINESIOLOGIA",
    "terapia-ocupacional": "TERAPIA OCUPACIONAL",
    "educacion-parvularia": "EDUCACION PARVULARIA",
    "pedagogia-en-educacion-basica": "PEDAGOGIA EN EDUCACION BASICA",
    "pedagogia-en-educacion-especial": "PEDAGOGIA EN EDUCACION DIFERENCIAL",
    "bioquimica": "BIOQUIMICA",
    "geografia": "GEOGRAFIA",
    "pedagogia-en-biologia-y-ciencias": "PEDAGOGIA EN BIOLOGIA Y CIENCIAS",
    "pedagogia-en-fisica": "PEDAGOGIA EN FISICA CON MENCION EN EDUCACION ASTRONOMICA",
    "pedagogia-en-matematica-valparaiso": "PEDAGOGIA EN MATEMATICA",
    "bibliotecologia": "BIBLIOTECOLOGIA",
    "derecho": "DERECHO LICENCIATURA EN CIENCIAS JURIDICAS Y SOCIALES BACHILLERATO EN CIENCIAS SOCIALES",
    "periodismo": "PERIODISMO",
    "psicologia": "PSICOLOGIA",
    "sociologia": "SOCIOLOGIA",
    "administracion-turistica-multilingue": "ADMINISTRACION TURISTICA MULTILINGÜE",
    "pedagogia-en-filosofia": "PEDAGOGIA EN FILOSOFIA",
    "pedagogia-en-historia-y-geografia": "PEDAGOGIA EN HISTORIA Y GEOGRAFIA",
    "pedagogia-en-ingles-valparaiso": "PEDAGOGIA EN INGLES",
    "pedagogia-en-lengua-y-literatura": "PEDAGOGIA EN CASTELLANO",
    "traduccion-e-interpretacion-ingles-espanol": "TRADUCCION E INTERPRETACION INGLES-ESPAÑOL",
    "ingenieria-civil-ambiental": "INGENIERIA CIVIL AMBIENTAL",
    "ingenieria-civil-industrial": "INGENIERIA CIVIL INDUSTRIAL",
    "ingenieria-civil-informatica": "INGENIERIA CIVIL INFORMATICA LICENCIATURA EN CIENCIAS DE LA INGENIERIA BACHILLERATO EN INGENIERIA",
    "ingenieria-comercial": "INGENIERIA COMERCIAL LICENCIATURA EN CIENCIAS DE LA ADMINISTRACION BACHILLERATO EN ADMINISTRACION",
    "ingenieria-en-informatica-san-felipe": "INGENIERIA EN INFORMATICA",
}

# Licenciatura en Arte: the light-blue boxes of semesters 5 to 8 are the electives to choose from; the subjects everybody takes are these.
ARTE_ELECTIVAS = re.compile(
    "Dibujo en el Arte Contemp|Formas Directas de Grab|Campos Crom|Moldes y|Fotografía de Estudio|Técnicas Perform|Apropiaciones y Citas|Soportes para la Exp"
    "|Barnices y|Dinámicas Avanzadas de Color|Procesos de la Cerámica|Artes Mediales|Acciones Corporales y Doc|Fuentes y Métodos para la Historia|Técnicas Gráficas de Reg"
    "|Calce y Traspaso|Gran Formato|Escultura en Metal|Sistemas de Montaje|Análisis de la Imagen Contemp|Dibujo Actual|Grabado a Color|Superficies Alternativas"
    "|Escultura y Nuevos|Dispositivos Fotogr|Grabación de Campo|Textos Críticos")
# What OCR misread, looked at one by one in the picture; and the site's own slips.
CORREGIDAS = {
    "alo Dramático": "a lo Dramático", "Académica y Profesiona": "Académica y Profesional", "Allo e en Jardines": "Aprendizajes en Jardines",
    "de lA)": "de IA)", "con lA": "con IA", "Arquitectura de Tl": "Arquitectura de TI", "Alemán o. Port": "Alemán o Port", "Examen_ ": "Examen ",
    "Etico-Políticos de la Filosofía db y Medieva": "Ético-Políticos de la Filosofía Antigua y Medieval", "Kinesiológica | M": "Kinesiológica M",
    "Lengua CV": "Lengua C V", "Formación | Comp": "Formación Comp", "Introducción | a": "Introducción a",
    "Laboratorio VI!!": "Laboratorio VIII", "Prácticas Y": "Prácticas y", "territorio 11 (": "territorio II (", "Ciudadania": "Ciudadanía",
    "Epistemologia": "Epistemología", "Morfosintáxis": "Morfosintaxis", "Psicologícos": "Psicológicos", "Fotograficos": "Fotográficos", "Lingúí": "Lingüí",
    "Linguí": "Lingüí", " de Optica": " de Óptica", "Evalución": "Evaluación", "Pesamiento": "Pensamiento", "Desarollo": "Desarrollo", "Extrajera": "Extranjera",
}


def _clase(p: tuple[int, int, int]) -> str:
    r, g, b = p
    if min(p) > 228:
        return " "
    return "c" if b > 190 and 40 < r < 110 and 130 < g < 180 else "x"


def cajas_de(imagen) -> tuple[list[tuple[int, int]], list[tuple[int, int, int, int]]]:
    """The columns (x0, x1) under the headings and the boxes (column, x0.. as column index, top, bottom) of a small picture."""
    ancho, alto = imagen.size
    px = imagen.load()
    mejor: list[tuple[int, int]] = []
    fila = 0
    for y in range(int(alto * .36), int(alto * .5)):  # the row of the headings: the one with most separate blue stretches
        tramos, desde = [], None
        for x in range(ancho):
            azul = _clase(px[x, y]) == "c"
            if azul and desde is None:
                desde = x
            elif not azul and desde is not None:
                if 45 < x - desde < 150:
                    tramos.append((desde, x))
                desde = None
        # On the blue covers the photograph has blue stretches too: the headings are alike and have white between them.
        if len(tramos) < 4 or max(b - a for a, b in tramos[:-1]) - min(b - a for a, b in tramos[:-1]) > 12 or any(
                _clase(px[(a[1] + b[0]) // 2, y]) != " " for a, b in zip(tramos, tramos[1:])):
            continue
        if (len(tramos), sum(b - a for a, b in tramos)) > (len(mejor), sum(b - a for a, b in mejor)):
            mejor, fila = tramos, y
    if len(mejor) < 4:
        raise ValueError(f"{len(mejor)} encabezados")
    # The last heading has a corner cut off: every column is as wide as the middle one.
    tipico = sorted(b - a for a, b in mejor)[len(mejor) // 2]
    mejor = [(a, a + tipico) for a, _ in mejor]
    hueco = min(b[0] - a[1] for a, b in zip(mejor, mejor[1:]))
    cajas = []
    for k, (x0, x1) in enumerate(mejor):
        dentro = range(x0 + 6, x1 - 6, 2)
        llenas = [sum(_clase(px[x, y]) != " " for x in dentro) > .5 * len(dentro) for y in range(fila, int(alto * .975))]
        y = llenas.index(False)  # past the heading
        while y < len(llenas):
            if not llenas[y]:
                y += 1
                continue
            hasta = llenas.index(False, y) if False in llenas[y:] else len(llenas)
            if hasta - y > 8 and hasta < len(llenas):
                medio = fila + (y + hasta) // 2
                lados = [(x0 - hueco // 2 - 1, x0 - hueco // 2 + 1), (x1 + hueco // 2 - 1, x1 + hueco // 2 + 1)]
                # Of several semesters: filled between the columns too (a thin line of the drawing is not enough).
                if not any(all(0 < x < ancho and _clase(px[x, medio + d]) != " " for x in par for d in (-3, 0, 3)) for par in lados[k == 0:2 - (k == len(mejor) - 1)]):
                    cajas.append((k, x0, fila + y, fila + hasta))
            y = hasta
    return mejor, cajas


def _ocr(recorte) -> str:
    from PIL import Image, ImageOps, ImageStat

    gris = ImageOps.autocontrast(recorte.convert("L"))
    if ImageStat.Stat(gris).median[0] < 128:
        gris = ImageOps.invert(gris)
    gris = gris.resize((gris.width * 2, gris.height * 2), Image.LANCZOS)
    gris = ImageOps.expand(gris, 24, fill=int(ImageStat.Stat(gris).median[0]))
    salida = io.BytesIO()
    gris.save(salida, "PNG")
    texto = subprocess.run(["tesseract", "-", "-", "-l", "spa", "--psm", "6", "--dpi", str(2 * PUNTOS)], input=salida.getvalue(), capture_output=True,
                           timeout=120, env={"OMP_THREAD_LIMIT": "1", "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"}).stdout.decode()
    return " ".join(texto.split())


def leer(documento: Path) -> list[tuple[int, str]]:
    from PIL import Image

    crudo = subprocess.run(["pdftoppm", "-r", str(PUNTOS), "-f", "1", "-l", "1", "-png", str(documento)], capture_output=True, timeout=120).stdout
    grande = Image.open(io.BytesIO(crudo)).convert("RGB")
    chica = grande.resize((round(grande.width / E), round(grande.height / E)))
    columnas, cajas = cajas_de(chica)
    if len(columnas) < 4 or {k for k, *_ in cajas} != set(range(len(columnas))):
        raise ValueError(f"{len(columnas)} columnas, {len(cajas)} cajas")
    return [(k + 1, _ocr(grande.crop((round((x0 + 1) * E), round((a + 1) * E), round((columnas[k][1] - 1) * E), round((b - 1) * E)))))
            for k, x0, a, b in cajas]


def _romano(m: re.Match) -> str:
    return " " + "I" * len(m[1])


def nombre(leido: str, hermanos: set[str] = frozenset()) -> str:
    """The text of a box with what OCR makes of the frame and of the numerals put right: "Taller 111: X", "Dibujo |!" are III and II."""
    texto = " ".join(re.sub(r"^[\s|.,¡!\]\[_—-]+|(?<=,) \](?= )", "", leido).split())
    texto = re.sub(r"\bOrganos\b", "Órganos", texto).replace("Africa", "África").replace("Cartografico", "Cartográfico")
    for mal, bien in CORREGIDAS.items():
        texto = texto.replace(mal, bien)
    texto = re.sub(r"\s*(?:[-–/]\s*Articulación (?:con )?Postgrado|\((?:Articulación Postgrado|Sello UPLA|Mención)\))$", "", texto).rstrip(" .,")
    # A real "1" has a "2" beside it in the same career.
    if m := re.match(r"(.*?) 1\b", texto):
        if any(h.startswith(m[1] + " 2") for h in hermanos):
            return texto
    return re.sub(r" ([Il1|!¡\]]{1,3})(?=:|$| \(| [-–/] | y Titul| Práctica Prof)", _romano, texto).strip()


def _intento(ruta: Path) -> tuple[str, list[tuple[int, str]] | str]:
    guardada = ruta.with_suffix(".json")  # what OCR read, so that a change in the names does not ask for it again
    if guardada.exists():
        return ruta.stem, [tuple(f) for f in json.loads(guardada.read_text())]
    try:
        malla = leer(ruta)
    except Exception as e:  # the career is left out and said
        return ruta.stem, f"{type(e).__name__} {e}"
    guardada.write_text(json.dumps(malla, ensure_ascii=False))
    return ruta.stem, malla


def main(destino: str, carpeta: Path) -> None:
    rutas = [r for r in sorted(carpeta.glob("*.pdf")) if r.stem.split("_")[-1] in CARRERAS]
    filas = []
    with ProcessPoolExecutor(3) as ex:
        for ruta, (_, malla) in zip(rutas, ex.map(_intento, rutas)):
            programa = CARRERAS[ruta.stem.split("_")[-1]]
            if isinstance(malla, str):
                print(f"{programa}: {malla}")
                continue
            url = re.search(r'https?://[^"]*malla-curricular[^"]*\.pdf', ruta.with_suffix(".html").read_text(errors="ignore"))[0]
            leidos = {t for _, t in malla}
            vistas = set()
            for semestre, leido in malla:
                materia = nombre(leido, leidos)
                if programa == "LICENCIATURA EN ARTE" and semestre > 4 and ARTE_ELECTIVAS.search(materia):
                    continue
                if materia and materia not in vistas and not NO_SON.search(materia):
                    vistas.add(materia)
                    filas.append(["CHL", CODIGO, programa, "grado", (semestre + 1) // 2, f"semestre {semestre}", materia, url])
            print(f"{programa[:70]:70} {max(n for n, _ in malla):2} semestres {len(vistas)}")
    with open(destino, "w", encoding="utf-8", newline="") as fh:
        escritor = csv.writer(fh, delimiter="\t", lineterminator="\n")
        escritor.writerow("pais codigo_institucion programa nivel anio periodo nombre_materia fuente_url".split())
        escritor.writerows(filas)
    print(f"{len(filas)} filas")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
