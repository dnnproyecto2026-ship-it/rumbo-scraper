#!/bin/bash
# Server side, after the Argentine load (cargar_en_servidor.sh, every 30 minutes): takes the plans of Chile, Peru, Bolivia
# and Uruguay from the scraper base (paises_materias, on this machine) to production. Only adds plans to offers that have
# none; it never deletes nor changes one. A dry run that rolls back goes first; the controls run inside both transactions.
#   cargar_planes_paises.sh [--seco]
set -u
export PATH="$HOME/.local/bin:$PATH"
A=$HOME/rumbo_trabajo/auto; P=$HOME/rumbo_trabajo/paises; LOG=$P/carga.log; D=$P/app
log() { echo "[$(TZ=America/Argentina/Buenos_Aires date '+%F %H:%M')] $*" >> "$LOG"; }
mal() { log "FALLÓ: $1"; echo "[$(date '+%F %H:%M')] AVISO: planes de otros países: $1" >> "$A/avisos_carga.log"; exit 1; }
exec 9> "$P/.cerrojo"; flock -n 9 || exit 0
EXPORTAR="docker exec -i base_scraper-db-1 psql -U postgres -d scraper -v ON_ERROR_STOP=1 --csv"
if docker info > /dev/null 2>&1; then $EXPORTAR < "$P/exportar.sql" > "$P/planes.csv.tmp"
else sg docker -c "$EXPORTAR" < "$P/exportar.sql" > "$P/planes.csv.tmp"; fi || mal "no se pudo leer la base del scraper"
[ "$(wc -l < "$P/planes.csv.tmp")" -gt 100 ] || mal "la base del scraper devolvió casi nada"
mv "$P/planes.csv.tmp" "$P/planes.csv"
huella=$(cat "$P/planes.csv" "$D/importar_planes_paises.py" "$P/control.sql" | sha256sum | cut -c1-64)
[ "${1:-}" != --seco ] && [ "$huella" = "$(cat "$P/.cargado" 2>/dev/null)" ] && exit 0
set -a; . "$HOME/rumbo_prod/.env"; set +a
. "$HOME/rumbo_trabajo/noche/pg_env.sh"
export PGCONNECT_TIMEOUT=20 PGOPTIONS="-c statement_timeout=300000 -c lock_timeout=15000"
( cd "$D" && python3 importar_planes_paises.py < "$P/planes.csv" > "$P/planes.sql" 2> "$P/planes.err" ) || mal "el importador: $(tail -1 "$P/planes.err" | cut -c1-200)"
[ "$(tail -1 "$P/planes.sql")" = "commit;" ] || mal "el SQL salió cortado"
{ sed '$d' "$P/planes.sql"; cat "$P/control.sql"; } > "$P/cuerpo.sql"
{ cat "$P/cuerpo.sql"; echo "select 'ok_hasta_el_final';"; echo "rollback;"; } > "$P/seco.sql"
{ cat "$P/cuerpo.sql"; echo "commit;"; } > "$P/real.sql"
psql -X -q -A -t -v ON_ERROR_STOP=1 -f "$P/seco.sql" > "$P/seco.out" 2>&1
[ "$(tail -1 "$P/seco.out")" = ok_hasta_el_final ] || mal "prueba en seco: $(grep -m1 ERROR "$P/seco.out" | cut -c1-300)"
nuevos=$(grep -m1 '^planes nuevos' "$P/seco.out")
[ "${1:-}" = --seco ] && { log "en seco: $nuevos"; exit 0; }
psql -X -q -A -t -v ON_ERROR_STOP=1 -f "$P/real.sql" > "$P/real.out" 2>&1 || mal "la carga: $(grep -m1 ERROR "$P/real.out" | cut -c1-300)"
echo "$huella" > "$P/.cargado"
log "$(grep -m1 '^planes nuevos' "$P/real.out") | $(tr '\n' ' ' < "$P/planes.err" | cut -c1-300)"
