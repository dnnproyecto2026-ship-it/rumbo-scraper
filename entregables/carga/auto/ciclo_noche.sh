#!/bin/bash
# Nightly cycle (starts ~00:55 Argentina): gather what the scraper wrote, verify it, and load what changed to production
# in the safe window (01:00-08:00, batches of 8, dry run first, 5 minutes apart). A failed batch is skipped, never forced.
set -u
A=$HOME/rumbo_trabajo/auto; R=${RUMBO_R:-$HOME/rumbo-scraper}; N=$HOME/rumbo_trabajo/noche
LOG=$A/ciclo_noche.log; PY=$R/.venv/bin/python
hora() { TZ=America/Argentina/Buenos_Aires date +%H | sed 's/^0//'; }
log() { echo "[$(date +%F\ %H:%M)] $*" >> $LOG; }
aviso() { if command -v osascript >/dev/null; then osascript -e "display notification \"$1\" with title \"Rumbo scraper\"" 2>/dev/null; else echo "[$(date +%F\ %H:%M)] AVISO: $1" >> $A/avisos_carga.log; fi; }
cd $R || exit 1
# One cycle at a time (the Mac's agent and a person may both start one): a lock directory, freed if its owner is gone.
CERROJO=$A/.ciclo_noche.lock
if ! mkdir "$CERROJO" 2>/dev/null; then
  if kill -0 "$(cat "$CERROJO/pid" 2>/dev/null)" 2>/dev/null; then echo "otro ciclo está corriendo"; exit 0; fi
  rm -rf "$CERROJO"; mkdir "$CERROJO" || exit 0
fi
echo $$ > "$CERROJO/pid"; trap 'rm -rf "$CERROJO"' EXIT
# Some networks let the web out and close the database's ports: nothing below can work there, so it says so and tries again
# in half an hour (exit 3), instead of failing at the export with an error that looks like the scraper's.
con_red() { (set -a; . ~/rumbo_prod/.env; set +a; . $N/pg_env.sh; nc -z $([ "$(uname)" = Darwin ] && echo -G || echo -w) 8 "$PGHOST" "$PGPORT") >/dev/null 2>&1; }
if [ "${SOLO_PREPARAR:-0}" != 1 ] && ! con_red; then
  log "sin red para la base: esta conexión cierra sus puertos (no es una falla del scraper)"
  [ "$(cat $A/.aviso_red 2>/dev/null)" = "$(date +%F)" ] || { aviso "Esta red no deja llegar a la base: la carga espera otra conexión"; date +%F > $A/.aviso_red; }
  exit 3
fi
log "=== inicio"
# Split mode: the Mac prepares and verifies (SOLO_PREPARAR=1) and sends the catalogue; the server only loads (SOLO_CARGAR=1).
V=()
if [ "${SOLO_CARGAR:-0}" != 1 ]; then
# 1. what the always-on server left in data/ (never the catalogue or verifications)
$PY $A/unir_fuentes.py guardar >> $LOG 2>&1
[ "${EN_SERVIDOR:-0}" = 1 ] || rsync -r --update --exclude 'catalogo_depurado.json*' --exclude 'verificaciones*.json' -e "ssh -o ConnectTimeout=20 -o BatchMode=yes" \
  ${RUMBO_SERVIDOR:?falta RUMBO_SERVIDOR}:~/rumbo-scraper/data/ data/ >> $LOG 2>&1 && log "datos del servidor traídos" || log "servidor no alcanzable (sigo sin sus archivos)"
$PY $A/unir_fuentes.py unir >> $LOG 2>&1
# 2. export the new scraper base and add what is new to the catalogue
$PY $A/en_la_nueva.py rumbo_scraper.database.exportar_catalogo --output $A/export2.json >> $LOG 2>&1 || { log "ERROR: no exportó la base nueva"; aviso "Falló el export de la base nueva"; exit 1; }
$PY $A/preparar.py fusionar $A/export2.json >> $LOG 2>&1 || { log "ERROR: fusionar"; exit 1; }
# the daily copies of the catalogue before the filter: only the last three are kept (each is 43 MB)
ls -t $A/catalogo_antes_*.json 2>/dev/null | tail -n +4 | while read f; do rm -f "$f"; done
# 3. verify what changed in the catalogue, AFTER adding it (the verifier reads the catalogue: verified before, new plans went
# to production with no verdict), then filter what the verifier contradicts
while IFS= read -r u; do [ -n "$u" ] && V+=("$u"); done < <($PY $A/preparar.py por_verificar)
log "universidades a verificar: ${#V[@]}"
if [ "${#V[@]}" -gt 0 ]; then
  $PY $A/en_la_nueva.py rumbo_scraper.database.verificar_catalogo "${V[@]}" >> $LOG 2>&1 || log "la verificación terminó con error"
fi
PYTHONPATH=$R $PY $N/filtrar.py $R/data/catalogo_depurado.json $A/catalogo_filtrado.json >> $LOG 2>&1 && $PY -c "import json;json.load(open('$A/catalogo_filtrado.json'))" \
  && cp $A/catalogo_filtrado.json $R/data/catalogo_depurado.json.nuevo && mv $R/data/catalogo_depurado.json.nuevo $R/data/catalogo_depurado.json || { log "ERROR: filtrado"; exit 1; }
