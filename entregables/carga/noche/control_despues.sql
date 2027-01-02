-- Control de carga (2/2): lo que la importación haría, dentro de la misma transacción de la prueba en seco.
create temp table ctl_despues as
select o.id oferta_id, lower(m.nombre) materia, pm.verificacion = 'verificado' verificado, pm.anio, o.duracion_anios
from ofertas o join planes_estudio p on p.oferta_id = o.id and p.vigente
join planes_materias pm on pm.plan_id = p.id join materias m on m.id = pm.materia_id
where o.estado_publicacion = 'publicada' and o.universidad_id in (select id from ctl_unis);
do $$
declare marcas int; planes int; bajas int; pub int; dup int; bas int; dur int; ej text;
begin
  -- 1. Una materia verificada que sigue en el plan no puede dejar de estarlo.
  select count(*), string_agg(distinct a.materia, ' | ') filter (where true) into marcas, ej
    from ctl_antes a join ctl_despues d using (oferta_id, materia) where a.verificado and not d.verificado;
  -- 2. Un plan publicado no puede perder más del 20 % de sus materias (ni el plan entero).
  select count(*) into planes from (
    select a.oferta_id from ctl_antes a where a.oferta_id in (select id from ofertas where estado_publicacion='publicada')
    group by a.oferta_id
    having count(*) filter (where not exists (select 1 from ctl_despues d where d.oferta_id=a.oferta_id and d.materia=a.materia)) > 0.2 * count(*)
        -- or three or more verified subjects gone at once (a verifier that failed to read the source, not junk taken out)
        or count(*) filter (where a.verificado and not exists (select 1 from ctl_despues d where d.oferta_id=a.oferta_id and d.materia=a.materia)) >= 3) t;
  -- 3. Ofertas que dejarían de estar publicadas.
  select count(*) into bajas from ctl_pub_antes where id not in (select id from ofertas where estado_publicacion='publicada');
  select count(*) into pub from ctl_pub_antes;
  -- 4. Ofertas duplicadas y texto basura nuevos.
  select count(*) into dup from (select 1 from ofertas where estado_publicacion='publicada' and universidad_id in (select id from ctl_unis)
    group by universidad_id, carrera_id, sede_id, modalidad, coalesce(especificacion,''), unidad_academica_id having count(*) > 1) t;
  select count(*) into bas from ctl_despues where materia ~ '^(none|null|total|sub ?total.*|anual|observaciones|materias?|asignaturas?|dise[ñn]o curricular)$'
    or materia ~ '^(u\$s|\$) *[0-9.,]+$' or materia !~ '[[:alpha:]]' or materia ~ '�';
  -- 5. Aviso: planes cuyo último año no coincide con la duración publicada.
  select count(*) into dur from (select oferta_id from ctl_despues group by oferta_id, duracion_anios
    having max(anio) is not null and duracion_anios is not null and (max(anio) > ceil(duracion_anios) or max(anio) < duracion_anios - 1)) t;
  raise notice 'CONTROL: marcas perdidas %, planes que pierden >20%% %, ofertas que se despublican % de %, duplicadas %, basura %, duración distinta del plan % (aviso)',
    marcas, planes, bajas, pub, dup, bas, dur;
  if marcas > 0 then raise exception 'Control de calidad: % materias verificadas dejarían de estarlo (ej.: %)', marcas, left(ej, 300); end if;
  if planes > 0 then raise exception 'Control de calidad: % planes publicados perderían más del 20%% de sus materias o 3 o más materias verificadas', planes; end if;
  if bajas > 5 and bajas > 0.1 * pub then raise exception 'Control de calidad: se despublicarían % de % ofertas', bajas, pub; end if;
  if dup > (select duplicadas from ctl_cuentas_antes) then raise exception 'Control de calidad: aparecerían ofertas duplicadas (% grupos)', dup; end if;
  if bas > (select basura from ctl_cuentas_antes) then raise exception 'Control de calidad: aparecería texto que no es materia (% filas)', bas; end if;
end $$;
