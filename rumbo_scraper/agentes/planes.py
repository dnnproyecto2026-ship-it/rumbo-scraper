"""The loop: a plan says what to do and what to expect of it; code does it, and code says whether it was met.

    gaps -> plan (code) -> queue -> read -> audit -> evaluation (code) -> met: next plan
                                                                       -> not met: one short summary to the lead

Everything here is code. The lead (a capable model) is called for one thing: a plan that missed what it expected. It gets
the counts and a few examples, never the pages, and answers with a decision from a closed list that code carries out.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections import Counter
from dataclasses import replace
from typing import Any
from urllib.parse import urlsplit

from rumbo_scraper.agentes import cola as c
from rumbo_scraper.agentes.huecos import Fuentes, Programa
from rumbo_scraper.agentes.organigrama import AGENTES, PAISES, POR_CODIGO
from rumbo_scraper.verificacion import dominio

DECISIONES = ("seguir", "mejorar_lector", "ubicar_con_ia", "bajar_prioridad", "pedir_persona")
TERMINADOS = (c.APROBADA, c.EN_STAGING, c.PUBLICADA, c.RECHAZADA, c.SIN_DATO, c.BLOQUEADA, c.FALLIDA, c.HECHA, c.ESPERA_IA, c.GUARDADA)


# What a country's web address ends in: another country's is not its institution's, whatever a file says.
_TLD = {"ar", "cl", "uy", "py", "pe", "bo"}
# Why a read ended with no datum, when the page itself was the wrong one to ask.
AJENA = ("la página no nombra%", "la página no es la propia%", "la página lleva a otro sitio%", "la página es de un ciclo%", "no es una página%", "contesta 4%")


def repartir(programas: list[Programa], cuantos: int, por_sitio: int = 10**6) -> list[Programa]:
    """What the coordinator does: a share for each specialist in turn and a page of each site before the second of any: a site is read one page
    at a time, and a plan of a single site would keep a single reader busy.

    Within a site, first the pages likeliest to have the answer: those whose address names the career, and those with more fields missing. Who only
    lacks the modality goes last: few pages say it, and the importer already has a rule for it."""
    mesas: dict[str, list[tuple]] = {}
    vueltas: Counter = Counter()
    orden = lambda p: (p.faltan == ["modalidad"], not _la_nombra(p), -len(p.faltan))
    for p in sorted(programas, key=orden):
        vueltas[sitio := (p.agente, dominio(p.url))] += 1
        mesas.setdefault(p.agente, []).append(((p.faltan == ["modalidad"], vueltas[sitio]), p))
    mesas = {a: [p for _, p in sorted(suyos, key=lambda x: x[0])] for a, suyos in mesas.items()}
    salida, del_sitio = [], Counter()
    while len(salida) < cuantos and any(mesas.values()):
        for mesa in mesas.values():
            while mesa and len(salida) < cuantos:
                p = mesa.pop(0)
                if del_sitio[dominio(p.url)] < por_sitio:
                    del_sitio[dominio(p.url)] += 1
                    salida.append(p)
                    break
    return salida


def _la_nombra(p: Programa) -> bool:
    from rumbo_scraper.agentes.lectura import _DE_OTRO_TIPO, _palabras

    tema = _palabras(p.programa) - _DE_OTRO_TIPO
    return bool(tema) and bool(tema & _palabras(urlsplit(p.url).path))


def apartados(cola: c.Cola, cfg: dict[str, Any], version: str) -> dict[str, str]:
    """Site -> why it is not asked now: a person or the lead dropped it, it forbids it, it does not answer, or it has given nothing in several reads.

    Each house (``c.casa``) answers for itself: one faculty that refuses says nothing of the other twelve of its university. Three houses of one
    domain set apart, and none that gave anything, and the whole domain is: a platform with a hundred schools is not asked a hundred times."""
    ahora, f = cola.reloj(), cfg["freno"]
    salida = {d: f"descartado: {porque}" for d, porque in (cola.ajuste("descartados") or {}).items()}
    for x in cola.db.execute("select dominio, motivo from dominios where bloqueado_hasta > ?", (ahora,)):
        salida.setdefault(x["dominio"], x["motivo"] or "el sitio no deja leer")
    datos: dict[str, Counter] = {}
    de: dict[str, str] = {}
    for x in cola.db.execute("select casa(json_extract(datos, '$.url')) casa, dominio, estado, actualizada, json_extract(datos, '$.version') v, " + " or ".join(["motivo like ?"] * len(AJENA)) + " ajena, count(*) n "
                             "from tareas where tipo = 'leer' and dominio <> '' group by casa, dominio, estado, v, ajena, actualizada > ?", (*AJENA, ahora - f["sitio_caido_horas"] * 3600)):
        de[x["casa"]] = x["dominio"]
        n = datos.setdefault(x["casa"], Counter())
        if x["estado"] in (c.APROBADA, c.EN_STAGING, c.PUBLICADA, c.RECHAZADA):
            n["con"] += x["n"]
        elif x["estado"] == c.BLOQUEADA:
            n["no_deja"] += x["n"]
        elif x["estado"] == c.FALLIDA and x["actualizada"] > ahora - f["sitio_caido_horas"] * 3600:
            n["caido"] += x["n"]
        elif x["estado"] == c.SIN_DATO and x["v"] == version:
            n["ajenas" if x["ajena"] else "sin"] += x["n"]
    for d, n in datos.items():
        if n["con"] or d in salida:
            continue
        if n["no_deja"] >= f["lecturas_bloqueadas"]:
            salida[d] = f"no deja leer sus páginas ({n['no_deja']} veces)"
        elif n["caido"] >= f["lecturas_fallidas"]:
            salida[d] = "no contesta: se prueba de nuevo mañana"
        elif n["sin"] >= f["lecturas_sin_dato"]:
            salida[d] = f"{n['sin']} lecturas y ningún dato"
        elif n["ajenas"] >= f["lecturas_ajenas"]:
            salida[d] = f"{n['ajenas']} páginas y ninguna era la de la carrera"
    dan, cerradas = {de[d] for d, n in datos.items() if n["con"]}, Counter(dominio("https://" + d) for d in salida)
    for d, n in cerradas.items():
        if n >= f["casas_de_un_dominio"] and d not in dan:
            salida.setdefault(d, f"{n} sitios de ese dominio apartados y ninguno dio un dato")
    return salida


def apartado(fuera: dict[str, str], url: str) -> str | None:
    """Why that address is not asked now: its house is set apart, or its whole domain is."""
    return fuera.get(c.casa(url)) or fuera.get(dominio(url))


def candidatos(cola: c.Cola, pais: str, programas: list[Programa], fuentes: Fuentes, cfg: dict[str, Any], reserva: dict[str, float], version: str) -> tuple[list[Programa], list[Programa]]:
    """(those with a page worth asking now, those whose page has to be found). What was already answered is not asked again:

    - read, or the page does not say it: no, until ``sin_dato_dias`` go by;
    - the page says it and the reader missed it, or the audit sent it back: once more, when the code has changed;
    - the page was not the career's: another one is looked for, and the same is not read twice."""
    ahora = cola.reloj()
    hechas = {f["clave"]: f for f in cola.db.execute("select clave, estado, motivo, actualizada, json_extract(datos, '$.version') v, json_extract(datos, '$.url') url, "
                                                     "json_extract(resultado, '$.clases') clases, " + " or ".join(["motivo like ?"] * len(AJENA)) + " ajena from tareas "
                                                     "where tipo = 'leer' and pais = ?", (*AJENA, pais))}
    buscadas = {x for f in cola.db.execute("select datos from tareas where tipo = 'ubicar' and pais = ?", (pais,)) for x in (p["clave"] for p in json.loads(f["datos"])["programas"])}
    fuera, evitar = apartados(cola, cfg, version), cola.ajuste("evitar") or {}
    con, sin = [], []
    for p in programas:
        url, f = p.url, hechas.get(f"leer:{p.clave}")
        if f:
            if f["estado"] == c.GUARDADA:
                url = f["url"] or url
            elif f["estado"] == c.SIN_DATO and f["ajena"]:
                url = "" if f["url"] == url or not url else url
            elif f["estado"] == c.FALLIDA:
                if f["actualizada"] > ahora - cfg["freno"]["sitio_caido_horas"] * 3600:
                    continue
            elif f["estado"] == c.SIN_DATO and f["actualizada"] < ahora - cfg["cola"]["sin_dato_dias"] * 86400:
                pass
            elif f["estado"] in (c.SIN_DATO, c.RECHAZADA, c.EN_STAGING):
                # (One approved in part, with a field the page says and nobody read, is asked for the rest.)
                if f["v"] == version or ((f["v"] or f["estado"] == c.EN_STAGING) and f["estado"] != c.RECHAZADA and '"no_leido"' not in (f["clases"] or "")):
                    continue
            else:
                continue
        d = dominio(url) if url else ""
        if url and (re.search(r"(?i)\.(?:pdf|docx?|jpe?g|png)(?:$|\?)", url) or (d.rsplit(".", 1)[-1] in _TLD and d.rsplit(".", 1)[-1] != pais.lower())
                    or any(x in url for x in evitar.get(d, []))):
            url = ""
        if url and fuentes.sitio_de(p.codigo, url):
            if reserva.get(d, 0) <= ahora and not apartado(fuera, url):
                con.append(replace(p, url=url))
        elif p.codigo in fuentes.sitio and p.clave not in buscadas:
            d = dominio("https://" + fuentes.sitio[p.codigo])
            if reserva.get(fuentes.sitio[p.codigo], 0) <= ahora and not apartado(fuera, "https://" + fuentes.sitio[p.codigo]) and not (d.rsplit(".", 1)[-1] in _TLD and d.rsplit(".", 1)[-1] != pais.lower()):
                sin.append(replace(p, url=""))
    return con, sin


