#!/bin/bash
# cargar_lote.sh SIGLA,SIGLA,...: one batch (max 8) from data/catalogo_depurado.json to production:
# generate, dry run (rolled back), real load, areas and Holland. Night window only (cargar-de-noche.sh).
set -u
S=$HOME/rumbo_trabajo/noche
R=~/rumbo_prod/database/scripts
cd ~/rumbo_prod/database/scripts
set -a; . ~/rumbo_prod/.env; set +a
export PGOPTIONS="-c statement_timeout=600000"
. $S/pg_env.sh
psqlq() { psql -X -q -v ON_ERROR_STOP=1 "$@"; }
echo "== lote $1 $(TZ=America/Argentina/Buenos_Aires date +%H:%M)"
python3 importar_scraper.py --solo="$1" > $S/imp.sql 2>$S/imp.err || { echo "importador falló"; tail -3 $S/imp.err; exit 1; }
# The dry run carries the load control: a picture of the lot before the import, its checks after it (control_*.sql).
{ awk -v antes="$S/control_antes.sql" '!hecho && $0=="begin;" {print; while ((getline l < antes) > 0) print l; hecho=1; next} {print}' $S/imp.sql | grep -v '^commit;$'
  cat $S/control_despues.sql; echo "select 'ok_hasta_el_final';"; echo "rollback;"; } > $S/imp_seco.sql
psqlq -A -t -v siglas="$1" -f $S/imp_seco.sql > $S/seco.out 2>&1
grep -o "CONTROL: .*" $S/seco.out | head -1
Rr=$(tail -1 $S/seco.out | cut -c1-600); echo "seco: $Rr"
# The whole error (the control's message and its examples), not only its last line.
[ "$Rr" = "ok_hasta_el_final" ] || { echo "PRUEBA EN SECO FALLÓ"; grep -E "ERROR|ERROR:|DETALLE|exception|Control de calidad" $S/seco.out | head -5 | cut -c1-1500; exit 1; }
bash $R/cargar-de-noche.sh $S/imp.sql --ahora >/dev/null 2>$S/apply.err && echo "cargado" || { echo "carga falló"; tail -3 $S/apply.err; exit 1; }
[ "${CLASIFICAR:-0}" = 1 ] && bash $S/clasificar_todo.sh
echo "== fin lote $(TZ=America/Argentina/Buenos_Aires date +%H:%M)"
