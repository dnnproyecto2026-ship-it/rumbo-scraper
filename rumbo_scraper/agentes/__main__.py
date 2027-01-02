"""The commands of the agents. Everything that writes outside its own folder says so, and production is off."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from rumbo_scraper.agentes import cola as c
from rumbo_scraper.agentes.organigrama import AGENTES


def avisar_a_systemd() -> None:
    """Tell the service manager the loop turns (``WatchdogSec``): one that hangs is started again, not only one that dies."""
    import socket

    if destino := os.environ.get("NOTIFY_SOCKET"):
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
            s.sendto(b"WATCHDOG=1", "\0" + destino[1:] if destino.startswith("@") else destino)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m rumbo_scraper.agentes", description=__doc__)
    p.add_argument("--carpeta", type=Path, default=c.CARPETA, help="donde viven la cola y staging")
    sub = p.add_subparsers(dest="orden", required=True)
    sub.add_parser("organigrama", help="los 34 agentes")
    sub.add_parser("estado", help="el país en turno, sus medidas, por qué no salió lo que no salió, y los demás países")
    sub.add_parser("cobertura", help="qué falta por país y especialista")
    sub.add_parser("panel", help="escribe el panel en HTML")
    d = sub.add_parser("despachar", help="el proceso permanente")
    d.add_argument("--una-vez", action="store_true", help="termina cuando no queda nada para hacer")
    v = sub.add_parser("ver", help="una tarea entera")
    v.add_argument("tarea")
    pl = sub.add_parser("planificar", help="abre el próximo plan de un país (solo lo encola)")
    pl.add_argument("pais")
    sub.add_parser("evaluar", help="cierra los planes terminados")
    sub.add_parser("pausar")
    sub.add_parser("reanudar")
    sub.add_parser("recuperar", help="devuelve a la cola lo que quedó de un proceso cortado")
    ar = sub.add_parser("argentina", help="copia el padrón de Argentina desde la carpeta del operador (solo lee)")
    ar.add_argument("operador", type=Path, help="la carpeta donde corre el scraper de siempre, por ejemplo ~/rumbo-scraper")
    sub.add_parser("entregar", help="lo aprobado de Argentina, en listas para revisar y sumar a data/correcciones")
    l = sub.add_parser("lotear", help="arma un lote con lo aprobado de un país")
    l.add_argument("pais")
    i = sub.add_parser("ia", help="prende o apaga los modelos en esta máquina")
    i.add_argument("valor", choices=("prender", "apagar"))
    i.add_argument("--adoptar", action="store_true", help="con prender: los lectores que pasan el ensayo se prueban solos, y se deshacen solos si no mejoran")
    for nombre, ayuda in (("seguir", "otra ronda para un país que espera a una persona"), ("saltear", "pasar al país siguiente sin aprobar este")):
        x = sub.add_parser(nombre, help=ayuda)
        x.add_argument("pais", type=str.upper)
    pa = sub.add_parser("paises", help="en qué países trabaja esta máquina")
    pa.add_argument("lista", nargs="+", type=str.upper, choices=("AR", "CL", "UY", "PY", "PE", "BO"))
    for nombre, ayuda in (("aprobar", "el sí de una persona para llevar un lote a producción"), ("ensayar", "importa el lote y vuelve atrás, y dice qué cambiaría"), ("aplicar", "escribe un lote ya ensayado"), ("deshacer", "vuelve atrás un lote")):
        x = sub.add_parser(nombre, help=ayuda)
        x.add_argument("lote")
    a = p.parse_args(argv)

    from rumbo_scraper.agentes.despachador import Despachador, configuracion

    cfg = configuracion(local=a.carpeta / "config.local.json")
    if a.orden == "argentina":
        from rumbo_scraper.agentes import argentina

        operador = a.operador.expanduser().resolve()
        try:
            print(argentina.actualizar(operador, a.carpeta))
        except RuntimeError as error:
            print(f"No se pudo copiar el padrón: {error}", file=sys.stderr)
            return 1
    if a.orden in ("ia", "paises", "argentina"):
        local = a.carpeta / "config.local.json"
        a.carpeta.mkdir(parents=True, exist_ok=True)
        actual = json.loads(local.read_text(encoding="utf-8")) if local.exists() else {}
        nuevo = {"ia": {**actual.get("ia", {}), "activa": a.valor == "prender", "adoptar_lectores": a.valor == "prender" and a.adoptar}} if a.orden == "ia" else {"paises": a.lista} if a.orden == "paises" else \
            {"argentina": {**actual.get("argentina", {}), "operador": str(operador)}}
        local.write_text(json.dumps({**actual, **nuevo}, indent=2), encoding="utf-8")
        print((f"IA {'prendida' if a.valor == 'prender' else 'apagada'}" if a.orden == "ia" else f"Países: {', '.join(a.lista)}" if a.orden == "paises"
               else f"Argentina se copia de {operador} una vez por día") + ". Se aplica al reiniciar el despachador.")
        return 0
    if a.orden == "organigrama":
        for x in AGENTES:
            print(f"{x.titulo:58} {x.perfil:24} {x.motor}")
        return 0
    if a.orden == "cobertura":
        from rumbo_scraper.agentes.huecos import cobertura

        for pais in cfg["paises"]:
            filas = cobertura(pais, carpeta=a.carpeta)
            print(f"{pais}: " + ("sin padrón en data/paises" if not filas else ""))
            for f in filas:
                print(f"  {f['agente']}  {f['programas']:6} programas   duración {f['duracion_anios']:6}   título {f['titulo']:6}   modalidad {f['modalidad']:6}")
        return 0
    if a.orden == "despachar":
        from rumbo_scraper.agentes import tablero
        from rumbo_scraper.agentes.panel import escribir

        d = Despachador(a.carpeta, cfg)
        d.escuchar_senales()
        ultimo, envio = [0.0], tablero.Envio(d.cola)

        def girar(x: Despachador) -> None:
            avisar_a_systemd()
            if x.cola.reloj() - ultimo[0] > 15:
                ultimo[0] = x.cola.reloj()
                escribir(x.cola, x.staging, x.cfg)
                envio.mandar(x.carpeta / "estado.json")

        d.correr(hasta_vaciar=a.una_vez, al_girar=girar)
        escribir(d.cola, d.staging, cfg)
        return 0

    cola = c.Cola(a.carpeta / "cola.sqlite")
    if a.orden == "estado":
        from rumbo_scraper.agentes import rondas

        if cfg["rondas"]["activas"]:
            print(rondas.informe(cola, cfg, a.carpeta))
        cuentas = {f["estado"]: f["n"] for f in cola.contar("estado")}
        latido = cola.ajuste("latido")
        print("COLA" + (f", última señal hace {max(0, int(cola.reloj() - latido))} segundos" if latido else ", sin señal todavía") + f". IA {'prendida' if cfg['ia']['activa'] else 'apagada'}"
              f", lectores {'a prueba solos' if cfg['ia']['adoptar_lectores'] else 'los revisa una persona'}, producción {'prendida' if cfg['produccion']['habilitada'] else 'apagada'}")
        print(" · ".join(f"{e} {cuentas[e]}" for e in c.ESTADOS if e in cuentas) or "la cola está vacía")
        if cfg["ia"]["activa"] and (cola.ajuste("sin_cuota_hasta") or 0) > cola.reloj():
            print(f"EL LÍDER NO PUEDE TRABAJAR: {cola.ajuste('sin_ia_porque') or 'sin cuota'}. Se prueba de nuevo en {int((cola.ajuste('sin_cuota_hasta') - cola.reloj()) // 60) + 1} minutos")
        print(f"tokens usados: {cola.gastado()['tokens']} en {cola.gastado()['llamadas']} llamadas" + ("   EN PAUSA" if (a.carpeta / "PAUSA").exists() else ""))
    elif a.orden == "ver":
        print(json.dumps(cola.leer(a.tarea), ensure_ascii=False, indent=2))
    elif a.orden == "planificar":
        from rumbo_scraper.agentes import planes
        from rumbo_scraper.agentes.argentina import linea_activa
        from rumbo_scraper.agentes.huecos import huecos, reservados

        plan = planes.planificar(cola, a.pais.upper(), *huecos(a.pais.upper(), carpeta=a.carpeta, linea_de_posgrados=linea_activa(cfg, "pos_datos")), cfg, reservados(dias=cfg["reserva"]["dias"]))
        print(plan or "nada nuevo para hacer en ese país")
    elif a.orden == "evaluar":
        from rumbo_scraper.agentes.planes import evaluar

        print(json.dumps(evaluar(cola, cfg), ensure_ascii=False, indent=2))
    elif a.orden in ("seguir", "saltear"):
        from rumbo_scraper.agentes import rondas

        r = rondas.ultima(cola, a.pais)
        if r is None or r["estado"] == "leyendo":
            print("ese país no tiene una ronda cerrada")
            return 1
        cola.db.execute("update rondas set estado = ?, nota = ? where id = ?", ("salteada" if a.orden == "saltear" else "sin_muestra", "lo pidió una persona", r["id"]))
        print(f"{a.pais}: {'se pasa al siguiente' if a.orden == 'saltear' else 'se abre otra ronda'}")
    elif a.orden == "pausar":
        (a.carpeta / "PAUSA").touch()
    elif a.orden == "reanudar":
        (a.carpeta / "PAUSA").unlink(missing_ok=True)
    elif a.orden == "recuperar":
        print(f"{cola.recuperar()} tareas devueltas a la cola")
    else:
        from rumbo_scraper.agentes import publicador
        from rumbo_scraper.agentes.staging import Staging

        staging = Staging(a.carpeta)
        if a.orden == "panel":
            from rumbo_scraper.agentes.panel import escribir

            print(escribir(cola, staging, cfg))
            return 0
        if a.orden == "entregar":
            staging.recibir(cola)
            for nombre, n in staging.entregar_argentina().items():
                print(f"{n:6}  {a.carpeta / 'entrega' / nombre}.tsv")
            return 0
        if a.orden == "lotear":
            staging.recibir(cola)
            print(staging.lotear(a.pais.upper(), cfg["lotes"]["max_instituciones"], cfg["lotes"]["min_datos"]) or "no hay datos aprobados esperando")
            return 0
        if a.orden == "aprobar":
            staging.lote(a.lote)   # (that it exists)
            (a.carpeta / "aprobaciones").mkdir(exist_ok=True)
            (a.carpeta / "aprobaciones" / f"{a.lote}.ok").touch()
            print(f"{a.lote} aprobado. Producción sigue {'habilitada' if cfg['produccion']['habilitada'] else 'apagada'}.")
            return 0
        url = os.environ.get("RUMBO_PUBLICADOR_DATABASE_URL")
        if not url:
            print("Falta RUMBO_PUBLICADOR_DATABASE_URL: la base donde se ensaya (una local). DATABASE_URL no se mira a propósito.", file=sys.stderr)
            return 2
        importadores = Path(os.environ.get("RUMBO_APP", Path.home() / "Desktop" / "Rumbo")) / "database" / "scripts"
        try:
            r = (publicador.ensayar(staging, a.lote, url, importadores, cfg) if a.orden == "ensayar" else
                 publicador.aplicar(staging, a.lote, url, cfg) if a.orden == "aplicar" else publicador.deshacer(staging, a.lote, url, cfg))
        except publicador.NoPublica as no:
            print(f"No: {no}", file=sys.stderr)
            return 1
        print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
