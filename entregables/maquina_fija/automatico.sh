#!/bin/bash
# The automatic cycle: four lines of work at the same time, all the time, each with its own log. Universities (plan readers, OCR, the
# search of each site, and Haiku only for what no reader could read), tertiary institutes (their province's designs) and
# postgraduates (degree, duration and plan from their own pages). Each line starts again as soon as it ends. It writes only the
# scraper's base; production is loaded by the cycle on the person's Mac, after verifying.
cd "$(dirname "$0")/../.." || exit 1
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
      $PY -m rumbo_scraper.database.planes_ia --limite 400 --paralelo 8 && $PY -m rumbo_scraper.database.planes_manuales data/planes_ia.csv --apply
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
linea_cursos() {
  # (Once a day: a course catalogue changes slowly, and each provider is a site to be read politely.)
  [ "$(cat maquina_fija/cursos_ultimo 2>/dev/null)" = "$(date +%F)" ] && return
  paso "proveedores de cursos, todos a la vez"; $PY -m rumbo_scraper.database.cursos_en_paralelo && date +%F > maquina_fija/cursos_ultimo
  paso "fin"
}
# Each line runs again as soon as it ends (the loop calls this every few minutes): a line still running is left alone,
# and a slow one does not hold the others. What keeps a site from being read twice in a row is each reader's own rule.
# A whole line that runs longer than its limit is stopped and warned of (maquina_fija/avisos.log): something in it hangs.
declare -A LIMITE=([universidades]=6h [terciarios]=3h [posgrados]=6h [cursos]=2h [vigilancia]=2h)
avisar() { printf '%s\t%s\t%s\t%s\n' "$(date '+%F %H:%M')" "$1" "línea completa" "$2" >> maquina_fija/avisos.log; }
lanzar() {
  local linea=$1
  ( flock -n 9 || exit 0
    timeout --kill-after=120 "${LIMITE[$linea]}" bash "$0" __linea "$linea" >> "maquina_fija/linea_$linea.log" 2>&1
    codigo=$?
    [ "$codigo" -eq 124 ] || [ "$codigo" -eq 137 ] && avisar "$linea" "no terminó en ${LIMITE[$linea]}: se cortó y vuelve a empezar"
  ) 9> "maquina_fija/linea_$linea.lock" &
}
# (Called as ``automatico.sh __linea NAME`` it runs that one line, so a limit can stop it.)
if [ "${1:-}" = "__linea" ]; then "linea_$2"; exit; fi
linea_vigilancia() {
  bash entregables/vps/vigilancia_sin_ia.sh
}
for l in universidades terciarios posgrados cursos vigilancia; do lanzar "$l"; done
