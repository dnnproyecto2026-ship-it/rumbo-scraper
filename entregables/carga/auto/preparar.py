"""preparar.py ACCION ...: the pieces of the nightly cycle that decide things.

  cambios_export EXPORT.json   siglas whose entry in the new-base export changed since the last cycle (to verify)
  fusionar EXPORT.json          adds, to each university's entry in data/catalogo_depurado.json, the subjects of
                                the careers that have none there (never replaces); backs the catalogue up
  cambios_catalogo              siglas whose catalogue entry changed since they were last loaded (to load)
  marcar_export EXPORT.json     remembers the export's entries as seen
  marcar_catalogo SIGLA...      remembers these siglas' catalogue entries as loaded
"""
import hashlib, json, os, shutil, sys, time
RAIZ = os.path.expanduser("~/rumbo-scraper")
CAT = RAIZ + "/data/catalogo_depurado.json"
ESTADO = os.path.expanduser("~/rumbo_trabajo/auto/estado.json")

def cargar(ruta): return json.load(open(ruta))
def sigla(u): return u["datos"]["universidades"][0]["nombre_corto"]
def huella(u): return hashlib.sha1(json.dumps(u["datos"], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
# What is loaded to production ("catalogo") lives in its own file, written only by the machine that loads (the server, once
# verification and loading are split); the other state (export, verificado) belongs to the machine that prepares.
CARGA = os.path.expanduser("~/rumbo_trabajo/auto/estado_carga.json")
def estado():
    e = json.load(open(ESTADO)) if os.path.exists(ESTADO) else {"export": {}, "catalogo": {}}
    if os.path.exists(CARGA): e["catalogo"] = json.load(open(CARGA))
    return e
def guardar(e):
    json.dump(e, open(ESTADO + ".tmp", "w")); os.replace(ESTADO + ".tmp", ESTADO)
def guardar_carga(e):
    json.dump(e["catalogo"], open(CARGA + ".tmp", "w")); os.replace(CARGA + ".tmp", CARGA)

accion = sys.argv[1]
if accion == "cambios_export":
    e = estado()["export"]
    for u in cargar(sys.argv[2])["universidades"]:
        if e.get(sigla(u)) != huella(u): print(sigla(u))
elif accion == "marcar_export":
    e = estado(); e["export"] = {sigla(u): huella(u) for u in cargar(sys.argv[2])["universidades"]}; guardar(e)
elif accion == "lotes_catalogo":
    # The batches to load: universities by 8 (their plans are big), tertiary institutes by 24 (three or four careers each:
    # a batch costs the same fixed statements whatever its size, and the dry run before each stays). One batch per line.
    c = estado()["catalogo"]; unis, insts = [], []
    for u in cargar(CAT)["universidades"]:
        if c.get(sigla(u)) != huella(u):
            (insts if u["datos"]["universidades"][0].get("tipo_institucion") == "instituto_terciario" else unis).append(sigla(u))
    for lista, n in ((unis, 8), (insts, 24)):
        for i in range(0, len(lista), n): print(",".join(lista[i:i + n]))
elif accion == "por_verificar":
    e = estado(); c, v = e["catalogo"], e.get("verificado", {})
    for u in cargar(CAT)["universidades"]:
        if c.get(sigla(u)) != huella(u) and v.get(sigla(u)) != huella(u): print(sigla(u))
elif accion == "marcar_verificado":
    e = estado(); h = {sigla(u): huella(u) for u in cargar(CAT)["universidades"]}; e.setdefault("verificado", {})
    for s in sys.argv[2:]: e["verificado"][s] = h[s]
    guardar(e)
elif accion == "olvidar_carga":
    e = estado()
    for s in sys.argv[2:]: e["catalogo"].pop(s, None)
    guardar_carga(e)
elif accion == "marcar_sin_materias":
    # An institution with no subjects has nothing to verify: a base just filled does not verify 1,700 of them.
    e = estado()
    for u in cargar(sys.argv[2])["universidades"]:
        if not u["datos"]["materias"]: e["export"][sigla(u)] = huella(u)
    guardar(e)
elif accion == "fusionar":
    # A career of the new base goes under its catalogue name (par_de_carrera), in the catalogue and in the verifications
    # too: the importer finds a subject's verification by that name. One with no pair is listed, never dropped in silence.
    sys.path.insert(0, RAIZ)
    from rumbo_scraper.database.par_de_carrera import par_en_catalogo
    seco = len(sys.argv) > 3 and sys.argv[3] == "--seco"
    nueva = {sigla(u): u["datos"] for u in cargar(sys.argv[2])["universidades"]}
    cat = cargar(CAT); total = 0; rellenos = 0; sin_par = []; renombres = {}
    if not seco:
        shutil.copy(CAT, os.path.expanduser(f"~/rumbo_trabajo/auto/catalogo_antes_{time.strftime('%Y%m%d')}.json"))
    for u in cat["universidades"]:
        d, n = u["datos"], nueva.get(sigla(u))
        if not n: continue
        tenidas = {m["carrera_o_programa"] for m in d["materias"]}
        nombres = [c["nombre_carrera"] for c in d["carreras"]] + [p["nombre_programa"] for p in d["posgrados"]]
        por_programa = {}
        for m in n["materias"]: por_programa.setdefault(m["carrera_o_programa"], []).append(m)
        suma = []
        for programa, filas in por_programa.items():
            par = par_en_catalogo(programa, nombres)
            if not par:
                sin_par.append(f"{sigla(u)}: {programa}"); continue
            if par in tenidas: continue
            if par != programa: renombres.setdefault(d["universidades"][0]["nombre_oficial"], {})[programa] = par
            if par != programa and not seco:
                # (The verifier finds a plan's source by the career's name.)
                ruta = f"{RAIZ}/data/{sigla(u).lower()}_planes.json"
                if os.path.exists(ruta):
                    fuentes = cargar(ruta); planes = fuentes.get("planes") or []
                    planes += [{**f, "nombre": par} for f in planes if f.get("nombre") == programa and not any(g.get("nombre") == par for g in planes)]
                    fuentes["planes"] = planes; json.dump(fuentes, open(ruta, "w"), ensure_ascii=False, indent=1)
            suma += [{**m, "carrera_o_programa": par} for m in filas]
        if suma: d["materias"].extend(suma); total += len(suma); print(f"{sigla(u)}: +{len(suma)} materias")
        # What a reader completed of a career or a postgraduate (its degree, its duration): only what is empty.
        # (Only of postgraduates: the careers of the base were filled from production, so theirs would change nothing there,
        # and would mark hundreds of institutes as changed.)
        for lista, nombre, campos in (("posgrados", "nombre_programa", ("titulo_otorgado", "duracion_meses", "modalidad")),):
            propios = {x[nombre]: x for x in d[lista]}
            for x in n.get(lista) or []:
                par = par_en_catalogo(x[nombre], list(propios))
                if not par: continue
                for campo in campos:
                    if x.get(campo) and not propios[par].get(campo):
                        propios[par][campo] = x[campo]; rellenos += 1
    print("total", total, "| datos completados", rellenos, "| renombradas", sum(len(v) for v in renombres.values()), "| sin par", len(sin_par))
    for x in sin_par: print("  sin par:", x)
    if seco:
        for uni, r in renombres.items():
            for a, b in r.items(): print(f"  {uni[:30]}: {a} -> {b}")
    else:
        open(os.path.expanduser("~/rumbo_trabajo/auto/sin_par.txt"), "w").write("\n".join(sin_par) + "\n")
        json.dump(cat, open(CAT + ".nuevo", "w"), ensure_ascii=False); cargar(CAT + ".nuevo"); os.replace(CAT + ".nuevo", CAT)
        VER = RAIZ + "/data/verificaciones.json"
        ver = cargar(VER)
        for uni, r in renombres.items():
            for m in (ver.get("universidades", {}).get(uni) or {}).get("materias") or []:
                if m.get("carrera") in r: m["carrera"] = r[m["carrera"]]
        json.dump(ver, open(VER + ".nuevo", "w"), ensure_ascii=False); cargar(VER + ".nuevo"); os.replace(VER + ".nuevo", VER)
elif accion == "cambios_catalogo":
    c = estado()["catalogo"]
    # The universities first: they are this month's goal, and a cycle loads a limited number of batches.
    orden = sorted(cargar(CAT)["universidades"], key=lambda u: u["datos"]["universidades"][0].get("tipo_institucion") == "instituto_terciario")
    for u in orden:
        if c.get(sigla(u)) != huella(u): print(sigla(u))
elif accion == "marcar_catalogo":
    e = estado(); h = {sigla(u): huella(u) for u in cargar(CAT)["universidades"]}
    for s in sys.argv[2:]: e["catalogo"][s] = h[s]
    guardar_carga(e)
elif accion == "baseline_catalogo":
    e = estado(); e["catalogo"] = {sigla(u): huella(u) for u in cargar(CAT)["universidades"]}; guardar_carga(e)
