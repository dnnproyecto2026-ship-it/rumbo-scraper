"""control_entrada.py CATALOGO [CATALOGO_ANTERIOR]: revisa las carreras y ofertas del catálogo del
scraper con las reglas del plan de calidad. Solo lee y avisa; no saca nada. Si se pasa el catálogo
anterior, marca cuáles son nuevas. Escribe entrada_<fecha>.tsv junto a este script y un resumen."""
import json, re, sys, os, collections, datetime
REGLAS = [
    ("nombre_con_agregado", lambda c, o: re.search(r"\((\d+\s*a[ñn]os|sede [^)]*|modalidad (a distancia|presencial|virtual)[^)]*|a distancia|presencial|virtual|online)\)", c["nombre_carrera"], re.I)),
    ("posible_ciclo", lambda c, o: re.search(r"ciclo de (licenciatura|complementaci)|complementaci[oó]n curricular|para (profesionales|graduados|egresados)|t[ií]tulo de grado|articulaci[oó]n", c["nombre_carrera"], re.I)),
    ("no_es_carrera", lambda c, o: re.search(r"^(curso|taller|seminario|jornada)\b", c["nombre_carrera"], re.I)),
    ("duracion_rara", lambda c, o: (d := c.get("duracion_anios")) and (d > 7 or (re.match(r"(licenciatura|ingenier)", c["nombre_carrera"], re.I) and d < 4 and not re.search(r"ciclo", c["nombre_carrera"], re.I)) or (re.match(r"t[eé]cnic", c["nombre_carrera"], re.I) and d > 4) or (re.match(r"medicina$", c["nombre_carrera"], re.I) and d < 6))),
    ("url_portada", lambda c, o: o and re.match(r"^https?://[^/]+/?$", o.get("url_oficial") or "")),
    ("url_guia_siu", lambda c, o: o and "guiadecarreras.siu" in (o.get("url_oficial") or "")),
    ("sin_url", lambda c, o: o is not None and not (o.get("url_oficial") or "").strip()),
]
def filas(path):
    for u in json.load(open(path, encoding="utf-8"))["universidades"]:
        d = u["datos"]; inst = d["universidades"][0]; nom = inst.get("nombre_corto") or inst["nombre_oficial"]
        carreras = {c["nombre_carrera"]: c for c in d.get("carreras", [])}
        ofs = d.get("ofertas", [])
        vistos = collections.Counter((o.get("carrera_nombre"), o.get("sede"), o.get("modalidad"), o.get("url_oficial")) for o in ofs)
        for o in ofs:
            c = carreras.get(o.get("carrera_nombre")) or {"nombre_carrera": o.get("carrera_nombre") or ""}
            k = (o.get("carrera_nombre"), o.get("sede"), o.get("modalidad"), o.get("url_oficial"))
            yield nom, inst.get("tipo_institucion"), c, o, vistos[k] > 1
def clave(nom, o): return (nom, o.get("carrera_nombre"), o.get("sede"), o.get("modalidad"))
cat = sys.argv[1]; ant = set()
if len(sys.argv) > 2 and os.path.exists(sys.argv[2]):
    ant = {clave(n, o) for n, _, _, o, _ in filas(sys.argv[2])}
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"entrada_{datetime.date.today()}.tsv")
cuenta = collections.Counter(); nuevas = collections.Counter(); n_nuevas = 0
with open(out, "w", encoding="utf-8") as f:
    f.write("regla\tnueva\tinstitucion\ttipo\tcarrera\tsede\tmodalidad\turl\n")
    for nom, tipo, c, o, dup in filas(cat):
        es_nueva = bool(ant) and clave(nom, o) not in ant; n_nuevas += es_nueva
        fallas = [r for r, fn in REGLAS if fn(c, o)] + (["duplicada"] if dup else [])
        for r in fallas:
            cuenta[r] += 1; nuevas[r] += es_nueva
            f.write("\t".join(map(str, [r, "sí" if es_nueva else "", nom, tipo, c["nombre_carrera"], o.get("sede") or "", o.get("modalidad") or "", o.get("url_oficial") or ""])) + "\n")
