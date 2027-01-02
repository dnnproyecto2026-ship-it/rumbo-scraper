#!/bin/bash
# Morning (09:00): the production snapshot and its change, and the lists the server works from.
A=$HOME/rumbo_trabajo/auto; R=${RUMBO_R:-$HOME/rumbo-scraper}; LOG=$A/ciclo_manana.log
cd $R || exit 1
set -a; . $HOME/rumbo_prod/.env; set +a
echo "[$(date +%F\ %H:%M)] foto" >> $LOG
$R/.venv/bin/python -m rumbo_scraper.database.avance_produccion >> $LOG 2>&1
$R/.venv/bin/python -c "
import json,glob;d=json.load(open(sorted(glob.glob('data/avance/20*.json'))[-1]));t=d['totales'];print('ofertas',t['ofertas_publicadas'],'planes',t['planes'],'materias',t['materias'])
for x in d['por_tipo']: print(x['clave'],x['con_plan'],'/',x['ofertas'])" >> $LOG 2>&1
# The lists the server's automatic cycle works from: where each pending plan is (the survey, refreshed against production) and
# which careers of its base to ask Haiku about.
$R/.venv/bin/python -m rumbo_scraper.database.sondeo_universidades --actualizar >> $LOG 2>&1
$R/.venv/bin/python $A/en_la_nueva.py rumbo_scraper.database.planes_ia --preparar >> $LOG 2>&1
if [ "${EN_SERVIDOR:-0}" = 1 ]; then
  # On the server the lists are already where its engines read them (rumbo-carga/data and entregables/avance are links to the engine checkout).
  mkdir -p $HOME/rumbo-scraper/entregables/avance_mac
  cp $R/entregables/avance/sondeo_universidades.csv $R/entregables/avance/institutos_faltantes.csv $R/entregables/avance/cola_terciarios.csv \
     $R/entregables/avance/disenos_a_buscar.csv $(ls -t $R/data/avance/20*.json | head -1) $HOME/rumbo-scraper/entregables/avance_mac/ >> $LOG 2>&1 \
    && echo "listas dejadas para los motores" >> $LOG || echo "no se pudieron dejar las listas" >> $LOG
else
rsync -t -e "ssh -o ConnectTimeout=20 -o BatchMode=yes" $R/entregables/avance/sondeo_universidades.csv ${RUMBO_SERVIDOR:?falta RUMBO_SERVIDOR}:~/rumbo-scraper/entregables/avance/ >> $LOG 2>&1
rsync -t -e "ssh -o ConnectTimeout=20 -o BatchMode=yes" $R/data/planes_ia_tareas.csv ${RUMBO_SERVIDOR:?falta RUMBO_SERVIDOR}:~/rumbo-scraper/data/ >> $LOG 2>&1
ssh -o ConnectTimeout=20 -o BatchMode=yes ${RUMBO_SERVIDOR:?falta RUMBO_SERVIDOR} 'mkdir -p ~/rumbo-scraper/entregables/avance_mac' && scp -q -o ConnectTimeout=20 -o BatchMode=yes \
  $R/entregables/avance/sondeo_universidades.csv $R/entregables/avance/institutos_faltantes.csv $R/entregables/avance/cola_terciarios.csv \
  $R/entregables/avance/disenos_a_buscar.csv $(ls -t $R/data/avance/20*.json | head -1) ${RUMBO_SERVIDOR:?falta RUMBO_SERVIDOR}:~/rumbo-scraper/entregables/avance_mac/ >> $LOG 2>&1 \
  && echo "listas enviadas al servidor" >> $LOG || echo "servidor no alcanzable" >> $LOG
fi

# What did not finish on the server in the last day: shown here and as a notification on the Mac.
if [ "${EN_SERVIDOR:-0}" = 1 ]; then cp $HOME/rumbo-scraper/maquina_fija/avisos.log $A/avisos_servidor.log 2>/dev/null; else
scp -q -o ConnectTimeout=20 -o BatchMode=yes ${RUMBO_SERVIDOR:?falta RUMBO_SERVIDOR}:~/rumbo-scraper/maquina_fija/avisos.log $A/avisos_servidor.log 2>/dev/null
fi
ayer=$(date -v-1d '+%F %H:%M' 2>/dev/null || date -d yesterday '+%F %H:%M'); n=$(awk -F'\t' -v d="$ayer" '$1 >= d' $A/avisos_servidor.log 2>/dev/null | wc -l | tr -d ' ')
echo "[$(date +%F\ %H:%M)] avisos del servidor en el último día: $n" >> $LOG
awk -F'\t' -v d="$ayer" '$1 >= d' $A/avisos_servidor.log 2>/dev/null | tail -n 20 >> $LOG
[ "${n:-0}" -gt 0 ] && command -v osascript >/dev/null && osascript -e "display notification \"$n cosas no terminaron en el servidor (ver ciclo_manana.log)\" with title \"Rumbo scraper\"" 2>/dev/null
exit 0
