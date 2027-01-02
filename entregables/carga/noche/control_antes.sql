-- Control de carga (1/2): foto de las universidades del lote antes de importar. Se inserta tras el begin de la prueba en seco.
create temp table ctl_unis as select id from universidades where nombre_corto = any(string_to_array(:'siglas', ','));
create temp table ctl_antes as
select o.id oferta_id, lower(m.nombre) materia, pm.verificacion = 'verificado' verificado
from ofertas o join planes_estudio p on p.oferta_id = o.id and p.vigente
join planes_materias pm on pm.plan_id = p.id join materias m on m.id = pm.materia_id
where o.estado_publicacion = 'publicada' and o.universidad_id in (select id from ctl_unis);
create temp table ctl_pub_antes as select id from ofertas where estado_publicacion = 'publicada' and universidad_id in (select id from ctl_unis);
create temp table ctl_cuentas_antes as select
 (select count(*) from (select 1 from ofertas where estado_publicacion='publicada' and universidad_id in (select id from ctl_unis)
   group by universidad_id, carrera_id, sede_id, modalidad, coalesce(especificacion,''), unidad_academica_id having count(*) > 1) t) duplicadas,
 (select count(*) from ctl_antes where materia ~ '^(none|null|total|sub ?total.*|anual|observaciones|materias?|asignaturas?|dise[ñn]o curricular)$'
   or materia ~ '^(u\$s|\$) *[0-9.,]+$' or materia !~ '[[:alpha:]]' or materia ~ '�') basura;
