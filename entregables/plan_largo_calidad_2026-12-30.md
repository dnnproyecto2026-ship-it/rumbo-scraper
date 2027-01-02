# Plan largo de calidad de datos (desde el 30/12/2026)

Este plan reemplaza el ir proponiendo tramos uno por uno. Lo sigo de corrido. Aviso solo lo que exige un sí y lo que sale mal.

## Punto de partida (30/12)

| País | Ofertas publicadas | Con página oficial | Con duración | Con título | Sedes con coordenadas |
|---|---|---|---|---|---|
| Argentina | 16.960 | 100 % | 85 % | 90 % | 2.256 de 2.766 |
| Perú | 14.073 | 0 % | 88 % | 100 % | 0 de 289 |
| Chile | 11.597 | 0 % | 100 % | 96 % | 0 de 375 |
| Paraguay | 4.785 | 4 % | 7 % | 9 % | 0 de 419 |
| Bolivia | 2.140 | 0 % | 98 % | 100 % | 0 de 113 |
| Uruguay | 703 | 0 % | 73 % | 94 % | 0 de 26 |

## Reglas fijas

**Lo hago sin preguntar:**
- Completar un campo vacío (duración, título, página oficial, sitio web, sigla, año de fundación, coordenadas) con un dato que diga una fuente oficial: el sitio de la institución, un organismo del Estado o un documento oficial.
- Corregir un dato que la fuente oficial contradice claramente, como un error de conversión o un enlace caído con página nueva en el mismo sitio.
- Guardar cada cambio en una lista en `data/correcciones`, con el valor anterior y la fuente, y subirla a main.

**Pregunto, juntando todo en una sola pregunta por tanda:**
- Archivar, despublicar o borrar datos publicados.
- Pisar un dato cargado cuando la fuente no lo contradice claramente.
- Ejecutar el importador de países (`--publicar`), que es de la sesión del scraper.

**Nunca:**
- Inventar un dato, deducirlo de un parecido o usar sitios de terceros, Facebook o Drive.
- Cargar rangos, plazos máximos o duraciones que no sean años enteros o medios años.
- Saltear bloqueos (403, captcha o certificados).
- Hacer importaciones de catálogo completo contra producción.

## Etapas

### Etapa 1. Paraguay (en curso)
**Meta:** que el 60 % de las ofertas tenga título y duración, y que las 95 instituciones tengan sitio web, sigla y año de fundación cuando la fuente lo diga.
1. Seguir por las universidades con más ofertas: Tecnológica Intercontinental (267), San Lorenzo (226), UPAP (223), UTCD (169), Americana (148), UNE (128), UNI (119) y UAA (119). Fuente: la página de cada carrera en su sitio.
2. Lo que falta de la UNA y la Católica: nombres viejos del registro que no cruzan con sus guías.
3. Sigla y año de fundación desde el sitio de cada institución o la ley de creación.
4. Páginas de carreras acreditadas de la ANEAES para confirmar títulos.

### Etapa 2. Coordenadas de sedes (1.222)
**Meta:** el 80 % de las sedes de los países nuevos en el mapa.
1. Dirección oficial de cada sede, sacada del sitio de la institución o de la ficha del organismo (por ejemplo, el CONES ya da la dirección de las sedes centrales de Paraguay).
2. Geocodificación con OpenStreetMap (Nominatim), a una consulta por segundo. Solo cargo el punto si cae en la ciudad de la sede.
3. Si no hay dirección, la sede queda sin coordenadas. No uso el centro de la ciudad.

### Etapa 3. Página oficial de cada carrera (33.000 ofertas sin enlace)
**Meta:** el 50 % de las ofertas de cada país con enlace a la página de su carrera.
1. Empezar por las 20 instituciones con más ofertas de cada país.
2. Leer el listado de carreras de cada sitio y cruzar por nombre exacto y sede.
3. Un enlace por carrera que muestre su nombre. Si el sitio solo tiene una lista general de carreras, no lo cargo.
4. Al cargar un enlace, aprovechar la página para completar el título o la duración si faltan.

