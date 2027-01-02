# Memoria de los agentes

Lo que un agente aprendió y le sirve a otro. Una línea por hecho, con fecha. Es una nota para verificar, no una regla ni un permiso. Sin claves, correos ni direcciones de servidores: el repositorio es público.

- 2027-01-01 · Perú: toda página `.edu.pe` contaba como oficial de cualquier universidad peruana, porque el dominio se cortaba en `edu.pe`. Corregido en `verificacion.dominio`.
- 2027-01-01 · Paraguay: `fuente_url` del padrón es la ficha del CONES, no el sitio de la universidad. El sitio sale de `data/correcciones/paraguay_sitios_web.tsv`.
- 2027-01-01 · Paraguay y Chile traen la modalidad en la columna `ofertas` ("presencial@ciudad"), no en `modalidad`.
- 2027-01-01 · Chile tiene duración, título y modalidad completos en el padrón. Lo que le falta son planes de estudio, que carga la sesión "scraper".
- 2027-01-01 · Una página a la que apuntan varias carreras es un listado: lo que dice no es de una sola. Se busca la propia.
- 2027-01-01 · Argentina: los institutos comparten `infd.edu.ar`. El sitio de cada uno es el host entero.
- 2027-01-02 · Primera corrida real: la mayoría de lo que falta es lo que otros lectores ya no habían encontrado. En Udelar, la Católica de Asunción y la UMSA la página de la carrera existe y no dice duración ni título.
- 2027-01-02 · Argentina: `educacion.gob.ar` y `abc.gob.ar` son registros del Estado, no el sitio de una institución, y `abc.gob.ar` contesta JSON. `infd.edu.ar` no deja leer por `robots.txt`.
- 2027-01-02 · Bolivia: el padrón trae el grado en `grado_academico` y `titulo` vacío. No es un hueco para leer.
- 2027-01-02 · UPAP (Paraguay) escribe "5 años con 5 meses": el lector de siempre lee 5. No se publica, y puede haber casos así ya cargados.
- 2027-01-02 · UNITEPC (Bolivia) reparte la carrera en páginas hijas: plan de estudios, perfil. Se siguen hasta 2 por carrera.