def planificar(cola: c.Cola, pais: str, programas: list[Programa], fuentes: Fuentes, cfg: dict[str, Any], reserva: dict[str, float] | None = None, version: str = "",
               cuantas: int | None = None, por_sitio: int | None = None, creado_por: str = "codigo") -> str | None:
    """A plan for the country's next gaps, with its tasks queued. None when there is nothing new to do."""
    cuantas, ahora = cuantas or cfg["plan"]["tareas_por_plan"], cola.reloj()
    con_pagina, sin_pagina = candidatos(cola, pais, programas, fuentes, cfg, reserva or {}, version)
    plan_id = f"{pais}-{time.strftime('%Y%m%d%H%M%S', time.gmtime(ahora))}-{cola.db.execute('select count(*) from planes').fetchone()[0] + 1}"
    tareas = 0
    for p in repartir(con_pagina, cuantas, por_sitio or 10**6):
        tareas += encolar_lectura(cola, p.pais, p.agente, {"clave": p.clave, "codigo": p.codigo, "universidad": p.universidad, "programa": p.programa,
                                                          "nivel": p.nivel, "campos": p.faltan, "url": p.url, "sitio": fuentes.sitio_de(p.codigo, p.url),
                                                          "archivo": p.archivo, "borrados": p.borrados, "version": version}, cfg, plan_id) is not None
    # One task finds the pages of a whole institution: its sitemap is read once for each group of programmes.
    grupos: dict[str, list[Programa]] = {}
    for p in sin_pagina:
        grupos.setdefault(p.codigo, []).append(p)
    lugar = cfg["rondas"]["instituciones_por_buscar"] if por_sitio else cuantas - tareas
    for codigo, suyos in sorted(grupos.items(), key=lambda x: -len(x[1]))[:max(lugar, 0)]:
        huella = hashlib.sha256("|".join(sorted(p.clave for p in suyos)).encode()).hexdigest()[:8]
        tareas += cola.agregar(f"ubicar:{pais}:{codigo}:{huella}", "ubicar", pais, pais, {
            "codigo": codigo, "universidad": suyos[0].universidad, "sitio": fuentes.sitio[codigo], "version": version, "por_sitio": por_sitio,
            "programas": [{"clave": p.clave, "programa": p.programa, "nivel": p.nivel, "agente": p.agente, "campos": p.faltan, "archivo": p.archivo, "borrados": p.borrados}
                          for p in suyos]}, dominio=dominio("https://" + fuentes.sitio[codigo]), prioridad=40, plan_id=plan_id,
            max_intentos=cfg["cola"]["max_intentos"]) is not None
    if not tareas:
        return None
    abrir_plan(cola, plan_id, pais, f"Completar {tareas} huecos de {PAISES[pais][1]}", cfg["expectativas"], creado_por)
    return plan_id


