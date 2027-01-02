"""The process that never stops: it takes the next task the moment one ends.

It sleeps only when there is nothing to do, and until the next thing is due. One per machine (a lock file), so what a dead one
held goes back to the queue at once. Readers, auditors and the model each have their own places: a batch is audited while the next is
read, and a slow model call holds nothing.

- ``maquina_fija/agentes/PAUSA``: it finishes what it has and takes nothing new until the file goes.
- ``maquina_fija/PARAR`` (the same as the operator's) or SIGTERM: it finishes what it has and ends.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

from rumbo_scraper.agentes import cola as c
from rumbo_scraper.agentes import argentina, ia, planes, publicador
from rumbo_scraper.agentes.auditoria import auditar
from rumbo_scraper.agentes.descarga import Bloqueado, Lector, NoEsta, Pasajero
from rumbo_scraper.agentes.huecos import RAIZ, es_suyo, huecos, reservados, traer_correcciones
from rumbo_scraper.agentes.lectura import _lineas, direcciones, leer_oferta, ubicar
from rumbo_scraper.agentes.staging import Staging
from rumbo_scraper.verificacion import plano

CONFIG = RAIZ / "agentes" / "config.json"
# Argentina's readers are the lines the fixed machine already runs, under the same locks: two of the same never run together.
LINEAS = {"uni_codigo": "AR-GRA", "inst_univ": "AR-GRA", "uni_enlaces": "AR-PRE", "uni_ocr": "AR-PRE", "terciarios": "AR-TER", "pos_datos": "AR-POS",
          "pos_planes": "AR-POS", "vigilancia": "AR"}


def configuracion(ruta: Path = CONFIG, local: Path | None = None) -> dict[str, Any]:
    """The repository's limits, with what this machine changes of them (``maquina_fija/agentes/config.local.json``)."""
    cfg = json.loads(ruta.read_text(encoding="utf-8"))
    local = local or c.CARPETA / "config.local.json"
    for clave, valor in (json.loads(local.read_text(encoding="utf-8")) if local.exists() else {}).items():
        cfg[clave] = {**cfg[clave], **valor} if isinstance(valor, dict) else valor
    return cfg


