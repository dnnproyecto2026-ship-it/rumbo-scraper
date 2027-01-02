#!/bin/bash
# On the server: brings up the scraper database container and, if it has no data yet, restores the daily dump into it.
# DB (default scraper) and the files can be changed to rehearse the restore on a scratch database.
set -uo pipefail
DB=${DB:-scraper}; C=${C:-base_scraper-db-1}; DUMP=${DUMP:-$HOME/respaldo_scraper.dump}; ROLES=${ROLES:-$HOME/respaldo_roles.sql}
cd ~/base_scraper && docker compose up -d db
for i in $(seq 1 30); do docker exec $C pg_isready -U postgres >/dev/null 2>&1 && break; sleep 2; done
docker exec $C psql -U postgres -qAt -c "create database \"$DB\"" 2>/dev/null || true
if [ "$(docker exec $C psql -U postgres -d "$DB" -At -c "select to_regclass('public.universidades') is not null")" = t ]; then
  echo "la base $DB ya tiene datos: no se restaura"
else
  docker exec -i $C psql -U postgres -q < "$ROLES" 2>&1 | grep -v "already exists" || true
  docker exec -i $C pg_restore -U postgres -d "$DB" --no-owner --clean --if-exists < "$DUMP" 2>&1 | tail -3
  echo "restaurada: $(docker exec $C psql -U postgres -d "$DB" -At -c 'select count(*) from universidades') universidades"
fi
[ "$DB" = scraper ] && docker compose up -d