### Etapa 4. Huecos que quedan
- **Uruguay:** duración del 27 % que falta, desde las páginas de la UdelaR, la UTEC y las privadas.
- **Perú:** duración del 12 % que falta.
- **Argentina:** duración del 15 % y título del 10 % que faltan.
- **Chile:** el 4 % sin título, solo si la institución lo publica.

### Etapa 5. Control continuo de lo nuevo
Cada vez que el scraper cargue datos nuevos, reviso:
- ofertas repetidas;
- duraciones fuera de rango;
- títulos que no corresponden a la carrera;
- enlaces caídos;
- materias con nombres raros.

Corrijo lo que se pueda con fuente oficial y junto en una sola pregunta lo que haya que archivar.

## Cómo informo
- Un mensaje corto al cerrar cada institución grande o cada etapa, con números.
- Las preguntas de archivo van juntas, sin frenar el resto del trabajo.
- Este archivo se actualiza con lo hecho al final de cada etapa.

## Hecho
- **30/12, Paraguay:**
  - UNA: 104 posgrados con título y 90 con duración, de la guía de posgrado 2024.
  - Página oficial de cada carrera, con título y duración cuando la página los da, en 17 universidades: San Lorenzo, UPAP, Americana, UAA, Uninorte, UNIDA, UNIBE, UAP, Pacífico, Central, Guairá, Nacional de Concepción, Jesuita, Del Sol, Da Vinci y María Serrana.
  - Borré 3 títulos de la Católica que estaban mal leídos de su página.
  - Paraguay pasó de 4 % a 20 % de ofertas con página oficial, de 9 % a 23 % con título y de 7 % a 17 % con duración.
- **Quedan sin fuente en Paraguay:**
  - UTIC: el certificado de su sitio no es válido.
  - UTCD: no tiene página por carrera.
  - UNI: bloquea la consulta.
  - UNE: tiene un sitio por facultad. Cargué las 4 carreras de la Politécnica; el resto de las facultades no da datos por carrera.
- **30/12, página oficial en los otros países (etapa 3):**
  - Chile pasó de 0 % a 31 %: AIEP (2.675), Duoc (351), CFT Santo Tomás (307) e IP Santo Tomás (278). En Santo Tomás, las ofertas a distancia apuntan a la página online, no a la de la sede.
  - Perú pasó de 0 % a 8,5 %: César Vallejo (503), UTP (370, con 294 duraciones), Señor de Sipán (232), PUCP (48), Norbert Wiener (33) y Antenor Orrego (15).
  - Uruguay pasó de 0 % a 54 %: UdelaR (172), las privadas con página ya guardada (190), ORT (55) y Católica (40).
  - Regla nueva: una oferta a distancia o semipresencial solo toma una página que diga esa modalidad en su dirección, salvo que la página describa todas las modalidades (Señor de Sipán, UTP).
  - El barrido genérico por sitemap rinde poco: la mayoría de los sitios grandes de Perú y Chile no publica un sitemap estándar o arma las listas con JavaScript (Universidad de Montevideo, Continental, Inacap). Esos van uno por uno.
