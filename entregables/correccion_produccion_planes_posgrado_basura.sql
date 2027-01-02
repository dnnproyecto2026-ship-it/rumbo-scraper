-- Corrección de producción — 2026-12-25 — NO EJECUTADA. Para revisar y correr a mano.
--
-- Qué arregla: 13 ofertas de posgrado tienen en producción un "plan" que es texto de página, no materias:
--   Austral  6 Maestrías en Derecho Ll.m (5 filas "Unidad N ..." del programa de un curso, no materias)
--   UNQ      Esp. en Relaciones Internacionales y Política Exterior ("13 asignaturas", conteos)
--   UNQ      Maestría en Historia Intelectual ("2 talleres de tesis", conteos)
--   UNS      Doctorado en Economía y Maestría en Economía Agraria y Administración Rural
--            ("Filter by Custom Post Type", "Generic filters": el buscador de la página)
--   UNT      Esp. en Tributación: plan real de 22 materias con UNA fila "1° Trimestre" que no es materia
--
-- Qué hace:
--   A) Retira el plan completo (planes_materias + planes_estudio) de las 10 ofertas cuyo plan entero es basura.
--      Esas ofertas quedan "sin plan", que es lo cierto, hasta que haya una fuente real.
--   B) En UNT Tributación borra solo el vínculo con "1° Trimestre"; las otras 21 materias quedan.
--   C) Borra de `materias` las filas que quedan sin ningún uso (plan, docentes, destacadas, correlatividades).
--
-- Seguridad: una sola transacción; copia de lo que borra a /tmp (con \copy, en la máquina que lo corre);
-- se aborta sola si los conteos no son los medidos el 2026-12-25. No toca correlatividades (hay 0 en estos planes).
-- Cómo correrlo:  psql "$DATABASE_URL" -f entregables/correccion_produccion_planes_posgrado_basura.sql
-- Para ensayarlo sin escribir: cambiar el COMMIT final por ROLLBACK.
--
-- Ojo con la causa: el lector de planes de posgrado ya filtra este ruido (commit 5f582af), pero un plan que ya
-- está en producción no se retira solo. Si el cargador reemplaza planes al recargar, esto se corregiría solo una
-- vez que la base del scraper (ya limpia) vuelva a subir; si solo agrega, hace falta este script.

\set ON_ERROR_STOP on
begin;

create temp table plan_entero(id uuid) on commit drop;
insert into plan_entero values
 ('ee21650a-263a-4a48-9e49-528e347a3edb'),('29994e76-7034-41db-ac83-28b1e887e9dd'),
 ('571bb1f6-4edf-41e7-96b7-97df3999e7cd'),('8e9f4ef7-91cd-4513-8cd7-16df960107a0'),
 ('ef29bbf3-d20c-4a73-a956-be0cf391a4d3'),('1646993d-ebcb-4f6c-a94e-0977e234da3b'),
 ('ca296808-02fe-4ed9-bdce-8c590698c53a'),('ca1a2e6c-4f1f-4c0f-807d-c9753275e85c'),
 ('39110e96-1bfe-4975-b5d2-375f77e29952'),('0ac2235b-bab7-4976-add7-88fd770f3317');

create temp table fila_suelta on commit drop as
 select pm.plan_id, pm.materia_id from planes_materias pm join materias m on m.id=pm.materia_id
 where pm.plan_id='f291551a-4267-4a18-8f26-a69f1fdfa77b' and m.nombre ~* '^1° trimestre';

-- Verificación de lo medido: si algo cambió, se aborta.
do $$
declare n_planes int; n_links int; n_suelta int; n_corr int;
begin
  select count(*) into n_planes from planes_estudio where id in (select id from plan_entero);
  select count(*) into n_links  from planes_materias where plan_id in (select id from plan_entero);
  select count(*) into n_suelta from fila_suelta;
  select count(*) into n_corr   from correlatividades where plan_id in (select id from plan_entero)
                                                          or plan_id='f291551a-4267-4a18-8f26-a69f1fdfa77b';
  if n_planes<>10 or n_links<>48 or n_suelta<>1 or n_corr<>0 then
    raise exception 'Los conteos no coinciden (planes %, vinculos %, fila suelta %, correlatividades %): no se toca nada',
      n_planes, n_links, n_suelta, n_corr;
  end if;
end $$;

-- Copia de lo que se va a borrar (queda en la máquina que corre el script).
\copy (select p.id plan_id, p.oferta_id, p.nombre plan, pm.materia_id, m.nombre materia from planes_estudio p join planes_materias pm on pm.plan_id=p.id join materias m on m.id=pm.materia_id where p.id in (select id from plan_entero) order by 1,5) to '/tmp/respaldo_planes_posgrado_basura_2026-12-25.tsv'
\copy (select * from fila_suelta) to '/tmp/respaldo_fila_suelta_unt_2026-12-25.tsv'

create temp table materias_tocadas on commit drop as
 select materia_id id from planes_materias where plan_id in (select id from plan_entero)
 union select materia_id from fila_suelta;

delete from planes_materias where plan_id in (select id from plan_entero);
delete from planes_estudio  where id in (select id from plan_entero);
delete from planes_materias pm using fila_suelta f where pm.plan_id=f.plan_id and pm.materia_id=f.materia_id;

-- Materias que quedaron sin ningún uso.
delete from materias m
 where m.id in (select id from materias_tocadas)
   and not exists(select 1 from planes_materias x where x.materia_id=m.id)
   and not exists(select 1 from materias_docentes d where d.materia_id=m.id)
   and not exists(select 1 from ofertas_materias_destacadas d where d.materia_id=m.id)
   and not exists(select 1 from correlatividades c where c.materia_id=m.id or c.requiere_materia_id=m.id);

-- Chequeo final: no debe quedar ninguna de las filas basura enlazada a un plan.
select count(*) as basura_restante_en_planes
from planes_materias pm join materias m on m.id=pm.materia_id
where m.nombre ~* 'filter by custom post type|generic filters|plano fáctico|^1° trimestre|2 talleres de tesis|^13 asignaturas';

commit;
