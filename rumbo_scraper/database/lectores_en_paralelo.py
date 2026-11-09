"""The readers of plan documents and pages, several universities at once, with code only.

    python -m rumbo_scraper.database.lectores_en_paralelo [--paralelo 6] [--apply] [--escaneados | --nativos] [SIGLA ...]

Each university is a process of its own (``planes_documentos`` with the preview file of that university), so
the sites are read at the same time and one slow or blocked site does not hold the others. The politeness delay
between requests is still kept per site. Without siglas, every university of the scraper's base is read. Without
``--apply`` it only previews. Verifying what was written (``verificar_catalogo``) is not done here: it writes the
one shared file of verifications, so the nightly cycle does it, one university after the other.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor


def _planes_de(salida: str) -> int:
    m = re.search(r"Planes: (\d+)", salida)
    return int(m.group(1)) if m else 0


MODULOS = {False: "rumbo_scraper.database.planes_documentos", True: "rumbo_scraper.database.planes_escaneados"}


def con_escaneados() -> list[str]:
    """The universities the survey found a scanned plan in (``pdf_escaneado``): the ones to read by OCR."""
    import csv
    from pathlib import Path

    sondeo = Path("entregables/avance/sondeo_universidades.csv")
    if not sondeo.exists():
        return []
    with sondeo.open(encoding="utf-8-sig") as archivo:
        return sorted({f["universidad"] for f in csv.DictReader(archivo, delimiter=";") if f["motivo"] == "pdf_escaneado"})


def con_pdf_con_texto() -> list[str]:
    """The universities the survey found a plan PDF with text in (``pdf_con_texto``) that no reader took."""
    import csv
    from pathlib import Path

    sondeo = Path("entregables/avance/sondeo_universidades.csv")
    if not sondeo.exists():
        return []
    with sondeo.open(encoding="utf-8-sig") as archivo:
        return sorted({f["universidad"] for f in csv.DictReader(archivo, delimiter=";") if f["motivo"] == "pdf_con_texto"})


def leer_una(sigla: str, aplicar: bool, escaneados: bool = False, nativos: bool = False) -> tuple[str, int, str]:
    """(university, plans found, what to say about it). A university that fails or takes too long is said so and
    the others go on."""
    from rumbo_scraper.avisos import avisar

    linea = "OCR" if escaneados else "texto de PDF" if nativos else "lectores"
    try:
        return _leer_una(sigla, aplicar, escaneados, nativos)
    except subprocess.TimeoutExpired:
        avisar(linea, sigla, "no terminó a tiempo: se salteó y sigue en la próxima vuelta")
        return sigla, 0, "tiempo agotado (sigue en la próxima vuelta)"
    except Exception as error:
        avisar(linea, sigla, f"falló: {type(error).__name__}")
        return sigla, 0, f"falló: {type(error).__name__}"


def _leer_una(sigla: str, aplicar: bool, escaneados: bool, nativos: bool = False) -> tuple[str, int, str]:
    base = [sys.executable, "-m", MODULOS[escaneados or nativos]]
    extra = ["--nativos"] if nativos else []
    limite = 2 * 3600 if escaneados or nativos else 1800
    vista = subprocess.run(base + extra + [sigla], capture_output=True, text=True, timeout=limite)
    n = _planes_de(vista.stdout)
    if not n:
        return sigla, 0, "sin planes nuevos" if vista.returncode == 0 else "falló: " + vista.stderr.strip().splitlines()[-1][:120]
    if aplicar:
        puesta = subprocess.run(base + extra + [sigla, "--apply"], capture_output=True, text=True, timeout=limite)
        return sigla, n, ("cargados " if puesta.returncode == 0 else "FALLÓ al cargar ") + str(n)
    return sigla, n, f"{n} planes a cargar (vista previa)"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("siglas", nargs="*")
    parser.add_argument("--paralelo", type=int, default=6)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--escaneados", action="store_true", help="los planes escaneados, leídos por OCR")
    parser.add_argument("--nativos", action="store_true", help="los PDF con texto, por vocabulario")
    args = parser.parse_args()
    siglas = args.siglas or (con_escaneados() if args.escaneados else con_pdf_con_texto() if args.nativos else [])
    if not siglas and not (args.escaneados or args.nativos):
        from rumbo_scraper.database.supabase import get_supabase_client, select_all

        # (The tertiary institutes follow their province's designs: their line is ``planes_disenos``.)
        siglas = sorted(u["nombre_corto"] for u in select_all(get_supabase_client().table("universidades").select("nombre_corto,tipo_institucion"))
                        if u.get("nombre_corto") and u.get("tipo_institucion") != "instituto_terciario")
    total = 0
    with ThreadPoolExecutor(max_workers=args.paralelo) as pool:
        for sigla, n, dicho in pool.map(lambda s: leer_una(s, args.apply, args.escaneados, args.nativos), siglas):
            total += n
            print(f"{sigla:10} {dicho}", flush=True)
    print(f"{total} planes en {len(siglas)} universidades")


if __name__ == "__main__":
    main()
