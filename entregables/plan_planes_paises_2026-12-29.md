# Plan: completar los planes de estudio de los otros países (2026-12-29)

## Dónde estamos (grado, pregrado y tecnicaturas, en la base del scraper)
| País | Con plan | Total | % |
|---|---|---|---|
| Uruguay | 327 | 467 | 70 |
| Chile | 1.862 | 5.656 | 33 |
| Paraguay | 492 | 1.493 | 33 |
| Bolivia | 379 | 1.376 | 28 |
| Perú | 345 | 2.581 | 13 |

El avance se mide siempre igual: carreras con al menos una materia confirmada en su documento oficial, sobre el total del registro.

**Entradas repetidas (detectado el 2026-12-29).** La base del scraper tiene 224 entradas repetidas de Uruguay: 216 son la primera
versión de la fila, sin título, de carreras que después se cargaron con título. Sin repetir, Uruguay tiene 219 carreras con plan sobre
313: el porcentaje no cambia, el total sí. La app no las muestra repetidas. Borrarlas necesita el sí del usuario.
En Chile no hay repetidas: 200 filas comparten nombre y sede, pero tienen otro título y casi siempre otra duración (son programas distintos).

## Orden de trabajo
1. **Destrabar lo que ya está leído.** Hay carreras en espera por unos pocos nombres que el verificador no pudo leer. Se coteja
   cada nombre contra su hoja y se le presenta al usuario una sola lista para aceptar. Primero Chile, después Paraguay y Perú.
2. **Cerrar lo empezado en Paraguay:** Caaguazú, Itapúa y Jesuita.
3. **Uruguay:** revisar una por una las carreras que faltan y dejar escrito por qué falta cada una.
4. **Chile:** las instituciones con más carreras sin plan cuyo sitio se puede leer, de mayor a menor.
5. **Paraguay:** el resto de las universidades con sitio propio legible.
6. **Perú y Bolivia:** las de más carreras sin plan; en Bolivia, retomar la UMSA, cuyas fuentes ya están ubicadas.
7. **Duraciones:** armar la lista de las que contradicen al plan oficial y presentarla antes de corregir nada.

## Qué se hace sin preguntar y qué no
- **Sin preguntar:** leer sitios oficiales que lo permiten, bajar mallas ya autorizadas, cargar lo que el verificador confirma entero.
- **Con un sí del usuario:** nombres que el verificador no lee, archivos en Google Drive u otros servicios externos, correcciones a
  datos ya publicados, cambios al control de calidad.
- **Nunca:** sitios que prohíben la lectura automática, saltar bloqueos, completar formularios con datos personales.

## Cuándo se da por cerrada una institución
Cada carrera suya queda con plan cargado o con el motivo anotado en `~/rumbo_trabajo/calidad/avance_paises.tsv`
(sin fuente, sitio que no se puede leer, espera de permiso, espera de nombres).

## Avance
- 2026-12-29: cargadas Ingeniería Comercial de Caaguazú y seis carreras chilenas (CENCO 4, CFT del Maule 1, CFT Los Ríos 1) que estaban
  frenadas solo por filas de titulación o práctica, que no se cargan como materias.
- 2026-12-29: 43 carreras listas a la espera de aceptar nombres ya cotejados a la vista (38 de Chile, 5 de Caaguazú):
  `entregables/borradores/nombres_a_aceptar_2026-12-29.txt`.
- 2026-12-29: aceptados esos nombres, cargadas las 43. Después, en Chile: Aconcagua 6, CENCO 4, Concepción 29, Aysén 8, Desarrollo 17
  y USACH 1. Finis Terrae (17) y Diego Portales (23), copiadas a mano de láminas que su lector descarta, quedaron en verificación.
- 2026-12-29: 11 carreras a la espera de 22 nombres ya cotejados a la vista (Aconcagua 3, Concepción 1, Aysén 2, USACH 5):
  `entregables/borradores/nombres_a_aceptar_2026-12-29_c.txt`.
- Al medir hay que sumar `paises_materias_alcance` (planes por sede o modalidad); sin eso el total da de menos.
- 2026-12-29 (tarde): cargadas Santo Tomás 33, CFT estatales 22, Playa Ancha 12, La Frontera 3, Mayor 2, CFT Antofagasta 1, además de
  Diego Portales, Alberto Hurtado y Antofagasta. Chile: 2.117 de 5.656 programas con plan; entre las regulares, 1.932 de 3.122.
- 2026-12-29: 22 carreras a la espera de nombres ya cotejados a la vista: `entregables/borradores/nombres_a_aceptar_2026-12-29_e.txt`.
  Los Leones sigue en verificación. Lo que sigue: INACAP, UNAB, Concepción a mano, UAI e IPLACEX.
- 2026-12-29 (noche): cargadas además Concepción, Adolfo Ibáñez, Los Leones, Andrés Bello, INACAP 13, Los Andes 10, Comercial de la
  Universidad de Chile, Alpes 5, EATRI 3, Tarapacá 4, UTEM 1 y varios institutos chicos. Chile: 2.219 de 5.656 programas con plan;
  entre las regulares, 2.034 de 3.122 (65%).
- 2026-12-29: 41 carreras a la espera de 151 nombres ya cotejados a la vista: `entregables/borradores/nombres_a_aceptar_2026-12-29_f.txt`.
- Uruguay, entradas repetidas: `entregables/borradores/uruguay_repetidas_2026-12-29.tsv`. 216 se pueden borrar sin perder nada; 7 tienen
  el único plan de su carrera y no se tocan hasta copiarlo a la entrada que queda.
- 2026-12-29: aceptadas las listas `_f` (41 carreras) y `_g` (Talca 2). Borradas las 223 entradas repetidas de Uruguay, con respaldo en
  `~/rumbo_trabajo/calidad/respaldos/`. Sumadas Construcción de la Central, Párvulos de la UCSC y Biología de la UMCE.
