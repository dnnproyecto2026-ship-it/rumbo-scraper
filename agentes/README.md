# Agentes de rumbo-scraper

34 agentes mantienen al día el catálogo de Argentina, Chile, Uruguay, Paraguay, Perú y Bolivia. Casi todo es código. Un modelo entra solo cuando el código no alcanza.

**Así viene:** IA apagada, producción apagada, líneas de la máquina fija sin tocar. Nada arranca solo hasta que una persona lo prenda.

## Cómo funciona

```text
huecos ─► plan ─► cola ─► lectura ─► revisión ─► auditoría ─► staging ─► ensayo ─► lote
  ▲                                                                                 │
  └──── evaluación: ¿el plan llegó a lo esperado? ◄─────────────────────────────────┘
              no ─► el líder decide, una vez, con un resumen de una página
```

| Paso | Quién | Con qué |
|---|---|---|
| Encontrar qué falta y abrir el plan | Gestor y mejora | código |
| Repartir entre especialistas | Coordinador del país | código |
| Encontrar la página por el mapa del sitio | Coordinador | código |
| Leer la página y guardar la línea que lo prueba | Especialista | código, con los lectores que ya había |
| Auditar: bajar de nuevo la página y releer | Auditor | código |
| Armar, ensayar y comparar el lote | Publicador | código, con `importar_paises.py` |
| Medir el plan contra lo esperado | Mejora | código |
| Buscar páginas que el código no encontró | Especialista | modelo barato (`haiku`) |
| Escribir un lector nuevo, en su propia rama | Especialista o mejora | modelo barato (`haiku`) |
| Decidir qué hacer con un plan que falló | Gestor | modelo capaz (`opus`) |

Un modelo nunca aporta un dato. Señala una página o escribe un lector, y el dato lo lee y lo audita el código.

## Quién es quién

`python -m rumbo_scraper.agentes organigrama` los lista. Son 1 gestor, 6 coordinadores, 24 especialistas (grado, pregrado, posgrado y terciarios por país), 1 auditor, 1 publicador y 1 de mejora.

Los 34 tienen código, cola y métricas propias. Sus instrucciones son **9 perfiles** en `.claude/agents/`: los 4 tipos de especialista y el coordinador reciben el país como dato. Con 34 archivos, cada sesión de Claude Code en este repositorio cargaría 34 descripciones casi iguales, y corregir una regla sería corregirla 6 veces.

Para hablar con el que controla: `claude --agent gestor-maestro`.

`rumbo_scraper/agentes/guardia.py` revisa cada herramienta que un perfil quiera usar y niega lo que no es suyo: solo comandos de una lista, sin claves, sin `git push`, sin escribir fuera de los lectores y sus pruebas.

## Qué garantiza la cola

Un archivo SQLite en `maquina_fija/agentes/` (no va al repositorio).

- Una tarea la toma uno solo, y un sitio lo lee uno por vez.
- Si un proceso muere, su tarea vuelve a la cola. Si vuelve tarde, no puede escribir.
- Tres intentos, cada vez más espaciados, y después queda con su motivo.
- El mismo hueco encontrado dos veces es la misma tarea.
- Un 401, un 403, un CAPTCHA o un `robots.txt` que dice no deja el sitio quieto por 30 días. No se esquiva.
- Los sitios de los datos que otra sesión subió a GitHub en los últimos 2 días se dejan para después. Lo que no se subió, no se ve.
- Sin huecos para trabajar, vigila cambios: vuelve a mirar cada página leída cada 14 días.

## Qué rechaza el auditor

Página que no es del sitio de la institución o es de otro país; que no nombra la carrera; evidencia que no está escrita o no dice ese valor; valor que cambió al releer; duración imposible para el nivel, en rango, con máximo o con agregados; título abreviado o cortado; dato que contradice uno aprobado.

## Comandos

Con `PYTHONPATH=.` y el Python de `.venv`, siempre `python -m rumbo_scraper.agentes …`:

| Comando | Qué hace |
|---|---|
| `despachar` | el proceso permanente (`--una-vez` termina al vaciar la cola) |
| `estado`, `cobertura`, `panel`, `ver TAREA` | mirar |
| `pausar`, `reanudar` | termina lo que tiene y no toma más |
| `ia prender`, `ia apagar`, `paises BO UY …` | los modelos y los países, en esta máquina |
| `argentina CARPETA`, `entregar` | copiar el padrón argentino; sacar lo aprobado en listas |
| `lotear PAÍS`, `ensayar LOTE` | armar un lote y probarlo sin dejar nada escrito |
| `aprobar`, `aplicar`, `deshacer LOTE` | los corre una persona |

`touch maquina_fija/PARAR` lo detiene, igual que al operador. Los límites están en `agentes/config.json`, y lo que cambia una máquina, en `maquina_fija/agentes/config.local.json`.

## Sumar esta rama sin perder trabajo local

El `main` de la computadora y el de GitHub tienen historias separadas (ver `TRASPASO.md`). **No hagas `git pull` ni `git merge` en esa carpeta.** Usá una carpeta aparte:

```bash
cd ~/rumbo-scraper
git fetch origin agentes-latam
git worktree add ~/rumbo-agentes -b agentes-latam FETCH_HEAD
```

