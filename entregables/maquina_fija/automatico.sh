#!/bin/bash
# The automatic cycle: three lines of work at the same time, each with its own log. Universities (plan readers, OCR, the
# search of each site, and Haiku only for what no reader could read), tertiary institutes (their province's designs) and
# postgraduates (degree, duration and plan from their own pages). At most once every six hours. It writes only the
# scraper's base; production is loaded by the cycle on the person's Mac, after verifying.
cd "$(dirname "$0")/../.." || exit 1
ESTADO=maquina_fija/automatico_ultimo
ahora=$(date +%s)
if [ -f "$ESTADO" ] && [ $((ahora - $(cat "$ESTADO"))) -lt 21600 ]; then exit 0; fi
echo "$ahora" > "$ESTADO"
export PYTHONPATH=.
export PATH="$HOME/.local/bin:$PATH"
PY=.venv/bin/python
paso() { echo "=== $(date '+%F %H:%M') $1"; }

linea_universidades() {
  paso "lectores de código"; $PY -m rumbo_scraper.database.lectores_en_paralelo --paralelo 6 --apply
  paso "planes escaneados (OCR)"; $PY -m rumbo_scraper.database.lectores_en_paralelo --escaneados --paralelo 2 --apply
  if [ -s data/planes_ia_tareas.csv ]; then
    paso "búsqueda de documentos en los sitios"; $PY -m rumbo_scraper.database.descubrir_enlaces
    if command -v claude >/dev/null 2>&1; then
      paso "respaldo con Haiku (tope diario)"
      $PY -m rumbo_scraper.database.planes_ia --limite 90 --paralelo 8 && $PY -m rumbo_scraper.database.planes_manuales data/planes_ia.csv --apply
    fi
  fi
  paso "fin"
}
linea_terciarios() {
  paso "diseños provinciales"; $PY -m rumbo_scraper.database.planes_disenos --apply
  paso "fin"
}
linea_posgrados() {
  paso "datos de cada posgrado"; $PY -m rumbo_scraper.database.completar_posgrados && $PY -m rumbo_scraper.database.completar_posgrados --apply
  paso "planes de posgrado"; $PY -m rumbo_scraper.database.planes_posgrados && $PY -m rumbo_scraper.database.planes_posgrados --apply
  paso "fin"
}
linea_universidades >> maquina_fija/linea_universidades.log 2>&1 &
linea_terciarios >> maquina_fija/linea_terciarios.log 2>&1 &
linea_posgrados >> maquina_fija/linea_posgrados.log 2>&1 &
wait
