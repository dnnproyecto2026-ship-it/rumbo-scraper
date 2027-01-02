#!/usr/bin/env python3
"""The lock on each profile: Claude Code runs this before every tool call and it says no (exit 2) to what is not its job.

A profile's text asks; this refuses. Commands go by a list of what may run, not of what may not, and one at a time.
Called by the ``hooks`` of each file in ``.claude/agents/`` with the kind of agent as its argument.
"""

import json
import os
import re
import shlex
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
# (A reader being written lives in its own worktree, and the lock with it: the paths are that tree's.)
# (Only the reader of one site and its test: the parsers everybody shares are a person's.)
ESCRIBE = {"especialista": ("rumbo_scraper/parsers/de_sitio/", "tests/test_de_sitio_*"), "mejora": ("rumbo_scraper/parsers/de_sitio/", "tests/test_de_sitio_*", "agentes/MEMORIA.md"),
           "gestor": ("agentes/MEMORIA.md",), "coordinador": (), "auditor": (), "publicador": ()}
_PROPIOS = ("estado", "panel", "organigrama", "ver", "leer", "cobertura")
ORDENES = {
    "gestor": (*_PROPIOS, "planificar", "pausar", "reanudar", "recuperar"), "coordinador": (*_PROPIOS, "planificar"), "especialista": _PROPIOS,
    "auditor": (*_PROPIOS, "auditar"), "publicador": (*_PROPIOS, "lotear", "ensayar"), "mejora": (*_PROPIOS, "evaluar")}
_ENCADENA = re.compile(r"[;&|`<>\n]|\$\(|\$\{")


def por_que_no(clase: str, herramienta: str, entrada: dict) -> str | None:
    if clase not in ESCRIBE:
        return f"no hay un agente {clase!r}"
    if herramienta in ("Write", "Edit", "NotebookEdit"):
        ruta = Path(entrada.get("file_path") or entrada.get("notebook_path") or "")
        ruta = Path(os.path.realpath(ruta if ruta.is_absolute() else RAIZ / ruta))
        if not ruta.is_relative_to(RAIZ):
            return "fuera del repositorio"
        relativa = ruta.relative_to(RAIZ).as_posix()
        if any(relativa == p or (p.endswith(("/", "*")) and relativa.startswith(p.rstrip("*"))) for p in ESCRIBE[clase]):
            return None
        return f"{clase} no escribe en {relativa}"
    if herramienta in ("Read", "Grep", "Glob"):
        ruta = os.path.realpath(RAIZ / (entrada.get("file_path") or entrada.get("path") or "."))
        if re.search(r"(^|/)\.env|secrets|\.ssh(/|$)|credentials", ruta + "/" + str(entrada.get("glob") or entrada.get("pattern") if herramienta == "Glob" else "")):
            return "las claves no se leen"
        if not Path(ruta).is_relative_to(RAIZ):
            return "fuera del repositorio"
        return None
    if herramienta == "Bash":
        orden = entrada.get("command") or ""
        if _ENCADENA.search(orden):
            return "un comando por vez, sin encadenar ni redirigir"
        try:
            partes = shlex.split(orden)
        except ValueError:
            return "comando mal escrito"
        while partes and re.fullmatch(r"PYTHONPATH=\.", partes[0]):
            partes.pop(0)
        if len(partes) >= 3 and re.fullmatch(r"(\.venv/bin/)?python3?", partes[0]) and partes[1] == "-m":
            if partes[2] == "rumbo_scraper.agentes" and len(partes) > 3 and partes[3] in ORDENES[clase]:
                return None
            if partes[2] == "unittest" and clase in ("especialista", "mejora"):
                return None
        return f"{clase} no corre ese comando"
    return None


def main() -> int:
    try:
        llamada = json.load(sys.stdin)
        motivo = por_que_no(sys.argv[1], llamada.get("tool_name", ""), llamada.get("tool_input") or {})
    except Exception as error:  # a lock that breaks stays shut
        motivo = f"la guardia no entendió la llamada: {type(error).__name__}"
    if motivo:
        print(f"No permitido: {motivo}.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
