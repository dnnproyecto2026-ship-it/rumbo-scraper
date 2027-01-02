# Plan: Chile, Uruguay, Perú y Bolivia en paralelo con Argentina

## Idea central
Cada país se hace en dos pasadas, igual que Argentina:
1. **Registro oficial primero** (lista cerrada de instituciones y de programas, casi siempre descargable): da la cobertura.
2. **Sitio de cada institución después** (plan de estudios, duración, título): da el detalle, con el mismo control de
   calidad que Argentina (cada materia debe aparecer literal en la fuente).

## Fuentes por país (a confirmar una por una antes de bajar nada)
| País | Instituciones | Programas y planes | Dificultad |
|---|---|---|---|
| Chile | Mineduc / CNA (acreditación) | Mifuturo.cl publica bases abiertas de oferta académica (CSV/XLSX) y el SIES las estadísticas | baja: casi todo es descarga, poco scraping |
| Uruguay | MEC (directorio de instituciones terciarias; ya hay un PDF en `data/paises/uruguay/universidades.pdf`), UdelaR, UTEC, ANEP | guías de carreras de cada institución | media: pocas instituciones, planes en PDF |
| Perú | SUNEDU (universidades licenciadas), Minedu (institutos y escuelas superiores) | portales de cada universidad; SUNEDU lista programas | media: muchas instituciones, plan casi siempre en PDF |
| Bolivia | Ministerio de Educación, CEUB (sistema público) y universidades privadas | sitio de cada universidad | alta: poca apertura de datos, hay que ir institución por institución |

## Lo que hay que construir (una sola vez, sirve a los cuatro)
1. **Campo `pais`** en la base del scraper (la sede ya lo trae en el contrato). No se toca producción hasta que haya datos
   verificados.
2. **Una carpeta por país** (`rumbo_scraper/paises/<pais>/`) con: lector del registro, normalizador de títulos y
   duraciones (Chile cuenta en semestres, Perú en ciclos, Bolivia en semestres o años, Uruguay en años o semestres) y el
   vocabulario de niveles (pregrado, grado, posgrado equivalentes).
3. **El mismo verificador** (nombre literal en la fuente, OCR para escaneos) y el mismo cargador con lotes y control de
   calidad.
4. **Motores en el VPS**: una línea por país en el lanzador (`MAXIMO` hoy es 3 líneas; con 4 países hay que subir a 8
   núcleos o rotar). Cada motor: cola de instituciones, pausa honesta entre pedidos, `robots.txt`, User-Agent propio.
5. **Tarea programada por país** (como `rumbo-terciarios-diario`) y una línea por corrida en el avance.

## Orden
1. Chile (descarga abierta: la cobertura sale en días).
2. Uruguay (pocas instituciones; el PDF del MEC ya está).
3. Perú (SUNEDU, después institutos).
4. Bolivia (la más manual).

## Permisos que hacen falta (los da el usuario)
Bajar archivos de los sitios oficiales de cada país (`.gob.cl`, `.gub.uy`, `.gob.pe`, `.gob.bo` y las páginas de cada
institución), igual que se hizo con `.gob.ar` e `infd.edu.ar`.

## Fuentes confirmadas (2026-12-25, solo lectura de páginas; todavía no se bajó ningún archivo)
- **Perú, programas por sede de las universidades licenciadas:** SUNEDU en la Plataforma Nacional de Datos Abiertos,
  `datosabiertos.gob.pe/dataset/sunedu-programas-académicos-noviembre-2026` (planilla XLS con diccionario y metadatos en PDF,
  licencia ODC-BY, actualizada el 2026-11-30). La lista de universidades licenciadas con fecha, resolución, departamento
  y tipo de gestión está en `sunedu.gob.pe/lista-de-universidades-licenciadas/`.
- **Chile, oferta académica 2026:** `mifuturo.cl` (SIES, Subsecretaría de Educación Superior) con más de 10.000 programas
  y sus requisitos; las bases descargables del SIES (oferta, matrícula, titulados, aranceles) cuelgan de ese portal y
  `datosabiertos.mineduc.cl` tiene las del Centro de Estudios. Falta ubicar el archivo exacto de oferta.
- **Uruguay:** el PDF del MEC ya está en `data/paises/uruguay/universidades.pdf`.
- **Bolivia:** sin registro abierto hallado todavía.

---
# Plan de ejecución (2026-12-25)

Meta del trimestre: los cuatro países con **cobertura de instituciones y programas** (Q1 del plan general) y, para cada
programa, **duración, título y plan de materias** donde la fuente lo permita. Argentina sigue en paralelo con sus tareas.

## Fase 0 · Base común (1 a 2 días, una sola vez)
| Tarea | Resultado | Cierre |
|---|---|---|
| Campo `pais` en la base del scraper (`ARG` por defecto) y en el contrato de carga | las ofertas de cada país conviven sin pisarse | las 1.649 universidades siguen en ARG, 0 cambios en producción |
| Carpeta `rumbo_scraper/paises/<pais>/` y `data/paises/<pais>/` | un lector y un normalizador por país | la estructura existe para los 4 |
| Tabla de equivalencias de nivel y duración (semestre, ciclo, año) | duración en años y nivel (pregrado, grado, posgrado) comparable | prueba con 10 casos por país |
| Cargador por país en la cola del VPS (una línea más en el lanzador) | corre sin tocar las de Argentina | `MAXIMO` revisado con la carga real de CPU |

