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
