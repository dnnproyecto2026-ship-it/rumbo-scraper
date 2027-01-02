"""``estado.json``: everything a page needs to show the agents, in one small file. ``agentes/TABLERO.md`` tells its shape and ``agentes/estado.ejemplo.json`` is one.

It carries no key, no address of a server and no path of a machine, and of what the pages say only the line that proves an approved value. The
dispatcher writes it every few seconds and, if this machine has an address and a secret for it (``maquina_fija/agentes/tablero.env``), sends it
there once a minute. Who receives it can only read: nothing in the file is an order and nothing comes back.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from rumbo_scraper.agentes import cola as c
from rumbo_scraper.agentes import ia, planes, rondas
from rumbo_scraper.agentes.organigrama import AGENTES, PAISES
from rumbo_scraper.agentes.staging import Staging

VERSION = 1
SIN_SENAL_SEG = 600   # the page says "sin señal desde" when ``ultima_senal`` is older than this
CAMPOS = {"duracion_anios": "Duración", "titulo": "Título", "modalidad": "Modalidad"}
DECISIONES = {"repetir_ronda": "Repetir la ronda con páginas nuevas", "ubicar_con_ia": "Buscar las páginas correctas", "mejorar_lector": "Escribir un lector para el sitio",
              "elegir_paginas": "Dejar de mirar un tipo de página", "descartar_fuente": "Descartar el sitio", "pasar_pais": "Pasar al país siguiente", "pedir_persona": "Preguntarle a una persona"}
_HACE = {"leer": "Lee una página", "ubicar": "Busca páginas en el mapa del sitio", "revisar": "Repasa un dato que ya estaba", "vigilar": "Mira si una página cambió",
         "decidir": "Decide qué probar", "ubicar_ia": "Busca páginas con el modelo barato", "lector": "Escribe un lector", "linea": "Corre una línea del scraper"}
_ESCONDER = re.compile(r"(?:file://)?(?<![\w:/.])/(?:home|root|Users|tmp|var|opt|etc|srv|mnt)/[^\s'\",;)]*|[\w.+-]+@[\w-]+\.[\w.-]+|\b(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\b|"
                       r"(?:postgres(?:ql)?|redis)://\S+|\b(?:eyJ|sk-|ghp_|sbp_)[\w.-]{10,}")


def _sin_ia(cola: c.Cola, cfg: dict[str, Any]) -> str:
    try:
        ia.disponible(cola, cfg, ia.motor_de("decidir"))
    except ia.SinIA as porque:
        return str(porque)
    return ""


def limpio(x: Any, tope: int = 300) -> str:
    """A text that may have been written by an error or a model, without paths, mails, server addresses or keys."""
    return _ESCONDER.sub("…", str(x or ""))[:tope]


def _hora(x: float | None) -> str | None:
    return datetime.fromtimestamp(x, timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z") if x else None


_MEDIDAS = ("correccion", "rendimiento", "paginas_utiles", "paginas", "muestra", "ok", "mal", "no_leido", "no_dice", "no_publicable", "varios", "ajenas", "sitios", "revisadas", "cambiadas")


def _medidas(m: dict[str, Any] | None) -> dict[str, Any] | None:
    return {k: m.get(k) for k in _MEDIDAS} if m else None


def datos(cola: c.Cola, staging: Staging, cfg: dict[str, Any], cobertura: dict[str, list[dict]] | None = None) -> dict[str, Any]:
    ahora = cola.reloj()
    hoy = datetime.fromtimestamp(ahora).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    v = rondas.version(staging.carpeta)
    turno = rondas.en_turno(cola, cfg, v)
    r = rondas.ultima(cola, turno) if turno else None
    medido = r and (r["medido"] or (rondas.medir(cola, [r["plan_id"]]) if r["plan_id"] else None))
    del_plan = Counter(t["estado"] for t in cola.listar("plan_id = ? and tipo in ('leer', 'ubicar', 'revisar')", r["plan_id"])) if r and r["plan_id"] else Counter()
    activas, por_agente = cola.listar("estado in ('en_curso', 'en_auditoria', 'en_ia')"), Counter()
    for f in cola.contar("agente", "estado", donde="tipo = 'leer'"):
        por_agente[(f["agente"], f["estado"])] = f["n"]
    usadas = {f["modelo"]: f["n"] for f in cola.db.execute("select modelo, count(*) n from consumo where momento >= ? group by modelo", (hoy,))}
    pausa, latido = (staging.carpeta / "PAUSA").exists(), cola.ajuste("latido")
    decide = next((t for t in activas if t["tipo"] == "decidir"), None) or next(iter(cola.listar("tipo = 'decidir' and estado = 'espera_ia'")), None)
    cerradas = [x for x in rondas.historia(cola, cuantas=60) if x["estado"] != "leyendo"]
    paises = []
    for p in cfg["paises"]:
        ult, n = rondas.ultima(cola, p), {f["estado"]: f["n"] for f in cola.contar("estado", donde="tipo = 'leer' and pais = ?", valores=(p,))}
        cob = (cobertura or {}).get(p) or []
        suma = lambda campo: sum(f[campo] for f in cob)
        paises.append({"codigo": p, "nombre": PAISES[p][1], "en_turno": p == turno, "estado": ult["estado"] if ult else "espera_turno", "estado_texto": rondas.NOMBRES[ult["estado"]] if ult else "espera su turno",
                       "rondas": ult["numero"] if ult else 0, "aprobadas": n.get(c.EN_STAGING, 0) + n.get(c.APROBADA, 0) + n.get(c.PUBLICADA, 0), "rechazadas": n.get(c.RECHAZADA, 0),
                       "sin_dato": n.get(c.SIN_DATO, 0), "espera": limpio(rondas.que_espera(cola, cfg, ult)) or None, "bloqueadas": n.get(c.BLOQUEADA, 0), "fallidas": n.get(c.FALLIDA, 0),
                       "cobertura": {"programas": suma("programas"), **{x: suma(x) for x in CAMPOS}} if cob else None})
    agentes = []
    for a in AGENTES:
        suya = next((t for t in activas if (t["estado"] == "en_auditoria") == (a.codigo == "AUD") and (a.codigo == "AUD" or t["agente"] == a.codigo)), None)
        d = suya["datos"] if suya else {}
        agentes.append({"codigo": a.codigo, "nombre": a.animal, "emoji": a.emoji, "rol": a.rol, "clase": a.clase, "pais": a.pais or None,
                        "haciendo": {"que": "Audita un dato" if a.codigo == "AUD" else _HACE.get(suya["tipo"], suya["tipo"]), "programa": limpio(d.get("programa"), 120) or None,
                                     "institucion": limpio(d.get("universidad"), 120) or None, "sitio": suya["dominio"] or limpio(d.get("sitio"), 80) or None, "desde": _hora(suya["actualizada"])} if suya else None,
                        "aprobadas": por_agente[(a.codigo, c.EN_STAGING)] + por_agente[(a.codigo, c.APROBADA)] + por_agente[(a.codigo, c.PUBLICADA)], "rechazadas": por_agente[(a.codigo, c.RECHAZADA)],
                        "sin_dato": por_agente[(a.codigo, c.SIN_DATO)]})
    gasto, total = cola.gastado(hoy), cola.gastado()
    return {
        "version": VERSION, "generado": _hora(ahora),
        "senal": {"ultima_senal": _hora(latido), "sin_senal_despues_de_seg": SIN_SENAL_SEG, "en_pausa": pausa,
                  "trabajando": len(activas), "tareas_ultima_hora": cola.db.execute("select count(*) from eventos where momento > ? and (que like 'leer: %' or que like 'ubicar: %')", (ahora - 3600,)).fetchone()[0]},
        "interruptores": {"ia": bool(cfg["ia"]["activa"]), "adopta_lectores": bool(cfg["ia"]["adoptar_lectores"]), "publica": bool(cfg["produccion"]["habilitada"])},
        "tokens": {"hoy": gasto["tokens"], "tope_por_dia": cfg["ia"]["tokens_por_dia"], "total": total["tokens"],
                   "llamadas_hoy": {k: usadas.get(m, 0) for k, m in cfg["ia"]["modelos"].items()}, "tope_de_llamadas": dict(cfg["ia"]["llamadas_por_dia"])},
        "lider": {"esperando": None if not decide else ("está decidiendo ahora" if decide["estado"] == c.EN_IA else "tiene una decisión pendiente" + (f": {porque}" if (porque := limpio(_sin_ia(cola, cfg))) else "")),
                  "decisiones": [{"momento": _hora(i["momento"]), "pais": i["pais"], "ronda": i["numero"], "decision": i["decision"], "decision_texto": DECISIONES.get(i["decision"], i["decision"]),
                                  "sitio": i["sitio"] or None, "porque": limpio(i["porque"]), "resultado": limpio(i["resultado"]) or "en prueba"}
                                 for i in cola.db.execute("select i.*, r.numero from intentos i left join rondas r on r.id = i.ronda_id order by i.id desc limit 20")]},
        "turno": {"pais": turno, "nombre": PAISES[turno][1], "ronda": r["numero"] if r else None, "tipo": r["tipo"] if r else None, "estado": r["estado"] if r else "espera_turno",
                  "estado_texto": rondas.NOMBRES[r["estado"]] if r else "por empezar", "nota": limpio(r["nota"]) if r and r["nota"] else None, "empezo": _hora(r["creada"]) if r else None,
                  "tareas": {"hechas": sum(del_plan.values()) - sum(del_plan[e] for e in c.ABIERTOS), "total": sum(del_plan.values())}, "medido": _medidas(medido)} if turno else None,
        "umbrales": dict(cfg["rondas"]["umbrales"]),
        "rondas": [{"pais": x["pais"], "numero": x["numero"], "tipo": x["tipo"], "estado": x["estado"], "estado_texto": rondas.NOMBRES[x["estado"]], "nota": limpio(x["nota"]) or None,
                    "cerrada": _hora(x["cerrada"]), "medido": _medidas(x["medido"])} for x in reversed(cerradas)],
        "causas": [{"clase": x["clase"], "causa": x["causa"], "detalle": limpio(x["detalle"], 160) or None, "casos": x["casos"], "sitios": [{"sitio": s, "casos": n} for s, n in x["sitios"]],
                    "ejemplos": [{"programa": limpio(e["programa"], 120), "url": e["url"]} for e in x["ejemplos"] if e["url"].startswith("http")]}
                   for x in ((r["causas"] or rondas.causas(cola, [r["plan_id"]])) if r and r["plan_id"] else [])[:10]],
        "paises": paises, "agentes": agentes,
        "aprobados": {"total": staging.db.execute("select count(*) from observaciones").fetchone()[0],
                      "ultimos": [{"momento": _hora(f["auditado_en"]), "pais": f["pais"], "institucion": f["universidad"], "programa": f["programa"], "nivel": f["nivel"], "campo": f["campo"],
                                   "campo_texto": CAMPOS.get(f["campo"], f["campo"]), "valor": json.loads(f["valor"]), "url_oficial": f["url_oficial"], "evidencia": " ".join(f["evidencia"].split())[:240]}
                                  for f in staging.db.execute("select * from observaciones order by auditado_en desc limit 60")]},
        "lectores": [{"sitio": f["sitio"], "pais": f["pais"], "estado": f["estado"], "que_lee": limpio(f["que_lee"]) or None, "nota": limpio(f["nota"]) or None, "momento": _hora(f["momento"])}
                     for f in cola.db.execute("select * from lectores order by momento desc limit 20")],
        "sitios_apartados": [{"sitio": d.removeprefix("www."), "porque": limpio(x, 160)} for d, x in sorted(planes.apartados(cola, cfg, v).items())[:40]],
        "para_una_persona": [{"momento": _hora(f["momento"]), "texto": limpio(f["detalle"])} for f in cola.db.execute("select * from eventos where que = 'necesita una persona' order by id desc limit 10")],
    }


def escribir(cola: c.Cola, staging: Staging, cfg: dict[str, Any], cobertura: dict[str, list[dict]] | None = None) -> Path:
    salida = staging.carpeta / "estado.json"
    temporal = salida.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos(cola, staging, cfg, cobertura), ensure_ascii=False, indent=1), encoding="utf-8")
    temporal.replace(salida)
    return salida


class Envio:
    """Sends the file where this machine was told to, from a thread of its own: a page that does not answer stops no work."""

    def __init__(self, cola: c.Cola, cada_seg: float = 60, http: httpx.Client | None = None) -> None:
        self.url, self.secreto = os.environ.get("RUMBO_ESTADO_URL", ""), os.environ.get("RUMBO_ESTADO_SECRETO", "")
        self.activo = self.url.startswith("https://") and len(self.secreto) >= 24
        self.cola, self.cada_seg, self.http = cola, cada_seg, http or httpx.Client(timeout=15)
        self.ultimo, self.hilo, self.error = float("-inf"), None, ""   # (monotonic counts from boot: 0 would hold back a machine's first minute)

    def mandar(self, archivo: Path) -> None:
        if self.error:   # (written here, because the queue's connection is the loop's)
            self.cola.evento("GES", "el panel no recibió el estado", detalle=self.error)
            self.error = ""
        if not self.activo or time.monotonic() - self.ultimo < self.cada_seg or (self.hilo and self.hilo.is_alive()):
            return
        self.ultimo = time.monotonic()
        self.hilo = threading.Thread(target=self._uno, args=(archivo.read_bytes(),), daemon=True)
        self.hilo.start()

    def _uno(self, cuerpo: bytes) -> None:
        try:
            r = self.http.post(self.url, content=cuerpo, headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.secreto}"}, follow_redirects=False)
            if r.status_code >= 300:
                self.error = f"contesta {r.status_code}"
        except httpx.HTTPError as error:
            self.error = type(error).__name__
