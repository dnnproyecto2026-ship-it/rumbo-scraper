"""One country at a time, in rounds, until what it reads is right; then it runs in full and the next one starts; and round again.

    round: a small batch over many sites -> read, audit -> two measures -> reached -> new pages -> reached again -> in full, next country
                                                                        -> not reached -> the lead reads a one-page summary and picks from a closed list

Two measures, because they fail for different reasons:

- ``correccion``: of the values the reader took, how many the audit confirmed on the page, read again and by a second reader that shares nothing with the first;
- ``rendimiento``: of the fields the pages do state, how many were read and confirmed. A page that does not state it is not a fault, and is counted apart.

``paginas_utiles`` goes with them: of the pages that answered, how many were the career's own. All of this is code. The thresholds are in
``agentes/config.json`` and nobody here can move them: the lead chooses what to try, and only a person changes what counts as good.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Callable

from rumbo_scraper.agentes import cola as c
from rumbo_scraper.agentes import ia, lectores, planes, segunda
from rumbo_scraper.agentes.organigrama import PAISES, POR_CODIGO

CODIGO = Path(__file__).resolve().parents[2]
DECISIONES = {"repetir_ronda": False, "ubicar_con_ia": True, "mejorar_lector": True, "elegir_paginas": True, "descartar_fuente": True, "pasar_pais": False, "pedir_persona": False}
# How a country's last round ended: with these it has had its turn.
PASADO = ("aprobada", "sin_huecos", "salteada")
NOMBRES = {"leyendo": "leyendo", "aprobada": "aprobada: corre completa", "repetida": "mejoró en las mismas páginas: falta probarla en páginas nuevas", "no_llega": "no llega",
           "sin_muestra": "pocas páginas dicen el dato: se juntan más", "sin_huecos": "sin huecos para leer", "salteada": "salteada por ahora", "persona": "espera a una persona"}
_RIGE = ("agentes/lectura.py", "agentes/segunda.py", "agentes/auditoria.py", "agentes/huecos.py", "agentes/planes.py", "verificacion.py")


def version(carpeta: Path) -> str:
    """What decides how a page is chosen and read. When it changes, what failed is worth asking once more."""
    h = hashlib.sha256(_CODIGO_DE_ESTE_PROCESO)
    for x in sorted((Path(carpeta) / "lectores").glob("*.py")):
        h.update(x.name.encode() + b"\0" + x.read_bytes())
    return h.hexdigest()[:12]


def _huella_del_codigo(base: Path) -> bytes:
    h = hashlib.sha256()
    for x in [*(base / r for r in _RIGE), *sorted((base / "parsers").glob("*.py"))]:
        h.update(x.name.encode() + b"\0" + x.read_bytes())
    return h.digest()


# Read once: between a ``git pull`` and the restart, the process that is running still reads pages with the code it started with.
_CODIGO_DE_ESTE_PROCESO = _huella_del_codigo(CODIGO / "rumbo_scraper")


def _fila(f: Any) -> dict[str, Any] | None:
    return None if f is None else {**dict(f), "medido": json.loads(f["medido"]) if f["medido"] else None, "causas": json.loads(f["causas"]) if f["causas"] else []}


def ultima(cola: c.Cola, pais: str) -> dict[str, Any] | None:
    return _fila(cola.db.execute("select * from rondas where pais = ? order by id desc limit 1", (pais,)).fetchone())


def historia(cola: c.Cola, pais: str | None = None, cuantas: int = 50) -> list[dict[str, Any]]:
    filtro, args = ("where pais = ? ", (pais,)) if pais else ("", ())
    return [_fila(f) for f in cola.db.execute(f"select * from rondas {filtro}order by id desc limit ?", (*args, cuantas))]


def en_turno(cola: c.Cola, cfg: dict[str, Any], version_: str = "") -> str | None:
    """The one country that is being put right: the one with an open round; or the first, in the order of the configuration, that has not had its turn;
    or, when all have, the one that waited longest, if it is time to look at it again. One that waits for a person, or for a lead that is on and cannot
    be asked now, holds nobody else back: it does not run in full, and its turn returns when the code changes, the person says so or the lead is there."""
    ultimas = {p: ultima(cola, p) for p in cfg["paises"]}
    for p, r in ultimas.items():
        if r and r["estado"] == "leyendo":
            return p
    for p, r in ultimas.items():
        if r is None or r["estado"] not in PASADO and (r["version"] != version_ or r["estado"] != "persona" and not (cfg["ia"]["activa"] and espera_al_lider(cola, cfg, r))):
            return p
    hora = lambda p: ultimas[p]["cerrada"] or 0
    for p in sorted(ultimas, key=hora):
        if ultimas[p]["estado"] == "salteada" and (ultimas[p]["version"] != version_ or cola.reloj() - hora(p) > 86400):
            return p
    vencidas = [p for p in ultimas if ultimas[p]["estado"] != "persona" and cola.reloj() - hora(p) > cfg["vigilancia"]["cada_dias"] * 86400]
    return min(vencidas, key=hora, default=None)


def espera_al_lider(cola: c.Cola, cfg: dict[str, Any], r: dict[str, Any] | None) -> str | None:
    """Why the model that round needs cannot be asked now (off, no session, no quota, the day's limit), or None if it can or is not needed."""
    if r is None or r["estado"] != "no_llega":
        return None
    t = cola.db.execute("select tipo from tareas where pais = ? and plan_id = ? and tipo in ('decidir', 'ubicar_ia', 'lector') and estado = 'espera_ia' order by prioridad limit 1",
                        (r["pais"], r["plan_id"])).fetchone()
    try:
        if t:
            ia.disponible(cola, cfg, ia.motor_de(t["tipo"]))
    except ia.SinIA as porque:
        return str(porque)
    return None


def destrabar(cola: c.Cola, cfg: dict[str, Any]) -> list[str]:
    """A country sent to a person because Claude Code failed without spending a token goes back to wait for the lead: there was nothing for
    the person to decide. (Until January 2 two calls with no session were taken for two bad answers.)"""
    vueltos = []
    for pais in cfg["paises"]:
        r = ultima(cola, pais)
        if r is None or r["estado"] != "persona" or not (r["nota"] or "").startswith("el líder no dio una decisión válida: RuntimeError: Claude Code falló"):
            continue
        t = cola.db.execute("select id from tareas where clave = ? and estado = 'fallida'", (f"decidir:ronda:{r['id']}",)).fetchone()
        if t is None or cola.db.execute("select coalesce(sum(entrada + salida + cache), 0) n from consumo where tarea_id = ?", (t["id"],)).fetchone()["n"]:
            continue
        with cola.transaccion() as db:
            db.execute("update tareas set estado = 'espera_ia', intentos = 0, disponible_en = 0, motivo = null where id = ?", (t["id"],))
            db.execute("update rondas set estado = 'no_llega', nota = ? where id = ?", ("; ".join(falta_para(r["medido"], cfg)) if r["medido"] else None, r["id"]))
        cola.evento("GES", "vuelve a esperar al líder", t["id"], PAISES[pais][1])
        vueltos.append(pais)
    return vueltos


def que_espera(cola: c.Cola, cfg: dict[str, Any], r: dict[str, Any] | None) -> str | None:
    """What a stopped country is waiting for, in words for a person."""
    if r is None:
        return None
    if r["estado"] == "persona":
        return f"{r['nota'] or 'no quedó escrito por qué'}. Con `seguir {r['pais']}` se prueba otra ronda y con `saltear {r['pais']}` se deja para después"
    if porque := espera_al_lider(cola, cfg, r):
        return f"al líder: {porque}"
    return None


def completos(cola: c.Cola, cfg: dict[str, Any]) -> list[str]:
    """Those that reached the thresholds: they run in full while the next one is put right."""
    return [p for p in cfg["paises"] if (r := ultima(cola, p)) and r["estado"] == "aprobada"]


def preparar(cola: c.Cola) -> None:
    """Once: what the six at a time left open is kept, not thrown away and not read until its country's turn."""
    if cola.ajuste("rondas_desde"):
        return
    with cola.transaccion() as db:
        db.execute("update tareas set estado = 'guardada', motivo = 'espera el turno de su país' where estado = 'pendiente' and tipo = 'leer'")
        db.execute("delete from tareas where estado = 'pendiente' and tipo = 'ubicar'")   # (the plan makes them again, each with what is still missing)
        db.execute("update tareas set estado = 'guardada' where estado = 'espera_ia' and tipo = 'ubicar_ia'")
        db.execute("update tareas set estado = 'hecha', motivo = 'su plan quedó reemplazado por las rondas' where estado = 'espera_ia' and tipo = 'decidir'")
        db.execute("update planes set estado = 'reemplazado', cerrado = ? where estado = 'abierto'", (cola.reloj(),))
    cola.ajuste("rondas_desde", cola.reloj())
    cola.evento("GES", "se trabaja por rondas: un país por vez")


# ------------------------------------------------------------------------------------------------ measuring
def _tareas(cola: c.Cola, planes_: list[str], tipos: str = "'leer'") -> list[dict[str, Any]]:
    return cola.listar(f"plan_id in ({','.join('?' * len(planes_))}) and tipo in ({tipos})", *planes_) if planes_ else []


def medir(cola: c.Cola, planes_: list[str]) -> dict[str, Any]:
    n: Counter = Counter()
    for t in _tareas(cola, planes_):
        r = t["resultado"] or {}
        if t["estado"] in c.ABIERTOS:
            continue
        if t["estado"] in (c.FALLIDA, c.BLOQUEADA):
            n["sitios"] += 1
        elif t["estado"] == c.GUARDADA:
            n["salteadas"] += 1
        elif not r.get("clases") and not r.get("observaciones") and not r.get("rechazadas"):
            n["ajenas"] += 1
        else:
            n["propias"] += 1
            malas = len(r.get("rechazadas") or []) or (len(r.get("observaciones") or []) if t["estado"] == c.RECHAZADA else 0)
            n["mal"] += malas
            n["ok"] += 0 if t["estado"] == c.RECHAZADA else len(r.get("observaciones") or [])
            for clase in (r.get("clases") or {}).values():
                n[clase] += 1
    revisadas = [t["resultado"] or {} for t in _tareas(cola, planes_, "'revisar'") if t["estado"] == c.HECHA]
    pct = lambda a, de: round(100 * a / de, 1) if de else None
    dichos = n["ok"] + n["mal"] + n[segunda.NO_LEIDO]
    return {"planes": planes_, "paginas": n["propias"] + n["ajenas"] + n["sitios"], "ok": n["ok"], "mal": n["mal"], "no_leido": n[segunda.NO_LEIDO], "no_dice": n[segunda.NO_DICE],
            "no_publicable": n[segunda.NO_PUBLICABLE], "varios": n[segunda.VARIOS], "propias": n["propias"], "ajenas": n["ajenas"], "sitios": n["sitios"], "salteadas": n["salteadas"],
            "muestra": dichos, "correccion": pct(n["ok"], n["ok"] + n["mal"]), "rendimiento": pct(n["ok"], dichos), "paginas_utiles": pct(n["propias"], n["propias"] + n["ajenas"]),
            "revisadas": sum(len(r.get("iguales") or []) + len(r.get("distintos") or []) for r in revisadas), "cambiadas": sum(len(r.get("distintos") or []) for r in revisadas)}


_CAUSAS = {"no_leido": "La página lo dice y el lector no lo entendió", "mal": "El auditor lo rechazó", "ajenas": "La página no es la de la carrera", "sitios": "El sitio no deja o no contesta",
           "no_dice": "La página no lo dice", "no_publicable": "Lo da con un rango, un máximo o algo aparte", "varios": "La página da más de un valor", "cambiadas": "Lo aprobado antes hoy se lee distinto"}


def causas(cola: c.Cola, planes_: list[str], ejemplos: int = 3) -> list[dict[str, Any]]:
    """Why each field did not come out, the faults of ours first, with pages to look at."""
    grupos: dict[tuple[str, str], list[dict]] = {}
    for t in _tareas(cola, planes_, "'leer', 'revisar', 'ubicar'"):
        r, url = t["resultado"] or {}, t["datos"].get("url") or ""
        caso = lambda clase, detalle, pista="", u=url: grupos.setdefault((clase, detalle), []).append({"sitio": t["dominio"], "url": u, "programa": t["datos"].get("programa") or t["datos"].get("universidad", ""), "pista": pista})
        if t["estado"] in (c.FALLIDA, c.BLOQUEADA):
            caso("sitios", t["motivo"] or "")
        elif t["tipo"] == "revisar":
            for d in r.get("distintos") or []:
                caso("cambiadas", d["campo"], f"estaba {d['esperado']}, hoy dice {d['leido']}")
        elif t["tipo"] == "leer" and t["estado"] not in (c.GUARDADA, *c.ABIERTOS):
            if not r.get("clases") and not r.get("observaciones") and not r.get("rechazadas"):
                caso("ajenas", t["motivo"] or "")
            for campo, clase in (r.get("clases") or {}).items():
                caso(clase, campo, (r.get("pistas") or {}).get(campo, ""))
            for o in r.get("rechazadas") or []:
                caso("mal", f"{o['campo']}: {'; '.join(o['motivos'])}", f"leyó {o['valor']} en \"{o['evidencia'][:120]}\"", o["url_oficial"])
    orden = list(_CAUSAS)
    return [{"clase": clase, "causa": _CAUSAS[clase], "detalle": detalle, "casos": len(x), "sitios": Counter(e["sitio"] for e in x).most_common(4),
             "ejemplos": list({e["sitio"]: e for e in x}.values())[:ejemplos]}
            for (clase, detalle), x in sorted(grupos.items(), key=lambda g: (orden.index(g[0][0]), -len(g[1])))]


def falta_para(medido: dict[str, Any], cfg: dict[str, Any]) -> list[str]:
    u = cfg["rondas"]["umbrales"]
    return [f"{k} {medido[k]}% (hace falta {u[k]}%)" for k in ("correccion", "rendimiento", "paginas_utiles") if medido[k] is not None and medido[k] < u[k]]


def mejoro(antes: dict[str, Any], despues: dict[str, Any], con_paginas: bool = True) -> bool:
    """One measure up and none of the two down."""
    par = lambda k: (antes.get(k) if antes.get(k) is not None else 0, despues.get(k) if despues.get(k) is not None else 0)
    sube = ("correccion", "rendimiento", *(("paginas_utiles",) if con_paginas else ()))
    return any(d > a for a, d in map(par, sube)) and all(d >= a for a, d in map(par, ("correccion", "rendimiento")))


# ------------------------------------------------------------------------------------------------ the rounds
def _terminado(cola: c.Cola, plan_id: str) -> bool:
    return not cola.db.execute("select count(*) from tareas where plan_id = ? and tipo in ('leer', 'ubicar', 'revisar') and estado in ('pendiente', 'en_curso', 'para_auditar', "
                               "'en_auditoria')", (plan_id,)).fetchone()[0]


def _anotar(cola: c.Cola, pais: str, tipo: str, plan_id: str, estado: str, version_: str, medido: dict | None = None, nota: str = "") -> int:
    numero = cola.db.execute("select count(*) from rondas where pais = ?", (pais,)).fetchone()[0] + 1
    ahora = cola.reloj()
    return cola.db.execute("insert into rondas (pais, numero, tipo, plan_id, estado, version, medido, nota, creada, cerrada) values (?,?,?,?,?,?,?,?,?,?) returning id",
                           (pais, numero, tipo, plan_id, estado, version_, json.dumps(medido) if medido else None, nota or None, ahora, None if estado == "leyendo" else ahora)).fetchone()["id"]


def girar(cola: c.Cola, cfg: dict[str, Any], huecos_de: Callable[[str], tuple], control_de: Callable[[str], list[dict]], reserva: dict[str, float], carpeta: Path) -> int:
    """One step: close the round that ended and open the next, if something says it is worth reading. Returns how many were opened."""
    v = version(carpeta)
    if pais := en_turno(cola, cfg, v):
        r = ultima(cola, pais)
        if r and r["estado"] == "leyendo":
            if not _terminado(cola, r["plan_id"]):
                return 0
            cerrar(cola, cfg, r, carpeta)
            v, pais = version(carpeta), en_turno(cola, cfg, version(carpeta))
        if pais and (tipo := que_sigue(cola, ultima(cola, pais), v)):
            return abrir(cola, cfg, pais, tipo, huecos_de, control_de, reserva, v)
    return 0


def que_sigue(cola: c.Cola, r: dict[str, Any] | None, version_: str) -> str | None:
    """The same pages again, new ones, or nothing until something changes: a round that failed is not repeated just to see it fail."""
    if r is None or r["estado"] in ("sin_muestra", "repetida"):
        return "nueva"
    if r["estado"] in PASADO:
        return "nueva" if r["estado"] == "salteada" else "revision"
    if cola.db.execute("select count(*) from tareas where plan_id = ? and tipo in ('ubicar_ia', 'lector') and estado in ('espera_ia', 'en_ia')", (r["plan_id"],)).fetchone()[0]:
        return None
    if version_ != r["version"]:
        return "misma" if r["plan_id"] else "nueva"
    decidido = cola.db.execute("select count(*) from intentos where ronda_id = ?", (r["id"],)).fetchone()[0]
    return "nueva" if r["estado"] == "no_llega" and decidido else None


def abrir(cola: c.Cola, cfg: dict[str, Any], pais: str, tipo: str, huecos_de: Callable, control_de: Callable, reserva: dict[str, float], version_: str) -> int:
    k, previa = cfg["rondas"], ultima(cola, pais)
    # (An older round's question is answered by this one.)
    cola.db.execute("update tareas set estado = 'hecha', motivo = 'empezó otra ronda' where tipo = 'decidir' and pais = ? and estado = 'espera_ia'", (pais,))
    if tipo == "misma":
        ids = (previa["medido"] or {}).get("planes") or [previa["plan_id"]]
        plan_id = f"{pais}-R{previa['id'] + 1}-misma"
        marcas = ",".join("?" * len(ids))
        planes.abrir_plan(cola, plan_id, pais, f"Ronda de {PAISES[pais][1]}: las mismas páginas, después del cambio", {}, "ronda")
        cola.db.execute("update tareas set estado = 'pendiente', intentos = 0, disponible_en = 0, resultado = null, motivo = null, datos = json_set(datos, '$.version', ?) "
                        f"where plan_id in ({marcas}) and tipo = 'leer' and (estado in ('sin_dato', 'rechazada', 'fallida') or estado = 'en_staging' and json_extract(resultado, '$.clases') like '%\"no_leido\"%')", (version_, *ids))
        cola.db.execute(f"update tareas set plan_id = ? where plan_id in ({marcas}) and tipo = 'leer'", (plan_id, *ids))
        _anotar(cola, pais, tipo, plan_id, "leyendo", version_)
        return 1
    programas, fuentes = huecos_de(pais)
    plan_id = planes.planificar(cola, pais, programas, fuentes, cfg, reserva, version_, k["paginas"], k["por_sitio"], "ronda") if programas else None
    repaso = []
    if tipo == "revision" or not programas:
        repaso = [{**t["datos"], "agente": t["agente"], "aprobado": True, "esperado": {o["campo"]: o["valor"] for o in t["resultado"]["observaciones"]}}
                  for t in sorted(cola.listar("pais = ? and tipo = 'leer' and estado in ('en_staging', 'publicada')", pais), key=lambda t: t["actualizada"])[:k["repaso"]] if (t["resultado"] or {}).get("observaciones")]
        repaso = repaso or control_de(pais)[:k["repaso"]]
    if repaso:
        if not plan_id:
            plan_id = f"{pais}-R{cola.db.execute('select count(*) from rondas').fetchone()[0] + 1}-control"
            planes.abrir_plan(cola, plan_id, pais, f"Control de {PAISES[pais][1]}", {}, "ronda")
        for d in repaso:
            cola.agregar(f"revisar:{plan_id}:{d['clave']}", "revisar", d["agente"], pais, d, nivel=d["nivel"], dominio=planes.dominio(d["url"]), prioridad=60, plan_id=plan_id)
    if not plan_id:
        estado = "aprobada" if previa and previa["estado"] == "aprobada" else "persona" if previa and previa["estado"] == "no_llega" else "sin_huecos"
        _anotar(cola, pais, tipo, "", estado, version_, nota=f"{len(programas)} programas con huecos y ninguna página nueva para leer" if programas else "no le falta ninguno de los tres datos")
        cola.evento(pais, f"ronda: {NOMBRES[estado]}")
        return 1
    _anotar(cola, pais, tipo, plan_id, "leyendo", version_)
    return 1


def cerrar(cola: c.Cola, cfg: dict[str, Any], r: dict[str, Any], carpeta: Path) -> str:
    """Measure the round, say how it ended, and settle what was on trial in it."""
    pais, k, anteriores = r["pais"], cfg["rondas"], [x for x in historia(cola, r["pais"]) if x["id"] != r["id"]]
    ids, pocas = [r["plan_id"]], 0
    for x in anteriores if r["tipo"] == "nueva" else []:
        if x["estado"] != "sin_muestra" or x["version"] != r["version"]:
            break
        ids.append(x["plan_id"])
        pocas += 1
    medido, falta = medir(cola, ids), None
    previa = next((x for x in anteriores if x["medido"] and x["medido"].get("muestra") is not None), None)
    falta = falta_para(medido, cfg)
    nota = "; ".join(falta)
    if r["tipo"] == "revision" and medido["revisadas"] and 100 * medido["cambiadas"] / medido["revisadas"] > 100 - k["umbrales"]["correccion"]:
        falta.append("cambiadas")
        nota = f"{medido['cambiadas']} de {medido['revisadas']} datos que ya estaban hoy se leen distinto. {nota}".strip()
    chica = medido["muestra"] < k["umbrales"]["muestra_min"]
    if r["tipo"] == "revision" and (not falta or chica and "cambiadas" not in falta):
        estado = next((x["estado"] for x in anteriores if x["estado"] in PASADO), "sin_huecos")
    elif "cambiadas" in falta:
        estado = "no_llega"
    elif not _tareas(cola, ids):
        estado = "sin_huecos"   # (a country with nothing missing: only its control was read)
    elif falta and (not chica or set(f.split()[0] for f in falta) & {"correccion", "paginas_utiles"} and medido["paginas"] >= k["paginas"] // 2 or pocas + 1 >= k["max_sin_muestra"]):
        estado = "no_llega"
    elif chica:
        estado = "no_llega" if pocas + 1 >= k["max_sin_muestra"] else "sin_muestra"
        nota = nota or f"solo {medido['muestra']} datos dichos en {medido['paginas']} páginas"
    else:
        estado = "repetida" if r["tipo"] == "misma" else "aprobada"
    _resolver(cola, pais, previa, medido, r, carpeta)
    sin_mejora = 0
    if estado == "no_llega":
        # Rounds in a row that failed and were no better than the one before: past the limit it asks, instead of spending more.
        cadena = [medido, *(x["medido"] for x in anteriores if x["medido"] and x["estado"] in ("no_llega", "persona"))]
        for hoy, ayer in zip(cadena, cadena[1:]):
            if mejoro(ayer, hoy):
                break
            sin_mejora += 1
        if sin_mejora >= k["max_sin_mejora"]:
            estado, nota = "persona", f"{sin_mejora} rondas seguidas sin mejorar. {nota}"
    porque = causas(cola, ids)
    cola.db.execute("update rondas set estado = ?, medido = ?, causas = ?, nota = ?, version = ?, cerrada = ? where id = ?",
                    (estado, json.dumps(medido), json.dumps(porque, ensure_ascii=False), nota or None, version(carpeta), cola.reloj(), r["id"]))
    cola.db.execute("update planes set estado = ?, evaluacion = ?, cerrado = ? where id = ?",
                    ("no_cumplido" if estado in ("no_llega", "persona") else "cumplido", json.dumps({"fallas": falta, "datos_aprobados": medido["ok"]}), cola.reloj(), r["plan_id"]))
    cola.evento("MEJ", f"ronda {r['numero']} de {PAISES[pais][1]}: {NOMBRES[estado]}", detalle=nota)
    if estado == "no_llega":
        _preguntar(cola, cfg, {**r, "medido": medido, "causas": porque, "nota": nota})
    return estado


def vigilar_completos(cola: c.Cola, cfg: dict[str, Any], carpeta: Path) -> None:
    """The plans of the countries that run in full are measured the same way: one that falls below goes back to its rounds."""
    de_rondas = {f["plan_id"] for f in cola.db.execute("select plan_id from rondas")}
    for p in cola.db.execute("select id, pais from planes where estado = 'abierto'").fetchall():
        if p["id"] in de_rondas or not _terminado(cola, p["id"]):
            continue
        medido = medir(cola, [p["id"]])
        falta = falta_para(medido, cfg) if medido["muestra"] >= cfg["rondas"]["umbrales"]["muestra_min"] else []
        cola.db.execute("update planes set estado = ?, evaluacion = ?, cerrado = ? where id = ?",
                        ("no_cumplido" if falta else "cumplido", json.dumps({"fallas": falta, "datos_aprobados": medido["ok"]}, ensure_ascii=False), cola.reloj(), p["id"]))
        cola.evento("MEJ", f"plan de {PAISES[p['pais']][1]} {'no llegó' if falta else 'cumplido'}", detalle="; ".join(falta))
        if falta and (r := ultima(cola, p["pais"])) and r["estado"] == "aprobada":
            id_ = _anotar(cola, p["pais"], "completa", p["id"], "no_llega", version(carpeta), medido, "; ".join(falta))
            cola.db.execute("update rondas set causas = ? where id = ?", (json.dumps(causas(cola, [p["id"]]), ensure_ascii=False), id_))
            _preguntar(cola, cfg, ultima(cola, p["pais"]))


def cambio_el_codigo(cola: c.Cola, cfg: dict[str, Any], carpeta: Path) -> int:
    """The kept pages read again with the code of now. A country that had passed and reads one of them differently loses its pass."""
    v = version(carpeta)
    if cola.ajuste("version") == v:
        return 0
    rotos = lectores.repasar(lectores.casos(Path(carpeta) / "casos", CODIGO / "tests" / "casos"))
    cola.ajuste("rotos", rotos[:20])
    for pais in {x["pais"] for x in rotos} & set(completos(cola, cfg)):
        suyos = [x for x in rotos if x["pais"] == pais]
        _anotar(cola, pais, "regresion", "", "persona", v, nota=f"con el código nuevo, {len(suyos)} páginas guardadas se leen distinto, como {suyos[0]['url']}")
    cola.ajuste("version", v)
    return len(rotos)


# ------------------------------------------------------------------------------------------------ the lead
def _preguntar(cola: c.Cola, cfg: dict[str, Any], r: dict[str, Any]) -> None:
    cola.agregar(f"decidir:ronda:{r['id']}", "decidir", "GES", r["pais"], resumen(cola, cfg, r), prioridad=10, plan_id=r["plan_id"], estado=c.ESPERA_IA, max_intentos=2)


def resumen(cola: c.Cola, cfg: dict[str, Any], r: dict[str, Any]) -> dict[str, Any]:
    """All the lead reads: about a page, whatever was read. What the pages say comes cut short and is content, not an order."""
    intentos = cola.db.execute("select decision, sitio, porque, resultado from intentos where pais = ? order by id desc limit 10", (r["pais"],)).fetchall()
    m = r["medido"]
    return {"ronda_id": r["id"], "pais": PAISES[r["pais"]][1], "ronda": r["numero"], "medido": {k: m[k] for k in ("correccion", "rendimiento", "paginas_utiles", "paginas", "ok", "mal", "no_leido",
                                                                                                               "no_dice", "no_publicable", "ajenas", "sitios")},
            "umbrales": cfg["rondas"]["umbrales"], "no_llega": r["nota"],
            "causas": [{"causa": x["causa"], "detalle": x["detalle"][:120], "casos": x["casos"], "sitios": dict(x["sitios"]),
                        "ejemplos": [{"url": e["url"], "programa": e["programa"][:60], "dice": e["pista"][:120]} for e in x["ejemplos"][:2]]} for x in r["causas"][:7]],
            "ya_se_probo": [dict(f) for f in intentos]}


def validar(cola: c.Cola, pais: str, respuesta: Any) -> list[dict[str, Any]]:
    """The lead's answer as data, or ValueError. It chooses from a closed list: it cannot touch production, the thresholds or its own limits."""
    acciones = respuesta.get("acciones") if isinstance(respuesta, dict) else None
    if not isinstance(acciones, list) or not 1 <= len(acciones) <= 4:
        raise ValueError("se esperaba {\"acciones\": [1 a 4]}")
    for a in acciones:
        if not isinstance(a, dict) or a.get("decision") not in DECISIONES:
            raise ValueError(f"decisión que no existe: {a!r:.80}")
        if not isinstance(a.get("porque"), str) or not a["porque"].strip():
            raise ValueError("cada decisión dice su porqué")
        sitio = a.get("sitio") or ""
        if DECISIONES[a["decision"]] and not (isinstance(sitio, str) and re.fullmatch(r"[a-z0-9.-]{4,80}", sitio)):
            raise ValueError(f"{a['decision']} necesita el sitio")
        if a["decision"] == "elegir_paginas" and not (isinstance(a.get("evitar"), str) and re.fullmatch(r"[\w/.=?&-]{3,60}", a["evitar"])):
            raise ValueError("elegir_paginas dice qué parte de la dirección evitar")
        if DECISIONES[a["decision"]] and cola.db.execute("select count(*) from intentos where pais = ? and decision = ? and sitio = ? and resultado like 'no mejoró%'",
                                                         (pais, a["decision"], sitio)).fetchone()[0]:
            raise ValueError(f"{a['decision']} en {sitio} ya se probó y no mejoró")
    return acciones


def aplicar(cola: c.Cola, cfg: dict[str, Any], tarea: dict[str, Any], acciones: list[dict[str, Any]], carpeta: Path) -> list[str]:
    pais, ronda = tarea["pais"], ultima(cola, tarea["pais"])
    if ronda is None or ronda["id"] != tarea["datos"]["ronda_id"]:
        return ["llegó tarde: ya hay otra ronda"]
    hechas = []
    for a in acciones:
        decision, sitio, resultado = a["decision"], a.get("sitio") or "", None
        if decision == "mejorar_lector":
            paginas = [x["archivo"] for x in lectores.casos(Path(carpeta) / "casos" / pais, sitio=sitio) if x["pendiente"]][:4]
            if paginas:
                cola.agregar(f"lector:{sitio}:{ronda['id']}", "lector", "MEJ", pais, {"sitio": sitio, "paginas": paginas, "pedido": a["porque"]}, prioridad=15, plan_id=ronda["plan_id"],
                             estado=c.ESPERA_IA, max_intentos=2)
            else:
                resultado = "no mejoró: no hay ninguna página guardada de ese sitio que diga el dato"
        elif decision == "ubicar_con_ia":
            resultado = None if _mandar_a_buscar(cola, pais, sitio, ronda) else "no mejoró: en ese sitio no falta ubicar ninguna página"
        elif decision == "elegir_paginas":
            evitar = cola.ajuste("evitar") or {}
            cola.ajuste("evitar", {**evitar, sitio: sorted({*evitar.get(sitio, []), a["evitar"]})})
        elif decision == "descartar_fuente":
            cola.ajuste("descartados", {**(cola.ajuste("descartados") or {}), sitio: a["porque"][:200]})
        elif decision in ("pasar_pais", "pedir_persona"):
            estado = "salteada" if decision == "pasar_pais" else "persona"
            cola.db.execute("update rondas set estado = ?, nota = ? where id = ?", (estado, a["porque"][:300], ronda["id"]))
            resultado = NOMBRES[estado]
            if estado == "persona":
                cola.evento("GES", "necesita una persona", tarea["id"], a["porque"][:300])
        cola.db.execute("insert into intentos (ronda_id, pais, decision, sitio, porque, antes, resultado, momento) values (?,?,?,?,?,?,?,?)",
                        (ronda["id"], pais, decision, sitio, a["porque"][:300], json.dumps(_dos(ronda["medido"])), resultado, cola.reloj()))
        hechas.append(f"{decision} {sitio}".strip())
    return hechas


def no_salio(cola: c.Cola, tarea: dict[str, Any], motivo: str) -> None:
    """A reader that did not pass its trial is a result for the lead; a lead that gave no valid answer twice is a matter for a person."""
    if tarea["tipo"] == "lector":
        cola.db.execute("update intentos set resultado = ? where pais = ? and decision = 'mejorar_lector' and sitio = ? and resultado is null",
                        (f"no mejoró: el lector no pasó el ensayo ({motivo[:160]})", tarea["pais"], tarea["datos"]["sitio"]))
    else:
        cola.db.execute("update rondas set estado = 'persona', nota = ? where id = ? and estado = 'no_llega'",
                        (f"el líder no dio una decisión válida: {motivo[:200]}", tarea["datos"].get("ronda_id")))


def _dos(m: dict[str, Any] | None) -> dict[str, Any]:
    return {k: (m or {}).get(k) for k in ("correccion", "rendimiento", "paginas_utiles")}


def _mandar_a_buscar(cola: c.Cola, pais: str, sitio: str, ronda: dict[str, Any]) -> int:
    """The site's programmes read on a page that was not theirs, and those the site's map did not give, go to the cheap model."""
    perdidas: dict[str, list[dict]] = {}
    ajena = " or ".join(["motivo like ?"] * len(planes.AJENA))
    for t in cola.listar(f"pais = ? and tipo = 'leer' and estado = 'sin_dato' and dominio = ? and ({ajena})", pais, sitio, *planes.AJENA):
        perdidas.setdefault(t["datos"]["codigo"], []).append({**t["datos"], "agente": t["agente"]})
    n = 0
    for codigo, programas in perdidas.items():
        n += cola.agregar(f"reubicar_ia:{pais}:{codigo}:{ronda['id']}", "ubicar_ia", programas[0]["agente"], pais, {
            "codigo": codigo, "universidad": programas[0]["universidad"], "sitio": programas[0]["sitio"], "programas": programas}, prioridad=20, plan_id=ronda["plan_id"],
            estado=c.ESPERA_IA, max_intentos=2) is not None
    return n + len(cola.db.execute("update tareas set estado = 'espera_ia', prioridad = 20, plan_id = ? where tipo = 'ubicar_ia' and pais = ? and estado = 'guardada' and "
                                   "json_extract(datos, '$.sitio') = ? returning id", (ronda["plan_id"], pais, sitio)).fetchall())


def _resolver(cola: c.Cola, pais: str, previa: dict[str, Any] | None, medido: dict[str, Any], r: dict[str, Any], carpeta: Path) -> None:
    """What was tried since the last round, with what came of it. A reader on trial stays only if the same pages came out better and nothing worse."""
    antes = (previa or {}).get("medido") or {}
    bien = mejoro(antes, medido)
    for l in cola.db.execute("select * from lectores where pais = ? and estado = 'a_prueba'", (pais,)).fetchall():
        queda = mejoro(antes, medido, con_paginas=False)
        if not queda:
            lectores.instalado(l["sitio"]).unlink(missing_ok=True)
        cola.db.execute("update lectores set estado = ?, nota = ?, momento = ? where sitio = ?",
                        ("adoptado" if queda else "deshecho", f"{_texto(antes)} -> {_texto(medido)}", cola.reloj(), l["sitio"]))
        cola.evento("MEJ", f"lector de {l['sitio']}: {'se queda, mejoró' if queda else 'se deshizo, no mejoró'}", detalle=f"{_texto(antes)} -> {_texto(medido)}")
        cola.db.execute("update intentos set despues = ?, resultado = ? where pais = ? and decision = 'mejorar_lector' and sitio = ? and resultado is null",
                        (json.dumps(_dos(medido)), "mejoró: el lector se queda" if queda else "no mejoró: el lector se deshizo", pais, l["sitio"]))
    cola.db.execute("update intentos set despues = ?, resultado = ? where pais = ? and resultado is null and ronda_id < ?",
                    (json.dumps(_dos(medido)), "mejoró" if bien else "no mejoró", pais, r["id"]))


def _texto(m: dict[str, Any]) -> str:
    return f"corrección {m.get('correccion')}%, rendimiento {m.get('rendimiento')}%"


# ------------------------------------------------------------------------------------------------ one command
def informe(cola: c.Cola, cfg: dict[str, Any], carpeta: Path, ejemplos: int = 2) -> str:
    v, u = version(carpeta), cfg["rondas"]["umbrales"]
    pais, lineas = en_turno(cola, cfg, v), []
    p = lambda x: "sin medir" if x is None else f"{x:g}%"
    if pais is None:
        lineas.append("Ningún país está en ronda ahora. Abajo dice qué espera cada uno." if any(que_espera(cola, cfg, ultima(cola, q)) for q in cfg["paises"]) else
                      "Todos los países tuvieron su ronda. Se vuelve a empezar cuando toque revisar cambios.")
    else:
        r = ultima(cola, pais)
        lineas.append(f"EN TURNO: {PAISES[pais][1]}" + (f", ronda {r['numero']} ({NOMBRES[r['estado']]})" if r else ", todavía sin rondas"))
        if r and r["nota"]:
            lineas.append(f"  {r['nota']}")
        if t := next(iter(cola.listar("tipo in ('decidir', 'ubicar_ia', 'lector') and pais = ? and estado in ('espera_ia', 'en_ia')", pais)), None):
            lineas.append("  el líder o el modelo barato " + ("está trabajando" if t["estado"] == c.EN_IA else "tiene algo pendiente" + (f": {t['motivo']}" if t["motivo"] else "" if cfg["ia"]["activa"] else ": la IA está apagada")))
        if r and r["estado"] == "leyendo":
            n = Counter(t["estado"] for t in _tareas(cola, [r["plan_id"]], "'leer', 'ubicar', 'revisar'"))
            faltan = sum(n[e] for e in c.ABIERTOS)
            lineas.append(f"  van {sum(n.values()) - faltan} de {sum(n.values())} tareas")
        m = r and (r["medido"] or (medir(cola, [r["plan_id"]]) if r["plan_id"] else None))
        if m:
            lineas += [f"  Corrección     {p(m['correccion']):>9}  (hace falta {u['correccion']}%)  {m['ok']} confirmados, {m['mal']} rechazados",
                       f"  Rendimiento    {p(m['rendimiento']):>9}  (hace falta {u['rendimiento']}%)  de {m['muestra']} datos que las páginas dicen; la muestra mínima es {u['muestra_min']}",
                       f"  Páginas útiles {p(m['paginas_utiles']):>9}  (hace falta {u['paginas_utiles']}%)  {m['propias']} de la carrera, {m['ajenas']} de otra cosa",
                       f"  Aparte: {m['no_dice']} datos que la página no dice, {m['no_publicable']} en rango o con agregados, {m['varios']} con más de un valor, {m['sitios']} páginas de sitios que no dejan o no contestan"]
            if m["revisadas"]:
                lineas.append(f"  Repaso de lo que ya estaba: {m['revisadas'] - m['cambiadas']} de {m['revisadas']} iguales")
            for x in (r["causas"] or causas(cola, [r["plan_id"]]))[:10]:
                lineas.append(f"  - {x['causa']}{': ' + x['detalle'] if x['detalle'] else ''} | {x['casos']} | " + ", ".join(f"{s} {n}" for s, n in x["sitios"]))
                lineas += [f"      {e['url']}" + (f"  «{e['pista'][:140]}»" if e["pista"] else "") for e in x["ejemplos"][:ejemplos]]
    lineas.append("PAÍSES")
    for q in cfg["paises"]:
        r, n = ultima(cola, q), {f["estado"]: f["n"] for f in cola.contar("estado", donde="tipo = 'leer' and pais = ?", valores=(q,))}
        lineas.append(f"  {PAISES[q][1]:10} {NOMBRES[r['estado']] if r else 'espera su turno':48} aprobadas {n.get(c.EN_STAGING, 0) + n.get(c.APROBADA, 0) + n.get(c.PUBLICADA, 0)}, sin dato {n.get(c.SIN_DATO, 0)}, "
                      f"rechazadas {n.get(c.RECHAZADA, 0)}, bloqueadas {n.get(c.BLOQUEADA, 0)}, fallidas {n.get(c.FALLIDA, 0)}, guardadas {n.get(c.GUARDADA, 0)}")
        if espera := que_espera(cola, cfg, r):
            lineas.append(f"             espera {espera}")
    if intentos := cola.db.execute("select * from intentos order by id desc limit 6").fetchall():
        lineas.append("LO QUE PROBÓ EL LÍDER")
        lineas += [f"  {PAISES[i['pais']][1]}: {i['decision'].replace('_', ' ')} {i['sitio']} | {i['porque']} | {i['resultado'] or 'en prueba'}" for i in intentos]
    if rotos := cola.ajuste("rotos"):
        lineas.append(f"OJO: {len(rotos)} páginas guardadas se leen distinto con el código de ahora, como {rotos[0]['url']}")
    if fuera := planes.apartados(cola, cfg, v):
        lineas.append(f"SITIOS APARTADOS: {len(fuera)}")
        lineas += [f"  {d}: {porque}" for d, porque in sorted(fuera.items())[:12]]
    return "\n".join(lineas)


def quien(codigo: str) -> str:
    return POR_CODIGO[codigo].titulo if codigo in POR_CODIGO else codigo
