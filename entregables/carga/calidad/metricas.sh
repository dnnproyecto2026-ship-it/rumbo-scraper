#!/bin/bash
# Métricas diarias de calidad de datos (solo lectura). Agrega una fila por grupo a
# historial.tsv y escribe alertas.txt con los números que empeoraron desde la corrida anterior.
D=$(cd "$(dirname "$0")" && pwd); H=$D/historial.tsv
COLS="fecha	grupo	publicadas	sin_duracion	duracion_rara	sin_titulo	sin_url	url_guia_siu	url_portada	sede_sin_mapa	duplicadas	nombre_con_agregado"
[ -s $H ] || echo "$COLS" > $H
FECHA=$(date '+%F %H:%M')
SQL="select '$FECHA', case when u.tipo_institucion in ('universidad','instituto_universitario') then 'univ' else 'otros' end,
 count(*),
 count(*) filter (where o.duracion_anios is null),
 count(*) filter (where c.nivel in ('grado','pregrado') and ((c.nombre ~* '^(licenciatura|ingenier)' and o.duracion_anios<4) or (c.nombre ~* '^t[eé]cnic' and o.duracion_anios>4) or (c.nombre ~* '^medicina' and o.duracion_anios<6) or o.duracion_anios>7)),
 count(*) filter (where coalesce(o.titulo_otorgado,'')=''),
 count(*) filter (where coalesce(o.url_oficial,'')=''),
 count(*) filter (where o.url_oficial like '%guiadecarreras.siu%'),
 count(*) filter (where o.url_oficial ~ '^https?://[^/]+/?\$'),
 count(*) filter (where s.latitud is null),
 count(*) filter (where exists (select 1 from ofertas o2 where o2.estado_publicacion='publicada' and o2.id<>o.id and o2.universidad_id=o.universidad_id and o2.carrera_id=o.carrera_id and o2.sede_id is not distinct from o.sede_id and o2.modalidad is not distinct from o.modalidad and o2.url_oficial is not distinct from o.url_oficial)),
 count(*) filter (where c.nombre ~* '\((\d+ a[ñn]os|sede [^)]*|modalidad (a distancia|presencial|virtual)[^)]*|a distancia|presencial|virtual)\)')
from ofertas o join universidades u on u.id=o.universidad_id join carreras c on c.id=o.carrera_id left join sedes s on s.id=o.sede_id
where o.estado_publicacion='publicada' group by 2 order by 2"
NUEVO=$( (set -a; . ~/rumbo_prod/.env; set +a; . ~/rumbo_trabajo/noche/pg_env.sh; PGOPTIONS='-c default_transaction_read_only=on' psql -X -At -F'	' -v ON_ERROR_STOP=1 -c "$SQL") 2>&1 | grep -viE "postgres(ql)?://")
if ! echo "$NUEVO" | grep -q "^$FECHA"; then echo "ERROR métricas: $NUEVO" > $D/alertas.txt; exit 1; fi
ANT=$(tail -n +2 $H)
echo "$NUEVO" >> $H
python3 -I - "$H" > $D/alertas.txt <<'PY'
import sys,csv
f=list(csv.reader(open(sys.argv[1],encoding="utf-8"),delimiter="\t")); cab=f[0]; filas=f[1:]
ult={}; prev={}
for r in filas:
    prev[r[1]]=ult.get(r[1]); ult[r[1]]=r
for g,r in ult.items():
    p=prev.get(g)
    if not p: continue
    for i in range(3,len(cab)):
        a,b=int(p[i]),int(r[i])
        if b>a: print(f"{g}: {cab[i]} subió de {a} a {b} (publicadas {p[2]} -> {r[2]})")
PY
