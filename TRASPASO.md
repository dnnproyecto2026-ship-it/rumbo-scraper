> Este archivo junta los traspasos de dos sesiones que trabajan en paralelo: primero la que carga los planes de estudio (sesión "scraper"), después el chat de calidad de datos.

# Traspaso: planes de estudio y catálogo de países

Estado al 1 de enero de 2027, 21:30 (hora argentina). Lo escribe la sesión que carga los planes de Chile, Uruguay, Perú, Bolivia y Paraguay y cuida la calidad de esos datos. El repositorio es público: acá no hay claves, direcciones de servidores ni correos.

## Qué hace esta sesión

1. Busca en sitios oficiales el plan de materias de cada carrera sin plan. Lee `robots.txt` antes y no saltea bloqueos ni formularios.
2. Lo pasa a una tabla con un lector por universidad (`rumbo_scraper/paises/mallas_*.py`; los terminados en `_a_mano` son transcripciones).
3. Verifica cada materia contra su documento y carga solo lo confirmado (`rumbo_scraper/paises/planes.py`).
4. Una pasada automática lleva los planes nuevos a la app, únicamente a ofertas que no tienen plan.
5. Corrige duraciones, títulos, áreas, repetidas y ofertas cerradas. Toda escritura de ese tipo en producción lleva respaldo, ensayo y aprobación del usuario.

Uso del cargador. Sin `--aplicar` es una prueba en seco:

```bash
export RUMBO_SERVIDOR=...   # equipo donde está la base del scraper
python -m rumbo_scraper.paises.planes cargar ARCHIVO.tsv --espera ESPERA.tsv
python -m rumbo_scraper.paises.planes cargar ARCHIVO.tsv --aceptados NOMBRES.txt --aplicar
```

## Cobertura

Ofertas publicadas en la app que tienen plan de materias:

| País | Publicadas | Con plan | % |
|---|---:|---:|---:|
| Argentina | 16.971 | 12.301 | 72 |
| Uruguay | 775 | 430 | 55 |
| Chile | 9.549 | 4.436 | 46 |
| Perú | 14.073 | 4.612 | 33 |
| Bolivia | 2.147 | 527 | 25 |
| Paraguay | 4.785 | 983 | 21 |

Al medir en la base del scraper hay que sumar dos tablas: `paises_materias` y `paises_materias_alcance` (planes de una sola sede o modalidad). Mirar solo la primera hace parecer sin plan a carreras que sí lo tienen.

## Qué está corriendo

- **Pasada automática a la app**: en el servidor, cada 30 minutos. Si no hay planes nuevos termina en segundos; eso es normal.
- **Tareas programadas en la Mac**:
  - `rumbo-paises-planes`, cada 3 horas: planes de los cinco países.
  - `rumbo-posgrado-universidades`, cada 3 horas: posgrados de Argentina.
  - `rumbo-terciarios-diario`, 3 veces por día: terciarios de Argentina.
  - `rumbo-paises-diario` está **pausada** por decisión del usuario; no reactivarla.
- **Respaldo de la base** de la Mac al servidor: lleva más de 16 horas corriendo. No lo inició esta sesión y no se tocó. Conviene revisar si quedó trabado.
- **Otra sesión** trabaja en paralelo sobre enlaces oficiales, duraciones y títulos. Varias comparten la misma carpeta: commitear solo archivos propios.

## Último trabajo (Uruguay)

- 8 planes nuevos en la base: 6 posgrados de ORT (Creatividad ×2, Moda ×2, Dirección de Comunicación, Experiencia de Usuario) y 2 de CLAEH (Didáctica de la Educación Superior).
- Esos 8, más Diabetología y Fisioterapia Traumatológica de la Universidad Católica, **todavía no se confirmaron en la app**: falta ver la próxima pasada.
- 44 ofertas que ya no figuran en los sitios, archivadas con aprobación y respaldo: 32 de la Católica, 3 de CLAEH y 9 de Montevideo. Lista en `data/correcciones/uruguay_no_vigentes_archivadas_2027-01-01.tsv`.

## Qué falta

**Uruguay**
- Universidad de la República: 220 ofertas sin plan (55 de grado o pregrado, 165 de posgrado). La mayoría ya se leyó y no publica lista fija de materias. Quedan Psicología (el sitio no responde) y Agronomía (pide pocas descargas por hora, de 0 a 9 h).
- Católica: Medicina publica solo 3 de sus 6 años. Hay unas 12 carreras de grado y pregrado que no aparecen en su listado actual (Gestión Logística, Recreación Educativa, Seguridad y Salud Ocupacional, Farmacia, entre otras). Falta confirmarlo y, si corresponde, pedir el sí para archivarlas.
- ORT: Ingeniería y Diseño rechazan la lectura automática. Hay una carta lista para que la mande el usuario.

**Otros países**: en volumen faltan sobre todo Perú y Chile; en porcentaje, Paraguay y Bolivia. El usuario pidió priorizar Chile y Uruguay. Los `data/paises/planes_en_espera_*.tsv` son materias que el verificador no pudo leer: entran solo si el usuario acepta los nombres. Algunos ya se resolvieron; comparar contra la base antes de reutilizarlos.

