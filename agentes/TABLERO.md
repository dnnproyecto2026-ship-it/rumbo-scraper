# El estado de los agentes, para mostrarlo en otra página

El despachador escribe `maquina_fija/agentes/estado.json` cada 15 segundos. Ejemplo completo con instituciones inventadas: [`estado.ejemplo.json`](estado.ejemplo.json). Es un archivo de unos 30 a 90 KB, **solo para leer**: nada de lo que trae es una orden, y los agentes no escuchan respuesta.

No lleva claves, correos, direcciones de servidores ni rutas. De las páginas leídas trae solo la línea que prueba cada dato aprobado. Aun así es información interna: mostrala solo al equipo.

## Reglas para mostrarlo

- **Versión:** `version` es 1. Si es otra, mostrá "esta página necesita actualizarse" y no adivines.
- **Andando o sin señal:** compará la hora de ahora con `senal.ultima_senal`. Si pasaron más de `senal.sin_senal_despues_de_seg` segundos, es "Sin señal desde…", diga lo que diga el resto. Si no, `senal.en_pausa` dice "En pausa", y si tampoco, "Andando". Nunca lo deduzcas de que el archivo exista.
- **Horas:** todas en UTC (terminan en `Z`). Mostralas en hora argentina.
- **Texto:** todo va como texto, nunca como HTML. `porque`, `nota`, `espera`, `que_lee`, `resultado` y `evidencia` los escribió un modelo o una página ajena.
- **Enlaces:** solo `https://` o `http://`, con `rel="noopener noreferrer nofollow"`.
- **Vacíos:** cualquier lista puede venir vacía; `turno`, `medido`, `nota`, `espera`, `haciendo`, `cobertura` y los porcentajes pueden ser `null` ("sin medir").

## Qué trae

| Campo | Qué es |
|---|---|
| `generado`, `senal` | cuándo se escribió, la última señal, si está en pausa, cuántos trabajan y las tareas de la última hora |
| `interruptores` | si la IA está prendida, si adopta lectores solo y si publica |
| `tokens` | usados hoy, el tope del día y las llamadas a cada modelo |
| `lider.decisiones` | qué decidió, sobre qué sitio, por qué y qué resultó, de la más nueva a la más vieja. `lider.esperando`: si tiene algo pendiente |
| `turno` | el país que se está poniendo a punto, su ronda, cuánto lleva y sus medidas |
| `umbrales` | lo que hace falta para aprobar un país |
| `rondas` | todas las cerradas, de la más vieja a la más nueva, para el gráfico de las dos medidas |
| `causas` | por qué no salió lo que no salió, con sitios y páginas de ejemplo |
| `paises` | los seis, con su estado, sus lecturas y cuántos programas ya tienen cada dato. `espera` dice qué necesita el que está frenado (una persona, o el líder sin sesión o sin cuota), o `null` |
| `agentes` | los 34: `haciendo` es lo que hace ahora, o `null` si está libre |
| `aprobados` | el total y los últimos 60 datos, cada uno con su página oficial y su evidencia. Están aprobados por el auditor y **no publicados** |
| `lectores` | los que escribió el modelo: `a_prueba`, `adoptado`, `deshecho` o `propuesto` |
| `sitios_apartados`, `para_una_persona` | sitios que no se leen ahora y lo que espera una respuesta |

## Las medidas

- **Corrección** (`correccion`): de los datos que tomó el lector, cuántos confirmó el auditor sobre la página oficial, con una segunda lectura hecha de otra manera.
- **Rendimiento** (`rendimiento`): de los datos que las páginas sí dicen, cuántos leímos bien. Lo que la página no dice va aparte, en `no_dice`.
- **Páginas útiles** (`paginas_utiles`): de las páginas que contestaron, cuántas eran las de la carrera.

## Cómo llega a la otra página

El VPS **manda**, no abre ningún puerto. Con este archivo en la máquina, `maquina_fija/agentes/tablero.env` (permiso 600, no va al repositorio):

```
RUMBO_ESTADO_URL=https://…
RUMBO_ESTADO_SECRETO=…
```

hace un `POST` por minuto con el JSON entero como cuerpo, `Content-Type: application/json` y `Authorization: Bearer <secreto>`. Solo `https`, secreto de 24 caracteres o más, sin seguir redirecciones. Espera un 2xx; cualquier otra cosa queda anotada en la bitácora y no frena nada. Ese secreto sirve solo para dejar este archivo: no es una clave de la base. Sin `tablero.env` no se manda nada.
