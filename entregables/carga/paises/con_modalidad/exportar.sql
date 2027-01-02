select case p.pais when 'CHL' then 'CL' when 'PER' then 'PE' when 'BOL' then 'BO' else 'UY' end as pais, i.nombre as universidad,
  p.programa, p.nivel, m.anio, m.periodo, m.nombre_materia as materia, m.fuente_url, m.modalidad, m.sede
from (select programa_id, anio, periodo, nombre_materia, fuente_url, '' as modalidad, '' as sede from paises_materias
  union all select programa_id, anio, periodo, nombre_materia, fuente_url, modalidad, sede from paises_materias_alcance) m
join paises_programas p on p.id = m.programa_id
join paises_instituciones i on i.pais = p.pais and i.codigo = p.codigo_institucion
order by 1, 2, 3, 4, m.modalidad, m.sede, m.anio, m.nombre_materia, m.fuente_url;