**Decisiones que esperan al usuario**
- `entregables/borradores/duraciones_a_revisar_2026-12-29.tsv`: 107 duraciones; no corregir nada antes de su revisión.
- Producción Más Limpia y Derecho de la Empresa (Montevideo), y 4 posgrados viejos de la Católica: si se archivan.
- 2 ofertas en revisión de la Universidad Técnica de Oruro y 2 carreras uruguayas con nivel dudoso.
- Blas Pascal: no cargar más hasta revisar su modalidad.

## Problemas encontrados

- **La historia local y la de GitHub están separadas**: al preparar esta rama, el `main` local tenía 549 commits que no están en GitHub, y GitHub 249 que no están en el local. Por eso esta rama es un solo commit sobre `origin/main`, sin la historia local. Unir ambas queda pendiente.
- **Ocho archivos de datos chocaban**. En los cinco de Bolivia y Uruguay quedó la versión de esta sesión; en `ofertas_para_titulados_archivadas.tsv`, `paraguay_sitios_web.tsv` y `titulos_borrados.tsv`, la de GitHub. Revisarlos antes de unir con `main`.
- **Dirección del servidor en el código**: 6 archivos la traían escrita. En esta rama se lee de las variables `RUMBO_SERVIDOR` o `SRV`; sin ellas, los programas no conectan. El `main` local todavía la tiene: no subirlo tal cual.
- Muchos sitios prohíben o bloquean la lectura automática (robots, error 403, folletos detrás de formularios). No se saltean.
- Google Drive, SharePoint y CDN externos no están autorizados en general; solo archivos puntuales que aprobó el usuario.
- Varias universidades publican áreas y créditos en lugar de materias, o una lista distinta por sede u orientación. Un plan parcial no se carga como completo.
- En Uruguay, "Obs" al final de un nombre significa programa obsoleto según el Ministerio; no es parte del nombre.
- Pruebas de países: 4 fallan en esta rama y también en la carpeta local: 3 de `test_paises_mallas_ipp_unach` y 1 de `test_mallas_unslp_utb_unicen` (Utb). Sin corregir.
- Los lectores necesitan `data/vocabulario_materias.txt`, que nunca se había subido; está incluido acá.

## Qué no está en esta rama

- Cartas a universidades sin enviar, documentos descargados, cachés, respaldos y archivos sin commitear de otras sesiones.
- Cambios del repositorio de la app: los importadores `importar_paises.py` e `importar_planes_paises.py` viven allá. `importar_planes_paises.py` todavía no está commiteado en ese repositorio.

## Reglas a mantener

- No escribir en producción fuera de la pasada automática sin un sí explícito del usuario.
- No agregar excepciones al control de calidad ni sitios "oficiales" nuevos sin su aprobación.
- Registrar cada institución trabajada en el registro de avance, para no repetir las que no tienen fuente.

---

# Traspaso: chat de calidad de datos

Fecha: 1/1/2027. Esta rama sale de `main` e incluye el plan de trabajo, que no estaba subido. No cambia código.

## Qué hace este chat

Mejora los datos que ya están publicados en la app. Cada valor se comprueba contra una fuente oficial: la página de la carrera, un catálogo de la universidad o un registro del ministerio. El trabajo es:

- Completar campos vacíos de las ofertas: enlace oficial, título, duración y coordenadas de la sede.
- Corregir errores claros que la fuente oficial contradice, por ejemplo una duración distinta de la que publica la página.
- Proponer al usuario lo que exige su sí: archivar, despublicar o pisar un valor que la fuente no contradice claramente.

Cada tanda cargada queda en una lista `data/correcciones/<país>_<institución>_<tipo>.tsv`. La lista tiene una fila por oferta con el valor cargado y la fuente. El importador de la sesión "scraper" lee estas listas para no pisar lo corregido.

El plan largo y lo hecho día por día están en `entregables/plan_largo_calidad_2026-12-30.md`.

### Reglas que sigo

- Nunca se inventan datos.
- No se usan LLM para producir datos.
- No se esquivan bloqueos (error 403, CAPTCHA, certificados).
- Duraciones: solo años enteros o medios años.
  - Los meses cuentan solo si son múltiplo de 6.
  - "N semestres" se divide por 2.
  - No se cargan rangos, máximos ni valores que suman algo aparte ("+ tesis", "4 años 8 meses").
- No se cargan títulos abreviados ("Lic. en …") ni cortados.
- Se completan solo campos vacíos.
  - Un valor cargado se pisa solo si la fuente oficial lo contradice, y la corrección va a una lista `*_duraciones_corregidas.tsv`.
- Archivar, despublicar o borrar necesita el sí explícito del usuario. Correr `importar_paises.py --publicar` también.
- El repositorio es público: no se suben claves, direcciones de servidores ni SQL.

## Qué está corriendo ahora

Ninguna tarea en marcha.

- **Universidad Nacional de San Agustín (Arequipa).** Ya terminó la lectura de sus 109 páginas de posgrado (`posgrado.unsa.edu.pe/escuela/…`), guardadas en una carpeta temporal de esta máquina.
  - Todavía no se cargó nada.
  - El siguiente paso es cruzarlas por nombre y modalidad con las 239 ofertas de posgrado sin enlace y cargar solo los enlaces vacíos.

