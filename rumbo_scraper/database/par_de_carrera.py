"""Which career of the catalogue a career of the scraper's base is.

A base filled from production names its careers as production does ("Licenciatura en Ciencia Política"); the catalogue
keeps them as the site read them ("Ciencia Política"), and production's name is built from that and the degree. A plan
written under the first name has to reach the second. Two names are the same career only when, leaving out the words
that do not tell careers apart, nothing else differs; two different degrees never are, and a name with more than one
candidate has none: a plan under the wrong career is worse than a plan that waits.
"""

from __future__ import annotations

import re

from rumbo_scraper.normalizers.text import comparison_key

_VACIAS = {"de", "del", "la", "las", "los", "el", "en", "para", "y", "e", "a", "al", "superior", "universitaria", "universitario",
           "ciclo", "con",
           # How it is taken is not which career it is ("Doctorado en Educación - Presencial / Híbrida"):
           "presencial", "hibrida", "hibrido", "virtual", "online", "distancia", "semipresencial", "modalidad"}
_TITULOS = {"licenciatura", "licenciado", "licenciada", "tecnicatura", "tecnico", "tecnica", "profesorado", "profesor", "profesora",
            "ingenieria", "ingeniero", "traductorado", "traductor", "contador", "abogacia", "medicina", "doctorado", "maestria",
            "especializacion", "diplomatura", "bachillerato", "analista", "martillero", "escribania", "arquitectura"}
_MISMO_TITULO = {"licenciado": "licenciatura", "licenciada": "licenciatura", "tecnico": "tecnicatura", "tecnica": "tecnicatura",
                 "profesor": "profesorado", "profesora": "profesorado", "ingeniero": "ingenieria", "traductor": "traductorado"}


def _palabras(nombre: str) -> tuple[frozenset[str], frozenset[str]]:
    """(the words that tell the career, its degree words). A plural is its singular ("Inglesas", "Inglesa")."""
    sin_aclaracion = re.sub(r"\([^)]*\)", " ", nombre)
    palabras = [p[:-1] if len(p) > 4 and p.endswith("s") else p for p in re.findall(r"[a-z0-9]+", comparison_key(sin_aclaracion))]
    titulos = {_MISMO_TITULO.get(p, p) for p in palabras if p in _TITULOS}
    return frozenset(p for p in palabras if p not in _VACIAS and p not in _TITULOS), frozenset(titulos)


# Names production gives a career and the catalogue keeps longer, checked one by one against the career's own page
# (UNNE's and UNaM's "Licenciatura en Sistemas" is their Licenciatura en Sistemas de Información; UNLPam's "Contador
# Público", its Contador Público Nacional; UNRC's "Ingeniería Eléctrica", its Ingeniería Electricista). Used only when
# the university's catalogue has that name.
_MISMA_CARRERA = {"Licenciatura en Sistemas": "Licenciatura en Sistemas de Información",
                  "Contador Público": "Contador Público Nacional",
                  "Ingeniería Eléctrica": "Ingeniería Electricista",
                  # Tertiary institutes, where the catalogue kept what each site wrote: "Agrícolo" for "Agrícola", and the
                  # older name of the same technical career in Buenos Aires (Res. 1221/15).
                  "Tecnicatura Superior en Producción Agrícola Ganadera": "Tecnicatura Superior en Producción Agrícolo Ganadera",
                  "Tecnicatura Superior en Acompañamiento Terapéutico": "Tecnicatura Superior en Acompañante Terapéutico"}


def par_en_catalogo(nombre: str, catalogo: list[str]) -> str | None:
    """The catalogue's name for this career, or None when there is none or more than one could be."""
    if nombre in catalogo:
        return nombre
    if _MISMA_CARRERA.get(nombre) in catalogo:
        return _MISMA_CARRERA[nombre]
    propias, titulo = _palabras(nombre)
    if not propias:
        return None
    candidatos = []
    for otro in catalogo:
        suyas, suyo = _palabras(otro)
        # The same words, and the same degree or one of the two names does not say it ("Ciencia Política").
        if suyas == propias and (suyo == titulo or not suyo or not titulo):
            candidatos.append((otro, suyo == titulo))
    exactos = [c for c, igual in candidatos if igual]
    if len(exactos) == 1:
        return exactos[0]
    return candidatos[0][0] if len(candidatos) == 1 else None
