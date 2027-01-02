"""The board: one HTML file, written by the dispatcher every few seconds. It reads; it has no buttons and no server."""

from __future__ import annotations

import html
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from rumbo_scraper.agentes import cola as c
from rumbo_scraper.agentes.huecos import cobertura
from rumbo_scraper.agentes.organigrama import AGENTES, PAISES, POR_CODIGO
from rumbo_scraper.agentes import rondas, tablero
from rumbo_scraper.agentes.staging import Staging

_COBERTURA: dict[str, tuple[float, list]] = {}
CSS = """
:root{--fondo:#f7f7f8;--caja:#fff;--tinta:#191919;--suave:#5f5f66;--linea:#e4e4e8;--dato:#257de0;--pista:#e3edf9}
@media(prefers-color-scheme:dark){:root{--fondo:#111;--caja:#191919;--tinta:#efefef;--suave:#a3a3aa;--linea:#303034;--dato:#338ced;--pista:#22303f}}
*{box-sizing:border-box}body{margin:0;background:var(--fondo);color:var(--tinta);font:15px/1.45 system-ui,sans-serif}
main{max-width:1180px;margin:0 auto;padding:24px 16px 48px}h1{font-size:22px;margin:0}h2{font-size:16px;margin:28px 0 10px}
.sub{color:var(--suave);margin:4px 0 20px}.fichas{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px}
.ficha,.caja{background:var(--caja);border:1px solid var(--linea);border-radius:10px;padding:12px 14px}.ficha b{display:block;font-size:24px;font-variant-numeric:tabular-nums}
.ficha span,.nota{color:var(--suave);font-size:13px}.caja{overflow-x:auto}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th{font-weight:600;color:var(--suave);font-size:13px}th,td{text-align:left;padding:7px 10px 7px 0;border-bottom:1px solid var(--linea);vertical-align:top}tr:last-child td{border-bottom:0}
.n{text-align:right;padding-right:16px}.barra{display:inline-block;width:72px;height:8px;border-radius:4px;background:var(--pista);margin-right:8px;vertical-align:middle;overflow:hidden}
.barra i{display:block;height:100%;background:var(--dato);border-radius:4px}
"""


def _e(x: Any) -> str:
    return html.escape(str(x if x is not None else ""))


def _hora(x: float | None) -> str:
    return datetime.fromtimestamp(x).strftime("%d/%m %H:%M") if x else "nunca"