## Qué se hizo en este tramo (ya en `main`)

- **Paraguay.** Enlace, título y duración desde la página de cada carrera:
  - UDS, San Carlos, Privada del Este, UTIC, Americana, Columbia, Uninorte, Nordeste y Autónoma de Asunción.
  - Cobertura: enlace 28,8 %, título 29,1 %, duración 24,3 %.
- **Perú, enlaces de posgrado:**
  - Continental 147, Wiener 99, César Vallejo 75, Pedro Ruiz Gallo 42 (también 36 duraciones), San Luis Gonzaga 28, Católica 25.
  - Grado de la Privada de Tacna, 14.
  - Antes de esto: UPC, USMP virtual, UCSM, UPeCEN, Cayetano, San Marcos, Nacional de Trujillo y Antenor Orrego.
- **Perú, duraciones corregidas contra la página oficial:**
  - Wiener: 7 maestrías a distancia de 1,5 a 1 año ("Duración: 12 meses").
  - San Marcos: 2.
  - Cayetano: 11.
  - UCSM: 16.
- **Importador.** El usuario aprobó que las listas `data/correcciones/paraguay_*.tsv` ganen sobre el CONES en título y duración.
  - La sesión del scraper hizo el cambio.
  - Lo verifiqué leyendo las 38 listas: todos los encabezados tienen columnas que el importador reconoce, y protegen 1.240 títulos y 1.002 duraciones.

## Qué falta

1. **San Agustín (UNSA).** Cruzar las páginas ya bajadas y cargar los enlaces.
2. **Villarreal.** Tiene 244 posgrados sin enlace; su escuela de posgrado está en `unfv.edu.pe/eupg/`.
3. **Perú, resto de posgrados sin enlace:**
   - San Martín de Porres: falta la parte presencial; las facultades bloquean la consulta.
   - Piura, Peruana Unión, San Antonio Abad del Cusco, Altiplano, Científica del Sur, UDEP, UPN, Callao, USIL y UNI.
4. **Paraguay.** UNA y Católica siguen siendo lo más grande sin datos. Itapúa y la Autónoma de Encarnación bloquean la consulta (403).
5. **Coordenadas de sedes** desde la dirección de cada institución, con Nominatim a un pedido por segundo. Solo se acepta un punto preciso y dentro de la ciudad de la sede.
6. **Esperan el sí del usuario:**
   - Candidatos a archivar del registro de la UCU.
   - 21 enlaces rotos de Argentina.
   - 144 ofertas de la provincia de Buenos Aires ausentes de la fuente.
   - 221 carreras de Bolivia sin ofertas.
   - Correr `importar_paises.py --publicar`.

## Problemas encontrados

- **Cruces que no coinciden.**
  - *Modalidades distintas entre la fuente y el sitio.* En la César Vallejo el sitio da casi todo como semipresencial y nuestras ofertas figuran como presenciales o a distancia. No se cruzan modalidades, así que quedan unas 400 sin enlace.
  - *Nombres distintos entre la fuente y el sitio.* En la Católica (CENTRUM, segundas especialidades) y en la Continental muchos programas tienen otro nombre en el sitio. No se cruzan por parecido, solo por nombre exacto.
- **Sitios difíciles de leer.**
  - *Sitios hechos en JavaScript.* Pedro Ruiz Gallo, UCSM y otros solo se leen con el navegador integrado o con su API pública. Ejemplo: `epgunprg.edu.pe/api-admision/programas-landing`.
  - *Sitios que bloquean.* USMP (facultades), Itapúa y la Autónoma de Encarnación devuelven 403. No se esquiva.
- **Datos que no alcanzan para cargar.**
  - *Duraciones en horas o con agregados.* Continental y Americana dan la duración en horas académicas o con "+ Trabajo Final", así que no se cargan.
  - *Listados de UDS corridos.* En el listado general de la UDS, los enlaces estaban corridos una carrera respecto de los nombres. Se tomó todo de cada página de detalle.
- **UTIC, robots.txt.** La sesión del scraper lo tenía anotado como un sitio que no se lee. Hoy su robots.txt solo trae el texto explicativo, sin ninguna señal ni línea `Disallow`, así que no restringe nada. Se guardaron solo enlace, título y duración.
- **Checkout local atrasado.** `~/rumbo-scraper` en `main` está unos 240 commits detrás de `origin/main`, y otras sesiones dejan ahí archivos sin commitear. Por eso las listas se suben desde una copia aparte creada desde `origin/main`, y en el checkout local figuran sin seguimiento.

## Cómo seguir

- **Lectura:** consultas de solo lectura a la base de la app.
- **Escritura:** un archivo SQL temporal por tanda, que solo completa campos vacíos de ofertas publicadas. Ese archivo no va al repositorio.
- **Subida:** la lista de la tanda se sube a `main` desde una copia de `origin/main`.
- **Aviso:** cada corrección se informa a la sesión "scraper" para que el importador la conserve.
