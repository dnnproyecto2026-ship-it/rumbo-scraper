"""The server's data/*_planes.json replace the Mac's when they are newer, and a source only the Mac had was lost with them
(the load's quality check then refused the batch). ``guardar`` keeps the Mac's sources before the copy; ``unir`` puts back,
after it, those the copied file no longer has. The server's wins for a career both have."""
import json, sys
from pathlib import Path

datos = Path.home() / "rumbo-scraper" / "data"
copia = Path.home() / "rumbo_trabajo" / "auto" / "fuentes_antes.json"


def leer(archivo):
    try:
        return json.loads(archivo.read_text())
    except (OSError, ValueError):
        return None


if sys.argv[1] == "guardar":
    previas = {a.name: d["planes"] for a in datos.glob("*_planes.json") if isinstance(d := leer(a), dict) and d.get("planes")}
    copia.write_text(json.dumps(previas, ensure_ascii=False))
else:
    repuestas = 0
    for nombre, planes in (leer(copia) or {}).items():
        archivo = datos / nombre
        actual = leer(archivo)
        if not isinstance(actual, dict):
            continue
        hay = {p.get("nombre") for p in actual.get("planes") or []}
        faltan = [p for p in planes if p.get("nombre") not in hay]
        if faltan:
            actual["planes"] = (actual.get("planes") or []) + faltan
            archivo.write_text(json.dumps(actual, ensure_ascii=False, indent=1) + "\n")
            repuestas += len(faltan)
    print("fuentes de planes que solo tenía la Mac, conservadas:", repuestas)
