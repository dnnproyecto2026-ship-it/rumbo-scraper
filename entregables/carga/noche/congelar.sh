#!/bin/bash
# congelar.sh SIGLA: one university the load control stopped. Its careers that lose their plan keep the one production has
# (congelar.py) and the rest loads, after the same dry run and control. SECO=1: only the dry run.
# Leaves the frozen careers in ~/rumbo_trabajo/calidad/congeladas.tsv to be looked at.
set -u
S=~/rumbo_trabajo/noche; U=$1; W=$S/congelar_$U; mkdir -p $W
cd ~/rumbo_prod/database/scripts; set -a; . ~/rumbo_prod/.env; set +a; export PGOPTIONS="-c statement_timeout=600000"; . $S/pg_env.sh
gen() { python3 -c "
import sys,os,pathlib,importar_scraper as i
if os.environ.get('CAT'): i.DEPURADO=pathlib.Path(os.environ['CAT'])
sys.argv=['importar_scraper.py','--solo=$U']; i.main()" > $1 2>$W/imp.err; }
seco() {  # $1 the import; prints the offers the control would stop, or ok
  { awk -v antes="$S/control_antes.sql" '!h && $0=="begin;" {print; while ((getline l < antes) > 0) print l; h=1; next} {print}' $1 | grep -v '^commit;$'
    sed '/^do \$\$/,$d' $S/control_despues.sql
    echo "select 'FRENA', a.oferta_id from ctl_antes a where a.oferta_id in (select id from ofertas where estado_publicacion='publicada') group by a.oferta_id
      having count(*) filter (where not exists (select 1 from ctl_despues d where d.oferta_id=a.oferta_id and d.materia=a.materia)) > 0.2*count(*)
          or count(*) filter (where a.verificado and not exists (select 1 from ctl_despues d where d.oferta_id=a.oferta_id and d.materia=a.materia)) >= 3
          or count(*) filter (where a.verificado and exists (select 1 from ctl_despues d where d.oferta_id=a.oferta_id and d.materia=a.materia and not d.verificado)) > 0;"
    sed -n '/^do \$\$/,$p' $S/control_despues.sql; echo "select 'ok_hasta_el_final';"; echo "rollback;"; } > $W/seco.sql
  psql -X -q -v ON_ERROR_STOP=1 -A -t -v siglas="$U" -f $W/seco.sql > $W/seco.out 2>&1
}
gen $W/imp.sql || { echo "importador falló"; exit 1; }
seco $W/imp.sql; grep '^FRENA|' $W/seco.out | cut -d'|' -f2 | sort -u > $W/frena
[ -s $W/frena ] || { echo "nada que congelar: $(grep -oE 'ERROR: .*' $W/seco.out | head -1 | cut -c1-200)"; exit 1; }
ids=$(sed "s/.*/'&'/" $W/frena | paste -sd, -)
psql -X -At -F$'\t' -c "select c.nombre, o.modalidad, coalesce(o.especificacion,''), m.nombre, coalesce(pm.anio::text,'') from ofertas o
  join carreras c on c.id=o.carrera_id join planes_estudio p on p.oferta_id=o.id and p.vigente join planes_materias pm on pm.plan_id=p.id
  join materias m on m.id=pm.materia_id where o.id in ($ids)" > $W/planes.tsv 2>$W/q.err || { echo "no leyó los planes"; exit 1; }
python3 $S/congelar.py $U $W/planes.tsv $W/catalogo.json > $W/congeladas.txt 2>&1 || { echo "congelar falló: $(tail -1 $W/congeladas.txt)"; exit 1; }
cat $W/congeladas.txt
CAT=$W/catalogo.json gen $W/imp2.sql || { echo "importador falló (congelado)"; exit 1; }
seco $W/imp2.sql; R=$(tail -1 $W/seco.out); grep -oE "CONTROL: .*" $W/seco.out | head -1
[ "$R" = ok_hasta_el_final ] || { echo "sigue frenada: $(grep -oE 'ERROR: .*' $W/seco.out | head -1 | cut -c1-200)"; exit 1; }
[ "${SECO:-0}" = 1 ] && { echo "seco ok (sin cargar)"; exit 0; }
bash ~/rumbo_prod/database/scripts/cargar-de-noche.sh $W/imp2.sql $([ "${AHORA:-0}" = 1 ] && echo --ahora) >/dev/null 2>$W/apply.err && echo "cargado con carreras congeladas" || { echo "carga falló"; exit 1; }
sed -n 's/^congeladas: //p' $W/congeladas.txt | tr ';' '\n' | sed 's/^ *//' | while read -r c; do printf '%s\t%s\t%s\n' "$(date +%F)" "$U" "$c"; done >> ~/rumbo_trabajo/calidad/congeladas.tsv
