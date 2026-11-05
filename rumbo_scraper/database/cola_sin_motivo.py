"""The degree and pre-degree careers of the scraper base that have no subjects and no reason on file.

    python -m rumbo_scraper.database.cola_sin_motivo [SIGLA ...]

Reads the scraper base (read-only) and, for each grado or pregrado career with no
subjects, looks for it in ``relevamiento/planes_sin_cargar.json`` by university and
name. What is left is the work queue: no plan and no reason. The career ids in that
file predate the base rebuilt on 1/11, so the match is by name. A name written
differently in the file ("Psicología" for "Licenciatura en Psicología") shows up as
missing: check those by hand before working on them.

``entregables/avance/sondeo_universidades.csv`` is not used: it goes stale as plans are
loaded, and the cycles kept re-reading rows that were already done.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

REGISTRO = Path(__file__).resolve().parents[2] / "relevamiento" / "planes_sin_cargar.json"
NIVELES = ("grado", "pregrado")


def normalizar(nombre: str | None) -> str:
    """Lower case, no accents, no punctuation: the key a name is matched by."""
    sin_tildes = unicodedata.normalize("NFKD", nombre or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", sin_tildes.lower())).strip()


def sin_plan_ni_motivo(
    carreras: list[dict[str, Any]],
    materias: list[dict[str, Any]],
    universidades: dict[str, str],
    registro: list[dict[str, Any]],
) -> list[tuple[str, str]]:
    """(university, career name) for each grado or pregrado career with no subjects and no reason on file."""
    con_materias = {m["carrera_id"] for m in materias if m.get("carrera_id")}
    con_motivo = {(r.get("universidad"), normalizar(r.get("carrera"))) for r in registro}
    faltan = []
    for carrera in carreras:
        if carrera.get("nivel") not in NIVELES or carrera["id"] in con_materias:
            continue
        universidad = universidades.get(carrera.get("universidad_id"), "?")
        nombre = carrera.get("nombre_carrera") or ""
        if (universidad, normalizar(nombre)) not in con_motivo:
            faltan.append((universidad, nombre))
    return sorted(faltan)


def main() -> None:
    from rumbo_scraper.database.supabase import get_supabase_client, select_all

    cliente = get_supabase_client()
    universidades = {u["id"]: u["nombre_corto"] for u in select_all(cliente.table("universidades").select("id,nombre_corto"))}
    carreras = select_all(cliente.table("carreras").select("id,nivel,nombre_carrera,universidad_id"))
    materias = select_all(cliente.table("materias").select("carrera_id"))
    registro = json.loads(REGISTRO.read_text(encoding="utf-8"))
    pedidas = {a for a in sys.argv[1:] if not a.startswith("--")}
    faltan = sin_plan_ni_motivo(carreras, materias, universidades, registro)
    por_universidad: dict[str, int] = {}
    for universidad, nombre in faltan:
        if pedidas and universidad not in pedidas:
            continue
        por_universidad[universidad] = por_universidad.get(universidad, 0) + 1
        print(f"{universidad}\t{nombre}")
    print(f"--- {sum(por_universidad.values())} carreras sin plan ni motivo: " + ", ".join(
        f"{u} {n}" for u, n in sorted(por_universidad.items(), key=lambda x: -x[1])))


if __name__ == "__main__":
    main()
