"""The only one that touches the application's base, and always through rumboi's own importer.

A batch goes: rehearsal (the importer's SQL inside a transaction that is rolled back, compared with what there was) ->
applied -> undone if needed, from the copy kept before applying. What it writes of another country stays a draft:
``--publicar`` is never passed, so nothing new shows in the app or in the public MCP, which serves Argentina.

Argentina is refused here: its importer also rewrites plans and subjects, which this copy does not cover. It keeps its own
way (``importar_scraper.py --solo``, from the person's machine).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from rumbo_scraper.agentes.staging import Staging

QUIEN = "PUB"
_PROHIBIDO = re.compile(r"(?im)^\s*(?:delete|truncate|alter|grant|revoke|drop)\b|\\!|\\copy|copy\s+\w+\s+(?:from|to)\s+program")
_FOTO = """select json_build_object(
 'ofertas', coalesce((select json_object_agg(o.id, json_build_array(u.slug, c.nombre, o.titulo_otorgado, o.duracion_anios, o.modalidad, o.estado_publicacion))
   from ofertas o join universidades u on u.id = o.universidad_id join carreras c on c.id = o.carrera_id where u.pais = '{pais}'), '{{}}'::json),
 'universidades', coalesce((select json_object_agg(id, json_build_array(slug, nombre_oficial, tipo_gestion, tipo_institucion, estado_publicacion))
   from universidades where pais = '{pais}'), '{{}}'::json),
 'sedes', coalesce((select json_object_agg(s.id, json_build_array(u.slug, s.nombre, s.localidad_id)) from sedes s join universidades u on u.id = s.universidad_id
   where u.pais = '{pais}'), '{{}}'::json),
 'carreras', coalesce((select json_agg(id) from carreras), '[]'::json),
 'otros_paises', (select md5(coalesce(string_agg(concat_ws('|', o.id, o.titulo_otorgado, o.duracion_anios, o.modalidad, o.estado_publicacion), ',' order by o.id), ''))
   from ofertas o join universidades u on u.id = o.universidad_id where u.pais <> '{pais}'));"""


class NoPublica(Exception):
    """A rule of publication says no; its text says which."""


def _psql(url: str, guion: str) -> str:
    r = subprocess.run(["psql", url, "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1", "-f", "-"], input=guion, capture_output=True, text=True, timeout=900)
    if r.returncode:
        raise RuntimeError("la base rechazó el lote: " + (r.stderr.strip().splitlines() or ["sin mensaje"])[0][:300])
    return r.stdout


def foto(url: str, pais: str) -> dict[str, Any]:
    return json.loads(_psql(url, _FOTO.format(pais=pais)))


def generar_sql(staging: Staging, lote_id: str, url: str, importadores: Path) -> str:
    """The SQL rumboi's importer writes for the batch's programmes alone, checked before anyone runs it."""
    pais = lote_id.split("-")[0]
    if pais == "AR":
        raise NoPublica("Argentina se publica con importar_scraper.py, por la vía de siempre")
    carpeta = staging.carpeta_del_lote(lote_id)
    entorno = {k: v for k, v in os.environ.items() if "DATABASE_URL" not in k} | {"DATABASE_URL": url, "RUMBO_SCRAPER": str(carpeta)}
    r = subprocess.run([sys.executable, str(importadores / "importar_paises.py"), f"--paises={pais}"], env=entorno, capture_output=True, text=True, timeout=900)
    if r.returncode:
        raise RuntimeError("el importador falló: " + (r.stderr.strip().splitlines() or ["sin mensaje"])[-1][:300])
    sql = r.stdout
    if not sql.startswith("begin;") or not sql.rstrip().endswith("commit;") or sql.count("\ncommit;") != 1:
        raise NoPublica("el SQL del importador no es una sola transacción")
    if _PROHIBIDO.search(sql):
        raise NoPublica("el SQL del importador borra o cambia el esquema")
    if "pais, 'publicada' from t_uni" in sql:
        raise NoPublica("el lote publicaría en vez de dejar borradores")
    (carpeta / "lote.sql").write_text(sql)
    return sql


def comparar(antes: dict[str, Any], despues: dict[str, Any], lote: dict[str, Any], max_pct: float) -> dict[str, Any]:
    """What the batch does, offer by offer, and what of it nobody should let through without looking."""
    a, d = antes["ofertas"], despues["ofertas"]
    nuevas = {i: v for i, v in d.items() if i not in a}
    cambiadas = {i: {"antes": a[i], "despues": d[i]} for i in d if i in a and a[i] != d[i]}
    pisa = {i: x for i, x in cambiadas.items() if any(v is not None and v != w for v, w in zip(x["antes"][2:4], x["despues"][2:4]))}
    avisos = []
    if antes["otros_paises"] != despues["otros_paises"]:
        avisos.append("cambia ofertas de otro país")
    if [i for i in a if i not in d]:
        avisos.append("desaparecen ofertas")
    if any(x["antes"][5] != x["despues"][5] for x in cambiadas.values()):
        avisos.append("cambia si una oferta está publicada")
    if any(v[5] == "publicada" for v in nuevas.values()):
        avisos.append("una oferta nueva entra publicada")
    # The other countries' registers give no modality, and the importer takes them as presencial: a page that says another one adds
    # an offer beside the old one instead of correcting it.
    habia = {tuple(v[:2]) for v in a.values()}
    if repetidas := [v for v in nuevas.values() if tuple(v[:2]) in habia]:
        avisos.append(f"{len(repetidas)} ofertas nuevas de carreras que ya están con otra modalidad o sede")
    if len(pisa) * 100 > max_pct * max(len(cambiadas), 1):
        avisos.append(f"pisa un dato que ya estaba en {len(pisa)} de {len(cambiadas)} ofertas cambiadas")
    esperadas = {o["clave"] for o in lote["observaciones"]}
    return {"ofertas_nuevas": len(nuevas), "ofertas_cambiadas": len(cambiadas), "datos_pisados": len(pisa), "programas_del_lote": len(esperadas),
            "universidades_nuevas": len(set(despues["universidades"]) - set(antes["universidades"])),
            "carreras_nuevas": len(set(despues["carreras"]) - set(antes["carreras"])), "avisos": avisos,
            "muestra": list(cambiadas.values())[:5] + [{"antes": None, "despues": v} for v in list(nuevas.values())[:5]]}


def ensayar(staging: Staging, lote_id: str, url: str, importadores: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    """The dry run: the real SQL on the real base, and back."""
    lote, pais = staging.lote(lote_id), lote_id.split("-")[0]
    if len(lote["instituciones"]) > cfg["lotes"]["max_instituciones"]:
        raise NoPublica(f"un lote lleva como mucho {cfg['lotes']['max_instituciones']} instituciones")
    sql = generar_sql(staging, lote_id, url, importadores)
    antes = foto(url, pais)
    cuerpo = sql.rstrip().removesuffix("commit;")
    despues = json.loads(_psql(url, cuerpo + "\n" + _FOTO.format(pais=pais) + "\nrollback;").strip().splitlines()[-1])
    if foto(url, pais) != antes:
        raise RuntimeError("el ensayo dejó algo escrito: no se sigue")
    informe = {"ensayado_en": time.time(), "destino": urlsplit(url).hostname, **comparar(antes, despues, lote, cfg["lotes"]["max_pisados_pct"])}
    staging.marcar(lote_id, "observado" if informe["avisos"] else "ensayado", informe)
    return informe


def permiso(lote: dict[str, Any], url: str, cfg: dict[str, Any], quien: str, aprobaciones: Path, ahora: datetime | None = None) -> list[str]:
    """Every reason this batch may not be written there now; empty when it may."""
    motivos, host = [], urlsplit(url).hostname
    if quien != QUIEN:
        motivos.append("solo el publicador escribe en la base de la aplicación")
    if lote["estado"] != "ensayado":
        motivos.append(f"el lote está {lote['estado']}: hace falta un ensayo sin avisos")
    elif (lote["informe"] or {}).get("destino") != host:
        motivos.append("el ensayo se hizo sobre otra base")
    if host in cfg["staging"]["hosts"]:
        return motivos
    p = cfg["produccion"]
    hora = (ahora or datetime.now(ZoneInfo("America/Argentina/Buenos_Aires"))).hour
    if not p["habilitada"]:
        motivos.append("la publicación en producción está apagada en agentes/config.json")
    if not p["hora_desde"] <= hora < p["hora_hasta"]:
        motivos.append(f"a producción solo de {p['hora_desde']} a {p['hora_hasta']} (hora argentina)")
    if p["aprobacion_por_lote"] and not (aprobaciones / f"{lote['id']}.ok").exists():
        motivos.append("falta que una persona apruebe este lote")
    return motivos


def aplicar(staging: Staging, lote_id: str, url: str, cfg: dict[str, Any], quien: str = QUIEN) -> dict[str, Any]:
    """Write the rehearsed SQL, keeping what there was. Applying the same batch twice changes nothing."""
    lote, pais = staging.lote(lote_id), lote_id.split("-")[0]
    if motivos := permiso(lote, url, cfg, quien, staging.carpeta / "aprobaciones"):
        raise NoPublica("; ".join(motivos))
    carpeta = staging.carpeta / "lotes" / lote_id
    antes = foto(url, pais)
    (carpeta / "antes.json").write_text(json.dumps(antes))   # before writing: a crash right after still can be undone
    _psql(url, (carpeta / "lote.sql").read_text())
    despues = foto(url, pais)
    (carpeta / "despues.json").write_text(json.dumps(despues))
    hecho = comparar(antes, despues, lote, 100)
    staging.marcar(lote_id, "aplicado", {**lote["informe"], "aplicado_en": time.time(), "aplicado": hecho})
    return hecho


def deshacer(staging: Staging, lote_id: str, url: str, cfg: dict[str, Any], quien: str = QUIEN) -> dict[str, int]:
    """Leave the base as it was before the batch; what someone edited afterwards is theirs and stays."""
    if quien != QUIEN:
        raise NoPublica("solo el publicador escribe en la base de la aplicación")
    if urlsplit(url).hostname not in cfg["staging"]["hosts"] and not cfg["produccion"]["habilitada"]:
        raise NoPublica("la publicación en producción está apagada en agentes/config.json")
    pais, carpeta = lote_id.split("-")[0], staging.carpeta / "lotes" / lote_id
    antes, hoy = json.loads((carpeta / "antes.json").read_text()), foto(url, pais)
    archivo = carpeta / "despues.json"
    despues = json.loads(archivo.read_text()) if archivo.exists() else hoy
    lit = lambda v: "null" if v is None else repr(v) if isinstance(v, (int, float)) else "'" + str(v).replace("'", "''") + "'"
    guion, ajenas = ["begin;"], 0
    for tabla in ("ofertas", "sedes", "universidades"):
        for i, v in hoy[tabla].items():
            if i in antes[tabla]:
                continue
            if despues[tabla].get(i) == v:
                guion.append(f"delete from {tabla} where id = '{i}';")
            else:
                ajenas += 1
    nuevas = [i for i in hoy["carreras"] if i not in set(antes["carreras"]) and i in set(despues["carreras"])]
    guion += [f"delete from carreras c where id = '{i}' and not exists (select 1 from ofertas o where o.carrera_id = c.id);" for i in nuevas]
    vueltas = 0
    for i, v in antes["ofertas"].items():
        if hoy["ofertas"].get(i) not in (None, v):
            if hoy["ofertas"][i] != despues["ofertas"].get(i):
                ajenas += 1
                continue
            guion.append(f"update ofertas set titulo_otorgado = {lit(v[2])}, duracion_anios = {lit(v[3])} where id = '{i}';")
            vueltas += 1
    _psql(url, "\n".join([*guion, "commit;"]))
    staging.marcar(lote_id, "deshecho")
    return {"borradas": sum(g.startswith("delete from ofertas") for g in guion), "vueltas_atras": vueltas, "editadas_despues_y_respetadas": ajenas}