def abrir_plan(cola: c.Cola, plan_id: str, pais: str, objetivo: str, expectativas: dict[str, float], creado_por: str) -> None:
    cola.db.execute("insert into planes (id, creado_por, pais, objetivo, expectativas, creado) values (?,?,?,?,?,?)",
                    (plan_id, creado_por, pais, objetivo, json.dumps(expectativas), cola.reloj()))
    cola.evento("GES", f"plan abierto: {objetivo}", detalle=plan_id)


def encolar_lectura(cola: c.Cola, pais: str, agente: str, datos: dict, cfg: dict, plan_id: str | None, prioridad: int = 50, estado: str = c.PENDIENTE) -> str | None:
    """The offer's read, new or once more: the offer is one task for ever, and who holds it or already approved it is not disturbed."""
    clave, ahora = f"leer:{datos['clave']}", cola.reloj()
    nueva = cola.agregar(clave, "leer", agente, pais, datos, nivel=datos["nivel"], dominio=dominio(datos["url"]), prioridad=prioridad, plan_id=plan_id, estado=estado,
                         max_intentos=cfg["cola"]["max_intentos"])
    if nueva:
        return nueva
    fila = cola.db.execute("update tareas set estado = ?, datos = ?, dominio = ?, plan_id = ?, intentos = 0, disponible_en = 0, resultado = null, motivo = null, actualizada = ? "
                           "where clave = ? and (estado in ('guardada', 'sin_dato', 'rechazada', 'fallida') or estado = 'en_staging' and json_extract(resultado, '$.clases') like '%\"no_leido\"%') returning id",
                           (estado, json.dumps(datos, ensure_ascii=False), dominio(datos["url"]), plan_id, ahora, clave)).fetchall()
    return fila[0]["id"] if fila else None


