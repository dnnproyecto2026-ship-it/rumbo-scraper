-- Runs inside the load's own transaction: any failure raises, and nothing enters.
do $$
declare esperadas int; cargadas int; n int;
begin
  select count(*) into n from t_nuevo;
  if n > 1500 then raise exception 'Control de calidad: % planes nuevos de una vez (tope 1500)', n; end if;
  select count(*) into esperadas from (select distinct x.plan_id, nombre_comparable(t.materia)
    from t_nuevo x join t_plan t on (t.uni, t.carrera, t.modalidad, t.sede) = (x.uni, x.carrera, x.modalidad, x.sede)) e;
  select count(*) into cargadas from planes_materias where plan_id in (select plan_id from t_nuevo);
  if esperadas <> cargadas then raise exception 'Control de calidad: % materias esperadas, % cargadas', esperadas, cargadas; end if;
  select count(*) into n from t_nuevo x where (select count(*) from planes_materias pm where pm.plan_id = x.plan_id) < 5;
  if n > 0 then raise exception 'Control de calidad: % planes con menos de 5 materias', n; end if;
  select count(distinct m.id) into n from t_nuevo x join planes_materias pm on pm.plan_id = x.plan_id join materias m on m.id = pm.materia_id
    where length(m.nombre) > 150 or m.nombre ~ '(Descripción|Objetivos?|Créditos|Req):|https?:|@' or m.nombre ~ '^[a-záéíóúñü]';
  if n > 0 then raise exception 'Control de calidad: % materias no parecen materias', n; end if;
  select count(*) into n from t_nuevo x join ofertas o on o.id = x.oferta_id join universidades u on u.id = o.universidad_id where u.pais = 'AR';
  if n > 0 then raise exception 'Control de calidad: % ofertas de la Argentina', n; end if;
end $$;
