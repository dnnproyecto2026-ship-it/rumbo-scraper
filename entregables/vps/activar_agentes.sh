#!/bin/bash
# Deja corriendo el despachador de los agentes en el VPS. Se corre a mano, como el usuario dueño del repo:
#   bash entregables/vps/activar_agentes.sh BO        (solo esos países; sin nada, los de agentes/config.json)
# No toca el operador ni sus líneas, no prende la IA y no publica nada. Se puede volver a correr.
set -euo pipefail
cd "$(dirname "$0")/../.."
REPO="$(pwd)"
[ -x .venv/bin/python ] || { python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt; }
if [ $# -gt 0 ]; then PYTHONPATH=. .venv/bin/python -m rumbo_scraper.agentes paises "$@"; fi

# Argentina sale de la base del scraper de siempre: hace falta decir en qué carpeta corre.
OPERADOR="${RUMBO_OPERADOR:-$HOME/rumbo-scraper}"
if [ -d "$OPERADOR" ] && [ "$(cd "$OPERADOR" && pwd)" != "$REPO" ]; then
  echo "== padrón de Argentina (solo lee)"
  PYTHONPATH=. .venv/bin/python -m rumbo_scraper.agentes argentina "$OPERADOR" || echo "Argentina queda sin padrón: los demás países arrancan igual." >&2
else
  echo "No está $OPERADOR: Argentina queda sin padrón. Se suma después con: python -m rumbo_scraper.agentes argentina CARPETA" >&2
fi

echo "== pruebas de los agentes"
PYTHONPATH=. .venv/bin/python -m unittest discover -s tests -p 'test_agentes*.py' -q

echo "== servicio"
mkdir -p "$HOME/.config/systemd/user" maquina_fija/agentes
sed "s#__REPO__#$REPO#g" entregables/vps/rumbo-agentes.service > "$HOME/.config/systemd/user/rumbo-agentes.service"
systemctl --user daemon-reload
systemctl --user enable rumbo-agentes
systemctl --user restart rumbo-agentes   # arranca, o retoma con lo nuevo si ya estaba andando
[ "$(loginctl show-user "$USER" -p Linger --value 2>/dev/null)" = yes ] || echo "Ojo: sin 'sudo loginctl enable-linger $USER' se corta al cerrar la sesión SSH."

cat <<EOF

Andando. Un país por vez, por rondas: lee, audita y deja lo aprobado en staging.
Ver:        PYTHONPATH=. .venv/bin/python -m rumbo_scraper.agentes estado
Panel:      $REPO/maquina_fija/agentes/panel.html
Pausar:     PYTHONPATH=. .venv/bin/python -m rumbo_scraper.agentes pausar     (seguir: reanudar)
Apagar:     systemctl --user disable --now rumbo-agentes
Prender IA: PYTHONPATH=. .venv/bin/python -m rumbo_scraper.agentes ia prender --adoptar && systemctl --user restart rumbo-agentes
EOF
