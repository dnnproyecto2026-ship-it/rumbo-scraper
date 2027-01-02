"""The persistent queue, in one SQLite file: tasks, leases, sites, token use and the log.

Three things it guarantees, whatever dies and whenever:

- a task is taken by one worker at a time: taking is one ``BEGIN IMMEDIATE`` transaction, and a site is never read by
  two tasks at once;
- a worker that dies gives its task back: every take is a lease with an end, and an expired one returns to where it
  was, with its attempt counted;
- a worker that comes back late writes nothing: closing a task asks for the lease's own token.

A task's ``clave`` says what it is about, so the same gap found twice is the same task.
"""

from __future__ import annotations

import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable, Iterator
from urllib.parse import urlsplit

from rumbo_scraper.verificacion import dominio as dominio_de

CARPETA = Path(__file__).resolve().parents[2] / "maquina_fija" / "agentes"

# Where a task is. Each step is taken from one state and leased in another.
PENDIENTE, EN_CURSO = "pendiente", "en_curso"
PARA_AUDITAR, EN_AUDITORIA = "para_auditar", "en_auditoria"
APROBADA, RECHAZADA, EN_STAGING, PUBLICADA = "aprobada", "rechazada", "en_staging", "publicada"
SIN_DATO, BLOQUEADA, FALLIDA, HECHA = "sin_dato", "bloqueada", "fallida", "hecha"
ESPERA_IA, EN_IA = "espera_ia", "en_ia"
GUARDADA = "guardada"   # known, and nobody takes it until a plan asks for it again
TOMAR = {PENDIENTE: EN_CURSO, PARA_AUDITAR: EN_AUDITORIA, ESPERA_IA: EN_IA}
DEVOLVER = {b: a for a, b in TOMAR.items()}
CON_LEASE = tuple(DEVOLVER)
ABIERTOS = (PENDIENTE, EN_CURSO, PARA_AUDITAR, EN_AUDITORIA)
ESTADOS = (PENDIENTE, EN_CURSO, PARA_AUDITAR, EN_AUDITORIA, APROBADA, EN_STAGING, PUBLICADA, RECHAZADA, SIN_DATO, BLOQUEADA,
           FALLIDA, HECHA, ESPERA_IA, EN_IA, GUARDADA)

ESQUEMA = """
create table if not exists tareas (
  id text primary key, clave text not null unique, tipo text not null, agente text not null, pais text not null,
  nivel text not null default '', dominio text not null default '', datos text not null default '{}',
  prioridad integer not null default 50, estado text not null default 'pendiente', intentos integer not null default 0,
  max_intentos integer not null default 3, disponible_en real not null default 0, tomada_por text, token text,
  lease_hasta real, plan_id text, resultado text, motivo text, creada real not null, actualizada real not null);
create index if not exists tareas_por_tomar on tareas (estado, disponible_en, prioridad);
create index if not exists tareas_por_dominio on tareas (dominio, estado);
create index if not exists tareas_por_plan on tareas (plan_id, estado);
create table if not exists dominios (dominio text primary key, proximo real not null default 0, bloqueado_hasta real not null default 0, motivo text);
create table if not exists planes (
  id text primary key, creado_por text not null, pais text not null, objetivo text not null, expectativas text not null,
  estado text not null default 'abierto', evaluacion text, creado real not null, cerrado real);
create table if not exists consumo (
  id integer primary key, momento real not null, agente text not null, modelo text not null, plan_id text, tarea_id text,
  entrada integer not null, salida integer not null, cache integer not null default 0, resultado text);
create table if not exists eventos (
  id integer primary key, momento real not null, agente text not null, que text not null, tarea_id text, detalle text);
create table if not exists vistas (url text primary key, huella text not null, vista real not null);
create table if not exists ajustes (clave text primary key, valor text not null);
create table if not exists rondas (
  id integer primary key, pais text not null, numero integer not null, tipo text not null, plan_id text not null, estado text not null, version text not null,
  medido text, causas text, nota text, creada real not null, cerrada real);
create table if not exists intentos (
  id integer primary key, ronda_id integer not null, pais text not null, decision text not null, sitio text not null default '', porque text not null,
  antes text, despues text, resultado text, momento real not null);
create table if not exists lectores (
  sitio text primary key, pais text not null, estado text not null, ronda_id integer, que_lee text, nota text, momento real not null);
"""


