"""Subject names printed in capitals without accents ("CALCULO I"), written as the app writes them ("Cálculo I").

The accents come from the subjects already published (`data/vocabulario_materias.txt`): a word takes the accented form most of
them use. A word nobody has published only gets the sure endings "-ción", "-sión" and "-logía". The letters never change, only accents and case."""
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from rumbo_scraper.verificacion import plano

VOCABULARIO = Path(__file__).resolve().parents[2] / "data" / "vocabulario_materias.txt"
ROMANO = re.compile(r"(?=[IVX])(X{0,2})(IX|IV|V?I{0,3})$")
PROPIAS = {"bolivia": "Bolivia", "latinoamerica": "Latinoamérica", "america": "América", "latina": "Latina", "andes": "Andes",
           "amazonia": "Amazonía", "chaco": "Chaco", "tics": "TICs", "sig": "SIG", "europa": "Europa", "otto": "Otto",
           "petroquimicos": "petroquímicos", "odontologicos": "odontológicos", "quechua": "quechua", "syso": "SYSO"}


@lru_cache(maxsize=1)
def _formas() -> dict[str, str]:
    cuenta: dict[str, Counter] = defaultdict(Counter)
    for linea in VOCABULARIO.read_text(encoding="utf-8").splitlines():
        for palabra in re.findall(r"[^\W\d_]+", linea):
            if not palabra.isupper():
                cuenta[plano(palabra)][palabra.lower()] += 1
    return {clave: formas.most_common(1)[0][0] for clave, formas in cuenta.items()}


def _palabra(palabra: str, tras_punto: bool) -> str:
    if ROMANO.fullmatch(palabra):
        return palabra
    clave = plano(palabra)
    if clave in PROPIAS:
        return PROPIAS[clave]
    if any(c in "ÁÉÍÓÚÑ" for c in palabra) or tras_punto:
        return palabra.lower()
    forma = _formas().get(clave)
    if forma and plano(forma) == clave and len(forma) == len(palabra):
        return forma
    return re.sub(r"logia$", "logía", re.sub(r"(c|s)ion$", r"\1ión", palabra.lower()))


def con_acentos(nombre: str) -> str:
    texto = " ".join(nombre.split())
    salida = re.sub(r"[^\W\d_]+", lambda m: _palabra(m[0], texto[m.end():m.end() + 1] == "."), texto)
    return re.sub(r"[^\W\d_]", lambda m: m[0].upper(), salida, count=1)
