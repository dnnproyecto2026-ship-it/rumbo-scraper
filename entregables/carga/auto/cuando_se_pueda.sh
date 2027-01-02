#!/bin/bash
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"  # (launchd starts with a short PATH: psql was not found; at the end, so python3 stays the same)
# Lo corre macOS cada media hora mientras la Mac está prendida, y al prenderla. El servidor scrapea siempre;
# esto es lo que solo la Mac puede hacer, cuando puede: la foto del día y la carga a producción cada 3 horas.
A=$HOME/rumbo_trabajo/auto
cafe() { if command -v caffeinate >/dev/null; then caffeinate -s -i "$@"; else "$@"; fi; }
LOG=$A/cuando_se_pueda.log
CERROJO=$A/.corriendo
log() { echo "[$(date '+%F %H:%M')] $*" >> $LOG; }
if ! mkdir "$CERROJO" 2>/dev/null; then
  if kill -0 "$(cat "$CERROJO/pid" 2>/dev/null)" 2>/dev/null; then exit 0; fi
  rm -rf "$CERROJO"; mkdir "$CERROJO" || exit 0
fi
echo $$ > "$CERROJO/pid"; trap 'rm -rf "$CERROJO"' EXIT
hoy=$(date +%F); ahora=$(date +%s); hhmm=$(date +%H%M)
[ "$((10#$hhmm))" -ge 2330 ] && exit 0
if [ "$(cat $A/.ultima_foto 2>/dev/null)" != "$hoy" ] && [ "$((10#$hhmm))" -ge 800 ]; then
  log "foto del día"; cafe bash $A/ciclo_manana.sh && echo "$hoy" > $A/.ultima_foto
fi
# a copy off the server, once a day, of what cannot be rebuilt from the repo (see enviar_al_servidor.sh respaldo)
bash $A/enviar_al_servidor.sh respaldo >> $LOG 2>&1 || log "no se pudo hacer el respaldo del servidor"
if [ $((ahora - $(cat $A/.ultima_carga 2>/dev/null || echo 0))) -ge 10800 ]; then
  log "carga a producción"
  if [ -f $A/.modo_servidor ]; then
    # split mode: this machine prepares and verifies, the server loads (delete .modo_servidor to go back to loading from here)
    bash $A/enviar_al_servidor.sh traer >> $LOG 2>&1
    if SOLO_PREPARAR=1 AHORA=1 cafe bash $A/ciclo_noche.sh && bash $A/enviar_al_servidor.sh enviar >> $LOG 2>&1; then echo "$ahora" > $A/.ultima_carga; log "catálogo preparado y enviado al servidor"; else log "no se pudo preparar o enviar: se reintenta en media hora"; fi
  elif AHORA=1 cafe bash $A/ciclo_noche.sh; then echo "$ahora" > $A/.ultima_carga; log "carga terminada"; else log "la carga falló: se reintenta en media hora"; fi
fi
