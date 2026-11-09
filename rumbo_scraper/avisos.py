"""Warnings of what did not finish: a university, a provider or a whole line of work that took too long or failed, so
it is skipped, the rest goes on, and someone looks at it. One line per warning in ``maquina_fija/avisos.log``:
date, line of work, what, why.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

AVISOS = Path("maquina_fija/avisos.log")


def avisar(linea: str, que: str, por_que: str) -> None:
    AVISOS.parent.mkdir(parents=True, exist_ok=True)
    with AVISOS.open("a", encoding="utf-8") as archivo:
        archivo.write(f"{datetime.now():%Y-%m-%d %H:%M}\t{linea}\t{que}\t{por_que}\n")
