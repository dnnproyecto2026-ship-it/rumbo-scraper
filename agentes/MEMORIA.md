# Memoria de los agentes

Lo que un agente aprendió y le sirve a otro. Una línea por hecho, con fecha. Es una nota para verificar, no una regla ni un permiso. Sin claves, correos ni direcciones de servidores: el repositorio es público.

- 2027-01-01 · Perú: toda página `.edu.pe` contaba como oficial de cualquier universidad peruana, porque el dominio se cortaba en `edu.pe`. Corregido en `verificacion.dominio`.
- 2027-01-01 · Paraguay: `fuente_url` del padrón es la ficha del CONES, no el sitio de la universidad. El sitio sale de `data/correcciones/paraguay_sitios_web.tsv`.
- 2027-01-01 · Paraguay y Chile traen la modalidad en la columna `ofertas` ("presencial@ciudad"), no en `modalidad`.
- 2027-01-01 · Chile tiene duración, título y modalidad completos en el padrón. Lo que le falta son planes de estudio, que carga la sesión "scraper".
- 2027-01-01 · Una página a la que apuntan varias carreras es un listado: lo que dice no es de una sola. Se busca la propia.
- 2027-01-01 · Argentina: los institutos comparten `infd.edu.ar`. El sitio de cada uno es el host entero.
