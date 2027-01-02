#!/bin/bash
# Areas and Holland profiles of every grado/pregrado career, once per pass (it was after each batch: the same 3,100 careers 40 times).
S=$HOME/rumbo_trabajo/noche
cd ~/rumbo_prod/database/scripts
set -a; . ~/rumbo_prod/.env; set +a
export PGOPTIONS="-c statement_timeout=600000"
. $S/pg_env.sh
psqlq() { psql -X -q -v ON_ERROR_STOP=1 "$@"; }
psqlq -A -t -F $'\t' -c "select slug, nombre from carreras where nivel in ('grado', 'pregrado') order by slug" > $S/2_carreras.tsv && python3 clasificar_areas.py < $S/2_carreras.tsv > $S/2_areas.sql 2> $S/2_areas.log && psqlq -f $S/2_areas.sql >/dev/null && tail -1 $S/2_areas.log
psqlq -A -t -F $'\t' -c "select c.slug, c.nombre, coalesce(a.slug, '') from carreras c left join carreras_areas ca on ca.carrera_id = c.id and ca.principal left join areas_conocimiento a on a.id = ca.area_id where c.nivel in ('grado', 'pregrado') order by c.slug" > $S/3_carreras.tsv && python3 clasificar_holland.py < $S/3_carreras.tsv > $S/3_holland.sql 2> $S/3_holland.log && psqlq -f $S/3_holland.sql >/dev/null && tail -1 $S/3_holland.log
