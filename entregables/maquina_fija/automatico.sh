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

# Engines: each is a line of its own, with its own lock and its own short window, all at the same time (the VPS has 8 cores).
linea_uni_codigo() {
  paso "lectores de código"; $PY -m rumbo_scraper.database.lectores_en_paralelo --paralelo 4 --apply
  paso "fin"
}
linea_inst_univ() {
  paso "institutos universitarios"; $PY -m rumbo_scraper.database.lectores_en_paralelo --paralelo 3 --apply CEMIC IUNIR IB IUGNA IUSM IUCBC IUPFA IUPS IUCSB IUSE ESEADE
  paso "fin"
}
linea_uni_ocr() {
  paso "planes escaneados (OCR)"; nice -n 10 $PY -m rumbo_scraper.database.lectores_en_paralelo --escaneados --paralelo 2 --apply
  paso "fin"
}
linea_uni_haiku() {
  if [ -s data/planes_ia_tareas.csv ]; then
    paso "búsqueda de documentos en los sitios"; $PY -m rumbo_scraper.database.descubrir_enlaces
    if command -v claude >/dev/null 2>&1; then
      paso "respaldo con Haiku (tope diario)"
      $PY -m rumbo_scraper.database.planes_ia --limite 400 --paralelo 8 && $PY -m rumbo_scraper.database.planes_manuales data/planes_ia.csv --apply
    fi
  fi
  paso "fin"
}
linea_uni_enlaces() {
  if [ -s data/planes_ia_tareas.csv ]; then
    paso "seguir enlaces hasta el plan (dos saltos)"
    $PY -m rumbo_scraper.database.seguir_enlaces --limite 300 --paralelo 4 && $PY -m rumbo_scraper.database.planes_manuales data/planes_enlaces.csv --apply
  fi
  paso "fin"
}
linea_terciarios() {
  paso "diseños provinciales"; $PY -m rumbo_scraper.database.planes_disenos --apply
  paso "fin"
}
linea_pos_datos() {
  paso "datos de cada posgrado"; timeout 3300 $PY -m rumbo_scraper.database.completar_posgrados; $PY -m rumbo_scraper.database.completar_posgrados --apply
  paso "fin"
}
linea_pos_planes() {
  paso "planes de posgrado"; timeout 1800 $PY -m rumbo_scraper.database.planes_posgrados; $PY -m rumbo_scraper.database.planes_posgrados --apply
  paso "fin"
}
linea_academias() {
  [ "$(cat maquina_fija/academias_ultimo 2>/dev/null)" = "$(date +%F)" ] && return
  paso "academias de arte"; $PY -m rumbo_scraper.spiders.academias && date +%F > maquina_fija/academias_ultimo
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
declare -A LIMITE=([uni_codigo]=75m [inst_univ]=30m [uni_ocr]=100m [uni_haiku]=30m [uni_enlaces]=40m [terciarios]=30m [pos_datos]=75m [pos_planes]=40m [academias]=30m [cursos]=40m [vigilancia]=30m)
avisar() { printf '%s\t%s\t%s\t%s\n' "$(date '+%F %H:%M')" "$1" "línea completa" "$2" >> maquina_fija/avisos.log; }
lanzar() {
  local linea=$1
  ( flock -n 9 || exit 0
    timeout --kill-after=120 "${LIMITE[$linea]}" bash "$0" __linea "$linea" >> "maquina_fija/linea_$linea.log" 2>&1
    codigo=$?
    [ "$codigo" -eq 124 ] || [ "$codigo" -eq 137 ] && avisar "$linea" "no terminó en ${LIMITE[$linea]}: se cortó y vuelve a empezar"
  ) 9> "maquina_fija/linea_$linea.lock" &
}
linea_vigilancia() {
  bash entregables/vps/vigilancia_sin_ia.sh
}
# (Called as ``automatico.sh __linea NAME`` it runs that one line, so a limit can stop it.)
if [ "${1:-}" = "__linea" ]; then "linea_$2"; exit; fi
for l in uni_codigo inst_univ uni_ocr uni_haiku uni_enlaces terciarios pos_datos pos_planes academias cursos vigilancia; do lanzar "$l"; done