# --- plans, by career: incomplete, too long, another career's, or verified against another career's page ---
VERIF = os.environ.get("VERIF") or os.path.expanduser("~/rumbo-scraper/data/verificaciones.json")
def norm_url(u): return re.sub(r"/(plan-de-estudios?|plan)/?$", "", (u or "").split("#")[0].split("?")[0].rstrip("/").replace("http://", "https://"))
def planes(path, verif):
    for u in json.load(open(path, encoding="utf-8"))["universidades"]:
        d = u["datos"]; inst = d["universidades"][0]; nom = inst.get("nombre_corto") or inst["nombre_oficial"]
        plan = collections.defaultdict(dict)
        for m in d.get("materias", []): plan[m.get("carrera_o_programa")][(m.get("nombre_materia") or "").lower()] = m.get("anio_cursada")
        paginas = collections.defaultdict(set)
        for o in d.get("ofertas", []): paginas[norm_url(o.get("url_oficial"))].add(o.get("carrera_nombre"))
        fuentes = collections.defaultdict(collections.Counter)
        for m in (verif.get(inst["nombre_oficial"]) or {}).get("materias") or []:
            if m.get("estado") == "verificado" and m.get("fuente"): fuentes[m["carrera"]][norm_url(m["fuente"])] += 1
        firmas = collections.defaultdict(list)
        for c in d.get("carreras", []):
            nombre = c["nombre_carrera"]; p = plan.get(nombre) or plan.get(c.get("denominacion_canonica")) or {}
            if len(p) < 8: continue
            dur = c.get("duracion_anios"); anios = [a for a in p.values() if a]
            if dur and anios and max(anios) < int(dur): yield "plan_incompleto", nom, nombre, f"dura {dur:g} años, el plan llega a {max(anios)}.º"
            if dur and anios and max(anios) > -(-dur // 1): yield "plan_mas_largo", nom, nombre, f"dura {dur:g} años, el plan llega a {max(anios)}.º"
            firmas[frozenset(p)].append(nombre)
            if fuentes[nombre]:
                fuente = fuentes[nombre].most_common(1)[0][0]; otras = paginas.get(fuente, set()) - {nombre, c.get("denominacion_canonica")}
                if otras and not paginas.get(fuente, set()) & {nombre, c.get("denominacion_canonica")}:
                    yield "plan_de_otra_carrera", nom, nombre, f"verificado contra la página de {sorted(otras)[0]}: {fuente}"
                otra_version = re.compile(r"bachelor|doble[- ]titulaci|doble[- ]grado|dual[- ]degree")
                if otra_version.search(fuente) and not otra_version.search((nombre or "").lower()):
                    yield "plan_de_otra_carrera", nom, nombre, f"verificado contra la versión bachelor o doble titulación: {fuente}"
        for carreras in firmas.values():
            for nombre in carreras[1:]: yield "plan_repetido", nom, nombre, f"mismo plan que {carreras[0]}"
# Avisos ya revisados a mano (regla, institución, carrera): no se repiten cada día.
REV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "avisos_revisados.tsv")
REVISADOS = {tuple(l.rstrip("\n").split("\t")[:3]) for l in open(REV_PATH, encoding="utf-8") if l.strip() and not l.startswith("#")} if os.path.exists(REV_PATH) else set()
verif = json.load(open(VERIF, encoding="utf-8"))["universidades"] if os.path.exists(VERIF) else {}
antes_planes = {(r, n, c) for r, n, c, _ in planes(sys.argv[2], verif)} if ant else set()
cuenta_p = collections.Counter(); nuevas_p = collections.Counter()
with open(out, "a", encoding="utf-8") as f:
    for r, nom, carrera, detalle in planes(cat, verif):
        if (r, nom, carrera) in REVISADOS: continue
        es_nueva = bool(ant) and (r, nom, carrera) not in antes_planes
        cuenta_p[r] += 1; nuevas_p[r] += es_nueva
        f.write("\t".join([r, "sí" if es_nueva else "", nom, "", carrera, "", "", detalle]) + "\n")
print(f"control de entrada: {n_nuevas} ofertas nuevas" + ("" if ant else " (sin catálogo anterior)"))
for r, n in cuenta.most_common(): print(f"  {r}: {n} (nuevas: {nuevas[r]})")
for r, n in cuenta_p.most_common(): print(f"  {r}: {n} carreras (nuevas: {nuevas_p[r]})")
print("detalle:", out)