@lru_cache(maxsize=20000)
def casa(url: str | None) -> str:
    """Who answers at an address: ``fi.uba.ar`` and ``derecho.uba.ar`` are two houses of uba.ar, each with its own robots.txt and its own yes or no.
    The bare domain is its "www", so that it is never mistaken for all of them."""
    host = (urlsplit(url or "").hostname or "").lower().removeprefix("www.")
    return f"www.{host}" if host and host == dominio_de(url) else host


class LeasePerdido(RuntimeError):
    """The task is no longer this worker's: its lease ended and someone else may have it."""


class Cola:
    def __init__(self, ruta: Path | str | None = None, reloj=time.time) -> None:
        self.ruta = Path(ruta or CARPETA / "cola.sqlite")
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        self.reloj = reloj
        self.db = sqlite3.connect(self.ruta, timeout=30, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.create_function("casa", 1, casa, deterministic=True)
        self.db.execute("pragma busy_timeout = 30000")
        self.db.execute("pragma journal_mode = wal")
        self.db.execute("pragma synchronous = full")  # (the VPS may lose power: a closed task stays closed)
        self.db.executescript(ESQUEMA)

    def cerrar(self) -> None:
        self.db.close()

    @contextmanager
    def transaccion(self) -> Iterator[sqlite3.Connection]:
        self.db.execute("begin immediate")
        try:
            yield self.db
        except BaseException:
            self.db.execute("rollback")
            raise
        self.db.execute("commit")

    # ------------------------------------------------------------------ tasks
    def agregar(self, clave: str, tipo: str, agente: str, pais: str, datos: dict[str, Any], *, nivel: str = "", dominio: str = "",
                prioridad: int = 50, plan_id: str | None = None, max_intentos: int = 3, estado: str = PENDIENTE,
                disponible_en: float = 0) -> str | None:
        """The new task's id, or None when there is already one about the same thing."""
        ahora, id_ = self.reloj(), uuid.uuid4().hex[:12]
        fila = self.db.execute(
            "insert into tareas (id, clave, tipo, agente, pais, nivel, dominio, datos, prioridad, estado, max_intentos, disponible_en, plan_id, "
            "creada, actualizada) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) on conflict (clave) do nothing returning id",
            (id_, clave, tipo, agente, pais, nivel, dominio, json.dumps(datos, ensure_ascii=False), prioridad, estado, max_intentos,
             disponible_en, plan_id, ahora, ahora)).fetchall()
        return fila[0]["id"] if fila else None

    def tomar(self, quien: str, desde: str = PENDIENTE, *, lease: float = 300, tipos: Iterable[str] = (),
              paises: Iterable[str] = ()) -> dict[str, Any] | None:
        """The next task in that state, leased to ``quien``: by priority, then age, its site free and rested."""
        ahora, token = self.reloj(), uuid.uuid4().hex
        tipos, paises = tuple(tipos), tuple(paises)
        filtro = (f" and t.tipo in ({','.join('?' * len(tipos))})" if tipos else "") + (f" and t.pais in ({','.join('?' * len(paises))})" if paises else "")
        with self.transaccion() as db:
            fila = db.execute(
                f"""select t.id, t.dominio from tareas t left join dominios d on d.dominio = t.dominio
                where t.estado = ? and t.disponible_en <= ?{filtro}
                  and (t.dominio = '' or (coalesce(d.proximo, 0) <= ? and coalesce(d.bloqueado_hasta, 0) <= ?
                       and not exists (select 1 from tareas o where o.dominio = t.dominio and o.estado in ('en_curso', 'en_auditoria'))))
                order by t.prioridad, t.creada, t.rowid limit 1""", (desde, ahora, *tipos, *paises, ahora, ahora)).fetchone()
            if fila is None:
                return None
            db.execute("update tareas set estado = ?, tomada_por = ?, token = ?, lease_hasta = ?, intentos = intentos + 1, actualizada = ? "
                       "where id = ?", (TOMAR[desde], quien, token, ahora + lease, ahora, fila["id"]))
        return self.leer(fila["id"])

    def latido(self, tarea: dict[str, Any], lease: float = 300) -> None:
        """A long task says it is alive."""
        hecho = self.db.execute("update tareas set lease_hasta = ? where id = ? and token = ? returning id",
                                (self.reloj() + lease, tarea["id"], tarea["token"])).fetchall()
        if not hecho:
            raise LeasePerdido(tarea["id"])

    def cerrar_tarea(self, tarea: dict[str, Any], estado: str, resultado: dict[str, Any] | None = None, motivo: str = "") -> None:
        """Move a leased task on. A step that ended well starts the next one with its attempts at zero."""
        ahora = self.reloj()
        with self.transaccion() as db:
            hecho = db.execute(
                "update tareas set estado = ?, resultado = coalesce(?, resultado), motivo = ?, token = null, tomada_por = null, lease_hasta = null, "
                "intentos = 0, actualizada = ? where id = ? and token = ? returning id",
                (estado, json.dumps(resultado, ensure_ascii=False) if resultado is not None else None, motivo or None, ahora,
                 tarea["id"], tarea["token"])).fetchall()
            if not hecho:
                raise LeasePerdido(tarea["id"])
            self._evento(tarea["agente"], f"{tarea['tipo']}: {estado}", tarea["id"], motivo)

    def reintentar(self, tarea: dict[str, Any], motivo: str, espera_base: float = 60) -> str:
        """Back to the queue, each time later; at the limit it stays ``fallida`` with its reason."""
        ahora, agotada = self.reloj(), tarea["intentos"] >= tarea["max_intentos"]
        estado = FALLIDA if agotada else DEVOLVER[tarea["estado"]]
        espera = 0 if agotada else espera_base * 2 ** (tarea["intentos"] - 1)
        with self.transaccion() as db:
            hecho = db.execute("update tareas set estado = ?, motivo = ?, token = null, tomada_por = null, lease_hasta = null, disponible_en = ?, "
                               "actualizada = ? where id = ? and token = ? returning id",
                               (estado, motivo, ahora + espera, ahora, tarea["id"], tarea["token"])).fetchall()
            if not hecho:
                raise LeasePerdido(tarea["id"])
            self._evento(tarea["agente"], f"{tarea['tipo']}: {'fallida' if agotada else 'reintento'} {tarea['intentos']}/{tarea['max_intentos']}",
                         tarea["id"], motivo)
        return estado

    def recuperar(self, todas: bool = False) -> int:
        """Give back what dead workers held: expired leases, or every lease when the only dispatcher has just started."""
        ahora, n = self.reloj(), 0
        with self.transaccion() as db:
            for f in db.execute(f"select * from tareas where estado in ({','.join('?' * len(CON_LEASE))}) and (? or lease_hasta < ?)",
                                (*CON_LEASE, todas, ahora)).fetchall():
                agotada = f["intentos"] >= f["max_intentos"]
                db.execute("update tareas set estado = ?, motivo = ?, token = null, tomada_por = null, lease_hasta = null, actualizada = ? where id = ?",
                           (FALLIDA if agotada else DEVOLVER[f["estado"]], "el trabajador se cortó sin terminar", ahora, f["id"]))
                self._evento("GES", "tarea recuperada" if not agotada else "tarea fallida: se cortó cada vez", f["id"], f["tomada_por"])
                n += 1
        return n

    def reabrir(self, estado: str, dias: float) -> int:
        """What a source did not publish, or did not let us read, is asked again after a while."""
        ahora = self.reloj()
        return len(self.db.execute("update tareas set estado = 'pendiente', plan_id = null, intentos = 0, actualizada = ? "
                                   "where estado = ? and tipo in ('leer', 'ubicar') and actualizada < ? returning id",
                                   (ahora, estado, ahora - dias * 86400)).fetchall())

    def leer(self, id_: str) -> dict[str, Any]:
        fila = dict(self.db.execute("select * from tareas where id = ?", (id_,)).fetchone())
        fila["datos"] = json.loads(fila["datos"])
        fila["resultado"] = json.loads(fila["resultado"]) if fila["resultado"] else None
        return fila

    def listar(self, donde: str = "1", *valores: Any) -> list[dict[str, Any]]:
        return [self.leer(f["id"]) for f in self.db.execute(f"select id from tareas where {donde} order by prioridad, creada, rowid", valores).fetchall()]

    def contar(self, *columnas: str, donde: str = "1", valores: tuple = ()) -> list[dict[str, Any]]:
        cols = ", ".join(columnas)
        return [dict(f) for f in self.db.execute(f"select {cols}, count(*) n from tareas where {donde} group by {cols}", valores).fetchall()]

    def proxima_hora(self) -> float | None:
        """When the next waiting task may be taken."""
        fila = self.db.execute(
            "select min(max(t.disponible_en, coalesce(d.proximo, 0), coalesce(d.bloqueado_hasta, 0))) h from tareas t "
            "left join dominios d on d.dominio = t.dominio where t.estado in ('pendiente', 'para_auditar')").fetchone()
        return fila["h"]

    # ------------------------------------------------------------------ sites
    def descansar(self, dominio: str, segundos: float) -> None:
        if dominio:
            self.db.execute("insert into dominios (dominio, proximo) values (?, ?) on conflict (dominio) do update set proximo = max(proximo, excluded.proximo)",
                            (dominio, self.reloj() + segundos))

    def bloquear(self, url: str, dias: float, motivo: str) -> None:
        """The house that said no is left alone: nobody looks for another way in. Its neighbours under the same domain are asked on their own."""
        suya = casa(url)
        self.db.execute("insert into dominios (dominio, bloqueado_hasta, motivo) values (?, ?, ?) on conflict (dominio) do update "
                        "set bloqueado_hasta = excluded.bloqueado_hasta, motivo = excluded.motivo", (suya, self.reloj() + dias * 86400, motivo))
        self.db.execute("update tareas set estado = 'bloqueada', motivo = ?, actualizada = ? where estado = 'pendiente' and casa(json_extract(datos, '$.url')) = ?",
                        (motivo, self.reloj(), suya))

    def bloqueada(self, url: str) -> str | None:
        """Why that house is not asked now, if it is not."""
        fila = self.db.execute("select motivo from dominios where dominio = ? and bloqueado_hasta > ?", (casa(url), self.reloj())).fetchone()
        return (fila["motivo"] or "el sitio no deja leer") if fila else None

    def bloqueos_por_casa(self) -> int:
        """Once: a "no" used to close the whole domain. Where one house had been asked it stays its own; where several had, nobody knows whose
        it was, so each is asked one more time and answers for itself."""
        if self.ajuste("bloqueos_por_casa"):
            return 0
        n = 0
        with self.transaccion() as db:
            for d in db.execute("select * from dominios where bloqueado_hasta > ?", (self.reloj(),)).fetchall():
                casas = [f["h"] for f in db.execute("select distinct casa(json_extract(datos, '$.url')) h from tareas where dominio = ? and estado = 'bloqueada' and "
                                                    "json_extract(datos, '$.url') is not null", (d["dominio"],))]
                db.execute("update dominios set bloqueado_hasta = 0, motivo = null where dominio = ?", (d["dominio"],))
                if len(casas) > 1:
                    n += len(db.execute("update tareas set estado = 'guardada', motivo = 'cada sitio de ese dominio contesta por su cuenta', actualizada = ? where dominio = ? and "
                                        "estado = 'bloqueada' and tipo = 'leer' returning id", (self.reloj(), d["dominio"])).fetchall())
                else:
                    db.execute("insert or replace into dominios (dominio, bloqueado_hasta, motivo) values (?, ?, ?)",
                               (casas[0] if casas else casa("https://" + d["dominio"]), d["bloqueado_hasta"], d["motivo"]))
        self.ajuste("bloqueos_por_casa", self.reloj())
        return n

    # ------------------------------------------------------------------ log, settings, tokens
    def _evento(self, agente: str, que: str, tarea_id: str | None = None, detalle: str | None = "") -> None:
        self.db.execute("insert into eventos (momento, agente, que, tarea_id, detalle) values (?,?,?,?,?)",
                        (self.reloj(), agente, que, tarea_id, detalle or None))

    evento = _evento

    def ajuste(self, clave: str, valor: Any = None) -> Any:
        if valor is not None:
            self.db.execute("insert into ajustes values (?, ?) on conflict (clave) do update set valor = excluded.valor", (clave, json.dumps(valor)))
            return valor
        fila = self.db.execute("select valor from ajustes where clave = ?", (clave,)).fetchone()
        return json.loads(fila["valor"]) if fila else None

    def gastar(self, agente: str, modelo: str, entrada: int, salida: int, cache: int = 0, plan_id: str | None = None,
               tarea_id: str | None = None, resultado: str = "") -> None:
        self.db.execute("insert into consumo (momento, agente, modelo, plan_id, tarea_id, entrada, salida, cache, resultado) values (?,?,?,?,?,?,?,?,?)",
                        (self.reloj(), agente, modelo, plan_id, tarea_id, entrada, salida, cache, resultado))

    def gastado(self, desde: float = 0, plan_id: str | None = None) -> dict[str, Any]:
        fila = self.db.execute("select count(*) llamadas, coalesce(sum(entrada + salida + cache), 0) tokens from consumo where momento >= ? "
                               "and (? is null or plan_id = ?)", (desde, plan_id, plan_id)).fetchone()
        return dict(fila)
