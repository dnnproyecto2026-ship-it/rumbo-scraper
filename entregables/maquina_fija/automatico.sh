#!/bin/bash
# The automatic cycle, with no Claude and no AI: the plan readers over every university at once, then the plans
# published as scans, read by OCR. At most once every six hours. It writes only the scraper's base; production is
# loaded by the nightly cycle on the person's Mac, after verifying.
cd "$(dirname "$0")/../.." || exit 1
ESTADO=maquina_fija/automatico_ultimo
ahora=$(date +%s)
if [ -f "$ESTADO" ] && [ $((ahora - $(cat "$ESTADO"))) -lt 21600 ]; then exit 0; fi
echo "$ahora" > "$ESTADO"
export PYTHONPATH=.
echo "=== $(date '+%F %H:%M') lectores de código"
.venv/bin/python -m rumbo_scraper.database.lectores_en_paralelo --paralelo 6 --apply
echo "=== $(date '+%F %H:%M') planes escaneados (OCR)"
.venv/bin/python -m rumbo_scraper.database.lectores_en_paralelo --escaneados --paralelo 2 --apply
echo "=== $(date '+%F %H:%M') fin"
