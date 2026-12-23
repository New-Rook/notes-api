begin;
select plan(1);

select is_empty(
  $$select c.conrelid::regclass, c.conname
    from pg_constraint c
    join pg_namespace n on n.oid = c.connamespace
    where n.nspname = 'public' and c.contype = 'f'
    and not exists (
      select 1 from pg_index i
      where i.indrelid = c.conrelid and i.indkey[0] = c.conkey[1]
    )$$,
  'Every foreign key in public has an index that starts with it'
);

select * from finish();
rollback;