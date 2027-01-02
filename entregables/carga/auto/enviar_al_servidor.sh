#!/bin/bash
# Split mode, Mac side. "traer": bring what the server has loaded (estado_carga.json) before preparing. "enviar": send the
# verified catalogue and verifications to the server and flag it, so the server loads them at its next turn (every 30 min).
A=$HOME/rumbo_trabajo/auto; R=$HOME/rumbo-scraper; S=${RUMBO_SERVIDOR:?falta RUMBO_SERVIDOR}
SSH="ssh -o ConnectTimeout=20 -o BatchMode=yes"
case "${1:-}" in
  traer)
    rsync -t -e "$SSH" $S:~/rumbo_trabajo/auto/estado_carga.json $A/estado_carga.json || exit 1
    # alert: the server's last successful load more than 12 h ago (a notification here, where the person is)
    ult=$($SSH $S 'cat ~/rumbo_trabajo/auto/.ultima_carga 2>/dev/null || echo 0')
    if [ $(( $(date +%s) - ${ult:-0} )) -ge 43200 ] && [ "$(cat $A/.aviso_carga_servidor 2>/dev/null)" != "$(date +%F)" ]; then
      osascript -e 'display notification "El servidor no carga a producción hace más de 12 horas" with title "Rumbo scraper"' 2>/dev/null
      date +%F > $A/.aviso_carga_servidor
    fi ;;
  enviar)
    # the catalogue is checked (it parses) before it leaves; rsync sends only what changed and can be resumed
    python3 -I -c "import json,sys;json.load(open(sys.argv[1]));json.load(open(sys.argv[2]))" $R/data/catalogo_depurado.json $R/data/verificaciones.json || exit 1
    rsync -z --partial --inplace -t -e "$SSH" $R/data/catalogo_depurado.json $R/data/verificaciones.json $S:~/rumbo-scraper/data/ || exit 1
    # the importer's own data goes with them (canonical names, each campus's careers, the SIU guide): without it the
    # server's importer runs on without them and its plans hang from other offers (2026-12-23: every load stopped)
    ( cd ~/rumbo_prod/database/data && COPYFILE_DISABLE=1 tar --no-xattrs -czf - --exclude __pycache__ . ) \
      | $SSH $S 'mkdir -p ~/rumbo_prod/database/data && tar -xzf - -C ~/rumbo_prod/database/data' || exit 1
    $SSH $S 'touch ~/rumbo_trabajo/auto/.catalogo_nuevo' ;;
  respaldo)
    # Once a day: a copy, off the server, of everything that cannot be rebuilt from the repo: the scraper database (data and
    # roles), the keys and the load state. Kept in ~/rumbo_respaldos (700), the last 7 days. reinstalar_vps.sh restores from here.
    D=$HOME/rumbo_respaldos; hoy=$(date +%F)
    [ "$(cat $D/.ultimo 2>/dev/null)" = "$hoy" ] && exit 0
    mkdir -p -m 700 $D/secretos
    $SSH $S 'set -e; docker exec base_scraper-db-1 pg_dump -U postgres -Fc scraper > ~/respaldo_scraper.dump; docker exec base_scraper-db-1 pg_dumpall -U postgres --roles-only > ~/respaldo_roles.sql; chmod 600 ~/respaldo_scraper.dump ~/respaldo_roles.sql' || exit 1
    rsync -t -e "$SSH" $S:respaldo_scraper.dump $D/scraper_$hoy.dump || exit 1
    rsync -t -e "$SSH" $S:rumbo-secrets.env $D/secretos/rumbo-secrets.env
    rsync -t -e "$SSH" $S:base_scraper/.env $D/secretos/base_scraper.env
    rsync -t -e "$SSH" $S:rumbo_prod/.env $D/secretos/rumbo_prod.env
    rsync -t -e "$SSH" $S:respaldo_roles.sql $D/secretos/roles.sql
    chmod -R go-rwx $D; cp $A/estado_carga.json $D/estado_carga_$hoy.json 2>/dev/null
    ls -t $D/scraper_*.dump | tail -n +8 | while read f; do rm -f "$f"; done
    ls -t $D/estado_carga_*.json 2>/dev/null | tail -n +8 | while read f; do rm -f "$f"; done
    echo "$hoy" > $D/.ultimo ;;
  *) echo "uso: $0 traer|enviar|respaldo"; exit 2 ;;
esac
