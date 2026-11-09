"""Every course provider's reader at the same time.

    python -m rumbo_scraper.database.cursos_en_paralelo [proveedor ...]

Each provider is a site of its own, so their readers run together, each in its own process (one that fails or takes
too long is said so and the others go on); within a site the pages are still read one at a time. A new provider is a
reader in ``rumbo_scraper/spiders/cursos_<proveedor>.py`` with a ``main``, added to ``LECTORES``.
"""

from __future__ import annotations

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from rumbo_scraper.avisos import avisar

LECTORES = {"coderhouse": "rumbo_scraper.spiders.cursos_coderhouse", "digitalhouse": "rumbo_scraper.spiders.cursos_digitalhouse",
            "henry": "rumbo_scraper.spiders.cursos_henry", "educacionit": "rumbo_scraper.spiders.cursos_educacionit"}
LIMITE = 1800


def correr(proveedor: str) -> tuple[str, str]:
    try:
        hecho = subprocess.run([sys.executable, "-m", LECTORES[proveedor]], capture_output=True, text=True, timeout=LIMITE)
    except subprocess.TimeoutExpired:
        avisar("cursos", proveedor, "no terminó a tiempo: se salteó y sigue mañana")
        return proveedor, "tiempo agotado"
    lineas = (hecho.stdout or hecho.stderr).strip().splitlines()
    if hecho.returncode != 0:
        avisar("cursos", proveedor, "falló: " + (lineas[-1] if lineas else "sin salida")[:160])
        return proveedor, "falló: " + (lineas[-1] if lineas else "")
    return proveedor, lineas[-1] if lineas else "sin salida"


def main() -> None:
    elegidos = [p for p in sys.argv[1:] if p in LECTORES] or list(LECTORES)
    with ThreadPoolExecutor(max_workers=len(elegidos)) as pool:
        for proveedor, dicho in pool.map(correr, elegidos):
            print(f"{proveedor:13} {dicho}", flush=True)


if __name__ == "__main__":
    main()
