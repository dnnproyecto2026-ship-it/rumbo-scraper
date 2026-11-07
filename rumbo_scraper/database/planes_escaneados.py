"""The plans a career links only as a scanned document, read by OCR.

`planes_documentos` finds each career's plan document and checks it is the
career's whole plan, but a scanned document has no text and gives nothing.
This runs the same search with two differences, and only for such
documents: the document's text is tesseract's (`parsers.ocr.texto`), and the
plan is only the subjects it names that some university already publishes
(`parsers.ocr.plan_escaneado`), written as those are. Everything else (one
career per document, the document names the career, the whole plan) is
`planes_documentos`'s.

The preview keeps its own file (``data/planes_escaneados.json``): another
tool writes ``data/planes_documentos.json``.

    python -m rumbo_scraper.database.planes_escaneados UNRN UADER
    python -m rumbo_scraper.database.planes_escaneados --apply
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from rumbo_scraper.database import planes_documentos as pd
from rumbo_scraper.parsers import ocr

HALLADOS = Path("data/planes_escaneados.json")


def hallados_de(universidades: list[str], nativos: bool = False) -> Path:
    """The preview file of a run: the shared one with no university named, else one of its own, so runs of different
    universities at the same time do not write over each other."""
    nombre = "planes_nativos" if nativos else "planes_escaneados"
    return Path(f"data/{nombre}_{'_'.join(sorted(universidades))}.json") if universidades else Path(f"data/{nombre}.json")


def _texto_nativo(archivo: Path) -> str:
    """A PDF's own text as it is laid out (``pdftotext -layout``), page after page."""
    import subprocess

    try:
        return subprocess.run(["pdftotext", "-layout", "-l", "60", str(archivo), "-"], capture_output=True, text=True,
                              timeout=120).stdout
    except Exception:
        return ""
VOCABULARIO = Path("data/vocabulario_materias.txt")
SIN_TEXTO = 100   # characters a document's first pages have when it is only images


def _vocabulario(client: Any) -> dict[str, str]:
    from rumbo_scraper.database.supabase import select_all

    nombres = {m["nombre_materia"] for m in select_all(client.table("materias").select("nombre_materia"))
               if m["nombre_materia"]}
    # The subjects production publishes (a read-only list, `data/vocabulario_materias.txt`) are known too: a
    # scraper base rebuilt from scratch has few.
    if VOCABULARIO.exists():
        nombres |= {linea.strip() for linea in VOCABULARIO.read_text(encoding="utf-8").splitlines() if linea.strip()}
    return ocr.vocabulario(nombres)


def leer(client: Any, solo: set[str], nativos: bool = False) -> dict[str, dict[str, Any]]:
    conocidas = _vocabulario(client)
    escaneados: set[str] = set()
    texto_propio, leer_propio = pd._texto, pd._leer_documento

    def texto(archivo: Path) -> str:
        propio = texto_propio(archivo)
        return propio if len(propio.strip()) >= SIN_TEXTO else ocr.texto_del_plan(archivo)[:20000]

    def leer_documento(archivo: Path, documento: str, carrera: str = "") -> list[tuple[str, int | None]]:
        if len(texto_propio(archivo).strip()) >= SIN_TEXTO:
            if not nativos or leer_propio(archivo, documento, carrera):
                return []   # (what the sites' own readers take, ``planes_documentos`` loads)
            leido = ocr.plan_de_filas(_texto_nativo(archivo))
            if leido:
                escaneados.add(documento)
            return leido
        if nativos:
            return []
        escaneados.add(documento)
        return ocr.plan_escaneado(ocr.texto_del_plan(archivo), conocidas)

    pd._texto, pd._leer_documento = texto, leer_documento
    try:
        planes = pd.leer(client, solo)
    finally:
        pd._texto, pd._leer_documento = texto_propio, leer_propio
    return {cid: plan for cid, plan in planes.items() if plan.get("documento") in escaneados}


def main() -> None:
    parser = argparse.ArgumentParser(description="Cargar los planes publicados como documento escaneado")
    parser.add_argument("--apply", action="store_true", help=f"Escribir lo que dejó la vista previa en {HALLADOS}")
    parser.add_argument("universidades", nargs="*", help="Nombres cortos; todas si se omite")
    parser.add_argument("--nativos", action="store_true",
                        help="los PDF con texto que ningún lector del sitio lee, por vocabulario (no los escaneados)")
    args = parser.parse_args()

    from rumbo_scraper.database.supabase import get_supabase_client
    client = get_supabase_client()
    if args.apply:
        planes = json.loads(hallados_de(args.universidades, args.nativos).read_text())
    else:
        planes = leer(client, set(args.universidades), args.nativos)
        hallados_de(args.universidades, args.nativos).write_text(json.dumps(planes, ensure_ascii=False, indent=1) + "\n")

    filas = []
    for plan in planes.values():
        carrera = plan["carrera"]
        print(f"{plan['universidad']:8} {carrera['nombre_carrera'][:48]:48} {len(plan['materias']):3} "
              f"{dict(Counter(anio for _, anio in plan['materias']))}", flush=True)
        vistas: set[str] = set()
        for materia, anio in plan["materias"]:
            if materia.lower() not in vistas:
                vistas.add(materia.lower())
                filas.append({"universidad_id": carrera["universidad_id"], "carrera_id": carrera["id"],
                              "nombre_materia": materia, "anio_cursada": anio})
    if args.apply and filas:
        for inicio in range(0, len(filas), 500):
            client.table("materias").insert(filas[inicio:inicio + 500]).execute()
        pd.guardar_las_fuentes(planes.values())
    print(f"Planes: {len(planes)}; materias {'cargadas' if args.apply else 'a cargar'}: {len(filas)}", flush=True)


if __name__ == "__main__":
    main()
