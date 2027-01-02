"""The independent audit, in code: the page is asked again, and the reader's word counts for nothing.

An observation passes only if every check does. Each failure says which, so the board and the lead see why.
"""

from __future__ import annotations

import re

from rumbo_scraper.agentes import segunda
from rumbo_scraper.agentes.descarga import Lector
from rumbo_scraper.agentes.huecos import CAMPOS, es_suyo
from rumbo_scraper.agentes.lectura import dice_literal, no_es_la_suya, relee, valores
from rumbo_scraper.normalizers.text import comparison_key

# The country an address says, and the years each level can last there.
_TLD = {"AR": "ar", "CL": "cl", "UY": "uy", "PY": "py", "PE": "pe", "BO": "bo"}
RANGO = {"grado": (3, 7), "pregrado": (1, 4), "tecnicatura": (1, 4), "maestria": (1, 3), "doctorado": (2, 6), "especializacion": (0.5, 5)}
_TITULO_ABREVIADO = re.compile(r"(?i)^(?:lic|ing|prof|mag|mg|dr|dra|esp|tec|téc|bach)\.|(?:\.\.\.|…)$|\b(?:en|de|y|la|el)$")


def auditar(tarea: dict, lector: Lector, aprobados: dict[tuple[str, str], object], quien: str = "AUD") -> tuple[list[dict], list[dict]]:
    """(approved, rejected) observations. ``aprobados``: what is already approved, by (offer, field)."""
    datos = tarea["datos"]
    if quien == tarea["agente"]:
        raise ValueError("nadie audita lo que leyó")
    vistas: dict[str, tuple] = {}
    si, no = [], []
    for o in tarea["resultado"]["observaciones"]:
        if (pedida := o.get("pedida") or datos["url"]) not in vistas:
            pagina = lector.leer(pedida)
            vistas[pedida] = pagina, valores(pagina.html, datos["programa"], datos["nivel"], datos["sitio"]), no_es_la_suya(pagina.html, datos)
        pagina, leidos, ajena = vistas[pedida]
        campo, valor, fallas = o["campo"], o["valor"], []
        tld = o["url_oficial"].split("/")[2].split(":")[0].rsplit(".", 1)[-1]
        if campo not in CAMPOS or campo not in datos["campos"]:
            fallas.append("campo que nadie pidió")
        if not es_suyo(pagina.url, datos["sitio"]) or not es_suyo(o["url_oficial"], datos["sitio"]):
            fallas.append("la página no es del sitio de la institución")
        if len(tld) == 2 and tld in _TLD.values() and tld != _TLD[tarea["pais"]]:
            fallas.append("la página es de otro país")
        if ajena:
            fallas.append(ajena)
        if not (o.get("evidencia") or "").strip() or not dice_literal(pagina.html, o["evidencia"]):
            fallas.append("la evidencia no está en la página")
        elif relee(o["evidencia"], datos["programa"], datos["nivel"], campo, datos["sitio"]) != valor:
            fallas.append("la evidencia no dice ese valor")
        if leidos.get(campo) != valor:
            fallas.append("releída hoy, la página dice otra cosa")
        elif campo in CAMPOS and valor is not None and not segunda.confirma(pagina.html, campo, valor):
            fallas.append("una segunda lectura, hecha de otra manera, no lo confirma")
        bajo, alto = RANGO.get(datos["nivel"], (0.5, 7))
        if campo == "duracion_anios" and not (isinstance(valor, (int, float)) and bajo <= valor <= alto):
            fallas.append(f"duración fuera de lo posible para {datos['nivel']}")
        if campo == "duracion_anios" and (segunda.NO_ES_UNA_DURACION.search(o.get("evidencia") or "") or (isinstance(valor, (int, float)) and valor * 2 % 1)):
            fallas.append("la página da un rango, un máximo o una duración que no es de años o medios años")
        if campo == "titulo" and _TITULO_ABREVIADO.search(str(valor)):
            fallas.append("título abreviado o cortado")
        if campo == "titulo" and comparison_key(str(valor)) in (datos.get("borrados") or ()):
            fallas.append("una persona ya borró ese título de esta carrera")
        previo = aprobados.get((datos["clave"], campo))
        if previo is not None and previo != valor:
            fallas.append(f"contradice lo aprobado antes ({previo})")
        o = {**o, "auditado_por": quien, "auditado_en": pagina.leida_en, "estado": "rechazado" if fallas else "verificado"}
        (no if fallas else si).append({**o, "motivos": fallas} if fallas else o)
    return si, no
