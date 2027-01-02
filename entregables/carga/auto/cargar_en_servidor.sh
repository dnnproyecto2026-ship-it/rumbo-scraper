#!/bin/bash
# Split mode, server side (run by rumbo-carga.timer every 30 min): loads to production what the Mac sent. It loads when the
# Mac flagged a new catalogue (.catalogo_nuevo) or three hours have passed since the last load (to retry what failed).
export PATH="$HOME/.local/bin:$PATH"  # psql (the docker wrapper) lives here; the quality metrics step failed without it
A=$HOME/rumbo_trabajo/auto; LOG=$A/cuando_se_pueda.log
log() { echo "[$(date '+%F %H:%M')] $*" >> $LOG; }
ahora=$(date +%s); ultima=$(cat $A/.ultima_carga 2>/dev/null || echo 0)
if [ -f $A/.catalogo_nuevo ] || [ $((ahora - ultima)) -ge 10800 ]; then
  rm -f $A/.catalogo_nuevo
  log "carga a producción (desde el servidor)"
  if SOLO_CARGAR=1 AHORA=1 EN_SERVIDOR=1 bash $A/ciclo_noche.sh; then echo "$ahora" > $A/.ultima_carga; log "carga terminada"
  else touch $A/.catalogo_nuevo; log "la carga falló: se reintenta en media hora"; fi
fi
# The plans of Chile, Peru, Bolivia and Uruguay go by their own path, apart from the catalogue (it leaves at once if nothing is new).
bash $A/cargar_planes_paises.sh || log "planes de otros países: no cargaron (ver ~/rumbo_trabajo/paises/carga.log)"
