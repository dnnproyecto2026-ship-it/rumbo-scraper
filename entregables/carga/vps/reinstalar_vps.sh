#!/bin/bash
# Rebuilds the server from nothing, from the Mac:   bash entregables/carga/vps/reinstalar_vps.sh usuario@servidor-nuevo
# Needs: a new Ubuntu 24.04 VPS with your SSH key on it (and its user in sudoers: sudo will ask for the password, so this runs
# with a terminal), and the Mac's ~/rumbo_respaldos (made daily by enviar_al_servidor.sh respaldo) and ~/.rumbo-carga.env.
# Each step skips what is already done, so it can be run again after a failure.
# What it does NOT bring back, because the scraper rebuilds it: data/planes_documentos and data/verificacion (6 GB of caches).
# What stays by hand: log in to Claude Code on the server (the engines use it) and tell the Mac the new address (see the end).
set -euo pipefail
SRV=${1:?uso: reinstalar_vps.sh usuario@servidor}; R=$(git rev-parse --show-toplevel); B=$HOME/rumbo_respaldos
SSH="ssh -o ConnectTimeout=20"; SSHT="ssh -t -o ConnectTimeout=20"
DUMP=$(ls -t $B/scraper_*.dump 2>/dev/null | head -1)
[ -n "$DUMP" ] && [ -s "$B/secretos/rumbo-secrets.env" ] && [ -s "$B/secretos/base_scraper.env" ] || { echo "faltan los respaldos en $B (corré: bash ~/rumbo_trabajo/auto/enviar_al_servidor.sh respaldo)"; exit 1; }
[ -s "$HOME/.rumbo-carga.env" ] || { echo "falta ~/.rumbo-carga.env (la conexión del usuario rumbo_carga)"; exit 1; }
echo "== 1. sistema: Docker, Python, OCR, rsync"
$SSHT $SRV 'sudo apt-get update -qq && sudo apt-get install -y -qq docker.io docker-compose-v2 python3-venv python3-pip poppler-utils tesseract-ocr tesseract-ocr-spa git curl rsync netcat-openbsd && sudo usermod -aG docker "$USER" && sudo loginctl enable-linger "$USER"'
# (a new login picks up the docker group)
echo "== 2. código (el HEAD del repo, no la carpeta de trabajo)"
$SSH $SRV 'mkdir -p ~/rumbo-scraper ~/base_scraper'
git -C "$R" archive HEAD | $SSH $SRV 'tar -x -C ~/rumbo-scraper'
echo "== 3. claves (de los respaldos de la Mac; nada se imprime)"
rsync -t -e "$SSH" "$B/secretos/rumbo-secrets.env" $SRV:rumbo-secrets.env
rsync -t -e "$SSH" "$B/secretos/base_scraper.env" $SRV:base_scraper/.env
$SSH $SRV 'chmod 600 ~/rumbo-secrets.env ~/base_scraper/.env'
echo "== 4. base del scraper (Postgres + PostgREST + proxy) y sus datos"
rsync -t -e "$SSH" "$R/entregables/vps/base_scraper/docker-compose.yml" "$R/entregables/vps/base_scraper/nginx.conf" $SRV:base_scraper/
rsync -t -e "$SSH" "$DUMP" $SRV:respaldo_scraper.dump
rsync -t -e "$SSH" "$B/secretos/roles.sql" $SRV:respaldo_roles.sql
rsync -t -e "$SSH" "$R/entregables/carga/vps/restaurar_base.sh" $SRV:restaurar_base.sh
$SSH $SRV 'chmod 600 ~/respaldo_roles.sql ~/respaldo_scraper.dump; sg docker -c "bash ~/restaurar_base.sh"'
echo "== 5. Python, Chromium y los servicios del operador y del mailing (pide sudo)"
$SSHT $SRV 'cd ~/rumbo-scraper && ln -sfn ~/rumbo-secrets.env .env && bash entregables/vps/instalar.sh'
echo "== 6. el ciclo de carga a producción (desactivado hasta el final)"
SRV=$SRV bash "$R/entregables/carga/vps/desplegar_vps.sh"
echo "== 7. catálogo, verificaciones y estado de lo cargado"
rsync -z -t -e "$SSH" "$R/data/catalogo_depurado.json" "$R/data/verificaciones.json" $SRV:rumbo-scraper/data/
LAST=$(ls -t $B/estado_carga_*.json 2>/dev/null | head -1)
[ -n "$LAST" ] && rsync -t -e "$SSH" "$LAST" $SRV:rumbo_trabajo/auto/estado_carga.json
echo "== 8. temporizador de carga"
$SSH $SRV 'systemctl --user daemon-reload; systemctl --user enable --now rumbo-carga.timer'
cat <<EOF

Listo, salvo lo manual:
  1. En el servidor: iniciá sesión en Claude Code ("claude", después /exit) y arrancá los motores:
       systemctl --user enable --now rumbo-operador
  2. En la Mac, si la dirección cambió:  export RUMBO_SERVIDOR=$SRV   (ponelo en ~/.zshrc y en el plist de launchd:
     ar.rumbo.scraper.plist, clave EnvironmentVariables), y el túnel a la base del scraper (puerto 18000) hacia el servidor nuevo.
  3. Esperá un ciclo (30 min) y mirá:  ssh $SRV 'tail ~/rumbo_trabajo/auto/cuando_se_pueda.log'
EOF