## Fase 1 · Perú (la fuente más limpia)
1. Bajar la planilla de programas de SUNEDU y su diccionario; leerla con un lector propio (una fila = un programa por sede).
2. Cruzar con la lista de universidades licenciadas (nombre, departamento, tipo de gestión) para crear las instituciones.
3. Normalizar nivel (pregrado, maestría, doctorado, segunda especialidad) y duración (ciclos a años).
4. Cargar a la base del scraper; revisar 30 filas al azar contra la fuente.
5. Planes de materias: sitio de cada universidad, empezando por las 20 con más programas.
Cierre: 100% de universidades licenciadas y de sus programas; plan de materias en el 40% de los programas de grado.

## Fase 2 · Chile
1. Ubicar y bajar la base de oferta académica del SIES (mifuturo.cl) y la de instituciones.
2. Lector del archivo (código de institución y de carrera del SIES como clave).
3. Normalizar niveles (técnico de nivel superior, profesional, licenciatura, magíster, doctorado) y duración en semestres.
4. Cargar; revisar 30 filas al azar.
5. Planes de materias: sitio de cada universidad, empezando por las 20 con más programas.
Cierre: más del 95% de los más de 10.000 programas; plan de materias en el 40% de los de grado.

## Fase 3 · Uruguay
1. Leer `data/paises/uruguay/universidades.pdf` (MEC) y listar las instituciones con sus carreras.
2. UdelaR, UTEC, UCU, ORT y UM: sitio de cada una para programas, duración y plan.
Cierre: 100% de las instituciones reconocidas por el MEC; plan en el 60% de las carreras de grado.

## Fase 4 · Bolivia
1. Armar la lista de instituciones desde el Ministerio de Educación, el CEUB y las privadas con sitio propio.
2. Programas y planes institución por institución (la más manual).
Cierre: las 60 universidades más grandes con programas; plan en el 30% de las carreras de grado.

## Cómo corre sola (igual que Argentina)
- Una tarea programada por país, 1 vez por día, que toma el siguiente paso de su fase y deja una línea en
  `~/rumbo_trabajo/calidad/avance_paises.tsv` (fecha, país, paso, filas, estado, nota).
- Los pedidos que no puede resolver van a `~/rumbo_trabajo/calidad/pendientes_de_permiso.md`.
- La carga a producción sigue siendo del VPS, con el mismo control de calidad por lote. A producción solo suben programas
  con país, nivel y duración presentes; nada con campos vacíos.
- Seguimiento: el tablero semanal de calidad suma una fila por país.

## Reglas que no cambian
Nombre de materia literal en la fuente, User-Agent propio, pausa honesta entre pedidos, `robots.txt`, nada de saltar
protecciones anti-bot, nada de datos personales (si un archivo trae padrones con nombres o documentos, se borra y no se usa).

## Qué falta del lado del usuario
Un solo sí: descargar archivos de los sitios oficiales de los cuatro países (`.gob.cl`, `.gub.uy`, `.gob.pe`, `.gob.bo`,
`mifuturo.cl` y las páginas de cada institución), con los límites del permiso actual (solo el archivo del plan o del listado,
menos de 50 MB, nada de Drive ni sitios de terceros). Sin ese sí las fases solo pueden leer páginas.

---
# Cómo está organizada la base (2026-12-25)
Base `scraper` del VPS (Postgres en Docker). Todo lo de afuera vive en tablas propias, nunca mezclado con Argentina:
- `paises`: un registro por país (código ISO de 3 letras, nombre, moneda, cómo cuenta la duración la fuente, organismo que la
  publica) y `en_la_app`: **false** hasta que el usuario decida subir ese país a producción (hoy solo Argentina).
- `paises_instituciones` y `paises_programas`: cada fila lleva `pais` con clave foránea a `paises`; cada tabla y columna
  importante tiene comentario en la base.
- Vistas para leer sin pensar: `v_instituciones_exterior`, `v_programas_exterior` (con el nombre del país y de la institución),
  `v_instituciones_todas` (Argentina y los otros países juntos, Argentina calculada desde `universidades` sin tocarla) y
  `v_resumen_paises` (instituciones, programas, duración y plan por país).
- El exportador a producción lee una lista fija de tablas de Argentina (`exportar_catalogo.py`) y no incluye ninguna de estas.

## Paraguay (sumado el 2026-12-28)
- **Registro:** CONES, Registro Nacional de Ofertas Académicas (una página por institución). Lector `rumbo_scraper/paises/paraguay.py`.
- **Cargado en la base del scraper:** 96 instituciones y 3.388 programas (1.488 de grado, 38 tecnicaturas, 1.792 posgrados, 70 diplomados).
  Quedaron fuera 478 filas que las instituciones declaran inactivas y 104 trámites o posgrados sin nivel claro.
- **El registro no trae** duración ni título: salen del sitio de cada universidad, junto con el plan de materias.
- **Para volver a cargarlo:** `cargar.sql('.', 'PRY')`, que no toca los otros países.
- **Falta:** publicarlo en la app (importador y sus ciudades) y los planes por universidad, empezando por las de más carreras de grado.