- **30/12, coordenadas (etapa 2):** las direcciones del CONES casi nunca tienen un número que OpenStreetMap reconozca (4 de 95). En su lugar busqué en OpenStreetMap el edificio de cada universidad por su nombre en la ciudad de la sede, y solo lo acepté si es una universidad o instituto con el mismo nombre. Cargué 306 de 1.152 sedes (Chile 100, Perú 96, Paraguay 59, Bolivia 49, Uruguay 2). La lista está en data/correcciones/sedes_coordenadas_openstreetmap.tsv. Los datos de OpenStreetMap piden atribución (ODbL): la app tiene que decir "© colaboradores de OpenStreetMap" donde muestre el mapa.
- **30/12, más carreras:** Paraguay sumó Columbia (18), San Carlos (27), la Politécnica de la UNE (4) y 43 carreras de la UNA con énfasis (título y duración de la guía 2025). Chile sumó U. de Chile (66 de grado y 114 de posgrado) y Concepción (84). Bolivia pasó de 0 a 94 con enlace: UMSA (29), Domingo Savio (45), Unitepc (12) y NUR (8). Perú sumó Científica del Sur (38) y San Ignacio de Loyola (5).
- **30/12, auditoría de lo cargado hoy:** de 120 enlaces al azar responden 116. Saqué 5 enlaces de la CLAEH que eran noticias del blog. Pasé una oferta de la Católica del Uruguay de "Ingeniería en Telecomunicaciones1" a la carrera bien escrita. Los títulos de hoy coinciden con su carrera.
- **30/12, tarde:** 113 sedes más con coordenadas de OpenStreetMap, casi todas de institutos chilenos (Inacap, Aiep, Duoc, Santo Tomás); en total 419. Enlaces nuevos: Católica Boliviana (49), Gabriel René Moreno (28), UPSA (11), Central (14) y Tecnológica Boliviana (4) en Bolivia; Los Andes (26) e IP de Chile (46) en Chile; Peruana Unión (47), Privada de Trujillo (12), San Juan Bautista (9) y posgrados a distancia de la Continental (10) en Perú; San Lorenzo (10), Hispano Guaraní (6) y UNIDA (44) en Paraguay, con título y duración. Duraciones: Señor de Sipán (68) y posgrados de la Católica del Uruguay (22). Siglas de 45 instituciones de Paraguay, del nombre oficial en el CONES.
- **Herramientas nuevas:** un lector de duración y otro de título desde la página oficial de cada oferta. Solo aceptan un campo que diga solo eso ("Duración | 5 años"). Así se descartan casos como "4 años con 4 meses" (UPAP), que no son años enteros ni medios. Las páginas de la Americana dicen "Online" en la modalidad, así que no les cargo duración a sus ofertas presenciales.
- **Sitios armados con JavaScript:** muchos leen los datos de un archivo JSON de su mismo sitio. Se encuentra en los scripts de la página (por ejemplo url_api en /js/global.js de San Marcos). Leerlo es lo mismo que mirar la página, sin forzar nada. Con San Marcos dio 156 enlaces, 36 grados y 153 duraciones. Probar lo mismo con Continental, Universidad de Montevideo y la UNE de Paraguay.
- **ORT:** 15 ofertas no están en la lista oficial actual de 184 programas. Son candidatas a baja, igual que 4 de Chile cuyas filas del SIES dicen todas "sin estudiantes nuevos". Pedir el sí en una sola pregunta junto con otras.
- **UNC de Paraguay:** el sitio lista las carreras, pero hoy da error 500 al abrir cualquiera. Los enlaces están bien; volver a probar.
- **30/12, noche:** archivé 40 ofertas aprobadas por el usuario. Son 21 planes especiales de Chile solo para egresados o titulados (se escapaban del filtro porque el requisito decía Ciclo Básico, Plan Común o Educación Media), 4 de Chile sin estudiantes nuevos y 15 de la ORT que ya no ofrece. Las listas están en data/correcciones y le avisé al scraper. La auditoría de coherencia (título según el nivel, duraciones fuera de rango) no encontró otros errores: el "Doctor en Medicina" de Uruguay y Paraguay es el título de grado.
- **31/12, madrugada:** la tanda de WordPress (238 instituciones) cargó unos 440 enlaces nuevos en Perú, Chile, Bolivia y Paraguay (al principio conté 590, pero 152 ya estaban, entre ellos los 92 de San Lorenzo). Las que más sumaron: UNIDA 58, Santo Toribio 26, MCE 21, NUR 17 y UNVES 17. Saqué las páginas de facultades, actas, webinars, acreditación, formularios y "gracias". Sitio web cargado para 5 instituciones más de Paraguay (UTIC, UDS, UNVES, Pilar y Centro Médico Bautista). Siguen sin poder leerse por Cloudflare la UNAE, la UEP y UNIGRAN.
- **Listas de cargar_y_subir.sh:** offers.sh devuelve todas las ofertas, así que las listas incluían filas que ya tenían ese enlace. Desde el 31/12 la herramienta compara antes y después y guarda solo lo que cambió. Saqué 162 filas de las listas de WordPress y de Trujillo, y borré las de San Lorenzo y Universidad del Sol, donde no había nada nuevo. En las listas de ORT y UCU no puedo separar lo previo con seguridad, así que quedan igual.
- **César Vallejo (31/12):** el mapa del sitio tiene páginas por carrera y modalidad. Cruzando dentro de cada modalidad hubo 562 cruces: 69 enlaces nuevos y 493 iguales a los que ya estaban, lo que confirma el método. Faltan unos 880 (posgrado presencial, cuyas páginas tienen títulos genéricos, y nombres distintos).
- **UTIC (31/12):** el WordPress está en /v8/. Pasó de 0 a 130 ofertas con enlace, 105 títulos y 122 duraciones, leídos de los campos "Título Otorgado" y "Carga horaria". Las 114 de Ciencias de la Educación con énfasis no tienen página.
- **Enlaces 31/12, segunda tanda:**
  - Inacap: 665 ofertas con enlace, de 79 a 744. Salen del mapa del sitio de portal.inacap.cl. Descarté las copias con "no-" en la dirección, que dicen "NO-" en el título.
  - PUCP: 71 posgrados (posgrado.pucp.edu.pe, cruce por tema, tipo y modalidad) y 9 de CENTRUM, cruzados a mano por tema idéntico.
  - Autónoma de Chile: 37. USS: 14. Católica del Uruguay: 2 maestrías virtuales.
  - Sin resultado: Bolivia (UNIFRANZ y Amazónica de Pando están detrás de Cloudflare; Univalle no publica su lista de páginas), USACH, U. de Valparaíso, PUCV, UNT, UPAO, UNFV, UCSM, UNAP y Altiplano.
