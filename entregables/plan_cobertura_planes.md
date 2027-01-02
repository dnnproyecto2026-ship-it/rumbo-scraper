# Plan: subir "con plan de materias" en todos los grupos (grado primero)

Punto de partida (producción, 2026-12-24, ofertas publicadas): universidades grado 84,4% · pregrado 79,5% · posgrado 49,8% ·
institutos universitarios 38-82% · terciarios grado 74,7% · terciarios pregrado 51,3%. Faltan unas 5.300 ofertas en total.

| Grupo | Sin plan | Quién lo trabaja |
|---|---|---|
| Universidades, grado | ~740 (UCP 71, UNSAM 49, UADER 48, UNLP 35, UNC 34, USPT 34, UNSa 24, UNRN 23, UFASTA 22) | sesión "Diseño" (lectores en planes_sitios.py) |
| Universidades, pregrado | ~365 | sesión "Diseño" |
| Terciarios, grado (profesorados) | ~1.030 | tarea programada (diseños jurisdiccionales) |
| Terciarios, pregrado (tecnicaturas) | ~1.440 (Buenos Aires 357, Misiones 219, CABA 216, Córdoba 179, Santa Fe 156, Chaco 151) | tarea programada (planes por instituto o provincia) |
| Posgrado universidades | ~1.600 (UBA 162, UNR 80, UNC 68, UNT 67, UNNE 62, UNAJ 58) | tarea programada + motor `completar_posgrados` del VPS |

## Metas a 4 semanas
Universidades grado 92% · terciarios grado 85% · terciarios pregrado 65% · universidades pregrado 88% · posgrado 65%.

## Cómo corre solo
1. **Motores del VPS** (siempre prendidos): leen páginas y documentos, extraen planes con verificación literal.
2. **Tarea programada** `rumbo-terciarios-diario`: 3 veces por día (9:30, 14:30, 19:30) toma el grupo con más ofertas sin plan, escribe el lector, prueba en seco, carga a la base del scraper, commitea y deja una línea en `~/rumbo_trabajo/calidad/avance_diario.tsv`.
3. **Carga a producción** desde el VPS cada 30 min, con control de calidad por lote (lo que el control frena se revisa a mano: UAI, UB, UNSJ, UCU...).
4. **Seguimiento**: tablero de calidad semanal (lunes) y respaldo diario.

## Lo que frena la automatización
- Descargar un PDF o una imagen nuevos pide permiso explícito: las corridas automáticas no pueden preguntar y dejan el pedido en `~/rumbo_trabajo/calidad/pendientes_de_permiso.md`.
- Las materias que el PDF no confirma (nombres partidos entre páginas) necesitan aceptación.
- Cada fuente nueva "oficial" para el verificador necesita aprobación.
