# Plan a 3 meses (2026-12-26 al 2027-03-26)

Línea de base medida en producción el 2026-12-25 (ofertas con plan de materias / con duración):

| Grupo | Ofertas | Plan hoy | Meta a 3 meses | Duración hoy | Meta duración |
|---|---|---|---|---|---|
| Universidades, grado | 4.831 | 84,3% | 91% | 99,3% | 99,5% |
| Universidades, pregrado | 1.826 | 79,2% | 86% | 97,4% | 99% |
| Universidades, posgrado | 3.287 | 49,5% | 62% | 78,4% | 95% |
| Terciarios, grado | 4.079 | 75,7% | 85% | 97,1% | 99% |
| Terciarios, pregrado | 2.954 | 51,4% | 65% | 98,3% | 99% |

Países (base del scraper, tablas `paises_*`): hoy Chile 13.467 programas, Perú 7.518, Bolivia 1.839 y Uruguay 355.
Metas: duración del 100% en Perú y Uruguay; plan de materias de las 20 universidades más grandes de grado de Chile, Perú y
Bolivia; UdelaR y UTEC en Uruguay.

## Mes 1 · ganancias rápidas (26 dic al 26 ene)
- Duración de los posgrados de Argentina (~710 ofertas sin duración): de 78% a 90%+.
- Perú y Uruguay: duración desde el sitio de cada universidad.
- Tecnicaturas y terciarios de grado: los grupos provinciales con diseño publicado en host oficial (las tareas programadas siguen).
- Destrabar las universidades frenadas por el control de calidad (UAI, UB, UNSJ, UCU, Austral, UCSE, UNLa, Atlántida): una
  decisión por universidad, con la sesión «Diseño».
- Avisos por mail (cuando el usuario indique la cuenta de envío).

## Mes 2 · volumen (27 ene al 26 feb)
- Posgrados con plan: UBA, UNR, UNC, UNT, UNNE, UNAJ, UNS y UNComa (los de más ofertas sin plan), por resolución o sitio.
- Países: plan de materias de las 20 universidades más grandes por país, cargado en `paises_materias`.
- Universidades de grado de cola larga: UCP, UNSAM, UADER, UNLP, UNC y USPT (sesión «Diseño»).
- Uruguay: UdelaR y UTEC. Bolivia: actualizar la edición 2016 con el CEUB.

## Mes 3 · cierre (27 feb al 26 mar)
- Cola larga de terciarios (provincias de a 6 a 9 ofertas) y posgrados que quedan.
- Cada grupo que llegó a su techo pasa a mantenimiento (ver la regla de abajo).
- Decisión de producto, del usuario: mostrar o no los otros países en la app (requiere país en el esquema de producción).
- Probar `reinstalar_vps.sh` sobre un servidor nuevo y empezar el trabajo de cursos (Q3).

## Cómo corre
- Tareas programadas: `rumbo-terciarios-diario` (3 veces por día: terciarios y posgrados de universidades públicas grandes) y
  `rumbo-paises-diario` (1 vez por día, 11:06). La carga a producción sigue sola desde el VPS cada 30 minutos.
- Lunes: tablero semanal de calidad. Cada corrida deja una línea en `avance_diario.tsv` o `avance_paises.tsv`.
- Un chequeo por semana, con la misma consulta de la línea de base, guardado en `~/rumbo_trabajo/calidad/avance_semanal.tsv`.

## Regla de cierre (para no quedarnos pegados)
Un grupo pasa a mantenimiento cuando llega a su meta, o cuando 3 corridas seguidas suman menos del 1%. Techos realistas:
grado 92 a 95%, terciarios 85 a 90%, posgrado 65 a 70%. Lo que no tiene plan publicado se anota como «sin fuente» y no se persigue.

## Lo que necesita al usuario
Permisos de descarga fuera de los sitios ya autorizados, nombres que el verificador no lee, nuevos hosts oficiales
(`www.mec.gob.ar` para Corrientes Historia) y la decisión sobre mostrar otros países en la app.
