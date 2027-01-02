-- Four UTEC (Uruguay) subjects entered with their description glued to the name. Only cuts the name; raises if anything is not as seen.
begin;
do $$
declare n int;
begin
  update materias m set nombre = trim(split_part(m.nombre, ' Descripción: ', 1))
    from universidades u where u.id = m.universidad_id and u.slug = 'universidad-tecnologica-del-uruguay'
    and m.id in ('5b3f0bd9-458c-4a32-9a63-6dcc29c327c0', 'a027e268-937f-4972-b59a-0f662a8d81bb',
                 'dfe768b3-45f1-4d86-995b-86415c3ca755', 'fbccf0e1-42e1-4835-9c08-3eee57882352')
    and m.nombre like '% Descripción: %';
  get diagnostics n = row_count;
  if n <> 4 then raise exception 'se esperaban 4 materias y fueron %', n; end if;
end $$;
commit;