Eso no toca ningún archivo de `~/rumbo-scraper`. La rama ya incluye `traspaso/scraper` y el `main` de GitHub del 1/1/2027. Antes de pasarla a `main` hay que decidir los ocho archivos de datos que chocaban, listados en `TRASPASO.md`.

## Argentina y el reparto

Argentina va primero. De los 6 lectores usa hasta 4 mientras tenga trabajo, y 2 quedan siempre para los otros cinco países, que se turnan. De los 3 auditores, 1 queda para los demás. Lugar que alguien no puede usar, lo usa otro. Se cambia en `reparto` y `concurrencia`, en `agentes/config.json`.

Su padrón no está en el repositorio: es la base del scraper. `python -m rumbo_scraper.agentes argentina ~/rumbo-scraper` lo copia, **solo leyendo**, con las claves del `.env` de esa carpeta, y el despachador lo renueva cada 24 horas. Si la base no contesta, usa `data/catalogo_depurado.json` de esa misma carpeta.

Para no hacer dos veces el trabajo de nadie:

| Quién | Qué hace | Qué hace la cola |
|---|---|---|
| Líneas del operador, `rumbo-posgrado-universidades`, `rumbo-terciarios-diario` | planes de estudio | no lee planes |
| Línea `pos_datos` | título, duración y modalidad de posgrados con página propia | le deja esos, y los toma si la línea lleva 48 horas quieta |
| Chat de calidad | listas en `data/correcciones` | baja las de `main` cada hora, no lee lo que ya está y deja 2 días los sitios tocados |
| Títulos que una persona borró | `titulos_borrados.tsv` | el auditor los rechaza si vuelven a aparecer |

Lo que no se puede evitar: que dos procesos visiten el mismo sitio a la misma hora por cosas distintas. La cola pide una página cada 2 segundos por sitio.

Lo aprobado de Argentina no va a los lotes. `python -m rumbo_scraper.agentes entregar` lo deja en `maquina_fija/agentes/entrega/`, con las columnas de `titulos_completados.tsv` y `duraciones_corregidas.tsv`, para que una persona lo revise y lo sume. La modalidad sale en una lista aparte, sin importador que la tome todavía.

## Prenderlo en el VPS

En una carpeta aparte de la del operador:

```bash
git clone -b agentes-latam https://github.com/dnnproyecto2026-ship-it/rumbo-scraper.git ~/rumbo-agentes
cd ~/rumbo-agentes
bash entregables/vps/activar_agentes.sh AR CL UY PY PE BO
```

Si ya está andando, para actualizarlo:

```bash
cd ~/rumbo-agentes
git pull --ff-only
bash entregables/vps/activar_agentes.sh AR CL UY PY PE BO
```

El script prepara Python, copia el padrón de Argentina desde `~/rumbo-scraper` (otra carpeta: `RUMBO_OPERADOR=/ruta` adelante), corre las pruebas y reinicia el servicio **sin publicar y sin cambiar si la IA está prendida**. Si una prueba falla, no reinicia: sigue andando lo anterior. La cola, lo aprobado y los planes abiertos se conservan. Después de mirar unos días el panel:

1. **IA:** `ia prender` y reiniciar el servicio. Usa la sesión de Claude Code de esa máquina, nunca una API paga: las claves de API se quitan del proceso. Tope de fábrica: 300.000 tokens, 4 llamadas al líder y 40 al modelo barato por día. Comparte la cuota del plan con las demás sesiones.
2. **Ensayo de lotes:** hace falta una copia local de la base de rumboi en `RUMBO_STAGING_DATABASE_URL` (solo acepta `localhost`), el repositorio de la app en `RUMBO_APP` y `psql`. Sin eso, lo aprobado espera en staging.
3. **Producción:** `produccion.habilitada`, el lote ensayado sobre esa base y sin avisos, `aprobar LOTE`, y de 1 a 8 de la mañana. Entra como borrador.


## Qué todavía no hace

- Lee **duración, título y modalidad**. Los planes de estudio los siguen cargando las líneas del operador y la sesión "scraper".
- De Argentina ve lo que está en la base del scraper, que no es todo lo publicado: `sembrar_desde_produccion` copia ahí las ofertas a las que les falta el plan.
- Una carrera con dos páginas distintas no se lee: elegir cuál vale es de una persona.
- Horarios, requisitos, fechas de inscripción, aranceles y becas no tienen columna en los padrones ni en el importador de países. Hay que definirlas antes de leerlos.
- La publicación de Argentina sigue por su camino (`importar_scraper.py`). El despachador puede turnar las líneas del operador (`lineas_existentes`), apagado de fábrica porque ya las corre el operador.
- Las páginas hechas en JavaScript y los PDF no se leen acá.
- Probado con páginas simuladas. Falta la primera corrida contra sitios reales.

## Pruebas

```bash
PYTHONPATH=. python -m unittest discover -s tests -p 'test_agentes*.py'
```

La de publicación necesita un Postgres local con el esquema de rumboi (`RUMBO_STAGING_DATABASE_URL`) y el repositorio de la app (`RUMBO_APP`). Sin eso se saltea.
