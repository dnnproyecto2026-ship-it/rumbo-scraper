"""Las 34 carreras frenadas por nivel: crea su oferta con el nombre de su nivel. Sólo agrega (on conflict do nothing)."""
import csv, sys
sys.path.insert(0, "/Users/agustinrodriguez/Desktop/Rumbo/database/scripts")
import importar_paises as i
from importar_planes_paises import psql
sql = i.sql
R = [r for r in csv.DictReader(open("/Users/agustinrodriguez/rumbo-scraper/entregables/carreras_frenadas_por_nivel.csv", encoding="utf-8-sig")) if r["Grupo"][0] in "123"]
assert len(R) == 34, len(R)
ISO = {"Bolivia": "BO", "Chile": "CL", "Perú": "PE", "Uruguay": "UY"}
esc = i.Escritura([n for (n,) in psql("select nombre from carreras union all select nombre_oficial from universidades union all select nombre from localidades union all select nombre from provincias")])
unis = {(p, n): s for n, s, p in psql("select nombre_oficial, slug, pais from universidades where pais <> 'AR'")}
carr = {n: nv for n, nv in psql("select nombre, nivel from carreras")}
slugs = {s for (s,) in psql("select slug from carreras")}
leidas = {p: i.leer(p) for p in set(ISO.values())}
of, nuevas = {}, {}
for r in R:
    p = ISO[r["País"]]; nivel = r["Nivel que corresponde"]; nombre = r["Nombre propuesto"]
    ps = [x for x in leidas[p] if x["universidad"] == r["Universidad"] and x["nivel"] == nivel and i.clave(esc.nombre(x["programa"])) == i.clave(r["Carrera en la app"])]
    u = unis.get((p, esc.nombre(r["Universidad"]))) or unis.get((p, esc.nombre(r["Universidad"]) + f" ({r['País']})"))
    if not ps or not u: print("--SIN", r["Universidad"], r["Carrera en la app"], len(ps), u, file=sys.stderr); continue
    if nombre in carr: assert carr[nombre] == nivel, nombre
    elif nombre not in nuevas:
        s = i.slug(nombre); assert s not in slugs, s
        nuevas[nombre] = (s, nivel, ps[0]["duracion"])
    for x in ps:
        for prov, loc in x["sedes"] or [i.sede_principal(p, x["universidad"]) or ("", "")]:
            sede = f"Sede {esc.nombre(loc)}" if loc else "Sede central"
            for m in x["modalidades"]:
                of.setdefault((u, nombre, sede, m), (esc.nombre(x["titulo"])[:300] if x["titulo"] else None, x["duracion"], i.FUENTE[p]))
w = ["begin;"]
if nuevas: w.append("insert into carreras (slug,nombre,nivel,duracion_anios_tipica,duracion_tipica_estimada) values\n" + ",\n".join(f"({sql(s)},{sql(n)},{sql(nv)},{sql(d)},true)" for n, (s, nv, d) in nuevas.items()) + "\non conflict (nombre) do nothing;")
w.append("create temp table t_of (uni text, carrera text, sede text, modalidad text, titulo text, duracion numeric, fuente text) on commit drop;")
w.append("insert into t_of values\n" + ",\n".join("(" + ",".join(map(sql, (*k, *v))) + ")" for k, v in of.items()) + ";")
w.append("""select 'sin sede en la app: ' || t.uni || ' / ' || t.sede from t_of t where not exists (select 1 from sedes s join universidades u on u.id=s.universidad_id where u.slug=t.uni and s.nombre=t.sede);
with n as (insert into ofertas (carrera_id,universidad_id,sede_id,modalidad,titulo_otorgado,duracion_anios,estado_publicacion,verificacion,verificacion_fuente,verificada_el)
select c.id,u.id,s.id,t.modalidad,t.titulo,t.duracion,'publicada','verificado',t.fuente,current_date from t_of t join universidades u on u.slug=t.uni join sedes s on s.universidad_id=u.id and s.nombre=t.sede join carreras c on c.nombre=t.carrera
on conflict (carrera_id,sede_id,modalidad,especificacion) do nothing returning universidad_id,carrera_id)
select 'ofertas nuevas: '||count(*)||'; carreras de universidad: '||count(distinct (universidad_id,carrera_id)) from n;
select 'ya estaban: '||count(*) from t_of t join universidades u on u.slug=t.uni join carreras c on c.nombre=t.carrera join ofertas o on o.universidad_id=u.id and o.carrera_id=c.id and o.creada_en < now();
""")
w.append("commit;" if "--real" in sys.argv else "rollback;")
print("\n".join(w)); print(f"-- carreras nuevas {len(nuevas)}: {sorted(nuevas)}; ofertas {len(of)}", file=sys.stderr)