def _tabla(encabezados: list[str], filas: list[list[str]], numeros: set[int] = frozenset(), vacia: str = "Nada todavía.") -> str:
    if not filas:
        return f'<div class="caja nota">{_e(vacia)}</div>'
    clase = lambda i: ' class="n"' if i in numeros else ""
    return ('<div class="caja"><table><thead><tr>' + "".join(f"<th{clase(i)}>{_e(h)}</th>" for i, h in enumerate(encabezados)) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td{clase(i)}>{v}</td>" for i, v in enumerate(f)) + "</tr>" for f in filas) + "</tbody></table></div>")


def _pct(n: int, de: int) -> str:
    p = 100 * n / de if de else 0
    return f'<span class="barra"><i style="width:{p:.0f}%"></i></span>{p:.0f}%'


def datos(cola: c.Cola, staging: Staging, cfg: dict[str, Any], con_cobertura: bool = True) -> dict[str, Any]:
    ahora = cola.reloj()
    hoy = datetime.fromtimestamp(ahora).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    filas = []
    for pais in cfg["paises"] if con_cobertura else []:
        if pais not in _COBERTURA or ahora - _COBERTURA[pais][0] > 3600:
            _COBERTURA[pais] = (ahora, cobertura(pais, carpeta=staging.carpeta))
        filas += _COBERTURA[pais][1]
    return {
        "momento": ahora, "latido": cola.ajuste("latido"), "estados": Counter({f["estado"]: f["n"] for f in cola.contar("estado")}),
        "activas": cola.listar("estado in ('en_curso', 'en_auditoria', 'en_ia')"), "por_agente": {(f["agente"], f["estado"]): f["n"] for f in cola.contar("agente", "estado")},
        "ultima_hora": cola.db.execute("select count(*) from eventos where momento > ? and (que like 'leer: %' or que like 'ubicar: %')", (ahora - 3600,)).fetchone()[0],
        "gasto_hoy": cola.gastado(hoy), "gasto_total": cola.gastado(), "motivos": cola.contar("motivo", "estado", donde="motivo is not null and estado in "
                                                                                                "('sin_dato', 'rechazada', 'fallida', 'bloqueada', 'espera_ia')"),
        "planes": [dict(f) for f in cola.db.execute("select * from planes order by creado desc limit 12")],
        "gasto_por_plan": {f["plan_id"]: f["t"] for f in cola.db.execute("select plan_id, sum(entrada + salida + cache) t from consumo group by plan_id")},
        "lotes": [dict(f) for f in staging.db.execute("select * from lotes order by creado desc limit 12")],
        "en_staging": staging.db.execute("select count(*) from observaciones").fetchone()[0],
        "eventos": [dict(f) for f in cola.db.execute("select * from eventos order by id desc limit 25")], "cobertura": filas,
        "pausa": (staging.carpeta / "PAUSA").exists()}


def escribir(cola: c.Cola, staging: Staging, cfg: dict[str, Any], con_cobertura: bool = True) -> Path:
    import json

    d, e = datos(cola, staging, cfg, con_cobertura), None
    e = d["estados"]
    vivo = d["latido"] and d["momento"] - d["latido"] < 400
    estado = "En pausa" if d["pausa"] else "Andando" if vivo else "Detenido"
    fichas = [(estado, f"última señal {_hora(d['latido'])}"), (len(d["activas"]), "agentes trabajando"), (e["pendiente"], "pendientes"),
              (e["para_auditar"] + e["en_auditoria"], "en auditoría"), (e["aprobada"] + e["en_staging"] + e["publicada"], "aprobadas"), (e["rechazada"], "rechazadas"),
              (e["sin_dato"], "sin dato publicado"), (e["bloqueada"] + e["fallida"], "bloqueadas o fallidas"), (d["en_staging"], "datos en staging"),
              (d["ultima_hora"], "tareas en la última hora"), (f"{d['gasto_hoy']['tokens']:,}".replace(",", "."), "tokens hoy"), (e["espera_ia"], "esperan a la IA")]
    filas_agentes = []
    for a in AGENTES:
        n = Counter({s: v for (ag, s), v in d["por_agente"].items() if ag == a.codigo})
        haciendo = next((t for t in d["activas"] if t["agente"] == a.codigo and t["estado"] != "en_auditoria"), None)
        if a.codigo == "AUD":
            haciendo = next((t for t in d["activas"] if t["estado"] == "en_auditoria"), None)
        filas_agentes.append([_e(a.titulo), _e(haciendo["datos"].get("programa") or haciendo["datos"].get("universidad") or haciendo["tipo"]) if haciendo else "libre",
                              str(n["pendiente"]), str(n["aprobada"] + n["en_staging"] + n["publicada"]), str(n["rechazada"]), str(n["sin_dato"])])
    planes_ = []
    for p in d["planes"]:
        ev = json.loads(p["evaluacion"]) if p["evaluacion"] else {}
        planes_.append([_e(p["id"]), _e(p["objetivo"]), _e({"abierto": "En curso", "cumplido": "Cumplido", "no_cumplido": "No llegó a lo esperado", "reemplazado": "Reemplazado por las rondas"}[p["estado"]]),
                        _e("; ".join(ev.get("fallas") or [])), str(ev.get("datos_aprobados", "")), str(d["gasto_por_plan"].get(p["id"], 0))])
    cob = [[_e(POR_CODIGO[f["agente"]].titulo), str(f["programas"]), *(_pct(f[x], f["programas"]) for x in ("duracion_anios", "titulo", "modalidad"))] for f in d["cobertura"]]
    sin = [PAISES[p][1] for p in cfg["paises"] if not any(f["agente"].startswith(p) for f in d["cobertura"])]
    cuerpo = f"""<h1>Agentes de rumbo-scraper</h1><p class="sub">Actualizado {_hora(d['momento'])}. Producción {'habilitada' if cfg['produccion']['habilitada'] else 'apagada'}, IA {'prendida' if cfg['ia']['activa'] else 'apagada'}.</p>
<div class="fichas">{''.join(f'<div class="ficha"><b>{_e(v)}</b><span>{_e(r)}</span></div>' for v, r in fichas)}</div>
<h2>Planes</h2>{_tabla(['Plan', 'Objetivo', 'Resultado', 'Qué no llegó', 'Datos aprobados', 'Tokens'], planes_, {4, 5})}
<h2>Agentes</h2>{_tabla(['Agente', 'Ahora', 'Pendientes', 'Aprobadas', 'Rechazadas', 'Sin dato'], filas_agentes, {2, 3, 4, 5})}
<h2>Cobertura por país y nivel</h2>{_tabla(['Especialista', 'Programas', 'Duración', 'Título', 'Modalidad'], cob, {1})}
<p class="nota">{_e('Sin padrón: ' + ', '.join(sin) + '. ') if sin else ''}Argentina se mide sobre la base del scraper, no sobre lo publicado.</p>
<h2>Por qué no salió</h2>{_tabla(['Motivo', 'Estado', 'Tareas'], [[_e(m['motivo']), _e(m['estado'].replace('_', ' ')), str(m['n'])] for m in sorted(d['motivos'], key=lambda m: -m['n'])[:15]], {2})}
<h2>Lotes</h2>{_tabla(['Lote', 'Estado', 'Datos', 'Avisos'], [[_e(x['id']), _e(x['estado']), str(x['datos']), _e('; '.join((json.loads(x['informe']) if x['informe'] else {}).get('avisos', [])))] for x in d['lotes']], {2})}
<h2>Bitácora</h2>{_tabla(['Cuándo', 'Agente', 'Qué', 'Detalle'], [[_hora(x['momento']), _e(x['agente']), _e(x['que'].replace('_', ' ')), _e(x['detalle'])] for x in d['eventos']])}"""
    tablero.escribir(cola, staging, cfg, {p: x[1] for p, x in _COBERTURA.items()})
    if cfg["rondas"]["activas"]:
        cuerpo = cuerpo.replace("<h2>Planes</h2>", f'<h2>La ronda de ahora</h2><div class="caja"><pre style="margin:0;white-space:pre-wrap">{_e(rondas.informe(cola, cfg, staging.carpeta))}</pre></div><h2>Planes</h2>', 1)
    salida = staging.carpeta / "panel.html"
    temporal = salida.with_suffix(".tmp")
    temporal.write_text(f'<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="refresh" content="30">'
                        f"<title>Agentes de rumbo-scraper</title><style>{CSS}</style><main>{cuerpo}</main></html>", encoding="utf-8")
    temporal.replace(salida)
    return salida
