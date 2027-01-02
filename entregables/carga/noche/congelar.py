"""congelar.py SIGLA PLANES.tsv SALIDA.json: the catalogue with the careers the load control stopped keeping the plan they
have in production (PLANES.tsv: carrera, modalidad, especificacion, materia, anio). The rest of the university loads; those
careers wait, listed, until their new plan is looked at."""
import json, os, sys, unicodedata
sys.path.insert(0, os.path.expanduser("~/rumbo_prod/database/scripts"))
import pathlib, importar_scraper as i
sigla, planes, salida = sys.argv[1:4]
if os.environ.get("CAT"): i.DEPURADO = pathlib.Path(os.environ["CAT"])
llano = lambda s: unicodedata.normalize("NFKD", (s or "").lower()).encode("ascii", "ignore").decode().strip()
prod, nombres = {}, {}
for l in open(planes, encoding="utf-8"):
    c, mod, esp, materia, anio = (l.rstrip("\n").split("\t") + [""] * 5)[:5]
    prod.setdefault((llano(c), mod or None, esp or None), {})[materia] = int(anio) if anio else None
    nombres[llano(c)] = c
uni = next(u for u in i.leer() if u["nombre_corto"] == sigla)
_, alias = i.indices([uni])
titulos = {(c.get("denominacion_canonica") or c.get("nombre_carrera") or "").strip(): c.get("titulo_otorgado") for c in uni["carreras"]}
# each name the catalogue gives a career -> the production plan of the offer it goes to
reemplazo = {}
for (slug, variante), d in alias.items():
    carrera = llano(i.carreras_canonicas.partir(d["nombre"], titulos.get(d["crudo"])))
    for (c, mod, esp), materias in prod.items():
        if c == carrera and esp == d["especificacion"] and (d["modalidad"] is None or d["modalidad"] == mod):
            reemplazo[variante] = (c, materias)
if not reemplazo: sys.exit("ninguna carrera del catálogo lleva a las ofertas frenadas")
cat = json.load(open(i.DEPURADO))
for e in cat["universidades"]:
    d = e["datos"]
    if d["universidades"][0].get("nombre_corto") != sigla: continue
    viejas = d["materias"]; tocadas = {}
    d["materias"] = [m for m in viejas if (m.get("carrera_o_programa") or "").strip().lower() not in reemplazo]
    for m in viejas:
        v = (m.get("carrera_o_programa") or "").strip().lower()
        if v in reemplazo and v not in tocadas:
            tocadas[v] = nombres[reemplazo[v][0]]
            d["materias"] += [dict(m, nombre_materia=n, anio_cursada=a, descripcion_breve=None) for n, a in reemplazo[v][1].items()]
    print("congeladas:", "; ".join(sorted(set(tocadas.values()))) or "ninguna")
json.dump(cat, open(salida, "w"), ensure_ascii=False)