class Despachador:
    def __init__(self, carpeta: Path | None = None, cfg: dict[str, Any] | None = None, raiz: Path = RAIZ,
                 lector: Callable[[], Lector] | None = None, correr_ia=subprocess.run) -> None:
        self.carpeta, self.raiz = Path(carpeta or c.CARPETA), raiz
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.cfg = cfg or configuracion()
        cortesia = self.cfg["cortesia"]
        self.lector = lector or (lambda: Lector(cortesia["timeout_seg"], cortesia["pausa_por_dominio_seg"]))
        self.correr_ia = correr_ia
        # The local copy of rumboi's base where batches are rehearsed. A remote one is not taken: production is another command, and a person's.
        self.url_staging = os.environ.get("RUMBO_STAGING_DATABASE_URL", "")
        if self.url_staging and urlsplit(self.url_staging).hostname not in self.cfg["staging"]["hosts"]:
            raise SystemExit("RUMBO_STAGING_DATABASE_URL no es una base local: el despachador no escribe en otra")
        self.importadores = Path(os.environ.get("RUMBO_APP", Path.home() / "Desktop" / "Rumbo")) / "database" / "scripts"
        self.cola = c.Cola(self.carpeta / "cola.sqlite")
        self.staging = Staging(self.carpeta)
        self.fin = False
        self._turno = 0
        self._huecos: dict[str, tuple] = {}
        self._sin_trabajo: dict[str, float] = {}      # country -> when to look for a plan again
        self._servido: dict[tuple[str, str], int] = {}   # (place, country) -> its last turn
        self._seguidos: dict[str, int] = {}
        self._reserva: dict[str, float] = {}
        self._frescura = 0.0

    # ------------------------------------------------------------------ one task (each in its thread, with its own connection)
    def _hacer(self, tarea: dict[str, Any]) -> None:
        cola, lector = c.Cola(self.carpeta / "cola.sqlite"), self.lector()
        cerrar: tuple[str, dict | None, str] | None = None
        try:
            try:
                cerrar = getattr(self, f"_{tarea['tipo']}" if tarea["estado"] != c.EN_AUDITORIA else "_auditar")(cola, tarea, lector)
            except Bloqueado as no:
                if no.sitio:
                    cola.bloquear(tarea["dominio"], self.cfg["cortesia"]["bloqueo_dias"], str(no))
                cerrar = (c.BLOQUEADA, None, str(no))
            except NoEsta as no:
                cerrar = (c.SIN_DATO, None, str(no))
            except ia.SinIA as no:
                # (Not its fault: the attempt does not count.)
                cola.db.execute("update tareas set estado = 'espera_ia', intentos = max(intentos - 1, 0), token = null, tomada_por = null, lease_hasta = null, "
                                "motivo = ? where id = ? and token = ?", (str(no), tarea["id"], tarea["token"]))
                return
            except Exception as error:
                motivo = str(error) if isinstance(error, Pasajero) else f"{type(error).__name__}: {error}"[:300]
                cola.reintentar(tarea, motivo, self.cfg["cola"]["espera_base_seg"])
                return
            cola.cerrar_tarea(tarea, *cerrar)
        except c.LeasePerdido:
            cola.evento(tarea["agente"], "llegó tarde: la tarea ya era de otro", tarea["id"])
        finally:
            cola.descansar(tarea["dominio"], self.cfg["cortesia"]["pausa_por_dominio_seg"])
            lector.cerrar()
            cola.cerrar()

    def _leer(self, cola: c.Cola, t: dict, lector: Lector):
        r = leer_oferta(t["datos"], lector)
        if not r["observaciones"]:
            return c.SIN_DATO, r, "la página no dice lo que falta"
        # The manager's own look before the audit: what was asked for, with its proof.
        if any(o["campo"] not in t["datos"]["campos"] or not o["evidencia"] for o in r["observaciones"]):
            return c.RECHAZADA, r, "el gestor lo devolvió: trae algo que nadie pidió o sin evidencia"
        return c.PARA_AUDITAR, r, ""

    def _auditar(self, cola: c.Cola, t: dict, lector: Lector):
        staging = Staging(self.carpeta)
        try:
            si, no = auditar(t, lector, staging.aprobados())
        finally:
            staging.cerrar()
        r = {**t["resultado"], "observaciones": si, "rechazadas": no}
        return (c.APROBADA, r, "") if si else (c.RECHAZADA, r, "; ".join(sorted({m for o in no for m in o["motivos"]})))

    def _ubicar(self, cola: c.Cola, t: dict, lector: Lector):
        d = t["datos"]
        halladas = ubicar(d["programas"], direcciones(d["sitio"], lector, self.cfg["plan"]["paginas_por_institucion"]))
        faltan = [p for p in d["programas"] if p["clave"] not in halladas]
        for p in d["programas"]:
            if p["clave"] in halladas:
                planes.encolar_lectura(cola, t["pais"], p["agente"], {**p, "codigo": d["codigo"], "universidad": d["universidad"], "sitio": d["sitio"],
                                                                     "url": halladas[p["clave"]]}, self.cfg, t["plan_id"])
        if faltan:
            cola.agregar(f"ubicar_ia:{t['pais']}:{d['codigo']}", "ubicar_ia", faltan[0]["agente"], t["pais"], {**d, "programas": faltan}, prioridad=60,
                         plan_id=t["plan_id"], estado=c.ESPERA_IA, max_intentos=2)
        return c.HECHA, {"halladas": len(halladas), "sin_hallar": len(faltan)}, ""

    def _vigilar(self, cola: c.Cola, t: dict, lector: Lector):
        pagina = lector.leer(t["datos"]["url"])
        huella = hashlib.sha256(plano("\n".join(_lineas(pagina.html))).encode()).hexdigest()
        previa = cola.db.execute("select huella from vistas where url = ?", (t["datos"]["url"],)).fetchone()
        cola.db.execute("insert into vistas values (?,?,?) on conflict (url) do update set huella = excluded.huella, vista = excluded.vista",
                        (t["datos"]["url"], huella, cola.reloj()))
        if previa is None or previa["huella"] == huella:
            return c.HECHA, {"cambio": False}, ""
        cola.db.execute("update tareas set estado = 'pendiente', plan_id = null, intentos = 0, motivo = 'la página cambió' where tipo = 'leer' and estado in "
                        "('sin_dato', 'en_staging', 'publicada', 'rechazada') and json_extract(datos, '$.url') = ?", (t["datos"]["url"],))
        return c.HECHA, {"cambio": True}, "la página cambió: se lee de nuevo"

    def _linea(self, cola: c.Cola, t: dict, lector: Lector):
        nombre = t["datos"]["linea"]
        with open(self.raiz / "maquina_fija" / f"linea_{nombre}.lock", "w") as candado:
            try:
                fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                return c.HECHA, {"corrida": False}, "ya la está corriendo la máquina fija"
            r = subprocess.Popen(["bash", "entregables/maquina_fija/automatico.sh", "__linea", nombre], cwd=self.raiz, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            while True:
                try:
                    codigo = r.wait(timeout=self.cfg["cola"]["lease_seg"] / 3)
                    break
                except subprocess.TimeoutExpired:
                    cola.latido(t, self.cfg["cola"]["lease_seg"])
        if codigo:
            raise RuntimeError(f"la línea {nombre} terminó con error {codigo}")
        return c.HECHA, {"corrida": True}, ""

    # ------------------------------------------------------------------ the three things a model is asked
    def _decidir(self, cola: c.Cola, t: dict, lector: Lector):
        pedido = ("Un plan no llegó a lo esperado. Decidí qué hacer, según tu perfil, y contestá solo con el JSON.\n"
                  + json.dumps(t["datos"], ensure_ascii=False, separators=(",", ":")))
        acciones = planes.validar_decision(ia.preguntar(cola, self.cfg, t, pedido, self.correr_ia))
        return c.HECHA, {"acciones": acciones, "hechas": planes.aplicar_decision(cola, t, acciones, self.cfg)}, ""

    def _ubicar_ia(self, cola: c.Cola, t: dict, lector: Lector):
        d = t["datos"]
        tope = d["programas"][:self.cfg["plan"]["paginas_por_institucion"]]
        pedido = (f"Modo ubicar. Sitio oficial: {d['sitio']} ({d['universidad']}). Buscá la página oficial de cada programa y contestá solo con el JSON "
                  "{\"paginas\": {clave: url}}; lo que no encuentres, dejalo afuera.\n" + "\n".join(f"{p['clave']} = {p['programa']}" for p in tope))
        dicho = ia.preguntar(cola, self.cfg, t, pedido, self.correr_ia).get("paginas") or {}
        puestas = 0
        for p in tope:
            # It points at a page; the datum is still read and audited by code.
            if isinstance(dicho.get(p["clave"]), str) and dicho[p["clave"]].startswith(("https://", "http://")) and es_suyo(dicho[p["clave"]], d["sitio"]):
                puestas += planes.encolar_lectura(cola, t["pais"], p["agente"], {**p, "codigo": d["codigo"], "universidad": d["universidad"], "sitio": d["sitio"],
                                                                                "url": dicho[p["clave"]]}, self.cfg, t["plan_id"]) is not None \
                    or planes.releer_en(cola, p["clave"], dicho[p["clave"]])
        return c.HECHA, {"ubicadas": puestas, "pedidas": len(tope)}, ""

    def _lector(self, cola: c.Cola, t: dict, lector: Lector):
        """A new reader is written in a worktree of its own and left on its branch with its tests run: a person merges it."""
        rama = "lector/" + t["datos"]["sitio"].replace(".", "-")
        taller = self.carpeta / "taller" / t["datos"]["sitio"]
        if not taller.exists():
            subprocess.run(["git", "worktree", "add", "-B", rama, str(taller), "HEAD"], cwd=self.raiz, check=True, capture_output=True)
        pedido = (f"Modo lector, en {taller}. Ningún lector lee {t['datos']['sitio']}. Pedido del gestor: {t['datos']['pedido']}\nPáginas:\n" + "\n".join(t["datos"]["urls"])
                  + "\nEscribí el lector y su prueba, corré las pruebas y contestá solo con el JSON {\"archivos\": [..], \"que_lee\": \"..\"}.")
        dicho = ia.preguntar(cola, self.cfg, t, pedido, lambda orden, **k: self.correr_ia(orden, **{**k, "cwd": taller}))
        git = lambda *a: subprocess.run(["git", "-c", "user.name=Agentes rumbo-scraper", "-c", "user.email=agentes@localhost", *a], cwd=taller, check=True,
                                        capture_output=True, text=True).stdout
        git("add", "-A")
        tocados = git("diff", "--cached", "--name-only").split()
        pruebas = [x.removesuffix(".py").replace("/", ".") for x in tocados if x.startswith("tests/test_") and x.endswith(".py")]
        if ajenos := [x for x in tocados if not x.startswith(("rumbo_scraper/parsers/", "tests/"))]:
            raise RuntimeError(f"el lector tocó lo que no es suyo: {', '.join(ajenos[:3])}")
        if not pruebas:
            raise RuntimeError("el lector vino sin prueba")
        # Its word is not enough here either: the tests run again, and the whole suite is the person's who reviews the branch.
        corrida = subprocess.run([sys.executable, "-m", "unittest", *pruebas], cwd=taller, env={**ia.entorno(), "PYTHONPATH": "."}, capture_output=True, text=True, timeout=600)
        if corrida.returncode:
            raise RuntimeError("las pruebas del lector nuevo fallan: " + corrida.stderr.strip().splitlines()[-1][:200])
        git("commit", "-q", "-m", f"Reader for {t['datos']['sitio']}, written by {t['agente']} from a failed plan; not reviewed")
        cola.evento(t["agente"], "necesita una persona", t["id"], f"hay un lector para revisar en la rama {rama}")
        return c.HECHA, {"rama": rama, "archivos": tocados, "que_lee": dicho.get("que_lee")}, f"lector para revisar en la rama {rama}"

    def _lotes(self) -> None:
        """The publisher, up to staging: each country's approved data becomes a batch, rehearsed and applied to the local base."""
        staging, url = Staging(self.carpeta), self.url_staging
        cola = c.Cola(self.carpeta / "cola.sqlite")
        try:
            for pais in [p for p in self.cfg["paises"] if p != "AR"]:
                while lote := staging.lotear(pais, self.cfg["lotes"]["max_instituciones"], self.cfg["lotes"]["min_datos"]):
                    pendientes = [lote]
                    while pendientes:
                        lote = pendientes.pop(0)
                        try:
                            avisos = publicador.ensayar(staging, lote, url, self.importadores, self.cfg)["avisos"]
                            if not avisos:
                                publicador.aplicar(staging, lote, url, self.cfg)
                        except Exception as error:
                            avisos = [str(error)[:300]]
                            staging.marcar(lote, "observado", {"avisos": avisos})
                        if avisos and len(staging.lote(lote)["instituciones"]) > 1:
                            pendientes += staging.partir(lote)
                        cola.evento("PUB", f"lote {staging.lote(lote)['estado']} en staging", detalle=f"{lote}: {'; '.join(avisos) or 'sin avisos'}")
        finally:
            cola.cerrar()
            staging.cerrar()

    # ------------------------------------------------------------------ the loop
    def parar(self, *_: Any) -> None:
        self.fin = True

    def _detenido(self) -> bool:
        return self.fin or (self.carpeta / "PARAR").exists() or (self.carpeta == c.CARPETA and (self.raiz / "maquina_fija" / "PARAR").exists())

    def _turnos(self, clase: str, ocupan: list[str]) -> list[str]:
        """Which country the next free place is for, in order. The first country takes it unless the others have less than their share;
        the others go in turn, the one that has waited longest first. A place nobody of the preferred can use goes to the next."""
        r, cupo = self.cfg["reparto"], self.cfg["concurrencia"][clase]
        primero, suyos = r["primero"], [x for x in ocupan if x == r["primero"]]
        demas = sorted((p for p in self.cfg["paises"] if p != primero), key=lambda p: self._servido.get((clase, p), 0))
        if primero not in self.cfg["paises"]:
            return demas
        ajenos = r["lugares_para_los_demas"].get(clase, cupo)
        if cupo > ajenos:
            le_toca = len(suyos) < cupo - ajenos
        else:   # one place for all: two turns of every three
            le_toca = self._seguidos.get(clase, 0) < 2
        return [primero, *demas] if le_toca else [*demas, primero]

    def _tomar(self, clase: str, ocupan: list[str] = ()) -> dict[str, Any] | None:
        lease, nombre = self.cfg["cola"]["lease_seg"], f"{clase}-{self._turno}"
        for pais in self._turnos(clase, list(ocupan)):
            if clase == "ia":
                fila = self.cola.db.execute("select tipo from tareas where estado = 'espera_ia' and pais = ? order by prioridad, creada, rowid limit 1", (pais,)).fetchone()
                try:
                    if fila is None:
                        continue
                    ia.disponible(self.cola, self.cfg, ia.motor_de(fila["tipo"]))
                except ia.SinIA:
                    continue
                tarea = self.cola.tomar(nombre, c.ESPERA_IA, lease=3600, tipos=(fila["tipo"],), paises=(pais,))
            else:
                tarea = self.cola.tomar(nombre, c.PARA_AUDITAR if clase == "auditores" else c.PENDIENTE, lease=lease, paises=(pais,))
            if tarea:
                self._turno += 1
                self._servido[(clase, pais)] = self._turno
                self._seguidos[clase] = self._seguidos.get(clase, 0) + 1 if pais == self.cfg["reparto"]["primero"] else 0
                return tarea
        return None

    def _refrescar(self) -> None:
        """What others did since: main's lists, and Argentina's register. In a place of its own, because it may take minutes."""
        cola = c.Cola(self.carpeta / "cola.sqlite")
        try:
            if not traer_correcciones(self.carpeta, self.raiz):
                cola.evento("GES", "no se pudo leer main de GitHub", detalle="se sigue con las listas de esta copia")
            if "AR" in self.cfg["paises"] and argentina.vencido(self.cfg, self.carpeta):
                try:
                    cola.evento("AR", "padrón copiado", detalle=argentina.actualizar(Path(self.cfg["argentina"]["operador"]).expanduser(), self.carpeta))
                except Exception as error:
                    cola.evento("AR", "el padrón no se pudo copiar", detalle=str(error)[:300])
        finally:
            cola.cerrar()

    def reponer(self) -> int:
        """Close what is done and open the plans that are missing: every country has its own, so none waits for another's to end."""
        planes.evaluar(self.cola, self.cfg)
        self.staging.recibir(self.cola)
        r, ahora, nuevos = self.cfg["reparto"], time.monotonic(), 0
        abiertos = {f["pais"]: f["n"] for f in self.cola.db.execute("select pais, count(*) n from planes where estado = 'abierto' group by pais")}
        for pais in sorted(self.cfg["paises"], key=lambda p: p != r["primero"]):
            tope = r["planes_del_primero"] if pais == r["primero"] else r["planes_de_cada_otro"]
            if abiertos.get(pais, 0) >= tope or self._sin_trabajo.get(pais, 0) > ahora:
                continue
            # (The register changes when a person brings another: reading it once an hour is enough.)
            guardado = self._huecos.get(pais)
            if guardado is None or ahora - guardado[0] > 3600:
                guardado = self._huecos[pais] = (ahora, *huecos(pais, self.raiz, self.carpeta, argentina.linea_activa(self.cfg, "pos_datos")))
            if planes.planificar(self.cola, pais, guardado[1], guardado[2], self.cfg, self._reserva):
                nuevos += 1
            else:
                self._sin_trabajo[pais] = ahora + 600
        if self.cfg["lineas_existentes"]["activas"] and "AR" in self.cfg["paises"]:
            nuevos += self._lineas_de_argentina()
        if not nuevos and not abiertos:
            nuevos = self._vigilancia()
        return nuevos

    def _lineas_de_argentina(self) -> int:
        if self.cola.db.execute("select count(*) from tareas where tipo = 'linea' and estado in ('pendiente', 'en_curso')").fetchone()[0] \
                >= self.cfg["lineas_existentes"]["maximo"]:
            return 0
        ultima = {f["l"]: f["u"] for f in self.cola.db.execute("select json_extract(datos, '$.linea') l, max(creada) u from tareas where tipo = 'linea' group by 1")}
        linea = min(LINEAS, key=lambda x: ultima.get(x, 0))
        return self.cola.agregar(f"linea:{linea}:{int(self.cola.reloj() // 21600)}", "linea", LINEAS[linea], "AR", {"linea": linea}, prioridad=45) is not None

    def _vigilancia(self) -> int:
        """With no gap left to work on: reopen what is old enough and look at the pages again, a few at a time."""
        n = self.cola.reabrir(c.SIN_DATO, self.cfg["cola"]["sin_dato_dias"]) + self.cola.reabrir(c.BLOQUEADA, self.cfg["cortesia"]["bloqueo_dias"])
        dias = self.cfg["vigilancia"]["cada_dias"]
        ventana = int(self.cola.reloj() // (dias * 86400))
        for f in self.cola.db.execute("select distinct json_extract(datos, '$.url') url, dominio, pais from tareas t where tipo = 'leer' and estado in "
                                      "('sin_dato', 'en_staging', 'publicada') and actualizada < ? and not exists (select 1 from vistas v where v.url = "
                                      "json_extract(t.datos, '$.url') and v.vista > ?) limit 40",
                                      (self.cola.reloj() - dias * 86400, self.cola.reloj() - dias * 86400)).fetchall():
            n += self.cola.agregar(f"vigilar:{f['url']}:{ventana}", "vigilar", "MEJ", f["pais"], {"url": f["url"]}, dominio=f["dominio"], prioridad=80) is not None
        return n

    def correr(self, hasta_vaciar: bool = False, al_girar: Callable[["Despachador"], None] | None = None) -> None:
        """Until told to stop; ``hasta_vaciar`` ends when nothing can be taken (the tests and ``despachar --una-vez``)."""
        candado = open(self.carpeta / "despachador.lock", "w")
        try:
            fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise SystemExit("ya hay un despachador corriendo") from error
        self.cola.recuperar(todas=True)
        self.cola.evento("GES", "despachador en marcha")
        lugares = {k: self.cfg["concurrencia"][k] for k in ("auditores", "lectores", "ia")}
        en_curso: dict[Future, tuple[str, str]] = {}   # what each place is doing: (kind, country)
        with ThreadPoolExecutor(max_workers=sum(lugares.values()) + 2) as pool:
            while not self._detenido():
                pausa = (self.carpeta / "PAUSA").exists()
                self.cola.ajuste("latido", self.cola.reloj())
                self.cola.recuperar()
                tomadas = 0
                clases = [k for k, _ in en_curso.values()]
                if not pausa:
                    horas = self.cfg["reserva"]["traer_main_horas"]
                    if "refresco" not in clases and time.monotonic() - self._frescura > horas * 3600 or not self._frescura:
                        # (The first time it waits: planning on old lists is doing someone's work again.)
                        primera, self._frescura = not self._frescura, time.monotonic()
                        refresco = pool.submit(self._refrescar)
                        if primera:
                            refresco.result()
                            self._al_dia()
                        else:
                            en_curso[refresco] = ("refresco", "")
                    self.reponer()
                    for clase, cupo in lugares.items():
                        while len(ocupan := [p for k, p in en_curso.values() if k == clase]) < cupo and (tarea := self._tomar(clase, ocupan)):
                            en_curso[pool.submit(self._hacer, tarea)] = (clase, tarea["pais"])
                            tomadas += 1
                    if self.url_staging and "publicador" not in clases and self.staging.db.execute(
                            "select count(*) from observaciones where lote is null and pais <> 'AR'").fetchone()[0] and not self._por_leer():
                        en_curso[pool.submit(self._lotes)] = ("publicador", "")
                if al_girar:
                    al_girar(self)
                if en_curso:
                    for f in wait(en_curso, timeout=5, return_when=FIRST_COMPLETED).done:
                        clase, _ = en_curso.pop(f)
                        f.result()
                        if clase == "refresco":
                            self._al_dia()
                    continue
                if tomadas:
                    continue
                espera = self._descanso()
                if hasta_vaciar and espera > 60:
                    break
                fin = time.monotonic() + (1 if pausa else espera)
                while time.monotonic() < fin and not self._detenido():
                    time.sleep(min(1.0, max(0.01, fin - time.monotonic())))
            wait(en_curso)
        planes.evaluar(self.cola, self.cfg)
        self.staging.recibir(self.cola)
        self.cola.evento("GES", "despachador detenido")
        candado.close()

    def _al_dia(self) -> None:
        self._huecos.clear()
        self._sin_trabajo.clear()
        self._reserva = reservados(self.raiz, self.cfg["reserva"]["dias"])

    def _por_leer(self) -> int:
        """Tasks of the open plans still on their way: a batch waits for its plan, so it is one and not twenty."""
        return self.cola.db.execute("select count(*) from tareas where pais <> 'AR' and estado in ('pendiente', 'en_curso', 'para_auditar', 'en_auditoria') and disponible_en <= ?",
                                    (self.cola.reloj(),)).fetchone()[0]

    def _descanso(self) -> float:
        """How long until something is due: no looking in a loop for work that is not there."""
        proxima = self.cola.proxima_hora()
        tope = float(self.cfg["vigilancia"]["descanso_seg"])
        return tope if proxima is None else min(tope, max(0.05, proxima - self.cola.reloj()))

    def escuchar_senales(self) -> None:
        signal.signal(signal.SIGTERM, self.parar)
        signal.signal(signal.SIGINT, self.parar)