def releer_en(cola: c.Cola, clave: str, url: str, plan_id: str | None = None) -> bool:
    """An offer whose page was not its own gets another one and goes back to the queue, once for each page."""
    return bool(cola.db.execute("update tareas set estado = 'pendiente', intentos = 0, resultado = null, motivo = null, plan_id = coalesce(?, plan_id), datos = json_set(datos, '$.url', ?), "
                                "dominio = ? where clave = ? and estado = 'sin_dato' and json_extract(datos, '$.url') <> ? returning id",
                                (plan_id, url, dominio(url), f"leer:{clave}", url)).fetchall())


def medir(cola: c.Cola, plan_id: str) -> dict[str, Any]:
    tareas = cola.listar("plan_id = ? and tipo in ('leer', 'ubicar')", plan_id)
    lecturas = [t for t in tareas if t["tipo"] == "leer"]
    estados = Counter(t["estado"] for t in tareas)
    con_dato = [t for t in lecturas if (t["resultado"] or {}).get("observaciones") or (t["resultado"] or {}).get("rechazadas")]
    aprobadas = sum(len(t["resultado"]["observaciones"]) for t in con_dato)
    rechazadas = sum(len(t["resultado"].get("rechazadas") or []) for t in con_dato)
    hechas = sum(estados[e] for e in TERMINADOS)
    pct = lambda n, de: round(100 * n / de, 1) if de else None
    return {"tareas": len(tareas), "terminadas": hechas, "estados": dict(estados), "datos_aprobados": aprobadas, "datos_rechazados": rechazadas,
            "leidas_con_dato_pct": pct(len(con_dato), len(lecturas)), "aprobadas_pct": pct(aprobadas, aprobadas + rechazadas),
            "errores_pct": pct(estados[c.FALLIDA] + estados[c.BLOQUEADA], len(tareas)), "tokens": cola.gastado(plan_id=plan_id)["tokens"]}


