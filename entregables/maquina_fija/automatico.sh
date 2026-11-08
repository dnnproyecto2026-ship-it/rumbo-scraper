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
export PATH="$HOME/.local/bin:$PATH"
echo "=== $(date '+%F %H:%M') lectores de código"
.venv/bin/python -m rumbo_scraper.database.lectores_en_paralelo --paralelo 6 --apply
echo "=== $(date '+%F %H:%M') planes escaneados (OCR)"
.venv/bin/python -m rumbo_scraper.database.lectores_en_paralelo --escaneados --paralelo 2 --apply
# What no reader could read: Haiku proposes the subjects (a cap of careers a day keeps the credits), and a plan is
# taken only if every name is written in the document (planes_manuales checks it).
# First where each pending career's plan is, found in its university's own site (media library and sitemap), with code only.
if [ -s data/planes_ia_tareas.csv ]; then
  echo "=== $(date '+%F %H:%M') búsqueda de documentos en los sitios"
  .venv/bin/python -m rumbo_scraper.database.descubrir_enlaces
fi
if command -v claude >/dev/null 2>&1 && [ -s data/planes_ia_tareas.csv ]; then
  echo "=== $(date '+%F %H:%M') respaldo con Haiku (tope diario)"
  .venv/bin/python -m rumbo_scraper.database.planes_ia --limite 40 --paralelo 4 \
    && .venv/bin/python -m rumbo_scraper.database.planes_manuales data/planes_ia.csv --apply
fi
echo "=== $(date '+%F %H:%M') fin"
