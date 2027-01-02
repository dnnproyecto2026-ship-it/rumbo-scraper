#!/bin/bash
# Run from the Mac: puts the load of the other countries' plans on the server (its scripts and the app's importer, never an .env).
set -euo pipefail
SRV=${SRV:?falta SRV}; C=$(cd "$(dirname "$0")/.." && pwd); APP=${APP:-$HOME/Desktop/Rumbo/database/scripts}
ssh -o BatchMode=yes $SRV 'mkdir -p ~/rumbo_trabajo/paises/app'
scp -q -o BatchMode=yes "$C/paises/exportar.sql" "$C/paises/control.sql" $SRV:rumbo_trabajo/paises/
scp -q -o BatchMode=yes "$C/auto/cargar_planes_paises.sh" "$C/auto/cargar_en_servidor.sh" $SRV:rumbo_trabajo/auto/
scp -q -o BatchMode=yes "$APP"/{importar_paises,importar_planes_paises,nombre_carrera,nombres_de_colegios}.py $SRV:rumbo_trabajo/paises/app/