def comparar(medido: dict[str, Any], esperado: dict[str, float]) -> list[str]:
    """What the plan expected and did not get; a measure with nothing to measure fails nothing."""
    fallas = []
    for clave, limite in esperado.items():
        es_maximo = clave.endswith("_max")
        valor = medido.get(clave.removesuffix("_max"))
        if valor is not None and (valor > limite if es_maximo else valor < limite):
            fallas.append(f"{clave.removesuffix('_max')}: {valor} (se esperaba {'como mucho' if es_maximo else 'al menos'} {limite})")
    return fallas


def evaluar(cola: c.Cola, cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Close every plan whose tasks are all done, met or not; the one that is not wakes the lead, once."""
    cerrados = []
    for plan in cola.db.execute("select * from planes where estado = 'abierto'").fetchall():
        medido = medir(cola, plan["id"])
        if medido["terminadas"] < medido["tareas"]:
            continue
        fallas = comparar(medido, json.loads(plan["expectativas"]))
        estado = "no_cumplido" if fallas else "cumplido"
        with cola.transaccion() as db:
            hecho = db.execute("update planes set estado = ?, evaluacion = ?, cerrado = ? where id = ? and estado = 'abierto' returning id",
                               (estado, json.dumps({**medido, "fallas": fallas}, ensure_ascii=False), cola.reloj(), plan["id"])).fetchall()
            if hecho:
                cola.evento("MEJ", f"plan {estado}", detalle=f"{plan['id']}: {'; '.join(fallas) or 'llegó a lo esperado'}")
        if not hecho:
            continue
        if fallas:
            cola.agregar(f"decidir:{plan['id']}", "decidir", "GES", plan["pais"], resumen(cola, plan["id"], medido, fallas), prioridad=10,
                         plan_id=plan["id"], estado=c.ESPERA_IA, max_intentos=2)
        cerrados.append({"id": plan["id"], "estado": estado, "fallas": fallas, **medido})
    return cerrados


def resumen(cola: c.Cola, plan_id: str, medido: dict, fallas: list[str], ejemplos: int = 3) -> dict[str, Any]:
    """All the lead gets: counts and a few examples of each reason, about a page long whatever the plan's size."""
    motivos: dict[str, list[dict]] = {}
    cuenta: Counter = Counter()
    for t in cola.listar("plan_id = ? and tipo in ('leer', 'ubicar') and estado in ('sin_dato', 'rechazada', 'fallida', 'bloqueada', 'espera_ia')", plan_id):
        r = t["resultado"] or {}
        porque = {t["motivo"]} if t["motivo"] else set()
        porque |= {f"{campo}: {m}" for campo, m in (r.get("sin_dato") or {}).items()} | {m for o in r.get("rechazadas") or [] for m in o["motivos"]}
        for m in porque:
            cuenta[(m, t["agente"])] += 1
            if len(motivos.setdefault(m, [])) < ejemplos:
                motivos[m].append({"tarea": t["id"], "agente": t["agente"], "sitio": t["dominio"], "url": t["datos"].get("url", "")})
    grupos = [{"motivo": m, "casos": sum(n for (x, _), n in cuenta.items() if x == m), "por_agente": {a: n for (x, a), n in cuenta.items() if x == m},
               "ejemplos": ej} for m, ej in motivos.items()]
    return {"plan": plan_id, "medido": {k: medido[k] for k in ("tareas", "estados", "leidas_con_dato_pct", "aprobadas_pct", "errores_pct", "tokens")},
            "no_cumplido": fallas, "motivos": sorted(grupos, key=lambda g: -g["casos"])[:8]}


def validar_decision(respuesta: Any) -> list[dict[str, Any]]:
    """The lead's answer as data, or ValueError: nothing it writes is run, and no datum comes from it."""
    acciones = respuesta.get("acciones") if isinstance(respuesta, dict) else None
    if not isinstance(acciones, list) or not 1 <= len(acciones) <= 5:
        raise ValueError("se esperaba {\"acciones\": [1 a 5]}")
    for a in acciones:
        if not isinstance(a, dict) or a.get("decision") not in DECISIONES:
            raise ValueError(f"decisión que no existe: {a!r:.80}")
        if a.get("agente") is not None and a["agente"] not in POR_CODIGO:
            raise ValueError(f"agente que no existe: {a['agente']!r:.40}")
        if not isinstance(a.get("porque"), str) or not a["porque"].strip():
            raise ValueError("cada decisión dice su porqué")
        if a["decision"] in ("mejorar_lector", "bajar_prioridad") and not a.get("sitio"):
            raise ValueError(f"{a['decision']} necesita el sitio")
    return acciones


def aplicar_decision(cola: c.Cola, tarea: dict[str, Any], acciones: list[dict[str, Any]], cfg: dict[str, Any]) -> list[str]:
    hechas = []
    for a in acciones:
        decision, sitio = a["decision"], a.get("sitio") or ""
        if decision == "mejorar_lector":
            urls = [t["datos"]["url"] for t in cola.listar("plan_id = ? and dominio = ? and tipo = 'leer' and estado in ('sin_dato', 'rechazada')",
                                                          tarea["plan_id"], sitio)][:5]
            if urls:
                cola.agregar(f"lector:{sitio}", "lector", a.get("agente") or "MEJ", tarea["pais"], {"sitio": sitio, "urls": urls, "pedido": a["porque"]},
                             dominio="", prioridad=30, plan_id=tarea["plan_id"], estado=c.ESPERA_IA, max_intentos=2)
        elif decision == "ubicar_con_ia":
            # Those read on a page that is not theirs need looking for too, not only those that never had one.
            perdidas: dict[str, list[dict]] = {}
            for t in cola.listar("plan_id = ? and tipo = 'leer' and estado = 'sin_dato' and dominio = ? and (motivo like 'la página no nombra%' or motivo like "
                                 "'contesta 4%' or motivo like 'la página lleva%')", tarea["plan_id"], sitio):
                perdidas.setdefault(t["datos"]["codigo"], []).append({**t["datos"], "agente": t["agente"]})
            for codigo, programas in perdidas.items():
                cola.agregar(f"reubicar_ia:{tarea['pais']}:{codigo}:{tarea['plan_id']}", "ubicar_ia", programas[0]["agente"], tarea["pais"],
                             {"codigo": codigo, "universidad": programas[0]["universidad"], "sitio": sitio, "programas": programas}, prioridad=20, plan_id=tarea["plan_id"],
                             estado=c.ESPERA_IA, max_intentos=2)
            cola.db.execute("update tareas set prioridad = 20 where tipo = 'ubicar_ia' and pais = ? and estado = 'espera_ia' and (? = '' or datos like ?)",
                            (tarea["pais"], sitio, f'%"sitio": "{sitio}"%'))
        elif decision == "bajar_prioridad":
            cola.db.execute("update tareas set prioridad = 90 where dominio = ? and estado = 'pendiente'", (sitio,))
        elif decision == "pedir_persona":
            cola.evento("GES", "necesita una persona", tarea["id"], f"{sitio} {a['porque']}".strip())
        hechas.append(f"{decision} {sitio}".strip())
    return hechas


def agentes_en_uso() -> int:
    return len(AGENTES)
