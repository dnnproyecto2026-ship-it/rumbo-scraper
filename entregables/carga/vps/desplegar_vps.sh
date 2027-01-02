#!/bin/bash
# Run from the Mac: puts the production-load cycle on the server, DISABLED (the timer is enabled by hand at the cutover).
# Code = the committed HEAD of this repo (never the working tree, where other sessions leave unfinished work).
set -euo pipefail
SRV=${SRV:?falta SRV}; R=$(git rev-parse --show-toplevel); C=$R/entregables/carga
SSH="ssh -o ConnectTimeout=20 -o BatchMode=yes"
ES="rsync -rt --exclude __pycache__ -e '$SSH'"
$SSH $SRV 'mkdir -p ~/rumbo-carga ~/rumbo_trabajo/{auto,noche,calidad} ~/rumbo_prod/database ~/.local/bin ~/.config/systemd/user'
# 1. the code, apart from the engines' checkout (their branch and its unfinished changes stay as they are)
git -C "$R" archive HEAD rumbo_scraper requirements.txt | $SSH $SRV 'rm -rf ~/rumbo-carga/rumbo_scraper && tar -x -C ~/rumbo-carga'
$SSH $SRV 'cd ~/rumbo-carga; ln -sfn ~/rumbo-scraper/.venv .venv; ln -sfn ~/rumbo-scraper/data data; ln -sfn ~/rumbo-scraper/.env .env; mkdir -p entregables; ln -sfn ~/rumbo-scraper/entregables/avance entregables/avance'
# 1b. the correction lists (tracked in git; the quality folder links to them, as on the Mac)
git -C "$R" archive HEAD data/correcciones | $SSH $SRV 'tar -x -C ~/rumbo-scraper'
$SSH $SRV 'cd ~/rumbo_trabajo/calidad; for f in duraciones_corregidas.tsv enlaces_descartados.tsv nombres_completos.tsv ofertas_descartadas.tsv planes_corregidos.json; do ln -sfn ~/rumbo-scraper/data/correcciones/$f $f; done'
# 2. the cycle's scripts (the quality inputs are state: copied only when missing)
rsync -rt -e "$SSH" "$C/auto/" $SRV:rumbo_trabajo/auto/
rsync -rt -e "$SSH" "$C/noche/" $SRV:rumbo_trabajo/noche/
rsync -rt --ignore-existing -e "$SSH" "$C/calidad/" $SRV:rumbo_trabajo/calidad/
rsync -t -e "$SSH" "$C/calidad/control_entrada.py" "$C/calidad/metricas.sh" $SRV:rumbo_trabajo/calidad/
# 3. the app's load scripts (another repo: a copy of what is on this Mac) and, with them, NOT its .env
rsync -rt --exclude __pycache__ --exclude 'antes-*' -e "$SSH" ~/rumbo_prod/database/scripts/ $SRV:rumbo_prod/database/scripts/
# The importer's own data (canonical career names, the careers of each campus, the SIU guide...): without it the
# importer runs on, silently, without them, and its plans hang from other offers (2026-12-23: every load stopped).
( cd ~/rumbo_prod/database/data && COPYFILE_DISABLE=1 tar --no-xattrs -czf - --exclude __pycache__ . ) | $SSH $SRV 'mkdir -p ~/rumbo_prod/database/data && tar -xzf - -C ~/rumbo_prod/database/data'
$SSH $SRV 'sed -i "s#/Users/agustinrodriguez/rumbo_trabajo#\$HOME/rumbo_trabajo#" ~/rumbo_prod/database/scripts/cargar-de-noche.sh
  ( echo "# Only the restricted role of the load (rumbo_carga): never the app'"'"'s own .env."; grep "^DATABASE_URL=" ~/.rumbo-carga.env ) > ~/rumbo_prod/.env; chmod 600 ~/rumbo_prod/.env'
# 4. psql through docker, the units (not enabled)
rsync -t -e "$SSH" "$C/vps/psql" $SRV:.local/bin/psql
rsync -t -e "$SSH" "$C/vps/rumbo-carga.service" "$C/vps/rumbo-carga.timer" $SRV:.config/systemd/user/
$SSH $SRV 'chmod +x ~/.local/bin/psql; systemctl --user daemon-reload; echo "temporizador: $(systemctl --user is-enabled rumbo-carga.timer 2>&1)"'
# 5. the plans of the other countries: their own scripts, from the app's checkout
SRV=$SRV bash "$C/vps/desplegar_paises.sh"
