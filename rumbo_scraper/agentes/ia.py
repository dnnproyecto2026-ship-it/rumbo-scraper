"""The only door to a model: Claude Code, on the plan of whoever is signed in, with a daily limit in tokens.

Off unless a person turns it on (``ia.activa``). The API keys of the environment are taken out of the child process, so it can
never bill an API: with no session and no quota it says so, and the work that needs no model goes on.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from rumbo_scraper.agentes.cola import Cola
from rumbo_scraper.agentes.organigrama import BARATO, CAPAZ, POR_CODIGO

RAIZ = Path(__file__).resolve().parents[2]
_SIN_CUOTA = re.compile(r"(?i)usage limit|limit reached|rate limit|out of (credits|usage)|resets (at )?\d")
_SIN_SESION = re.compile(r"(?i)signed in|log(?:ged)?[ -]?in\b|authenticat|oauth|/login")
_CLAVES = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "OPENAI_API_KEY", "FIRECRAWL_API_KEY", "RUMBO_ESTADO_SECRETO", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX")
# What each kind of call may use. ``guardia.py`` checks every one of them again, by path and by command.
HERRAMIENTAS = {"decidir": "", "ubicar_ia": "Read,Grep,WebFetch,WebSearch", "lector": "Read,Grep,Glob,Edit,Write"}


class SinIA(Exception):
    """Not now: it is off, the day's limit is spent or the plan has no quota left."""


def motor_de(tipo: str) -> str:
    return CAPAZ if tipo == "decidir" else BARATO


def disponible(cola: Cola, cfg: dict[str, Any], motor: str) -> None:
    ia = cfg["ia"]
    if not ia["activa"]:
        raise SinIA("la IA está apagada en agentes/config.json")
    hoy = datetime.fromtimestamp(cola.reloj()).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    if (cola.ajuste("sin_cuota_hasta") or 0) > cola.reloj():
        raise SinIA(cola.ajuste("sin_ia_porque") or "el plan de Claude está sin cuota")
    if cola.gastado(hoy)["tokens"] >= ia["tokens_por_dia"]:
        raise SinIA("se gastó el tope de tokens del día")
    usadas = cola.db.execute("select count(*) from consumo where momento >= ? and modelo = ?", (hoy, ia["modelos"][motor])).fetchone()[0]
    if usadas >= ia["llamadas_por_dia"][motor]:
        raise SinIA(f"se hicieron las {usadas} llamadas del día con el modelo {motor}")


def _esperar(cola: Cola, porque: str, segundos: float) -> SinIA:
    """Nobody calls again until then, and ``estado`` says why."""
    cola.ajuste("sin_ia_porque", porque)
    cola.ajuste("sin_cuota_hasta", cola.reloj() + segundos)
    return SinIA(porque)


def entorno() -> dict[str, str]:
    limpio = {k: v for k, v in os.environ.items() if k not in _CLAVES and "DATABASE_URL" not in k and not k.startswith("SUPABASE")}
    # (So that "python" is this one, with the repository's libraries, in a reader's own worktree too.)
    return {**limpio, "PATH": f"{Path(sys.executable).parent}{os.pathsep}{limpio.get('PATH', '')}"}


def sesion(correr_=subprocess.run) -> bool | None:
    """Whether Claude Code is signed in here, as it says itself, without spending a token. None when it does not say."""
    try:
        r = correr_([shutil.which("claude") or "claude", "auth", "status"], env=entorno(), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        dicho = json.loads(r.stdout).get("loggedIn")
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return None
    return dicho if isinstance(dicho, bool) else None


def preguntar(cola: Cola, cfg: dict[str, Any], tarea: dict[str, Any], pedido: str, correr=subprocess.run, correr_sesion=subprocess.run) -> Any:
    """The profile's answer as JSON, with its tokens written down whatever it answers."""
    motor = motor_de(tarea["tipo"])
    disponible(cola, cfg, motor)
    agente, modelo = POR_CODIGO[tarea["agente"]], cfg["ia"]["modelos"][motor]
    herramientas = HERRAMIENTAS[tarea["tipo"]]
    orden = [shutil.which("claude") or "claude", "-p", pedido, "--agent", agente.perfil, "--model", modelo, "--output-format", "json",
             "--max-turns", str(cfg["ia"]["turnos_max"][motor]), "--permission-mode", "dontAsk", "--no-session-persistence", "--tools", herramientas]
    if herramientas:
        orden += ["--allowedTools", herramientas]
    try:
        r = correr(orden, cwd=RAIZ, env={**entorno(), "RUMBO_AGENTE": tarea["agente"]}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1800)
    except FileNotFoundError as error:   # (not the task's fault: it waits, and the rest goes on)
        raise _esperar(cola, "Claude Code no está instalado en esta máquina, o el servicio no lo encuentra", cfg["ia"]["pausa_sin_cuota_seg"]) from error
    try:
        sobre = json.loads(r.stdout)
    except ValueError:
        sobre = {"is_error": True, "result": (r.stdout + r.stderr)[-500:]}
    uso, texto = sobre.get("usage") or {}, str(sobre.get("result") or "")
    gastados = sum(uso.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))
    if sobre.get("is_error") and not gastados:
        # No token spent: the model never saw the question. Whatever the words (they change with each version), it is the session, the quota or
        # the program, not the answer: the task waits whole, and it does not count as one of the day's calls.
        if _SIN_CUOTA.search(texto):
            raise _esperar(cola, "el plan de Claude está sin cuota", cfg["ia"]["pausa_sin_cuota_seg"])
        if sesion(correr_=correr_sesion) is False or _SIN_SESION.search(texto):
            raise _esperar(cola, "Claude Code no tiene la sesión iniciada en esta máquina", cfg["ia"]["pausa_sin_sesion_seg"])
        raise _esperar(cola, f"Claude Code no llega al modelo: {' '.join(texto.split())[:160] or 'no dijo por qué'}", cfg["ia"]["pausa_sin_cuota_seg"])
    cola.gastar(tarea["agente"], modelo, uso.get("input_tokens", 0) + uso.get("cache_creation_input_tokens", 0), uso.get("output_tokens", 0),
                uso.get("cache_read_input_tokens", 0), tarea["plan_id"], tarea["id"], "error" if sobre.get("is_error") else "ok")
    if sobre.get("is_error"):
        if _SIN_CUOTA.search(texto):
            raise _esperar(cola, "el plan de Claude está sin cuota", cfg["ia"]["pausa_sin_cuota_seg"])
        raise RuntimeError(f"Claude Code falló: {texto[:200]}")
    return extraer_json(texto)


def extraer_json(texto: str) -> Any:
    bloque = re.search(r"```(?:json)?\s*(.+?)```", texto, re.S)
    crudo = bloque[1] if bloque else texto[texto.find("{"):texto.rfind("}") + 1]
    return json.loads(crudo)
