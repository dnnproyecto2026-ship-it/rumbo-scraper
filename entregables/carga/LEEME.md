# Carga a producción: copia versionada de los scripts del ciclo

Estos archivos viven en la Mac en `~/rumbo_trabajo/{auto,noche,calidad}` (fuera de git). Esta es su copia versionada, tomada el
2026-12-22 sin cambios, para que no se pierdan y como base del traslado de la carga al VPS.
Ver la memoria del proyecto `carga-en-el-vps-migracion`.

- `auto/cuando_se_pueda.sh`: lo corre launchd (`ar.rumbo.scraper.plist`) cada 30 min; foto del día y carga cada 3 h.
- `auto/ciclo_noche.sh`: trae datos, exporta la base del scraper, fusiona el catálogo, verifica, filtra, controla y carga por lotes.
- `noche/`: carga de un lote (en seco con control de calidad, luego real), congelado de carreras, clasificación.
- `calidad/control_entrada.py`: control de lo que entra.

Para correr en el VPS hay que cambiar (pendiente): `osascript` (avisos), `caffeinate`, `nc -G`, `date -v`, la copia por rsync desde el
servidor, `en_la_nueva.py` (claves NUEVA_*) y `psql` (el VPS lo corre por docker). Credenciales de producción: nunca el `.env` de la
app; solo el rol acotado `rumbo_carga`.

## Reinstalar el servidor desde cero
`bash entregables/carga/vps/reinstalar_vps.sh usuario@servidor-nuevo` (Ubuntu 24.04, con tu clave SSH y sudo; pide la contraseña de sudo).
Trae todo de la Mac: el código (HEAD de este repo), la base del scraper (Postgres+PostgREST) desde el respaldo diario, las claves,
el ciclo de carga y su estado. La Mac hace el respaldo una vez por día (`enviar_al_servidor.sh respaldo`, en `~/rumbo_respaldos`, los últimos 7).
Probado: el respaldo y la restauración de la base (en una base de prueba, 1649 universidades iguales). NO probado en un servidor nuevo.
Queda a mano: iniciar sesión en Claude Code en el servidor y avisarle a la Mac la dirección nueva (`RUMBO_SERVIDOR`).
