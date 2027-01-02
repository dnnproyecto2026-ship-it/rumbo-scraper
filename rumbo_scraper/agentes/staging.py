"""Staging: the approved observations, apart from the scraper's base and from production, and the batches made of them."""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sqlite3
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from rumbo_scraper.agentes import cola as c
from rumbo_scraper.agentes.huecos import RAIZ, Programa
from rumbo_scraper.agentes.organigrama import PAISES

ESQUEMA = """
create table if not exists observaciones (
  clave text not null, campo text not null, valor text not null, pais text not null, codigo text not null, universidad text not null, programa text not null,
  nivel text not null, archivo text not null, url_oficial text not null, evidencia text not null, huella text not null, verificado_en real not null,
  leido_por text not null, auditado_por text not null, auditado_en real not null, tarea_id text not null, lote text,
  primary key (clave, campo), check (leido_por <> auditado_por), check (evidencia <> ''), check (url_oficial like 'http%://%'));
create table if not exists lotes (
  id text primary key, pais text not null, estado text not null, datos integer not null, instituciones text not null, huella text not null,
  creado real not null, informe text);
"""
# preparado -> ensayado -> aplicado (-> deshecho); or observado: the rehearsal found something a person has to see (partido: it went on by institution).


class Staging:
    def __init__(self, carpeta: Path | None = None, reloj=time.time) -> None:
        self.carpeta = Path(carpeta or c.CARPETA)
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.reloj = reloj
        self.db = sqlite3.connect(self.carpeta / "staging.sqlite", timeout=30, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("pragma busy_timeout = 30000")
        self.db.execute("pragma journal_mode = wal")
        self.db.executescript(ESQUEMA)

    def cerrar(self) -> None:
        self.db.close()

    def aprobados(self) -> dict[tuple[str, str], Any]:
        return {(f["clave"], f["campo"]): json.loads(f["valor"]) for f in self.db.execute("select clave, campo, valor from observaciones")}

    def recibir(self, cola: c.Cola) -> int:
        """Bring in what the auditor approved. Doing it twice, or dying in the middle, leaves the same rows."""
        n = 0
        for t in cola.listar("estado = ?", c.APROBADA):
            try:
                n += self._recibir(t)
            except (ValueError, KeyError, sqlite3.IntegrityError) as error:   # one bad task is that task's problem, not the process's
                cola.db.execute("update tareas set estado = ?, motivo = ?, actualizada = ? where id = ?", (c.RECHAZADA, f"staging no lo acepta: {error}"[:300], cola.reloj(), t["id"]))
                cola.evento("GES", "staging devolvió una tarea", t["id"], str(error)[:300])
                continue
            cola.db.execute("update tareas set estado = ?, actualizada = ? where id = ? and estado = ?", (c.EN_STAGING, cola.reloj(), t["id"], c.APROBADA))
            cola.evento("GES", "pasó a staging", t["id"])
        return n

    def _recibir(self, t: dict[str, Any]) -> int:
        d, observaciones = t["datos"], t["resultado"]["observaciones"]
        if any(o.get("estado") != "verificado" for o in observaciones):
            raise ValueError("un dato sin auditar no entra a staging")
        for o in observaciones:
            self.db.execute(
                "insert into observaciones values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,null) on conflict (clave, campo) do update set "
                "valor = excluded.valor, url_oficial = excluded.url_oficial, evidencia = excluded.evidencia, huella = excluded.huella, "
                "verificado_en = excluded.verificado_en, auditado_en = excluded.auditado_en, tarea_id = excluded.tarea_id, "
                "lote = case when observaciones.valor = excluded.valor then observaciones.lote end",
                (d["clave"], o["campo"], json.dumps(o["valor"], ensure_ascii=False), t["pais"], d["codigo"], d["universidad"], d["programa"], d["nivel"],
                 d["archivo"], o["url_oficial"], o["evidencia"], o["huella"], o["verificado_en"], t["agente"], o["auditado_por"], o["auditado_en"], t["id"]))
        return len(observaciones)

    def partir(self, id_: str) -> list[str]:
        """One batch for each institution of a batch with something to see, so that one does not hold the others."""
        lote = self.lote(id_)
        self.db.execute("update observaciones set lote = null where lote = ?", (id_,))
        self.marcar(id_, "partido")
        return [x for codigo in lote["instituciones"] if (x := self.lotear(lote["pais"], 1, solo=codigo))]

    def lotear(self, pais: str, max_instituciones: int, minimo: int = 1, solo: str | None = None) -> str | None:
        """A batch of one country with the institutions that have most approved data waiting."""
        filas = self.db.execute("select * from observaciones where pais = ? and lote is null and (? is null or codigo = ?) order by codigo, clave, campo",
                                (pais, solo, solo)).fetchall()
        por: dict[str, list[sqlite3.Row]] = defaultdict(list)
        for f in filas:
            por[f["codigo"]].append(f)
        elegidas = sorted(por, key=lambda x: (-len(por[x]), x))[:max_instituciones]
        suyas = [f for x in elegidas for f in por[x]]
        if len(suyas) < max(minimo, 1):
            return None
        huella = hashlib.sha256(json.dumps([[f["clave"], f["campo"], f["valor"]] for f in suyas]).encode()).hexdigest()
        id_ = f"{pais}-{time.strftime('%Y%m%d', time.gmtime(self.reloj()))}-{huella[:8]}"
        self.db.execute("begin immediate")
        self.db.execute("insert into lotes values (?,?,?,?,?,?,?,null)", (id_, pais, "preparado", len(suyas), json.dumps(elegidas), huella, self.reloj()))
        self.db.executemany("update observaciones set lote = ? where clave = ? and campo = ?", [(id_, f["clave"], f["campo"]) for f in suyas])
        self.db.execute("commit")
        return id_

    def entregar_argentina(self) -> dict[str, int]:
        """What is approved of Argentina, as lists with the columns of ``data/correcciones/``: a person looks at them and adds them there,
        and it goes to rumboi by the way it always went (``correcciones_catalogo`` and ``importar_scraper.py``)."""
        destino, salida = self.carpeta / "entrega", {}
        destino.mkdir(exist_ok=True)
        for campo, nombre in (("titulo", "titulos_completados"), ("duracion_anios", "duraciones_corregidas"), ("modalidad", "modalidades_leidas")):
            filas = [[f["universidad"], f["programa"], *(["-"] if campo == "duracion_anios" else []), str(json.loads(f["valor"])), f["url_oficial"], " ".join(f["evidencia"].split())]
                     for f in self.db.execute("select * from observaciones where pais = 'AR' and campo = ? order by universidad, programa", (campo,))]
            (destino / f"{nombre}.tsv").write_text("".join("\t".join(f) + "\n" for f in filas), encoding="utf-8")
            salida[nombre] = len(filas)
        return salida

    def lote(self, id_: str) -> dict[str, Any]:
        fila = self.db.execute("select * from lotes where id = ?", (id_,)).fetchone()
        if fila is None:
            raise KeyError(f"no hay lote {id_}")
        return {**dict(fila), "instituciones": json.loads(fila["instituciones"]), "informe": json.loads(fila["informe"]) if fila["informe"] else None,
                "observaciones": [dict(f) | {"valor": json.loads(f["valor"])} for f in
                                  self.db.execute("select * from observaciones where lote = ? order by clave, campo", (id_,))]}

    def marcar(self, id_: str, estado: str, informe: dict | None = None) -> None:
        self.db.execute("update lotes set estado = ?, informe = coalesce(?, informe) where id = ?",
                        (estado, json.dumps(informe, ensure_ascii=False) if informe is not None else None, id_))

    def carpeta_del_lote(self, id_: str, raiz: Path = RAIZ) -> Path:
        """The batch as ``importar_paises.py`` reads it: the register's own rows of its programmes, their empty fields filled."""
        lote, slug = self.lote(id_), PAISES[id_.split("-")[0]][0]
        destino = self.carpeta / "lotes" / id_
        datos = destino / "data" / "paises" / slug
        shutil.rmtree(destino / "data", ignore_errors=True)
        datos.mkdir(parents=True)
        nuevos: dict[str, dict[str, Any]] = defaultdict(dict)
        for o in lote["observaciones"]:
            nuevos[o["clave"]][o["campo"]] = o["valor"]
        for ruta in sorted((raiz / "data" / "paises" / slug).glob("programas*.csv")):
            with ruta.open(encoding="utf-8", newline="") as archivo:
                lector = csv.DictReader(archivo)
                columnas, filas = lector.fieldnames or [], []
                for f in lector:
                    clave = Programa(lote["pais"], f["codigo_universidad"], f["universidad"], f["programa"], f["nivel"], "", "", f).clave
                    if clave in nuevos:
                        filas.append({**f, **{k: v for k, v in nuevos[clave].items() if k in columnas and not (f[k] or "").strip()}})
            with (datos / ruta.name).open("w", encoding="utf-8", newline="") as archivo:
                escritor = csv.DictWriter(archivo, columnas)
                escritor.writeheader()
                escritor.writerows(filas)
        # (The importer respects the durations corrected by hand, and Chile's regions are in the register's own workbook.)
        (destino / "data" / "correcciones").symlink_to(raiz / "data" / "correcciones")
        libro = raiz / "data" / "paises" / slug / "oferta_2026.xlsx"
        if libro.exists():
            (datos / libro.name).symlink_to(libro)
        (destino / "evidencia.json").write_text(json.dumps(lote["observaciones"], ensure_ascii=False, indent=1))
        return destino
