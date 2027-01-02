-- Instituciones y programas de otros países (Chile, Perú, Uruguay, Bolivia). Tablas aparte de las de Argentina a propósito:
-- el exportador a producción lee `universidades`, `carreras` y `posgrados`, y producción todavía no tiene país.
create table if not exists paises_instituciones (
  pais text not null,
  codigo text not null,
  nombre text not null,
  tipo_institucion text,
  gestion text,
  fuente_url text,
  created_at timestamptz default now(),
  primary key (pais, codigo)
);

create table if not exists paises_programas (
  id uuid primary key default gen_random_uuid(),
  pais text not null,
  codigo_institucion text not null,
  programa text not null,
  nivel text not null,
  titulo text not null default '',
  grado_academico text,
  duracion_anios numeric,
  modalidad text,
  area text,
  acreditada text,
  sedes text,
  fuente_url text,
  tiene_plan boolean not null default false,
  created_at timestamptz default now(),
  updated_at timestamptz default now(),
  unique (pais, codigo_institucion, programa, nivel, titulo),
  foreign key (pais, codigo_institucion) references paises_instituciones(pais, codigo)
);

create index if not exists paises_programas_pais_nivel on paises_programas (pais, nivel);

alter table paises_programas add column if not exists observaciones text;

-- ---------------------------------------------------------------------------------------------------------------------
-- Países: cada institución y programa de afuera apunta a esta tabla, así siempre se sabe de qué país es.
create table if not exists paises (
  codigo text primary key,            -- ISO 3166-1 alfa-3
  nombre text not null,
  nombre_en text,
  region text,
  moneda text,
  sistema_duracion text,              -- cómo cuenta la duración la fuente oficial de ese país
  autoridad_fuente text,              -- organismo que publica el listado oficial
  en_la_app boolean not null default false,   -- false = solo en la base del scraper; true = ya sube a producción
  created_at timestamptz default now()
);

insert into paises (codigo, nombre, nombre_en, region, moneda, sistema_duracion, autoridad_fuente, en_la_app) values
  ('ARG', 'Argentina', 'Argentina', 'Cono Sur', 'ARS', 'años', 'Ministerio de Capital Humano (SIU, CONEAU)', true),
  ('CHL', 'Chile', 'Chile', 'Cono Sur', 'CLP', 'semestres', 'Subsecretaría de Educación Superior (SIES, mifuturo.cl)', false),
  ('URY', 'Uruguay', 'Uruguay', 'Cono Sur', 'UYU', 'años', 'Ministerio de Educación y Cultura (MEC)', false),
  ('PER', 'Perú', 'Peru', 'Andes', 'PEN', 'ciclos', 'SUNEDU', false),
  ('BOL', 'Bolivia', 'Bolivia', 'Andes', 'BOB', 'años y semestres', 'Ministerio de Educación (DGESU), CEUB', false),
  ('PRY', 'Paraguay', 'Paraguay', 'Cono Sur', 'PYG', 'años', 'Consejo Nacional de Educación Superior (CONES)', false)
on conflict (codigo) do update set nombre = excluded.nombre, nombre_en = excluded.nombre_en, region = excluded.region,
  moneda = excluded.moneda, sistema_duracion = excluded.sistema_duracion, autoridad_fuente = excluded.autoridad_fuente;

do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'paises_instituciones_pais_fk') then
    alter table paises_instituciones add constraint paises_instituciones_pais_fk foreign key (pais) references paises(codigo);
  end if;
end $$;

comment on table paises is 'Países con datos en la base del scraper. en_la_app = true solo cuando sus datos suben a producción (hoy solo Argentina).';
comment on table paises_instituciones is 'Instituciones de educación superior de OTROS países (no Argentina). Las de Argentina están en universidades.';
comment on table paises_programas is 'Programas (carreras, maestrías, doctorados...) de instituciones de OTROS países. duracion_anios ya está convertida a años; la fuente puede contar semestres, ciclos o meses.';
comment on column paises_programas.nivel is 'grado, tecnicatura, diplomado, especializacion, maestria o doctorado (mismo vocabulario que Argentina)';
comment on column paises_programas.tiene_plan is 'true cuando ya hay plan de materias del programa (todavía ninguno)';
comment on column paises_programas.observaciones is 'Edición o plan que informa la fuente (por ejemplo Guía 2016 de Bolivia, o los planes de Uruguay)';

