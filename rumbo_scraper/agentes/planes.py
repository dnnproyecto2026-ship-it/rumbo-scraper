"""The loop: a plan says what to do and what to expect of it; code does it, and code says whether it was met.

    gaps -> plan (code) -> queue -> read -> audit -> evaluation (code) -> met: next plan
                                                                       -> not met: one short summary to the lead

Everything here is code. The lead (a capable model) is called for one thing: a plan that missed what it expected. It gets
the counts and a few examples, never the pages, and answers with a decision from a closed list that code carries out.
"""

from __future__ import annotations

import json
import time
from collections import Counter
from typing import Any

from rumbo_scraper.agentes import cola as c
from rumbo_scraper.agentes.huecos import Fuentes, Programa
from rumbo_scraper.agentes.organigrama import AGENTES, PAISES, POR_CODIGO
from rumbo_scraper.verificacion import dominio

DECISIONES = ("seguir", "mejorar_lector", "ubicar_con_ia", "bajar_prioridad", "pedir_persona")
TERMINADOS = (c.APROBADA, c.EN_STAGING, c.PUBLICADA, c.RECHAZADA, c.SIN_DATO, c.BLOQUEADA, c.FALLIDA, c.HECHA, c.ESPERA_IA)


def repartir(programas: list[Programa], cuantos: int) -> list[Programa]:
    """What the coordinator does: a share for each specialist in turn, those with more fields missing first, and a page of each site before
    the second of any: a site is read one page at a time, and a plan of a single site would keep a single reader busy."""
    mesas: dict[str, list[Programa]] = {}
    vueltas: Counter = Counter()
    for p in sorted(programas, key=lambda p: -len(p.faltan)):
        vueltas[sitio := (p.agente, dominio(p.url))] += 1
        mesas.setdefault(p.agente, []).append((vueltas[sitio], p))
    mesas = {a: [p for _, p in sorted(suyos, key=lambda x: x[0])] for a, suyos in mesas.items()}
    salida = []
    while len(salida) < cuantos and any(mesas.values()):
        for mesa in mesas.values():
            if mesa and len(salida) < cuantos:
                salida.append(mesa.pop(0))
    return salida


def planificar(cola: c.Cola, pais: str, programas: list[Programa], fuentes: Fuentes, cfg: dict[str, Any],
               reserva: dict[str, float] | None = None) -> str | None:
    """A plan for the country's next gaps, with its tasks queued. None when there is nothing new to do."""
    reserva, ahora = reserva or {}, cola.reloj()
    conocidas = {f["clave"] for f in cola.db.execute("select clave from tareas where pais = ?", (pais,))}
    nuevos = [p for p in programas if f"leer:{p.clave}" not in conocidas]
    con_pagina = [p for p in nuevos if p.url and (d := fuentes.sitio_de(p.codigo, p.url)) and reserva.get(d, 0) <= ahora]
    plan_id = f"{pais}-{time.strftime('%Y%m%d%H%M%S', time.gmtime(ahora))}-{cola.db.execute('select count(*) from planes').fetchone()[0] + 1}"
    tareas = 0
    for p in repartir(con_pagina, cfg["plan"]["tareas_por_plan"]):
        tareas += encolar_lectura(cola, p.pais, p.agente, {"clave": p.clave, "codigo": p.codigo, "universidad": p.universidad, "programa": p.programa,
                                                          "nivel": p.nivel, "campos": p.faltan, "url": p.url, "sitio": fuentes.sitio_de(p.codigo, p.url),
                                                          "archivo": p.archivo, "borrados": p.borrados}, cfg, plan_id) is not None
    # One task finds the pages of a whole institution: its sitemap is read once.
    sin_pagina: dict[str, list[Programa]] = {}
    for p in nuevos:
        if not p.url and p.codigo in fuentes.sitio and reserva.get(fuentes.sitio[p.codigo], 0) <= ahora:
            sin_pagina.setdefault(p.codigo, []).append(p)
    for codigo, suyos in sorted(sin_pagina.items(), key=lambda x: -len(x[1])):
        if tareas >= cfg["plan"]["tareas_por_plan"]:
            break
        tareas += cola.agregar(f"ubicar:{pais}:{codigo}", "ubicar", pais, pais, {
            "codigo": codigo, "universidad": suyos[0].universidad, "sitio": fuentes.sitio[codigo],
            "programas": [{"clave": p.clave, "programa": p.programa, "nivel": p.nivel, "agente": p.agente, "campos": p.faltan, "archivo": p.archivo, "borrados": p.borrados}
                          for p in suyos]}, dominio=dominio("https://" + fuentes.sitio[codigo]), prioridad=40, plan_id=plan_id,
            max_intentos=cfg["cola"]["max_intentos"]) is not None
    if not tareas:
        return None
    e = cfg["expectativas"]
    abrir_plan(cola, plan_id, pais, f"Completar {tareas} huecos de {PAISES[pais][1]}", e, "codigo")
    return plan_id


def abrir_plan(cola: c.Cola, plan_id: str, pais: str, objetivo: str, expectativas: dict[str, float], creado_por: str) -> None:
    cola.db.execute("insert into planes (id, creado_por, pais, objetivo, expectativas, creado) values (?,?,?,?,?,?)",
                    (plan_id, creado_por, pais, objetivo, json.dumps(expectativas), cola.reloj()))
    cola.evento("GES", f"plan abierto: {objetivo}", detalle=plan_id)


def encolar_lectura(cola: c.Cola, pais: str, agente: str, datos: dict, cfg: dict, plan_id: str | None, prioridad: int = 50) -> str | None:
    return cola.agregar(f"leer:{datos['clave']}", "leer", agente, pais, datos, nivel=datos["nivel"], dominio=dominio(datos["url"]),
                        prioridad=prioridad, plan_id=plan_id, max_intentos=cfg["cola"]["max_intentos"])


def releer_en(cola: c.Cola, clave: str, url: str) -> bool:
    """An offer whose page was not its own gets another one and goes back to the queue, once for each page."""
    return bool(cola.db.execute("update tareas set estado = 'pendiente', intentos = 0, resultado = null, motivo = null, datos = json_set(datos, '$.url', ?) where clave = ? "
                                "and estado = 'sin_dato' and json_extract(datos, '$.url') <> ? returning id", (url, f"leer:{clave}", url)).fetchall())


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
