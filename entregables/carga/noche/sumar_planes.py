"""sumar_planes.py SIGLA: puts a university's plans of the NEW scraper base into the catalogue the night queue loads.
Adds, to the SIGLA entry of data/catalogo_depurado.json, the subjects of the careers that have none there yet
(never replaces what the catalogue already has). Needs an export of the new base at argv[2]. Backs the catalogue up first."""
import json, os, shutil, sys
sigla, export = sys.argv[1], sys.argv[2]
CAT = __import__("os").path.expanduser("~/rumbo-scraper/data/catalogo_depurado.json")
def de(d, s):
    for u in d["universidades"]:
        if u["datos"]["universidades"][0]["nombre_corto"] == s:
            return u["datos"]
nueva = de(json.load(open(export)), sigla)
cat = json.load(open(CAT)); viejo = de(cat, sigla)
if nueva is None or viejo is None:
    raise SystemExit(f"{sigla}: falta en el export o en el catálogo")
shutil.copy(CAT, os.path.expanduser(f"~/rumbo_trabajo/noche/catalogo_antes_{sigla}.json"))
tenidas = {m["carrera_o_programa"] for m in viejo["materias"]}
nombres = {c["nombre_carrera"] for c in viejo["carreras"]} | {p["nombre_programa"] for p in viejo["posgrados"]}
suma = [m for m in nueva["materias"] if m["carrera_o_programa"] not in tenidas and m["carrera_o_programa"] in nombres]
sin_par = {m["carrera_o_programa"] for m in nueva["materias"]} - nombres
viejo["materias"].extend(suma)
json.dump(cat, open(CAT + ".nuevo", "w"), ensure_ascii=False); json.load(open(CAT + ".nuevo")); os.replace(CAT + ".nuevo", CAT)
print(f"{sigla}: +{len(suma)} materias de {len({m['carrera_o_programa'] for m in suma})} carreras; sin par en el catálogo: {sorted(sin_par)[:5]} ({len(sin_par)})")