- **Coordenadas (31/12):** 29 sedes en los cinco países.
  - Paraguay, 13: 5 por la dirección del CONES con número de casa y 8 por el edificio de la institución en OpenStreetMap.
  - Otros países, 16, por el edificio en OpenStreetMap.
  - Dejé afuera los resultados que solo dan la calle o que no son de la institución.
  - Rinde poco: OpenStreetMap tiene pocas sedes marcadas y la planilla del SIES no trae direcciones. Para avanzar hace falta leer la dirección en el sitio de cada institución.
- **UMSS (Bolivia, 31/12):** 23 enlaces al plan de estudios de websis.umss.edu.bo.
- **Perú, enlaces (31/12, tercera tanda):**
  - Cargados: Continental 133 (las presenciales, con su duración), UTP 55, Los Andes 33 y UPAO 3.
  - Sin páginas de carrera en el mapa del sitio: Villarreal, San Agustín, San Marcos, Unión, San Antonio Abad y Trujillo.
  - La Continental prohíbe /postgrado/ en su robots.txt, y lo respeto.
- **Chile, mapas del sitio (31/12):** sin cruces en Católica de Valparaíso, Andrés Bello, Católica de Chile, Católica del Norte, La Frontera, Talca, Católica de la Santísima Concepción, Bío-Bío y Los Lagos. Sus mapas traen noticias o no tienen páginas por carrera. Hace falta leer el listado de carreras de cada sitio a mano.
- **Barridos sin rendimiento (31/12, tarde):**
  - Bloqueos que no se fuerzan: Andrés Bello (limita el acceso después de 3 páginas) y Católica de Valparaíso (403).
  - Listas armadas con programa en la página (JavaScript): UPC posgrado.
  - Mapas del sitio con solo noticias: UTO, Juan Misael Saracho, San Antonio Abad y Trujillo.
  - Ya completas de antes: Americana (grado), Villarrica y Wiener.
  - Lo que falta en Perú son sobre todo posgrados (1.222 sin duración). En Uruguay son posgrados de la UCU que no figuran en su sitio.
  - Próximo paso con rendimiento: leer a mano los listados de posgrado, o un navegador para los sitios armados con JavaScript.
