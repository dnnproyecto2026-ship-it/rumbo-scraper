#!/bin/bash
# Deja corriendo el despachador de los agentes en el VPS. Se corre a mano, como el usuario dueño del repo:
#   bash entregables/vps/activar_agentes.sh BO        (solo esos países; sin nada, los de agentes/config.json)
# No toca el operador ni sus líneas, no prende la IA y no publica nada. Se puede volver a correr.
set -euo pipefail
cd "$(dirname "$0")/../.."
REPO="$(pwd)"
[ -x .venv/bin/python ] || { python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt; }
if [ $# -gt 0 ]; then PYTHONPATH=. .venv/bin/python -m rumbo_scraper.agentes paises "$@"; fi

echo "== pruebas de los agentes"
PYTHONPATH=. .venv/bin/python -m unittest discover -s tests -p 'test_agentes*.py' -q

echo "== servicio"
mkdir -p "$HOME/.config/systemd/user" maquina_fija/agentes
sed "s#__REPO__#$REPO#g" entregables/vps/rumbo-agentes.service > "$HOME/.config/systemd/user/rumbo-agentes.service"
systemctl --user daemon-reload
systemctl --user enable --now rumbo-agentes
[ "$(loginctl show-user "$USER" -p Linger --value 2>/dev/null)" = yes ] || echo "Ojo: sin 'sudo loginctl enable-linger $USER' se corta al cerrar la sesión SSH."

cat <<EOF

Andando. Lee y audita, y deja lo aprobado en staging.
Ver:        PYTHONPATH=. .venv/bin/python -m rumbo_scraper.agentes estado
Panel:      $REPO/maquina_fija/agentes/panel.html
Pausar:     PYTHONPATH=. .venv/bin/python -m rumbo_scraper.agentes pausar     (seguir: reanudar)
Apagar:     systemctl --user disable --now rumbo-agentes
Prender IA: PYTHONPATH=. .venv/bin/python -m rumbo_scraper.agentes ia prender && systemctl --user restart rumbo-agentes
EOF
