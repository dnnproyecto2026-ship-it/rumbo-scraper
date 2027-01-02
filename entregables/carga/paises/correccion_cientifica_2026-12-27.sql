-- Científica del Sur (Perú): 41 pieces of subjects' names become the 24 whole names of the grids, in the plans of six careers.
-- Raises, and changes nothing, if any plan is not exactly as it was seen.
begin;
create temp table t_dif (carrera text, tipo text, materia text, anio smallint, fuente text) on commit drop;
insert into t_dif values
('Administración Hotelera y Turismo', 'sale', 'Turismo Cultural y Gestión del', 2, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/03/administracion-hotelera-y-turismo-2026-cientifica.pdf'),
('Administración Hotelera y Turismo', 'sale', 'Patrimonio', 2, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/03/administracion-hotelera-y-turismo-2026-cientifica.pdf'),
('Administración Hotelera y Turismo', 'sale', 'Fundamentos de las Finanzas y', 2, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/03/administracion-hotelera-y-turismo-2026-cientifica.pdf'),
('Administración Hotelera y Turismo', 'sale', 'Economía', 2, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/03/administracion-hotelera-y-turismo-2026-cientifica.pdf'),
('Administración Hotelera y Turismo', 'entra', 'Turismo Cultural y Gestión del Patrimonio', 2, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/03/administracion-hotelera-y-turismo-2026-cientifica.pdf'),
('Administración Hotelera y Turismo', 'entra', 'Fundamentos de las Finanzas y Economía', 2, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/03/administracion-hotelera-y-turismo-2026-cientifica.pdf'),
('Ciencias Políticas y Relaciones Internacionales', 'sale', 'International cooperation and capacity', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ciencias-Politicas-y-Relaciones-Internacionales.pdf'),
('Ciencias Políticas y Relaciones Internacionales', 'sale', 'Building', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ciencias-Politicas-y-Relaciones-Internacionales.pdf'),
('Ciencias Políticas y Relaciones Internacionales', 'entra', 'International cooperation and capacity building', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ciencias-Politicas-y-Relaciones-Internacionales.pdf'),
('Enfermería', 'sale', 'Identidad Personal y Profesional', 1, 'https://www.cientifica.edu.pe/wp-content/uploads/2023/10/malla-carrera-enfermeria.pdf'),
('Enfermería', 'sale', 'Del Enfermero', 1, 'https://www.cientifica.edu.pe/wp-content/uploads/2023/10/malla-carrera-enfermeria.pdf'),
('Enfermería', 'entra', 'Identidad Personal y Profesional del Enfermero', 1, 'https://www.cientifica.edu.pe/wp-content/uploads/2023/10/malla-carrera-enfermeria.pdf'),
('Ingeniería Biomédica', 'sale', 'Introducción a la ingeniería', 1, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'sale', 'Biomédica', 1, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'sale', 'Desarrollo ágil de productos', 3, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'sale', 'De software I', 3, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'sale', 'Introducción a la Investigación,', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'sale', 'De software II', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'sale', 'Desarrollo y gestión del ciclo', 5, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'sale', 'De vida de dispositivos médicos', 5, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'sale', 'Procesamiento de señales', 5, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'sale', 'E imágenes I', 5, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'sale', 'E imágenes II', 5, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'entra', 'Introducción a la ingeniería biomédica', 1, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'entra', 'Desarrollo ágil de productos de software I', 3, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'entra', 'Introducción a la Investigación', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'entra', 'Desarrollo ágil de productos de software II', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'entra', 'Desarrollo y gestión del ciclo de vida de dispositivos médicos', 5, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'entra', 'Procesamiento de señales e imágenes I', 5, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Ingeniería Biomédica', 'entra', 'Procesamiento de señales e imágenes II', 5, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Ingenieria-Biomedica_Digital.pdf'),
('Psicología', 'sale', 'Metodología de la Investigación para', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2023/10/malla-carrera-psicologia.pdf'),
('Psicología', 'sale', 'Psicología', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2023/10/malla-carrera-psicologia.pdf'),
('Psicología', 'sale', 'Programas de Intervención Aplicados a', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2023/10/malla-carrera-psicologia.pdf'),
('Psicología', 'sale', 'La Psicología', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2023/10/malla-carrera-psicologia.pdf'),
('Psicología', 'entra', 'Metodología de la Investigación para Psicología', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2023/10/malla-carrera-psicologia.pdf'),
('Psicología', 'entra', 'Programas de Intervención Aplicados a la Psicología', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2023/10/malla-carrera-psicologia.pdf'),
('Traducción e Interpretación', 'sale', 'Francés / portugués / chino para la', 3, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Traducción I', 3, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Herramientas informáticas para', 3, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Traductores', 3, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Traducción II', 3, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Traducción III', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Gramática francés / portugués /', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Chino', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Lengua y cultura francesa /', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Portuguesa / china', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Traducción especializada en ciencias', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'De la salud', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Traducción IV', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Traducción directa I francés /', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Portugués / chino', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Traducción directa II francés /', 5, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Traducción audiovisual (TAV): doblaje', 5, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'sale', 'Y subtitulado', 5, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'entra', 'Francés / portugués / chino para la traducción I', 3, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'entra', 'Herramientas informáticas para traductores', 3, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'entra', 'Francés / portugués / chino para la traducción II', 3, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'entra', 'Francés / portugués / chino para la traducción III', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'entra', 'Gramática francés / portugués / chino', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'entra', 'Lengua y cultura francesa / portuguesa / china', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'entra', 'Traducción especializada en ciencias de la salud', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'entra', 'Francés / portugués / chino para la traducción IV', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'entra', 'Traducción directa I francés / portugués / chino', 4, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'entra', 'Traducción directa II francés / portugués / chino', 5, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf'),
('Traducción e Interpretación', 'entra', 'Traducción audiovisual (TAV): doblaje y subtitulado', 5, 'https://www.cientifica.edu.pe/wp-content/uploads/2026/11/Malla_Traduccion-e-Interpretacion_Digital.pdf');
create temp table t_plan_c on commit drop as
select p.id as plan_id, c.nombre as carrera, u.id as universidad_id from planes_estudio p join ofertas o on o.id = p.oferta_id
join carreras c on c.id = o.carrera_id join universidades u on u.id = o.universidad_id
where u.slug = 'universidad-cientifica-del-sur-s-a-c' and p.vigente and p.nombre = 'Plan relevado del sitio oficial'
  and c.nombre in (select carrera from t_dif);

do $$
declare esperadas int; n int;
begin
  if (select count(*) from t_plan_c) <> 10 then raise exception 'se esperaban 10 planes'; end if;
  select count(*) into esperadas from t_plan_c x join t_dif d on d.carrera = x.carrera and d.tipo = 'sale';
  create temp table t_viejas on commit drop as select pm.plan_id, pm.materia_id from t_plan_c x
    join t_dif d on d.carrera = x.carrera and d.tipo = 'sale' join planes_materias pm on pm.plan_id = x.plan_id
    join materias m on m.id = pm.materia_id and m.nombre = d.materia;
  if (select count(*) from t_viejas) <> esperadas then raise exception 'se esperaban % pedazos', esperadas; end if;
  insert into materias (universidad_id, nombre) select distinct x.universidad_id, d.materia from t_plan_c x
    join t_dif d on d.carrera = x.carrera and d.tipo = 'entra'
    where not exists (select 1 from materias m where m.universidad_id = x.universidad_id and nombre_comparable(m.nombre) = nombre_comparable(d.materia));
  select count(*) into esperadas from t_plan_c x join t_dif d on d.carrera = x.carrera and d.tipo = 'entra';
  delete from planes_materias pm using t_viejas v where pm.plan_id = v.plan_id and pm.materia_id = v.materia_id;
  insert into planes_materias (plan_id, materia_id, anio, verificacion, verificacion_fuente, verificada_el)
    select x.plan_id, m.id, d.anio, 'verificado', d.fuente, current_date from t_plan_c x
    join t_dif d on d.carrera = x.carrera and d.tipo = 'entra'
    join materias m on m.universidad_id = x.universidad_id and nombre_comparable(m.nombre) = nombre_comparable(d.materia);
  get diagnostics n = row_count;
  if n <> esperadas then raise exception 'se esperaban % materias y entraron %', esperadas, n; end if;
  -- the pieces no plan uses any more, unless something else points at them
  delete from materias m where m.id in (select materia_id from t_viejas)
    and not exists (select 1 from planes_materias p where p.materia_id = m.id)
    and not exists (select 1 from materias_docentes p where p.materia_id = m.id)
    and not exists (select 1 from ofertas_materias_destacadas p where p.materia_id = m.id)
    and not exists (select 1 from correlatividades p where m.id in (p.materia_id, p.requiere_materia_id));
end $$;
commit;