- **Modalidades (31/12):** corregí 17 ofertas de Uruguay y Bolivia cuyo nombre dice la modalidad. El importador de países las volvería a escribir presenciales, y quedarían duplicadas porque la modalidad es parte de la clave. La sesión scraper tiene el parche en entregables/borradores/importador_modalidad_del_nombre_2026-12-31.patch, esperando el sí del usuario. Instalado el 31/12 con el sí del usuario: commit 5ea58fb21 en el repo de la app, sin push. El importador ya toma la modalidad del nombre cuando la fuente no la informa. `--publicar` sigue necesitando el sí del usuario, como siempre.
- **Conteo de cargar.py:** contaba coincidencias, no cambios, y en ofertas que ya tenían el dato daba de más. Desde el 31/12 cuenta solo lo que cambia (update … returning). Corregí dos listas: la de Paraguay quedó con 31 ofertas, y saqué 8 de Chile que no habían cambiado.
- **Sitios WordPress:** muchas universidades publican la lista de sus páginas en /wp-json/wp/v2/pages, que es pública. La herramienta wp_pages.py la baja y la cruza. Hay que sacar las páginas de facultad, de actas y de transparencia, que no son de la carrera. Primera tanda: 32 enlaces en 5 universidades de Perú. Corre una tanda con 238 instituciones.
- **La base agrega la barra final a los enlaces:** al contar lo cargado hay que comparar sin ella.
- **Sitios que bloquean o no se leen (no se fuerzan):** Inacap, admision.uc.cl (403), UNAB (limitó el acceso), USMP (403), y los que arman la lista con JavaScript: San Marcos, Continental, Universidad de Montevideo, UNE.

- Posgrados de Perú leídos con el navegador o desde sus listados (31/12, noche). Enlaces: UPC 63, San Martín de Porres 20, Santa María 23, Peruana del Centro 7, Cayetano Heredia 64 y San Marcos 31. Duraciones cargadas: San Marcos 9 y Peruana del Centro 1. Duraciones que la página oficial contradecía y corregí: Santa María 16, Cayetano 11 y San Marcos 2 (aviso enviado al scraper). Sin rendimiento en Señor de Sipán: sus 8 carreras sin duración no están en su oferta actual.

- 1/1: Perú, enlaces de posgrado de Trujillo (89, a su catálogo oficial) y Antenor Orrego (17). Paraguay, UDS: 33 ofertas con enlace, 27 títulos y 22 duraciones de la página de cada carrera. Sin rendimiento: UPAP (sus duraciones son "5 años con 5 meses"), UTCD (no publica duración ni título), San Lorenzo (lo que figura en su sitio ya estaba completo).
- 1/1 (tarde): Paraguay desde la página de cada carrera. UAA 2, San Carlos 14, Privada del Este 31, UTIC 9, Americana 21 duraciones, Columbia 2, Uninorte 9, Nordeste 29. Sin datos en sus páginas: UNE, San Patricio, UNCA. Bloquean la consulta (403): Itapúa, Autónoma de Encarnación. Cobertura PY: enlace 28,8 %, título 29,1 %, duración 24,3 %.
- 1/1 (noche): Perú. Privada de Tacna, 14 enlaces de grado. Pedro Ruiz Gallo, 42 enlaces de posgrado y 36 duraciones de su catálogo oficial (epgunprg.edu.pe/api-admision/programas-landing). San Luis Gonzaga, 28 enlaces a su lista de programas de posgrado (sin duraciones publicadas). El usuario aprobó que el importador conserve los títulos y duraciones de las listas paraguay_*.tsv frente al CONES; el cambio lo hace la sesión del scraper.
- 1/1 (noche, 2): Perú, enlaces de posgrado por nombre y modalidad. César Vallejo 75 (su sitio da casi todo como semipresencial y nuestras ofertas son presenciales o a distancia: no crucé modalidades). Continental 147. Próximas: San Martín de Porres (ya hecha la parte virtual), Católica, Villarreal, San Agustín, Wiener.