# control de calidad de lo que entra (solo avisa, no saca nada): ~/rumbo_trabajo/calidad/entrada_<fecha>.tsv
python3 -I ~/rumbo_trabajo/calidad/control_entrada.py $R/data/catalogo_depurado.json "$(ls -t $A/catalogo_antes_*.json 2>/dev/null | head -1)" >> $LOG 2>&1 || log "ERROR control de entrada"
[ "${#V[@]}" -gt 0 ] && $PY $A/preparar.py marcar_verificado "${V[@]}"
[ "${SOLO_PREPARAR:-0}" = 1 ] && { log "=== preparado, sin cargar"; exit 0; }
fi
# 4. load what changed, only inside the window
CARGAR=(); while IFS= read -r u; do [ -n "$u" ] && CARGAR+=("$u"); done < <($PY $A/preparar.py cambios_catalogo)
LOTES=(); while IFS= read -r l; do [ -n "$l" ] && LOTES+=("$l"); done < <($PY $A/preparar.py lotes_catalogo)
log "universidades a cargar a producción: ${#CARGAR[@]} en ${#LOTES[@]} lotes"
fallos=0; cargados=0; errores=0; FRENADAS=()
SALIDA=$A/.salida_lote
# One load attempt (a batch or a single university), its output kept apart to tell why it failed.
cargar() { bash $N/$CARGADOR "$1" > $SALIDA 2>&1; local r=$?; cat $SALIDA >> $LOG; return $r; }
frenado() { grep -q "Control de calidad:" $SALIDA; }
marcar() { $PY $A/preparar.py marcar_catalogo "$@"; fallos=0; cargados=$((cargados+1)); log "cargado: $# ($1 ... ${!#})"; }
# A rejection by the quality control is not a breakdown: only other failures count for the brake.
fallo() {
  log "FALLÓ: $1"; echo "$1" >> $A/lotes_fallidos.txt
  if frenado; then case $1 in *,*) ;; *) FRENADAS+=("$1");; esac
  else fallos=$((fallos+1)); errores=$((errores+1)); fi
}
tarde() { [ "${AHORA:-0}" = 1 ] && [ "$(TZ=America/Argentina/Buenos_Aires date +%H%M)" -ge 2340 ]; }
for ((k=0; k<${#LOTES[@]}; k++)); do
  h=$(hora); if [ "${AHORA:-0}" != 1 ] && { [ "$h" -lt 1 ] || [ "$h" -ge 8 ]; }; then log "fuera de la ventana ($h h): corto, sigue mañana"; break; fi
  # A cycle loads at most 30 batches and, off the night window, stops before the Mac is switched off at midnight: what is left
  # stays unmarked and goes in the next one. (A load with no brake took production down on 10/10.)
  [ "$k" -ge "${MAX_LOTES:-30}" ] && { log "tope de ${MAX_LOTES:-30} lotes: el resto sigue en el próximo ciclo"; break; }
  tarde && { log "23:40: corto, sigue en el próximo ciclo"; break; }
  [ "$fallos" -ge 3 ] && { log "tres fallas seguidas: corto"; aviso "Carga a producción cortada por fallas"; break; }
  lote=${LOTES[k]}; IFS=',' read -ra SIGLAS <<< "$lote"
  while pgrep -f "importar_scraper|cargar_dia|reimportar" >/dev/null; do sleep 30; done
  CARGADOR=cargar_lote.sh; [ "${AHORA:-0}" = 1 ] && CARGADOR=cargar_lote_ahora.sh
  if cargar "$lote"; then marcar "${SIGLAS[@]}"
  elif frenado && [ "${#SIGLAS[@]}" -gt 1 ]; then
    # one bad university does not hold back the rest of its batch: each one goes alone, with the same control
    fallo "$lote"; log "reintento de a una: $lote"
    for u in "${SIGLAS[@]}"; do
      { tarde || [ "$fallos" -ge 3 ]; } && break
      sleep 60
      if cargar "$u"; then marcar "$u"
      elif frenado && bash $N/congelar.sh "$u" > $SALIDA 2>&1; then
        # only the careers whose plan the control stopped keep production's; the rest of the university loads
        cat $SALIDA >> $LOG; marcar "$u"; log "cargada con carreras congeladas: $u ($(sed -n 's/^congeladas: //p' $SALIDA))"
      else fallo "$u"; fi
    done
  else fallo "$lote"; fi
  sleep 120
done
[ "$cargados" -gt 0 ] && bash $N/clasificar_todo.sh >> $LOG 2>&1 && log "áreas y perfiles clasificados"
bash ~/rumbo_trabajo/calidad/metricas.sh && log "métricas de calidad: $(wc -l < ~/rumbo_trabajo/calidad/alertas.txt) alertas" || log "ERROR métricas de calidad"
[ "${#FRENADAS[@]}" -gt 0 ] && log "frenadas por el control de calidad: ${FRENADAS[*]}"
log "=== fin"
# A cycle that had batches to load and loaded none did not work: it says so, so the caller tries again soon. Unless the
# only reason was the quality control: trying again in half an hour would reject the same universities.
[ "${#CARGAR[@]}" -gt 0 ] && [ "$cargados" -eq 0 ] && { [ "$errores" -gt 0 ] || [ "${#FRENADAS[@]}" -eq 0 ]; } && exit 3
exit 0