-- Vistas legibles: siempre dicen de qué país es cada fila.
create or replace view v_instituciones_exterior as
  select i.pais, p.nombre as pais_nombre, i.codigo, i.nombre, i.tipo_institucion, i.gestion, i.fuente_url
  from paises_instituciones i join paises p on p.codigo = i.pais;

create or replace view v_programas_exterior as
  select pr.pais, p.nombre as pais_nombre, i.nombre as institucion, i.gestion, pr.programa, pr.nivel, pr.titulo,
         pr.duracion_anios, pr.modalidad, pr.area, pr.sedes, pr.observaciones, pr.tiene_plan, pr.fuente_url
  from paises_programas pr
  join paises_instituciones i on i.pais = pr.pais and i.codigo = pr.codigo_institucion
  join paises p on p.codigo = pr.pais;

-- Todas las instituciones de todos los países en una sola lista (Argentina se calcula desde universidades, sin tocarla).
create or replace view v_instituciones_todas as
  select 'ARG'::text as pais, 'Argentina'::text as pais_nombre, u.nombre_oficial as nombre, u.tipo_institucion, u.tipo_gestion as gestion,
         u.sitio_web as fuente_url
  from universidades u
  union all
  select pais, pais_nombre, nombre, tipo_institucion, gestion, fuente_url from v_instituciones_exterior;

create or replace view v_resumen_paises as
  select p.codigo, p.nombre, p.en_la_app,
         (select count(*) from v_instituciones_todas i where i.pais = p.codigo) as instituciones,
         (select count(*) from paises_programas r where r.pais = p.codigo) as programas_exterior,
         (select count(*) from paises_programas r where r.pais = p.codigo and r.duracion_anios is not null) as con_duracion,
         (select count(*) from paises_programas r where r.pais = p.codigo and r.tiene_plan) as con_plan
  from paises p order by p.en_la_app desc, p.nombre;

-- -------------------------------------------------------------------------------------------------------------------
-- Planes de materias de los programas del exterior (2026-12-26). Una fila por materia de un programa; el programa gana
-- `tiene_plan` cuando tiene al menos una. Solo entran materias cuyo nombre figura, letra por letra, en el documento de
-- la fuente (lo comprueba rumbo_scraper/paises/planes.py antes de escribir).
create table if not exists paises_materias (
  id uuid primary key default gen_random_uuid(),
  programa_id uuid not null references paises_programas(id) on delete cascade,
  nombre_materia text not null,
  anio integer,
  periodo text,
  fuente_url text not null,
  created_at timestamptz not null default now(),
  unique (programa_id, nombre_materia)
);
create index if not exists paises_materias_programa on paises_materias (programa_id);
comment on table paises_materias is 'Materias del plan de un programa del exterior; la fuente es el plan o malla que publica la propia institución';
comment on column paises_materias.anio is 'Año de la carrera en que se cursa (null si la fuente solo da semestres sueltos o ninguno)';
comment on column paises_materias.periodo is 'Semestre, trimestre o cuatrimestre tal como lo dice la fuente (texto libre)';

-- Planes que valen sólo para una modalidad o una sede (2026-12-26): el registro tiene un programa para todas, y la
-- malla online o la de otra ciudad puede ser distinta. '' = cualquiera. En la app le ganan al plan general.
create table if not exists paises_materias_alcance (
  id uuid primary key default gen_random_uuid(),
  programa_id uuid not null references paises_programas(id) on delete cascade,
  modalidad text not null default '' check (modalidad in ('', 'presencial', 'distancia', 'semipresencial')),
  sede text not null default '',
  nombre_materia text not null,
  anio integer,
  periodo text,
  fuente_url text not null,
  created_at timestamptz not null default now(),
  check (modalidad <> '' or sede <> ''),
  unique (programa_id, modalidad, sede, nombre_materia)
);
comment on table paises_materias_alcance is 'Como paises_materias, para los planes de una sola modalidad o sede; sede es la localidad';
